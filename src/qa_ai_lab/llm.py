"""Model access. Three modes, chosen with LLM_MODE:

- scripted: replay a JSON file of assistant turns. No key, no network to a model, deterministic.
- live: call the Anthropic Messages API (ANTHROPIC_API_KEY, LLM_MODEL).
- record: live, and save every assistant turn so the run can be replayed as `scripted`.
"""

import json
import os
from pathlib import Path
from typing import Any, Protocol

Block = dict[str, Any]


class Llm(Protocol):
    def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> list[Block]: ...


class ScriptedLlm:
    """Returns pre-written assistant turns in order, whatever the input.

    Tool calls in the script still run for real against the browser, so the
    MCP wiring, the site and the generated test are all exercised.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.turns: list[list[Block]] = json.loads(path.read_text())["turns"]
        self.position = 0

    def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> list[Block]:
        if self.position >= len(self.turns):
            raise RuntimeError(f"{self.path.name}: script exhausted after {self.position} turns")
        turn = self.turns[self.position]
        self.position += 1
        known = {t["name"] for t in tools}
        for block in turn:
            if block["type"] == "tool_use" and block["name"] not in known:
                raise RuntimeError(f"{self.path.name}: unknown tool {block['name']!r}")
        return turn


class AnthropicLlm:
    def __init__(self, model: str, max_tokens: int = 4096) -> None:
        import anthropic

        self.client = anthropic.Anthropic()
        self.model = model
        self.max_tokens = max_tokens

    def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> list[Block]:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=messages,  # type: ignore[arg-type]
            tools=tools,  # type: ignore[arg-type]
        )
        return [
            block.model_dump(include={"type", "text", "id", "name", "input"})
            for block in response.content
            if block.type in ("text", "tool_use")
        ]


class RecordingLlm:
    def __init__(self, inner: Llm, path: Path) -> None:
        self.inner = inner
        self.path = path
        self.turns: list[list[Block]] = []

    def complete(
        self, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> list[Block]:
        turn = self.inner.complete(system, messages, tools)
        self.turns.append(turn)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"turns": self.turns}, indent=2, ensure_ascii=False))
        return turn


def make_llm(script: Path) -> Llm:
    mode = os.getenv("LLM_MODE", "scripted")
    if mode == "scripted":
        return ScriptedLlm(script)
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise SystemExit("LLM_MODEL is not set: see .env.example")
    live = AnthropicLlm(model)
    if mode == "record":
        return RecordingLlm(live, script.with_name(script.stem + ".recorded.json"))
    if mode == "live":
        return live
    raise SystemExit(f"unknown LLM_MODE {mode!r}")
