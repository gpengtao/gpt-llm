# LangGraph Hello World Demo

仓库总览与依赖安装见 [`../README.md`](../README.md)。

## 运行方式

```bash
# 1. 在仓库根目录已创建并激活虚拟环境
cd /path/to/gpt-llm
source .venv/bin/activate

# 2. 设置 DeepSeek 环境变量（终端示例）
export DEEPSEEK_API_KEY='你的密钥'
# 可选：export LLM_MODEL='deepseek-v4-flash'

# 3. 进入本目录并运行
cd 01-langgraph-hello-world
python demo.py
```

在 **PyCharm / Cursor** 等 IDE 中运行时，若读不到 shell 配置，请在 Run Configuration 的 **Environment variables** 里添加 `DEEPSEEK_API_KEY`（及可选的 `LLM_MODEL`）。

## 图结构

```
[START]
  │
  ▼
call_model  ← 调 LLM（带工具定义）
  │
  ├── LLM 要调工具? ──▶ call_tools ──┐
  │                                  │（把工具结果追加到 messages）
  └── 不需要 ──────────────────────▶ [END]
                                     ▲
                                     └── call_tools 完成后回 call_model
```

这就是 **ReAct 循环**：

`Thought → Action（Tool） → Observation → Thought → ...`

运行 `demo.py` 时若启用了 `show_graph(app)`，会在本目录生成 `graph.png`（依赖 `playwright`，需可执行 `playwright install chromium`）。

## 核心概念速查

| 概念 | 代码位置 | 作用 |
|------|---------|------|
| `AgentState` (TypedDict) | `class AgentState` | 图里流转的共享数据结构 |
| `add_messages` (reducer) | `Annotated[list, add_messages]` | 让 `messages` 做追加合并，而不是整表覆盖 |
| Node | `call_model` / `call_tools` | 读当前 state，返回**要更新的字段**（部分 dict），由 LangGraph merge |
| 条件边 | `add_conditional_edges` | 根据 state 动态决定下一个节点 |
| 固定边 | `add_edge` | 永远走这条路 |
| `tool_calls` | `last_message.tool_calls` | LLM 输出的工具调用请求（由你的代码执行） |
| `tool_call_id` | `ToolMessage(tool_call_id=...)` | 工具结果与 LLM 请求一一对应 |
| `llm_calls` | `int`，无 reducer | 在节点里读旧值 `+1` 后写回，用于统计 LLM 调用次数 |

## 扩展方向（下一步可以改的点）

1. **加 Checkpointer**：`graph.compile(checkpointer=SqliteSaver(...))` → 支持断点续跑
2. **加 Store**：跨会话记忆（见 LangGraph Memory 文档）
3. **Multi-Agent**：把 `call_model` 换成 Supervisor，工具侧拆成多个专能 Agent
4. **Interrupt**：`graph.compile(interrupt_before=["call_tools"])` → 工具调用前人工确认
