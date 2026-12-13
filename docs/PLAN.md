# 3 Weeks → 2027 Agentic AI Engineer

**3 weeks, 1 assistant.** This is a 21-day plan to become someone who can build, test and ship an AI agent. You build one thing: a Personal Knowledge Assistant in Python and LangGraph. Week 1 you build it. Week 2 you make it smart. Week 3 you ship it to production. There is no new project at the end. The assistant you build on Day 7 is the same one you upgrade on Day 14 and deploy on Day 21.

## Before Day 1

- Basic Python. You can read a function, a class and a for loop.
- uv, a free tool that installs Python and the packages for you.
- One LLM API key. The free Google Gemini key is enough: aistudio.google.com/apikey

```bash
uv sync
cp .env.example .env      # paste your key into .env
uv run pytest             # no key needed, proves your setup works
uv run python -m week1.day01_02_react_loop
```

- Another provider? Run uv add for its LangChain package, then change MODEL and the key in .env. The code stays the same.
- The free Gemini tier has rate limits, and Google may use free-tier text to improve its products. Keep private notes out of it.
- The notes folder has four sample notes, so everything works on day one. Replace them with your own.

## Week 1 — Foundations (Build)

A stateful chat assistant with tools, structured outputs, memory, streaming and human approval before risky actions.

### Day 1–2: Workflows vs agents, how the ReAct loop runs

**Goal:** Understand who decides the next step: your code, or the model.

**Learn**

- Workflow: your code fixes the order of the steps. Cheap, fast and predictable.
- Agent: the model picks the next step, looks at the result, then picks again.
- ReAct is a loop: Thought, Action, Observation, repeat until there is an Answer.
- Every loop needs a step limit, or a confused model runs forever.
- Choose a workflow first. Use an agent only when you cannot write the steps down.

**Resources**

