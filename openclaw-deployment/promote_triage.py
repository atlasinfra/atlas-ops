#!/usr/bin/env python3
"""
Promote eligible triage/*.md entries into review_queue/ as human-review items.

Does not move or delete triage files. Does not edit atlas-stack.md.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def ensure_dirs() -> None:
    root = _repo_root()
    for name in ("review_queue", "review_approved", "review_rejected"):
        (root / name).mkdir(parents=True, exist_ok=True)


def _section_after(md: str, title: str) -> str:
    """Body of ## title until next ## or EOF."""
    pattern = re.compile(
        rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(md)
    return m.group(1).strip() if m else ""


def parse_triage(md: str) -> dict[str, str]:
    cls = _section_after(md, "Classification")
    impact = _section_after(md, "Atlas Stack impact")
    action = _section_after(md, "Recommended action")

    def bullet_value(section: str, prefix: str) -> str:
        for line in section.splitlines():
            line = line.strip()
            if line.lower().startswith(prefix.lower()):
                _, _, rest = line.partition(":")
                return rest.strip()
        return ""

    return {
        "type": bullet_value(cls, "- Type").lower(),
        "priority": bullet_value(cls, "- Priority").lower(),
        "requires_approval": bullet_value(cls, "- Requires approval").lower(),
        "add_to_stack": bullet_value(impact, "- Add to stack").lower(),
        "suggested_stack_item": bullet_value(impact, "- Suggested stack item").strip(),
        "recommended_action": action,
    }


def promotion_reasons(d: dict[str, str]) -> list[str]:
    reasons: list[str] = []
    if d.get("add_to_stack") == "yes":
        reasons.append("Triage set “Add to stack” to yes.")
    if d.get("type") == "decision" and d.get("requires_approval") == "yes":
        reasons.append("Type is decision and “Requires approval” is yes.")
    if d.get("priority") == "high":
        reasons.append("Priority is high.")
    return reasons


def should_promote(d: dict[str, str]) -> bool:
    return bool(promotion_reasons(d))


def _basename_already_in_review_flow(root: Path, basename: str) -> bool:
    """True if this triage basename already has a review artifact anywhere."""
    for sub in ("review_queue", "review_approved", "review_rejected"):
        if (root / sub / basename).is_file():
            return True
    return False


def render_review(
    triage_filename: str,
    reasons: list[str],
    proposed_action: str,
    stack_item: str,
) -> str:
    why = "\n".join(f"- {r}" for r in reasons)
    stack_line = stack_item if stack_item else "none"
    action_line = re.sub(r"\s+", " ", proposed_action).strip() or "(none)"
    return (
        "# Review Queue Item\n"
        "\n"
        f"Source triage file: {triage_filename}\n"
        "\n"
        "## Why surfaced\n"
        f"{why}\n"
        "\n"
        "## Proposed action\n"
        f"- {action_line}\n"
        "\n"
        "## Proposed Atlas Stack item\n"
        f"- {stack_line}\n"
        "\n"
        "## Human decision\n"
        "- Status: pending\n"
        "- Decision: undecided\n"
        "- Notes:\n"
        "\n"
    )


def main() -> None:
    ensure_dirs()
    root = _repo_root()
    triage_dir = root / "triage"
    queue_dir = root / "review_queue"

    files = sorted(triage_dir.glob("*.md"))
    scanned = len(files)
    promoted = 0

    for path in files:
        raw = path.read_text(encoding="utf-8")
        try:
            fields = parse_triage(raw)
        except Exception as e:
            print(f"Parse error {path.name}: {e}", file=sys.stderr)
            continue

        if not should_promote(fields):
            continue

        if _basename_already_in_review_flow(root, path.name):
            continue

        out_path = queue_dir / path.name

        reasons = promotion_reasons(fields)
        doc = render_review(
            path.name,
            reasons,
            fields.get("recommended_action", ""),
            fields.get("suggested_stack_item", ""),
        )
        out_path.write_text(doc, encoding="utf-8")
        promoted += 1

    # Skipped = not newly promoted (ineligible, parse errors, or basename already in queue/approved/rejected)
    skipped = scanned - promoted
    print(f"Scanned {scanned} triage files")
    print(f"Promoted {promoted} items to review_queue")
    print(f"Skipped {skipped} items")


if __name__ == "__main__":
    main()
