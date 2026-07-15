"""旅游规划助手 — Gradio 版本"""
import gradio as gr
import requests
from openai import OpenAI

from config import MOONSHOT_API_KEY, MOONSHOT_BASE_URL, MOONSHOT_MODEL, BAIDU_MAP_AK
from data import CITY_COORDS, CITY_LANDMARKS, CITY_LIST, WEATHER_ICON_MAP
from map_html import generate_map_html

# ==================== AI 客户端 ====================

client = OpenAI(api_key=MOONSHOT_API_KEY, base_url=MOONSHOT_BASE_URL)

SYSTEM_BASE = "你是一个专业的旅游规划助手，专门帮助用户规划旅行行程、推荐景点、提供交通和住宿建议。回答请简洁实用，控制在 300 字以内。"

# ==================== 天气 ====================

WEATHER_CODE_MAP = {
    0: "晴", 1: "晴", 2: "多云", 3: "阴", 45: "雾", 48: "雾",
    51: "小雨", 53: "小雨", 55: "小雨", 61: "中雨", 63: "中雨", 65: "大雨",
    71: "小雪", 73: "小雪", 75: "大雪", 80: "阵雨", 81: "阵雨", 82: "雷阵雨",
    95: "雷阵雨", 96: "雷阵雨", 99: "雷阵雨",
}

def get_weather(city: str) -> dict:
    if city not in CITY_COORDS: return {"error": f"暂不支持「{city}」"}
    lat, lon = CITY_COORDS[city]
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&daily=temperature_2m_max,temperature_2m_min,weathercode&timezone=Asia/Shanghai&forecast_days=5"
        r = requests.get(url, timeout=10); r.raise_for_status()
        d = r.json()
        cur = d.get("current_weather", {})
        daily = d.get("daily", {})
        result = {"city": city, "temp": cur.get("temperature", "--"),
                  "weather_type": WEATHER_CODE_MAP.get(cur.get("weathercode"), "未知"),
                  "wind_speed": cur.get("windspeed", "--"), "forecast": []}
        for i in range(min(5, len(daily.get("time", [])))):
            result["forecast"].append({
                "date": daily["time"][i],
                "high": f"{daily.get('temperature_2m_max', [])[i]}℃",
                "low": f"{daily.get('temperature_2m_min', [])[i]}℃",
                "type": WEATHER_CODE_MAP.get(daily.get("weathercode", [])[i], "未知"),
            })
        return result
    except Exception as e:
        return {"error": str(e)}


def weather_md(city: str) -> str:
    """返回天气 Markdown 字符串"""
    if not city or city not in CITY_COORDS:
        return "*请先选择目的地*"
    wd = get_weather(city)
    if "error" in wd:
        return f"⚠️ {wd['error']}"
    icon = WEATHER_ICON_MAP.get(wd["weather_type"], "🌤️")
    lines = [
        f"## {icon} {city} 天气",
        f"🌡️ **{wd['temp']}℃** | {wd['weather_type']} | 💨 {wd['wind_speed']} km/h",
        "",
        "**未来5天**",
    ]
    for d in wd["forecast"]:
        di = WEATHER_ICON_MAP.get(d["type"], "🌤️")
        lines.append(f"- {di} {d['date'][5:]} {d['type']} {d['low']}~{d['high']}")
    return "\n".join(lines)


def landmarks_md(city: str) -> str:
    """返回景点 Markdown 列表"""
    if not city or city not in CITY_LANDMARKS:
        return ""
    lines = ["### 📌 必去景点"]
    for name, _, _ in CITY_LANDMARKS[city]:
        lines.append(f"- {name}")
    return "\n".join(lines)


# ==================== AI 对话 ====================

def chat_fn(message, history):
    """处理聊天，返回生成器 (yield 新 messages)"""
    msgs = [{"role": "system", "content": SYSTEM_BASE}]
    for h in (history or []):
        if h[0]: msgs.append({"role": "user", "content": h[0]})
        if h[1]: msgs.append({"role": "assistant", "content": h[1]})
    msgs.append({"role": "user", "content": message})

    try:
        resp = client.chat.completions.create(model=MOONSHOT_MODEL, messages=msgs)
        reply = resp.choices[0].message.content
    except Exception as e:
        reply = f"出错了：{e}"

    # 返回新 history
    new_history = (history or []) + [[message, reply]]
    return new_history


# ==================== 城市切换处理 ====================

def on_city_change(city):
    """城市切换时更新天气和地图"""
    w = weather_md(city)
    lm = landmarks_md(city)
    m = generate_map_html(city) if city else "<p style='text-align:center;color:#666;padding:100px;'>请选择目的地</p>"
    return w, lm, m


def on_landmark_click(city, landmark_name):
    """点击景点时聚焦地图"""
    if not city or city not in CITY_LANDMARKS:
        return None
    for name, la, ln in CITY_LANDMARKS[city]:
        if name == landmark_name:
            return generate_map_html(city, focus_name=name, focus_lat=la, focus_lng=ln)
    return None


