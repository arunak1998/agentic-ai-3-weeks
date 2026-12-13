from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from scripted import ScriptedModel, WordEmbeddings, call

from settings import ROOT
from week1.day07_assistant import assistant_graph
from week2.day08_09_agentic_rag import NOT_FOUND, Grade, NoteIndex, Support, build_rag
from week2.day10_11_mcp_client import mcp_tools
from week2.day12_13_multi_agent import CallCounter, build_supervisor
from week2.day14_assistant import SMART_RISKY, smart_tools

INDEX = NoteIndex(ROOT / "notes", WordEmbeddings())


async def ask(*steps):
    return await build_rag(ScriptedModel(steps=list(steps)), INDEX).ainvoke({"question": "q"})


async def test_rag_answers_when_the_passage_is_good():
    result = await ask(Grade(relevant=[1]), "PostgreSQL [a.md]", Support(supported=True))
    assert result["answer"] == "PostgreSQL [a.md]"
    assert result["searches"] == 1


async def test_rag_rewrites_then_answers():
    result = await ask(
        Grade(relevant=[]), "homestay", Grade(relevant=[1]), "Casa", Support(supported=True)
    )
    assert result["searches"] == 2
    assert result["query"] == "homestay"


async def test_rag_gives_up_and_rejects_made_up_answers():
    empty = Grade(relevant=[])
    assert (await ask(empty, "a", empty, "b", empty))["answer"] == NOT_FOUND
    made_up = await ask(Grade(relevant=[1]), "invented", Support(supported=False))
    assert made_up["answer"] == NOT_FOUND


def test_index_sees_new_notes(tmp_path):
    index = NoteIndex(tmp_path, WordEmbeddings())
    (tmp_path / "a.md").write_text("# Wifi\n\nrouter password elephant")
    assert "elephant" in index.search("router password")[0]
    (tmp_path / "b.md").write_text("# Garden\n\nwater tomatoes")
    assert "[b.md]" in index.search("water tomatoes")[0]


async def test_mcp_tools_over_stdio(tmp_path):
    async with mcp_tools(tmp_path / "tasks.db") as tools:
        by_name = {tool.name: tool for tool in tools}
        assert set(by_name) == {"add_task", "list_tasks", "complete_task"}
        added = await by_name["add_task"].ainvoke({"title": "Book train", "priority": "high"})
        assert "Added task 1" in str(added)
        assert "Book train (high" in str(await by_name["list_tasks"].ainvoke({}))
        await by_name["complete_task"].ainvoke({"task_id": 1})
        assert "no open tasks" in str(await by_name["list_tasks"].ainvoke({}))


async def test_supervisor_counts_every_call(tmp_path):
    model = ScriptedModel(
        steps=[
            call("ask_task_expert", request="add Book train"),
            call("add_task", title="Book train"),
            "Added it",
            "All done",
        ]
    )
    counter = CallCounter()
    async with mcp_tools(tmp_path / "tasks.db") as tools:
        app = build_supervisor(model, [], tools)
        result = await app.ainvoke(
            {"messages": [("human", "add Book train")]}, {"callbacks": [counter]}
        )
    assert result["messages"][-1].text == "All done"
    assert counter.calls == 4


async def test_assistant_uses_notes_and_mcp(tmp_path):
    steps = [
        call("search_notes", question="Who owns the backend?"),
        Grade(relevant=[1]),
        "Meera [project-atlas.md]",
        Support(supported=True),
        call("add_task", title="Message Meera"),
        "Meera. I added a task.",
    ]
    model = ScriptedModel(steps=steps)
    async with smart_tools(model, INDEX, tmp_path / "tasks.db") as tools:
        graph = assistant_graph(model, tools, SMART_RISKY)
        app = graph.compile(InMemorySaver(), store=InMemoryStore())
        config = {"configurable": {"thread_id": "a"}}
        result = await app.ainvoke({"messages": [("human", "q")]}, config)
    used = [m.name for m in result["messages"] if m.type == "tool"]
    assert used == ["search_notes", "add_task"]


async def test_a_failing_mcp_tool_does_not_crash_the_chat(tmp_path):
    steps = [call("complete_task", task_id=99), "That task does not exist"]
    model = ScriptedModel(steps=steps)
    async with smart_tools(model, INDEX, tmp_path / "tasks.db") as tools:
        app = assistant_graph(model, tools, set()).compile(store=InMemoryStore())
        await app.ainvoke({"messages": [("human", "finish 99")]})
    assert "no open task with id 99" in model.seen[-1][-1].text
