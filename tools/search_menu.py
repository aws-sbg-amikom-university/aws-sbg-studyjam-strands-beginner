"""Tool: search the menu. Two things are still missing."""

from strands import tool

from agent import rag


# TODO 1: write @tool on this line.
def search_menu(query: str) -> dict:
    """TODO 2: replace this text. Say what the tool does and when to use it."""
    matches = rag.search(rag.ensure_index(), query, top_k=3)
    return {"query": query, "matches": matches}
