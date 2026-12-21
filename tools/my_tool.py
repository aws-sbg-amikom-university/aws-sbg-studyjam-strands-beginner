"""Your own tool for the mini challenge. Wait for the presenter before you start."""

import json
from pathlib import Path

from strands import tool

from agent import rag

# The data your tool can use:
#   the menu:        rag.list_items(rag.ensure_index())
#   the member data: json.loads(MEMBERS_FILE.read_text(encoding="utf-8"))
#                    (open data/members.xlsx to see what is inside)
MEMBERS_FILE = Path(__file__).resolve().parent.parent / "data" / "members.json"


@tool
def my_tool() -> dict:
    """Write here what your tool does.

    Write here when the agent should use it.
    """
    # Your code goes here.

    return {"answer": "not built yet"}
