#!/usr/bin/env python3
"""Read-only validation of the mandatory MeuArtigo Drive hierarchy.

This module cannot authenticate Google Drive observations or mutate folders.
The caller must first obtain fresh, independently verified parent metadata
from its authorized Drive connection. Never guess an ID or relocate a folder
on the strength of this projection alone.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

DRIVE_ID = re.compile(r"^[A-Za-z0-9_-]{10,128}$")
PARENT_NAME = "MeuArtigo"
SCHEMA = "MEU_ARTIGO_DRIVE_HIERARCHY_V1"


def valid_id(value: object) -> bool:
    return isinstance(value, str) and DRIVE_ID.fullmatch(value) is not None


def validate(state: dict) -> dict:
    """Check ID-based ancestry, not visual path or folder names alone."""
    if not isinstance(state, dict):
        raise ValueError("STATE_MUST_BE_OBJECT")
    issues = []
    legacy = state.get("legacy_authorization")
    legacy_valid = False
    drive_root = state.get("my_drive_root_id")
    container = state.get("meuartigo_folder")
    project = state.get("project_folder")
    if not valid_id(drive_root):
        issues.append("MY_DRIVE_ROOT_ID_MISSING")
    if not isinstance(container, dict) or not all(
        valid_id(container.get(key)) for key in ("id", "parent_id")
    ):
        issues.append("MEUARTIGO_FOLDER_ID_OR_PARENT_MISSING")
    else:
        if container.get("name") != PARENT_NAME:
            issues.append("MEUARTIGO_FOLDER_NAME_INVALID")
        if valid_id(drive_root) and container["parent_id"] != drive_root:
            issues.append("MEUARTIGO_NOT_AT_MY_DRIVE_ROOT")
    if not isinstance(project, dict) or not all(
        valid_id(project.get(key)) for key in ("id", "parent_id")
    ):
        issues.append("PROJECT_FOLDER_ID_OR_PARENT_MISSING")
    elif isinstance(container, dict) and valid_id(container.get("id")):
        if project["parent_id"] != container["id"]:
            legacy_valid = (isinstance(legacy, dict)
                and legacy.get("existing_project") is True
                and legacy.get("operation") == "RESUME_EXISTING"
                and legacy.get("project_folder_id") == project.get("id")
                and legacy.get("parent_id") == project.get("parent_id")
                and isinstance(legacy.get("human_authorization_receipt"), str)
                and bool(legacy["human_authorization_receipt"].strip()))
            if not legacy_valid:
                issues.append("PROJECT_NOT_CHILD_OF_MEUARTIGO")
    if isinstance(container, dict) and isinstance(project, dict):
        if container.get("id") == project.get("id"):
            issues.append("PROJECT_AND_CONTAINER_SAME_ID")
    if type(state.get("duplicate_meuartigo_folders")) is not int or state["duplicate_meuartigo_folders"] != 0:
        issues.append("MEUARTIGO_DUPLICATE_RECONCILIATION_REQUIRED")
    if type(state.get("project_duplicate_count")) is not int or state["project_duplicate_count"] != 0:
        issues.append("PROJECT_DUPLICATE_RECONCILIATION_REQUIRED")
    if state.get("provider_readback_verified") is not True:
        issues.append("PROVIDER_READBACK_NOT_VERIFIED")
    return {
        "schema": SCHEMA,
        "status": "HIERARCHY_VERIFIED_IN_PROJECTION" if not issues else "BLOCK_OR_RECONCILE",
        "issues": sorted(set(issues)),
        "legacy_existing_project_exception": legacy_valid and not issues,
        "remote_state_modified": False,
        "scientific_gate_modified": False,
        "validation_scope": "SUPPLIED_PROVIDER_METADATA_ONLY_NOT_INDEPENDENT_DRIVE_ACCESS",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path, help="JSON containing fresh Drive folder metadata")
    args = parser.parse_args()
    try:
        result = validate(json.loads(args.state.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        result = {"schema": SCHEMA, "status": "BLOCK_OR_RECONCILE",
                  "issues": [type(exc).__name__], "remote_state_modified": False}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "HIERARCHY_VERIFIED_IN_PROJECTION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
