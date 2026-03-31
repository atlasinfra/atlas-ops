#!/usr/bin/env python3
"""
Approve or reject a single review_queue item; optionally append to atlas-stack.md Active Stack.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def _section_after(md: str, title: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(md)
    return m.group(1).strip() if m else ""


def _first_bullet_line(section: str) -> str:
    for line in section.splitlines():
        line = line.strip()
        if line.startswith("- "):
            return line[2:].strip()
    return ""


def parse_review_for_stack(md: str) -> tuple[str, str]:
    action_sec = _section_after(md, "Proposed action")
    item_sec = _section_after(md, "Proposed Atlas Stack item")
    proposed_action = _first_bullet_line(action_sec)
    proposed_title = _first_bullet_line(item_sec)
    return proposed_title, proposed_action


def update_human_decision(md: str, decision_line: str) -> str:
    """Set Status: complete, Decision: <decision_line>, clear Notes under Human decision."""
    block = (
        "## Human decision\n"
        "- Status: complete\n"
        f"- Decision: {decision_line}\n"
        "- Notes:\n"
    )
    pattern = re.compile(
        r"^## Human decision\s*\n.*?(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    if not pattern.search(md):
        print("Could not find Human decision section in review file.", file=sys.stderr)
        sys.exit(1)
    return pattern.sub(block, md, count=1)


def append_to_active_stack(stack_md: str, title: str, next_action: str) -> str:
    """Insert new item before the --- that precedes ## Completed (Recent)."""
    item_block = (
        f"- Title: {title}\n"
        "- Status: Pending\n"
        f"- Next Action: {next_action}\n"
        "- Owner: Jake\n"
        "- Deadline: none\n"
        "- Blockers: none"
    )
    pattern = re.compile(
        r"(## Active Stack \(Ordered by Priority\)\s*\n)"
        r"(.*?)"
        r"(\n---\s*\n\n## Completed \(Recent\))",
        re.DOTALL,
    )
    m = pattern.search(stack_md)
    if not m:
        print(
            "Could not find Active Stack section (before Completed) in atlas-stack.md.",
            file=sys.stderr,
        )
        sys.exit(1)
    prefix, body, suffix = m.group(1), m.group(2), m.group(3)
    body_stripped = body.rstrip("\n")
    if body_stripped.strip():
        new_body = body_stripped + "\n\n" + item_block + "\n"
    else:
        new_body = "\n" + item_block + "\n"
    return stack_md[: m.start()] + prefix + new_body + suffix + stack_md[m.end() :]


def title_exists_in_stack(stack_md: str, title: str) -> bool:
    needle = f"- Title: {title}"
    return needle in stack_md


def main() -> None:
    p = argparse.ArgumentParser(description="Approve or reject one review queue item.")
    p.add_argument(
        "filename",
        help="Review file name in review_queue/ (e.g. 2026-03-30_11-13-51__id.md)",
    )
    p.add_argument(
        "--reject",
        action="store_true",
        help="Reject item; do not modify atlas-stack.md",
    )
    args = p.parse_args()

    root = _repo_root()
    name = args.filename.strip()
    if not name.endswith(".md"):
        name += ".md"

    qpath = root / "review_queue" / name
    if not qpath.is_file():
        print(f"Review file not found in review_queue/: {name}", file=sys.stderr)
        sys.exit(1)

    raw = qpath.read_text(encoding="utf-8")

    if args.reject:
        updated = update_human_decision(raw, "rejected")
        dest = root / "review_rejected" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(updated, encoding="utf-8")
        qpath.unlink()
        print("Rejected and moved to review_rejected")
        return

    title, action = parse_review_for_stack(raw)
    if not title or title.lower() == "none":
        print("Missing or invalid Proposed Atlas Stack item.", file=sys.stderr)
        sys.exit(1)
    if not action or action.lower() == "(none)":
        print("Missing or invalid Proposed action.", file=sys.stderr)
        sys.exit(1)

    stack_path = root / "atlas-stack.md"
    stack_md = stack_path.read_text(encoding="utf-8")

    if title_exists_in_stack(stack_md, title):
        updated_review = update_human_decision(raw, "skipped_duplicate")
        dest = root / "review_approved" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(updated_review, encoding="utf-8")
        qpath.unlink()
        print("Skipped because duplicate title already exists")
        return

    new_stack = append_to_active_stack(stack_md, title, action)
    stack_path.write_text(new_stack, encoding="utf-8")

    updated_review = update_human_decision(raw, "approved")
    dest = root / "review_approved" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(updated_review, encoding="utf-8")
    qpath.unlink()

    print("Approved and added to Atlas Stack")


if __name__ == "__main__":
    main()
