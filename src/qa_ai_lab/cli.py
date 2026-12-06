import argparse
import asyncio
from pathlib import Path

from qa_ai_lab import agents

REVIEW_HINT = "Not applied. Review it, then copy or `git apply` it yourself."


def main() -> None:
    parser = argparse.ArgumentParser(prog="qa-ai")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan").add_argument("story", type=Path)
    gen = sub.add_parser("generate")
    gen.add_argument("story", type=Path)
    gen.add_argument("plan", type=Path)
    sub.add_parser("heal").add_argument("test", type=Path)
    demo = sub.add_parser("demo", help="plan, generate and heal on the bundled examples")
    demo.add_argument("--story", type=Path, default=Path("stories/checkout.md"))
    demo.add_argument("--broken", type=Path, default=Path("examples/broken/test_add_to_cart.py"))
    args = parser.parse_args()

    if args.command == "plan":
        print(f"plan proposed: {asyncio.run(agents.plan(args.story))}")
    elif args.command == "generate":
        _report_generated(asyncio.run(agents.generate(args.story, args.plan)))
    elif args.command == "heal":
        _report_healing(asyncio.run(agents.heal(args.test)))
    else:
        plan_path = asyncio.run(agents.plan(args.story))
        print(f"1. plan proposed: {plan_path}")
        generated = asyncio.run(agents.generate(args.story, plan_path))
        _report_generated(generated, prefix="2. ")
        healing = asyncio.run(agents.heal(args.broken))
        _report_healing(healing, prefix="3. ")
        if not (generated.passed and healing.accepted_by_guard and healing.passes_after_patch):
            raise SystemExit(1)


def _report_generated(g: agents.Generated, prefix: str = "") -> None:
    status = "passes" if g.passed else "FAILS"
    print(f"{prefix}test proposed: {g.path} ({status} against the application). {REVIEW_HINT}")
    if not g.passed:
        print(g.pytest_output)


def _report_healing(h: agents.Healing, prefix: str = "") -> None:
    if h.diff_path is None:
        print(f"{prefix}{h.notes}")
        return
    verdict = (
        "rejected by the guard"
        if not h.accepted_by_guard
        else "test passes with the fix"
        if h.passes_after_patch
        else "test still fails with the fix"
    )
    print(f"{prefix}fix proposed: {h.diff_path} ({verdict}). {REVIEW_HINT}")
    print(f"   {h.notes}")
