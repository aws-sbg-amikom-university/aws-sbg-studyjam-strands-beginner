"""Strands' LiteLLM model, plus support for reasoning models.

Reasoning models such as DeepSeek send back their private reasoning with each
tool call and reject the next request if it is missing. Strands leaves it
out, so ChatModel puts it back. Other models are not affected.
"""

import os

# Use LiteLLM's bundled price list instead of downloading it at every start.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from strands.models.litellm import LiteLLMModel  # noqa: E402


class ChatModel(LiteLLMModel):
    @classmethod
    def format_request_messages(cls, messages, system_prompt=None, **kwargs):
        formatted = super().format_request_messages([], system_prompt, **kwargs)
        for message in messages:
            blocks = message["content"]
            reasoning = "".join(
                b["reasoningContent"].get("reasoningText", {}).get("text", "")
                for b in blocks if "reasoningContent" in b
            )
            visible = [b for b in blocks if "reasoningContent" not in b]
            items = super().format_request_messages([{**message, "content": visible}])
            if reasoning and items:
                items[-1]["reasoning_content"] = reasoning
            formatted.extend(items)

        # Send text as a plain string, the form every endpoint accepts.
        for item in formatted:
            parts = item.get("content")
            if isinstance(parts, list) and all(p.get("type") == "text" for p in parts):
                item["content"] = "\n".join(p["text"] for p in parts)
        return formatted