# ==================== 搜索链接 ====================

import urllib.parse

def search_url(city: str, kw: str) -> str:
    return f"https://map.baidu.com/search/{urllib.parse.quote(f'{city}{kw}')}"

def dir_url(o: str, d: str) -> str:
    return f"https://map.baidu.com/dir/{urllib.parse.quote(o)}/{urllib.parse.quote(d)}"


# ==================== 构建 Gradio 界面 ====================

with gr.Blocks(title="旅游规划助手") as demo:
    gr.Markdown("# ✈️ 旅游规划助手")
    gr.Markdown("选择目的地 → 查看地图和天气 → 与 AI 规划行程")

    with gr.Row():
        # --- 左侧：侧边栏 ---
        with gr.Column(scale=1, min_width=280):
            city_dd = gr.Dropdown(
                choices=CITY_LIST, label="📍 目的地", value=None,
                interactive=True, allow_custom_value=False,
            )
            weather_display = gr.Markdown("*请先选择目的地*")
            landmarks_display = gr.Markdown("")

            # 景点按钮（动态）
            with gr.Group(visible=False) as lm_group:
                gr.Markdown("### 🔍 周边搜索")
                poi_type = gr.Dropdown(
                    choices=["景点", "酒店", "美食", "购物", "交通"],
                    value="景点", label="搜索类型",
                )
                search_link = gr.Markdown()
                gr.Markdown("### 📌 点击景点定位到地图")
                lm_buttons = []

                for i in range(8):  # 最多8个景点
                    btn_name = gr.State("")
                    btn = gr.Button("", visible=False, size="sm")
                    lm_buttons.append((btn_name, btn))

            gr.Markdown("### 🚗 路线规划")
            with gr.Row():
                origin_city = gr.Dropdown(
                    choices=[""] + CITY_LIST, value="", label="出发地",
                    allow_custom_value=False,
                )
                dest_city = gr.Dropdown(
                    choices=[""] + CITY_LIST, value="", label="目的地",
                    allow_custom_value=False,
                )
            route_link = gr.Markdown()

            gr.Markdown("---")
            gr.Markdown("💡 选目的地 → 看地图 → 天气自动加载 → AI 规划")

        # --- 右侧：地图 + 聊天 ---
        with gr.Column(scale=2):
            map_display = gr.HTML(
                "<p style='text-align:center;color:#666;padding:100px;'>请选择目的地</p>"
            )

            gr.Markdown("### 💬 AI 旅行顾问")
            chatbot = gr.ChatInterface(
                fn=chat_fn,
                chatbot=gr.Chatbot(height=400),
                textbox=gr.Textbox(placeholder="输入旅行需求，如：帮我规划杭州3日游"),
            )

    # --- 事件绑定 ---

    # 城市切换 → 更新天气、景点、地图
    city_dd.change(
        fn=on_city_change, inputs=[city_dd],
        outputs=[weather_display, landmarks_display, map_display],
    )

    # POI 类型变化 → 更新搜索链接
    def update_search(city, ptype):
        if not city: return ""
        return f"[🔗 在百度地图搜索{city}{ptype}]({search_url(city, ptype)})"
    poi_type.change(
        fn=update_search, inputs=[city_dd, poi_type], outputs=[search_link],
    )

    # 路线规划
    def update_route(origin, dest):
        if not origin or not dest: return ""
        return f"[🔗 从{origin}到{dest}路线规划]({dir_url(origin, dest)})"
    origin_city.change(
        fn=update_route, inputs=[origin_city, dest_city], outputs=[route_link],
    )
    dest_city.change(
        fn=update_route, inputs=[origin_city, dest_city], outputs=[route_link],
    )

    # 景点按钮
    for btn_name_state, btn_comp in lm_buttons:
        btn_comp.click(
            fn=on_landmark_click, inputs=[city_dd, btn_name_state],
            outputs=[map_display],
        )

    # 城市变化时更新景点按钮
    def update_landmark_buttons(city):
        updates = []
        landmarks = CITY_LANDMARKS.get(city, [])
        for i, (btn_name_state, btn_comp) in enumerate(lm_buttons):
            if i < len(landmarks):
                name = landmarks[i][0]
                updates.extend([
                    gr.update(value=name, visible=True),  # btn_name_state
                    gr.update(value=f"📍 {name}", visible=True),  # button
                ])
            else:
                updates.extend([
                    gr.update(value="", visible=False),
                    gr.update(value="", visible=False),
                ])
        return updates

    output_lm_components = []
    for ns, btn in lm_buttons:
        output_lm_components.append(ns)
        output_lm_components.append(btn)

    city_dd.change(
        fn=update_landmark_buttons, inputs=[city_dd],
        outputs=output_lm_components,
    )

    # 城市切换时也更新搜索链接
    city_dd.change(
        fn=update_search, inputs=[city_dd, poi_type], outputs=[search_link],
    )


if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        css="""
            .gradio-container { max-width: 100% !important; }
            footer { display: none !important; }
        """,
    )
