"""Synthetic canonical memory tests; no live projects, no network or gate approval."""
import contextlib
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import init_project
import matrix_workspace as mx
import scientific_memory as mem

class Memory(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.new("Fixture")
        self.index=0

    def new(self,name):
        args=["--path",str(self.base),"--name",name,"--problem","Synthetic research",
              "--storage-mode","WORK_FALLBACK","--fallback-authorized-by","Fixture researcher"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(init_project.main(args),0)
        return next(self.base.glob(f"ARTIGO_{name}_*"))

    def stage(self):
        self.index+=1
        dest=self.base/f"stage-{self.index}"
        mx.prepare(self.root,dest)
        return dest,dest/"project"

    def decision(self, question, answer, *, status="APPROVED", supersedes=""):
        dest, work=self.stage()
        args=[sys.executable,str(ROOT/"scripts/governance_events.py"),"decision",str(work),
              "--type","METHOD","--question",question,"--decision",answer,"--status",status]
        if status != "PROPOSED":
            args.extend(["--rationale","Synthetic rationale secret fixture",
                         "--decided-by","Fixture researcher","--evidence","Synthetic approval record"])
        if supersedes: args.extend(["--supersedes",supersedes])
        subprocess.run(args,check=True,capture_output=True)
        mx.commit(self.root,dest)

    def get(self,query):
        return mem.view(self.root,query=query,limit=50)

    def decisions(self,query):
        return {r["id"]:r["disposition"] for r in self.get(query)["matches"] if r["id"].startswith("DEC-")}

    def test_retrieve_original_not_redecide_and_no_private_text(self):
        self.decision("Validação híbrida do gabarito normativo","Review controversial cases")
        r=self.get("validacao hibrida gabarito normativo")
        self.assertEqual(self.decisions("validacao hibrida gabarito normativo"),
                         {"DEC-0001":"DECLARED_CURRENT_REVIEW_ORIGINAL"})
        self.assertFalse(r["human_identity_authenticated"])
        self.assertFalse(r["scientific_gate_approved"])
        self.assertNotIn("Synthetic rationale secret fixture",json.dumps(r))
        self.assertNotIn("Review controversial cases",json.dumps(r))
        decision=next(x for x in r["matches"] if x["id"]=="DEC-0001")
        self.assertTrue(decision["locator"].endswith("#17_Decision_Log"))
        self.assertEqual(decision["recorded_refs"]["Trace_ID"],["TRACE-0002"])
        self.assertTrue(r["original_records_required"])

    def test_supersession_and_proposal_do_not_override(self):
        question="Independent panel composition"
        self.decision(question,"Two reviewers")
        self.decision(question,"Three proposed",status="PROPOSED",supersedes="DEC-0001")
        self.assertEqual(self.decisions(question)["DEC-0001"],"DECLARED_CURRENT_REVIEW_ORIGINAL")
        self.decision(question,"Three reviewers",supersedes="DEC-0001")
        self.assertEqual(self.decisions(question),{"DEC-0001":"SUPERSEDED_BY_RECORDED_DECISION",
          "DEC-0002":"PROPOSED_NOT_APPROVED","DEC-0003":"DECLARED_CURRENT_REVIEW_ORIGINAL"})

    def test_conflict_is_not_resolved_by_recency(self):
        self.decision("Independent panel composition","Two reviewers")
        self.decision("Independent panel composition","Three reviewers")
        r=self.get("Independent panel composition")
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertEqual(set(self.decisions("Independent panel composition").values()),{"RECONCILE_CONFLICTING_DECISIONS"})

    def test_unrelated_supersession_and_missing_provenance(self):
        self.decision("Independent panel composition","Two reviewers")
        self.decision("Primary outcome","Error rate",supersedes="DEC-0001")
        self.assertEqual(self.get("Independent panel composition")["status"],"REVIEW_REQUIRED")
        self.assertIn("RECONCILE_SUPERSESSION",self.decisions("Primary outcome").values())
        item=next(r for r in self.get("Primary outcome")["matches"] if r["id"]=="DEC-0002")
        self.assertIn("SUPERSESSION_TOPIC_MISMATCH",item["review_reasons"])
        self.assertEqual(item["review_action"],"CONSULT_EXISTING_ORIGINAL_EVIDENCE_BEFORE_REQUESTING_NEW_DECISION")

    def test_revision_chain_branch_and_derived_review_links(self):
        question="Independent panel composition"
        self.decision(question,"Two reviewers")
        self.decision(question,"Three reviewers",supersedes="DEC-0001")
        self.decision(question,"Four reviewers",supersedes="DEC-0002")
        dispositions=self.decisions(question)
        self.assertEqual(dispositions["DEC-0001"],"SUPERSEDED_BY_RECORDED_DECISION")
        self.assertEqual(dispositions["DEC-0002"],"SUPERSEDED_BY_RECORDED_DECISION")
        self.assertEqual(dispositions["DEC-0003"],"DECLARED_CURRENT_REVIEW_ORIGINAL")
        self.decision(question,"Five reviewers",supersedes="DEC-0001")
        self.assertEqual(self.get(question)["status"],"REVIEW_REQUIRED")
        self.assertEqual(self.decisions(question)["DEC-0001"],"RECONCILE_SUPERSESSION")

    def test_method_field_checksum_reconciles_changed_value(self):
        from method_routes import REQUIRED_DESIGN
        import hashlib
        stage,work=self.stage()
        profile=work/mx.MGMT/"METHOD_PROFILE.json"
        data=json.loads(profile.read_bytes())
        field=REQUIRED_DESIGN["QUANTITATIVE"][0]
        data["route"]="QUANTITATIVE"; data["route_details"]={field:"Recorded value"}
        profile.write_text(json.dumps(data))
        digest=hashlib.sha256(b"Recorded value").hexdigest()
        subprocess.run([sys.executable,str(ROOT/"scripts/governance_events.py"),"decision",str(work),
            "--type","METHOD","--question","Researcher methodological detail: "+field,
            "--decision",field+" formally recorded; declared value checksum "+digest,
            "--status","APPROVED","--rationale","Fixture rationale","--decided-by","Researcher",
            "--evidence","Fixture approval"],check=True,capture_output=True)
        mx.commit(self.root,stage)
        self.assertEqual(self.decisions(field)["DEC-0001"],"DECLARED_CURRENT_REVIEW_ORIGINAL")
        stage,work=self.stage()
        profile=work/mx.MGMT/"METHOD_PROFILE.json"
        data=json.loads(profile.read_bytes());data["route_details"][field]="Changed without new decision"
        profile.write_text(json.dumps(data))
        mx.commit(self.root,stage)
        self.assertEqual(self.decisions(field)["DEC-0001"],"RECONCILE_METHOD_FIELD_CHECKSUM")

    def test_incremental_and_isolation(self):
        before=mem.view(self.root,include_checkpoint=True)["checkpoint"]
        inventory=mx.inventory(self.root)
        self.assertEqual(mem.view(self.root,previous=before)["delta"]["counts"],
                         {"added":0,"changed":0,"absent":0})
        self.assertEqual(mx.inventory(self.root),inventory)
        self.decision("Independent panel composition","Two reviewers")
        after=mem.view(self.root,previous=before,limit=50)
        self.assertIn("DEC-0001",after["delta"]["added"])
        self.assertFalse(after["delta"]["deletion_verified"])
        other=self.new("Other")
        self.assertEqual(mem.view(other,query="Independent panel composition")["query_result"],
                         "NO_MATCH_NOT_PROOF_OF_ABSENCE")
        with self.assertRaisesRegex(ValueError,"PROJECT_MISMATCH"): mem.view(other,previous=before)

    def test_checkpoint_private_exclusive_and_delta_cli(self):
        output=self.base/"checkpoint.json"
        args=[sys.executable,str(ROOT/"scripts/scientific_memory.py"),str(self.root)]
        r=subprocess.run(args+["--checkpoint-out",str(output)],capture_output=True,text=True,check=True)
        self.assertTrue(json.loads(r.stdout)["checkpoint_written"])
        self.assertNotIn("Synthetic research",output.read_text())
        self.assertEqual(subprocess.run(args+["--checkpoint-out",str(output)],capture_output=True).returncode,2)
        self.assertEqual(subprocess.run(args+["--checkpoint-out",str(self.root/"bad.json")],capture_output=True).returncode,2)
        resumed=json.loads(subprocess.run(args+["--since",str(output)],capture_output=True,text=True,check=True).stdout)
        self.assertEqual(resumed["delta"]["counts"]["changed"],0)

    def test_duplicate_authority_and_stale_workbook_block(self):
        p=self.root/next(iter(mx.schema()))
        p.write_text("duplicate")
        with self.assertRaisesRegex(ValueError,"DUPLICATE_ACTIVE"): mem.view(self.root)
        p.unlink()
        original=mx.digest
        calls=[0]
        def changing(path):
            h=original(path)
            calls[0]+=1
            return h if calls[0]==1 else "0"*64
        with patch.object(mx,"digest",side_effect=changing):
            with self.assertRaisesRegex(ValueError,"CHANGED_DURING_READ"): mem.view(self.root)

    def test_legacy_search_identifier_preserved(self):
        stage,work=self.stage()
        rel=mx.MGMT+"/02_Search_Log.csv"
        with (work/rel).open("a",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=mx.schema()[rel])
            writer.writerow({"Search_ID":"S-0001","Conceptual_blocks":"Legacy unique normative search",
                             "Literal_query":"Local query fixture","Status":"COMPLETE"})
        mx.commit(self.root,stage)
        view=mem.view(self.root,query="Legacy unique normative search",limit=5)
        self.assertEqual([m["id"] for m in view["matches"]],["S-0001"])
        self.assertTrue(mem.valid_id("S-0001","Search_ID"))
        self.assertFalse(mem.valid_id("S-0001","DEC_ID"))
        self.assertFalse(mem.valid_id("S-1","Search_ID"))

    def test_large_topic_index_bounded_and_incremental(self):
        stage,work=self.stage()
        rel=mx.MGMT+"/02_Search_Log.csv"
        with (work/rel).open("a",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=mx.schema()[rel])
            for i in range(1,1001):
                writer.writerow({"Search_ID":f"SEARCH-{i:04d}","Conceptual_blocks":"Synthetic unrelated topic" if i!=987 else "Unique normative validation",
                                 "Literal_query":"Local query fixture","Status":"COMPLETE"})
        mx.commit(self.root,stage)
        view=mem.view(self.root,query="Unique normative validation",limit=5,include_checkpoint=True)
        self.assertEqual(view["record_count"],1011)
        self.assertEqual([m["id"] for m in view["matches"]],["SEARCH-0987"])
        checkpoint=view.pop("checkpoint")
        self.assertLess(len(json.dumps(view)),4000)
        after=mem.view(self.root,previous=checkpoint,limit=5)
        self.assertEqual(after["delta"]["counts"],{"added":0,"changed":0,"absent":0})
        self.assertEqual(len(after["matches"]),5)

    def test_resume_integration_and_bounded_projection(self):
        self.decision("Primary outcome","Error rate")
        args=[sys.executable,str(ROOT/"scripts/research_resume_brief.py"),str(self.root),"--format","guided-json"]
        r=json.loads(subprocess.run(args,capture_output=True,text=True,check=True).stdout)
        self.assertEqual(r["scientific_memory"]["status"],"INDEX_READY")
        self.assertLessEqual(len(r["scientific_memory"]["matches"]),8)
        self.decision("Primary outcome","Referral rate")
        r=json.loads(subprocess.run(args,capture_output=True,text=True,check=True).stdout)
        self.assertTrue(r["memory_review_required"])
        self.assertEqual(r["scientific_memory"]["status"],"REVIEW_REQUIRED")
        self.assertEqual(r["state"],"BLOCKED")
        self.assertTrue(all(row[10]=="PENDING" for row in mx.read_workbook(mx.workbook_path(self.root))[mx.MGMT+"/18_Human_Validation_Gates.csv"]))

if __name__=="__main__": unittest.main()
