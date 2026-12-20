#!/usr/bin/env python3
"""Run the Strands starter agent once and print the tool call and the answer.

    .venv/bin/python run.py --check              # offline check, no network
    .venv/bin/python run.py "what day is it?"
    .venv/bin/python run.py --json "..."
"""

import argparse
import asyncio
import datetime
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _read_env_file(path: Path) -> None:
    """Load KEY=VALUE lines into the environment without overriding existing values."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Skip empty placeholders (KEY=) so they never mask a real value
        # from the environment or a fallback .env file.
        if key and value:
            os.environ.setdefault(key, value)


def load_env() -> None:
    """Read agent/.env first, then fall back to the root .env."""
    _read_env_file(ROOT / "agent" / ".env")
    _read_env_file(ROOT / ".env")


def check() -> int:
    """Offline gate: imports, tools and RAG, no API key or endpoint needed."""
    from agent import agent as agent_module
    from agent import rag
    from tools import get_current_date

    result = get_current_date()
    assert set(result) == {"date", "weekday"}, f"unexpected tool keys: {result}"
    datetime.date.fromisoformat(result["date"])
    assert isinstance(result["weekday"], str) and result["weekday"]

    assert agent_module.resolve_model_name("") == f"openai/{agent_module.DEFAULT_MODEL}"
    assert agent_module.resolve_model_name("my-model") == "openai/my-model"
    assert agent_module.resolve_model_name("provider/my-model") == "openai/provider/my-model"
    assert agent_module.resolve_model_name("openai/custom") == "openai/custom"
    assert callable(agent_module.build_agent)
    assert callable(agent_module.build_model)

    # build_model() must fail loudly when credentials are missing, then leave
    # the environment exactly as it was.
    saved = {
        key: os.environ.pop(key)
        for key in ("LLM_API_KEY", "LLM_BASE_URL")
        if key in os.environ
    }
    try:
        for missing in ("LLM_API_KEY", "LLM_BASE_URL"):
            if missing == "LLM_BASE_URL":
                os.environ["LLM_API_KEY"] = "test-key"
            try:
                agent_module.build_model()
            except RuntimeError as exc:
                assert missing in str(exc), f"error should mention {missing}: {exc}"
            else:
                raise AssertionError(f"build_model() should require {missing}")
    finally:
        for key in ("LLM_API_KEY", "LLM_BASE_URL"):
            os.environ.pop(key, None)
        os.environ.update(saved)

    assert rag.PDF_PATH.exists(), f"menu PDF missing: {rag.PDF_PATH}"
    fresh = rag.build_index(rag.PDF_PATH)
    with tempfile.TemporaryDirectory() as tmp:
        saved_index = rag.save_index(fresh, Path(tmp) / "index.json")
        assert rag.load_index(saved_index)["sha256"] == fresh["sha256"]
    assert fresh["sha256"] == rag.sha256_of(rag.PDF_PATH)
    assert len(fresh["chunks"]) == 16, f"expected 16 menu items, got {len(fresh['chunks'])}"
    assert {c["category"] for c in fresh["chunks"]} == {"Makanan", "Minuman", "Camilan"}

    top = rag.search(fresh, "spicy fried rice", top_k=1)
    assert top and top[0]["name"] == "Nasi Goreng Spesial", f"unexpected top hit: {top}"
    assert rag.search(fresh, "zzzqqq") == [], "unknown words must return no matches"

    index = rag.ensure_index()
    print(
        f"OK date={result['date']} weekday={result['weekday']} "
        f"menu={len(index['chunks'])} items vocab={len(index['vocab'])} words "
        f"top(spicy fried rice)={top[0]['name']}"
    )
    return 0


async def ask(question: str, as_json: bool) -> int:
    """One live turn through the Strands agent loop."""
    from agent import agent as agent_module
    from agent import root_agent

    result = await root_agent.invoke_async(question)

    # The agent keeps the whole conversation, including each tool call.
    tool_calls: list[dict] = []
    for message in root_agent.messages:
        for block in message["content"]:
            if "toolUse" in block:
                call = block["toolUse"]
                tool_calls.append({"name": call["name"], "args": call["input"]})
    # str(result) is the final text without private reasoning.
    final_text = str(result).strip()

    payload = {
        "question": question,
        "tool_calls": tool_calls,
        "answer": final_text,
        "model": agent_module.resolve_model_name(),
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Question: {question}")
        if not tool_calls:
            print("Tool call: (none)")
        for tc in tool_calls:
            print(f"Tool call: {tc['name']}({json.dumps(tc['args'])})")
        print(f"Answer: {final_text}")
    return 0


def main() -> int:
    global args
    parser = argparse.ArgumentParser(description="Run the Strands starter date agent once.")
    parser.add_argument("question", nargs="?", default="what is today's date?")
    parser.add_argument("--check", action="store_true", help="offline check, no network")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args()

    # Older Windows encodings cannot write emoji to a file; print "?" instead.
    sys.stdout.reconfigure(errors="replace")
    load_env()
    if args.check:
        return check()

    try:
        return asyncio.run(ask(args.question, args.json))
    except KeyboardInterrupt:
        return 130
    except SyntaxError as exc:
        print(f"error: typing mistake in {exc.filename}, line {exc.lineno}: {exc.msg}", file=sys.stderr)
        return 2
    except ImportError:
        raise  # explained at the bottom of this file
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # no traceback for network or auth failures
        if "AuthenticationError" in type(exc).__name__:
            print(
                "error: the endpoint rejected LLM_API_KEY (invalid or expired).\n"
                "  check LLM_API_KEY in agent/.env and run again",
                file=sys.stderr,
            )
        else:
            print(f"error: the model call failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ImportError as exc:
        if "DLL load failed" not in str(exc):
            raise
        raise SystemExit(f"error: Windows blocked a package file: {exc}\n  run setup.cmd again, then see \"Smart App Control\" in README.md")
