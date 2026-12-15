#!/usr/bin/env python3
"""Generate the deterministic Aetherion Living Genome manifest.

The source of truth for the full Flight Paper remains AI-Freedom-Trust. This
generator consumes the checked-in projection and emits a pinned, deterministic
Living Genome manifest with claim-to-Tree mappings for Genesis integration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROJECTION_PATH = ROOT / "manifests" / "aetherion.flight-paper.projection.json"
MANIFEST_PATH = ROOT / "manifests" / "living-genome.manifest.json"
TREE_PATH = ROOT / "manifests" / "tree.manifest.json"
ATLAS_PATH = ROOT / "manifests" / "living-atlas.manifest.json"

TREE_NODE_BY_CLAIM = {
    "aift.claim.equal-eligibility": "trust-systems",
    "aift.claim.native-circle-kernel": "digital-networks",
    "aift.claim.native-instruction-contracts": "agentic-systems",
    "aift.claim.holographic-inheritance": "new-seeds",
    "aift.claim.reverse-pyramid": "civilization",
    "aift.claim.amve": "trust-systems",
    "aift.claim.co-generation": "trust-systems",
    "aift.claim.artifact-completeness": "governed-repositories",
    "aift.claim.post-quantum-migration": "distributed-knowledge",
    "aift.claim.commissioning": "federation-governance",
}


def fail(message: str) -> None:
    raise SystemExit(message)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read {path}: {exc}")


def tree_nodes() -> set[str]:
    tree = load_json(TREE_PATH)
    nodes = tree.get("nodes")
    if not isinstance(nodes, list):
        fail("Tree manifest nodes must be an array")
    return {str(node.get("id")) for node in nodes if isinstance(node, dict)}


def build_manifest() -> dict[str, Any]:
    projection = load_json(PROJECTION_PATH)
    chapters = projection.get("chapters")
    claims = projection.get("claims")
    if not isinstance(chapters, list) or not chapters:
        fail("Flight Paper projection chapters must be a non-empty array")
    if not isinstance(claims, list) or not claims:
        fail("Flight Paper projection claims must be a non-empty array")
    source = projection.get("source")
    if not isinstance(source, dict):
        fail("Flight Paper projection source must be an object")
    available_tree_nodes = tree_nodes()
    missing_tree_nodes = sorted(
        {TREE_NODE_BY_CLAIM.get(claim.get("id"), "") for claim in claims}
        - available_tree_nodes
        - {""}
    )
    if missing_tree_nodes:
        fail("Living Genome claims reference unknown Tree nodes: " + ", ".join(missing_tree_nodes))

    generated_claims = []
    tree_mappings = []
    for index, claim in enumerate(claims, start=1):
        claim_id = str(claim.get("id", ""))
        tree_node_id = TREE_NODE_BY_CLAIM.get(claim_id)
        if not tree_node_id:
            fail(f"no Living Genome Tree mapping for claim {claim_id}")
        generated_claims.append(
            {
                "id": claim_id,
                "chapterId": claim["chapterId"],
                "statement": claim["statement"],
                "kind": claim["kind"],
                "maturity": claim["maturity"],
                "ownerRepository": claim["ownerRepository"],
                "sourceReferences": claim["sourceReferences"],
                "acceptanceRequired": claim["acceptanceRequired"],
                "authority": claim["authority"],
                "evidenceStatus": "not-actively-tested",
                "independentAcceptanceStatus": "not-started",
                "treeNodeId": tree_node_id,
            }
        )
        tree_mappings.append(
            {
                "id": f"map-lg-{index:02d}",
                "claimId": claim_id,
                "treeNodeId": tree_node_id,
                "relation": "documents",
                "status": "active",
                "sourceRefs": ["genesis.living-genome"],
                "description": f"The Living Genome claim index documents {claim_id} at Tree node {tree_node_id}.",
            }
        )

    projection_bytes = PROJECTION_PATH.read_bytes()
    manifest = {
        "kind": "living-genome-manifest",
        "schemaVersion": "0.1.0",
        "genomeId": "aift.living-genome",
        "title": "Aetherion Living Genome",
        "status": "canonical-draft",
        "source": {
            "repository": source["repository"],
            "manifestPath": "manifests/aetherion.flight-paper.json",
            "schemaPath": "schemas/flight-paper.v0.schema.json",
            "commit": source["commit"],
            "gitBlob": source["gitBlob"],
            "projectionPath": "manifests/aetherion.flight-paper.projection.json",
            "projectionSha256": sha256_bytes(projection_bytes),
            "flightManifestSha256": source["manifestSha256"],
            "sourceMarkdownSha256": source["sourceMarkdownSha256"],
        },
        "authority": projection["authority"],
        "coverage": {
            "chapterCount": len(chapters),
            "claimCount": len(claims),
            "claimIndex": "initial-selected-claims-not-exhaustive",
            "fullText": "The projection binds source hashes; the full Flight Paper remains authoritative in AI-Freedom-Trust.",
        },
        "chapters": [
            {
                "id": chapter["id"],
                "number": chapter["number"],
                "title": chapter["title"],
                "sourceChapterId": chapter["id"],
                "markdownSha256": chapter["markdownSha256"],
            }
            for chapter in chapters
        ],
        "claims": generated_claims,
        "treeMappings": tree_mappings,
        "tree": {
            "manifest": "manifests/tree.manifest.json",
            "nodeId": "living-genome",
            "mappingNodeIds": sorted({mapping["treeNodeId"] for mapping in tree_mappings}),
        },
        "atlas": {
            "manifest": "manifests/living-atlas.manifest.json",
            "entityId": "publication-living-genome",
        },
        "provenance": {
            "repository": "AIFreedomTrustFederation/AIFT-Genesis",
            "schema": "schemas/LivingGenome.schema.json",
            "validator": "tools/validation/validate_living_genome.py",
            "generator": "tools/generate_living_genome.py",
            "sourceCommit": source["commit"],
            "lastGenerated": None,
            "sourceDocuments": [
                "manifests/aetherion.flight-paper.json",
                "manifests/aetherion.flight-paper.projection.json",
                "manifests/tree.manifest.json",
                "manifests/living-atlas.manifest.json",
            ],
        },
    }
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if the checked-in manifest is stale")
    args = parser.parse_args()

    manifest = build_manifest()
    serialized = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        if not MANIFEST_PATH.is_file():
            fail(f"Living Genome manifest is missing: {MANIFEST_PATH}")
        if MANIFEST_PATH.read_text(encoding="utf-8") != serialized:
            fail("Living Genome manifest is stale; run tools/generate_living_genome.py")
        print("Living Genome manifest is current")
        return 0
    MANIFEST_PATH.write_text(serialized, encoding="utf-8")
    print(f"Wrote {MANIFEST_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
