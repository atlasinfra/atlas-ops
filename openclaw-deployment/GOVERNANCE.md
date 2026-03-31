# Governance

## Model: hybrid (B → A)

- **Default — semi-governed:** Read-heavy, low-risk, **reversible** work may proceed without a separate approval step for each action, provided it does not violate [SECURITY_POLICY.md](SECURITY_POLICY.md).  
- **Strict — human approval required** before execution or enablement for:

  - Sending or submitting **any** communication (including executing a prepared draft)  
  - **Calendar writes** or invite responses (accept / decline / tentative / propose new time)  
  - **Shell execution** on the host  
  - **Package or system software installs**  
  - **System-level configuration** changes  
  - **Network exposure** (listeners, tunnels, port forwards, public endpoints)  
  - **Adding integrations** (new APIs, accounts, or tools)  
  - **Changing credential scope** (new tokens, broader OAuth, additional mailboxes or calendars)

## Drafts and preparation

- **Generating drafts** (e.g. email reply text, meeting notes) **does not** require prior approval.  
- **Delivering** those drafts to a third party (send, post, auto-submit) **does** require explicit human approval under strict mode.

## Decision rule

If an action can materially affect **reputation**, **schedule**, **system integrity**, or **data security**, require **explicit human approval** before it runs. When in doubt, treat the action as strict.

## Alignment with mission

Email intelligence, calendar coordination, and the intelligence feed in [MISSION.md](MISSION.md) are designed to operate within this model: summarize and recommend by default; **act** only under approved, policy-aligned automation in later phases.
