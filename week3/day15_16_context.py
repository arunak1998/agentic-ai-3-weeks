"""Day 15-16: decide what the model sees. Measure it, trim it, then summarise it."""

import asyncio
from collections import Counter

from langchain.messages import HumanMessage, RemoveMessage, ToolMessage
from langchain_core.messages.utils import count_tokens_approximately, get_buffer_string
from langgraph.graph import MessagesState
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from settings import get_model
from week1.day05_06_memory import open_memory

MAX_TOKENS = 4000
KEEP_TURNS = 3
CLIP_AT = 600

SUMMARY_PROMPT = """Summarise this chat so the assistant can carry on without the original.
Keep names, dates, numbers, decisions and open questions. Leave out small talk.
Use at most 150 words.

{chat}"""


def context_report(messages) -> dict[str, int]:
    """Roughly how many tokens each kind of message takes."""
    tokens = Counter()
    for message in messages:
        tokens[message.type] += count_tokens_approximately([message])
    return dict(tokens.most_common())


def split_turns(messages, keep: int = KEEP_TURNS):
    """Split before a user message, so a tool call never loses its result."""
    starts = [i for i, message in enumerate(messages) if message.type == "human"]
    cut = starts[-keep] if len(starts) > keep else 0
    return messages[:cut], messages[cut:]


def clip(message):
    """Shorten a long tool result that the model has already used."""
    if isinstance(message, ToolMessage) and len(message.text) > CLIP_AT:
        return message.model_copy(update={"content": message.text[:CLIP_AT] + " [trimmed]"})
    return message


def compact_node(model, max_tokens: int = MAX_TOKENS):
    """Build a node that shrinks the chat only when it has grown past max_tokens."""

    async def compact(state: MessagesState):
        messages = state["messages"]
        if count_tokens_approximately(messages) <= max_tokens:
            return {}

        smaller = [clip(message) for message in messages[:-1]] + messages[-1:]
        if count_tokens_approximately(smaller) > max_tokens:
            old, recent = split_turns(smaller)
            if old:
                prompt = SUMMARY_PROMPT.format(chat=get_buffer_string(old))
                summary = (await model.ainvoke(prompt)).text
                smaller = [HumanMessage(f"Summary of our chat so far:\n{summary}"), *recent]
        return {"messages": [RemoveMessage(REMOVE_ALL_MESSAGES), *smaller]}

    return compact


async def main():
    """Show the saved Day 7 / Day 14 chat before and after compaction."""
    async with open_memory() as (checkpointer, _):
        saved = await checkpointer.aget_tuple({"configurable": {"thread_id": "main"}})
    messages = saved.checkpoint["channel_values"].get("messages", []) if saved else []
    if not messages:
        print("No saved chat yet. Talk to the Day 14 assistant first.")
        return

    print("before:", context_report(messages), "total", count_tokens_approximately(messages))
    half = count_tokens_approximately(messages) // 2
    update = await compact_node(get_model(), max_tokens=half)({"messages": messages})
    after = update["messages"][1:]
    print("after: ", context_report(after), "total", count_tokens_approximately(after))


if __name__ == "__main__":
    asyncio.run(main())
