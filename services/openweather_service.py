"""
openweather_service.py - Multi-Provider Meteorological & Agromet Telemetry Service
Supports:
1. OpenWeatherMap Current + 5-day Forecast (when API keys are provided)
2. Keyless Open-Meteo HTTPS API (live current weather, 5-day forecast, and 45-day seasonal history/ET0/GDD)
3. Honest offline climatological fallback labeled explicitly as DEMO / SYNTHETIC
"""

import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _clean_key(k: str) -> str:
    if not k or not isinstance(k, str):
        return ""
    k = k.strip()
    if k.startswith("your_") or len(k) < 16:
        return ""
    return k


def _get_api_key(name: str) -> str:
    val = os.getenv(name, "")
    if not val:
        try:
            import streamlit as st
            if hasattr(st, "secrets") and name in st.secrets:
                val = str(st.secrets[name])
        except Exception:
            pass
    return _clean_key(val)


k1 = _get_api_key("OPENWEATHER_API_KEY")
k2 = _get_api_key("OPENWEATHER_MAPS_KEY")
k3 = _get_api_key("OPENWEATHER_GOOGLE_KEY")

OPENWEATHER_KEYS = []
if k1:
    OPENWEATHER_KEYS.append({"name": "primary", "key": k1})
if k2 and k2 != k1:
    OPENWEATHER_KEYS.append({"name": "maps", "key": k2})
if k3 and k3 not in (k1, k2):
    OPENWEATHER_KEYS.append({"name": "telemetry", "key": k3})

BASE_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
BASE_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

try:
    import streamlit as st
    cache_weather = st.cache_data(ttl=300, show_spinner=False)
except Exception:
    def cache_weather(f):
        return f


def _wmo_to_desc(code: int) -> str:
    c = int(code)
    if c == 0:
        return "Clear Sky"
    if c in (1, 2, 3):
        return "Partly Cloudy"
    if c in (45, 48):
        return "Fog / Mist"
    if 51 <= c <= 67:
        return "Light to Moderate Rain"
    if 80 <= c <= 82:
        return "Rain Showers"
    if c >= 95:
        return "Thunderstorms"
    return "Partly Cloudy"


def _build_agronomic_indicators(temp: float, humidity: float, wind_kmh: float) -> Dict[str, Any]:
    is_heat = temp > 35.0
    is_humid = humidity > 75.0
    is_windy = wind_kmh > 18.0
    return {
        "is_heat_stress": is_heat,
        "is_humidity_disease_risk": is_humid,
        "is_high_wind": is_windy,
        "heat_index_warning": "🔥 High Heat Stress (>35°C)" if is_heat else "✅ Temperature Optimal",
        "fungal_disease_warning": "⚠️ Fungal Blight Risk (>75% RH)" if is_humid else "✅ Disease Risk Low",
    }


@cache_weather
def fetch_seasonal_agromet_summary(lat: float = 21.1458, lon: float = 79.0882, past_days: int = 45) -> Dict[str, Any]:
    """
    Fetches keyless historical + 7-day forecast agrometeorology from Open-Meteo HTTPS API
    to compute observed precipitation, heat-stress days (>38C), GDD (base 10C), ET0, and 24h rain prob.
    """
    try:
        params = {
            "latitude": round(float(lat), 4),
            "longitude": round(float(lon), 4),
            "past_days": max(7, min(92, int(past_days))),
            "forecast_days": 7,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,et0_fao_evapotranspiration,precipitation_probability_max",
            "hourly": "soil_moisture_0_to_7cm",
            "timezone": "auto",
        }
        res = requests.get(OPEN_METEO_URL, params=params, timeout=5)
        if res.status_code == 200:
            data = res.json()
            daily = data.get("daily", {})
            dates = daily.get("time", [])
            t_max = daily.get("temperature_2m_max", [])
            t_min = daily.get("temperature_2m_min", [])
            precip = daily.get("precipitation_sum", [])
            et0 = daily.get("et0_fao_evapotranspiration", [])
            rain_probs = daily.get("precipitation_probability_max", [])

            n_hist = max(1, len(dates) - 7)
            hist_tmax = [float(x) for x in t_max[:n_hist] if x is not None]
            hist_tmin = [float(x) for x in t_min[:n_hist] if x is not None]
            hist_precip = [float(x) for x in precip[:n_hist] if x is not None]
            fc_et0 = [float(x) for x in et0[n_hist:] if x is not None]
            fc_probs = [int(x) for x in rain_probs[n_hist:] if x is not None]

            heat_days = sum(1 for tx in hist_tmax if tx >= 38.0)
            gdd_sum = sum(max(0.0, ((tx + tn) / 2.0) - 10.0) for tx, tn in zip(hist_tmax, hist_tmin))
            obs_rain = sum(hist_precip)
            et0_7d = sum(fc_et0)
            prob_24h = fc_probs[0] if fc_probs else 15

            sm_list = data.get("hourly", {}).get("soil_moisture_0_to_7cm", [])
            valid_sm = [float(x) for x in sm_list if x is not None]
            latest_sm_pct = round(valid_sm[-1] * 100.0, 1) if valid_sm else None

            return {
                "status": "LIVE",
                "source": "Open-Meteo Agromet Archive+Forecast (No API Key Required)",
                "observed_rainfall_window_mm": round(obs_rain, 1),
                "window_days": len(hist_precip),
                "heat_stress_days_observed": int(heat_days),
                "gdd_observed_window": round(gdd_sum, 1),
                "et0_7d_mm": round(et0_7d, 1),
                "rain_prob_24h": int(prob_24h),
                "soil_moisture_0_7cm_pct": latest_sm_pct,
                "lat": round(float(lat), 4),
                "lon": round(float(lon), 4),
            }
    except Exception:
        pass

    return {
        "status": "DEMO / SYNTHETIC",
        "source": "Offline Regional Climatological Estimate (Network Unavailable)",
        "observed_rainfall_window_mm": None,
        "window_days": int(past_days),
        "heat_stress_days_observed": None,
        "gdd_observed_window": None,
        "et0_7d_mm": None,
        "rain_prob_24h": 15,
        "soil_moisture_0_7cm_pct": None,
        "lat": round(float(lat), 4),
        "lon": round(float(lon), 4),
    }


