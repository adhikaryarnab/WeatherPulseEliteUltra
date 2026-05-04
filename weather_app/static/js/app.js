/* ════════════════════════════════════════════
   SkyPulse — app.js
   ════════════════════════════════════════════ */

// ── STATE ─────────────────────────────────────
let currentWeather = null;
let forecastChart  = null;
let map            = null;
let weatherLayer   = null;
let chatHistory    = [];
const OWM_KEY      = ""; // Filled server-side; tiles use server API key via backend

// ── DOM REFS ──────────────────────────────────
const searchInput    = document.getElementById("searchInput");
const searchBtn      = document.getElementById("searchBtn");
const loadingOverlay = document.getElementById("loadingOverlay");
const errorBanner    = document.getElementById("errorBanner");
const mainContent    = document.getElementById("mainContent");
const chatMessages   = document.getElementById("chatMessages");
const chatInput      = document.getElementById("chatInput");
const chatSend       = document.getElementById("chatSend");

// ── SEARCH ────────────────────────────────────
searchBtn.addEventListener("click", doSearch);
searchInput.addEventListener("keydown", e => { if (e.key === "Enter") doSearch(); });

async function doSearch() {
  const city = searchInput.value.trim();
  if (!city) return;
  showLoading(true);
  hideError();
  try {
    const res = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || "Unknown error");
    currentWeather = data;
    renderAll(data);
    mainContent.classList.add("visible");
  } catch(e) {
    showError("⚠️ " + e.message);
  } finally {
    showLoading(false);
  }
}

// ── RENDER ALL ────────────────────────────────
function renderAll(d) {
  renderHero(d);
  renderStats(d);
  renderChart(d.hourly, "temp");
  renderDaily(d.daily);
  renderAQI(d.pollution);
  renderMap(d.lat, d.lon);
  renderAdvisory(d);
}

// ── HERO ──────────────────────────────────────
function renderHero(d) {
  document.getElementById("cityName").textContent    = d.city;
  document.getElementById("weatherDesc").textContent = d.description;
  document.getElementById("heroTemp").textContent    = `${Math.round(d.temp)}°`;
  document.getElementById("tempMin").textContent     = `↓ ${Math.round(d.temp_min)}°`;
  document.getElementById("tempMax").textContent     = `↑ ${Math.round(d.temp_max)}°`;
  document.getElementById("feelsLike").textContent   = `${Math.round(d.feels_like)}°`;
  document.getElementById("clouds").textContent      = `${d.clouds}%`;
  document.getElementById("heroIcon").textContent    = weatherEmoji(d.icon, d.description);
  document.getElementById("sunrise").textContent     = fmtTime(d.sunrise);
  document.getElementById("sunset").textContent      = fmtTime(d.sunset);
}

// ── STATS ─────────────────────────────────────
function renderStats(d) {
  document.getElementById("humidity").textContent  = `${d.humidity}%`;
  document.getElementById("humBar").style.width    = `${d.humidity}%`;
  document.getElementById("windSpeed").textContent = `${d.wind_speed} m/s`;
  document.getElementById("windDir").textContent   = `${degreesToDir(d.wind_deg)} ${d.wind_gust ? `Gust: ${d.wind_gust}m/s` : ""}`;
  document.getElementById("visibility").textContent= d.visibility.toFixed(1);
  document.getElementById("pressure").textContent  = d.pressure;
  const uv = d.uv;
  document.getElementById("uvIndex").textContent   = typeof uv === "number" ? uv.toFixed(1) : "N/A";
  document.getElementById("uvLabel").textContent   = uvLabel(uv);
  document.getElementById("dewPoint").textContent  = typeof d.dew_point === "number" ? d.dew_point.toFixed(1) : "N/A";
}

// ── CHART ─────────────────────────────────────
const chartConfigs = {
  temp:     { label: "Temperature (°C)", key: "temp",     color: "#38bdf8", fill: "rgba(56,189,248,0.1)" },
  humidity: { label: "Humidity (%)",     key: "humidity", color: "#818cf8", fill: "rgba(129,140,248,0.1)" },
  wind:     { label: "Wind Speed (m/s)", key: "wind",     color: "#34d399", fill: "rgba(52,211,153,0.1)" },
  rain:     { label: "Precipitation %",  key: "pop",      color: "#fb923c", fill: "rgba(251,146,60,0.1)" }
};

