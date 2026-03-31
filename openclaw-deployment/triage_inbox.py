#!/usr/bin/env python3
"""
Rule-based inbox triage: inbox/*.md -> triage/*.md, then move originals to inbox_processed/.

Deterministic heuristics only — no AI, no atlas-stack edits.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def ensure_dirs() -> None:
    root = _repo_root()
    for name in ("inbox", "inbox_processed", "decisions", "triage"):
        (root / name).mkdir(parents=True, exist_ok=True)


def parse_inbox_email(content: str) -> dict[str, str]:
    lines = content.splitlines()
    subject = ""
    if lines and lines[0].startswith("#"):
        subject = lines[0].lstrip("#").strip()

    from_hdr = ""
    date_hdr = ""
    body_lines: list[str] = []
    in_body = False

    for line in lines[1:]:
        if line.strip() == "---":
            in_body = True
            continue
        if in_body:
            body_lines.append(line)
            continue
        if line.startswith("**From:**"):
            from_hdr = line.replace("**From:**", "").strip()
        elif line.startswith("**Date:**"):
            date_hdr = line.replace("**Date:**", "").strip()

    return {
        "subject": subject,
        "from": from_hdr,
        "date": date_hdr,
        "body": "\n".join(body_lines).strip(),
    }


def _norm(s: str) -> str:
    return s.lower()


def _strip_urls(s: str) -> str:
    return re.sub(r"https?://[^\s>]+", "", s)


def _has_legal_context(text_norm: str) -> bool:
    """True if subject/body looks like a legal / litigation matter."""
    if any(
        x in text_norm
        for x in (
            "lawsuit",
            "litigation",
            "court",
            "complaint",
            "counsel",
            "filing",
            "defendant",
            "plaintiff",
            "subpoena",
            "deposition",
        )
    ):
        return True
    if re.search(r"\blegal\b", text_norm) or re.search(r"\bcase\b", text_norm):
        return True
    if "deadline" in text_norm and (
        re.search(r"\b(cv|case|docket|motion|hearing|trial)\b", text_norm)
        or "lawsuit" in text_norm
        or "court" in text_norm
    ):
        return True
    return False


def _legal_suggested_stack_item(subject: str, text_norm: str) -> str:
    """Shorter, operational stack title; prefer docket / case id when present."""
    combined = f"{subject} {text_norm}"
    m = re.search(
        r"\(([A-Z]{1,3}[\d]{4}-[\d]+)\)",
        subject,
        re.I,
    ) or re.search(r"\b(cv[\d]{4}-\d+)\b", combined, re.I)
    if m:
        cid = m.group(1).upper()
        return f"Legal case {cid} — deadlines, filings, next step"
    short = subject.split("–")[0].split("—")[0].split(" - ")[0].strip()
    if len(short) > 72:
        short = short[:69] + "…"
    return short if short else "Legal matter — review & next steps"


def _payment_context_action(text_norm: str, priority: str) -> str | None:
    """Return payment-focused action if applicable (non-legal primary)."""
    money_hint = any(
        k in text_norm
        for k in (
            "pay",
            "payment",
            "invoice",
            "wire",
            " ach",
            "ach ",
            "remit",
            "amount due",
            "balance due",
        )
    )
    urgent_due = priority == "high" and any(
        k in text_norm for k in ("due", "deadline", "urgent")
    )
    if money_hint or (
        urgent_due and any(k in text_norm for k in ("$", "invoice", "fee", "balance", "amount"))
    ):
        return (
            "Confirm amount owed, due date, payee, and payment method; verify instructions "
            "against prior records; execute payment only if appropriate; retain confirmation."
        )
    return None


def classify(
    subject: str, from_hdr: str, body: str
) -> tuple[str, str, str, str, str, str, str, str]:
    """
    Returns:
      msg_type, priority, requires_approval, add_stack, suggested_stack,
      summary, recommended_action, notes
    """
    text = _norm(subject + "\n" + body)
    from_l = _norm(from_hdr)
    text_no_urls = _norm(_strip_urls(subject + "\n" + body))

    urgent_kw = ("pay", "payment", "due", "urgent", "deadline")
    priority = "high" if any(k in text for k in urgent_kw) else "medium"

    decision_signals = (
        "should we ",
        "which ",
        "could you ",
        "would you ",
        "your choice",
        "please choose",
        "pick one",
        "vote ",
        "do you want",
        "can we ",
    )
    has_question = "?" in text_no_urls

    task_signals = (
        "please do",
        "need to",
        "follow up",
        "follow-up",
        "please call",
        "call me",
        " schedule",
        "please review",
        "please send",
        "please complete",
        "please approve",
    )
    task_word_call = bool(re.search(r"\bcall\b", text))

    msg_type = "unknown"
    if has_question or any(s in text for s in decision_signals):
        msg_type = "decision"
    elif any(s in text for s in task_signals) or task_word_call:
        msg_type = "task"
    elif any(
        x in from_l
        for x in (
            "no-reply",
            "noreply",
            "donotreply",
            "mailer-daemon",
            "notifications@",
        )
    ):
        msg_type = "reference"
    else:
        msg_type = "communication"

    if msg_type == "unknown" and (
        "security alert" in _norm(subject)
        or "sign-in" in text
        or "authenticator" in text
    ):
        msg_type = "reference"

    if msg_type == "reference" and priority != "high":
        priority = "low"

    requires = (
        "yes"
        if priority == "high" or "pay" in text or "payment" in text
        else "no"
    )

    add_stack = "yes" if msg_type in ("task", "decision") else "no"

    one_line = re.sub(r"\s+", " ", body).strip()
    snippet = (one_line[:180] + "…") if len(one_line) > 180 else one_line
    summary = f"{subject}".strip()
    if snippet:
        summary = f"{summary} — {snippet}" if summary else snippet

    legal = _has_legal_context(text)

    if legal:
        if has_question or any(s in text for s in decision_signals):
            msg_type = "decision"
        elif msg_type in ("reference", "communication", "unknown"):
            msg_type = "task"
        if legal and priority == "low":
            priority = "medium"
        add_stack = "yes" if msg_type in ("task", "decision") else "no"

    if msg_type == "task":
        action = "Complete the requested work and confirm outcome."
    elif msg_type == "decision":
        action = "Gather options, decide, and document the outcome."
    elif msg_type == "reference":
        action = "Skim for relevance; archive or file if no action needed."
    elif msg_type == "communication":
        action = "Read and reply or delegate as appropriate."
    else:
        action = "Review manually and assign type and next step."

    suggested = f"{subject}"[:120].strip() if add_stack == "yes" else "none"

    if legal:
        summary = f"[Legal matter] {summary}" if summary else "[Legal matter]"
        action = (
            "Review the matter; extract and calendar all deadlines; identify required filings "
            "and documents; determine the next procedural step; assign an owner and follow-up date."
        )
        pay_supplement = "pay" in text or "payment" in text or "invoice" in text
        if pay_supplement:
            action += (
                " If payment is requested, confirm amount, payee, method, and due date before paying."
            )
        if add_stack == "yes":
            suggested = _legal_suggested_stack_item(subject, text)
    else:
        pay_action = _payment_context_action(text, priority)
        if pay_action:
            action = pay_action

    notes = ""
    if msg_type == "reference":
        notes = "Automated or bulk sender; low chance of two-way thread."

    return (
        msg_type,
        priority,
        requires,
        add_stack,
        suggested,
        summary,
        action,
        notes,
    )


def render_triage(
    source_name: str,
    fields: dict[str, str],
    cls: tuple[str, str, str, str, str, str, str, str],
) -> str:
    (
        msg_type,
        priority,
        requires,
        add_stack,
        suggested,
        summary,
        action,
        notes,
    ) = cls
    lines = [
        "# Inbox Triage",
        "",
        f"Source file: {source_name}",
        "",
        "## Classification",
        f"- Type: {msg_type}",
        f"- Priority: {priority}",
        f"- Requires approval: {requires}",
        "",
        "## Summary",
        summary,
        "",
        "## Recommended action",
        action,
        "",
        "## Atlas Stack impact",
        f"- Add to stack: {add_stack}",
        f"- Suggested stack item: {suggested}",
        "",
        "## Notes",
        notes if notes else "_none_",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ensure_dirs()
    root = _repo_root()
    inbox = root / "inbox"
    triage_dir = root / "triage"
    processed = root / "inbox_processed"

    md_files = sorted(inbox.glob("*.md"))
    n_processed = 0
    n_triage = 0
    n_moved = 0

    for path in md_files:
        raw = path.read_text(encoding="utf-8")
        fields = parse_inbox_email(raw)
        cls = classify(
            fields["subject"],
            fields["from"],
            fields["body"],
        )
        out_name = path.name
        triage_path = triage_dir / out_name
        triage_path.write_text(
            render_triage(out_name, fields, cls),
            encoding="utf-8",
        )
        n_triage += 1
        dest = processed / path.name
        shutil.move(str(path), str(dest))
        n_processed += 1
        n_moved += 1

    print(f"Processed {n_processed} inbox files")
    print(f"Created {n_triage} triage files")
    print(f"Moved {n_moved} originals to inbox_processed/")


if __name__ == "__main__":
    main()
