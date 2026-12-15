#!/usr/bin/env python3
"""Validate the Aetherion Living Genome manifest and its Genesis links."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

import jsonschema
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = REPO_ROOT / "manifests" / "living-genome.manifest.json"
PROJECTION_PATH = REPO_ROOT / "manifests" / "aetherion.flight-paper.projection.json"
TREE_PATH = REPO_ROOT / "manifests" / "tree.manifest.json"
ATLAS_PATH = REPO_ROOT / "manifests" / "living-atlas.manifest.json"
DEFAULT_SCHEMA_PATH = REPO_ROOT / "schemas" / "LivingGenome.schema.json"
FORBIDDEN_KEYS = {
    "privateRecord",
    "privateRecords",
    "secret",
    "secrets",
    "credential",
    "credentials",
    "password",
    "privateKey",
    "monetaryBalance",
    "monetaryBalances",
}


class ValidationError(Exception):
    """Raised when the Living Genome manifest is invalid."""


def fail(message: str) -> None:
    raise ValidationError(message)


def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read {path}: {exc}")
    if not isinstance(data, dict):
        fail(f"{path} must contain a JSON object")
    return data


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def unique_ids(items: list[Any], label: str) -> None:
    seen: set[str] = set()
    for item in items:
        item_id = item.get("id") if isinstance(item, dict) else None
        if not isinstance(item_id, str) or not item_id:
            fail(f"{label} must contain objects with non-empty ids")
        if item_id in seen:
            fail(f"duplicate {label} id: {item_id}")
        seen.add(item_id)


def require_keys(item: dict[str, Any], required: set[str], context: str) -> None:
    missing = required - set(item)
    if missing:
        fail(f"{context} missing required fields: {', '.join(sorted(missing))}")


def check_forbidden_keys(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_KEYS:
                fail(f"forbidden key in Living Genome manifest: {path}.{key}")
            check_forbidden_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_forbidden_keys(child, f"{path}[{index}]")


def validate_living_genome(
    manifest_path: Path = DEFAULT_MANIFEST,
    projection_path: Path = PROJECTION_PATH,
    tree_path: Path = TREE_PATH,
    atlas_path: Path = ATLAS_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
) -> dict[str, int]:
    manifest = load_json(manifest_path)
    schema = load_json(schema_path)
    try:
        jsonschema.validate(manifest, schema)
    except jsonschema.ValidationError as exc:
        fail(f"Living Genome manifest/schema validation failed: {exc.message}")
    projection = load_json(projection_path)
    tree = load_json(tree_path)
    atlas = load_json(atlas_path)

    require_keys(
        manifest,
        {
            "kind",
            "schemaVersion",
            "genomeId",
            "title",
            "status",
            "source",
            "authority",
            "coverage",
            "chapters",
            "claims",
            "treeMappings",
            "tree",
            "atlas",
            "provenance",
        },
        "Living Genome manifest",
    )
    if manifest["kind"] != "living-genome-manifest":
        fail("Living Genome manifest kind must be living-genome-manifest")
    if manifest["schemaVersion"] != "0.1.0":
        fail("Living Genome schemaVersion must be 0.1.0")
    if not isinstance(manifest["genomeId"], str) or not manifest["genomeId"]:
        fail("Living Genome genomeId must be a non-empty string")
    if manifest["status"] not in {"draft", "canonical-draft", "active", "deprecated"}:
        fail("Living Genome status is invalid")
    if not isinstance(manifest["authority"], dict):
        fail("Living Genome authority must be an object")
    if manifest["authority"] != {
        "ratifiedAmendment": False,
        "executionAuthorized": False,
        "monetaryActivation": False,
        "productionCertified": False,
    }:
        fail("Living Genome authority flags must all be false and exactly match the doctrine boundary")

    source = manifest["source"]
    require_keys(
        source,
        {
            "repository",
            "manifestPath",
            "schemaPath",
            "commit",
            "gitBlob",
            "projectionPath",
            "projectionSha256",
            "flightManifestSha256",
            "sourceMarkdownSha256",
        },
        "Living Genome source",
    )
    if source["commit"] != projection["source"]["commit"]:
        fail("Living Genome source commit does not match the Flight Paper projection")
    if source["gitBlob"] != projection["source"]["gitBlob"]:
        fail("Living Genome source blob does not match the Flight Paper projection")
    if source["projectionPath"] != "manifests/aetherion.flight-paper.projection.json":
        fail("Living Genome source projectionPath is not the checked-in projection")
    if source["projectionSha256"] != sha256_bytes(projection_path.read_bytes()):
        fail("Living Genome source projectionSha256 does not match the projection file")
    if source["flightManifestSha256"] != projection["source"]["manifestSha256"]:
        fail("Living Genome source flightManifestSha256 does not match the projection")
    if source["sourceMarkdownSha256"] != projection["source"]["sourceMarkdownSha256"]:
        fail("Living Genome source sourceMarkdownSha256 does not match the projection")
    if manifest["provenance"]["sourceCommit"] != source["commit"]:
        fail("Living Genome provenance sourceCommit does not match source.commit")

    coverage = manifest["coverage"]
    require_keys(
        coverage,
        {"chapterCount", "claimCount", "claimIndex", "fullText"},
        "Living Genome coverage",
    )
    if coverage["chapterCount"] != len(manifest["chapters"]):
        fail("Living Genome coverage chapterCount does not match chapters")
    if coverage["claimCount"] != len(manifest["claims"]):
        fail("Living Genome coverage claimCount does not match claims")
    if coverage["chapterCount"] != projection["coverage"]["chapterCount"]:
        fail("Living Genome chapterCount does not match the projection")
    if coverage["claimCount"] != projection["coverage"]["claimCount"]:
        fail("Living Genome claimCount does not match the projection")

    projection_chapters = projection.get("chapters", [])
    projection_claims = projection.get("claims", [])
    manifest_chapters = manifest.get("chapters", [])
    manifest_claims = manifest.get("claims", [])
    unique_ids(manifest_chapters, "chapter")
    unique_ids(manifest_claims, "claim")
    unique_ids(manifest["treeMappings"], "Tree mapping")
    if [item.get("id") for item in manifest_chapters] != [item.get("id") for item in projection_chapters]:
        fail("Living Genome chapter ids/order do not match the projection")
    if [item.get("id") for item in manifest_claims] != [item.get("id") for item in projection_claims]:
        fail("Living Genome claim ids/order do not match the projection")
    for chapter, projected in zip(manifest_chapters, projection_chapters):
        for field in ("number", "title", "markdownSha256"):
            if chapter.get(field) != projected.get(field):
                fail(f"Living Genome chapter field mismatch: {chapter.get('id')}.{field}")
    chapter_ids = {chapter["id"] for chapter in manifest_chapters}
    claim_by_id = {claim["id"]: claim for claim in manifest_claims}
    for claim in manifest_claims:
        if claim["chapterId"] not in chapter_ids:
            fail(f"Living Genome claim {claim['id']} references unknown chapter {claim['chapterId']}")
        if claim["evidenceStatus"] not in {
            "not-started",
            "not-actively-tested",
            "local-observation",
            "independent-review-pending",
            "accepted",
        }:
            fail(f"Living Genome claim {claim['id']} has invalid evidenceStatus")
        if claim["independentAcceptanceStatus"] not in {"not-started", "pending", "accepted", "rejected"}:
            fail(f"Living Genome claim {claim['id']} has invalid independentAcceptanceStatus")
        if claim["authority"] != "none":
            fail(f"Living Genome claim {claim['id']} must retain authority none")
        if not claim["acceptanceRequired"] or not claim["sourceReferences"]:
            fail(f"Living Genome claim {claim['id']} must retain acceptanceRequired/sourceReferences")
        if not claim["treeNodeId"]:
            fail(f"Living Genome claim {claim['id']} must map to a Tree node")

    mappings = manifest["treeMappings"]
    tree_nodes = {node["id"]: node for node in tree.get("nodes", []) if isinstance(node, dict) and "id" in node}
    for mapping in mappings:
        claim = claim_by_id.get(mapping.get("claimId"))
        if claim is None:
            fail(f"Tree mapping {mapping.get('id')} references unknown claim {mapping.get('claimId')}")
        if mapping.get("treeNodeId") != claim.get("treeNodeId"):
            fail(f"Tree mapping {mapping.get('id')} treeNodeId does not match claim {claim['id']}")
        if mapping.get("relation") != "documents":
            fail(f"Tree mapping {mapping.get('id')} must use relation documents")
        if mapping.get("status") != "active":
            fail(f"Tree mapping {mapping.get('id')} must be active")
        if mapping.get("treeNodeId") not in tree_nodes:
            fail(f"Tree mapping {mapping.get('id')} references unknown Tree node {mapping.get('treeNodeId')}")
        if "genesis.living-genome" not in mapping.get("sourceRefs", []):
            fail(f"Tree mapping {mapping.get('id')} must cite genesis.living-genome")
    if manifest["tree"]["nodeId"] not in tree_nodes:
        fail(f"Living Genome Tree node {manifest['tree']['nodeId']} does not exist")
    for node_id in manifest["tree"]["mappingNodeIds"]:
        if node_id not in tree_nodes:
            fail(f"Living Genome mapping node {node_id} does not exist")
    if set(manifest["tree"]["mappingNodeIds"]) != {claim["treeNodeId"] for claim in manifest_claims}:
        fail("Living Genome mappingNodeIds do not cover exactly the claim Tree nodes")
    if len(mappings) != len(manifest_claims):
        fail("Living Genome must have one Tree mapping per claim")

    atlas_entities = {entity.get("id"): entity for entity in atlas.get("entities", []) if isinstance(entity, dict)}
    entity_id = manifest["atlas"]["entityId"]
    if entity_id not in atlas_entities:
        fail(f"Living Genome Atlas entity {entity_id} does not exist")
    entity = atlas_entities[entity_id]
    if entity.get("type") != "publication":
        fail(f"Living Genome Atlas entity {entity_id} must be a publication")
    if entity.get("evidenceStatus") != "public-research-package":
        fail(f"Living Genome Atlas entity {entity_id} has unexpected evidenceStatus")

    check_forbidden_keys(manifest)
    return {
        "chapters": len(manifest_chapters),
        "claims": len(manifest_claims),
        "treeMappings": len(mappings),
        "treeNodes": len(tree_nodes),
        "atlasEntities": len(atlas_entities),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    try:
        counts = validate_living_genome(args.manifest)
    except ValidationError as exc:
        print(f"Living Genome validation failed: {exc}", file=sys.stderr)
        return 1
    print(
        "Validated Living Genome "
        f"{counts['chapters']} chapters / {counts['claims']} claims / "
        f"{counts['treeMappings']} Tree mappings / {counts['atlasEntities']} Atlas entities"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
