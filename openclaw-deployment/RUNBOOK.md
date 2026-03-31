# Runbook

Concise operations for the dedicated OpenClaw Mac mini (`atlas`). For **Phase 1 foundation steps and checkpoint**, use [PHASE1_MACMINI.md](PHASE1_MACMINI.md) first; this runbook assumes Phase 1.5 and later are complete only when a human has validated them.

## Startup

- Confirm the Mac mini is powered and logged in as `atlas` if interactive sessions are required.  
- After OpenClaw is installed: confirm the daemon or launch mechanism defined during onboarding is loaded (specific commands depend on official OpenClaw documentation at install time).  
- Source `~/atlas-core/configs/openclaw.env` in operator shells when checking paths:  
  `source ~/atlas-core/configs/openclaw.env`

## Health checks

- Verify path variables match [DECISIONS.md](DECISIONS.md): `OPENCLAW_HOME`, `OPENCLAW_STATE_DIR`, `OPENCLAW_CONFIG_PATH`.  
- Confirm OpenClaw process health using the tooling provided by the installed product (version and status commands as documented upstream).  
- Spot-check `~/atlas-core/logs` if log aggregation is configured.

## Backups

- Include `~/.openclaw` in backup scope after onboarding (configuration and state).  
- Include `~/atlas-core/backups` policy: store time-stamped copies of critical config exports as defined during Phase 1.5+.  
- Test restore **on a non-production path** before relying on a single backup method.

## Recovery

- Restore from backup into the same path policy (`OPENCLAW_HOME`, state dir, config path per [DECISIONS.md](DECISIONS.md)).  
- Do not commit recovered secrets into this repo.  
- Re-validate OAuth and tokens outside git after restore.

## Update discipline

- Track OpenClaw and dependency versions in operator notes or a future internal changelog—not in git unless it is non-sensitive.  
- Apply updates during a defined window; re-run health checks after updates.  
- Prefer reversible changes; snapshot or backup before major upgrades.

## Failure handling

- If the assistant or daemon is unhealthy: capture logs, stop automated outbound actions, and fall back to manual operations until root cause is fixed.  
- Any incident that may have exposed credentials: rotate secrets and narrow scope per [SECURITY_POLICY.md](SECURITY_POLICY.md).

## Phase 1 reference

Exact ordered steps, checkpoint commands, and stop-before-Node rules: **[PHASE1_MACMINI.md](PHASE1_MACMINI.md)**.
