"""Day 10-11: a to-do list as an MCP server. Any MCP client can use it."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

DEFAULT_DB = Path(__file__).parent.parent / "data" / "tasks.db"
DB = Path(os.getenv("TASKS_DB") or DEFAULT_DB)

server = MCPServer("tasks")


def run(sql: str, values: tuple = ()) -> tuple[list[sqlite3.Row], int, int]:
    """Run one statement and return its rows, the changed row count and the new id."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute(
            "CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT NOT NULL,"
            " priority TEXT NOT NULL, due TEXT, done INTEGER NOT NULL DEFAULT 0)"
        )
        cursor = db.execute(sql, values)
        return cursor.fetchall(), cursor.rowcount, cursor.lastrowid


@server.tool()
def add_task(
    title: Annotated[
        str, Field(min_length=3, max_length=120, description="Starts with a verb")
    ],
    priority: Annotated[
        Literal["low", "medium", "high"], Field(description="Urgency")
    ] = "medium",
    due: Annotated[
        str | None, Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Date as YYYY-MM-DD")
    ] = None,
) -> str:
    """Add one task to the user's to-do list. Call it once per task."""
    _, _, task_id = run(
        "INSERT INTO tasks (title, priority, due) VALUES (?, ?, ?)", (title, priority, due)
    )
    return f"Added task {task_id}: {title}"


@server.tool()
def list_tasks(
    status: Annotated[
        Literal["open", "done"], Field(description="Which tasks to show")
    ] = "open",
) -> str:
    """List the tasks on the user's to-do list, with the id of each one."""
    rows, _, _ = run("SELECT * FROM tasks WHERE done = ? ORDER BY id", (status == "done",))
    lines = [
        f"{r['id']}. {r['title']} ({r['priority']}, due {r['due'] or 'any'})" for r in rows
    ]
    return "\n".join(lines) or f"There are no {status} tasks."


@server.tool()
def complete_task(
    task_id: Annotated[int, Field(gt=0, description="The id shown by list_tasks")],
) -> str:
    """Mark one open task as done."""
    _, changed, _ = run("UPDATE tasks SET done = 1 WHERE id = ? AND done = 0", (task_id,))
    if not changed:
        raise ToolError(f"There is no open task with id {task_id}. Call list_tasks first.")
    return f"Task {task_id} is done."


if __name__ == "__main__":
    server.run(transport="stdio")
