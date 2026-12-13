"""Day 10-11: start the MCP server and hand its tools to the agent."""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastmcp.client.transports import PythonStdioTransport
from langchain.mcp import MCPAdapter

from settings import DATA_DIR

SERVER = Path(__file__).with_name("day10_11_mcp_server.py")


@asynccontextmanager
async def mcp_tools(tasks_db: Path = DATA_DIR / "tasks.db"):
    """Run the server as a child process and yield its tools as LangChain tools."""
    environment = {"PATH": os.environ.get("PATH", ""), "TASKS_DB": str(tasks_db)}
    transport = PythonStdioTransport(SERVER, env=environment)
    async with MCPAdapter(transport) as adapter:
        yield await adapter.list_tools()


async def main():
    async with mcp_tools() as tools:
        for tool in tools:
            print(f"\n{tool.name}: {tool.description}")
            print(json.dumps(tool.args, indent=2))
        by_name = {tool.name: tool for tool in tools}
        print(await by_name["list_tasks"].ainvoke({"status": "open"}))


if __name__ == "__main__":
    asyncio.run(main())
