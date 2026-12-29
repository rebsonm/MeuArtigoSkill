"""Synthetic contracts for typed project context, gaps and impact review."""
from __future__ import annotations
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import scientific_context as ctx
from method_routes import MGMT,new_profile
from init_project import TABLES

def rows(root,file,records):
    p=root/MGMT/file
    headers=TABLES[MGMT+"/"+file]
    with p.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=headers)
        writer.writeheader()
        writer.writerows(records)

def make_project(root):
    m=root/MGMT; m.mkdir(parents=True)
    for file in ctx.REGISTERS: rows(root,file,[])
    rows(root,"04_FullText_Tracker.csv",[])
    (m/"METHOD_PROFILE.json").write_text(json.dumps(new_profile("QUALITATIVE")))
    rows(root,"02_Search_Log.csv",[{"Search_ID":"SEARCH-0001","Literal_query":"PRIVATE QUERY"}])
    rows(root,"03_Screening.csv",[{"Record_ID":"REC-0001","Search_ID":"SEARCH-0001"},{"Record_ID":"REC-0002"}])
    rows(root,"04_FullText_Tracker.csv",[{"Record_ID":"REC-0001","Evidence_matrix_id":"EVID-0001","File_or_URL":"PRIVATE PATH","Source_sha256":"x"},
                                        {"Record_ID":"REC-0002","Evidence_matrix_id":"EVID-0002"}])
    rows(root,"05_Evidence_Matrix.csv",[{"Evidence_ID":"EVID-0001","Supporting_locator":"PRIVATE LOCATOR","Limitations":"PRIVATE LIMITATION"},
                                      {"Evidence_ID":"EVID-0002","Boundary_conditions":"PRIVATE BOUNDARY"}])
    rows(root,"09_Claims_Ledger.csv",[{"Claim_ID":"CLAIM-0001","Claim_text":"PRIVATE CLAIM","Claim_type":"L",
                "Evidence_IDs":"EVID-0001","Counter_Evidence_IDs":"EVID-0002","Boundary_conditions":"PRIVATE CONDITION",
                "Novelty_search_ref":"SEARCH-0001","Trace_IDs":"TRACE-0001"}])
    rows(root,"17_Decision_Log.csv",[{"DEC_ID":"DEC-0001","Evidence_IDs":"EVID-0001","Trace_ID":"TRACE-0001","Status":"APPROVED"}])
    rows(root,"13_Traceability_Log.csv",[{"Trace_ID":"TRACE-0001"}])
    rows(root,"18_Human_Validation_Gates.csv",[{"GATE_ID":"GATE-0001","DEC_IDs":"DEC-0001","Status":"PENDING"}])
    rows(root,"19_Snapshots.csv",[{"SNAP_ID":"SNAP-0001","DEC_IDs":"DEC-0001","Gate_ID":"GATE-0001"}])

