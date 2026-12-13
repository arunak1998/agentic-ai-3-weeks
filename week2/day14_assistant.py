"""Day 14 checkpoint: the Day 7 assistant, now with your notes and MCP tools."""

import asyncio
from contextlib import asynccontextmanager

from settings import DATA_DIR, get_model
from week1.day05_06_memory import open_memory
from week1.day07_assistant import RISKY, TOOLS, assistant_graph, chat
from week2.day08_09_agentic_rag import notes_tool
from week2.day10_11_mcp_client import mcp_tools

SMART_RISKY = RISKY | {"complete_task"}


@asynccontextmanager
async def smart_tools(model, index=None, tasks_db=DATA_DIR / "tasks.db"):
    """Week 1 tools + agentic RAG + everything the MCP server offers."""
    async with mcp_tools(tasks_db) as task_tools:
        yield [*TOOLS, notes_tool(model, index), *task_tools]


async def main():
    model = get_model()
    async with open_memory() as (checkpointer, store), smart_tools(model) as tools:
        graph = assistant_graph(model, tools, SMART_RISKY)
        await chat(graph.compile(checkpointer=checkpointer, store=store))


if __name__ == "__main__":
    asyncio.run(main())
