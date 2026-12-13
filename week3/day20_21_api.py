"""Day 20-21 final checkpoint: the assistant as a streaming FastAPI service."""

import logging
import os
import secrets
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langgraph.types import Command
from pydantic import BaseModel, Field

from settings import get_model
from week1.day05_06_memory import open_memory, stream_turn
from week2.day14_assistant import SMART_RISKY, smart_tools
from week3.day19_reliability import production_graph

log = logging.getLogger("assistant.api")


@asynccontextmanager
async def lifespan(api: FastAPI):
    """Open the memory, start the MCP server and build the graph once."""
    if not os.getenv("APP_TOKEN"):
        raise RuntimeError("Set APP_TOKEN in .env before starting the API.")
    model = get_model()
    async with open_memory() as (checkpointer, store), smart_tools(model) as tools:
        graph = production_graph(model, tools, SMART_RISKY)
        api.state.assistant = graph.compile(checkpointer=checkpointer, store=store)
        yield


def check_token(sent: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]):
    if not secrets.compare_digest(sent.credentials.encode(), os.environ["APP_TOKEN"].encode()):
        raise HTTPException(401, "Wrong token")


api = FastAPI(title="Personal Knowledge Assistant", lifespan=lifespan)

ThreadId = Annotated[str, Field(pattern=r"^[\w-]{1,64}$", examples=["main"])]


class ChatRequest(BaseModel):
    thread_id: ThreadId
    message: str = Field(min_length=1)


class ApprovalRequest(BaseModel):
    thread_id: ThreadId
    approve: bool


def config_for(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 25}


async def is_paused(request: Request, thread_id: str) -> bool:
    state = await request.app.state.assistant.aget_state(config_for(thread_id))
    return bool(state.interrupts)


async def new_message(request: Request, body: ChatRequest):
    if await is_paused(request, body.thread_id):
        raise HTTPException(409, "This chat is waiting for an answer on /approve.")
    return {"messages": [("human", body.message)]}


async def decision(request: Request, body: ApprovalRequest):
    if not await is_paused(request, body.thread_id):
        raise HTTPException(409, "Nothing is waiting for approval in this chat.")
    return Command(resume="approve" if body.approve else "reject")


async def events(request: Request, thread_id: str, graph_input):
    """Send each token, tool name and approval request as it happens."""
    try:
        async for kind, value in stream_turn(
            request.app.state.assistant, graph_input, config_for(thread_id)
        ):
            yield ServerSentEvent(event=kind, data=value)
        yield ServerSentEvent(event="done", data="")
    except Exception:
        log.exception("chat %s failed", thread_id)
        yield ServerSentEvent(event="error", data="Something went wrong. Please try again.")


@api.get("/health")
async def health():
    return {"status": "ok"}


@api.post("/chat", response_class=EventSourceResponse, dependencies=[Depends(check_token)])
async def chat(
    request: Request, body: ChatRequest, graph_input: Annotated[dict, Depends(new_message)]
):
    async for event in events(request, body.thread_id, graph_input):
        yield event


@api.post("/approve", response_class=EventSourceResponse, dependencies=[Depends(check_token)])
async def approve(
    request: Request,
    body: ApprovalRequest,
    graph_input: Annotated[Command, Depends(decision)],
):
    async for event in events(request, body.thread_id, graph_input):
        yield event
