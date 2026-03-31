# OpenClaw deployment governance

This repository documents and governs a **dedicated OpenClaw deployment** on a Mac mini for macOS user `atlas`. It is **Phase 0 / Phase 1** material only: design, policy, and runbook structure—no runtime install or onboarding is implied by these files.

The repository lives under the OpenClaw workspace (`~/atlas-core/workspace`). Treat every committed document as **accurate, current, and safe for agent interpretation**—no secrets, no speculative instructions framed as fact.

## Recommended reading order

1. [MISSION.md](MISSION.md) — scope and three capability pillars  
2. [DECISIONS.md](DECISIONS.md) — locked naming, paths, placement, governance model  
3. [SECURITY_POLICY.md](SECURITY_POLICY.md) — what must never enter git; Phase 1 boundaries  
4. [GOVERNANCE.md](GOVERNANCE.md) — default vs strict approval  
5. [PHASE1_MACMINI.md](PHASE1_MACMINI.md) — secure foundation steps and checkpoint  
6. [RUNBOOK.md](RUNBOOK.md) — ongoing operations after install phases  
7. [CURSOR_INIT_PROMPT.md](CURSOR_INIT_PROMPT.md) — bootstrap for future editor/agent sessions  

Configuration template (no secrets): [configs/openclaw.env.example](configs/openclaw.env.example)

Vesper review queue (CLI + agent): [docs/vesper-review-layer.md](docs/vesper-review-layer.md) · [docs/vesper-agent-integration.md](docs/vesper-agent-integration.md)
