#!/usr/bin/env python3
"""
Vesper read-only CLI: awareness + interaction over review_queue/.

Delegates to vesper_agent_tools (same logic agents import).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vesper_agent_tools import (
    get_review_queue_latest,
    get_review_queue_list,
    get_review_queue_summary,
    query_review_queue,
)


def main() -> None:
    p = argparse.ArgumentParser(
        prog="vesper_cli.py",
        description="Vesper read-only review queue assistant",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all review queue items")
    sub.add_parser("summary", help="Executive brief of the queue")
    sub.add_parser("latest", help="Show the newest item in detail")

    ask_p = sub.add_parser("ask", help="Ask a natural-language question about the queue")
    ask_p.add_argument("question", nargs="+", help="Question text")

    p.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Repo root (default: directory containing this script)",
    )

    args = p.parse_args()
    repo = args.repo

    if args.cmd == "list":
        print(get_review_queue_list(repo))
    elif args.cmd == "summary":
        print(get_review_queue_summary(repo))
    elif args.cmd == "latest":
        print(get_review_queue_latest(repo))
    elif args.cmd == "ask":
        print(query_review_queue(" ".join(args.question), repo))
    else:
        p.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