document.querySelectorAll(".chart-tab").forEach(btn => {
  btn.addEventListener("click", function() {
    document.querySelectorAll(".chart-tab").forEach(b => b.classList.remove("active"));
    this.classList.add("active");
    if (currentWeather) renderChart(currentWeather.hourly, this.dataset.chart);
  });
});

function renderChart(hourly, type) {
  const cfg = chartConfigs[type];
  const labels = hourly.map(h => h.time);
  const values = hourly.map(h => h[cfg.key]);
  const ctx = document.getElementById("forecastChart").getContext("2d");
  if (forecastChart) forecastChart.destroy();
  forecastChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label: cfg.label,
        data: values,
        borderColor: cfg.color,
        backgroundColor: cfg.fill,
        borderWidth: 2.5,
        pointRadius: 4,
        pointBackgroundColor: cfg.color,
        pointBorderColor: "transparent",
        tension: 0.4,
        fill: true
      }]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "rgba(6,12,24,0.9)",
          borderColor: cfg.color, borderWidth: 1,
          titleColor: "#e8f0fe", bodyColor: "#94a3b8",
          padding: 10,
          callbacks: { label: ctx => ` ${ctx.parsed.y.toFixed(1)} ${cfg.label.split("(")[1]?.replace(")","") || ""}` }
        }
      },
      scales: {
        x: {
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "#64748b", font: { family: "DM Sans", size: 11 } }
        },
        y: {
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "#64748b", font: { family: "DM Sans", size: 11 } }
        }
      }
    }
  });
}

// ── DAILY ─────────────────────────────────────
function renderDaily(daily) {
  const list = document.getElementById("dailyList");
  list.innerHTML = "";
  daily.forEach(day => {
    const d = document.createElement("div");
    d.className = "daily-item";
    const date = new Date(day.date + "T12:00:00");
    d.innerHTML = `
      <div class="daily-date">${date.toLocaleDateString("en-US",{weekday:"short",month:"short",day:"numeric"})}</div>
      <div class="daily-icon">${iconEmoji(day.icon)}</div>
      <div class="daily-desc">${day.desc}</div>
      <div class="daily-range">
        <span class="daily-max">${Math.round(day.max)}°</span>
        <span style="color:var(--muted)"> / </span>
        <span class="daily-min">${Math.round(day.min)}°</span>
      </div>`;
    list.appendChild(d);
  });
}

// ── AQI ───────────────────────────────────────
const AQI_COLORS = ["", "#34d399", "#a3e635", "#fbbf24", "#fb923c", "#f87171"];
const AQI_LABELS = ["", "Good", "Fair", "Moderate", "Poor", "Very Poor"];
const AQI_CLASSES = ["", "g", "f", "m", "p", "vp"];

function renderAQI(pol) {
  if (!pol || !pol.aqi) return;
  const aqi = pol.aqi;
  document.getElementById("aqiNum").textContent   = aqi;
  document.getElementById("aqiLabel").textContent = AQI_LABELS[aqi];
  document.getElementById("aqiNum").style.color   = AQI_COLORS[aqi];
  // Arc
  const arc = document.getElementById("aqiArc");
  const pct = (aqi - 1) / 4;
  const circ = 326.7;
  arc.style.strokeDashoffset = circ - circ * pct;
  arc.style.stroke = AQI_COLORS[aqi];
  // Scale highlight
  document.querySelectorAll(".aqs").forEach((el, i) => {
    el.classList.toggle("active", i + 1 === aqi);
  });
  // Pollutant chips
  const grid = document.getElementById("pollutants");
  grid.innerHTML = "";
  const c = pol.components || {};
  const pollMap = [
    { key: "pm2_5", label: "PM2.5", unit: "µg/m³" },
    { key: "pm10",  label: "PM10",  unit: "µg/m³" },
    { key: "no2",   label: "NO₂",   unit: "µg/m³" },
    { key: "o3",    label: "O₃",    unit: "µg/m³" },
    { key: "co",    label: "CO",    unit: "µg/m³" },
    { key: "so2",   label: "SO₂",   unit: "µg/m³" }
  ];
  pollMap.forEach(({ key, label, unit }) => {
    if (c[key] !== undefined) {
      const el = document.createElement("div");
      el.className = "pollutant";
      el.innerHTML = `<div class="poll-name">${label}</div>
        <div class="poll-val">${c[key].toFixed(1)}</div>
        <div class="poll-unit">${unit}</div>`;
      grid.appendChild(el);
    }
  });
}

