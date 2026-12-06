# HumanBridge 7.0 — local invited beta

This branch is NOT the public Render service. Run only on a trusted local machine. The HTTP listener is hardcoded to 127.0.0.1:8765, checks the client and host, and disables forwarded-header handling. Do not tunnel or proxy it. Use fictional fixtures only. No real money, accounts, external identity providers, public token issuance or financial operations. The database is local SQLite, separate from Neon and the public site.

## Start

From the repository root, create a Python virtual environment and install requirements.txt. Then use `python -m beta.app invite --role admin` locally to generate a single-use invitation (15 minutes). Do not share or commit it. Run `python -m beta.app serve` and open http://127.0.0.1:8765. Other roles: viewer, operator. Sessions expire after an hour; logout revokes the session. Secrets are generated locally, stored as hashes; no default username/password. Local session cookies are HttpOnly and SameSite strict; Secure is deliberately off ONLY for loopback HTTP. Before remote beta: HTTPS, secure cookies, external authentication/MFA, real authorization review, persistent audit storage, stronger rate limiting, backup/recovery, privacy/legal review and independent security testing.

The local administration page reads the last 50 fictional events. Invites are CLI-only; no browser endpoint can create accounts or invites. A local SQLite file is stored outside the repo in ~/.humanbridge-beta. To run tests install httpx==0.28.1 and execute `python -m unittest discover -s beta/tests -v`. This is a prototype, not an audit or regulatory authorization.

## HumanAdmin 7.2

Local admin can create single-use viewer/operator invitations, revoke pending invitations and active sessions, inspect test aliases and toggle informational visibility. Admin invitations remain CLI-only. Changes are transactional and logged. Codes and session tokens are hashed at rest and not listed in overview/activity. No financial operations can be enabled. Existing SQLite databases gain a module_visibility table on startup. The beta remains loopback-only; production authentication, MFA and remote security review are not implemented.

## HumanFinance 7.3

Fictional 1–36 month cash-flow scenario engine, integer cents and basis points. Operator/admin only. Campaign gross volume settles next month with refunds and fee deductions. Client pending balances are never corporate cash. Processor costs are paid by the company in collection month. Subscriptions are modeled as collected less defaults in the same month; no recovery, no loan losses. Fee is assumed net of indirect taxes. No tax calculation, CAPEX, financing, interest, real market forecasts or custody; no real financial actions. Negative cash is theoretical funding need, not actual borrowing. Reserve target is fixed costs times months, not regulatory capital. Presets are invented examples, not projections. The local beta and its SQLite data remain separate from Render and Neon.
