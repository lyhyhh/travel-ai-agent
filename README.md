# 旅游规划助手

选一个城市、说清想去几天，生成行程，并配上真实天气、景点地图和可导出的行程文本。

![](系统三层架构示意图.png)

## 做什么

| 能力 | 实现 |
|------|------|
| 行程生成 | 大模型（Moonshot / Kimi，`moonshot-v1-8k`）按城市、天数、偏好出计划 |
| 天气预报 | Open-Meteo 免费接口，当前天气 + 未来 5 天，免 Key |
| 景点地图 | 百度地图 JS API，按城市中心和景点列表打点，支持聚焦单个景点 |
| 实用链接 | 一键跳转搜索、路线查询 |
| 行程导出 | 导出为纯文本，方便复制到备忘录 |

同一套后端逻辑有两个界面入口：

- `travel_assistant.py` — Streamlit 版，侧边栏选城市和天数
- `app_gradio.py` — Gradio 版，对话式

## 技术栈

- Python 3.10+
- Streamlit / Gradio（二选一）
- OpenAI SDK 调 Moonshot 接口
- requests、python-dotenv
- 百度地图 Web JS API（前端 map_html.py 生成内嵌地图）
- Open-Meteo（天气，免 Key）

## 文件说明

```
travel-ai-agent/
├── travel_assistant.py   # Streamlit 入口
├── app_gradio.py         # Gradio 入口
├── config.py             # 读 .env 的 API 配置
├── weather.py            # 天气查询与摘要
├── map_html.py           # 生成百度地图 HTML
├── data.py               # 城市坐标、景点、天气图标映射
├── utils.py              # 系统提示词、AI 调用、导出、链接拼接
├── .env.example
└── requirements.txt
```

## 运行

```bash
git clone https://github.com/lyhyhh/travel-ai-agent.git
cd travel-ai-agent

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env：
#   MOONSHOT_API_KEY=你的 Kimi Key
#   BAIDU_MAP_AK=你的百度地图浏览器端 AK

# Streamlit 版
streamlit run travel_assistant.py
# 或 Gradio 版
python app_gradio.py      # http://localhost:7860
```

## 已知不足

- 城市和景点来自 `data.py` 里的静态表，只覆盖部分城市，不是动态检索。
- 行程内容由大模型生成，未做事实核查；地图只负责打点，不含真实路径规划。
- 没有做自动化测试。
