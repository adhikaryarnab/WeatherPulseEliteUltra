import requests                                           # type: ignore
import math
from datetime import datetime
from flask import Flask, render_template, request, jsonify  # pyright: ignore
from utils.weather_api import get_weather, fetch_places_by_category
from ml_model.predictor import predict_temperature_trend

app = Flask(__name__)


# ── Geocode / spell-correction via Open-Meteo (free) ─────────────────────────
def geocode_city(city: str):
    """
    Returns (lat, lon, corrected_name) using Open-Meteo geocoding.
    Open-Meteo does fuzzy/partial matching so 'kolkta' → 'Kolkata'.
    Returns (None, None, None) when nothing found.
    """
    try:
        r = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "en"},
            timeout=6
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        if results:
            hit = results[0]
            return hit["latitude"], hit["longitude"], hit.get("name", city)
    except Exception as e:
        print(f"[Geocode Error] {e}")
    return None, None, None


# ── 14-day forecast from Open-Meteo ──────────────────────────────────────────
WCODE_MAP = {
    0:"Clear Sky", 1:"Mainly Clear", 2:"Partly Cloudy", 3:"Overcast",
    45:"Fog", 48:"Icy Fog",
    51:"Light Drizzle", 53:"Drizzle", 55:"Heavy Drizzle",
    61:"Light Rain",   63:"Rain",     65:"Heavy Rain",
    71:"Light Snow",   73:"Snow",     75:"Heavy Snow",
    80:"Showers", 81:"Heavy Showers", 82:"Violent Showers",
    95:"Thunderstorm", 96:"T-Storm+Hail", 99:"Severe T-Storm",
}

def fetch_forecast(lat: float, lon: float, days: int = 14) -> list:
    try:
        r = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat, "longitude": lon,
                "daily": "temperature_2m_max,weathercode",
                "timezone": "auto",
                "forecast_days": min(days, 16),
            }, timeout=8
        )
        r.raise_for_status()
        data = r.json()
        forecast = []
        for d, t, w in zip(data["daily"]["time"],
                           data["daily"]["temperature_2m_max"],
                           data["daily"]["weathercode"]):
            dt = datetime.strptime(d, "%Y-%m-%d")
            forecast.append({
                "date":      dt.strftime("%a %b %d"),
                "date_iso":  d,
                "temp":      round(t, 1),
                "condition": WCODE_MAP.get(w, f"Code {w}"),
            })
        return forecast
    except Exception as e:
        print(f"[Forecast Error] {e}")
        return []


# ── Main route ────────────────────────────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def index():
    city          = None
    weather       = None
    weather_error = None          # ✅ separate error string — never touches weather dict

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not city:
            weather_error = "Please enter a city name."

        else:
            # ── Step 1: try spell-corrected geocode first ─────────────────
            geo_lat, geo_lon, corrected_name = geocode_city(city)

            if not geo_lat:
                # Geocode found nothing → city definitely doesn't exist
                weather_error = (
                    f"No city found for \"{city}\". "
                    "Please check the spelling and try again."
                )
            else:
                # Use corrected name for the weather API call
                search_name = corrected_name or city

                # ── Step 2: fetch current weather ────────────────────────
                result = get_weather(search_name)

                if not result or result.get("error"):
                    # OpenWeatherMap couldn't find it either — very rare
                    # after a successful geocode, but handle gracefully
                    weather_error = (
                        f"Weather data unavailable for \"{search_name}\". "
                        "Try a nearby major city."
                    )
                else:
                    weather = result

                    # Show correction notice if name was auto-corrected
                    if corrected_name and corrected_name.lower() != city.lower():
                        weather["corrected_from"] = city   # template uses this

                    # Prefer geocoded lat/lon (more accurate)
                    weather["lat"] = geo_lat
                    weather["lon"] = geo_lon

                    # ── Step 3: 14-day forecast ───────────────────────────
                    forecast_14 = fetch_forecast(geo_lat, geo_lon, days=14)
                    weather["forecast"] = forecast_14

                    # ── Step 4: ML prediction ─────────────────────────────
                    if forecast_14:
                        try:
                            temps_list = [f["temp"] for f in forecast_14]
                            predicted  = predict_temperature_trend(temps_list)
                            weather["forecast"].append({
                                "date":      "Predicted",
                                "date_iso":  "predicted",
                                "temp":      round(float(predicted), 1),
                                "condition": "ML Model",
                            })
                        except Exception as e:
                            print(f"[ML Error] {e}")

                    print(f"\n── Forecast for {weather.get('city')} ──")
                    for f in weather["forecast"][:5]:
                        print(f"  {f['date']:15s}  {f['temp']}°C  {f['condition']}")
                    print()

    return render_template(
        "index.html",
        weather=weather,
        city=city,
        weather_error=weather_error,   # ✅ always passed, None when no error
    )


# ── /api/places ───────────────────────────────────────────────────────────────
@app.route("/api/places")
def api_places():
    category = request.args.get("category", "tourist")
    try:
        lat = float(request.args.get("lat", 0))
        lon = float(request.args.get("lon", 0))
    except ValueError:
        return jsonify({"error": "Invalid lat/lon"}), 400

    if not lat or not lon:
        return jsonify({"error": "Missing lat/lon"}), 400

    places = fetch_places_by_category(lat, lon, category, limit=7)
    return jsonify({"places": places, "category": category})


if __name__ == "__main__":
    app.run(debug=True)
