# Vesper agent integration (review queue)

## What was wired

- **`vesper_agent_tools.py`** — Importable API for any host (Cursor, OpenClaw, scripts):
  - `user_message_targets_review_queue(text) -> bool` — lightweight intent heuristic
  - `maybe_answer_review_queue(message) -> str | None` — returns an answer if the message is queue-related, else `None`
  - `get_review_queue_summary()`, `get_review_queue_list()`, `get_review_queue_latest()`, `query_review_queue(question)` — direct calls
  - **`format_executive_brief(items)`** — structured briefing (Summary → Immediate action → High priority → Routine → Decision needed pointer)
  - **`urgency_score`**, **`importance_score`**, **`classify_item_band`**, **`decision_needed_line`** — inspectable heuristics (read-only)

- **`vesper_cli.py`** — Now calls the same functions in `vesper_agent_tools.py` (single source of truth).

- **Cursor rule** — `workspace/.cursor/rules/vesper-review-queue.mdc` (applies to `**/openclaw-deployment/**`): instructs the in-IDE agent to run `maybe_answer_review_queue` instead of guessing.

There is **no in-repo OpenClaw chat loop**; OpenClaw or other shells should import `vesper_agent_tools` the same way or call `vesper_cli.py` as a subprocess.

## Read-only scope

This integration is **layers 3–4 only**: read and summarize `review_queue/` (plus linked triage/inbox files via `vesper_review.py`). **No** sending email, **no** calendar writes, **no** Gmail mutations, **no** autonomous approvals.

## Executive briefing format

Broad prompts (e.g. “what emails came in?”, “what’s in review?”, “what needs attention?”, “give me a summary”, “anything urgent?”) return a **structured briefing**, not a flat bullet list:

1. **Summary** — One sentence: total active items + qualitative mix (time-sensitive, legal/financial, routine), explicitly grounded in the queue.
2. **Immediate action** — Items with high **urgency** signals (e.g. today/tomorrow, deadline language, escalation, triage high + time pressure).
3. **High priority** — Important but not necessarily same-day: legal/filing/financial weight or triage **high** / **decision** when not caught as immediate.
4. **Routine** — Scheduling/admin-style threads (e.g. appointments) when urgency and legal/financial scores stay low.
5. **Decision needed** — Section header points to inline **Decision needed:** lines under each item; those lines are derived only from extracted notes (no invented facts).

### Prioritization (high level)

- **`urgency_score` (0–100):** keyword hits (e.g. tomorrow, today, ASAP, urgent, deadline, payment due), triage **high**, requires approval, complaint/escalation language.
- **`importance_score` (0–100):** legal/filing/financial keywords, dollar amounts in extracted body, triage **high**, **decision** type.
- **`classify_item_band`:** assigns **immediate** first if urgency thresholds or urgency+importance combine; else **high** if importance/triage warrants; **scheduling** threads without legal/payment stress route to **routine** early.

Narrow topic questions (e.g. “anything about optometrist?”) stay **short and focused** unless the user asks for a **full briefing** on that topic (`full brief`, `briefing on`, etc.).

**`get_review_queue_list`** remains a **flat enumerated list** for explicit list-style requests.

## How the tool is invoked

From repo root `openclaw-deployment/`:

```python
from vesper_agent_tools import maybe_answer_review_queue

reply = maybe_answer_review_queue("what emails came in?")
if reply is not None:
    # use reply as grounded answer
    ...
```

Or direct queries:

```python
from vesper_agent_tools import get_review_queue_summary, query_review_queue

get_review_queue_summary()
query_review_queue("anything about optometrist?")
```

CLI (unchanged for humans):

```bash
python3 vesper_cli.py summary
python3 vesper_cli.py ask "what needs attention?"
```

## Prompts that should trigger queue-aware behavior

Typical matches for `user_message_targets_review_queue` / `maybe_answer_review_queue`:

- “What emails came in?” / “What’s in my inbox?” (with review context)
- “What’s in review?” / “What’s in the queue?”
- “Anything urgent?” / “What needs attention?”
- “Anything about optometrist?” / “What about settlement?”
- “Summarize the review queue” / “Latest review item”

## Observability

Set **`DEBUG_VESPER_REVIEW=1`** to print `[vesper-review] …` lines to stderr when tools run.

## Routing hook location

- **Cursor:** `.cursor/rules/vesper-review-queue.mdc` at the **workspace** root (`atlas-core/workspace`), scoped with `globs` to `openclaw-deployment`.
- **Python:** `vesper_agent_tools.maybe_answer_review_queue` — call from your agent’s message handler when `user_message_targets_review_queue` is true, or always try `maybe_answer_review_queue` first and fall back if `None`.

## Related docs

- `docs/vesper-review-layer.md` — CLI and file layout
