# V83 — Federation Universal Identity Protocol (FUIP v1)

**Proposed, disabled, not ratified or commissioned.** Additive engineering contract; preserves Genesis local-first trust and existing constitutional identity principles. One stable opaque subject from the existing account authority. Application identifiers must be scoped; do not use public identifiers to correlate people unnecessarily.

Proposed canonical issuer: https://identity.aifreedomtrust.com (not commissioned). Use established OpenID Connect authorization-code flow with PKCE S256, exact registered redirects, state and nonce, single-use codes, five-minute access grants, refresh rotation and family revocation. Resource servers authenticate for introspection. Never treat caller JSON or an ID token as an access grant. Require active account and membership, consent, exact audience/client, tenant and resource binding. Roles are explicit non-inheriting sets; administrators gain no workload, monetary or production authority. Service and agent identities require separate bounded delegation, expiry and independent evidence. Offline local identity is not server authorization.

All ten new audiences are disabled. Existing Booksmith remains compatible with aift-mcp until separately accepted migration. Cloud preview retains its current single-operator session boundary until a real cloud-specific grant is available. The reference decision is not a complete OAuth service.

## Dependency order

1. Genesis contract and independent review/ratification.
2. Existing website account authority: registered clients, consent and membership storage, atomic code exchange, audience-specific grants, refresh, authenticated introspection and revocation. Account deletion and emergency revocation invalidate grants. Reconcile account privacy PRs serially; no second issuer.
3. Forge SDK (existing Grok lane): identity, authorization, session, trust, client, service and agent identity, Android and conformance packages derived from this exact contract.
4. VPS #74: accept only cloud grants, bind persistent sessions to immutable subjects and resource membership, check revocation/deletion at request time. Preserve private gateway and origin boundary.
5. Booksmith: migrate without changing account IDs or workspace ownership. Prove revoking one app leaves the other active; emergency revocation disables both.
6. Aetherion, Mysterion, Biozoe, MoBox, OS, Forge and Communications: register exact clients/redirects, enforce resource permissions. No automatic access or monetary execution.
7. Identity Center: account, passkeys/MFA/recovery, devices, connected apps, memberships, agent delegation, security history, portability and emergency revoke. Commission hostname/TLS separately.

Required negative acceptance: audience/client/tenant mismatch, revoked/expired grants, consent withdrawal, deletion, code/refresh replay, fixation, escalation, unauthorized redirects, impersonation, provider outage, backup and rollback. Actual issuer, browser, device, database and live acceptance remain required. No production, DNS, credentials or package publication authorized by this contract.
