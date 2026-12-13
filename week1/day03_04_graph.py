"""Day 3-4: tool calling, structured output and the loop as a LangGraph graph."""

from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from langchain.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel, Field

from settings import get_model
from week1.day01_02_react_loop import calculate


class Task(BaseModel):
    title: str = Field(description="What to do, starting with a verb")
    priority: Literal["low", "medium", "high"] = "medium"
    due: str | None = Field(None, description="Date as YYYY-MM-DD, or null if none is given")


class TaskList(BaseModel):
    tasks: list[Task]


@tool
def calculator(expression: str) -> str:
    """Work out an arithmetic expression such as (18 + 4) * 3."""
    return calculate(expression)


@tool
def current_time(timezone: str = "Asia/Kolkata") -> str:
    """Get the current date and time in an IANA timezone such as Europe/London."""
    try:
        return datetime.now(ZoneInfo(timezone)).strftime("%A %Y-%m-%d %H:%M")
    except (KeyError, ValueError, OSError):
        return f"Unknown timezone: {timezone}"


@tool
def extract_tasks(text: str) -> str:
    """Turn messy text, such as meeting notes, into a clean list of tasks."""
    model = get_model().with_structured_output(TaskList)
    result = model.invoke(f"Today is {datetime.now():%Y-%m-%d}. List the tasks in:\n{text}")
    return result.model_dump_json()


BASIC_TOOLS = [calculator, current_time, extract_tasks]


def build_graph(model, tools):
    """agent -> tools -> agent, until the model stops asking for tools."""
    model_with_tools = model.bind_tools(tools)

    def agent(state: MessagesState):
        return {"messages": [model_with_tools.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)
    graph.add_edge("tools", "agent")
    return graph.compile()


if __name__ == "__main__":
    app = build_graph(get_model(), BASIC_TOOLS)
    print(app.get_graph().draw_mermaid())
    question = "What time is it in Tokyo, and what is 18% of 2450?"
    for message in app.invoke({"messages": [("human", question)]})["messages"]:
        message.pretty_print()
