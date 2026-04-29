"""
LangGraph Hello World Demo
==========================

演示 LangGraph 的三个核心概念：
  1. State    —— 图里流转的数据结构（共享黑板）
  2. Node     —— 普通 Python 函数，读 state、干活、返回要更新的字段
  3. Edge     —— 固定边 / 条件边，决定执行完当前节点后去哪里

图结构（本 Demo）：

  [START]
    │
    ▼
  call_model       ← 调 LLM，把 response 追加到 messages
    │
    ├── 有 tool_calls? ──▶ call_tools ──┐
    │                                   │
    └── 没有 ──────────────────────────▶ [END]
                                        ▲
                                        │
                              call_tools 完成后回来

这就是标准的 ReAct 循环：
  Thought（LLM 推理）→ Action（Tool 调用）→ Observation（结果回喂）→ 再 Thought ...
"""

import os
from typing import Annotated
from typing import TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_deepseek import ChatDeepSeek
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages


# ─────────────────────────────────────────
# 1. State 定义
#    TypedDict 里的每个字段就是图里的"共享黑板"
#    Annotated[list, add_messages] 这行的含义：
#    - list            → messages 是一个列表
#    - add_messages    → LangGraph 的 reducer 函数：每次更新时 append 而不是覆盖
#      （这样多个节点分别往 messages 里加内容不会互相覆盖）
# ─────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    llm_calls: int


# ─────────────────────────────────────────
# 2. Tools 定义
#    工具是 Agent 能"走出去"做的动作
#    LLM 本身不执行工具，只输出 tool_calls；
#    我们的代码负责真正执行
# ─────────────────────────────────────────
@tool
def get_weather(city: str) -> str:
    """查询指定城市的当前天气"""
    # 真实项目里这里调天气 API，这里 mock 一个返回
    weather_data = {
        "北京": "晴，气温 22°C，东风 3 级",
        "上海": "多云，气温 25°C，南风 2 级",
        "深圳": "小雨，气温 28°C，东南风 4 级",
    }
    return weather_data.get(city, f"{city} 的天气数据暂时无法获取")


@tool
def calculate(expression: str) -> str:
    """计算一个数学表达式，例如 '2 + 3 * 4'"""
    try:
        result = eval(expression, {"__builtins__": {}})  # noqa: S307
        return f"{expression} = {result}"
    except Exception as e:
        return f"计算失败：{e}"


tools = [get_weather, calculate]
tools_by_name = {t.name: t for t in tools}

llm = ChatDeepSeek(
    model=os.getenv("LLM_MODEL", "deepseek-v4-flash"),
    temperature=0,
    extra_body={"thinking": {"type": "disabled"}},
)
llm_with_tools = llm.bind_tools(tools)


def call_model(state: AgentState) -> dict:
    """Node 1：调 LLM，把回复追加到 messages

    返回值是 dict 而不是完整的 AgentState：
    节点只需要返回"要更新的字段"，LangGraph 负责 merge 回完整 state。
    - 有 reducer 的字段（messages）→ 调 add_messages 合并
    - 无 reducer 的字段（llm_calls）→ 直接覆盖
    - 未出现的字段              → 保持不变
    """
    print("\n🤖 [call_model] 调用 LLM...")
    response: AIMessage = llm_with_tools.invoke(state["messages"])
    if response.tool_calls:
        print(f"   LLM 决定调工具：{[tc['name'] for tc in response.tool_calls]}")
    else:
        print(f"   LLM 直接回答：{response.content[:60]}...")
    return {
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }


def call_tools(state: AgentState) -> dict:
    """Node 2：执行工具，把结果追加到 messages"""
    print("\n🔧 [call_tools] 执行工具...")
    last_message: AIMessage = state["messages"][-1]
    tool_results = []
    for tool_call in last_message.tool_calls:
        tool_fn = tools_by_name[tool_call["name"]]
        result = tool_fn.invoke(tool_call["args"])
        print(f"   工具 {tool_call['name']}({tool_call['args']}) → {result}")
        tool_results.append(ToolMessage(
            content=str(result),
            tool_call_id=tool_call["id"],
        ))
    return {"messages": tool_results}


def should_continue(state: AgentState) -> str:
    last_message: AIMessage = state["messages"][-1]
    return "tools" if last_message.tool_calls else END


# ─────────────────────────────────────────
# 3. 组装图
# ─────────────────────────────────────────
def build_graph():
    graph_builder = StateGraph(AgentState)

    # 添加节点
    graph_builder.add_node("call_model", call_model)
    graph_builder.add_node("call_tools", call_tools)

    # 设置入口
    graph_builder.set_entry_point("call_model")

    graph_builder.add_conditional_edges(
        "call_model",
        should_continue,
        {"tools": "call_tools", END: END},
    )

    graph_builder.add_edge("call_tools", "call_model")

    return graph_builder.compile()


# ─────────────────────────────────────────
# 7. 运行
# ─────────────────────────────────────────
def chat(agent, user_input: str) -> str:
    print(f"\n{'=' * 60}")
    print(f"用户：{user_input}")
    print("=" * 60)

    final_state = agent.invoke({"messages": [
        SystemMessage(content="你是 DeepSeek，由深度求索（DeepSeek）公司开发的 AI 助手。"),
        HumanMessage(content=user_input),
    ]})
    last_message = final_state["messages"][-1]
    answer = last_message.content

    print(f"\n📊 LLM 调用次数：{final_state['llm_calls']}")
    print(f"\n✅ 最终回答：\n{answer}")
    return answer


def show_graph(agent) -> None:
    """把图结构保存为 PNG 并用系统默认程序打开"""
    import subprocess
    from pathlib import Path
    png_path = Path(__file__).parent / "graph.png"
    png_path.write_bytes(agent.get_graph(xray=True).draw_mermaid_png())
    subprocess.run(["open", str(png_path)])  # macOS；Linux 用 xdg-open


if __name__ == "__main__":
    # 构建agent
    app = build_graph()

    # 展示调用图
    show_graph(app)

    # 测试 1：不需要工具，LLM 直接回答
    chat(app, "你好，介绍一下你自己，简略一些。")

    # 测试 2：需要调工具（天气）
    chat(app, "北京今天天气怎么样？")

    # 测试 3：需要调多个工具
    chat(app, "北京和上海今天天气分别怎样？另外帮我算一下 (18 + 7) * 3 是多少。简略回答。")
