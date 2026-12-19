#!/usr/bin/env python3
"""Validate the Living Genome element evidence index.

The index records, for each Federation element, which of the seven evidence
stages has verified evidence at an exact revision:

  observedSource -> candidateRevision -> acceptedSource -> integratedMain
  -> runtimeAcceptance -> physicalAcceptance -> productionCommissioning

It binds to the canonical Living Genome manifest by digest and references
existing registries by key. It never copies registry records and never records
activity of people: the whole exists in every part as structure, not as
surveillance. All checks are local and offline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import jsonschema

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INDEX = REPO_ROOT / "manifests" / "living-genome.elements.json"
DEFAULT_SCHEMA = REPO_ROOT / "schemas" / "LivingGenomeElements.schema.json"
GENOME_PATH = REPO_ROOT / "manifests" / "living-genome.manifest.json"
ATLAS_PATH = REPO_ROOT / "manifests" / "living-atlas.manifest.json"

GENESIS_REPOSITORY = "AIFreedomTrustFederation/AIFT-Genesis"
STAGES = (
    "observedSource",
    "candidateRevision",
    "acceptedSource",
    "integratedMain",
    "runtimeAcceptance",
    "physicalAcceptance",
    "productionCommissioning",
)
# A stage that is reached needs these stages reached as well. Source stages are
# independent facts (code can be merged without independent acceptance, and
# the index must be able to say so), but nothing is runtime-accepted before it
# is integrated, physically accepted before runtime acceptance, or commissioned
# before every earlier gate has evidence.
REQUIRES = {
    "acceptedSource": ("observedSource",),
    "integratedMain": ("observedSource",),
    "runtimeAcceptance": ("integratedMain",),
    "physicalAcceptance": ("runtimeAcceptance",),
    "productionCommissioning": (
        "observedSource",
        "acceptedSource",
        "integratedMain",
        "runtimeAcceptance",
        "physicalAcceptance",
    ),
}
# Keys that would turn structure into surveillance or leak private material.
FORBIDDEN_KEYS = {
    "privateRecord", "privateRecords", "secret", "secrets", "credential",
    "credentials", "password", "privateKey", "monetaryBalance",
    "monetaryBalances", "email", "emails", "phone", "ipAddress", "location",
    "geolocation", "deviceId", "userId", "users", "personalData", "activity",
    "activityLog", "keystrokes", "messages",
}


class ValidationError(Exception):
    """Raised when the element index is invalid."""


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


def check_forbidden_keys(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_KEYS:
                fail(f"forbidden key in element index: {path}.{key}")
            check_forbidden_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_forbidden_keys(child, f"{path}[{index}]")


def reached(stage: dict[str, Any]) -> bool:
    return stage.get("status") == "reached"


def check_cycles(graph: dict[str, list[str]]) -> None:
    state: dict[str, int] = {}

    def visit(node: str, trail: list[str]) -> None:
        if state.get(node) == 1:
            fail("element dependency cycle: " + " -> ".join(trail + [node]))
        if state.get(node) == 2:
            return
        state[node] = 1
        for dep in graph[node]:
            visit(dep, trail + [node])
        state[node] = 2

    for node in sorted(graph):
        visit(node, [])


def validate_elements(
    index_path: Path = DEFAULT_INDEX,
    schema_path: Path = DEFAULT_SCHEMA,
    genome_path: Path = GENOME_PATH,
    atlas_path: Path = ATLAS_PATH,
) -> dict[str, Any]:
    index = load_json(index_path)
    schema = load_json(schema_path)
    try:
        jsonschema.validate(index, schema)
    except jsonschema.ValidationError as exc:
        fail(f"element index/schema validation failed: {exc.message}")
    check_forbidden_keys(index)

    genome = load_json(genome_path)
    if index["genomeId"] != genome.get("genomeId"):
        fail("element index genomeId does not match the Living Genome manifest")
    if index["genomeManifest"]["sha256"] != hashlib.sha256(genome_path.read_bytes()).hexdigest():
        fail("element index is bound to a different Living Genome manifest revision")

    registries: dict[str, dict[str, Any]] = {}
    for registry in index["registries"]:
        if registry["id"] in registries:
            fail(f"duplicate registry id: {registry['id']}")
        if registry["revision"] == "this-revision" and registry["repository"] != GENESIS_REPOSITORY:
            fail(f"registry {registry['id']}: only Genesis-local registries may use this-revision")
        registries[registry["id"]] = registry

    # Genesis-local registries are resolved against the files in this revision,
    # so a key that does not exist is rejected. Remote registries are pinned to
    # an exact commit; their keys are recorded, not re-verified offline.
    local_keys: dict[str, set[str]] = {}
    for registry_id, registry in registries.items():
        if registry["revision"] != "this-revision":
            continue
        path = (REPO_ROOT / registry["path"]) if registry["path"] != "manifests/living-atlas.manifest.json" else atlas_path
        data = load_json(path)
        collection = data.get("entities") if "entities" in data else data.get("nodes")
        if not isinstance(collection, list):
            fail(f"registry {registry_id}: {registry['path']} has no entities or nodes list")
        local_keys[registry_id] = {
            str(item.get(registry["keyField"])) for item in collection if isinstance(item, dict)
        }

    elements: dict[str, dict[str, Any]] = {}
    seen_refs: set[tuple[str, str]] = set()
    for element in index["elements"]:
        element_id = element["id"]
        if element_id in elements:
            fail(f"duplicate element id: {element_id}")
        ref = element["registryRef"]
        if ref["registry"] not in registries:
            fail(f"element {element_id} references unknown registry {ref['registry']}")
        if (ref["registry"], ref["key"]) in seen_refs:
            fail(f"element {element_id} duplicates registry entry {ref['registry']}:{ref['key']}")
        seen_refs.add((ref["registry"], ref["key"]))
        if ref["registry"] in local_keys and ref["key"] not in local_keys[ref["registry"]]:
            fail(f"element {element_id} key {ref['key']} does not exist in {ref['registry']}")
        stages = element["stages"]
        for name in STAGES:
            stage = stages[name]
            if not reached(stage):
                continue
            for required in REQUIRES.get(name, ()):
                if not reached(stages[required]):
                    fail(f"element {element_id}: {name} is reached without {required}")
        if reached(stages["acceptedSource"]) and not stages["acceptedSource"].get("acceptedBy"):
            fail(f"element {element_id}: acceptedSource needs acceptedBy (an independent reviewer or role)")
        if reached(stages["integratedMain"]) and stages["integratedMain"]["ref"] not in {"main", "master"}:
            fail(f"element {element_id}: integratedMain must name the default branch")
        if reached(stages["productionCommissioning"]) and not stages["productionCommissioning"].get("approval"):
            fail(f"element {element_id}: productionCommissioning needs a recorded human approval")
        elements[element_id] = element

    graph: dict[str, list[str]] = {}
    for element_id, element in elements.items():
        for dep in element["dependsOn"]:
            if dep == element_id:
                fail(f"element {element_id} depends on itself")
            if dep not in elements:
                fail(f"element {element_id} depends on unknown element {dep}")
        graph[element_id] = list(element["dependsOn"])
    check_cycles(graph)

    if index["coverage"]["elementCount"] != len(elements):
        fail("element index coverage elementCount does not match elements")

    counts = {name: 0 for name in STAGES}
    for element in elements.values():
        for name in STAGES:
            if reached(element["stages"][name]):
                counts[name] += 1
    return {"elements": len(elements), "registries": len(registries), "reached": counts}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args()
    try:
        result = validate_elements(args.index)
    except ValidationError as exc:
        print(f"Living Genome element validation failed: {exc}", file=sys.stderr)
        return 1
    reached_summary = ", ".join(f"{name} {count}" for name, count in result["reached"].items())
    print(f"Validated {result['elements']} Living Genome elements across {result['registries']} registries ({reached_summary})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
