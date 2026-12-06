"""Planner, generator and healer. Each one explores the application through the MCP
browser tools, then writes a proposal under proposals/. Nothing is ever written to
tests/ or committed: a person reviews the proposal and decides."""

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from qa_ai_lab.agent import Transcript, run_agent
from qa_ai_lab.llm import make_llm
from qa_ai_lab.mcp_tools import browser_tools
from qa_ai_lab.review import check_heal_diff, extract_block

ROOT = Path(__file__).resolve().parents[2]
PROPOSALS = ROOT / "proposals"
BASE_URL = os.getenv("BASE_URL", "https://www.saucedemo.com")


def _prompt(name: str) -> str:
    return (ROOT / "prompts" / f"{name}.md").read_text()


def _script(agent: str, subject: str) -> Path:
    return ROOT / "scripted" / f"{agent}-{subject}.json"


def run_pytest(path: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(path), "-q", "--no-header", "-p", "no:cacheprovider"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return proc.returncode == 0, proc.stdout[-4000:]


async def _explore(agent: str, subject: str, task: str) -> Transcript:
    async with browser_tools() as tools:
        return await run_agent(make_llm(_script(agent, subject)), _prompt(agent), task, tools)


async def plan(story: Path) -> Path:
    task = (
        f"Application under test: {BASE_URL}\n\nUser story:\n\n{story.read_text()}\n"
        "Explore the application with the browser tools, then write the test plan."
    )
    transcript = await _explore("planner", story.stem, task)
    out = PROPOSALS / "plans" / f"{story.stem}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(transcript.final_text.strip() + "\n\n" + transcript.as_markdown())
    return out


@dataclass
class Generated:
    path: Path
    passed: bool
    pytest_output: str


async def generate(story: Path, plan_path: Path) -> Generated:
    task = (
        f"Application under test: {BASE_URL}\n\nUser story:\n\n{story.read_text()}\n\n"
        f"Test plan:\n\n{plan_path.read_text()}\n"
        "Check the locators you need in the application, then write the test module."
    )
    transcript = await _explore("generator", story.stem, task)
    out = PROPOSALS / "generated" / f"test_{story.stem}.py"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(extract_block(transcript.final_text, "python"))
    passed, output = run_pytest(out)
    return Generated(out, passed, output)


@dataclass
class Healing:
    diff_path: Path | None
    accepted_by_guard: bool
    passes_after_patch: bool
    notes: str


def _apply(diff: str, original: Path, destination: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False) as f:
        f.write(diff)
    subprocess.run(
        ["patch", "--quiet", f"--output={destination}", str(original), f.name], check=True
    )


async def heal(test: Path) -> Healing:
    passed, failure = run_pytest(test)
    if passed:
        return Healing(None, True, True, "test already passes, nothing to heal")
    target = test.resolve().relative_to(ROOT).as_posix()
    task = (
        f"Application under test: {BASE_URL}\n\n"
        f"This test fails:\n\n```python\n{test.read_text()}```\n\n"
        f"pytest output:\n\n```\n{failure}\n```\n\n"
        f"Find the cause in the application, then answer with a unified diff of {target}."
    )
    transcript = await _explore("healer", test.stem, task)
    diff = extract_block(transcript.final_text, "diff")
    out_dir = PROPOSALS / "heal"
    out_dir.mkdir(parents=True, exist_ok=True)
    diff_path = out_dir / f"{test.stem}.diff"
    diff_path.write_text(diff)
    guard = check_heal_diff(diff, target)
    if not guard.ok:
        return Healing(diff_path, False, False, "; ".join(guard.problems))
    # Verify on a patched copy next to the proposal; the original file is left untouched.
    candidate = out_dir / f"{test.stem}.py"
    _apply(diff, test, candidate)
    fixed, output = run_pytest(candidate)
    return Healing(diff_path, True, fixed, transcript.final_text.split("```")[0].strip())
