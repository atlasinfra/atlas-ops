# Workspace backup system

A **second layer** beside Git: timestamped **local** copies under your home directory. Simple, inspectable, no cloud required.

## What gets backed up

- **Source:** `WORKSPACE_ROOT` (default `/Users/atlas/atlas-core/workspace`).
- **Method:** `rsync -a` into `~/atlas-backups/atlas-backup-YYYY-MM-DD_HH-MM-SS/workspace/`.
- **`.git`:** Copied in full by default so the snapshot stays a usable repository (history intact).

### Excluded paths (anywhere under the workspace)

These match **directory/file names** rsync sees relative to the workspace root (same idea as `openclaw-deployment/.gitignore` runtime dirs):

| Pattern | Reason |
|--------|--------|
| `node_modules/` | Dependencies; reinstall from lockfiles |
| `logs/` | Generated |
| `inbox/`, `inbox_processed/` | Email pipeline runtime |
| `triage/`, `review_queue/`, `review_approved/`, `review_rejected/` | Review pipeline runtime |
| `decisions/` | Local decision queue (if present) |
| `__pycache__/`, `*.pyc`, `.venv/` | Python cache / local venv |
| `.DS_Store` | macOS noise |

**Optional (not default):** If you set `ATLAS_BACKUP_EXCLUDE_GIT_OBJECTS=1`, the script excludes `.git/objects/`. That **breaks Git integrity** in the snapshot (no full history/objects). Only use if you explicitly want a smaller tree and accept cloning from GitHub instead.

## Where backups live

| Path | Purpose |
|------|---------|
| `~/atlas-backups/atlas-backup-*` | One directory per run; inside each, `workspace/` is the tree |
| `~/atlas-backups/logs/backup.log` | Append-only log: start/end, success/failure |
| `~/atlas-backups/logs/launchd-*.log` | launchd stdout/stderr if you load the plist |

Override roots:

- `WORKSPACE_ROOT` — source tree  
- `BACKUP_ROOT` — parent of `atlas-backup-*` and `logs/`

## Scripts

| Script | Role |
|--------|------|
| `scripts/backup_workspace.sh` | Create a new timestamped snapshot |
| `scripts/restore_workspace.sh` | Pick a snapshot; rsync to a target directory (confirmations required) |

**Safety:** Neither script deletes source data or prunes old backups. Restores never overwrite a non-empty directory without typing `YES`, and restoring over the live workspace requires typing `RESTORE_TO_LIVE_WORKSPACE`.

## How to restore

1. Run `./scripts/restore_workspace.sh` (from the repo, or use the absolute path).
2. Choose a backup by number.
3. Enter a destination (default: `<workspace>-restored`).
4. Confirm prompts; rsync copies `…/workspace/` into the target.

Restore **to a new directory first**, verify, then swap or merge manually if you prefer.

## How to verify backups

- **List:** `ls -1 ~/atlas-backups`
- **Size:** `du -sh ~/atlas-backups/atlas-backup-YYYY-MM-DD_HH-MM-SS`
- **Contents:** `ls -la ~/atlas-backups/atlas-backup-…/workspace`
- **Git (if not using object exclude):**  
  `git -C ~/atlas-backups/atlas-backup-…/workspace status`
- **Log:** `tail -50 ~/atlas-backups/logs/backup.log`

## Daily schedule (launchd)

Plist: `ops/com.atlas.workspace-backup.plist`  
Runs once per day at **03:15** local time (edit `Hour` / `Minute` if you want).

Paths inside the plist use `/Users/atlas/atlas-core/...`. If your home differs, edit `ProgramArguments`, `WorkingDirectory`, and the log paths, or symlink.

**Install:**

```bash
mkdir -p ~/atlas-backups/logs
cp /Users/atlas/atlas-core/workspace/ops/com.atlas.workspace-backup.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.atlas.workspace-backup.plist
```

**Check:**

```bash
launchctl list | grep workspace-backup
```

**Unload:**

```bash
launchctl unload ~/Library/LaunchAgents/com.atlas.workspace-backup.plist
```

## Relationship to Git

- **Git / GitHub:** Canonical history, collaboration, and off-machine redundancy.  
- **This system:** Fast local “whole tree” recovery without a network, including uncommitted work and files you do not push.

Keep pushing to GitHub; use snapshots for “oops” moments and disk-level peace of mind.
