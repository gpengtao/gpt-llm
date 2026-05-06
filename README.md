# gpt-llm

LLM / LangGraph 学习与实验仓库，按子目录拆分不同主题。

## 目录

| 模块 | 说明 |
|------|------|
| [01-langgraph-hello-world](./01-langgraph-hello-world/README.md) | LangGraph 入门：State、Node、条件边、ReAct + 工具调用 |

## 环境

```bash
cd /path/to/gpt-llm
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

本仓库示例默认使用 **DeepSeek API**（`langchain-deepseek`）。在终端或 IDE Run Configuration 中设置：

- `DEEPSEEK_API_KEY` — 在 [DeepSeek 开放平台](https://platform.deepseek.com) 创建
- `LLM_MODEL`（可选）— 默认 `deepseek-v4-flash`；`demo.py` 里已对 V4 Flash 关闭思考模式以支持工具调用

子模块的详细运行步骤与概念说明见对应目录下的 **README**。
