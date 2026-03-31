# Architecture decisions (locked)

This file records **decisions already made** for this deployment. Changes here should be deliberate and reviewed.

## Naming

| Item | Decision |
|------|----------|
| macOS service user | `atlas` |
| Workspace / deployment identity | `atlas-core` |

## Filesystem and path policy

| Variable | Value | Role |
|----------|-------|------|
| `OPENCLAW_HOME` | `/Users/atlas` | Service user home for path resolution |
| `OPENCLAW_STATE_DIR` | `/Users/atlas/.openclaw` | Runtime state and configuration directory |
| `OPENCLAW_CONFIG_PATH` | `/Users/atlas/.openclaw/openclaw.json` | Primary OpenClaw config file location |

**`OPENCLAW_HOME` is not `~/.openclaw`.** The directory `.openclaw` under the user home holds state and config; `OPENCLAW_HOME` is the user home (`/Users/atlas`) used for resolving paths in this deployment.

## Directory model (on disk)

Under `/Users/atlas/atlas-core`:

- `workspace` — OpenClaw-visible workspace (includes this repo)  
- `configs` — local configuration artifacts (real `openclaw.env` lives here; not in git)  
- `logs` — operational logs  
- `backups` — backup targets  
- `staging` — staging area for reviewed artifacts  
- `docs` — human-oriented documentation outside this repo if needed  

State/config for OpenClaw under the user account:

- `/Users/atlas/.openclaw`

## Repository placement

- This repository’s path on disk: **`/Users/atlas/atlas-core/workspace/openclaw-deployment`** (under `atlas` home, inside the OpenClaw workspace).  
- Because the repo sits inside the workspace, **agents may read and interpret committed content**; documentation must stay accurate and secret-free.

## Governance model

- **Hybrid B → A:** default **semi-governed** for read-heavy, low-risk, reversible work; **strict human approval** for actions listed in [GOVERNANCE.md](GOVERNANCE.md).  
- Draft generation (e.g. email drafts) is allowed without approval; **sending or submitting** communication is not.

## Phase model (reference)

| Phase | Focus |
|-------|--------|
| 0 | Design and governance |
| 1 | Secure foundation |
| 1.5 | Node 24, OpenClaw install, onboarding, daemon timing, health validation, baseline backup |
| 2 | Email, calendar, intelligence pillar buildout |
| 3 | Controlled automation |
| 4 | Messaging, remote access, NemoClaw-style sandboxing / expansion |

No work past Phase 1 is authorized by this repo without explicit checkpoint completion and policy updates.
