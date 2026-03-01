# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  core/llm.py
#  LLM wrapper — Groq with full function-calling + conversation history
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import os
import json
from groq import Groq


def _client() -> Groq:
    key = os.getenv("GROQ_API_KEY", "")
    if not key:
        raise EnvironmentError(
            "GROQ_API_KEY is not set. Copy .env.example to .env and add your key."
        )
    return Groq(api_key=key)


def ask_llm(
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: str = "auto",
) -> dict:
    """
    Send a conversation to the LLM and return the raw response message dict.
    If tools are provided the LLM may return a tool_call instead of text.
    """
    model = os.getenv("LLM_MODEL", "llama3-70b-8192")
    client = _client()

    kwargs: dict = {
        "model": model,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 2048,
    }
    if tools:
        kwargs["tools"] = tools
        kwargs["tool_choice"] = tool_choice

    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message


def tool_result_message(tool_call_id: str, content: str) -> dict:
    """Helper: build a tool-result message for the conversation."""
    return {
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": content,
    }
