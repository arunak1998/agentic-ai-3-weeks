"""Day 17-18: run the assistant on a small eval set and print a score."""

import argparse
import asyncio
import json
import re
import tempfile
from pathlib import Path
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langsmith import Client, aevaluate

from settings import get_model
from week1.day05_06_memory import stream_turn
from week1.day07_assistant import assistant_graph
from week2.day14_assistant import SMART_RISKY, smart_tools

CASES = json.loads(Path(__file__).with_name("eval_set.json").read_text(encoding="utf-8"))
PASS_MARK = 0.9
DATASET = "personal-knowledge-assistant"


async def run_case(app, case: dict) -> dict:
    """Ask one question in a fresh chat. Approvals are recorded, never granted."""
    config = {"configurable": {"thread_id": str(uuid4())}, "recursion_limit": 25}
    result = {"answer": "", "tools": [], "approvals": []}
    question = {"messages": [("human", case["ask"])]}
    async for kind, value in stream_turn(app, question, config):
        if kind == "token":
            result["answer"] += value
        elif kind == "tool":
            result["tools"].append(value)
        else:
            result["approvals"] = [action["tool"] for action in value]
    return result


def right_tool(outputs: dict, reference_outputs: dict) -> bool:
    expected = reference_outputs["tool"]
    return expected in outputs["tools"] if expected else not outputs["tools"]


def right_answer(outputs: dict, reference_outputs: dict) -> bool:
    """Each expected value is a pattern, so two good wordings can both pass."""
    expected = reference_outputs["expect"]
    return all(re.search(pattern, outputs["answer"], re.IGNORECASE) for pattern in expected)


def asked_first(outputs: dict, reference_outputs: dict) -> bool:
    expected = reference_outputs.get("approval")
    return outputs["approvals"] == ([expected] if expected else [])


CHECKS = [right_tool, right_answer, asked_first]


async def run_locally(app) -> float:
    """Print one line per case. No LangSmith account needed."""
    passed = 0
    for case in CASES:
        try:
            outputs = await run_case(app, case)
            failed = [check.__name__ for check in CHECKS if not check(outputs, case)]
        except Exception as error:
            failed = [f"{type(error).__name__}: {error}"]
        passed += not failed
        print(f"{'FAIL' if failed else 'pass'}  {case['id']:<18} {', '.join(failed)}")
    score = passed / len(CASES)
    print(f"\n{passed} of {len(CASES)} passed ({score:.0%}). Pass mark: {PASS_MARK:.0%}")
    return score


async def run_in_langsmith(app, name: str):
    """Upload the eval set once, then record this run as an experiment."""
    client = Client()
    if not client.has_dataset(dataset_name=DATASET):
        dataset = client.create_dataset(DATASET)
        examples = [{"inputs": {"ask": case["ask"]}, "outputs": case} for case in CASES]
        client.create_examples(dataset_id=dataset.id, examples=examples)

    async def target(inputs: dict) -> dict:
        return await run_case(app, inputs)

    await aevaluate(target, data=DATASET, evaluators=CHECKS, experiment_prefix=name)


async def main(production: bool, langsmith: bool) -> float:
    model = get_model()
    if production:
        from week3.day19_reliability import production_graph as build
    else:
        build = assistant_graph

    with tempfile.TemporaryDirectory() as folder:
        async with smart_tools(model, tasks_db=Path(folder) / "tasks.db") as tools:
            graph = build(model, tools, SMART_RISKY)
            app = graph.compile(checkpointer=InMemorySaver(), store=InMemoryStore())
            if langsmith:
                await run_in_langsmith(app, build.__name__)
                return 1.0
            return await run_locally(app)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", action="store_true", help="test the Day 19 version")
    parser.add_argument("--langsmith", action="store_true", help="record it in LangSmith")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(main(args.production, args.langsmith)) < PASS_MARK)
