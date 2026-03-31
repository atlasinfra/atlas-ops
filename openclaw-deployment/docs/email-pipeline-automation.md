# Email pipeline automation (launchd)

Runs the Atlas Gmail pipeline on a fixed interval on macOS:

1. `gmail_ingest.py --max 20 --write-files --query "newer_than:1d"`
2. `triage_inbox.py`
3. `promote_triage.py`

**Mechanism:** `launchd` LaunchAgent, every **5 minutes** (`StartInterval` = 300 seconds), calling `scripts/run_email_pipeline.sh`.

**Logs:**

- Per-run detail (stdout + stderr): `logs/email-pipeline-YYYY-MM-DD.log`
- launchd wrapper: `logs/launchd-stdout.log`, `logs/launchd-stderr.log`

If a step fails, the script exits non-zero; `launchd` records the failure (see stderr logs). The next run still occurs after the interval.

---

## Install (one-time)

1. **Edit the plist** if your repo is not at  
   `/Users/atlas/atlas-core/workspace/openclaw-deployment`  
   — update `ProgramArguments`, `WorkingDirectory`, `StandardOutPath`, and `StandardErrorPath` to match.

2. **Make the script executable:**

```bash
chmod +x /Users/atlas/atlas-core/workspace/openclaw-deployment/scripts/run_email_pipeline.sh
```

3. **Copy the plist into LaunchAgents:**

```bash
cp /Users/atlas/atlas-core/workspace/openclaw-deployment/ops/com.atlas.email-pipeline.plist \
   ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

4. **Load the agent:**

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

On older macOS (pre-bootstrap), use:

```bash
launchctl load ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

`RunAtLoad` is **true**, so the first run starts shortly after load.

---

## Stop / unload

```bash
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

Legacy:

```bash
launchctl unload ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

---

## Verify it is loaded

```bash
launchctl print gui/$(id -u)/com.atlas.email-pipeline
```

Or list and grep:

```bash
launchctl list | grep email-pipeline
```

---

## Inspect logs

```bash
tail -f /Users/atlas/atlas-core/workspace/openclaw-deployment/logs/email-pipeline-$(date +%Y-%m-%d).log
```

```bash
tail -f /Users/atlas/atlas-core/workspace/openclaw-deployment/logs/launchd-stderr.log
```

---

## Troubleshooting

### Python not found or missing Gmail packages

`launchd` uses a minimal environment. The script prepends `/opt/homebrew/bin` and `/usr/local/bin` to `PATH`.

- Check which Python has your deps:  
  `which python3` and `python3 -c "import google.auth; print('ok')"`
- If needed, set **`PYTHON_BIN`** in the plist under `EnvironmentVariables` (duplicate the `dict`, add a key `PYTHON_BIN` with full path to the interpreter), or edit `run_email_pipeline.sh` to export `PYTHON_BIN` before running.

### OAuth / first-time Gmail auth

The pipeline is non-interactive under launchd. Complete OAuth in a normal Terminal session (`python3 gmail_ingest.py …`) so `credentials/gmail-token.json` exists and refreshes; scheduled runs then use the saved token.

### Permission denied on the script

```bash
chmod +x scripts/run_email_pipeline.sh
```

### Plist path typos

`launchctl` fails silently or logs to system log. Confirm paths in the plist with:

```bash
plutil -lint ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

### launchd “stuck” after editing the plist

Unload, then load again (or `bootout` / `bootstrap`). For deeper issues:

```bash
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.atlas.email-pipeline.plist
```

### Run manually (same as automation)

```bash
/Users/atlas/atlas-core/workspace/openclaw-deployment/scripts/run_email_pipeline.sh
echo $?
```

Exit code `0` means all three steps succeeded.
