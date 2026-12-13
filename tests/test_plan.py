"""The doc and the website must match the published plan exactly."""

import json
import re
import sys
from html import unescape

import yaml

from settings import ROOT

sys.path.insert(0, str(ROOT / "scripts"))

import build
from highlight import python_lines

BRIEF = """
Week 1 — Foundations (Build)
Day 1–2: Workflows vs agents, how the ReAct loop runs
Day 3–4: Tool calling, structured outputs, LangGraph state, nodes, edges
Day 5–6: Persistence, memory, streaming, human-in-the-loop
Day 7: Checkpoint — build the stateful assistant using everything above
Week 2 — Make it smart
Day 8–9: Agentic RAG — Corrective RAG (CRAG) and Self-RAG (retrieve → grade relevance → \
rewrite query → re-search)
Day 10–11: MCP — what problem it solves, build an MCP server, connect the agent as a client, \
tool design (clear name, clear description, strict input schema)
Day 12–13: Multi-agent — supervisor pattern, subgraphs, when to use multi-agent vs a single agent
Day 14: Checkpoint — plug RAG and MCP into the assistant
Week 3 — Production (Ship it)
Day 15–16: Context engineering — what goes into context, what gets trimmed, when to summarize
Day 17–18: LangSmith tracing and evals — build a small eval set, prove the agent works with numbers
Day 19: Guardrails, retries, timeouts, failure handling
Day 20–21: Deploy with FastAPI (with streaming) — final checkpoint, assistant is production-ready
"""


def test_plan_is_exactly_the_brief():
    plan = build.load()
    assert plan["title"] == "3 Weeks → 2027 Agentic AI Engineer"
    lines = []
    for week in plan["weeks"]:
        lines.append(f"Week {week['number']} — {week['name']}")
        lines += [f"{build.day_name(day)}: {day['topic']}" for day in week["days"]]
    assert lines == BRIEF.strip().splitlines()
    headings = [line.lstrip("# ") for line in build.doc_markdown(plan).splitlines()]
    assert [h for h in headings if h in lines] == lines


def test_every_day_is_complete():
    for _, day in build.all_days(build.load()):
        kinds = [item["kind"] for item in day["resources"]]
        assert 3 <= len(day["learn"]) <= 5
        assert 2 <= len(kinds) <= 4
        assert {"Read", "Watch"} <= set(kinds) <= {"Read", "Watch", "Course"}
        assert all(item["why"] and item["source"] for item in day["resources"])
        assert day["goal"] and day["build"] and day["run"] and day["done_when"]


def test_every_lesson_file_is_explained():
    listed = {file["path"] for file in build.all_files(build.load())}
    on_disk = {str(path.relative_to(ROOT)) for path in ROOT.glob("week*/day*.py")}
    assert on_disk <= listed


def test_doc_and_site_are_up_to_date():
    plan = build.load()
    again = "Run: uv run python scripts/build.py"
    assert build.DOC.read_text(encoding="utf-8") == build.doc_markdown(plan), again
    assert (build.SITE / "index.html").read_text(encoding="utf-8") == build.site_html(plan), (
        again
    )


def test_highlighter_keeps_the_code_intact():
    for path in ROOT.glob("week*/*.py"):
        source = path.read_text(encoding="utf-8")
        shown = "\n".join(python_lines(source))
        assert unescape(re.sub(r"</?span[^>]*>", "", shown)) == "\n".join(source.splitlines())


def test_links_file_covers_the_plan():
    links = json.loads((ROOT / "plan/links.json").read_text(encoding="utf-8"))
    plan = yaml.safe_load((ROOT / "plan/plan.yaml").read_text(encoding="utf-8"))
    used = {item["url"] for _, day in build.all_days(plan) for item in day["resources"]}
    assert used == set(links)
    assert all(result["verified"] for result in links.values())
