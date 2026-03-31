# Phase 1 — Secure foundation (Mac mini)

## Purpose

Phase 1 establishes a **consistent directory layout**, a **local environment file** for path variables, and **this governance repository** under the OpenClaw workspace—then **stops for human checkpoint validation** before any Node 24 install, OpenClaw install, or onboarding. Phase 1 does not expose services to the internet and does not add messaging integrations.

## Critical warning

**Do not** install Node 24, install OpenClaw, or run onboarding **until** the checkpoint section below has been run and results match expected values. Premature install breaks the phased security model in [SECURITY_POLICY.md](SECURITY_POLICY.md).

## Ordered steps

1. **Create or use macOS user `atlas`**  
   Ensure a dedicated account exists for this Mac mini deployment and you can log in as `atlas`.

2. **Create directory structure**  
   Under `/Users/atlas/atlas-core`, create (if missing):  
   `workspace`, `configs`, `logs`, `backups`, `staging`, `docs`  
   Ensure OpenClaw state directory exists when ready for later phases:  
   `mkdir -p /Users/atlas/.openclaw`  
   (Creating the empty directory is a filesystem preparation step; it does not install OpenClaw.)

3. **Create `~/atlas-core/configs/openclaw.env`**  
   Copy from this repo’s [configs/openclaw.env.example](configs/openclaw.env.example) and adjust only if your home path differs from `/Users/atlas`. **Do not commit** the real file; it stays local.

4. **Source the env file** (operator shell)  
   `source ~/atlas-core/configs/openclaw.env`

5. **Place this repository under the workspace**  
   Path: `/Users/atlas/atlas-core/workspace/openclaw-deployment`  
   Repo content here is part of the **agent-visible** environment; keep it secret-free and accurate.

6. **Run checkpoint and STOP for validation**  
   Execute the checkpoint commands in the next section. If any value is wrong, fix paths or the env file **before** proceeding.

7. **Only after validation: Node 24**  
   Install per your approved method when Phase 1 is explicitly cleared.

8. **Only after validation: OpenClaw install**  
   Follow official OpenClaw documentation for the version you approve.

9. **Only after validation: onboarding**  
   Use workspace path `/Users/atlas/atlas-core/workspace` when the product asks for onboarding context.

10. **Daemon timing, health, and backup**  
    Configure launch timing and health checks per product docs. Take an **initial backup of `~/.openclaw`** after successful onboarding before treating the system as production-capable.

## Checkpoint commands

Run after `source ~/atlas-core/configs/openclaw.env`:

```bash
echo "$OPENCLAW_HOME"
echo "$OPENCLAW_STATE_DIR"
echo "$OPENCLAW_CONFIG_PATH"
ls -la ~
ls -la ~/atlas-core
```

## Expected values

| Check | Expected |
|--------|-----------|
| `OPENCLAW_HOME` | `/Users/atlas` |
| `OPENCLAW_STATE_DIR` | `/Users/atlas/.openclaw` |
| `OPENCLAW_CONFIG_PATH` | `/Users/atlas/.openclaw/openclaw.json` |

`ls` output depends on your machine; confirm `atlas-core` subdirectories exist and `~/.openclaw` is present when you have created it.

## Path reminder

- **`OPENCLAW_HOME`** is the service user home (`/Users/atlas`), used for path resolution.  
- **`~/.openclaw`** is **state and configuration**, not the home directory.  
- **Do not set `OPENCLAW_HOME` to `~/.openclaw`** — that conflates home with state and will mis-resolve paths.

## Repository visibility

Because this repo lives under `~/atlas-core/workspace`, committed documentation is within the **OpenClaw agent-readable workspace**. Do not store credentials or misleading partial instructions here.

## Post-onboarding backup

After onboarding succeeds, include **`/Users/atlas/.openclaw`** in your first baseline backup before enabling broader automation (see [RUNBOOK.md](RUNBOOK.md)).
