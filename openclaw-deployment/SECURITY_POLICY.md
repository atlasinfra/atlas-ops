# Security policy

## Repository and workspace visibility

- **No real credentials, tokens, API keys, or secrets** belong in this repository.  
- **No committed `.env` files** containing live values. Only [configs/openclaw.env.example](configs/openclaw.env.example) is tracked; the real file is `~/atlas-core/configs/openclaw.env` (see [.gitignore](.gitignore)).  
- **All files under the OpenClaw workspace** (`/Users/atlas/atlas-core/workspace`) are treated as **potentially readable and interpretable by agents**. Write documentation accordingly: accurate, current, non-misleading.  
- Do not commit key material: private keys, certificates, or PEM files used for authentication.

## Phase 1 restrictions (pre-install foundation)

Until Phase 1 checkpoint validation is complete and documented out-of-band by a human operator:

- **No** Node.js installation for this deployment path.  
- **No** OpenClaw installation or onboarding.  
- **No** daemon or launch-agent setup framed as “done” in docs without matching reality.  
- **No** public network exposure (no tunnels, port forwarding, or services advertised to the internet) for this stack.  
- **No** third-party Cursor skills or unvetted automation bundles in Phase 1.  
- **No** messaging integrations (Slack, SMS, etc.) for this deployment in Phase 1.

## Credential scope

- Expanding which accounts, APIs, or data stores the system can access requires **explicit human approval** and should be reflected in governance docs when adopted.  
- OAuth tokens, app passwords, and similar secrets stay in operator-controlled stores (e.g. local env file, macOS keychain) **outside git**.

## After Phase 1.5

Install, onboarding, and operational security steps are summarized in [RUNBOOK.md](RUNBOOK.md) and [PHASE1_MACMINI.md](PHASE1_MACMINI.md). This policy remains the baseline: secrets out of repo, workspace treated as agent-visible, high-impact actions approval-governed per [GOVERNANCE.md](GOVERNANCE.md).