// ── MAP ───────────────────────────────────────
let currentLayerName = "clouds_new";

function renderMap(lat, lon) {
  if (!map) {
    map = L.map("weatherMap", { zoomControl: true, scrollWheelZoom: false }).setView([lat, lon], 9);
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: "©OpenStreetMap ©CartoDB", maxZoom: 19
    }).addTo(map);
  } else {
    map.setView([lat, lon], 9);
  }
  setLayer(currentLayerName);
  // City marker
  if (window._cityMarker) map.removeLayer(window._cityMarker);
  window._cityMarker = L.circleMarker([lat, lon], {
    radius: 10, fillColor: "#38bdf8", color: "#fff",
    weight: 2, opacity: 1, fillOpacity: 0.9
  }).addTo(map)
    .bindPopup(`<b style="color:#000">${currentWeather?.city || ""}</b><br>${currentWeather?.description || ""}`)
    .openPopup();
}

function setLayer(layerName) {
  currentLayerName = layerName;
  if (!map) return;
  if (weatherLayer) map.removeLayer(weatherLayer);
  document.querySelectorAll(".map-btn").forEach(b => b.classList.remove("active"));
  const btnMap = { clouds_new:"btnClouds", temp_new:"btnTemp", wind_new:"btnWind", precipitation_new:"btnPrecip" };
  const btn = document.getElementById(btnMap[layerName]);
  if (btn) btn.classList.add("active");
  // Use OpenWeatherMap tile layer - needs OWM key from backend
  // We fetch the OWM key from our weather endpoint and store it in the tile URL
  fetch("/api/owm_key").then(r => r.json()).then(data => {
    const key = data.key;
    weatherLayer = L.tileLayer(
      `https://tile.openweathermap.org/map/${layerName}/{z}/{x}/{y}.png?appid=${key}`,
      { opacity: 0.7, maxZoom: 18 }
    ).addTo(map);
  }).catch(() => {});
}
window.setLayer = setLayer;

// ── ADVISORY ──────────────────────────────────
function renderAdvisory(d) {
  const grid = document.getElementById("advisoryGrid");
  const { dos, donts } = buildAdvisory(d);
  grid.innerHTML = `
    <div class="advisory-section">
      <h3 style="color:var(--accent3)">✅ Do's</h3>
      <div class="advisory-list">
        ${dos.map(t=>`<div class="advisory-item do"><span class="adv-icon">✓</span><span>${t}</span></div>`).join("")}
      </div>
    </div>
    <div class="advisory-section">
      <h3 style="color:var(--danger)">🚫 Don'ts</h3>
      <div class="advisory-list">
        ${donts.map(t=>`<div class="advisory-item dont"><span class="adv-icon">✗</span><span>${t}</span></div>`).join("")}
      </div>
    </div>`;
}

