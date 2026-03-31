#!/usr/bin/env python3
"""
Vesper review-queue tools for agent integration (read-only).

Import these functions from Cursor/OpenClaw or other hosts — no side effects.
Set DEBUG_VESPER_REVIEW=1 for stderr traces when tools run.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from vesper_review import ReviewItem, format_item_brief, load_all_review_items

_DEFAULT_REPO = Path(__file__).resolve().parent

# --- Executive briefing (read-only, heuristic bands) ---------------------------------


def _trim(s: str, n: int) -> str:
    s = re.sub(r"\s+", " ", (s or "").strip())
    return (s[: n - 1] + "…") if len(s) > n else s


def _combined_text_lower(it: ReviewItem) -> str:
    parts = [
        it.display_title(),
        it.triage_summary,
        it.email_body_snippet,
        it.proposed_action,
        " ".join(it.why_surfaced),
        it.proposed_stack_item,
        it.email_date or "",
    ]
    return " ".join(p for p in parts if p).lower()


def urgency_score(it: ReviewItem) -> int:
    """0–100; higher = more time-sensitive / escalation (inspectable heuristics)."""
    t = _combined_text_lower(it)
    s = 0
    for kw, w in (
        ("tomorrow", 32),
        ("today", 32),
        ("tonight", 28),
        ("asap", 26),
        ("urgent", 26),
        ("immediately", 24),
        ("right away", 22),
        ("deadline", 22),
        ("due by", 20),
        ("due date", 20),
        ("payment due", 28),
        ("wire by", 24),
        ("eod", 16),
        ("end of day", 16),
    ):
        if kw in t:
            s += w
    if re.search(r"\b(complaint|bbb|escalat|lawsuit|litigation)\b", t):
        s += 22
    if (it.triage_priority or "").lower() == "high":
        s += 18
    if (it.triage_requires_approval or "").lower() == "yes":
        s += 12
    return min(s, 100)


def importance_score(it: ReviewItem) -> int:
    """0–100; legal / financial / filing weight (not necessarily same-day)."""
    t = _combined_text_lower(it)
    s = 0
    for kw, w in (
        ("lawsuit", 28),
        ("litigation", 28),
        ("court", 22),
        ("filing", 22),
        ("filings", 22),
        ("counsel", 18),
        ("settlement", 22),
        ("subpoena", 28),
        ("defendant", 18),
        ("plaintiff", 18),
        ("payment", 16),
        ("invoice", 16),
        ("zelle", 18),
        ("refund", 16),
        ("wire transfer", 18),
    ):
        if kw in t:
            s += w
    if re.search(r"\$\s*[\d,]+", it.email_body_snippet or it.triage_summary or ""):
        s += 14
    if (it.triage_priority or "").lower() == "high":
        s += 16
    if (it.triage_type or "").lower() == "decision":
        s += 10
    return min(s, 100)


def classify_item_band(it: ReviewItem) -> str:
    """
    Return 'immediate' | 'high' | 'routine'.
    Immediate wins if urgency crosses threshold or urgency+risk combo.
    """
    u = urgency_score(it)
    imp = importance_score(it)
    t = _combined_text_lower(it)
    scheduling_routine = bool(
        re.search(
            r"\b(appointment|optometrist|schedule|scheduling|reservation|eye exam|costco)\b",
            t,
        )
    ) and not re.search(
        r"\b(lawsuit|litigation|court|filing|zelle|payment due|complaint|bbb|subpoena|settlement)\b",
        t,
    )
    if scheduling_routine and u < 40 and imp < 42:
        return "routine"
    urgentish = bool(
        re.search(
            r"\b(tomorrow|today|tonight|asap|urgent|deadline|due by|payment due|wire by|eod)\b",
            t,
        )
    )
    if u >= 48 or (u >= 32 and urgentish) or (u >= 28 and imp >= 24):
        return "immediate"
    if imp >= 38 or (it.triage_priority or "").lower() == "high":
        return "high"
    if imp >= 22 or (it.triage_type or "").lower() == "decision":
        return "high"
    return "routine"


def _timing_line(it: ReviewItem) -> str:
    t = _combined_text_lower(it)
    if "tomorrow" in t:
        return "Timing: based on current notes, the thread references **tomorrow**."
    if "today" in t or "tonight" in t:
        return "Timing: based on current notes, the thread references **today** / near-term."
    if "deadline" in t or "due by" in t or "due date" in t:
        return "Timing: appears to involve a **deadline**—exact date not extracted; check the source email."
    if it.email_date:
        return f"Timing: email header date (based on current notes): **{it.email_date}**."
    return "Timing: **no explicit deadline** appears in the extracted notes."


def _risk_if_delayed(it: ReviewItem) -> str:
    t = _combined_text_lower(it)
    if re.search(r"\b(bbb|complaint|escalat|reputat)", t):
        return "Risk if delayed: **escalation or reputational** exposure may increase."
    if re.search(r"\b(zelle|wire|payment|invoice|refund|\$)\b", t):
        return "Risk if delayed: **counterparty or cash-flow expectations** may be affected."
    if re.search(r"\b(lawsuit|litigation|court|filing|counsel|settlement)\b", t):
        return "Risk if delayed: **procedural or legal** timelines may be affected—verify with counsel if unsure."
    return "Risk if delayed: **follow-up may slip** relative to sender expectations."


def _why_matters(it: ReviewItem) -> str:
    if it.why_surfaced:
        return _trim(it.why_surfaced[0], 140)
    if it.triage_summary:
        return _trim(it.triage_summary.replace("\n", " "), 160)
    return _trim(it.proposed_action, 140) or "Surfaced by the pipeline for your review (based on current notes)."


def decision_needed_line(it: ReviewItem) -> str | None:
    """Crisp decision cue; None if nothing obvious (read-only, no invention)."""
    blob = _combined_text_lower(it)
    pa = _trim(it.proposed_action, 130)
    if (it.triage_type or "").lower() == "decision":
        return f"Decision needed: {pa}" if pa else "Decision needed: choose among options described in the thread (based on current notes)."
    if (it.triage_requires_approval or "").lower() == "yes":
        return (
            f"Decision needed: confirm approval path—{pa}"
            if pa
            else "Decision needed: confirm whether to approve the proposed next step (based on current notes)."
        )
    if re.search(r"\b(zelle|wire|payment due|pay by|invoice)\b", blob):
        return "Decision needed: confirm **whether payment should go out** and on what schedule (based on current notes)."
    if re.search(r"\b(appointment|optometrist|schedule)\b", blob):
        return "Decision needed: **scheduling preference**—e.g. earliest available vs. waiting for a specific window (based on current notes)."
    if importance_score(it) >= 35 and pa:
        return f"Decision needed: {pa}"
    return None


def _brief_item_block(it: ReviewItem) -> list[str]:
    title = it.display_title()
    lines = [
        f"- **{title}**",
        f"  - Why it matters: {_why_matters(it)}",
        f"  - {_timing_line(it)}",
        f"  - {_risk_if_delayed(it)}",
    ]
    dn = decision_needed_line(it)
    if dn:
        lines.append(f"  - {dn}")
    return lines


def _summary_sentence(items: list[ReviewItem], bands: dict[str, list[ReviewItem]]) -> str:
    n = len(items)
    if n == 0:
        return ""
    im, hi, ro = len(bands["immediate"]), len(bands["high"]), len(bands["routine"])
    parts = [f"You have **{n}** active review item(s)"]
    flavor: list[str] = []
    if im:
        flavor.append(f"**{im}** appear time-sensitive or escalation-adjacent" if im > 1 else "one appears **time-sensitive**")
    if hi:
        flavor.append(
            f"**{hi}** are legal-, filing-, or financial-weight" if hi > 1 else "one carries **legal / filing / financial** weight"
        )
    if ro and not (im or hi):
        flavor.append("all are **routine / scheduling**-style based on current notes")
    elif ro:
        flavor.append(f"**{ro}** look **routine** or administrative")
    if flavor:
        parts.append(": " + "; ".join(flavor) + ".")
    else:
        parts.append("—mix is **balanced** based on extracted signals.")
    return "".join(parts) + " All grounded in the local review queue only."


def format_executive_brief(items: list[ReviewItem]) -> str:
    """
    Structured executive-assistant briefing: Summary, Immediate action, High priority,
    Routine. Decision lines attached per item where appropriate. Read-only.
    """
    if not items:
        return (
            "Your review queue is empty — nothing is waiting for a decision right now. "
            "When the pipeline promotes something, it will show up here."
        )

    bands: dict[str, list[ReviewItem]] = {"immediate": [], "high": [], "routine": []}
    scored: list[tuple[ReviewItem, int, int]] = []
    for it in items:
        b = classify_item_band(it)
        bands[b].append(it)
        scored.append((it, urgency_score(it), importance_score(it)))

    def sort_band(lst: list[ReviewItem]) -> list[ReviewItem]:
        rank = {it.filename: (urgency_score(it), importance_score(it)) for it in lst}
        return sorted(lst, key=lambda x: rank[x.filename], reverse=True)

    for key in bands:
        bands[key] = sort_band(bands[key])

    lines: list[str] = []
    lines.append("## Summary")
    lines.append(_summary_sentence(items, bands))
    lines.append("")

    for section, label in (
        ("immediate", "## Immediate action"),
        ("high", "## High priority"),
        ("routine", "## Routine"),
    ):
        lines.append(label)
        bucket = bands[section]
        if not bucket:
            lines.append(
                "_Nothing in this band based on current keyword and triage signals._"
            )
        else:
            for it in bucket:
                lines.extend(_brief_item_block(it))
        lines.append("")

    lines.append("## Decision needed")
    lines.append(
        "_Actionable **Decision needed** lines are attached under each item in **Immediate action**, "
        "**High priority**, and **Routine** above—based only on extracted notes._"
    )
    return "\n".join(lines).strip()


def _is_broad_queue_question(ql: str) -> bool:
    return bool(
        re.search(
            r"\b(what\s+(emails?|came|arrived)|what'?s\s+in\s+(the\s+)?queue|inbox\s+review|"
            r"anything\s+new|need\s+attention|anything\s+urgent|what\s+should\s+i\s+(do|focus)|"
            r"what\s+matters|summar(y|ize)|brief|overview|tldr|full\s+picture|"
            r"what'?s\s+waiting|give\s+me\s+an?\s+update)\b",
            ql,
        )
    )


def _wants_topic_full_brief(q: str) -> bool:
    ql = q.lower()
    return bool(
        re.search(
            r"\b(full\s+brief|full\s+briefing|briefing\s+on|summarize\s+everything\s+about)\b",
            ql,
        )
    )


def _format_focused_matches(items: list[ReviewItem], question: str) -> str:
    qshort = _trim(question, 70)
    lines = [
        f"Here’s what matches your ask (**{qshort}**) — based only on current queue notes:\n",
    ]
    for it in items:
        lines.append(f"• **{it.display_title()}**")
        lines.append(f"  - Why it matters: {_why_matters(it)}")
        dn = decision_needed_line(it)
        if dn:
            lines.append(f"  - {dn}")
        lines.append(f"  - File: `{it.filename}`")
        lines.append("")
    lines.append(
        "_For a prioritized briefing across **all** queue items, ask for a summary or “what needs attention?”._"
    )
    return "\n".join(lines).strip()


def _repo(repo: Path | None) -> Path:
    return repo if repo is not None else _DEFAULT_REPO


def _dbg(msg: str) -> None:
    if os.environ.get("DEBUG_VESPER_REVIEW", "").strip() in ("1", "true", "yes", "on"):
        print(f"[vesper-review] {msg}", file=sys.stderr)


def user_message_targets_review_queue(text: str) -> bool:
    """
    Heuristic: user is asking about the local review queue / surfaced email context.
    Conservative on bare 'email' to reduce false positives.
    """
    if not text or not text.strip():
        return False
    tl = text.lower()

    if re.search(
        r"\b(review\s+queue|in\s+review|pending\s+review|surfaced\s+items?)\b",
        tl,
    ):
        return True
    if re.search(r"\b(gmail|inbox)\b", tl) and re.search(
        r"\b(what|any|show|list|summar|anything|came|new|there)\b", tl
    ):
        return True
    if re.search(
        r"\b(emails?)\b.*\b(came|in|new|there|have|got|waiting)\b", tl
    ) or re.search(
        r"\b(what|anything)\b.*\b(emails?|inbox|gmail)\b", tl
    ):
        return True
    if "anything about" in tl or "what about" in tl:
        return True
    if re.search(
        r"\b(what\s+needs\s+attention|anything\s+urgent|what\'?s\s+waiting|"
        r"what\s+should\s+i\s+focus|what\s+matters)\b",
        tl,
    ):
        return True
    if re.search(
        r"\b(what\'?s\s+in\s+(the\s+)?queue|what\s+is\s+in\s+(the\s+)?queue)\b",
        tl,
    ):
        return True
    if re.search(r"\b(show|list|give)\b.*\b(review|queue)\b", tl):
        return True
    return False


def _items(repo: Path | None) -> list[ReviewItem]:
    return load_all_review_items(_repo(repo))


def _tokens(q: str) -> set[str]:
    words = re.findall(r"[a-z0-9@._+-]+", q.lower())
    return {w for w in words if len(w) > 2 or w.isdigit()}


def _filter_items(items: list[ReviewItem], question: str) -> list[ReviewItem]:
    toks = _tokens(question)
    out: list[ReviewItem] = []
    for it in items:
        blob = it.search_blob()
        if any(t in blob for t in toks):
            out.append(it)
    return out


def get_review_queue_list(repo: Path | None = None) -> str:
    """Plain-text list of all review items (executive-assistant style)."""
    _dbg("get_review_queue_list")
    items = _items(repo)
    if not items:
        return (
            "Your review queue is empty — nothing is waiting for a decision right now. "
            "When the pipeline promotes something, it will show up here."
        )
    lines = [f"You have **{len(items)}** item(s) in review:\n"]
    for i, it in enumerate(items, start=1):
        lines.append(format_item_brief(it, index=i))
        lines.append("")
    return "\n".join(lines).strip()


def get_review_queue_summary(repo: Path | None = None) -> str:
    """Structured executive briefing of the full queue."""
    _dbg("get_review_queue_summary")
    items = _items(repo)
    if not items:
        return (
            "Quick brief: your review queue is clear. You're caught up on items the pipeline "
            "surfaced for human review."
        )
    return format_executive_brief(items)


def get_review_queue_latest(repo: Path | None = None) -> str:
    """Detail on the single newest review item."""
    _dbg("get_review_queue_latest")
    items = _items(repo)
    if not items:
        return "Nothing in review yet — the newest slot is empty."
    it = items[0]
    parts = ["Most recent review item:\n", format_item_brief(it), ""]
    dn = decision_needed_line(it)
    if dn:
        parts.append(f"{dn}\n")
    if it.triage_summary:
        parts.append("**Summary from triage:**\n")
        body = it.triage_summary.strip()[:1200]
        parts.append(body)
        if len(it.triage_summary) > 1200:
            parts.append("\n…(truncated)")
    return "\n".join(parts).strip()


def query_review_queue(question: str, repo: Path | None = None) -> str:
    """
    Answer a natural-language question using the same heuristics as vesper_cli ask.
    Read-only; grounded in local files only.
    """
    _dbg(f"query_review_queue: {question[:100]!r}")
    items = _items(repo)
    q = question.strip()
    ql = q.lower()

    if not items:
        return (
            "There's nothing in your review queue at the moment — no surfaced email threads "
            "to discuss. Once the pipeline promotes something, ask again."
        )

    if re.search(
        r"\b(what\s+(emails?|came|arrived)|what'?s\s+in\s+(the\s+)?queue|inbox\s+review|anything\s+new)\b",
        ql,
    ):
        return format_executive_brief(items)

    if re.search(
        r"\b(need\s+attention|urgent|priority|what\s+should\s+i\s+(do|focus)|what\s+matters)\b",
        ql,
    ):
        return format_executive_brief(items)

    if re.search(r"\b(how\s+many|count|number\s+of)\b", ql):
        return f"**{len(items)}** open review item(s) right now."

    if _is_broad_queue_question(ql) and not re.search(r"\babout\b", ql):
        return format_executive_brief(items)

    filtered = _filter_items(items, q)
    if filtered:
        if _wants_topic_full_brief(q):
            return format_executive_brief(filtered)
        return _format_focused_matches(filtered, q)

    parts = [
        "I don't have a tight match for that wording, so here's the queue at a glance:\n\n",
        format_executive_brief(items),
        "\n\nTip: name a topic (e.g. “optometrist”, “AmEx”) or ask “what needs attention?”.",
    ]
    return "".join(parts)


def maybe_answer_review_queue(user_message: str, repo: Path | None = None) -> str | None:
    """
    If the message appears to be about the review queue, return an answer string.
    Otherwise return None (host should handle normally).
    """
    if not user_message_targets_review_queue(user_message):
        return None
    _dbg(f"maybe_answer_review_queue matched: {user_message[:120]!r}")
    tl = user_message.lower()
    if re.search(r"\b(latest|most recent|newest|last one|just came)\b", tl):
        return get_review_queue_latest(repo)
    if re.search(r"\b(list|everything|all of them|enumerate)\b", tl) and re.search(
        r"\b(queue|review|items?)\b", tl
    ):
        return get_review_queue_list(repo)
    if re.search(r"\b(summar(y|ize)|brief|overview|tldr)\b", tl) and not re.search(
        r"\babout\b", tl
    ):
        return get_review_queue_summary(repo)
    return query_review_queue(user_message, repo)