@cache_weather
def fetch_live_current_weather(lat: float = 30.9010, lon: float = 75.8573) -> dict:
    """
    Fetches live current weather via OpenWeatherMap (when key available) or keyless Open-Meteo HTTPS API.
    Falls back cleanly to coordinate-based climatology labeled DEMO / SYNTHETIC when offline.
    """
    for key_info in OPENWEATHER_KEYS:
        key_val = key_info["key"]
        key_name = key_info["name"]
        url = f"{BASE_WEATHER_URL}?lat={lat}&lon={lon}&appid={key_val}&units=metric"
        try:
            res = requests.get(url, timeout=4)
            if res.status_code == 200:
                d = res.json()
                temp = float(d.get("main", {}).get("temp", 28.5))
                humidity = float(d.get("main", {}).get("humidity", 65))
                pressure = int(d.get("main", {}).get("pressure", 1012))
                wind_speed = float(d.get("wind", {}).get("speed", 3.2))
                wind_kmh = round(wind_speed * 3.6, 1)
                clouds = int(d.get("clouds", {}).get("all", 20))
                desc = d.get("weather", [{}])[0].get("description", "clear sky").title()
                location = d.get("name", "Regional Field Station")

                return {
                    "status": "LIVE",
                    "telemetry_source": "OpenWeatherMap API (Live Network)",
                    "active_key_name": key_name,
                    "location": location,
                    "temp_c": temp,
                    "feels_like_c": float(d.get("main", {}).get("feels_like", temp)),
                    "humidity_pct": humidity,
                    "pressure_hpa": pressure,
                    "wind_speed_ms": wind_speed,
                    "wind_speed_kmh": wind_kmh,
                    "cloud_cover_pct": clouds,
                    "rain_mm": float(d.get("rain", {}).get("1h", 0.0)),
                    "description": desc,
                    "icon": d.get("weather", [{}])[0].get("icon", "01d"),
                    "agronomic_indicators": _build_agronomic_indicators(temp, humidity, wind_kmh),
                }
        except Exception:
            continue

    # Keyless live meteorological feed via Open-Meteo
    try:
        om_res = requests.get(
            OPEN_METEO_URL,
            params={
                "latitude": round(float(lat), 4),
                "longitude": round(float(lon), 4),
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,pressure_msl,wind_speed_10m,cloud_cover,precipitation,weather_code",
                "daily": "precipitation_probability_max",
                "forecast_days": 1,
                "timezone": "auto",
            },
            timeout=5,
        )
        if om_res.status_code == 200:
            om = om_res.json()
            cur = om.get("current", {})
            temp = float(cur.get("temperature_2m", 28.5))
            humidity = float(cur.get("relative_humidity_2m", 62))
            wind_kmh = round(float(cur.get("wind_speed_10m", 10.5)), 1)
            clouds = int(cur.get("cloud_cover", 20))
            pressure = int(cur.get("pressure_msl", 1011))
            desc = _wmo_to_desc(cur.get("weather_code", 2))
            prob_list = om.get("daily", {}).get("precipitation_probability_max", [15])
            rain_prob = int(prob_list[0]) if prob_list and prob_list[0] is not None else 15
            return {
                "status": "LIVE",
                "telemetry_source": "Open-Meteo Meteorological API (Live, Keyless)",
                "active_key_name": "open-meteo",
                "location": f"GPS Station ({lat:.2f}°N, {lon:.2f}°E)",
                "temp_c": round(temp, 1),
                "feels_like_c": round(float(cur.get("apparent_temperature", temp)), 1),
                "humidity_pct": round(humidity, 0),
                "pressure_hpa": pressure,
                "wind_speed_ms": round(wind_kmh / 3.6, 1),
                "wind_speed_kmh": wind_kmh,
                "cloud_cover_pct": clouds,
                "rain_mm": float(cur.get("precipitation", 0.0)),
                "rain_prob": rain_prob,
                "description": desc,
                "icon": "02d",
                "agronomic_indicators": _build_agronomic_indicators(temp, humidity, wind_kmh),
            }
    except Exception:
        pass

    # Regional climatological offline fallback
    if 18.0 <= lat <= 21.0 and 73.0 <= lon <= 78.0:
        loc_name = "Deccan Plateau Climatology Normal, Maharashtra"
        f_temp, f_hum, f_wind = 27.8, 68, 11.4
    elif lat >= 28.0 and lon <= 77.0:
        loc_name = "Indo-Gangetic Climatology Normal, Punjab"
        f_temp, f_hum, f_wind = 29.2, 58, 9.2
    elif 14.0 <= lat <= 19.0 and 76.0 <= lon <= 82.0:
        loc_name = "Krishna-Godavari Climatology Normal, AP/Telangana"
        f_temp, f_hum, f_wind = 30.5, 64, 12.0
    else:
        loc_name = "Regional IMD Climatological Normal"
        f_temp, f_hum, f_wind = 28.5, 62, 10.8

    return {
        "status": "DEMO / SYNTHETIC",
        "telemetry_source": "Fallback / Offline Climatological Normal",
        "active_key_name": "Offline Reference",
        "location": loc_name,
        "temp_c": f_temp,
        "feels_like_c": round(f_temp + 0.8, 1),
        "humidity_pct": f_hum,
        "pressure_hpa": 1011,
        "wind_speed_ms": round(f_wind / 3.6, 1),
        "wind_speed_kmh": f_wind,
        "cloud_cover_pct": 20,
        "rain_mm": 0.0,
        "rain_prob": 15,
        "description": "Partly Cloudy (Baseline Normal)",
        "icon": "02d",
        "agronomic_indicators": _build_agronomic_indicators(f_temp, f_hum, f_wind),
    }