function buildAdvisory(d) {
  const temp   = d.temp;
  const desc   = (d.description || "").toLowerCase();
  const hum    = d.humidity;
  const wind   = d.wind_speed;
  const uv     = d.uv || 0;
  const aqi    = d.pollution?.aqi || 1;
  let dos   = [];
  let donts = [];

  // Temperature-based
  if (temp >= 35) {
    dos.push("Stay indoors during peak afternoon heat (12–4 PM)");
    dos.push("Drink at least 3–4 litres of water throughout the day");
    dos.push("Wear loose, light-coloured cotton clothing");
    donts.push("Avoid strenuous outdoor exercise or heavy physical work");
    donts.push("Don't leave children or pets inside parked vehicles");
  } else if (temp >= 28) {
    dos.push("Stay hydrated and drink water every 30 minutes outdoors");
    dos.push("Use sunscreen SPF 30+ when going outside");
    donts.push("Avoid alcohol and caffeine — they accelerate dehydration");
    donts.push("Don't skip meals — your body needs energy in the heat");
  } else if (temp >= 15) {
    dos.push("Great conditions for outdoor activities — enjoy the weather!");
    dos.push("Light jacket recommended for evenings");
    donts.push("Don't overexpose yourself to prolonged sun without protection");
  } else if (temp >= 5) {
    dos.push("Dress in warm layers — especially cover hands and ears");
    dos.push("Keep indoor spaces well heated and ventilated");
    donts.push("Avoid prolonged exposure to cold without adequate clothing");
    donts.push("Don't skip meals — nutrition helps maintain body warmth");
  } else {
    dos.push("Wear heavy insulated clothing and waterproof layers outdoors");
    dos.push("Check on elderly neighbours or vulnerable people nearby");
    donts.push("Do not venture out in extreme cold without proper gear");
    donts.push("Avoid alcohol — it lowers your core body temperature");
  }

  // Precipitation / weather condition
  if (desc.includes("rain") || desc.includes("drizzle")) {
    dos.push("Carry an umbrella or waterproof jacket when going out");
    dos.push("Drive slowly and keep extra distance from vehicles ahead");
    donts.push("Don't wade through flooded streets — hidden drains are dangerous");
  }
  if (desc.includes("thunder") || desc.includes("storm")) {
    dos.push("Stay indoors and away from windows during the storm");
    dos.push("Unplug sensitive electronics to protect against power surges");
    donts.push("Never shelter under trees or tall structures during lightning");
    donts.push("Avoid using wired telephones or plumbing during a thunderstorm");
  }
  if (desc.includes("snow") || desc.includes("sleet") || desc.includes("ice")) {
    dos.push("Wear non-slip footwear and walk slowly on icy surfaces");
    dos.push("Keep a snow scraper and rock salt in your vehicle");
    donts.push("Don't drive unless absolutely necessary on icy roads");
  }
  if (desc.includes("fog") || desc.includes("mist") || desc.includes("haze")) {
    dos.push("Use low-beam headlights and hazard lights while driving in fog");
    dos.push("Allow extra travel time and reduce speed significantly");
    donts.push("Don't overtake vehicles in thick fog — visibility is deceiving");
  }

  // Wind
  if (wind >= 15) {
    dos.push("Secure loose outdoor furniture and garden items");
    donts.push("Avoid cycling, motorcycling, or walking in exposed areas");
  }

  // UV
  if (uv >= 8) {
    dos.push("Apply SPF 50+ sunscreen every 2 hours if outdoors");
    dos.push("Seek shade between 10 AM and 4 PM (peak UV hours)");
    donts.push("Don't spend extended time outdoors without UV protection");
  } else if (uv >= 6) {
    dos.push("Wear sunglasses with UV protection and a wide-brimmed hat");
    donts.push("Don't assume cloudy skies mean no UV — rays penetrate clouds");
  }

  // Air Quality
  if (aqi >= 4) {
    dos.push("Wear an N95 mask outdoors if you have respiratory conditions");
    dos.push("Keep windows closed and use air purifiers indoors");
    donts.push("Avoid all outdoor exercise — it increases pollutant intake");
    donts.push("Don't burn firewood, trash, or candles indoors — worsens air quality");
  } else if (aqi === 3) {
    dos.push("Sensitive groups (elderly, children, asthmatic) should limit outdoor time");
    donts.push("Avoid heavy outdoor exercise during poor air quality periods");
  }

  // Humidity
  if (hum >= 80) {
    dos.push("Use a dehumidifier indoors to prevent mould growth");
    donts.push("Don't store sensitive items (electronics, books) in humid areas");
  } else if (hum <= 25) {
    dos.push("Use a humidifier to prevent dry skin and respiratory irritation");
    dos.push("Drink extra water — dry air increases dehydration risk");
    donts.push("Don't forget to moisturize — skin loses moisture faster in dry air");
  }

  // Deduplicate and limit
  dos   = [...new Set(dos)].slice(0, 5);
  donts = [...new Set(donts)].slice(0, 5);
  if (dos.length   === 0) dos   = ["Follow standard daily health and safety guidelines"];
  if (donts.length === 0) donts = ["No specific restrictions for current weather conditions"];
  return { dos, donts };
}

