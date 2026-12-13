"""Day 5-6: persistence, long-term memory, streaming and human approval."""

import asyncio
import re
from contextlib import asynccontextmanager
from typing import Literal
from uuid import uuid4

from langchain.messages import AIMessage, ToolMessage
from langchain.tools import ToolRuntime, tool
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.store.sqlite.aio import AsyncSqliteStore
from langgraph.types import Command, interrupt

from settings import DATA_DIR, NOTES_DIR, get_model

FACTS = ("facts",)


@asynccontextmanager
async def open_memory(folder=DATA_DIR):
    """The checkpointer remembers one chat. The store remembers across chats."""
    async with (
        AsyncSqliteSaver.from_conn_string(str(folder / "chats.db")) as checkpointer,
        AsyncSqliteStore.from_conn_string(str(folder / "facts.db")) as store,
    ):
        await store.setup()
        yield checkpointer, store


@tool
async def remember(fact: str, runtime: ToolRuntime) -> str:
    """Save one lasting fact about the user, such as their name or a preference."""
    await runtime.store.aput(FACTS, str(uuid4()), {"fact": fact})
    return f"Saved: {fact}"


async def load_facts(store) -> str:
    items = await store.asearch(FACTS, limit=50)
    return "\n".join(f"- {item.value['fact']}" for item in items) or "- nothing yet"


@tool
def save_note(title: str, body: str) -> str:
    """Write a new Markdown note into the user's notes folder."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    if not slug:
        return "Error: the title needs at least one letter or number."
    path = NOTES_DIR / f"{slug}.md"
    if path.exists():
        return f"Error: {path.name} already exists. Pick another title."
    path.write_text(f"# {title}\n\n{body}\n", encoding="utf-8")
    return f"Saved {path.name}"


def approval_node(risky: set[str]):
    """Build a node that pauses the graph before any risky tool runs."""

    async def approve(state: MessagesState) -> Command[Literal["tools", "agent"]]:
        calls = state["messages"][-1].tool_calls
        waiting = [
            {"tool": call["name"], "args": call["args"]}
            for call in calls
            if call["name"] in risky
        ]
        if not waiting or interrupt(waiting) == "approve":
            return Command(goto="tools")
        refusal = "Not run. The user said no. Do not try again unless they ask."
        return Command(
            goto="agent",
            update={"messages": [ToolMessage(refusal, tool_call_id=c["id"]) for c in calls]},
        )

    return approve


async def stream_turn(graph, graph_input, config):
    """Yield ("tool", name) and ("token", text), then ("approval", actions) if paused."""
    streamed = set()
    async for part in graph.astream(
        graph_input, config, stream_mode="messages", subgraphs=True, version="v2"
    ):
        message, metadata = part["data"]
        if isinstance(message, ToolMessage):
            yield "tool", message.name or "refused"
        elif isinstance(message, AIMessage) and metadata["langgraph_node"] == "agent":
            streamed.add(message.id)
            if message.text:
                yield "token", message.text

    state = await graph.aget_state(config)
    if state.interrupts:
        yield "approval", state.interrupts[0].value
        return
    last = state.values["messages"][-1]
    if isinstance(last, AIMessage) and last.id not in streamed:
        yield "token", last.text


async def main():
    model = get_model()

    async def agent(state: MessagesState):
        return {"messages": [await model.ainvoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_edge(START, "agent")

    async with open_memory() as (checkpointer, store):
        app = graph.compile(checkpointer=checkpointer, store=store)
        config = {"configurable": {"thread_id": "day-5"}}
        print("Tell me your name, stop the program, start it again and ask for it.")
        while text := (await asyncio.to_thread(input, "\nyou: ")).strip():
            async for _, token in stream_turn(app, {"messages": [("human", text)]}, config):
                print(token, end="", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
