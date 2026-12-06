import json
from pathlib import Path
from typing import Any

import pytest

from qa_ai_lab.agent import run_agent
from qa_ai_lab.llm import ScriptedLlm


class FakeTools:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def schemas(self) -> list[dict[str, Any]]:
        return [{"name": "navigate", "description": "", "input_schema": {}}]

    async def call(self, name: str, arguments: dict[str, Any]) -> str:
        self.calls.append((name, arguments))
        return f"snapshot of {arguments['url']}"


def script(tmp_path: Path, turns: list[list[dict[str, Any]]]) -> ScriptedLlm:
    path = tmp_path / "script.json"
    path.write_text(json.dumps({"turns": turns}))
    return ScriptedLlm(path)


def tool_use(i: int, url: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": f"t{i}", "name": "navigate", "input": {"url": url}}


async def test_runs_tools_until_a_plain_answer(tmp_path: Path) -> None:
    llm = script(
        tmp_path, [[tool_use(1, "a")], [tool_use(2, "b")], [{"type": "text", "text": "done"}]]
    )
    tools = FakeTools()
    transcript = await run_agent(llm, "system", "task", tools)
    assert transcript.final_text == "done"
    assert tools.calls == [("navigate", {"url": "a"}), ("navigate", {"url": "b"})]
    assert "1. `navigate`" in transcript.as_markdown()


async def test_stops_after_max_steps(tmp_path: Path) -> None:
    llm = script(tmp_path, [[tool_use(i, "a")] for i in range(5)])
    with pytest.raises(RuntimeError, match="did not finish"):
        await run_agent(llm, "system", "task", FakeTools(), max_steps=3)


async def test_script_rejects_unknown_tools(tmp_path: Path) -> None:
    bad = {"type": "tool_use", "id": "t1", "name": "delete_everything", "input": {}}
    with pytest.raises(RuntimeError, match="unknown tool"):
        await run_agent(script(tmp_path, [[bad]]), "system", "task", FakeTools())


async def test_script_exhausted(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="exhausted"):
        await run_agent(script(tmp_path, [[tool_use(1, "a")]]), "system", "task", FakeTools())


def test_bundled_scripts_are_well_formed() -> None:
    for path in Path("scripted").glob("*.json"):
        data = json.loads(path.read_text())
        assert data["note"].startswith("Hand-written script")
        ids = [b["id"] for turn in data["turns"] for b in turn if b["type"] == "tool_use"]
        assert len(ids) == len(set(ids)), path
        assert data["turns"][-1][0]["type"] == "text", path
