import requests   # type: ignore
import datetime
import math

# ── API Keys ──────────────────────────────────────────────────────────────────
API_KEY         = "a111d5965779d8375aabb38dfe1bdd76"
NEWS_API_KEY    = "0ac0fe1974094a1ab566027f37c2657d"
GEOAPIFY_KEY    = "YOUR_GEOAPIFY_KEY_HERE"   # free at myprojects.geoapify.com
# OPENWEATHER_API_KEY=a111d5965779d8375aabb38dfe1bdd76
# ── URLs ──────────────────────────────────────────────────────────────────────
BASE_URL      = "https://api.openweathermap.org/data/2.5/weather"
ONECALL_URL   = "https://api.openweathermap.org/data/2.5/onecall"
AIR_URL       = "https://api.openweathermap.org/data/2.5/air_pollution"
NEWS_URL      = "https://newsapi.org/v2/top-headlines"
OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"
OVERPASS_URL  = "https://overpass-api.de/api/interpreter"

WEATHER_CODE_MAP = {
    0:"Clear Sky", 1:"Mainly Clear", 2:"Partly Cloudy", 3:"Overcast",
    45:"Fog", 48:"Icy Fog",
    51:"Light Drizzle", 53:"Drizzle", 55:"Heavy Drizzle",
    61:"Light Rain",   63:"Rain",     65:"Heavy Rain",
    71:"Light Snow",   73:"Snow",     75:"Heavy Snow",
    80:"Showers", 81:"Heavy Showers", 82:"Violent Showers",
    95:"Thunderstorm", 96:"T-Storm + Hail", 99:"Severe T-Storm",
}

# ── Overpass tag sets per category ────────────────────────────────────────────
CATEGORY_QUERIES = {
    "tourist": (
        'node["tourism"~"museum|attraction|viewpoint|gallery|zoo|theme_park|artwork"]'
        '(around:{r},{lat},{lon});'
        'node["historic"~"monument|memorial|castle|ruins|fort|temple"]'
        '(around:{r},{lat},{lon});'
    ),
    "restaurant": (
        'node["amenity"~"restaurant|cafe|fast_food|food_court|bar|bakery"]'
        '(around:{r},{lat},{lon});'
    ),
    "health": (
        'node["amenity"~"hospital|clinic|pharmacy|doctors|dentist|health_centre|nursing_home"]'
        '(around:{r},{lat},{lon});'
    ),
}


