import streamlit as st
from openai import OpenAI

from config import MOONSHOT_API_KEY, MOONSHOT_BASE_URL
from data import CITY_COORDS, CITY_LANDMARKS, CITY_LIST, WEATHER_ICON_MAP
from weather import get_weather, weather_summary
from map_html import generate_map_html
from utils import (
    search_url,
    dir_url,
    build_system_context,
    call_ai,
    export_trip_as_text,
    init_session_state,
)

st.set_page_config(page_title="旅游规划助手", page_icon="✈️", layout="wide")

init_session_state()


@st.cache_resource
def get_client():
    return OpenAI(
        api_key=MOONSHOT_API_KEY,
        base_url=MOONSHOT_BASE_URL,
    )


client = get_client()

# ==================== 侧边栏 ====================

with st.sidebar:
    st.title("✈️ 旅游规划助手")
    st.caption("选目的地，自动加载一切")

    travel_city = st.selectbox(
        "📍 目的地",
        options=[""] + CITY_LIST,
        key="travel_city",
        placeholder="选择你要去的城市",
    )

    if travel_city and travel_city != st.session_state.prev_city:
        st.session_state.prev_city = travel_city
        with st.spinner(f"加载 {travel_city} 天气..."):
            wd = get_weather(travel_city)
            st.session_state.weather_cache[travel_city] = wd
        ws = weather_summary(wd) if "error" not in wd else ""
        context = build_system_context(travel_city, ws)
        st.session_state.messages = [{"role": "system", "content": context}]
        st.rerun()

    if not travel_city:
        st.info("👆 先选择目的地，天气和地图会自动加载")
    else:
        # --- 天气卡片 ---
        wd = st.session_state.weather_cache.get(travel_city, {})
        if "error" in wd:
            st.warning(f"⚠️ 天气加载失败：{wd['error']}")
        elif wd:
            wt = wd.get("weather_type", "未知")
            icon = WEATHER_ICON_MAP.get(wt, "🌤️")
            st.subheader(f"{icon} {travel_city}天气")
            c1, c2 = st.columns(2)
            c1.metric("温度", f"{wd['temp']}℃")
            c2.metric("天气", wt)
            st.caption(f"💨 风速：{wd['wind_speed']} km/h")
            if wd.get("forecast"):
                with st.expander("📅 5天预报", expanded=False):
                    for d in wd["forecast"]:
                        di = WEATHER_ICON_MAP.get(d["type"], "🌤️")
                        st.write(
                            f"{di} **{d['date'][5:]}** {d['type']} {d['low']}~{d['high']}"
                        )

        # --- 快速操作 ---
        st.divider()
        st.subheader("⚡ 快速操作")
        cq1, cq2 = st.columns(2)
        with cq1:
            if st.button("🗺️ 地图全景", use_container_width=True):
                st.session_state.focus_landmark = None
                st.rerun()
        with cq2:
            if st.button("🤖 AI规划行程", use_container_width=True):
                ws = weather_summary(wd) if wd and "error" not in wd else ""
                msg = f"请帮我规划{travel_city}的旅行行程"
                if ws:
                    msg += f"。当地天气：{ws}"
                st.session_state.messages.append({"role": "user", "content": msg})
                try:
                    reply = call_ai(client, st.session_state.messages)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.session_state.messages.append({"role": "assistant", "content": f"AI 服务暂时不可用：{e}"})
                st.rerun()

        # --- 必去景点 ---
        if travel_city in CITY_LANDMARKS:
            st.divider()
            st.subheader("📌 必去景点")
            for name, la, ln in CITY_LANDMARKS[travel_city]:
                cb1, cb2 = st.columns([3, 1])
                with cb1:
                    if st.button(
                        f"📍 {name}",
                        key=f"l_{travel_city}_{name}",
                        use_container_width=True,
                    ):
                        st.session_state.focus_landmark = {
                            "name": name,
                            "lat": la,
                            "lng": ln,
                        }
                        st.rerun()
                with cb2:
                    st.markdown(
                        f"[🔗]({search_url(travel_city, name)})",
                        help="在百度地图中查看",
                    )

        # --- 周边搜索 ---
        st.divider()
        st.subheader("🔍 周边搜索")
        poi = st.selectbox(
            "类型",
            ["景点", "酒店", "美食", "购物", "交通"],
            key="poi_type",
            label_visibility="collapsed",
        )
        st.markdown(f"[🔗 搜{travel_city}{poi}]({search_url(travel_city, poi)})")

        # --- 路线规划 ---
        st.divider()
        st.subheader("🚗 路线规划")
        o_city = st.selectbox(
            "出发地",
            options=[""] + CITY_LIST,
            key="origin",
            placeholder="选择出发城市",
            label_visibility="collapsed",
        )
        if o_city:
            st.markdown(
                f"→ [从{o_city}到{travel_city}]({dir_url(o_city, travel_city)})"
            )

        # --- 保存行程 ---
        st.divider()
        st.subheader("💾 行程管理")
        user_msgs = [
            m
            for m in st.session_state.messages
            if m["role"] in ("user", "assistant")
        ]
        if user_msgs:
            if st.button("📥 保存当前行程", use_container_width=True):
                trip_name = f"{travel_city} - {len(st.session_state.saved_trips) + 1}"
                st.session_state.saved_trips[trip_name] = list(
                    st.session_state.messages
                )
                st.success(f"已保存：「{trip_name}」")
                st.rerun()

            export_text = export_trip_as_text(st.session_state.messages)
            st.download_button(
                label="📄 导出行程 (TXT)",
                data=export_text,
                file_name=f"行程_{travel_city}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        if st.session_state.saved_trips:
            with st.expander(f"📂 已保存行程 ({len(st.session_state.saved_trips)})"):
                for name in st.session_state.saved_trips:
                    c1, c2, c3 = st.columns([3, 1, 1])
                    with c1:
                        if st.button(
                            f"📋 {name}",
                            key=f"load_{name}",
                            use_container_width=True,
                        ):
                            st.session_state.messages = list(
                                st.session_state.saved_trips[name]
                            )
                            st.rerun()
                    with c2:
                        trip_text = export_trip_as_text(
                            st.session_state.saved_trips[name]
                        )
                        st.download_button(
                            label="💾",
                            data=trip_text,
                            file_name=f"{name}.txt",
                            mime="text/plain",
                            key=f"dl_{name}",
                            help="下载此行程",
                        )
                    with c3:
                        if st.button(
                            "🗑️", key=f"del_{name}", help="删除此行程"
                        ):
                            del st.session_state.saved_trips[name]
                            st.rerun()

    # --- 设置 ---
    st.divider()
    st.subheader("⚙️ 设置")
    if st.button("🗑️ 清空对话", use_container_width=True):
        ctx = (
            build_system_context(travel_city, "")
            if travel_city
            else "你是一个专业的旅游规划助手，专门帮助用户规划旅行行程、推荐景点、提供交通和住宿建议。"
        )
        st.session_state.messages = [{"role": "system", "content": ctx}]
        st.rerun()


# ==================== 主界面 ====================

col_map, col_chat = st.columns([1.2, 1])

with col_map:
    if travel_city:
        focus = st.session_state.focus_landmark
        if focus:
            st.caption(f"📍 已定位 **{focus['name']}**")
            map_html = generate_map_html(
                travel_city,
                focus_name=focus["name"],
                focus_lat=focus["lat"],
                focus_lng=focus["lng"],
            )
            st.session_state.focus_landmark = None
        else:
            st.caption(f"🗺️ **{travel_city}** — 拖拽/缩放地图，点击景点标记查看详情")
            map_html = generate_map_html(travel_city)
        st.components.v1.html(map_html, height=520, scrolling=False)
    else:
        st.info("👈 在侧边栏选择目的地，地图将自动加载")

with col_chat:
    st.caption("💬 AI 旅行顾问")
    chat_container = st.container(height=450)
    with chat_container:
        for msg in st.session_state.messages:
            if msg["role"] == "system":
                continue
            avatar = "user" if msg["role"] == "user" else "assistant"
            with st.chat_message(avatar):
                st.write(msg["content"])

    prompt = "请输入旅行需求" if travel_city else "请先在侧边栏选择目的地"
    user_input = st.chat_input(prompt)

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.spinner("🤔 正在思考..."):
            try:
                reply = call_ai(client, st.session_state.messages)
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                st.session_state.messages.append({"role": "assistant", "content": f"AI 服务暂时不可用：{e}"})
        st.rerun()
