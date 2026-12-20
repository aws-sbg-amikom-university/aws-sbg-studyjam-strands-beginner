"""Tool: list every dish on the menu."""

from strands import tool

from agent import rag


@tool
def list_food() -> dict:
    """List every dish on the Warung Nirmala menu with its category and price.

    Takes NO input. Call it when the user asks what the restaurant has or
    asks for the menu. For a craving like "something spicy", call
    search_menu instead.
    """
    items = rag.list_items(rag.ensure_index())
    return {"count": len(items), "items": items}