# ─────────────────────────────────────────────────────────────────────────────
#  DISTANCE / TIME / VEHICLE HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in km."""
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) ** 2
         + math.cos(math.radians(lat1))
         * math.cos(math.radians(lat2))
         * math.sin(d_lon / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def travel_info(dist_km: float) -> dict:
    """
    Returns estimated travel times and suggested vehicles.
    Walk: 5 km/h  |  Bike/Cycle: 15 km/h  |  Auto/Taxi: 25 km/h (city)
    """
    walk_min  = round((dist_km / 5.0)  * 60)
    bike_min  = round((dist_km / 15.0) * 60)
    auto_min  = round((dist_km / 25.0) * 60)

    if dist_km < 0.5:
        vehicles = "🚶 Walk"
        eta      = f"~{walk_min} min walk"
    elif dist_km < 2.0:
        vehicles = "🚶 Walk · 🚲 Cycle · 🛺 Auto"
        eta      = f"~{walk_min} min walk · ~{bike_min} min cycle · ~{auto_min} min auto"
    elif dist_km < 5.0:
        vehicles = "🚲 Cycle · 🛺 Auto · 🚕 Taxi"
        eta      = f"~{bike_min} min cycle · ~{auto_min} min auto"
    else:
        vehicles = "🚕 Taxi · 🚌 Bus"
        eta      = f"~{auto_min} min by taxi/auto"

    return {
        "dist_km":   round(dist_km, 2),
        "eta":       eta,
        "vehicles":  vehicles,
        "walk_min":  walk_min,
        "auto_min":  auto_min,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  fetch_places_by_category  — called from app.py /api/places
# ─────────────────────────────────────────────────────────────────────────────
def fetch_places_by_category(lat: float, lon: float,
                              category: str = "tourist",
                              limit: int = 7) -> list:
    """
    Returns up to `limit` places near (lat, lon) for given category.
    Each place dict:
      name, dist_km, eta, vehicles, lat, lon, address (optional)
    Falls back: Overpass → Wikipedia geosearch.
    """
    radius = 8000  # 8 km

    # ── Overpass ──────────────────────────────────────────────────────────────
    tag_template = CATEGORY_QUERIES.get(category, CATEGORY_QUERIES["tourist"])
    tag_block    = tag_template.format(r=radius, lat=lat, lon=lon)

    query = (
        f"[out:json][timeout:20];"
        f"({tag_block});"
        f"out {limit * 4};"
    )

    places = []
    try:
        r = requests.get(
            OVERPASS_URL,
            params={"data": query},
            headers={"User-Agent": "WeatherPulseApp/1.0"},
            timeout=20
        )
        r.raise_for_status()
        elements = r.json().get("elements", [])

        seen = set()
        for el in elements:
            tags  = el.get("tags", {})
            name  = (tags.get("name")
                     or tags.get("name:en")
                     or tags.get("int_name"))
            if not name or name in seen:
                continue
            seen.add(name)

            p_lat = el.get("lat", lat)
            p_lon = el.get("lon", lon)
            dist  = haversine_km(lat, lon, p_lat, p_lon)
            info  = travel_info(dist)

            addr_parts = [
                tags.get("addr:street", ""),
                tags.get("addr:city", ""),
            ]
            address = ", ".join(p for p in addr_parts if p) or ""

            places.append({
                "name":     name,
                "address":  address,
                "dist_km":  info["dist_km"],
                "eta":      info["eta"],
                "vehicles": info["vehicles"],
                "walk_min": info["walk_min"],
                "auto_min": info["auto_min"],
                "lat":      p_lat,
                "lon":      p_lon,
            })

            if len(places) >= limit:
                break

        # Sort by distance
        places.sort(key=lambda p: p["dist_km"])

    except Exception as e:
        print(f"[Overpass Category Error] {e}")

    # ── Wikipedia fallback ────────────────────────────────────────────────────
    if not places:
        try:
            r = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query", "list": "geosearch",
                    "gscoord": f"{lat}|{lon}",
                    "gsradius": 10000, "gslimit": limit * 2,
                    "gsnamespace": 0, "format": "json",
                },
                headers={"User-Agent": "WeatherPulseApp/1.0"},
                timeout=8
            )
            results = r.json().get("query", {}).get("geosearch", [])
            skip = {"district","ward","municipality","zone","block",
                    "division","state","railway","station","road","street"}
            for item in results:
                title = item.get("title","")
                if not title or set(title.lower().split()) & skip:
                    continue
                dist = haversine_km(lat, lon,
                                    item.get("lat", lat),
                                    item.get("lon", lon))
                info = travel_info(dist)
                places.append({
                    "name":     title,
                    "address":  "",
                    "dist_km":  info["dist_km"],
                    "eta":      info["eta"],
                    "vehicles": info["vehicles"],
                    "walk_min": info["walk_min"],
                    "auto_min": info["auto_min"],
                    "lat":      item.get("lat", lat),
                    "lon":      item.get("lon", lon),
                })
                if len(places) >= limit:
                    break
            places.sort(key=lambda p: p["dist_km"])
        except Exception as e:
            print(f"[Wikipedia Fallback Error] {e}")

    return places if places else []


# ─────────────────────────────────────────────────────────────────────────────
#  Nearby places for City Intelligence panel (general, no category)
# ─────────────────────────────────────────────────────────────────────────────
def fetch_nearby_places(lat: float, lon: float,
                        city_name: str = "", limit: int = 5) -> list:
    query = (
        f"[out:json][timeout:15];"
        f"("
        f'node["tourism"](around:5000,{lat},{lon});'
        f'node["historic"](around:5000,{lat},{lon});'
        f'node["leisure"~"park|garden|nature_reserve"](around:5000,{lat},{lon});'
        f'node["amenity"~"place_of_worship|library|theatre|museum"](around:5000,{lat},{lon});'
        f");"
        f"out {limit * 3};"
    )
    try:
        r = requests.get(
            OVERPASS_URL,
            params={"data": query},
            headers={"User-Agent": "WeatherPulseApp/1.0"},
            timeout=15
        )
        r.raise_for_status()
        elements = r.json().get("elements", [])
        seen, places = set(), []
        for el in elements:
            tags = el.get("tags", {})
            name = tags.get("name") or tags.get("name:en")
            if name and name not in seen:
                seen.add(name)
                places.append(name)
            if len(places) >= limit:
                break
        return places or _wiki_names(lat, lon, limit)
    except Exception as e:
        print(f"[Nearby Places Error] {e}")
        return _wiki_names(lat, lon, limit)