@cache_weather
def fetch_live_5day_forecast(lat: float = 30.9010, lon: float = 75.8573) -> List[Dict[str, Any]]:
    """
    Fetches 5-day forecast telemetry via OpenWeatherMap (when configured) or keyless Open-Meteo HTTPS API.
    """
    for key_info in OPENWEATHER_KEYS:
        key_val = key_info["key"]
        url = f"{BASE_FORECAST_URL}?lat={lat}&lon={lon}&appid={key_val}&units=metric"
        try:
            res = requests.get(url, timeout=4)
            if res.status_code == 200:
                data = res.json()
                items = data.get("list", [])
                daily_map = {}
                for item in items:
                    dt_txt = item.get("dt_txt", "").split(" ")[0]
                    if not dt_txt:
                        continue
                    temp = float(item.get("main", {}).get("temp", 25.0))
                    hum = int(item.get("main", {}).get("humidity", 60))
                    wind = float(item.get("wind", {}).get("speed", 3.0))
                    pop = float(item.get("pop", 0.0)) * 100.0
                    desc = item.get("weather", [{}])[0].get("description", "clear").title()

                    if dt_txt not in daily_map:
                        daily_map[dt_txt] = {
                            "date": datetime.strptime(dt_txt, "%Y-%m-%d").strftime("%b %d (%a)"),
                            "temp_max": temp,
                            "temp_min": temp,
                            "humidity": hum,
                            "wind_kmh": round(wind * 3.6, 1),
                            "rain_prob": round(pop, 0),
                            "desc": desc,
                            "source": "LIVE",
                        }
                    else:
                        daily_map[dt_txt]["temp_max"] = max(daily_map[dt_txt]["temp_max"], temp)
                        daily_map[dt_txt]["temp_min"] = min(daily_map[dt_txt]["temp_min"], temp)
                        daily_map[dt_txt]["humidity"] = int((daily_map[dt_txt]["humidity"] + hum) / 2)
                        daily_map[dt_txt]["rain_prob"] = max(daily_map[dt_txt]["rain_prob"], round(pop, 0))

                return list(daily_map.values())[:5]
        except Exception:
            continue

    # Keyless Open-Meteo 5-day daily forecast fallback
    try:
        om_res = requests.get(
            OPEN_METEO_URL,
            params={
                "latitude": round(float(lat), 4),
                "longitude": round(float(lon), 4),
                "daily": "temperature_2m_max,temperature_2m_min,relative_humidity_2m_mean,wind_speed_10m_max,precipitation_probability_max,weather_code",
                "forecast_days": 5,
                "timezone": "auto",
            },
            timeout=5,
        )
        if om_res.status_code == 200:
            daily = om_res.json().get("daily", {})
            times = daily.get("time", [])
            tmax = daily.get("temperature_2m_max", [])
            tmin = daily.get("temperature_2m_min", [])
            rh = daily.get("relative_humidity_2m_mean", [])
            wind = daily.get("wind_speed_10m_max", [])
            pop = daily.get("precipitation_probability_max", [])
            wcode = daily.get("weather_code", [])
            rows = []
            for idx, dt_str in enumerate(times[:5]):
                rows.append({
                    "date": datetime.strptime(dt_str, "%Y-%m-%d").strftime("%b %d (%a)"),
                    "temp_max": round(float(tmax[idx]), 1) if idx < len(tmax) and tmax[idx] is not None else 31.0,
                    "temp_min": round(float(tmin[idx]), 1) if idx < len(tmin) and tmin[idx] is not None else 22.0,
                    "humidity": int(rh[idx]) if idx < len(rh) and rh[idx] is not None else 62,
                    "wind_kmh": round(float(wind[idx]), 1) if idx < len(wind) and wind[idx] is not None else 11.0,
                    "rain_prob": int(pop[idx]) if idx < len(pop) and pop[idx] is not None else 15,
                    "desc": _wmo_to_desc(wcode[idx]) if idx < len(wcode) and wcode[idx] is not None else "Partly Cloudy",
                    "source": "LIVE (Open-Meteo)",
                })
            if rows:
                return rows
    except Exception:
        pass

    now = datetime.now()
    return [
        {"date": (now + timedelta(days=1)).strftime("%b %d (%a)"), "temp_max": 33.5, "temp_min": 23.5, "humidity": 62, "wind_kmh": 11.5, "rain_prob": 15, "desc": "Partly Cloudy", "source": "DEMO / SYNTHETIC"},
        {"date": (now + timedelta(days=2)).strftime("%b %d (%a)"), "temp_max": 34.0, "temp_min": 24.0, "humidity": 65, "wind_kmh": 13.0, "rain_prob": 25, "desc": "Scattered Clouds", "source": "DEMO / SYNTHETIC"},
        {"date": (now + timedelta(days=3)).strftime("%b %d (%a)"), "temp_max": 32.5, "temp_min": 22.5, "humidity": 74, "wind_kmh": 16.5, "rain_prob": 55, "desc": "Light Rain / Shower", "source": "DEMO / SYNTHETIC"},
        {"date": (now + timedelta(days=4)).strftime("%b %d (%a)"), "temp_max": 31.0, "temp_min": 22.0, "humidity": 78, "wind_kmh": 14.0, "rain_prob": 45, "desc": "Passing Thundershowers", "source": "DEMO / SYNTHETIC"},
        {"date": (now + timedelta(days=5)).strftime("%b %d (%a)"), "temp_max": 33.0, "temp_min": 23.5, "humidity": 60, "wind_kmh": 10.5, "rain_prob": 10, "desc": "Mostly Sunny", "source": "DEMO / SYNTHETIC"},
    ]


if __name__ == "__main__":
    print("Testing Meteorological & Agromet Service...")
    cw = fetch_live_current_weather(21.1458, 79.0882)
    print("Current:", cw.get("status"), "|", cw.get("telemetry_source"), "| Temp:", cw.get("temp_c"), "C")
    ag = fetch_seasonal_agromet_summary(21.1458, 79.0882)
    print("Seasonal Agromet:", ag.get("status"), "| Rain 45d:", ag.get("observed_rainfall_window_mm"), "mm | Heat Days:", ag.get("heat_stress_days_observed"))
