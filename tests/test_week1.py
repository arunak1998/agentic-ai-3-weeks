import pytest
from langgraph.types import Command
from scripted import ScriptedModel, call

import week1.day05_06_memory as memory
from week1.day01_02_react_loop import agent, calculate, workflow
from week1.day03_04_graph import build_graph, calculator
from week1.day07_assistant import RISKY, TOOLS, assistant_graph


def thread(name):
    return {"configurable": {"thread_id": name}}


def say(text):
    return {"messages": [("human", text)]}


async def collect(app, graph_input, config):
    return [event async for event in memory.stream_turn(app, graph_input, config)]


@pytest.fixture
def notes(tmp_path, monkeypatch):
    folder = tmp_path / "notes"
    folder.mkdir()
    monkeypatch.setattr(memory, "NOTES_DIR", folder)
    return folder


def test_calculate():
    assert calculate("(18 + 4) * 3") == "66"
    assert calculate("-2 + 5") == "3"
    for bad in ("__import__('os')", "2 ** 999999", "1 / 0", "True + 1", "2 +"):
        assert calculate(bad).startswith("Error")


def test_workflow_and_agent_agree():
    assert workflow("q", ScriptedModel(steps=["23 * 21", "483 pages"])) == "483 pages"
    script = [
        "Thought: multiply\nAction: calculate[23 * 21]\nObservation: 999",
        "Thought: done\nAnswer: 483 pages",
    ]
    model = ScriptedModel(steps=script)
    assert agent("q", model) == "483 pages"
    assert "Observation: 483" in model.seen[1][1].text
    assert "999" not in model.seen[1][1].text


def test_agent_stops():
    model = ScriptedModel(steps=["Thought: hmm\nAction: nope[1]"] * 3)
    assert "Stopped after 3 steps" in agent("q", model, max_steps=3)


def test_graph_runs_the_tool():
    model = ScriptedModel(steps=[call("calculator", expression="2450 * 0.18"), "441"])
    messages = build_graph(model, [calculator]).invoke(say("18% of 2450?"))["messages"]
    assert [m.type for m in messages] == ["human", "ai", "tool", "ai"]
    assert messages[2].text == "441.0"


async def test_memory_survives_a_restart(tmp_path):
    for steps, text in ((["Hi Arun"], "I am Arun"), (["You are Arun"], "Who am I?")):
        model = ScriptedModel(steps=steps)
        async with memory.open_memory(tmp_path) as (checkpointer, store):
            app = assistant_graph(model, TOOLS, RISKY).compile(checkpointer, store=store)
            await app.ainvoke(say(text), thread("a"))
    assert "I am Arun" in [m.text for m in model.seen[0]]


async def test_facts_reach_a_new_chat(tmp_path):
    model = ScriptedModel(steps=[call("remember", fact="Likes tea"), "Noted", "Tea"])
    async with memory.open_memory(tmp_path) as (checkpointer, store):
        app = assistant_graph(model, TOOLS, RISKY).compile(checkpointer, store=store)
        await app.ainvoke(say("I like tea"), thread("a"))
        await app.ainvoke(say("What do I like?"), thread("b"))
    assert "Likes tea" in model.seen[-1][0].text


async def test_risky_tool_waits_for_a_yes(tmp_path, notes):
    steps = [call("save_note", title="Shopping list", body="Milk"), "Saved it for you"]
    async with memory.open_memory(tmp_path) as (checkpointer, store):
        graph = assistant_graph(ScriptedModel(steps=steps), TOOLS, RISKY)
        app = graph.compile(checkpointer, store=store)
        events = await collect(app, say("save it"), thread("a"))
        assert events[-1][0] == "approval"
        assert events[-1][1][0]["tool"] == "save_note"
        assert not list(notes.iterdir())

        events = await collect(app, Command(resume="approve"), thread("a"))
        assert events[0] == ("tool", "save_note")
        assert "".join(v for k, v in events if k == "token") == "Saved it for you"
        assert len([k for k, _ in events if k == "token"]) > 1
    assert "Milk" in (notes / "shopping-list.md").read_text()


async def test_risky_tool_refused(tmp_path, notes):
    steps = [call("save_note", title="Shopping", body="Milk"), "Okay, not saved"]
    model = ScriptedModel(steps=steps)
    async with memory.open_memory(tmp_path) as (checkpointer, store):
        app = assistant_graph(model, TOOLS, RISKY).compile(checkpointer, store=store)
        await collect(app, say("save it"), thread("a"))
        await collect(app, Command(resume="reject"), thread("a"))
    assert "The user said no" in model.seen[-1][-1].text
    assert not list(notes.iterdir())


def test_save_note_stays_in_its_folder(notes):
    memory.save_note.invoke({"title": "../../etc/passwd", "body": "x"})
    assert [p.name for p in notes.iterdir()] == ["etc-passwd.md"]
    assert "already exists" in memory.save_note.invoke({"title": "etc passwd", "body": "y"})
