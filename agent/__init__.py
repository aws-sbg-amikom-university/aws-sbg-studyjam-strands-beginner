"""The Strands agent package: agent definition, RAG store, and root_agent."""

import importlib

__all__ = ["root_agent"]


def __getattr__(name: str):
    # Build root_agent on first access so importing the package stays
    # offline and needs no API key or endpoint.
    if name == "root_agent":
        return importlib.import_module(".agent", __name__).root_agent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
