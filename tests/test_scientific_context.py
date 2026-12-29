"""Phase 2 graph and adversarial regressions; synthetic projects only."""
import copy
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from test_rc7_phase2 import actual, receipt, check, base, PINNED_CORPUS
from scientific_context import graph, lookup_plan, verify_consultation, _references
from method_routes import REQUIRED_DESIGN, new_profile, MGMT
from trace_execution import run_script
import argparse

class ContextTests(unittest.TestCase):
    def test_public_pin_index_matches_manifest(self):
        manifest=json.loads((Path(__file__).resolve().parents[1]/"knowledge/methodology/retrieval_manifest.json").read_text())
        expected={r[3]:[r[0],r[2],r[4],r[6]!="EXCLUIDO_COM_JUSTIFICATIVA"] for r in manifest["records"]}
        self.assertEqual(receipt.source_pins(),expected)

    def test_all_method_fields_trigger_first_fill_without_private_query(self):
        self.assertEqual(sum(map(len,REQUIRED_DESIGN.values())),46)
        for route, fields in REQUIRED_DESIGN.items():
            for field in fields:
                result=lookup_plan(route,field,"","PRIVATE draft")
                self.assertTrue(result["required"])
                self.assertEqual(result["trigger"],"FIRST_METHOD_QUESTION")
                self.assertNotIn("PRIVATE",result["generic_query"])

    def test_progressive_preserves_lexical_and_limits_expansion(self):
        import consult_github_methodology as reader
        from test_rc7_phase2 import fetch
        for q in ("qualitative case study","problematisation assumptions","repair a leaking kitchen faucet"):
            old=reader.query(q,ref=PINNED_CORPUS,fetch=fetch,ranker="legacy")["hits"]
            new=reader.query(q,ref=PINNED_CORPUS,fetch=fetch,ranker="progressive_experimental")["hits"]
            if old: self.assertEqual(old,new)
            else: self.assertLessEqual(len(new),2)

    def test_unchanged_field_does_not_trigger(self):
        self.assertFalse(lookup_plan("QUALITATIVE","material_sources","same","same")["required"])

    def test_legacy_pipe_delimited_references(self):
        self.assertEqual(_references("S-0001 | S-0002; SEARCH-0003, BUSCA-0004", "Search_ID"),
                         (["S-0001", "S-0002", "SEARCH-0003", "BUSCA-0004"], False))
        self.assertEqual(_references("DEC-0001 | EV-0001 | invalid", "DEC_ID"), (["DEC-0001"], True))
        self.assertEqual(_references("EV-0001 | EV-0002", "Evidence_ID"), (["EV-0001", "EV-0002"], False))

    def test_graph_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); m=root/MGMT; m.mkdir()
            (m/"METHOD_PROFILE.json").write_text(json.dumps(new_profile("QUALITATIVE")))
            with (m/"17_Decision_Log.csv").open("w") as stream:
                stream.write("DEC_ID,Decision_type,Decision_question,Trace_ID,Notes\nDEC-0001,METHOD,Researcher methodological detail: sampling_logic,TRACE-0001,PRIVATE PERSON\n")
            (m/"13_Traceability_Log.csv").write_text("Trace_ID,CADA_ID\nTRACE-0001,CADA-0001\n")
            (m/"11_CADA_Control.csv").write_text("CADA_ID,Related_research_IDs\nCADA-0001,DEC-0001\n")
            result=graph(root,anchor="FIELD:sampling_logic")
            self.assertIn(["FIELD:sampling_logic","DEC-0001","RECORDED_FIELD_DECISION"],result["edges"])
            self.assertIn(["DEC-0001","TRACE-0001","RECORDED_TRACE_ID"],result["edges"])
            self.assertNotIn("PRIVATE PERSON",json.dumps(result))
            self.assertFalse(result["scientific_gate_approved"])
            other=root/"other"; other.mkdir()
            self.assertEqual(graph(other,anchor="DEC-0001")["nodes"],[])

    def test_eight_adversarial_projections(self):
        valid=receipt.build("qualitative case study","DESIGN_CHANGE",actual("qualitative case study"))
        cases=[dict(methodology_applied=True),dict(methodology_trigger="FAKE",methodology_fallback=dict(status="NOT_RUN",capability_blocker="blocked",foundation_reference="reference",trigger="FAKE"))]
        for changes in [dict(status="NO_MATCH",hits=[],channels=dict(editorial="NO_MATCH_IN_CATALOG",lead="NO_MATCH",pdf="NO_MATCH_IN_PUBLIC_PDF_CATALOG")),dict(channels=dict(editorial=None,pdf=None,lead=None)),dict(recorded_at=None),dict(hits=[dict(valid["hits"][0],sha256="0"*64)]),dict(hits=[dict(valid["hits"][0],evidence_grade="L")]),dict(hits=[dict(valid["hits"][0],kind="LEAD",source_id="SRC-0385",path="knowledge/methodology/source_cards/src-0385.md")])]:
            cases.append(dict(methodology_trigger="DESIGN_CHANGE",methodology_receipt=dict(valid,**changes),methodology_applied=True,methodology_application_trace="x",methodology_application_artifact="x"))
        self.assertEqual(len(cases),8)
        for case in cases:
            self.assertNotEqual(check(dict(base(),**case))["status"],"CHECKS_PASS")

    def test_trace_readback_and_bound_query(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); m=root/MGMT; m.mkdir()
            (m/"PROJECT_CONFIG.json").write_text(json.dumps(dict(storage_mode="WORK_FALLBACK",fallback_authorized=True)))
            plan=lookup_plan("QUALITATIVE","sampling_logic")
            rel=MGMT+"/lookup.json"; q=plan["generic_query"]; trig=plan["trigger"]
            args=argparse.Namespace(project=str(root),script="consult_live_methodology.py",script_args=["--question",q,"--trigger",trig,"--receipt-output",rel,"--ref",PINNED_CORPUS],outputs=[rel],inputs=[],stage="02",cada_id="",action="DECLARED",summary="Generic lookup",materiality="ASSISTIVE")
            def simulated(*a,**kw):
                (root/rel).write_text(json.dumps(receipt.build(q,trig,actual(q))))
                return subprocess.CompletedProcess(a[0],0,b"",b"")
            with patch("trace_execution.subprocess.run",side_effect=simulated):
                self.assertEqual(run_script(args),0)
            result=verify_consultation(root,plan,"TRACE-0001")
            self.assertFalse(result["application_assessed"])
            self.assertTrue(result["pinned_corpus_verified"])
            ctx=graph(root,anchor="TRACE-0001")
            self.assertTrue(any(e[2]=="VERIFIED_LOOKUP_OUTPUT" for e in ctx["edges"]))
            with self.assertRaisesRegex(ValueError,"MISMATCH"):
                verify_consultation(root,lookup_plan("QUALITATIVE","material_sources"),"TRACE-0001")
            import shutil
            other=root/"copied"; other.mkdir()
            shutil.copytree(m,other/MGMT)
            with self.assertRaisesRegex(ValueError,"UNVERIFIED"):
                verify_consultation(other,plan,"TRACE-0001")
            (root/rel).write_text("{}")
            with self.assertRaisesRegex(ValueError,"CHANGED"):
                verify_consultation(root,plan,"TRACE-0001")