// ── CHAT ──────────────────────────────────────
chatSend.addEventListener("click", sendChat);
chatInput.addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });

async function sendChat() {
  const msg = chatInput.value.trim();
  if (!msg) return;
  chatInput.value = "";
  appendBubble("user", msg, "🧑");
  chatHistory.push({ role: "user", content: msg });

  // Typing indicator
  const typingId = appendTyping();
  try {
    const res  = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        messages: chatHistory,
        weather_context: currentWeather || {}
      })
    });
    const data = await res.json();
    removeTyping(typingId);
    const reply = data.reply || "Sorry, I couldn't process that.";
    appendBubble("bot", reply, "🤖");
    chatHistory.push({ role: "assistant", content: reply });
    if (chatHistory.length > 20) chatHistory = chatHistory.slice(-20);
  } catch(e) {
    removeTyping(typingId);
    appendBubble("bot", "Connection error. Please try again.", "🤖");
  }
}

function appendBubble(role, text, avatar) {
  const wrap = document.createElement("div");
  wrap.className = `chat-bubble ${role}`;
  wrap.innerHTML = `<span class="bubble-avatar">${avatar}</span>
    <div class="bubble-text">${escapeHtml(text)}</div>`;
  chatMessages.appendChild(wrap);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return wrap;
}

function appendTyping() {
  const id = "typing-" + Date.now();
  const wrap = document.createElement("div");
  wrap.className = "chat-bubble bot chat-typing";
  wrap.id = id;
  wrap.innerHTML = `<span class="bubble-avatar">🤖</span>
    <div class="bubble-text">
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
    </div>`;
  chatMessages.appendChild(wrap);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return id;
}

function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

// ── HELPERS ───────────────────────────────────
function showLoading(v) { loadingOverlay.classList.toggle("active", v); }
function showError(msg) { errorBanner.textContent = msg; errorBanner.classList.add("show"); }
function hideError()    { errorBanner.classList.remove("show"); }

function fmtTime(unix) {
  return new Date(unix * 1000).toLocaleTimeString("en-US",{hour:"2-digit",minute:"2-digit",hour12:true});
}

function degreesToDir(deg) {
  const dirs = ["N","NE","E","SE","S","SW","W","NW","N"];
  return dirs[Math.round(deg / 45) % 8];
}

function uvLabel(uv) {
  if (uv === 0 || uv === "N/A") return "N/A";
  if (uv <= 2)  return "Low";
  if (uv <= 5)  return "Moderate";
  if (uv <= 7)  return "High";
  if (uv <= 10) return "Very High";
  return "Extreme";
}

function weatherEmoji(icon, desc) {
  const d = (desc || "").toLowerCase();
  if (d.includes("thunder")) return "⛈";
  if (d.includes("snow"))    return "❄️";
  if (d.includes("sleet"))   return "🌨";
  if (d.includes("rain") && d.includes("heavy")) return "🌧";
  if (d.includes("rain") || d.includes("drizzle")) return "🌦";
  if (d.includes("fog") || d.includes("mist"))  return "🌫";
  if (d.includes("cloud") && d.includes("scattered")) return "⛅";
  if (d.includes("cloud")) return "☁️";
  if (d.includes("haze")) return "🌤";
  if (icon && icon.includes("d")) return "☀️";
  return "🌙";
}

function iconEmoji(icon) {
  const map = {
    "01d":"☀️","01n":"🌙","02d":"⛅","02n":"☁️",
    "03d":"☁️","03n":"☁️","04d":"☁️","04n":"☁️",
    "09d":"🌧","09n":"🌧","10d":"🌦","10n":"🌧",
    "11d":"⛈","11n":"⛈","13d":"❄️","13n":"❄️","50d":"🌫","50n":"🌫"
  };
  return map[icon] || "🌤";
}

function escapeHtml(str) {
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
            .replace(/"/g,"&quot;").replace(/'/g,"&#039;");
}

// ── DEFAULT CITY ──────────────────────────────
window.addEventListener("DOMContentLoaded", () => {
  searchInput.value = "London";
  doSearch();
});
