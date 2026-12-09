# Federation Network V46 — repository integration

Status: technical documentation candidate only; does not modify or approve the V40 doctrine proposal, grant authority, deploy services, or establish operational acceptance. [Canonical V46 architecture (pinned)](https://github.com/AIFreedomTrustFederation/VPS/blob/d2a0b03fc21d631eb5a93170c9842f69fe441576/docs/federation-network-architecture.md); [ledger #82](https://github.com/AIFreedomTrustFederation/www.aifreedomtrust.com/issues/82). V45 and existing protected release holds apply.

## Existing evidence

Main has identity schema, manifest and trust seed templates; this is schema/structure, not physical node enrollment.

## Repository responsibility and next acceptance

Reuse existing schema conventions for scoped node and workload identities, versioned capabilities and signed manifests; keep human/device/workload/release identities distinct. Test validation, revocation and compatibility with existing FIAM; no separate trust root.

Reuse existing services; enforce least privilege, signed grants, resource ceilings, privacy and independent exact-head acceptance. No new PR or production change authorized. Refresh existing PR checks/reviews at the new head. Rollback: revert this documentation-only commit through normal protected workflow.
