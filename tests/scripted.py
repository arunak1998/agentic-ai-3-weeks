"""A stand-in chat model that follows a script, so the tests need no key and no network."""

import re
import zlib

from langchain.messages import AIMessage, AIMessageChunk
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.runnables import RunnableLambda
from pydantic import Field


def call(name: str, **args) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": f"call-{name}"}])


class ScriptedModel(BaseChatModel):
    """Each step is a string, an AIMessage, an exception to raise, or a structured object."""

    steps: list
    seen: list = Field(default_factory=list)

    @property
    def _llm_type(self):
        return "scripted"

    def next_step(self, messages):
        self.seen.append(messages)
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return AIMessage(step) if isinstance(step, str) else step

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=self.next_step(messages))])

    def _stream(self, messages, stop=None, run_manager=None, **kwargs):
        message = self.next_step(messages)
        words = re.findall(r"\S+\s*", message.text) or [""]
        for i, word in enumerate(words):
            last = i == len(words) - 1
            chunk = AIMessageChunk(
                word,
                tool_calls=message.tool_calls if last else [],
                chunk_position="last" if last else None,
            )
            yield ChatGenerationChunk(message=chunk)

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        return RunnableLambda(lambda prompt: self.next_step(prompt))


class WordEmbeddings(Embeddings):
    """Bag of words. Texts that share words land close together."""

    def embed_query(self, text):
        vector = [0.001] * 256
        for word in re.findall(r"[a-z]{4,}", text.lower()):
            vector[zlib.crc32(word.encode()) % 256] += 1
        return vector

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]
