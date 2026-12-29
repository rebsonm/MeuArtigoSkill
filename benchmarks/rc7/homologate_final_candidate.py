#!/usr/bin/env python3
"""Execute a traceable mapping of the 18 RC.6.1 acceptance scenarios.

The fixtures exercise local runtime and projections only. The native host,
Drive permissions, researcher experience and independent scientific review
are deliberately not inferred from these unit/integration checks.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = {
    "T01": ["test_01_workspace"],
    "T02": ["test_02_no_auth"],
    "T03": ["test_03_cross_project"],
    "T04": ["test_04_continue"],
    "T05": ["test_05_pending_choice"],
    "T06": ["test_06_nonblocking"],
    "T07": ["test_07_blocking"],
    "T08": ["test_08_partial_sync", "test_21_decision_recovery"],
    "T09": ["test_09_modes"],
    "T10": ["test_10_optional_tools", "test_23_no_fake_tool", "test_25_retrieval_failed"],
    "T11": ["test_11_queue", "test_27_no_invented_counts"],
    "T12": ["test_12_doi_not_read", "test_22_semantic"],
    "T13": ["test_13_rights"],
    "T14": ["test_14_quant_retrieval_synthetic"],
    "T15": ["test_15_legacy_schema"],
    "T16": ["test_16_independence"],
    "T17": ["test_17_zero_gain"],
    "T18": ["test_18_compare"],
}
EXTRA = {
    "T01": ["test_phase6_real_initializer_continuity.RealInitializedContinuityTests.test_initializer_and_router_share_the_real_canonical_path", "test_drive_hierarchy_policy.DriveHierarchyPolicyTests.test_missing_readback_is_blocked"],
    "T02": ["test_phase5_next_step_router.NextStepPhase5Tests.test_unauthorized_fallback_requires_storage_reconfirmation"],
    "T03": ["test_rc7_scientific_cache.Cache.test_expiry_protocol_and_project_isolation"],
    "T04": ["test_phase5_next_step_router.NextStepPhase5Tests.test_proximo_selects_authorized_technical_prep_without_approving_any_gate"],
    "T05": ["test_phase5_next_step_router.NextStepPhase5Tests.test_after_task_is_done_router_stops_at_next_human_science_gate",
            "test_operational_decision_contract.DecisionContract.test_missing_menu",
            "test_operational_decision_contract.DecisionContract.test_plain_continue_cannot_bypass",
            "test_operational_decision_contract.DecisionContract.test_resume_human_decision",
            "test_operational_decision_contract.DecisionContract.test_native_surface_projection_passes",
            "test_operational_decision_contract.DecisionContract.test_plain_chat_surface_projection_passes"],
    "T08": ["test_phase5_cada_continuity_transaction.Phase5RecordedCompletionTests.test_transaction_mid_commit_failure_restores_all_three_files", "test_phase5_cada_continuity_transaction.Phase5RecordedCompletionTests.test_explicit_recovery_of_interrupted_prepared_journal"],
    "T09": ["test_phase6_real_initializer_continuity.RealInitializedContinuityTests.test_actual_dashboard_minimal_and_full_use_same_root_state"],
    "T10": ["test_installed_methodology_retrieval.InstalledMethodologyBoundaryTests.test_moving_ref_bad_budget_and_unavailable_host"],
    "T11": ["test_phase5_next_step_router.NextStepPhase5Tests.test_gate_order_uses_ids_not_physical_csv_row_order"],
    "T12": ["test_rc7_methodological_quality.MethodQuality.test_exact_doi_links_not_evidence"],
    "T13": ["test_hybrid_public_retriever.HybridPublicRetrievalTests.test_unreviewed_rights_block_public_pdf_even_with_matching_card"],
    "T14": ["test_rc7_methodological_quality.MethodQuality.test_ten_real_gaps_and_negative_controls"],
    "T15": ["test_rc7_methodological_quality.Migration.test_csv_only_migration_full_roundtrip","test_rc7_methodological_quality.Migration.test_migration_rollback_and_remote_block"],
    "T17": ["test_rc7_phase1.Phase1.test_zero_work"],
    "T18": ["test_quality_benchmark.QualityBenchmarkTests.test_cross_version_comparison_does_not_invent_missing_scores"],
}


def run():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "tests"), PYTHONDONTWRITEBYTECODE="1")
    rows = []
    for case, names in BASE.items():
        selectors = ["test_rc6_candidate.Tests." + x for x in names] + EXTRA.get(case, [])
        result = subprocess.run([sys.executable, "-m", "unittest", "-v", *selectors],
                                cwd=ROOT, env=env, capture_output=True, text=True)
        row = {"case": case, "selectors": selectors,
               "local_status": "PASS" if result.returncode == 0 else "FAIL",
               "native_chatgpt_status": "NOT_RUN", "native_gemini_status": "NOT_RUN"}
        if result.returncode:
            row["failure"] = result.stderr[-8000:]
        rows.append(row)
    return {"scope": "LOCAL_FIXTURE_ACCEPTANCE_MAPPING_ONLY", "scenarios": rows,
            "local_passed": sum(r["local_status"] == "PASS" for r in rows),
            "scenario_count": len(rows), "native_host_acceptance_verified": False,
            "independent_scientific_review": False, "researcher_experience_measured": False,
            "production_release_authorized": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = run()
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{result['local_passed']}/{result['scenario_count']} local scenarios passed")
    sys.exit(result["local_passed"] != result["scenario_count"])
