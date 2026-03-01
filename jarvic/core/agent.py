# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  core/agent.py
#  Base Agent — ReAct loop (Reason → Act → Observe, up to max_steps)
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import json
import os
from core.llm import ask_llm, tool_result_message
from core.registry import SkillRegistry


JARVIC_NAME = os.getenv("JARVIC_NAME", "JARVIC")
USER_NAME   = os.getenv("USER_NAME", "Boss")


class BaseAgent:
    name: str = "BaseAgent"
    description: str = "A generic agent."

    def __init__(self, memory=None):
        self.registry = SkillRegistry()
        self.memory = memory
        self._register_tools()

    def _register_tools(self):
        """Override in subclasses to register tools."""
        pass

    def _system_prompt(self) -> str:
        mem_ctx = self.memory.context_block() if self.memory else ""
        base = (
            f"You are {JARVIC_NAME}, an advanced AI assistant for {USER_NAME}.\n"
            f"You are helpful, witty, direct, and slightly sarcastic — like Tony Stark's JARVIS.\n"
            f"Agent speciality: {self.description}\n"
        )
        if mem_ctx:
            base += f"\n{mem_ctx}\n"
        return base

    def run(self, user_input: str, max_steps: int = 6) -> str:
        """
        ReAct loop:  LLM reasons → picks a tool → observes result → repeats.
        Returns the final natural language answer.
        """
        messages = [
            {"role": "system", "content": self._system_prompt()},
        ]
        # inject recent session history
        if self.memory:
            messages.extend(self.memory.get_history(limit=6))

        messages.append({"role": "user", "content": user_input})

        tools = self.registry.schemas()

        for _ in range(max_steps):
            response = ask_llm(messages, tools=tools if tools else None)

            # ── No tool call: final answer ────────────────────────────────
            if not getattr(response, "tool_calls", None):
                final = response.content or ""
                return final.strip()

            # ── Tool call(s) ──────────────────────────────────────────────
            # Append assistant message with tool_calls
            messages.append(response)

            for tc in response.tool_calls:
                fn_name = tc.function.name
                try:
                    fn_args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    fn_args = {}

                result = self.registry.execute(fn_name, **fn_args)

                messages.append(
                    tool_result_message(tc.id, result)
                )

        # Fallback if we exhaust steps
        return "I reached my reasoning limit — please rephrase or break this into smaller steps."
