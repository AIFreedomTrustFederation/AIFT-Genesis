#!/usr/bin/env python3
"""Bind a Genesis Trust Seed to the public Living Genome and support recovery.

The trust seed inherits the public Living Genome manifest and schema only. It
never copies private records, credentials, administrative permissions, or
monetary balances. All operations are local and offline; no network access is
performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "manifests" / "living-genome.manifest.json"
DEFAULT_SCHEMA = ROOT / "schemas" / "LivingGenome.schema.json"
BINDING_NAME = "LIVING_GENOME.json"
MANIFEST_NAME = "living-genome.manifest.json"
SCHEMA_NAME = "LivingGenome.schema.json"
HISTORY_DIR = "history"
FORBIDDEN_KEYS = {
    "privateRecord", "privateRecords", "secret", "secrets", "credential",
    "credentials", "password", "privateKey", "monetaryBalance",
    "monetaryBalances", "administrativePermission", "administrativePermissions",
}
PUBLIC_ONLY = True


def fail(message: str) -> None:
    raise SystemExit(f"living-genome trust binding: {message}")


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read {path}: {exc}")
    if not isinstance(value, dict):
        fail(f"{path} must contain a JSON object")
    return value


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_forbidden(value: Any, label: str = "document") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in FORBIDDEN_KEYS:
                fail(f"forbidden key in {label}: {key}")
            check_forbidden(child, f"{label}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_forbidden(child, f"{label}[{index}]")


def validate_manifest(manifest_path: Path, schema_path: Path) -> dict[str, Any]:
    try:
        import jsonschema
    except ImportError:
        fail("jsonschema is required to validate the Living Genome manifest (pip install jsonschema)")
    manifest = load_json(manifest_path)
    schema = load_json(schema_path)
    try:
        jsonschema.validate(manifest, schema)
    except jsonschema.ValidationError as exc:
        fail(f"Living Genome manifest/schema validation failed: {exc.message}")
    check_forbidden(manifest, "Living Genome manifest")
    if manifest.get("authority", {}).get("productionCertified") is not False:
        fail("Living Genome productionCertified must remain false")
    if manifest.get("authority", {}).get("monetaryActivation") is not False:
        fail("Living Genome monetaryActivation must remain false")
    if not manifest.get("source", {}).get("commit"):
        fail("Living Genome source commit is required")
    if not manifest.get("source", {}).get("gitBlob"):
        fail("Living Genome source gitBlob is required")
    if manifest.get("coverage", {}).get("chapterCount") != len(manifest.get("chapters", [])):
        fail("Living Genome coverage.chapterCount does not match chapters")
    if manifest.get("coverage", {}).get("claimCount") != len(manifest.get("claims", [])):
        fail("Living Genome coverage.claimCount does not match claims")
    return manifest


def binding_for(manifest_path: Path, schema_path: Path, source_commit: str, manifest_sha: str, manifest_data: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "aift.living-genome.trust-binding.v1",
        "status": "canonical-draft",
        "publicOnly": PUBLIC_ONLY,
        "offline": True,
        "inheritsPrivateRecords": False,
        "forbidsAutomaticInheritance": [
            "privateRecords",
            "credentials",
            "administrativePermissions",
            "monetaryBalances",
        ],
        "source": {
            "repository": "https://github.com/AIFreedomTrustFederation/AIFT-Genesis",
            "commit": source_commit,
            "manifestPath": MANIFEST_NAME,
            "manifestSha256": manifest_sha,
            "schemaPath": SCHEMA_NAME,
            "schemaSha256": sha256_file(schema_path),
            "manifestSchemaVersion": "0.1.0",
        },
        "coverage": {
            "chapterCount": manifest_data.get("coverage", {}).get("chapterCount", len(manifest_data.get("chapters", []))),
            "claimCount": manifest_data.get("coverage", {}).get("claimCount", len(manifest_data.get("claims", []))),
        },
        "authority": {
            "ratifiedAmendment": False,
            "executionAuthorized": False,
            "monetaryActivation": False,
            "productionCertified": False,
        },
    }


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def copy_bindings(trust: Path, manifest: Path, schema: Path) -> tuple[str, str]:
    local_manifest = trust / MANIFEST_NAME
    local_schema = trust / SCHEMA_NAME
    shutil.copyfile(manifest, local_manifest)
    shutil.copyfile(schema, local_schema)
    manifest_sha = sha256_file(local_manifest)
    schema_sha = sha256_file(local_schema)
    manifest_data = load_json(local_manifest)
    source_commit = manifest_data["source"]["commit"]
    binding = binding_for(local_manifest, local_schema, source_commit, manifest_sha, manifest_data)
    binding["source"]["schemaSha256"] = schema_sha
    write_json(trust / BINDING_NAME, binding)
    return manifest_sha, schema_sha


def verify_trust(trust: Path) -> dict[str, Any]:
    revocation_path = trust / "REVOKED.json"
    if revocation_path.is_file():
        fail("trust binding is revoked")
    binding_path = trust / BINDING_NAME
    manifest_path = trust / MANIFEST_NAME
    schema_path = trust / SCHEMA_NAME
    for path in (binding_path, manifest_path, schema_path):
        if not path.is_file():
            fail(f"missing trust binding file: {path.name}")
    binding = load_json(binding_path)
    if binding.get("schema") != "aift.living-genome.trust-binding.v1":
        fail("unexpected Living Genome trust binding schema")
    if binding.get("publicOnly") is not True or binding.get("offline") is not True:
        fail("trust binding must be publicOnly/offline")
    if binding.get("inheritsPrivateRecords") is not False:
        fail("trust binding must not inherit private records")
    manifest = validate_manifest(manifest_path, schema_path)
    if sha256_file(manifest_path) != binding["source"]["manifestSha256"]:
        fail("Living Genome manifest digest mismatch")
    if sha256_file(schema_path) != binding["source"]["schemaSha256"]:
        fail("Living Genome schema digest mismatch")
    if manifest["source"]["commit"] != binding["source"]["commit"]:
        fail("Living Genome source commit mismatch")
    check_forbidden(binding, "trust binding")
    if binding.get("authority", {}).get("productionCertified") is not False:
        fail("trust binding productionCertified must remain false")
    return {
        "genomeId": manifest["genomeId"],
        "sourceCommit": manifest["source"]["commit"],
        "manifestSha256": sha256_file(manifest_path),
        "schemaSha256": sha256_file(schema_path),
        "chapters": len(manifest["chapters"]),
        "claims": len(manifest["claims"]),
    }


def ensure_trust(trust: Path) -> None:
    if not trust.is_dir():
        fail(f"trust directory not found: {trust}")
    if not (trust / "LOCAL_MANIFEST.json").is_file():
        fail("trust does not contain LOCAL_MANIFEST.json")


def cmd_init(args: argparse.Namespace) -> int:
    ensure_trust(args.trust)
    manifest = validate_manifest(args.manifest, args.schema)
    copy_bindings(args.trust, args.manifest, args.schema)
    result = verify_trust(args.trust)
    print(f"Living Genome bound: {result['genomeId']} @ {result['sourceCommit']}")
    print(f"Manifest SHA-256: {result['manifestSha256']}")
    print(f"Chapters/claims: {result['chapters']}/{result['claims']}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    result = verify_trust(args.trust)
    print(f"Living Genome trust binding verified: {result['genomeId']} @ {result['sourceCommit']}")
    print(f"Manifest SHA-256: {result['manifestSha256']}")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    ensure_trust(args.trust)
    verify_trust(args.trust)
    new_manifest = validate_manifest(args.manifest, args.schema)
    new_sha = sha256_file(args.manifest)
    old_binding = load_json(args.trust / BINDING_NAME)
    old_sha = old_binding["source"]["manifestSha256"]
    if new_sha == old_sha:
        print("Living Genome unchanged; no update written")
        return 0

    update_id = hashlib.sha256(new_sha.encode()).hexdigest()[:16]
    history = args.trust / HISTORY_DIR / update_id
    history.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.trust / BINDING_NAME, history / BINDING_NAME)
    shutil.copy2(args.trust / MANIFEST_NAME, history / MANIFEST_NAME)
    shutil.copy2(args.trust / SCHEMA_NAME, history / SCHEMA_NAME)
    (history / "PREVIOUS.md").write_text(
        f"# Previous Living Genome\n\nupdate-id: {update_id}\nmanifest-sha256: {old_sha}\n",
        encoding="utf-8",
    )
    copy_bindings(args.trust, args.manifest, args.schema)
    verify_trust(args.trust)
    print(f"Living Genome updated: {update_id}")
    print(f"Previous manifest SHA-256: {old_sha}")
    print(f"New manifest SHA-256: {new_sha}")
    print(f"History: {history}")
    return 0


def cmd_rollback(args: argparse.Namespace) -> int:
    ensure_trust(args.trust)
    history = args.trust / HISTORY_DIR / args.update_id
    if not history.is_dir():
        fail(f"unknown update id: {args.update_id}")
    previous_binding = load_json(history / BINDING_NAME)
    previous_sha = previous_binding["source"]["manifestSha256"]
    shutil.copy2(history / MANIFEST_NAME, args.trust / MANIFEST_NAME)
    shutil.copy2(history / SCHEMA_NAME, args.trust / SCHEMA_NAME)
    shutil.copy2(history / BINDING_NAME, args.trust / BINDING_NAME)
    revocation_path = args.trust / "REVOKED.json"
    if revocation_path.exists():
        revocation_path.unlink()
    result = verify_trust(args.trust)
    if result["manifestSha256"] != previous_sha:
        fail("rollback manifest digest mismatch")
    print(f"Living Genome rolled back to {previous_sha}")
    return 0


def cmd_revoke(args: argparse.Namespace) -> int:
    ensure_trust(args.trust)
    verify_trust(args.trust)
    binding = load_json(args.trust / BINDING_NAME)
    revocation = {
        "schema": "aift.living-genome.trust-revocation.v1",
        "revoked": True,
        "reason": args.reason,
        "previousManifestSha256": binding["source"]["manifestSha256"],
    }
    write_json(args.trust / "REVOKED.json", revocation)
    print(f"Living Genome binding revoked: {args.reason}")
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    ensure_trust(args.trust)
    history = args.trust / HISTORY_DIR
    if not history.is_dir():
        print("No Living Genome history")
        return 0
    for entry in sorted(history.iterdir()):
        if entry.is_dir():
            binding_path = entry / BINDING_NAME
            if binding_path.is_file():
                binding = load_json(binding_path)
                print(f"{entry.name} {binding['source']['manifestSha256']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="bind a trust seed to the public Living Genome")
    init.add_argument("--trust", type=Path, required=True)
    init.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    init.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    init.set_defaults(func=cmd_init)

    verify = subparsers.add_parser("verify", help="verify a trust seed binding offline")
    verify.add_argument("--trust", type=Path, required=True)
    verify.set_defaults(func=cmd_verify)

    update = subparsers.add_parser("update", help="update a trust seed with retention of the previous state")
    update.add_argument("--trust", type=Path, required=True)
    update.add_argument("--manifest", type=Path, required=True)
    update.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    update.set_defaults(func=cmd_update)

    rollback = subparsers.add_parser("rollback", help="roll back to a retained Living Genome update")
    rollback.add_argument("--trust", type=Path, required=True)
    rollback.add_argument("--update-id", required=True)
    rollback.set_defaults(func=cmd_rollback)

    revoke = subparsers.add_parser("revoke", help="revoke a trust binding without deleting retained history")
    revoke.add_argument("--trust", type=Path, required=True)
    revoke.add_argument("--reason", required=True)
    revoke.set_defaults(func=cmd_revoke)

    history = subparsers.add_parser("history", help="list retained Living Genome updates")
    history.add_argument("--trust", type=Path, required=True)
    history.set_defaults(func=cmd_history)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())