def _wiki_names(lat, lon, limit):
    try:
        r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action":"query","list":"geosearch",
                    "gscoord":f"{lat}|{lon}","gsradius":10000,
                    "gslimit":limit*2,"gsnamespace":0,"format":"json"},
            headers={"User-Agent":"WeatherPulseApp/1.0"}, timeout=8
        )
        results = r.json().get("query",{}).get("geosearch",[])
        skip = {"district","ward","municipality","zone","block",
                "division","state","railway","station","road","street"}
        places = []
        for item in results:
            t = item.get("title","")
            if t and not set(t.lower().split()) & skip:
                places.append(t)
            if len(places) >= limit:
                break
        return places
    except:
        return []


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN get_weather
# ─────────────────────────────────────────────────────────────────────────────
def get_weather(city: str):
    params   = {"q": city, "appid": API_KEY, "units": "metric"}
    response = requests.get(BASE_URL, params=params, timeout=8)
    data     = response.json()

    if response.status_code != 200:
        return {"error": data.get("message", "City not found")}

    lat = data["coord"]["lat"]
    lon = data["coord"]["lon"]

    # 7-day forecast (will be overridden by Open-Meteo in app.py)
    daily_forecast, overview = [], []
    try:
        fp = {"lat":lat,"lon":lon,"exclude":"minutely,hourly,alerts",
              "appid":API_KEY,"units":"metric"}
        fd = requests.get(ONECALL_URL, params=fp, timeout=8).json()
        if "daily" in fd:
            for day in fd["daily"][:7]:
                date = datetime.datetime.fromtimestamp(day["dt"]).strftime("%a %b %d")
                daily_forecast.append({
                    "date":     date,
                    "date_iso": datetime.datetime.fromtimestamp(day["dt"]).strftime("%Y-%m-%d"),
                    "temp":     round(day["temp"]["day"], 1),
                    "condition": day["weather"][0]["main"]
                })
            overview = daily_forecast[:5]
    except Exception as e:
        print(f"[Forecast Error] {e}")

    # AQI
    aqi = None
    try:
        ar = requests.get(AIR_URL,
                          params={"lat":lat,"lon":lon,"appid":API_KEY},
                          timeout=6).json()
        if "list" in ar:
            aqi = ar["list"][0]["main"]["aqi"]
    except: pass

    clothing, packing = suggest_items(data["main"]["temp"], data["main"]["humidity"])

    # News (once only)
    headlines = []
    try:
        nr = requests.get(NEWS_URL,
                          params={"country":"us","apiKey":NEWS_API_KEY},
                          timeout=6).json()
        headlines = [a.get("title","") for a in nr.get("articles",[])[:5] if a.get("title")]
    except: pass
    if not headlines:
        headlines = ["No news available"]

    # General nearby places for City Intelligence panel
    places = fetch_nearby_places(lat, lon, city_name=city, limit=7)

    # Live weather
    live_weather = {}
    try:
        om = requests.get(OPENMETEO_URL,
                          params={"latitude":lat,"longitude":lon,
                                  "current_weather":"true"},
                          timeout=6).json()
        live_weather = om.get("current_weather", {})
        if "weathercode" in live_weather:
            code = live_weather["weathercode"]
            live_weather["condition_label"] = WEATHER_CODE_MAP.get(code, f"Code {code}")
    except Exception as e:
        live_weather = {"error": "unavailable"}

    w_desc = data["weather"][0].get("description","N/A") if "weather" in data else "N/A"
    sys_d  = data.get("sys", {})

    return {
        "city":        data.get("name", city),
        "lat":         lat,
        "lon":         lon,
        "temp":        round(data["main"].get("temp", 0), 2),
        "humidity":    data["main"].get("humidity","N/A"),
        "pressure":    data["main"].get("pressure","N/A"),
        "wind":        data["wind"].get("speed","N/A"),
        "condition":   w_desc,
        "min_temp":    round(data["main"].get("temp_min",0),2),
        "max_temp":    round(data["main"].get("temp_max",0),2),
        "sunrise":     datetime.datetime.fromtimestamp(sys_d["sunrise"]).strftime("%H:%M")
                       if "sunrise" in sys_d else "N/A",
        "sunset":      datetime.datetime.fromtimestamp(sys_d["sunset"]).strftime("%H:%M")
                       if "sunset" in sys_d else "N/A",
        "forecast":    daily_forecast,
        "overview":    overview,
        "air_quality": aqi if aqi is not None else "Unavailable",
        "clothing":    clothing,
        "packing":     packing,
        "news":        headlines,
        "places":      places,
        "hazard":      hazard_status(w_desc, aqi),
        "live_weather": live_weather,
    }


def hazard_status(condition: str, aqi) -> str:
    if aqi and aqi > 3:            return "Air Quality Alert"
    if "storm" in condition.lower(): return "Storm Warning"
    if "rain"  in condition.lower(): return "Rainy"
    return "Clear"


def suggest_items(temp: float, humidity: float):
    packing = ["Passport","Charger","Water Bottle"]
    if temp > 30:
        clothing = ["Linen Shirt","T-Shirt","Sunglasses"]
        packing.append("Sunscreen")
    elif temp > 20:
        clothing = ["Jeans","Light Jacket"]
    elif temp > 10:
        clothing = ["Sweater","Jeans","Light Jacket"]
    else:
        clothing = ["Coat","Gloves","Scarf"]
    if humidity > 70:
        packing.append("Umbrella")
    return clothing, packing