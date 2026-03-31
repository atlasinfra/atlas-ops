# Vesper review layer (read-only)

## Purpose

Layers **3 (awareness)** and **4 (interaction)** over the existing Gmail pipeline:

- **Awareness:** Read and interpret markdown files in `review_queue/`, plus linked **triage** and **inbox_processed** sources when present.
- **Interaction:** Answer simple natural-language questions via a local CLI — summaries, lists, keyword-style lookup.

This is **not** layer 5: **no** sending mail, **no** calendar changes, **no** scheduling actions, **no** Gmail writes, **no** external API calls from these tools.

## Scope

| In scope | Out of scope |
|----------|----------------|
| Parse `review_queue/*.md` | Approve/reject automation |
| Resolve `Source triage file` → `triage/` | OpenClaw / LLM gateway |
| Resolve triage `Source file` → `inbox_processed/` or `inbox/` | Web UI |
| CLI: `list`, `summary`, `latest`, `ask` | Training models |

## Commands

Run from the repo root (`openclaw-deployment`):

```bash
cd /Users/atlas/atlas-core/workspace/openclaw-deployment

python3 vesper_cli.py list
python3 vesper_cli.py summary
python3 vesper_cli.py latest
python3 vesper_cli.py ask "what emails came in?"
python3 vesper_cli.py ask "anything about optometrist?"
python3 vesper_cli.py ask "what needs attention?"
```

Optional:

```bash
python3 vesper_cli.py --repo /path/to/openclaw-deployment summary
```

## Examples

**List everything waiting for review**

```bash
python3 vesper_cli.py list
```

**Short executive brief**

```bash
python3 vesper_cli.py summary
```

**Newest item only**

```bash
python3 vesper_cli.py latest
```

**Natural-language (heuristic)**

```bash
python3 vesper_cli.py ask "what's in the queue?"
python3 vesper_cli.py ask "anything about settlement?"
python3 vesper_cli.py ask "how many items?"
```

## How it works

1. **`vesper_review.py`** loads each `review_queue/*.md`, parses sections (Why surfaced, Proposed action, Atlas Stack item, Human decision).
2. Filename pattern `YYYY-MM-DD_HH-MM-SS__<gmail_id>.md` provides sort order (newest first) and a fallback Gmail id.
3. If `triage/<Source triage file>` exists, classification and summary are merged.
4. If `inbox_processed/<Source file>` (or `inbox/`) exists, subject, From, Date, body snippet are merged.

## Limitations

- **`ask`** uses **keywords and regex heuristics**, not an LLM. Paraphrases may fall back to a generic summary.
- If triage or inbox files were removed, you still see review fields but less email context.
- **Read-only:** does not modify `review_queue/`, `atlas-stack.md`, or Gmail.

## Related pipeline

Ingest → triage → promote still owns **creating** review items. This layer only **reads** them.

## Agent / Cursor integration

For chat-based access with automatic routing, see **[vesper-agent-integration.md](vesper-agent-integration.md)** (`vesper_agent_tools.py`, Cursor rules). Broad queue questions return a **structured executive briefing** (Summary → Immediate → High → Routine).
