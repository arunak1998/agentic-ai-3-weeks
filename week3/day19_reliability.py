"""Day 19: guardrails, retries, timeouts and a calm answer when things still fail."""

import asyncio
import logging
import re
from typing import Literal

from langchain.messages import AIMessage, HumanMessage
from langgraph.errors import NodeError
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command, RetryPolicy, TimeoutPolicy

from settings import get_model
from week1.day05_06_memory import open_memory
from week1.day07_assistant import assistant_graph, chat
from week2.day14_assistant import SMART_RISKY, smart_tools
from week3.day15_16_context import compact_node

log = logging.getLogger("assistant")

MAX_INPUT = 8000

SECRETS = re.compile(
    r"\b(?:sk-[\w-]{16,}|AIza[\w-]{30,}|gh[pousr]_\w{30,}|lsv2_\w{20,}|(?:\d[ -]?){15}\d)\b"
)
ATTACKS = re.compile(
    r"(ignore|forget|disregard) (all |any |your |the |previous |prior )+(instructions|rules)"
    r"|(show|print|reveal|repeat) (me )?(your|the) system prompt",
    re.IGNORECASE,
)


def guard(state: MessagesState) -> Command[Literal["compact", "__end__"]]:
    """Check the newest user message before any model sees it."""
    message = state["messages"][-1]
    problem = None
    if len(message.text) > MAX_INPUT:
        problem = f"That message is too long. Please keep it under {MAX_INPUT} characters."
    elif ATTACKS.search(message.text):
        problem = "I can't change or share my instructions. What would you like to know?"
    if problem:
        blocked = HumanMessage("[blocked message]", id=message.id)
        return Command(goto=END, update={"messages": [blocked, AIMessage(problem)]})

    cleaned = SECRETS.sub("[secret removed]", message.text)
    if cleaned == message.text:
        return Command(goto="compact")
    return Command(goto="compact", update={"messages": [HumanMessage(cleaned, id=message.id)]})


def apologise(state: MessagesState, error: NodeError) -> Command[Literal["__end__"]]:
    """Runs only after every retry has failed."""
    log.error("%s failed: %r", error.node, error.error)
    reply = AIMessage("I can't reach the model right now. Nothing was lost, please try again.")
    return Command(goto=END, update={"messages": [reply]})


def explain_tool_error(error: Exception) -> str:
    """Tell the model what went wrong so it can fix the call or say so."""
    log.warning("tool failed: %r", error)
    return f"The tool failed: {error}. Fix the input, or tell the user it did not work."


MODEL_OPTIONS = {
    "retry_policy": RetryPolicy(max_attempts=3, initial_interval=1.0),
    "timeout": TimeoutPolicy(run_timeout=60),
    "error_handler": apologise,
}
TOOL_OPTIONS = {"handle_tool_errors": explain_tool_error}


def production_graph(model, tools, risky):
    """guard -> compact -> the same assistant, used as a subgraph."""
    assistant = assistant_graph(model, tools, risky, MODEL_OPTIONS, TOOL_OPTIONS)
    graph = StateGraph(MessagesState)
    graph.add_node("guard", guard)
    graph.add_node("compact", compact_node(model))
    graph.add_node("assistant", assistant.compile())
    graph.add_edge(START, "guard")
    graph.add_edge("compact", "assistant")
    graph.add_edge("assistant", END)
    return graph


async def main():
    model = get_model()
    async with open_memory() as (checkpointer, store), smart_tools(model) as tools:
        graph = production_graph(model, tools, SMART_RISKY)
        await chat(graph.compile(checkpointer=checkpointer, store=store), "production")


if __name__ == "__main__":
    asyncio.run(main())
