#!/bin/zsh
# Restore a timestamped local backup. Never overwrites without explicit confirmation.
set -euo pipefail

BACKUP_ROOT="${BACKUP_ROOT:-$HOME/atlas-backups}"
DEFAULT_WORKSPACE="${WORKSPACE_ROOT:-/Users/atlas/atlas-core/workspace}"

setopt null_glob
candidates=( "$BACKUP_ROOT"/atlas-backup-* )
if [[ ${#candidates[@]} -eq 0 ]]; then
  print -u2 "No backups found under $BACKUP_ROOT (expected atlas-backup-YYYY-MM-DD_HH-MM-SS)."
  exit 1
fi

# Newest first: name is ISO-like and sorts lexicographically.
typeset -a backups
backups=( "${(@On)candidates}" )

print "Available backups (newest first):"
i=1
for b in "${backups[@]}"; do
  print "  $i) $(basename "$b")"
  (( i++ ))
done

read "choice?Enter number (1-${#backups[@]}): " || true
if [[ -z "${choice:-}" ]] || ! [[ "$choice" = <-> ]] || (( choice < 1 || choice > ${#backups[@]} )); then
  print -u2 "Invalid selection."
  exit 1
fi

SELECTED="${backups[$choice]}"
SRC="${SELECTED}/workspace"
if [[ ! -d "$SRC" ]]; then
  print -u2 "Backup layout missing: $SRC"
  exit 1
fi

print ""
print "Selected: $SELECTED"
print "Source tree: $SRC/"
print ""

read "target?Restore destination directory [default: ${DEFAULT_WORKSPACE}-restored]: " || true
if [[ -z "${target:-}" ]]; then
  target="${DEFAULT_WORKSPACE}-restored"
fi

# Refuse silent overwrite of the live workspace unless explicitly confirmed.
if [[ "$target" -ef "$DEFAULT_WORKSPACE" ]]; then
  print -u2 "Refusing to restore directly into the live workspace without an extra guard."
  read "guard?Type RESTORE_TO_LIVE_WORKSPACE to continue anyway: " || true
  if [[ "${guard:-}" != "RESTORE_TO_LIVE_WORKSPACE" ]]; then
    print "Aborted."
    exit 1
  fi
fi

if [[ -e "$target" ]]; then
  if [[ ! -d "$target" ]]; then
    print -u2 "Target exists and is not a directory: $target"
    exit 1
  fi
  # Non-empty directory
  if [[ -n "$(ls -A "$target" 2>/dev/null)" ]]; then
    print -u2 "Target directory is not empty: $target"
    read "confirm?Type YES to merge/overwrite files under this directory: " || true
    if [[ "${confirm:-}" != "YES" ]]; then
      print "Aborted."
      exit 1
    fi
  fi
else
  mkdir -p "$target"
fi

print ""
print "Restoring with rsync from:"
print "  $SRC/"
print "to:"
print "  $target/"
read "go?Proceed? [y/N]: " || true
if [[ "${go:-}" != y && "${go:-}" != Y ]]; then
  print "Aborted."
  exit 1
fi

rsync -a "${SRC}/" "${target}/"
print "Done. Restored to: $target"
