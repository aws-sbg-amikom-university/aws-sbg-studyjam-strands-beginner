"""Your own tool. Wait for the presenter before you start."""

from strands import tool

from agent import rag


def price_number(dish: dict) -> int:
    """Turn a price such as "Rp 22.000" into the number 22000."""
    return int(dish["price"].replace("Rp", "").replace(".", ""))


# 1. Rename the function. The name should say what the tool does.
@tool
def my_tool() -> dict:
    """Write here what your tool does.

    Write here when the agent should use it.
    """
    # 2. Every dish looks like this:
    #    {"name": "Nasi Goreng Spesial", "category": "Makanan", "price": "Rp 22.000"}
    dishes = rag.list_items(rag.ensure_index())

    # 3. Your code goes here.

    # 4. Return what the agent needs to answer.
    return {"answer": "not built yet"}


# 5. Turn the tool on: remove the "#" before my_tool in agent/agent.py.
