"""Day 12-13: a supervisor with two experts, measured against one agent."""

import asyncio

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.callbacks import BaseCallbackHandler

from settings import get_model
from week2.day08_09_agentic_rag import notes_tool
from week2.day10_11_mcp_client import mcp_tools

QUESTION = "Read my Goa trip notes and add every open to-do from them to my task list."


def build_supervisor(model, notes_tools, task_tools):
    """Each expert is a subgraph with its own context. Only its last message comes back."""
    notes_expert = create_agent(
        model,
        notes_tools,
        system_prompt="You find facts in the user's notes. Report only facts.",
    )
    task_expert = create_agent(
        model, task_tools, system_prompt="You manage the to-do list. Report what you changed."
    )

    @tool
    async def ask_notes_expert(request: str) -> str:
        """Ask the notes expert to find something in the user's notes."""
        result = await notes_expert.ainvoke({"messages": [("human", request)]})
        return result["messages"][-1].text

    @tool
    async def ask_task_expert(request: str) -> str:
        """Ask the task expert to add, list or complete tasks. Include every detail it needs."""
        result = await task_expert.ainvoke({"messages": [("human", request)]})
        return result["messages"][-1].text

    return create_agent(
        model,
        [ask_notes_expert, ask_task_expert],
        system_prompt="You are a supervisor. Split the request, send each part to the right "
        "expert, then give one short final answer. The experts cannot see each other's work.",
    )


class CallCounter(BaseCallbackHandler):
    """Counts every model call, including the ones inside subgraphs."""

    def __init__(self):
        self.calls = 0

    def on_chat_model_start(self, *args, **kwargs):
        self.calls += 1


async def measure(name: str, app, question: str) -> int:
    counter = CallCounter()
    result = await app.ainvoke(
        {"messages": [("human", question)]}, {"callbacks": [counter], "recursion_limit": 30}
    )
    print(f"\n{name}: {counter.calls} model calls\n{result['messages'][-1].text}")
    return counter.calls


async def main():
    model = get_model()
    notes_tools = [notes_tool(model)]
    async with mcp_tools() as task_tools:
        single = create_agent(model, [*notes_tools, *task_tools])
        await measure("Single agent", single, QUESTION)
        await measure("Supervisor", build_supervisor(model, notes_tools, task_tools), QUESTION)


if __name__ == "__main__":
    asyncio.run(main())
