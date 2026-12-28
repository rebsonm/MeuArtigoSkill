"""Regression tests for the mandatory Meu Drive/MeuArtigo/project ancestry."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from drive_hierarchy_policy import validate


def good():
    return {
        "my_drive_root_id": "myDriveRoot001",
        "meuartigo_folder": {
            "id": "meuArtigoParent001",
            "name": "MeuArtigo",
            "parent_id": "myDriveRoot001",
        },
        "project_folder": {
            "id": "holosProject001",
            "name": "ARTIGO_HOLOS_2026",
            "parent_id": "meuArtigoParent001",
        },
        "provider_readback_verified": True,
        "duplicate_meuartigo_folders": 0,
        "project_duplicate_count": 0,
    }


class DriveHierarchyPolicyTests(unittest.TestCase):
    def assert_issue(self, state, issue):
        result = validate(state)
        self.assertEqual(result["status"], "BLOCK_OR_RECONCILE")
        self.assertIn(issue, result["issues"])
        self.assertFalse(result["remote_state_modified"])

    def test_valid_hierarchy(self):
        self.assertEqual(validate(good())["status"], "HIERARCHY_VERIFIED_IN_PROJECTION")

    def test_holos_in_drive_root_is_blocked(self):
        s = good()
        s["project_folder"]["parent_id"] = s["my_drive_root_id"]
        self.assert_issue(s, "PROJECT_NOT_CHILD_OF_MEUARTIGO")

    def test_meuartigo_nested_elsewhere_is_blocked(self):
        s = good()
        s["meuartigo_folder"]["parent_id"] = "otherFolderRoot001"
        self.assert_issue(s, "MEUARTIGO_NOT_AT_MY_DRIVE_ROOT")

    def test_similar_name_is_not_accepted(self):
        s = good()
        s["meuartigo_folder"]["name"] = "Meu Artigo"
        self.assert_issue(s, "MEUARTIGO_FOLDER_NAME_INVALID")

    def test_missing_readback_is_blocked(self):
        s = good()
        del s["provider_readback_verified"]
        self.assert_issue(s, "PROVIDER_READBACK_NOT_VERIFIED")

    def test_missing_parent_is_blocked(self):
        s = good()
        s["project_folder"].pop("parent_id")
        self.assert_issue(s, "PROJECT_FOLDER_ID_OR_PARENT_MISSING")

    def test_duplicate_container_is_blocked(self):
        s = good()
        s["duplicate_meuartigo_folders"] = 2
        self.assert_issue(s, "MEUARTIGO_DUPLICATE_RECONCILIATION_REQUIRED")

    def test_duplicate_project_is_blocked(self):
        s = good()
        s["project_duplicate_count"] = 1
        self.assert_issue(s, "PROJECT_DUPLICATE_RECONCILIATION_REQUIRED")

    def test_same_id_is_blocked(self):
        s = good()
        s["project_folder"]["id"] = s["meuartigo_folder"]["id"]
        self.assert_issue(s, "PROJECT_AND_CONTAINER_SAME_ID")

    def test_no_mutations(self):
        s = good()
        before = copy.deepcopy(s)
        result = validate(s)
        self.assertEqual(s, before)
        self.assertFalse(result["scientific_gate_modified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
