# LangGraph Hello World Demo

## 运行方式

```bash
# 1. 进入目录
cd 01-langgraph-hello-world

# 2. 复制并填入你的 OpenAI Key
cp .env.example .env
# 编辑 .env，把 sk-your-key-here 替换成真实 key

# 3. 激活虚拟环境（在 gpt-llm 根目录下建的）
source ../.venv/bin/activate

# 4. 运行
python demo.py
```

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

## 核心概念速查

| 概念 | 代码位置 | 作用 |
|------|---------|------|
| `State` (TypedDict) | `class State` | 图里流转的共享数据结构 |
| `add_messages` (reducer) | `Annotated[list, add_messages]` | 让 messages 字段做 append 而不是覆盖 |
| Node | `call_model` / `call_tools` 函数 | 图里的工作单元，读 state 返回更新 |
| 条件边 | `add_conditional_edges` | 根据 state 动态决定下一个节点 |
| 固定边 | `add_edge` | 永远走这条路 |
| `tool_calls` | `last_message.tool_calls` | LLM 输出的工具调用请求（LLM 不执行，你的代码执行） |
| `tool_call_id` | `ToolMessage(tool_call_id=...)` | 把工具结果和 LLM 请求对应起来 |

## 扩展方向（下一步可以改的点）

1. **加 Checkpointer**：`graph.compile(checkpointer=SqliteSaver(...))` → 支持断点续跑
2. **加 Store**：跨会话记忆（见 LangGraph Memory 笔记）
3. **换成 Multi-Agent**：把 call_model 节点换成 Supervisor，call_tools 节点换成多个专能 Agent
4. **加 Interrupt**：`graph.compile(interrupt_before=["call_tools"])` → 工具调用前人工确认
