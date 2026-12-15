import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.validation.validate_living_genome import validate_living_genome

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "manifests" / "living-genome.manifest.json"
GENERATOR = ROOT / "tools" / "generate_living_genome.py"


class LivingGenomeManifestTests(unittest.TestCase):
    def test_living_genome_and_links_validate(self) -> None:
        counts = validate_living_genome()
        self.assertEqual(counts["chapters"], 24)
        self.assertEqual(counts["claims"], 10)
        self.assertEqual(counts["treeMappings"], 10)

    def test_generator_check_is_current(self) -> None:
        result = subprocess.run(
            [sys.executable, str(GENERATOR), "--check"],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_regeneration_is_byte_identical(self) -> None:
        original = MANIFEST_PATH.read_bytes()
        subprocess.run([sys.executable, str(GENERATOR)], cwd=ROOT, check=True, text=True, capture_output=True)
        self.assertEqual(MANIFEST_PATH.read_bytes(), original)

    def _manifest_copy(self, mutate) -> Path:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        mutate(manifest)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            self._paths = tmp
            return path

    def test_source_projection_digest_mismatch_is_rejected(self) -> None:
        def mutate(manifest):
            manifest["source"]["projectionSha256"] = "0" * 64

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            mutate(manifest)
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)

    def test_claim_tree_mapping_to_unknown_node_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["claims"][0]["treeNodeId"] = "does-not-exist"
            manifest["treeMappings"][0]["treeNodeId"] = "does-not-exist"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)

    def test_unknown_atlas_entity_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["atlas"]["entityId"] = "does-not-exist"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)

    def test_authority_flag_cannot_be_turned_on(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["authority"]["executionAuthorized"] = True
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)

    def test_forbidden_private_record_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["privateRecord"] = {"note": "must never be inherited"}
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)

    def test_manifest_against_json_schema(self) -> None:
        import json

        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "schemas" / "LivingGenome.schema.json").read_text(encoding="utf-8"))
        import jsonschema

        jsonschema.validate(manifest, schema)

    def test_schema_violation_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.manifest.json"
            manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
            manifest["unexpectedField"] = True
            path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(Exception):
                validate_living_genome(path)


if __name__ == "__main__":
    unittest.main()
