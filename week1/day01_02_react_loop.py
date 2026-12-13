"""Day 1-2: the same question answered by a workflow and by an agent."""

import ast
import operator
import re
from datetime import date

from settings import get_model

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def calculate(expression: str) -> str:
    """Work out + - * / and brackets without calling eval()."""

    def solve(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](solve(node.left), solve(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](solve(node.operand))
        raise ValueError("only numbers, + - * / and brackets are allowed")

    try:
        return str(solve(ast.parse(expression.strip(), mode="eval").body))
    except (SyntaxError, ValueError, ZeroDivisionError) as error:
        return f"Error: {error}"


def today(_: str = "") -> str:
    return date.today().isoformat()


TOOLS = {"calculate": calculate, "today": today}

REACT_PROMPT = """Answer the question. You can use these tools:
calculate[expression]  works out arithmetic, for example calculate[12 * 4]
today[]                returns today's date

Reply with one step at a time, in exactly one of these two forms:

Thought: what you need next
Action: tool[input]

Thought: you have everything you need
Answer: the final answer"""

ACTION = re.compile(r"^Action:\s*(\w+)\[(.*)\]\s*$", re.MULTILINE)
ANSWER = re.compile(r"^Answer:\s*(.+)", re.MULTILINE | re.DOTALL)


def workflow(question: str, model) -> str:
    """Three fixed steps. The code decides the order."""
    expression = model.invoke(
        f"Write only the arithmetic expression needed to answer this: {question}"
    ).text
    result = calculate(expression)
    return model.invoke(f"Question: {question}\nResult: {result}\nAnswer in one line.").text


def agent(question: str, model, max_steps: int = 6) -> str:
    """Reason, act, observe, repeat. The model decides the order."""
    transcript = f"Question: {question}"
    for step in range(1, max_steps + 1):
        reply = model.invoke([("system", REACT_PROMPT), ("human", transcript)]).text
        print(f"\n[step {step}]\n{reply}")

        action = ACTION.search(reply)
        if action:
            name, tool_input = action.groups()
            tool = TOOLS.get(name)
            observation = tool(tool_input) if tool else f"Error: no tool named {name}"
            print(f"Observation: {observation}")
            reply = reply[: action.end()]
            transcript += f"\n{reply}\nObservation: {observation}"
            continue

        answer = ANSWER.search(reply)
        if answer:
            return answer.group(1).strip()
        transcript += f"\n{reply}\nObservation: use the Action or Answer form."

    return f"Stopped after {max_steps} steps without an answer."


if __name__ == "__main__":
    llm = get_model()
    question = "I read 23 pages a day. How many pages will I read in 3 weeks?"
    print("WORKFLOW:", workflow(question, llm))
    print("\nAGENT:", agent(question, llm))
