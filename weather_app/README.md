# 🌤 SkyPulse — Weather Intelligence App

A stunning, full-featured weather forecast web app built with Flask and Python.

## ✨ Features
- 🌡 **Real-time Weather** — Temperature, humidity, wind, pressure, UV, visibility
- 📈 **Interactive Charts** — 24h trend for temperature, humidity, wind, precipitation
- 🗓 **7-Day Forecast** — Daily highs/lows with weather icons
- 🏭 **Air Quality Index** — AQI ring dial + PM2.5, PM10, NO₂, O₃, CO, SO₂
- 🗺 **Interactive Map** — Leaflet map with cloud/temp/wind/rain overlay layers
- ✅ **Smart Dos & Don'ts** — Context-aware weather safety advisory
- 🤖 **AI Chat (SkyAI)** — Ask questions powered by Claude AI

---

## 🚀 Quick Setup

### 1. Get API Keys (both FREE)

**OpenWeatherMap** (weather + pollution + maps):
👉 Sign up at https://openweathermap.org/api
- Go to "My API keys" → copy your key
- Free tier includes: Current weather, 5-day forecast, Air pollution, Map tiles

**Anthropic** (AI chat):
👉 Sign up at https://console.anthropic.com
- Go to API Keys → Create key

---

### 2. Install dependencies

```bash
cd weather_app
pip install -r requirements.txt
```

### 3. Set API keys

**Option A — Environment variables (recommended):**
```bash
# macOS/Linux
export OWM_API_KEY="your_openweathermap_key_here"
export ANTHROPIC_API_KEY="your_anthropic_key_here"

# Windows CMD
set OWM_API_KEY=your_openweathermap_key_here
set ANTHROPIC_API_KEY=your_anthropic_key_here
```

**Option B — Edit app.py directly:**
```python
OWM_API_KEY = "your_openweathermap_key_here"
ANTHROPIC_API_KEY = "your_anthropic_key_here"
```

### 4. Run the app

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 📁 Project Structure

```
weather_app/
├── app.py                    # Flask backend + API routes
├── requirements.txt
├── README.md
├── templates/
│   └── index.html            # Main HTML template
└── static/
    ├── css/
    │   └── style.css         # Dark atmospheric glassmorphism design
    └── js/
        └── app.js            # All frontend logic
```

## 🔑 API Endpoints

| Route | Description |
|-------|-------------|
| `GET /` | Main page |
| `GET /api/weather?city=London` | Weather + forecast + pollution |
| `GET /api/owm_key` | OWM key for map tiles |
| `POST /api/chat` | AI chat with SkyAI |

## 💡 Notes
- The OWM free tier activates within 2 hours of sign-up
- One Call API 3.0 (UV index) requires a separate subscription; UV will show N/A without it
- The AI chat works best after searching a city (uses weather context)
