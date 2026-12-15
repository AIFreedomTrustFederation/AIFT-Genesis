"""Tests for public Living Genome binding and rollback in a Trust Seed."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "trust-seed" / "living_genome.py"
MANIFEST = ROOT / "manifests" / "living-genome.manifest.json"
SCHEMA = ROOT / "schemas" / "LivingGenome.schema.json"
TEMPLATE = ROOT / "templates" / "trust-seed"


def run_tool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_trust(base: Path) -> Path:
    trust = base / "trust"
    shutil.copytree(TEMPLATE, trust)
    return trust


class TrustSeedLivingGenomeTests(unittest.TestCase):
    def test_init_verify_and_public_only_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            trust = make_trust(Path(tmp))
            init = run_tool("init", "--trust", str(trust), "--manifest", str(MANIFEST), "--schema", str(SCHEMA))
            self.assertEqual(init.returncode, 0, init.stderr)
            binding = load(trust / "LIVING_GENOME.json")
            self.assertTrue(binding["publicOnly"])
            self.assertTrue(binding["offline"])
            self.assertFalse(binding["inheritsPrivateRecords"])
            self.assertFalse(binding["authority"]["productionCertified"])
            self.assertFalse(binding["authority"]["monetaryActivation"])
            self.assertEqual(binding["source"]["manifestSha256"], sha256(trust / "living-genome.manifest.json"))
            self.assertEqual(binding["source"]["schemaSha256"], sha256(trust / "LivingGenome.schema.json"))
            self.assertEqual(binding["coverage"]["chapterCount"], 24)
            self.assertEqual(binding["coverage"]["claimCount"], 10)
            verify = run_tool("verify", "--trust", str(trust))
            self.assertEqual(verify.returncode, 0, verify.stderr)
            self.assertIn("verified", verify.stdout.lower())

    def test_tampered_manifest_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            trust = make_trust(Path(tmp))
            self.assertEqual(run_tool("init", "--trust", str(trust), "--manifest", str(MANIFEST), "--schema", str(SCHEMA)).returncode, 0)
            manifest_path = trust / "living-genome.manifest.json"
            manifest = load(manifest_path)
            manifest["title"] = "tampered"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            verify = run_tool("verify", "--trust", str(trust))
            self.assertNotEqual(verify.returncode, 0)
            self.assertIn("digest mismatch", verify.stderr)

    def test_update_retains_previous_and_rollback_restores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            trust = make_trust(Path(tmp))
            self.assertEqual(run_tool("init", "--trust", str(trust), "--manifest", str(MANIFEST), "--schema", str(SCHEMA)).returncode, 0)
            old_sha = sha256(trust / "living-genome.manifest.json")

            updated = load(MANIFEST)
            updated["title"] = "Aetherion Living Genome (revision test)"
            updated_path = Path(tmp) / "updated.json"
            updated_path.write_text(json.dumps(updated), encoding="utf-8")
            updated = run_tool("update", "--trust", str(trust), "--manifest", str(updated_path), "--schema", str(SCHEMA))
            self.assertEqual(updated.returncode, 0, updated.stderr)
            new_sha = sha256(trust / "living-genome.manifest.json")
            self.assertNotEqual(new_sha, old_sha)
            update_id = hashlib.sha256(new_sha.encode()).hexdigest()[:16]
            self.assertEqual(run_tool("verify", "--trust", str(trust)).returncode, 0)
            self.assertTrue((trust / "history" / update_id / "living-genome.manifest.json").is_file())

            rollback = run_tool("rollback", "--trust", str(trust), "--update-id", update_id)
            self.assertEqual(rollback.returncode, 0, rollback.stderr)
            self.assertEqual(sha256(trust / "living-genome.manifest.json"), old_sha)
            self.assertEqual(run_tool("verify", "--trust", str(trust)).returncode, 0)

    def test_revocation_then_rollback_recovers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            trust = make_trust(Path(tmp))
            self.assertEqual(run_tool("init", "--trust", str(trust), "--manifest", str(MANIFEST), "--schema", str(SCHEMA)).returncode, 0)
            old_sha = sha256(trust / "living-genome.manifest.json")
            updated = load(MANIFEST)
            updated["title"] = "Aetherion Living Genome (revocation test)"
            updated_path = Path(tmp) / "updated.json"
            updated_path.write_text(json.dumps(updated), encoding="utf-8")
            update = run_tool("update", "--trust", str(trust), "--manifest", str(updated_path), "--schema", str(SCHEMA))
            self.assertEqual(update.returncode, 0, update.stderr)
            update_id = hashlib.sha256(sha256(trust / "living-genome.manifest.json").encode()).hexdigest()[:16]
            revoked = run_tool("revoke", "--trust", str(trust), "--reason", "acceptance revocation test")
            self.assertEqual(revoked.returncode, 0, revoked.stderr)
            failed = run_tool("verify", "--trust", str(trust))
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("revoked", failed.stderr)
            rolled_back = run_tool("rollback", "--trust", str(trust), "--update-id", update_id)
            self.assertEqual(rolled_back.returncode, 0, rolled_back.stderr)
            self.assertEqual(sha256(trust / "living-genome.manifest.json"), old_sha)
            self.assertFalse((trust / "REVOKED.json").exists())
            self.assertEqual(run_tool("verify", "--trust", str(trust)).returncode, 0)

    def test_private_record_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            trust = make_trust(Path(tmp))
            self.assertEqual(run_tool("init", "--trust", str(trust), "--manifest", str(MANIFEST), "--schema", str(SCHEMA)).returncode, 0)
            private = load(MANIFEST)
            private["privateRecords"] = ["must-not-inherit"]
            private_path = Path(tmp) / "private.json"
            private_path.write_text(json.dumps(private), encoding="utf-8")
            update = run_tool("update", "--trust", str(trust), "--manifest", str(private_path), "--schema", str(SCHEMA))
            self.assertNotEqual(update.returncode, 0)
            self.assertIn("privateRecords", update.stderr)
            self.assertEqual(run_tool("verify", "--trust", str(trust)).returncode, 0)


if __name__ == "__main__":
    unittest.main()