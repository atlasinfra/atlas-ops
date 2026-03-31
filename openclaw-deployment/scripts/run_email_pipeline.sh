#!/bin/zsh
set -euo pipefail

# openclaw-deployment repo root (parent of scripts/)
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_ROOT"

# launchd provides a minimal PATH; include common Homebrew locations
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:${PATH}"

# Same interpreter as manual runs; override if needed, e.g. PYTHON_BIN=/opt/homebrew/bin/python3
PYTHON_BIN="${PYTHON_BIN:-python3}"

mkdir -p logs
LOG_FILE="logs/email-pipeline-$(date +%Y-%m-%d).log"

run_step() {
  local title="$1"
  shift
  echo "===== $(date '+%Y-%m-%d %H:%M:%S') STEP: ${title} ====="
  "$@"
}

{
  echo ""
  echo "################################################################"
  echo "# Pipeline start $(date '+%Y-%m-%dT%H:%M:%S%z')"
  echo "# repo: ${REPO_ROOT}"
  echo "# python: $(command -v "${PYTHON_BIN}" 2>/dev/null || echo "${PYTHON_BIN}")"
  echo "################################################################"

  run_step "gmail_ingest" "${PYTHON_BIN}" gmail_ingest.py --max 20 --write-files --query "newer_than:1d"
  run_step "triage_inbox" "${PYTHON_BIN}" triage_inbox.py
  run_step "promote_triage" "${PYTHON_BIN}" promote_triage.py

  echo "################################################################"
  echo "# Pipeline finished OK $(date '+%Y-%m-%dT%H:%M:%S%z')"
  echo "################################################################"
} >>"${LOG_FILE}" 2>&1
