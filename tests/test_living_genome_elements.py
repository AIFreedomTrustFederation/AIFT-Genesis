import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.validation.validate_living_genome_elements import (
    STAGES,
    ValidationError,
    validate_elements,
)

ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "manifests" / "living-genome.elements.json"
VALIDATOR = ROOT / "tools" / "validation" / "validate_living_genome_elements.py"
REVISION = "a" * 40


def reached(**extra):
    stage = {
        "status": "reached",
        "revision": REVISION,
        "ref": "main",
        "verifiedAt": "2026-12-16",
        "evidence": ["test fixture"],
    }
    stage.update(extra)
    return stage


class LivingGenomeElementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))

    def check(self, index) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "living-genome.elements.json"
            path.write_text(json.dumps(index), encoding="utf-8")
            return validate_elements(path)

    def element(self, index, element_id):
        return next(e for e in index["elements"] if e["id"] == element_id)

    def test_checked_in_index_validates(self) -> None:
        result = validate_elements()
        self.assertEqual(result["elements"], len(self.index["elements"]))
        self.assertEqual(result["reached"]["productionCommissioning"], 0)

    def test_cli_validates(self) -> None:
        result = subprocess.run([sys.executable, str(VALIDATOR)], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_every_element_declares_all_seven_stages(self) -> None:
        self.assertEqual(tuple(self.index["stageOrder"]), STAGES)
        for element in self.index["elements"]:
            self.assertEqual(set(element["stages"]), set(STAGES), element["id"])

    def test_binding_to_a_different_genome_revision_is_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        index["genomeManifest"]["sha256"] = "0" * 64
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_runtime_acceptance_without_integration_is_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        target = index["elements"][0]
        target["stages"]["integratedMain"] = {"status": "not-evidenced"}
        target["stages"]["runtimeAcceptance"] = reached(ref="runtime:test")
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_commissioning_needs_every_gate_and_human_approval(self) -> None:
        index = copy.deepcopy(self.index)
        target = index["elements"][0]
        stages = target["stages"]
        stages["observedSource"] = reached()
        stages["acceptedSource"] = reached(acceptedBy="hermes")
        stages["integratedMain"] = reached()
        stages["runtimeAcceptance"] = reached(ref="runtime:test")
        stages["physicalAcceptance"] = reached(ref="node:test")
        stages["productionCommissioning"] = reached(ref="production")
        with self.assertRaises(ValidationError):
            self.check(index)
        stages["productionCommissioning"]["approval"] = "recorded human approval reference"
        self.check(index)
        stages["acceptedSource"] = {"status": "not-evidenced"}
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_accepted_source_needs_an_independent_reviewer(self) -> None:
        index = copy.deepcopy(self.index)
        target = index["elements"][0]
        target["stages"]["observedSource"] = reached()
        target["stages"]["acceptedSource"] = reached()
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_integrated_main_must_name_the_default_branch(self) -> None:
        index = copy.deepcopy(self.index)
        target = index["elements"][0]
        target["stages"]["observedSource"] = reached()
        target["stages"]["integratedMain"] = reached(ref="feature-branch")
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_short_or_symbolic_revisions_are_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        index["elements"][0]["stages"]["observedSource"] = reached(revision="HEAD")
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_unknown_local_registry_key_is_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        local = next(e for e in index["elements"] if e["registryRef"]["registry"] == "genesis.atlas")
        local["registryRef"]["key"] = "repo-does-not-exist"
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_duplicate_registry_entry_is_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        clone = copy.deepcopy(index["elements"][0])
        clone["id"] = "duplicate-of-first"
        index["elements"].append(clone)
        index["coverage"]["elementCount"] += 1
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_dependency_cycles_and_unknown_dependencies_are_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        index["elements"][0]["dependsOn"] = ["not-an-element"]
        with self.assertRaises(ValidationError):
            self.check(index)
        index = copy.deepcopy(self.index)
        a, b = index["elements"][0], index["elements"][1]
        a["dependsOn"] = [b["id"]]
        b["dependsOn"] = [a["id"]]
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_personal_or_activity_fields_are_rejected(self) -> None:
        index = copy.deepcopy(self.index)
        index["elements"][0]["stages"]["observedSource"]["email"] = "someone@example.com"
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_registry_records_are_referenced_not_copied(self) -> None:
        index = copy.deepcopy(self.index)
        index["elements"][0]["registryRef"]["description"] = "copied registry text"
        with self.assertRaises(ValidationError):
            self.check(index)

    def test_authority_flags_cannot_be_raised(self) -> None:
        index = copy.deepcopy(self.index)
        index["authority"]["productionCertified"] = True
        with self.assertRaises(ValidationError):
            self.check(index)


if __name__ == "__main__":
    unittest.main()
