"""Guards applied to agent output before a human sees it."""

import re
from collections import Counter
from dataclasses import dataclass, field

ASSERTION = re.compile(r"\b(expect\(|assert\b)")
MATCHER = re.compile(r"\.(to_\w+|not_to_\w+)\((.*)\)\s*$")


def extract_block(text: str, language: str) -> str:
    """Content of the last fenced code block of the given language."""
    blocks = re.findall(rf"```{language}\n(.*?)```", text, flags=re.DOTALL)
    if not blocks:
        raise ValueError(f"no ```{language} block in the agent's answer")
    return str(blocks[-1])


@dataclass
class GuardResult:
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def _matchers(lines: list[str]) -> Counter[str]:
    found: Counter[str] = Counter()
    for line in lines:
        if m := MATCHER.search(line.strip()):
            found[f"{m.group(1)}({m.group(2)})"] += 1
        elif "assert " in line:
            found[line.strip()] += 1
    return found


def check_heal_diff(diff: str, target: str) -> GuardResult:
    """A healing diff may repair how an element is found, never what is checked.

    Rejected: touching any file but the failing test, and adding, removing or
    changing an assertion's matcher or expected value (to_have_text("1") must stay
    to_have_text("1"), even if its locator changes).
    """
    result = GuardResult()
    for path in re.findall(r"^(?:---|\+\+\+) (?:[ab]/)?(\S+)", diff, flags=re.MULTILINE):
        if path != "/dev/null" and path != target:
            result.problems.append(f"diff touches {path}, only {target} may change")
    removed = [
        line[1:]
        for line in diff.splitlines()
        if line.startswith("-") and not line.startswith("---")
    ]
    added = [
        line[1:]
        for line in diff.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    ]
    removed_checks = [line for line in removed if ASSERTION.search(line)]
    added_checks = [line for line in added if ASSERTION.search(line)]
    if len(removed_checks) != len(added_checks):
        result.problems.append("the number of assertions changed")
    if _matchers(removed_checks) != _matchers(added_checks):
        result.problems.append("an assertion's matcher or expected value changed")
    return result
