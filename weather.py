import requests
import streamlit as st
from data import CITY_COORDS, WEATHER_CODE_MAP, CITY_LIST


@st.cache_data(ttl=600, show_spinner=False)
def get_weather(city: str) -> dict:
    if city not in CITY_COORDS:
        return {"error": f"暂不支持「{city}」"}
    lat, lon = CITY_COORDS[city]
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current_weather=true"
            f"&daily=temperature_2m_max,temperature_2m_min,weathercode"
            f"&timezone=Asia/Shanghai&forecast_days=5"
        )
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        d = r.json()
        cur = d.get("current_weather", {})
        daily = d.get("daily", {})

        result = {
            "city": city,
            "temp": cur.get("temperature", "--"),
            "weather_type": WEATHER_CODE_MAP.get(cur.get("weathercode"), "未知"),
            "wind_speed": cur.get("windspeed", "--"),
            "forecast": [],
        }
        days = min(5, len(daily.get("time", [])))
        for i in range(days):
            result["forecast"].append({
                "date": daily["time"][i],
                "high": f"{daily.get('temperature_2m_max', [])[i]}℃",
                "low": f"{daily.get('temperature_2m_min', [])[i]}℃",
                "type": WEATHER_CODE_MAP.get(daily.get("weathercode", [])[i], "未知"),
            })
        return result
    except requests.exceptions.Timeout:
        return {"error": "天气服务请求超时，请稍后重试"}
    except requests.exceptions.ConnectionError:
        return {"error": "网络连接失败，请检查网络后重试"}
    except requests.exceptions.HTTPError as e:
        return {"error": f"天气服务异常 (HTTP {e.response.status_code})"}
    except Exception as e:
        return {"error": f"获取天气数据失败: {str(e)}"}


def weather_summary(wd: dict) -> str:
    if "error" in wd:
        return ""
    w = wd.get("forecast", [])
    if not w:
        return f"当前{wd['temp']}℃，{wd['weather_type']}"
    return f"当前{wd['temp']}℃，{wd['weather_type']}，未来{w[0]['type']} {w[0]['low']}~{w[0]['high']}"
