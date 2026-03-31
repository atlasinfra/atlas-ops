#!/usr/bin/env python3
"""
Read-only awareness layer for review_queue/ items.

Loads review markdown, linked triage (if present), and linked inbox capture (if present).
No side effects, no network, no Gmail writes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def _section_after(md: str, title: str) -> str:
    pattern = re.compile(
        rf"^## {re.escape(title)}\s*\n(.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(md)
    return m.group(1).strip() if m else ""


def _bullet_lines(section: str) -> list[str]:
    out: list[str] = []
    for line in section.splitlines():
        line = line.strip()
        if line.startswith("- "):
            out.append(line[2:].strip())
    return out


def _first_bullet(section: str) -> str:
    lines = _bullet_lines(section)
    return lines[0] if lines else ""


def _parse_human_decision(section: str) -> dict[str, str]:
    d = {"status": "", "decision": "", "notes": ""}
    for line in section.splitlines():
        line = line.strip()
        if line.lower().startswith("- status:"):
            d["status"] = line.partition(":")[2].strip()
        elif line.lower().startswith("- decision:"):
            d["decision"] = line.partition(":")[2].strip()
        elif line.lower().startswith("- notes:"):
            d["notes"] = line.partition(":")[2].strip()
    return d


def _parse_source_line(md: str, label: str) -> str:
    for line in md.splitlines():
        line = line.strip()
        if line.lower().startswith(label.lower()):
            _, _, rest = line.partition(":")
            return rest.strip()
    return ""


def _parse_filename_meta(name: str) -> tuple[datetime | None, str]:
    """Return (sort time from prefix, gmail id) from review/triage filename."""
    m = re.match(
        r"^(\d{4}-\d{2}-\d{2})_(\d{2}-\d{2}-\d{2})__(.+)\.md$",
        name,
        re.I,
    )
    if not m:
        return None, ""
    date_s, time_s, gid = m.group(1), m.group(2), m.group(3)
    try:
        ts = datetime.strptime(f"{date_s}_{time_s}", "%Y-%m-%d_%H-%M-%S")
    except ValueError:
        ts = None
    return ts, gid


def _parse_inbox_capture(content: str) -> dict[str, str]:
    lines = content.splitlines()
    subject = ""
    if lines and lines[0].startswith("#"):
        subject = lines[0].lstrip("#").strip()
    from_hdr = ""
    date_hdr = ""
    gmail_id = ""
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
        elif line.startswith("**Gmail message id:**"):
            gmail_id = line.replace("**Gmail message id:**", "").strip()
    body = "\n".join(body_lines).strip()
    return {
        "subject": subject,
        "from": from_hdr,
        "date": date_hdr,
        "gmail_message_id": gmail_id,
        "body": body,
    }


def _parse_triage_classification(md: str) -> dict[str, str]:
    cls = _section_after(md, "Classification")
    d: dict[str, str] = {}
    for line in cls.splitlines():
        line = line.strip()
        if line.lower().startswith("- type:"):
            d["type"] = line.partition(":")[2].strip()
        elif line.lower().startswith("- priority:"):
            d["priority"] = line.partition(":")[2].strip()
        elif line.lower().startswith("- requires approval:"):
            d["requires_approval"] = line.partition(":")[2].strip()
    d["summary"] = _section_after(md, "Summary")
    return d


@dataclass
class ReviewItem:
    """Structured view of one review_queue item + optional linked sources."""

    filename: str
    sort_time: datetime | None
    gmail_message_id: str
    proposed_stack_item: str
    proposed_action: str
    why_surfaced: list[str] = field(default_factory=list)
    human_status: str = ""
    human_decision: str = ""
    human_notes: str = ""
    source_triage_file: str = ""
    triage_type: str = ""
    triage_priority: str = ""
    triage_requires_approval: str = ""
    triage_summary: str = ""
    email_subject: str = ""
    email_from: str = ""
    email_date: str = ""
    email_body_snippet: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "filename": self.filename,
            "sort_time": self.sort_time.isoformat() if self.sort_time else None,
            "gmail_message_id": self.gmail_message_id,
            "proposed_stack_item": self.proposed_stack_item,
            "proposed_action": self.proposed_action,
            "why_surfaced": self.why_surfaced,
            "human_status": self.human_status,
            "human_decision": self.human_decision,
            "human_notes": self.human_notes,
            "source_triage_file": self.source_triage_file,
            "triage_type": self.triage_type,
            "triage_priority": self.triage_priority,
            "triage_requires_approval": self.triage_requires_approval,
            "triage_summary": self.triage_summary,
            "email_subject": self.email_subject,
            "email_from": self.email_from,
            "email_date": self.email_date,
            "email_body_snippet": self.email_body_snippet,
        }

    def display_title(self) -> str:
        if self.email_subject:
            return self.email_subject
        if self.proposed_stack_item:
            return self.proposed_stack_item
        return self.filename

    def search_blob(self) -> str:
        parts = [
            self.filename,
            self.gmail_message_id,
            self.proposed_stack_item,
            self.proposed_action,
            " ".join(self.why_surfaced),
            self.triage_summary,
            self.email_subject,
            self.email_from,
            self.email_body_snippet,
            self.triage_type,
            self.triage_priority,
        ]
        return "\n".join(p for p in parts if p).lower()


def load_review_item(path: Path, repo: Path | None = None) -> ReviewItem:
    repo = repo or _repo_root()
    raw = path.read_text(encoding="utf-8")
    st, gid = _parse_filename_meta(path.name)

    src_triage = _parse_source_line(raw, "Source triage file")
    why = _bullet_lines(_section_after(raw, "Why surfaced"))
    proposed_action = _first_bullet(_section_after(raw, "Proposed action"))
    if not proposed_action:
        proposed_action = _section_after(raw, "Proposed action").strip()
    proposed_stack = _first_bullet(_section_after(raw, "Proposed Atlas Stack item"))
    hd = _parse_human_decision(_section_after(raw, "Human decision"))

    item = ReviewItem(
        filename=path.name,
        sort_time=st,
        gmail_message_id=gid,
        proposed_stack_item=proposed_stack,
        proposed_action=proposed_action,
        why_surfaced=why,
        human_status=hd.get("status", ""),
        human_decision=hd.get("decision", ""),
        human_notes=hd.get("notes", ""),
        source_triage_file=src_triage,
    )

    if src_triage:
        tpath = repo / "triage" / src_triage
        if tpath.is_file():
            traw = tpath.read_text(encoding="utf-8")
            tc = _parse_triage_classification(traw)
            item.triage_type = tc.get("type", "")
            item.triage_priority = tc.get("priority", "")
            item.triage_requires_approval = tc.get("requires_approval", "")
            item.triage_summary = tc.get("summary", "")
            inbox_name = _parse_source_line(traw, "Source file")
            if inbox_name:
                for sub in ("inbox_processed", "inbox"):
                    ip = repo / sub / inbox_name
                    if ip.is_file():
                        inv = _parse_inbox_capture(ip.read_text(encoding="utf-8"))
                        item.email_subject = inv.get("subject", "")
                        item.email_from = inv.get("from", "")
                        item.email_date = inv.get("date", "")
                        item.email_body_snippet = inv.get("body", "")[:2000]
                        if inv.get("gmail_message_id"):
                            item.gmail_message_id = inv["gmail_message_id"]
                        break

    if not item.gmail_message_id and gid:
        item.gmail_message_id = gid

    return item


def load_all_review_items(repo: Path | None = None) -> list[ReviewItem]:
    repo = repo or _repo_root()
    qdir = repo / "review_queue"
    if not qdir.is_dir():
        return []
    items: list[ReviewItem] = []
    for path in sorted(qdir.glob("*.md")):
        try:
            items.append(load_review_item(path, repo))
        except OSError:
            continue

    def sort_key(it: ReviewItem) -> tuple[float, str]:
        if it.sort_time:
            return (it.sort_time.timestamp(), it.filename)
        return (float("-inf"), it.filename)

    items.sort(key=sort_key, reverse=True)
    return items


def format_item_brief(it: ReviewItem, index: int | None = None) -> str:
    prefix = f"{index}. " if index is not None else ""
    title = it.display_title()
    lines = [
        f"{prefix}**{title}**",
        f"   Status: {it.human_status or 'unknown'} · Priority: {it.triage_priority or '—'} · Type: {it.triage_type or '—'}",
    ]
    if it.email_from:
        lines.append(f"   From: {it.email_from}")
    if it.email_date:
        lines.append(f"   Date: {it.email_date}")
    if it.proposed_action:
        lines.append(f"   Next (proposed): {it.proposed_action[:200]}{'…' if len(it.proposed_action) > 200 else ''}")
    if it.triage_summary and it.triage_summary != title:
        snip = it.triage_summary.replace("\n", " ")[:180]
        lines.append(f"   Context: {snip}{'…' if len(it.triage_summary) > 180 else ''}")
    lines.append(f"   File: {it.filename}")
    return "\n".join(lines)
