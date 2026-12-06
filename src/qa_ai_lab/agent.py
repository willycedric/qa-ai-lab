import json
from dataclasses import dataclass, field
from typing import Any

from qa_ai_lab.llm import Llm
from qa_ai_lab.mcp_tools import Toolbox


@dataclass
class Transcript:
    """What the agent did, kept for the human reviewer."""

    tool_calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    final_text: str = ""

    def as_markdown(self) -> str:
        lines = ["## Tool calls", ""]
        lines += [
            f"{i}. `{name}` {json.dumps(args)}" for i, (name, args) in enumerate(self.tool_calls, 1)
        ]
        return "\n".join(lines) + "\n"


async def run_agent(
    llm: Llm, system: str, task: str, tools: Toolbox, max_steps: int = 20
) -> Transcript:
    """Tool-use loop: ask the model, run the tools it calls, feed the results back,
    stop at the first answer without tool calls."""
    schemas = await tools.schemas()
    messages: list[dict[str, Any]] = [{"role": "user", "content": task}]
    transcript = Transcript()
    for _ in range(max_steps):
        turn = llm.complete(system, messages, schemas)
        messages.append({"role": "assistant", "content": turn})
        calls = [b for b in turn if b["type"] == "tool_use"]
        if not calls:
            transcript.final_text = "".join(b["text"] for b in turn if b["type"] == "text")
            return transcript
        results = []
        for call in calls:
            transcript.tool_calls.append((call["name"], call["input"]))
            output = await tools.call(call["name"], call["input"])
            results.append({"type": "tool_result", "tool_use_id": call["id"], "content": output})
        messages.append({"role": "user", "content": results})
    raise RuntimeError(f"agent did not finish within {max_steps} steps")