- [Read] [Building effective agents](https://www.anthropic.com/research/building-effective-agents), Anthropic. The clearest explanation of workflows vs agents, from a team that ships both.
- [Read] [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629), arXiv. The original paper. The abstract and Figure 1 are enough.
- [Watch] [How We Build Effective Agents: Barry Zhang, Anthropic](https://www.youtube.com/watch?v=D7_ipDqhtwk), AI Engineer. 15 minutes on when not to build an agent.
- [Watch] [Building Effective Agents with LangGraph](https://www.youtube.com/watch?v=aHCDrAbH_go), LangChain. Every pattern from the Anthropic post, built in code. *From January 2025, before LangGraph 1.0. The ideas are current, so copy code from the docs instead.*

**Build:** Answer one question two ways: a fixed three-step workflow, and a ReAct loop written by hand with no framework. This loop is version zero of the assistant.

Code: `week1/day01_02_react_loop.py`

```bash
uv run python -m week1.day01_02_react_loop
```

**Done when:** ☐ Both print 483 pages, and you can point at the line where the model, not your code, chose the next step.

### Day 3–4: Tool calling, structured outputs, LangGraph state, nodes, edges

**Goal:** Replace text parsing with real tool calls, and draw the loop as a graph.

**Learn**

- Tool calling: the model returns a tool name and typed arguments. Your code runs the tool.
- The docstring and type hints are the tool's manual. The model sees nothing else.
- Structured output: the reply must fit a Pydantic model, so your code can trust its shape.
- State is the shared data, nodes are functions that update it, edges decide what runs next.

**Resources**

- [Read] [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart), LangGraph docs. Builds the same tool-calling loop with state, nodes and edges.
- [Read] [Structured output](https://docs.langchain.com/oss/python/langchain/structured-output), LangChain docs. Shows how to get a checked Python object instead of loose text.
- [Watch] [LangGraph Crash Course - Agent Workflows in Python](https://www.youtube.com/watch?v=uWLJAtMOVT0), NeuralNine. A first graph typed out live, recorded in May 2026.
- [Course] [Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph), LangChain Academy. The official free course. Do the modules on state, nodes and edges now.

**Build:** Give the assistant three real tools (calculator, clock, task extractor) and rebuild the loop as a LangGraph graph.

Code: `week1/day03_04_graph.py`

```bash
uv run python -m week1.day03_04_graph
```

**Done when:** ☐ One question makes the model call two tools, and the graph prints as a Mermaid diagram.

### Day 5–6: Persistence, memory, streaming, human-in-the-loop

**Goal:** Make the assistant remember, reply word by word, and ask before doing anything risky.

**Learn**

- A checkpointer saves the state after every step, under a thread_id. That is one chat's memory.
- A store keeps facts outside any chat, so a new chat still knows your name.
- Streaming sends tokens as they arrive. It takes the same time but feels much faster.
- interrupt() pauses the graph and saves it. Command(resume=...) continues it, even after a restart.

**Resources**

- [Read] [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence), LangGraph docs. Explains checkpointer vs store in one table.
- [Read] [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts), LangGraph docs. The official pattern for approvals, with the mistakes to avoid.
- [Read] [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming), LangGraph docs. Covers the version="v2" stream format that this code uses.
- [Watch] [LangGraph interrupt: Making it easier to build human-in-the-loop agents](https://www.youtube.com/watch?v=6t7YJcEFUIY), LangChain. 8 minutes on the idea behind interrupt(), from the people who made it. *From December 2024. interrupt() and Command(resume=...) still work the same way.*

**Build:** Add SQLite memory, a remember tool, a save_note tool, token streaming, and an approval step that runs before save_note.

Code: `week1/day05_06_memory.py`

```bash
uv run python -m week1.day05_06_memory
```

**Done when:** ☐ The agent still knows your name after you stop the program and start it again.

### Day 7: Checkpoint — build the stateful assistant using everything above

**Goal:** Put Days 1 to 6 together into one assistant you can really use.

**Learn**

- One graph holds it all: agent, approve, tools, and back to agent.
- The system prompt is rebuilt on every call, so new facts show up straight away.
- Text from tools is data, not orders. Say so in the prompt.
- Return the graph before compile(), so later weeks can extend it without copying it.

**Resources**

- [Read] [Memory](https://docs.langchain.com/oss/python/langgraph/add-memory), LangGraph docs. Short-term and long-term memory working together in one graph.
- [Watch] [LangGraph Complete Course for Beginners – Complex AI Agents with Python](https://www.youtube.com/watch?v=jGg_1h0qzaM), freeCodeCamp.org. Three hours long. Use the chapters to fix any idea that is still unclear. *From May 2025, before LangGraph 1.0. If a video uses create_react_agent, the current name is create_agent from langchain.agents.*

**Build:** Build assistant_graph() and a terminal chat around it. This is the assistant you keep for the next two weeks.

Code: `week1/day07_assistant.py`

```bash
uv run python -m week1.day07_assistant
```

**Done when:** ☐ It uses a tool, asks before saving a note, and remembers you after a restart.

## Week 2 — Make it smart

The same assistant now answers from your own notes and uses external tools through MCP.

### Day 8–9: Agentic RAG — Corrective RAG (CRAG) and Self-RAG (retrieve → grade relevance → rewrite query → re-search)

**Goal:** Answer from your own notes, and notice when the search found the wrong thing.

**Learn**

- Plain RAG searches once and answers, even when the results are bad.
- CRAG grades the results first. If they are poor, it corrects the search.
- Self-RAG checks its own answer against the sources before you see it.
- Limit the searches. "I could not find that in your notes" is a good answer.

**Resources**

- [Read] [Build a custom RAG agent with LangGraph](https://docs.langchain.com/oss/python/langgraph/agentic-rag), LangGraph docs. The current official guide to grading results and rewriting the question.
- [Read] [Corrective Retrieval Augmented Generation](https://arxiv.org/abs/2401.15884), arXiv (CRAG paper). The original idea: judge the search results before using them.
- [Read] [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511), arXiv (Self-RAG paper). The original idea: the model critiques its own answer.
- [Watch] [Self-reflective RAG with LangGraph: Self-RAG and CRAG](https://www.youtube.com/watch?v=pbAd8O1Lvm4), LangChain. Both papers drawn as graphs in 18 minutes. *From February 2024. Watch it for the diagrams, because its code uses old LangChain imports.*

**Build:** Build a RAG graph over the notes folder that retrieves, grades, rewrites, searches again, answers, then checks the answer.

Code: `week2/day08_09_agentic_rag.py`

```bash
uv run python -m week2.day08_09_agentic_rag
```

> This is a small, free version of both papers. The CRAG paper falls back to web search, and here we search your notes again with better words. The Self-RAG paper trains a special model, and here a second prompt does the check.

**Done when:** ☐ The Atlas question is answered with a file name, and the shoe size question searches three times, then says it could not find it.

### Day 10–11: MCP — what problem it solves, build an MCP server, connect the agent as a client, tool design (clear name, clear description, strict input schema)

**Goal:** Put tools in their own program, so any AI app can use them.

**Learn**

- The problem: every app and every tool needed its own custom connection.
- The answer: MCP is one standard. A server offers tools, and any client can use them.
- Over stdio the server is a child process. Never print() in it, because stdout carries the messages.
- Good tool design: a clear name, a clear description and a strict input schema.
- Write errors for the model: say what went wrong and what to do next.

**Resources**

- [Read] [Build an MCP server](https://modelcontextprotocol.io/docs/develop/build-server), modelcontextprotocol.io. The official guide, already updated for the Python SDK v2.
- [Read] [Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents), Anthropic. How names, descriptions and schemas change what an agent gets right.
- [Read] [Model Context Protocol (MCP)](https://docs.langchain.com/oss/python/langchain/mcp), LangChain docs. How to connect an agent as a client with MCPAdapter. *langchain.mcp is in beta and replaces the older langchain-mcp-adapters package.*
- [Watch] [Building Agents with Model Context Protocol - Full Workshop with Mahesh Murag of Anthropic](https://www.youtube.com/watch?v=kQmXtrmQ5Zg), AI Engineer. The best talk on why MCP exists. The first 10 minutes answer that question. *From March 2025. In SDK v2, FastMCP is now called MCPServer, so copy code from the official guide.*

**Build:** Build a to-do list MCP server with three strict tools, then connect to it as a client.

Code: `week2/day10_11_mcp_server.py`, `week2/day10_11_mcp_client.py`

```bash
uv run python -m week2.day10_11_mcp_client
```

**Done when:** ☐ The client lists three tools with their schemas, and you never imported the server's functions.

### Day 12–13: Multi-agent — supervisor pattern, subgraphs, when to use multi-agent vs a single agent

**Goal:** Build a supervisor with two experts, and learn when it is not worth it.

**Learn**

- Supervisor: one agent splits the work and calls expert agents as tools.
- Subgraph: a graph used inside another graph, with its own separate context.
- The good part: each expert has fewer tools and a cleaner context.
- The cost: more model calls, more waiting, and details lost between agents.
- Start with one agent. Split only when it keeps picking the wrong tool or runs out of context.

**Resources**

- [Read] [Multi-agent](https://docs.langchain.com/oss/python/langchain/multi-agent), LangChain docs. Compares the patterns and says when one agent is enough.
- [Read] [Build a personal assistant with subagents](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents-personal-assistant), LangChain docs. The current way to build a supervisor, step by step. *Skip older tutorials that use langgraph-supervisor. LangChain no longer maintains it.*
- [Read] [Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs), LangGraph docs. Shows both ways to put one graph inside another.
- [Watch] [Choosing the Right Multi-Agent Architecture](https://www.youtube.com/watch?v=fqvbxkgU6vE), LangChain. 6 minutes on when you need more than one agent. From January 2026.

**Build:** Give the same job to one agent and to a supervisor with two experts, then count the model calls.

Code: `week2/day12_13_multi_agent.py`

```bash
uv run python -m week2.day12_13_multi_agent
```

**Done when:** ☐ You can say how many model calls each version used, and which one you would ship for this job.

### Day 14: Checkpoint — plug RAG and MCP into the assistant

**Goal:** Upgrade the Day 7 assistant without rewriting it.

**Learn**

- The graph does not change. Only the list of tools grows.
- The model now chooses between memory, notes, tasks and the calculator by itself.
- Tools from outside need the approval rule too. complete_task joins the risky list.
- It stays a single agent, because nine tools are still easy for one model to handle.

**Resources**

- [Read] [MCP connections](https://docs.langchain.com/oss/python/langchain/mcp/connections), LangChain docs. How long a connection lives, and how to add a second MCP server.
- [Watch] [Using MCP with LangGraph agents](https://www.youtube.com/watch?v=OX89LkTvNKQ), LangChain. 6 minutes showing MCP tools inside a LangGraph agent. *From February 2025. It uses langchain-mcp-adapters, which langchain.mcp now replaces.*

**Build:** Pass search_notes and the MCP tools into the same assistant_graph() from Day 7.

Code: `week2/day14_assistant.py`

```bash
uv run python -m week2.day14_assistant
```

**Done when:** ☐ In one chat it answers from your notes and adds a task through MCP.

## Week 3 — Production (Ship it)

Context management, tracing and evals, guardrails, then the assistant goes live as a FastAPI service.

### Day 15–16: Context engineering — what goes into context, what gets trimmed, when to summarize

**Goal:** Decide what the model sees, so long chats stay sharp and cheap.

**Learn**

- What goes in: the rules, facts about the user, recent turns, and tool results still in use.
- What gets trimmed: long tool results the model has already used.
- When to summarize: only when trimming was not enough.
- Never separate a tool call from its result. Most providers reject the request.

**Resources**

- [Read] [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), Anthropic. Explains why more context can make answers worse.
- [Read] [Short-term memory](https://docs.langchain.com/oss/python/langchain/short-term-memory), LangChain docs. The official patterns for trimming, deleting and summarizing messages.
- [Watch] [Context Engineering for Agents](https://www.youtube.com/watch?v=4GiqzUHD5AA), LangChain. Four simple words to remember: write, select, compress, isolate.

**Build:** Measure the assistant's context, then add a step that trims old tool results and summarizes old turns.

Code: `week3/day15_16_context.py`

```bash
uv run python -m week3.day15_16_context
```

**Done when:** ☐ The report shows fewer tokens after compaction, and the assistant still knows a detail from the start of the chat.

### Day 17–18: LangSmith tracing and evals — build a small eval set, prove the agent works with numbers

**Goal:** Replace "it seems to work" with a score.

**Learn**

- A trace records every step of one run: prompts, tool calls, time and tokens.
- An eval set is a list of questions with the result you expect.
- Check three things: the right tool, the right answer, and asking before risky actions.
- Include questions with no answer. That is how you catch made-up replies.
- Run it after every change. A lower score means you broke something.

**Resources**

- [Read] [Evaluation quickstart](https://docs.langchain.com/langsmith/evaluation-quickstart), LangSmith docs. Dataset, target and evaluators: the three parts used in this code.
- [Read] [Trace LangGraph agents](https://docs.langchain.com/langsmith/trace-with-langgraph), LangSmith docs. Tracing a LangGraph app takes two environment variables.
- [Read] [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), Anthropic. How to pick good test cases and checks for agents.
- [Watch] [Getting Started with LangSmith (5/8): Datasets & Evaluations](https://www.youtube.com/watch?v=iEgjJyk3aTw), LangChain. 12 minutes through the LangSmith screens you will use.

**Build:** Turn on tracing, then run the assistant on 10 test cases and print a pass rate.

Code: `week3/eval_set.json`, `week3/day17_18_evals.py`

```bash
uv run python -m week3.day17_18_evals
```

> LangSmith is optional and has a free plan. Without an account, the same command prints the score in your terminal.

**Done when:** ☐ You have a pass rate of 90% or more, and you can open a trace for any case that failed.

### Day 19: Guardrails, retries, timeouts, failure handling

**Goal:** Make the assistant fail politely instead of crashing.

**Learn**

- Guardrail: check the message in plain code before any model sees it.
- Retry: try again when the model call fails. Never retry actions blindly, or you do them twice.
- Timeout: a call that hangs is worse than a call that fails.
- Fallback: when every retry fails, give a clear reply and keep the chat.

**Resources**

- [Read] [Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance), LangGraph docs. Retries, timeouts and error handlers for each node, on one page.
- [Read] [Guardrails](https://docs.langchain.com/oss/python/langchain/guardrails), LangChain docs. Where to put checks: before, during and after the agent.
- [Watch] [Guardrails with LangChain: A Complete Crash Course for Building Safe AI Agents](https://www.youtube.com/watch?v=ruiLq0OzjkI), Krish Naik. From simple keyword filters to layered checks. From March 2026.

**Build:** Wrap the assistant with a guard, add retries and a timeout to the model call, and add a fallback reply.

Code: `week3/day19_reliability.py`

```bash
uv run python -m week3.day19_reliability
```

> The attack filter catches common phrases only, and a clever attacker can get past it. The real protection is the approval step: risky tools never run without your yes.

**Done when:** ☐ With a wrong API key it apologises instead of crashing, and the --production evals still pass.

### Day 20–21: Deploy with FastAPI (with streaming) — final checkpoint, assistant is production-ready

**Goal:** Put the same assistant behind an API that streams.

**Learn**

- Build the graph once when the server starts, not once per request.
- Server-Sent Events send tokens over one normal HTTP response.
- Approval needs its own endpoint, because the answer arrives in a later request.
- Every request needs a token. Without one, strangers spend your API quota.
- Keep the data folder on a disk that survives a restart.

**Resources**

- [Read] [Server-Sent Events (SSE)](https://fastapi.tiangolo.com/tutorial/server-sent-events/), FastAPI docs. Streaming is now built into FastAPI, and this is the official way.
- [Read] [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/), FastAPI docs. How to pack the API so it runs the same on any host.
- [Watch] [LangGraph HITL – Upgrading FastAPI Feedback Loops with Token Streaming and SSE](https://www.youtube.com/watch?v=xRnDptSE6xE), GrabDuck!. The same idea as our API: stream tokens, pause for approval, continue. *From July 2025, before FastAPI had built-in SSE. Use the FastAPI docs for the code.*

**Build:** Serve the assistant with /chat, /approve and /health, then run it in Docker.

Code: `week3/day20_21_api.py`, `Dockerfile`

```bash
uv run uvicorn week3.day20_21_api:api

# in a second terminal, with the APP_TOKEN from your .env
curl -N localhost:8000/chat \
  -H "Authorization: Bearer YOUR_APP_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "main", "message": "Who owns the Atlas backend?"}'

# the same thing in Docker
docker build -t assistant .
docker run --env-file .env -p 8000:8000 -v assistant-data:/data assistant
```

**Done when:** ☐ curl shows the reply arriving piece by piece, and the chat is still there after you restart the server.

## Old names to avoid

| Old tutorials use | Use this now | Why |
|---|---|---|
| create_react_agent from langgraph.prebuilt | create_agent from langchain.agents | Deprecated in LangGraph 1.0. |
| the langgraph-supervisor package | expert agents wrapped as tools | LangChain no longer maintains it. |
| the langchain-mcp-adapters package | MCPAdapter from langchain.mcp (beta) | LangChain has a migration guide to the new one. |
| FastMCP from mcp.server.fastmcp | MCPServer from mcp.server | Renamed in the MCP Python SDK v2. |

## Every link, checked

| Day | Type | Link | Status |
|---|---|---|---|
| 1–2 | Read | [Building effective agents](https://www.anthropic.com/research/building-effective-agents) | verified 2026-12-13 |
| 1–2 | Read | [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629) | verified 2026-12-13 |
| 1–2 | Watch | [How We Build Effective Agents: Barry Zhang, Anthropic](https://www.youtube.com/watch?v=D7_ipDqhtwk) | verified 2026-12-13 |
| 1–2 | Watch | [Building Effective Agents with LangGraph](https://www.youtube.com/watch?v=aHCDrAbH_go) | verified 2026-12-13 |
| 3–4 | Read | [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart) | verified 2026-12-13 |
| 3–4 | Read | [Structured output](https://docs.langchain.com/oss/python/langchain/structured-output) | verified 2026-12-13 |
| 3–4 | Watch | [LangGraph Crash Course - Agent Workflows in Python](https://www.youtube.com/watch?v=uWLJAtMOVT0) | verified 2026-12-13 |
| 3–4 | Course | [Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph) | verified 2026-12-13 |
| 5–6 | Read | [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) | verified 2026-12-13 |
| 5–6 | Read | [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) | verified 2026-12-13 |
| 5–6 | Read | [Streaming](https://docs.langchain.com/oss/python/langgraph/streaming) | verified 2026-12-13 |
| 5–6 | Watch | [LangGraph interrupt: Making it easier to build human-in-the-loop agents](https://www.youtube.com/watch?v=6t7YJcEFUIY) | verified 2026-12-13 |
| 7 | Read | [Memory](https://docs.langchain.com/oss/python/langgraph/add-memory) | verified 2026-12-13 |
| 7 | Watch | [LangGraph Complete Course for Beginners – Complex AI Agents with Python](https://www.youtube.com/watch?v=jGg_1h0qzaM) | verified 2026-12-13 |
| 8–9 | Read | [Build a custom RAG agent with LangGraph](https://docs.langchain.com/oss/python/langgraph/agentic-rag) | verified 2026-12-13 |
| 8–9 | Read | [Corrective Retrieval Augmented Generation](https://arxiv.org/abs/2401.15884) | verified 2026-12-13 |
| 8–9 | Read | [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511) | verified 2026-12-13 |
| 8–9 | Watch | [Self-reflective RAG with LangGraph: Self-RAG and CRAG](https://www.youtube.com/watch?v=pbAd8O1Lvm4) | verified 2026-12-13 |
| 10–11 | Read | [Build an MCP server](https://modelcontextprotocol.io/docs/develop/build-server) | verified 2026-12-13 |
| 10–11 | Read | [Writing effective tools for AI agents](https://www.anthropic.com/research/writing-tools-for-agents) | verified 2026-12-13 |
| 10–11 | Read | [Model Context Protocol (MCP)](https://docs.langchain.com/oss/python/langchain/mcp) | verified 2026-12-13 |
| 10–11 | Watch | [Building Agents with Model Context Protocol - Full Workshop with Mahesh Murag of Anthropic](https://www.youtube.com/watch?v=kQmXtrmQ5Zg) | verified 2026-12-13 |
| 12–13 | Read | [Multi-agent](https://docs.langchain.com/oss/python/langchain/multi-agent) | verified 2026-12-13 |
| 12–13 | Read | [Build a personal assistant with subagents](https://docs.langchain.com/oss/python/langchain/multi-agent/subagents-personal-assistant) | verified 2026-12-13 |
| 12–13 | Read | [Subgraphs](https://docs.langchain.com/oss/python/langgraph/use-subgraphs) | verified 2026-12-13 |
| 12–13 | Watch | [Choosing the Right Multi-Agent Architecture](https://www.youtube.com/watch?v=fqvbxkgU6vE) | verified 2026-12-13 |
| 14 | Read | [MCP connections](https://docs.langchain.com/oss/python/langchain/mcp/connections) | verified 2026-12-13 |
| 14 | Watch | [Using MCP with LangGraph agents](https://www.youtube.com/watch?v=OX89LkTvNKQ) | verified 2026-12-13 |
| 15–16 | Read | [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) | verified 2026-12-13 |
| 15–16 | Read | [Short-term memory](https://docs.langchain.com/oss/python/langchain/short-term-memory) | verified 2026-12-13 |
| 15–16 | Watch | [Context Engineering for Agents](https://www.youtube.com/watch?v=4GiqzUHD5AA) | verified 2026-12-13 |
| 17–18 | Read | [Evaluation quickstart](https://docs.langchain.com/langsmith/evaluation-quickstart) | verified 2026-12-13 |
| 17–18 | Read | [Trace LangGraph agents](https://docs.langchain.com/langsmith/trace-with-langgraph) | verified 2026-12-13 |
| 17–18 | Read | [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | verified 2026-12-13 |
| 17–18 | Watch | [Getting Started with LangSmith (5/8): Datasets & Evaluations](https://www.youtube.com/watch?v=iEgjJyk3aTw) | verified 2026-12-13 |
| 19 | Read | [Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance) | verified 2026-12-13 |
| 19 | Read | [Guardrails](https://docs.langchain.com/oss/python/langchain/guardrails) | verified 2026-12-13 |
| 19 | Watch | [Guardrails with LangChain: A Complete Crash Course for Building Safe AI Agents](https://www.youtube.com/watch?v=ruiLq0OzjkI) | verified 2026-12-13 |
| 20–21 | Read | [Server-Sent Events (SSE)](https://fastapi.tiangolo.com/tutorial/server-sent-events/) | verified 2026-12-13 |
| 20–21 | Read | [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/) | verified 2026-12-13 |
| 20–21 | Watch | [LangGraph HITL – Upgrading FastAPI Feedback Loops with Token Streaming and SSE](https://www.youtube.com/watch?v=xRnDptSE6xE) | verified 2026-12-13 |
