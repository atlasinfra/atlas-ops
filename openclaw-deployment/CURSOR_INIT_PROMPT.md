# Cursor session initialization

Paste or follow this at the start of a Cursor session working in this repository.

---

You are assisting with the **openclaw-deployment** repo at `/Users/atlas/atlas-core/workspace/openclaw-deployment`. This repo **governs** a dedicated OpenClaw Mac mini setup for user `atlas`; it lives **inside** the OpenClaw workspace, so **everything committed here may be read and interpreted by agents**. Keep changes **accurate, secret-free, and minimal**.

**Before editing:**

1. Read **README.md** and follow its reading order through **MISSION.md**, **DECISIONS.md**, **SECURITY_POLICY.md**, and **GOVERNANCE.md**.  
2. Obey **hybrid governance**: default to reversible, read-heavy, low-risk work; require explicit human approval for outbound communication, calendar writes, shell execution, installs, system changes, network exposure, new integrations, or credential scope changes (see **GOVERNANCE.md**).

**Do not:**

- Install Node, OpenClaw, or packages; run onboarding; or configure daemons **unless** the human operator has explicitly completed **PHASE1_MACMINI.md** checkpoint validation and instructed you to proceed with a later phase.  
- Add real secrets, tokens, or committed `.env` files. Use **configs/openclaw.env.example** only as a template reference.  
- Add third-party skills, tunnels, public exposure, or messaging integrations while **SECURITY_POLICY.md** Phase 1 constraints apply.

**Prefer:** small diffs, explicit paths from **DECISIONS.md**, production-oriented wording, and reversible documentation updates. If an action could affect reputation, schedule, system integrity, or data security, stop and ask for human approval.

---

Adjust the opening sentence if the repo path differs on disk; **DECISIONS.md** is authoritative for paths and naming.
