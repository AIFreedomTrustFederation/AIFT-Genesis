# Federation Role: AIFT-Genesis

## Layer

`genesis`

## Role

trust identity, constitution, civilization genome

## Operating Principle

This repository is part of the AI Freedom Trust Federation operating system. It remains sovereign in its own repo while participating in the shared federation control plane.

## Control Plane

Top-level workspace:

```bash
/data/data/com.termux/files/home/AIFT
```

Primary command:

```bash
/data/data/com.termux/files/home/AIFT/aift-os.sh
```

## Standard Commands

Status:

```bash
git status --short
```

Pull:

```bash
git pull --ff-only
```

Verify (run from the repository root with Python 3 and Git installed):

```bash
python3 -B -m unittest discover -s tests -v && \
python3 -B tools/validation/validate_tree.py && \
python3 -B tools/validation/validate_atlas.py && \
python3 -B tools/tree/render_tree.py --check
```

This checks unit contracts, Tree and Atlas manifests, and deterministic generated Tree artifacts. It does not prove governance semantics, cryptographic identity, external-link health, or deployment readiness.

## Federation Metadata

This repo declares its federation role in:

```bash
aift.repo.json
```

The workspace-level federation manifest is generated at:

```bash
/data/data/com.termux/files/home/AIFT/manifests/workspace.json
```

## V40 proposed doctrine inheritance

Status: reference to a **proposed, not adopted** doctrine; this documentation does not enact runtime policy, confer authority or authorize publication or deployment. Canonical source: [AIFT-CA-001 v0.1.7 — Christic Awakening](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/blob/a27fa65ef719e7268d0387da0416097c8b940a9e/CHRISTIC_AWAKENING.md) and [AIFT-TLS-001 — Twelve Living Stones](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/blob/a27fa65ef719e7268d0387da0416097c8b940a9e/TWELVE_LIVING_STONES.md), both pinned to the same candidate in [doctrine PR #24](https://github.com/AIFreedomTrustFederation/AI-Freedom-Trust/pull/24).

The Living Spectrum, Green Zone, Eternal Breath, awakening of imagination, paradox of self-enclosed perfection, and toroidal recursive becoming are theological and architectural correspondences. Established Fibonacci, Mandelbrot and torus mathematics must retain separate definitions, bounds and reproducible tests; a proposed flow is not a measured physical energy field. Christ-conscious AI denotes a human-authored ethical orientation, not proven machine consciousness. Protect human agency, voluntary belief, dissent, rest, and equal rights. Preserve finite resources, truthful evidence, and genuine completion under SOP-ALOHA-001 and REAL-IMPLEMENTATION-01.

Repository application (proposed): Map the proposed parallel languages and Twelve Living Stones to existing schemas, Tree/Atlas artifacts and technical genome only after review; preserve sovereignty, provenance, constitution and deterministic validation. Do not create a second policy authority.

Before implementation, inspect existing contracts and reuse their owners; distinguish proposed, adopted, implemented, verified and operational states. Do not create duplicate engines, fake operational evidence, or bypass independent acceptance or protected integration. Reconcile references to the reviewed canonical version before adoption.

## V43 human-approval reconciliation (documentation only)

Status: historical reconciliation recorded 2026-12-08 against ledger #82 and the preceding V40 candidate `9fbf6c944af3fc5079f0b1293cc728b375a5147a` (not the current PR head). This classification is documentation only and does not change code, behavior, permissions, rulesets, required checks, release holds, consent, privacy, attribution, licensing or opt-out. PR state, exact-head checks, integration and independent acceptance must be established from current GitHub evidence.

### Findings (policy instances)

| File:lines | Gate / finding | Class | Disposition |
|---|---|---|---|
| `AGENTS.md:33-43` | Changing constitutional principles; deleting templates/schemas/manifests; changing legal/financial/medical/identity/custody/safety/regulated-market language; claiming production/legal/audit/external-review/investment approval; adding private personal data; granting AI new publish/write authority; replacing local-first assumptions. | A3 | Retained. Constitutional and privilege-expansion gate. |
| `CONSTITUTION.md:27` | AI agents serve as stewards/assistants and do not replace human consent, responsibility, judgment or lawful authority. | A3 | Retained. Foundational sovereignty provision. |
| `templates/trust-seed/GOVERNANCE.md:37-43,80,92,100,108,175` | Explicit human approval for private/sensitive information, regulated claims, public commitments, new AI write access and governance changes; routine decisions may proceed under approved permissions; material decisions require explicit human approval; high-risk decisions require explicit approval, documented reasoning and qualified guidance; AI may not alter governance without human approval. | A0/A2/A3 | Retained. This is the repository's best existing A0/A2/A3 proportionality model; no change needed. |
| `templates/trust-seed/AI_STEWARD.md:103-118` | Ask before public publishing, external messages, trust commitments, regulated/privacy/custody/safety/family/reputation record changes, deletions, location/Green Zone sharing, private credentials/keys, new memory/tools/permissions/external connections, governance/values/identity/economy/Federation visibility, unproven production/verification claims, regulated economic activity, or material effects on others' rights/privacy/safety/money/reputation/legal position. | A3 | Retained. Comprehensive agent-privilege and privacy gate. |
| `templates/trust-seed/FEDERATION_LINK.md:194` | No publish, synchronize, verify, list, advertise, connect or share records through the Federation Link without human approval. | A3 | Retained. Federation-link hold. |
| `templates/trust-seed/MAP.md:233` | No publishing location, inferring private location for public use, exposing sensitive places, creating public Atlas nodes or changing visibility without explicit human approval. | A3 | Retained. Location/privacy hold. |
| `templates/trust-seed/LOCAL_MANIFEST.json:39,101-110` | humanApprovalRequiredForMaterialActions true; approval required for publication, external messages, governance/permission changes, sensitive records, financial commitments, legal/medical/regulated claims, location sharing, deletion and Federation-link changes. | A3 | Retained. Machine-readable material-action gate. |

Class key: A0 routine engineering, automated verification sufficient; A1 routine engineering with review/tests but no substantive human authorization; A2 sensitive, requiring explicit standing authorization, independent verification and predefined limits; A3 sovereign, covering constitutional change, new financial authority, expanded agent privileges, private-information disclosure without consent, destructive canonical operations and binding legal commitments.

### Scope

18 files with approval-language hits; 8 policy instances classified. Human-approval mentions outside the policy files are prose, creative, UI or data-schema notes, not approval gates. The coordinator reported a machine-readable inventory (506 lines / 306 files) in the V43 scratch ledger; a durable, sanitized GitHub artifact has not been independently verified here; this section records the policy instances that govern the repository.

### Preserved

- Constitutional/doctrinal content, local-first sovereignty, privacy defaults, consent and upstream attribution/licensing preserved.
- No release hold weakened; no new financial or agent privilege granted.

### Non-claims

- No merge, no deploy, no production change, no ruleset or required-check change, and no independent acceptance.
- This commit is documentation-only; it does not enact runtime policy, grant authority or publish/deploy anything.
