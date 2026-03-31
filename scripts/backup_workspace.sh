#!/bin/zsh
# Local snapshot of the workspace (complements Git). Safe: no deletes of source.
set -euo pipefail

WORKSPACE="${WORKSPACE_ROOT:-/Users/atlas/atlas-core/workspace}"
BACKUP_ROOT="${BACKUP_ROOT:-$HOME/atlas-backups}"
LOG_DIR="${BACKUP_ROOT}/logs"
TS="$(date '+%Y-%m-%d_%H-%M-%S')"
DEST="${BACKUP_ROOT}/atlas-backup-${TS}"
LOG_FILE="${LOG_DIR}/backup.log"

mkdir -p "$LOG_DIR"
mkdir -p "$DEST/workspace"

ts_log() {
  printf '%s %s\n' "$(date '+%Y-%m-%dT%H:%M:%S%z')" "$*" >>"$LOG_FILE"
}

echo_log() {
  printf '%s %s\n' "$(date '+%Y-%m-%dT%H:%M:%S%z')" "$*" | tee -a "$LOG_FILE"
}

START="$(date '+%Y-%m-%dT%H:%M:%S%z')"
echo_log "START backup workspace=$WORKSPACE -> ${DEST}/workspace/"

RSYNC_EXCLUDES=(
  --exclude='node_modules/'
  --exclude='.DS_Store'
  --exclude='logs/'
  --exclude='inbox/'
  --exclude='inbox_processed/'
  --exclude='triage/'
  --exclude='review_queue/'
  --exclude='review_approved/'
  --exclude='review_rejected/'
  --exclude='decisions/'
  --exclude='__pycache__/'
  --exclude='*.pyc'
  --exclude='.venv/'
)

# Optional: set ATLAS_BACKUP_EXCLUDE_GIT_OBJECTS=1 to skip .git/objects (backup is NOT a valid clone).
if [[ -n "${ATLAS_BACKUP_EXCLUDE_GIT_OBJECTS:-}" ]]; then
  RSYNC_EXCLUDES+=(--exclude='.git/objects/')
  echo_log "WARN excluding .git/objects — Git integrity in this snapshot is not preserved"
fi

set +e
rsync -a \
  "${RSYNC_EXCLUDES[@]}" \
  "${WORKSPACE}/" "${DEST}/workspace/"
RC=$?
set -e

END="$(date '+%Y-%m-%dT%H:%M:%S%z')"
if [[ "$RC" -eq 0 ]]; then
  echo_log "END backup success start=$START end=$END dest=${DEST}/workspace/"
  ts_log "RESULT success rc=0 dest=$DEST"
  exit 0
fi

echo_log "END backup FAILURE start=$START end=$END rc=$RC dest=${DEST}/workspace/"
ts_log "RESULT failure rc=$RC dest=$DEST"
exit "$RC"
