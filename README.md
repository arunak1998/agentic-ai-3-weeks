# 3 Weeks → 2027 Agentic AI Engineer

3 weeks, 1 assistant. Build a Personal Knowledge Assistant in Python and LangGraph, make it smart, then ship it. The assistant from Day 7 is the same one you upgrade on Day 14 and deploy on Day 21.

Read the full plan with resources in [docs/PLAN.md](docs/PLAN.md), or open `site/index.html` for the website with every file explained.

## Start

You need [uv](https://docs.astral.sh/uv/) and one LLM API key. The [free Gemini key](https://aistudio.google.com/apikey) is enough.

```bash
uv sync
cp .env.example .env      # paste your key into .env
uv run pytest             # no key needed, proves your setup works
uv run python -m week1.day01_02_react_loop
```

## Week by week

| Days | Run | What it does |
|---|---|---|
| 1–2 | `uv run python -m week1.day01_02_react_loop` | Workflow vs a hand-written ReAct loop |
| 3–4 | `uv run python -m week1.day03_04_graph` | Tools, structured output, first graph |
| 5–6 | `uv run python -m week1.day05_06_memory` | Memory, streaming, approval |
| **7** | `uv run python -m week1.day07_assistant` | **The stateful assistant** |
| 8–9 | `uv run python -m week2.day08_09_agentic_rag` | RAG that checks and corrects itself |
| 10–11 | `uv run python -m week2.day10_11_mcp_client` | MCP server and client |
| 12–13 | `uv run python -m week2.day12_13_multi_agent` | Supervisor vs single agent |
| **14** | `uv run python -m week2.day14_assistant` | **The assistant with your notes and MCP** |
| 15–16 | `uv run python -m week3.day15_16_context` | Trim and summarise the context |
| 17–18 | `uv run python -m week3.day17_18_evals` | 10 test cases and a score |
| 19 | `uv run python -m week3.day19_reliability` | Guardrails, retries, timeouts |
| **20–21** | `uv run uvicorn week3.day20_21_api:api` | **The assistant as a streaming API** |

Set `APP_TOKEN` in `.env` before Day 20.

## Folders

```
week1/      build it
week2/      make it smart
week3/      ship it
notes/      sample notes, replace them with your own
plan/       plan.yaml, the one source for the doc and the website
docs/       the doc, generated
site/       the website. index.html and plan.pdf are generated
scripts/    the generator and the link checker
tests/      run without an API key
```

## Change the plan

Edit `plan/plan.yaml` or any lesson file, then:

```bash
uv run python scripts/check_links.py   # opens every link
uv run python scripts/build.py         # rebuilds the doc, the website and the PDF
```

Never edit `docs/PLAN.md` or `site/index.html` by hand. A test fails if they do not match the plan.
