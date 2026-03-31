#!/usr/bin/env python3
"""
Read-only Gmail ingest using the Gmail API.

Expects OAuth client JSON at:
  <repo>/credentials/gmail-oauth-client.json

First successful auth writes a user token to:
  <repo>/credentials/gmail-token.json
  (credentials/ is gitignored — do not commit tokens or client secrets.)

Install:
  pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client

Usage:
  python3 gmail_ingest.py --max 20
  python3 gmail_ingest.py --query "is:unread" --max 50 --json
  python3 gmail_ingest.py --max 10 --write-files
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _repo_root() -> Path:
    return Path(__file__).resolve().parent


def _credentials_dir() -> Path:
    d = _repo_root() / "credentials"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _inbox_dir() -> Path:
    d = _repo_root() / "inbox"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _decode_body_data(data: str) -> str:
    if not data:
        return ""
    pad = "=" * ((4 - len(data) % 4) % 4)
    return base64.urlsafe_b64decode(data + pad).decode("utf-8", errors="replace")


def _collect_plain_parts(payload: dict, out: list[str]) -> None:
    if not payload:
        return
    mime = payload.get("mimeType") or ""
    data = payload.get("body", {}).get("data")
    if mime == "text/plain" and data:
        out.append(_decode_body_data(data))
    for part in payload.get("parts") or []:
        _collect_plain_parts(part, out)


def extract_plain_text_body(payload: dict) -> str:
    chunks: list[str] = []
    _collect_plain_parts(payload or {}, chunks)
    return "\n\n".join(chunks).strip()


def _internal_date_ts(internal_date_ms: str | None) -> str:
    if not internal_date_ms:
        return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    ms = int(internal_date_ms)
    return datetime.fromtimestamp(ms / 1000.0).strftime("%Y-%m-%d_%H-%M-%S")


def _inbox_path_for_message(inbox: Path, mid: str) -> Path | None:
    matches = list(inbox.glob(f"*__{mid}.md"))
    return matches[0] if matches else None


def _build_markdown_doc(
    subject: str | None,
    from_hdr: str | None,
    date_hdr: str | None,
    mid: str,
    body: str,
) -> str:
    lines = [
        f"# {subject or '(no subject)'}",
        "",
        f"**From:** {from_hdr or ''}",
        f"**Date:** {date_hdr or ''}",
        f"**Gmail message id:** {mid}",
        "",
        "---",
        "",
        body if body else "_(no plain text body available)_",
        "",
    ]
    return "\n".join(lines)


def get_service():
    creds_dir = _credentials_dir()
    client_path = creds_dir / "gmail-oauth-client.json"
    token_path = creds_dir / "gmail-token.json"

    if not client_path.is_file():
        print(f"Missing OAuth client file: {client_path}", file=sys.stderr)
        sys.exit(1)

    creds = None
    if token_path.is_file():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(client_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")

    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def fetch_messages(service, query: str, max_results: int) -> list[dict]:
    out: list[dict] = []
    req = (
        service.users()
        .messages()
        .list(userId="me", q=query or None, maxResults=max_results)
    )
    resp = req.execute()
    messages = resp.get("messages") or []
    for m in messages:
        mid = m["id"]
        full = (
            service.users()
            .messages()
            .get(userId="me", id=mid, format="metadata", metadataHeaders=["Subject", "From", "Date"])
            .execute()
        )
        headers = {h["name"]: h["value"] for h in full.get("payload", {}).get("headers", [])}
        out.append(
            {
                "id": mid,
                "threadId": full.get("threadId"),
                "snippet": full.get("snippet"),
                "subject": headers.get("Subject"),
                "from": headers.get("From"),
                "date": headers.get("Date"),
                "labelIds": full.get("labelIds"),
                "internalDate": full.get("internalDate"),
            }
        )
    return out


def write_message_files(service, rows: list[dict]) -> tuple[int, list[str]]:
    inbox = _inbox_dir()
    written = 0
    names: list[str] = []
    for r in rows:
        mid = r["id"]
        if _inbox_path_for_message(inbox, mid) is not None:
            continue
        full = (
            service.users()
            .messages()
            .get(userId="me", id=mid, format="full")
            .execute()
        )
        headers = {
            h["name"]: h["value"]
            for h in full.get("payload", {}).get("headers", [])
        }
        subject = r.get("subject") or headers.get("Subject")
        from_hdr = r.get("from") or headers.get("From")
        date_hdr = r.get("date") or headers.get("Date")
        internal = str(full.get("internalDate") or r.get("internalDate") or "")
        ts = _internal_date_ts(internal or None)
        body = extract_plain_text_body(full.get("payload") or {})
        doc = _build_markdown_doc(subject, from_hdr, date_hdr, mid, body)
        fname = f"{ts}__{mid}.md"
        path = inbox / fname
        path.write_text(doc, encoding="utf-8")
        written += 1
        names.append(fname)
    return written, names


def main() -> None:
    p = argparse.ArgumentParser(description="Gmail read-only ingest")
    p.add_argument("--query", default="", help='Gmail search query, e.g. is:unread')
    p.add_argument("--max", type=int, default=20, help="Max messages to fetch")
    p.add_argument("--json", action="store_true", help="Print JSON lines")
    p.add_argument(
        "--write-files",
        action="store_true",
        help="Write each fetched message to inbox/ as markdown",
    )
    args = p.parse_args()

    service = get_service()
    rows = fetch_messages(service, args.query.strip(), args.max)

    if args.json:
        print(json.dumps(rows, indent=2))
        if args.write_files:
            n, _ = write_message_files(service, rows)
            print(f"Wrote {n} new email files to inbox/")
        return

    for r in rows:
        subj = r.get("subject") or "(no subject)"
        sender = r.get("from") or ""
        print(f"{r['id']}\t{subj}\t{sender}")

    if args.write_files:
        n, _ = write_message_files(service, rows)
        print(f"Wrote {n} new email files to inbox/")


if __name__ == "__main__":
    main()