class Phase3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name); make_project(self.root)
    def test_claim_context_keeps_support_counter_and_limitations_separate(self):
        g=ctx.graph(self.root,anchor="CLAIM-0001",depth=3)
        self.assertIn(["CLAIM-0001","EVID-0001","RECORDED_EVIDENCE_IDS"],g["edges"])
        self.assertIn(["CLAIM-0001","EVID-0002","RECORDED_COUNTER_EVIDENCE_IDS"],g["edges"])
        evidence=next(n for n in g["nodes"] if n["id"]=="EVID-0001")
        self.assertTrue(evidence["declared_fields_present"]["Limitations"])
        direction=next(e for e in g["edge_provenance"] if e["relation"]=="RECORDED_COUNTER_EVIDENCE_IDS")
        self.assertEqual(direction["register"],"09_Claims_Ledger.csv")
        self.assertEqual(direction["status"],"RECORDED_REFERENCE_ONLY")
        self.assertNotIn("PRIVATE",json.dumps(g))
        self.assertFalse(g["semantic_dependencies_verified"])
    def test_fulltext_binding_and_directional_impact(self):
        g=ctx.graph(self.root,anchor="REC-0001",direction="impact",depth=6)
        ids={n["id"] for n in g["nodes"]}
        for expected in ("FULLTEXT:REC-0001","EVID-0001","CLAIM-0001","DEC-0001","GATE-0001","SNAP-0001"):
            self.assertIn(expected,ids)
        self.assertNotIn("EVID-0002",ids)
        self.assertTrue(g["impact_is_review_candidate_only"])
        self.assertFalse(g["scientific_gate_approved"])
    def test_ambiguous_binding_never_selects_a_record(self):
        rows(self.root,"04_FullText_Tracker.csv",[{"Record_ID":"REC-0001","Evidence_matrix_id":"EVID-0001"},
                                               {"Record_ID":"REC-0002","Evidence_matrix_id":"EVID-0001"}])
        g=ctx.graph(self.root,anchor="EVID-0001")
        self.assertIn("AMBIGUOUS_EVIDENCE_RECORD:EVID-0001",g["issues"])
        self.assertFalse(any(e[0]=="EVID-0001" and e[2]=="RECORDED_EVIDENCE_TRACKER" for e in g["edges"]))
    def test_malformed_register_never_emits_partial_rows(self):
        rows(self.root,"05_Evidence_Matrix.csv",[{"Evidence_ID":"EVID-0001"},{"Evidence_ID":"EVID-0001"}])
        g=ctx.graph(self.root,anchor="CLAIM-0001")
        self.assertIn("REGISTER_UNAVAILABLE:05_Evidence_Matrix.csv",g["issues"])
        self.assertIn("EVID-0001",g["unresolved_references"])
        self.assertNotIn("EVID-0001",{n["id"] for n in g["nodes"]})
    def test_wrong_kind_reference_not_treated_as_evidence(self):
        rows(self.root,"09_Claims_Ledger.csv",[{"Claim_ID":"CLAIM-0001","Evidence_IDs":"DEC-0001","Counter_Evidence_IDs":"EVID-0002 RAW PRIVATE"}])
        g=ctx.graph(self.root,anchor="CLAIM-0001")
        self.assertIn("INVALID_REFERENCE:CLAIM-0001:Evidence_IDs",g["issues"])
        self.assertNotIn(["CLAIM-0001","DEC-0001","RECORDED_EVIDENCE_IDS"],g["edges"])
        self.assertNotIn("PRIVATE",json.dumps(g))
    def test_bound_comparison_and_cross_project_rejection(self):
        before=ctx.graph(self.root,anchor="CLAIM-0001")
        rows(self.root,"05_Evidence_Matrix.csv",[{"Evidence_ID":"EVID-0001","Limitations":"Changed"},{"Evidence_ID":"EVID-0002"}])
        after=ctx.graph(self.root,anchor="CLAIM-0001")
        delta=ctx.compare_context(before,after)
        self.assertIn("EVID-0001",delta["changed_node_digests"])
        self.assertFalse(delta["deletion_proven"])
        another=self.root/"different"; make_project(another)
        with self.assertRaises(ValueError):
            ctx.compare_context(before,ctx.graph(another,anchor="CLAIM-0001"))
    def test_stale_register_during_read_fails_closed(self):
        actual=ctx.read_local; seen=0
        def race(root,relative,*args,**kwargs):
            nonlocal seen
            raw=actual(root,relative,*args,**kwargs)
            if relative.endswith("05_Evidence_Matrix.csv"):
                seen+=1
                if seen>1: raw+=b"\n"
            return raw
        with patch.object(ctx,"read_local",side_effect=race):
            g=ctx.graph(self.root,anchor="CLAIM-0001")
        self.assertEqual(g["nodes"],[])
        self.assertIn("REGISTER_CHANGED_DURING_INDEX:05_Evidence_Matrix.csv",g["issues"])
    def test_truncation_explicit_and_read_only(self):
        before={p:p.read_bytes() for p in (self.root/MGMT).iterdir()}
        g=ctx.graph(self.root,anchor="REC-0001",direction="impact",depth=6,limit=2)
        self.assertTrue(g["truncated"])
        self.assertLessEqual(len(g["nodes"]),2)
        self.assertEqual(before,{p:p.read_bytes() for p in (self.root/MGMT).iterdir()})
    def test_real_cli_and_missing_anchor(self):
        cmd=[sys.executable,str(ROOT/"scripts/scientific_context.py"),str(self.root),"--anchor","REC-0001","--direction","impact","--depth","6"]
        out=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertTrue(json.loads(out.stdout)["impact_is_review_candidate_only"])
        missing=subprocess.run(cmd[:4]+["REC-9999"],capture_output=True,text=True)
        self.assertEqual(missing.returncode,2)
    def test_noisy_unrelated_issues_are_bounded(self):
        rows(self.root,"09_Claims_Ledger.csv",[{"Claim_ID":f"CLAIM-{i:04}","Evidence_IDs":"EVID-0001"} for i in range(1,101)])
        g=ctx.graph(self.root,anchor="REC-0002",limit=10)
        self.assertGreaterEqual(g["project_issue_count"],100)
        self.assertLessEqual(len(g["issues"]),10)
        self.assertGreater(g["issues_omitted"],0)

    def test_same_evidence_roles_are_a_review_signal(self):
        rows(self.root,"09_Claims_Ledger.csv",[{"Claim_ID":"CLAIM-0001","Evidence_IDs":"EVID-0001","Counter_Evidence_IDs":"EVID-0001"}])
        g=ctx.graph(self.root,anchor="CLAIM-0001")
        self.assertIn("SUPPORT_COUNTER_OVERLAP:CLAIM-0001",g["issues"])
