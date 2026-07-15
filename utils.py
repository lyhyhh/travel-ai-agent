import urllib.parse
import time
import streamlit as st
from data import CITY_LIST


def search_url(city: str, kw: str) -> str:
    return f"https://map.baidu.com/search/{urllib.parse.quote(f'{city}{kw}')}"


def dir_url(origin: str, dest: str) -> str:
    return f"https://map.baidu.com/dir/{urllib.parse.quote(origin)}/{urllib.parse.quote(dest)}"


def detect_city(text: str) -> str:
    for city in CITY_LIST:
        if city in text:
            return city
    return ""


def build_system_context(travel_city: str, weather_txt: str) -> str:
    from config import MOONSHOT_MODEL  # noqa: F811

    ctx = "你是一个专业的旅游规划助手，专门帮助用户规划旅行行程、推荐景点、提供交通和住宿建议。"
    ctx += f"\n\n用户当前正在规划去**{travel_city}**的旅行"
    if weather_txt:
        ctx += f"，当地天气：{weather_txt}"
    ctx += "。请围绕这个目的地提供专业建议。"
    return ctx


def call_ai(client, messages, retries=3):
    last_error = None
    for attempt in range(retries):
        try:
            from config import MOONSHOT_MODEL

            resp = client.chat.completions.create(
                model=MOONSHOT_MODEL,
                messages=messages,
                timeout=30,
            )
            return resp.choices[0].message.content
        except Exception as e:
            last_error = e
            if attempt < retries - 1:
                time.sleep(1 * (attempt + 1))
                continue
    raise last_error


def export_trip_as_text(messages: list) -> str:
    lines = ["=" * 50, "  旅游规划助手 - 行程导出", "=" * 50, ""]
    for msg in messages:
        role = msg["role"]
        content = msg.get("content", "")
        if role == "system":
            continue
        label = "🧑 你" if role == "user" else "🤖 AI 顾问"
        lines.append(f"{label}:")
        lines.append(content)
        lines.append("")
    lines.append("=" * 50)
    lines.append(f"导出时间: {time.strftime('%Y-%m-%d %H:%M')}")
    return "\n".join(lines)


def init_session_state():
    defaults = {
        "messages": [{"role": "system", "content": "你是一个专业的旅游规划助手，专门帮助用户规划旅行行程、推荐景点、提供交通和住宿建议。"}],
        "weather_cache": {},
        "focus_landmark": None,
        "prev_city": "",
        "saved_trips": {},
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def is_mobile():
    params = st.query_params
    return params.get("mobile", "").lower() == "true"
