# Living Genome elements: seven evidence stages

Status: canonical-draft / initial verified elements, not exhaustive / no execution or production authority
Machine-readable: `manifests/living-genome.elements.json`
Schema: `schemas/LivingGenomeElements.schema.json`
Validator: `tools/validation/validate_living_genome_elements.py`

> The whole exists in every part as structure, not as surveillance.

## Plain language

The Living Genome already records the Federation's claims and how they map to
the Tree. This adds a second layer: for each real part of the Federation (a
repository, module, application, dependency, interface, document or service),
it records how far that part has actually come, using seven stages:

| Stage | What it means |
|---|---|
| Observed source | Someone looked at the code or document at an exact revision. |
| Candidate revision | A proposed change exists at an exact revision (usually a pull request). |
| Accepted source | Someone other than the author reviewed and accepted that revision. |
| Integrated main | The revision is on the repository's main branch. |
| Runtime acceptance | The integrated revision was accepted while running. |
| Physical acceptance | It was accepted on real hardware or a real node. |
| Production commissioning | It was commissioned for production, with a recorded human approval. |

Each stage is either **reached**, with an exact revision, a ref, the date it was
checked and the evidence, or **not evidenced**. "Not evidenced" means no
verified evidence is recorded here. It does not mean the stage has not happened.

The index points at existing registries (the Living Atlas, the AIFT-OS
federation registry, module manifests and the native scheduler's role
registry) by key. It never copies their records. It records structure only:
revisions, dependencies and evidence references. It never records what people
do, and the validator rejects personal or activity fields.

The index lists ten elements whose revisions were checked between 2026-12-16
and 2026-12-22. No element has accepted source, runtime acceptance, physical acceptance or
production commissioning evidence. One element (the Living Genome manifest
itself) is recorded as integrated on main. The native scheduler and the five
intelligence-role schedules (ALIA, Hermes, Mysterion, Booksmith, Aetherion) are
candidate revisions in AIFT-OS PR #251 (head 2c632fd), registered disabled with no native
worker running.

## Technical

### Binding to the canonical genome

`genomeId` must equal the Living Genome manifest's `genomeId`, and
`genomeManifest.sha256` must equal the sha256 of
`manifests/living-genome.manifest.json` in the same revision. When the genome
manifest is regenerated, the index must be re-bound in the same change. The
canonical manifest, its schema and its generator are unchanged, so existing
consumers (Trust Seed bindings, Forge packaging, AIFT-Runtime) are unaffected.

### Registries

`registries[]` declares each referenced registry with its repository, path,
key field and revision. A Genesis-local registry uses `this-revision` and every
key is resolved against the file in the same commit. A remote registry is
pinned to a full commit; its keys are recorded, not re-verified offline. Each
`(registry, key)` pair may appear once.

### Stage rules

- `stageOrder` is fixed to the seven stages above, and every element declares all seven.
- A reached stage needs a 40-character hex `revision`, a `ref`, `verifiedAt`
  (YYYY-MM-DD) and at least one `evidence` string.
- `acceptedSource` and `integratedMain` need `observedSource`. They are
  independent of each other, so the index can state that code was merged
  without independent acceptance.
- `acceptedSource` needs `acceptedBy`.
- `integratedMain` must name `main` or `master`.
- `runtimeAcceptance` needs `integratedMain`; `physicalAcceptance` needs
  `runtimeAcceptance`.
- `productionCommissioning` needs observed, accepted, integrated, runtime and
  physical stages plus an `approval` reference.
- Index-level `authority.executionAuthorized` and
  `authority.productionCertified` are fixed to false.

### Dependencies

`dependsOn` lists element ids; unknown ids, self-dependencies and cycles are
rejected.

### Adding or advancing an element

1. Find the element's entry in an existing registry. If it has none, register it
   there first; do not describe it here.
2. Add or update the element with the exact revision you checked and the
   evidence you saw. Leave every stage you did not verify as `not-evidenced`.
3. Run `python tools/validation/validate_living_genome_elements.py` and the
   test suite.
