"""Step 3 behavioral regressions, public corpus and disposable project only."""
import contextlib,csv,io,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import matrix_workspace as mx
import matrix_migration as migration
import methodology_quality as quality
import consult_live_methodology as live
import consult_source_registry as registry
import offline_methodology_lookup as offline
import build_methodology_doi_links as doi_links
import methodology_receipt as receipt
import init_project
from transaction_coordinator import project_write_lock

def fetch(ref,path,cap):
    assert ref==receipt.PINNED_CORPUS
    b=(ROOT/path).read_bytes()
    if len(b)>cap: raise ValueError("cap")
    return b

class MethodQuality(unittest.TestCase):
    def test_ten_real_gaps_and_negative_controls(self):
        for q,target in [
            ("saturação de códigos versus significados","hennink-kaiser-2022-saturation-review"),
            ("diferenças em diferenças tendências paralelas","roth-etal-2023-did-identification"),
            ("reprodutibilidade computacional cadeia de insumos e resultados","reproducible-computational-workflow"),
            ("how to use public datasets with appropriate research fit","reusing-public-datasets"),
            ("privacidade ao compartilhar dados de pesquisa humana","open-human-research-privacy"),
            ("bibliometria não demonstra qualidade do conhecimento","bibliometrics-claim-boundary"),
            ("referências responsáveis evidência em vez de prestígio","responsible-referencing-practice"),
            ("testes de software não são validação científica","research-software-robustness"),
            ("reflexividade tecnológica no uso de LLM","ibrahim-voyer-2025-llm-reflexivity"),
            ("commercial AI analysis claims do not establish scientific validity","paulus-marone-2024-commercial-claims")]:
            with self.subTest(q=q):
                r=live.query(q,ref=receipt.PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch)
                self.assertIn(target,[Path(h["path"]).stem for h in r["methodology"]["card_hits"]])
                self.assertTrue(receipt.validate(receipt.build(q,"DESIGN_CHANGE",r)))
                self.assertTrue(all(h["evidence_state"]["full_source_read"] is False for h in r["methodology"]["card_hits"]))
                self.assertLessEqual(r["transport"]["requests"],10)
        for q in ("change bicycle tire","best ice cream flavors","winter flowers for a garden"):
            r=live.query(q,ref=receipt.PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch)
            self.assertFalse(r["methodology"]["card_hits"])
    def test_limitations_exact_id_and_no_approval(self):
        for sid in quality.LIMITATIONS:
            hit=registry.query(sid,ref=receipt.PINNED_CORPUS,fetch=fetch)["hits"][0]
            self.assertEqual(hit["source_id"],sid);self.assertEqual(hit["mandatory_limitation"],quality.LIMITATIONS[sid])
            self.assertFalse(hit["scientific_review_approved"])
            shortlist=offline.lookup(sid)["channels"]["LEAD"]
            self.assertEqual(shortlist[0]["mandatory_limitation"],quality.LIMITATIONS[sid])
        self.assertFalse(registry.query("SRC-0385",ref=receipt.PINNED_CORPUS,fetch=fetch)["hits"])
    def test_exact_doi_links_not_evidence(self):
        self.assertEqual(doi_links.generate(ROOT),(ROOT/doi_links.OUTPUT).read_bytes())
        links=offline.related_metadata([{"path":"knowledge/methodology/pdfs/lycariao-roque-costa-2023.pdf"}])
        self.assertTrue(links["links"])
        self.assertFalse(links["source_read"])
        self.assertTrue(all(x["status"]=="SAME_CATALOGUED_DOI_VERSION_AND_CONTENT_UNVERIFIED" for x in links["links"]))
    def test_compact_distinguishes_locating_from_extraction(self):
        q="qualitative case study"
        r=live.query(q,ref=receipt.PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch,compact=True)
        for item in r["methodology"]["card_hits"]+r["methodology"]["pdf_hits"]+r["bibliographic_leads"]["hits"]:
            self.assertEqual(item["evidence_state"]["stage"],"LOCATED_METADATA_ONLY")
            self.assertFalse(item["evidence_state"]["source_text_returned"])
            self.assertFalse(item["evidence_state"]["scientific_validation"])

class Migration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(init_project.main(["--path",str(self.base),"--name","MigrationFixture","--problem","Synthetic question",
                  "--storage-mode","WORK_FALLBACK","--fallback-authorized-by","Fixture researcher"]),0)
        self.root=next(self.base.glob("ARTIGO_*"))
        self.wb=mx.workbook_path(self.root); self.original=mx.read_workbook(self.wb)
    def legacy(self,kind):
        mx.export_registers(self.root,self.original)
        if kind!="duplicate":
            self.wb.unlink()
            cfg=mx.config(self.root);cfg.pop("matrix_storage");cfg.pop("master_matrix_file")
            (self.root/mx.MGMT/"PROJECT_CONFIG.json").write_text(json.dumps(cfg))
        if kind=="visual":
            w=mx.engine().Workbook();w.active["A1"]="historical separate visual content";w.save(self.wb);w.close()
    def test_csv_only_migration_full_roundtrip(self):
        self.legacy("csv")
        rel=mx.MGMT+"/02_Search_Log.csv"
        with (self.root/rel).open("a",encoding="utf-8",newline="") as f:
            csv.DictWriter(f,fieldnames=mx.schema()[rel]).writerow({"Search_ID":"SEARCH-0001","Literal_query":"=literal\ntext","Records_found":"0005"})
        expected=mx.read_registers(self.root);before=mx.inventory(self.root);p=migration.plan(self.root)
        self.assertEqual(mx.inventory(self.root),before)
        r=migration.apply(self.root,self.base/"backup",p["plan_sha256"])
        self.assertTrue(r["all_register_values_preserved"]);self.assertFalse(r["scientific_gate_approved"])
        self.assertEqual(mx.read_workbook(mx.workbook_path(self.root)),expected)
        self.assertEqual(mx.inventory(self.base/"backup/original"),before)
        self.assertFalse(list((self.root/mx.MGMT).glob("*.csv")))
    def test_identical_dual_and_stale_plan(self):
        self.legacy("duplicate");p=migration.plan(self.root)
        cont=self.root/mx.MGMT/"CONTINUIDADE.md";cont.write_text(cont.read_text()+"\nexternal edit")
        with self.assertRaisesRegex(ValueError,"STALE_MIGRATION_PLAN"): migration.apply(self.root,self.base/"backup",p["plan_sha256"])
        p=migration.plan(self.root);migration.apply(self.root,self.base/"backup",p["plan_sha256"])
        self.assertEqual(mx.read_workbook(mx.workbook_path(self.root)),self.original)
    def test_divergent_modern_blocks(self):
        self.legacy("duplicate")
        rel=mx.MGMT+"/02_Search_Log.csv"
        with (self.root/rel).open("a",encoding="utf-8",newline="") as f:
            csv.DictWriter(f,fieldnames=mx.schema()[rel]).writerow({"Search_ID":"SEARCH-9999"})
        with self.assertRaisesRegex(ValueError,"DIVERGENT"): migration.plan(self.root)
    def test_visual_requires_acknowledgement_and_retains_original(self):
        self.legacy("visual");p=migration.plan(self.root);before=mx.digest(self.wb)
        with self.assertRaisesRegex(ValueError,"VISUAL_CONTENT_REVIEW"): migration.apply(self.root,self.base/"backup",p["plan_sha256"])
        r=migration.apply(self.root,self.base/"backup",p["plan_sha256"],reviewed_legacy_sha=before)
        self.assertFalse(r["legacy_visual_values_automatically_merged"])
        self.assertEqual(mx.digest(self.base/"backup"/"original"/mx.MGMT/self.wb.name),before)
    def test_migration_rollback_and_remote_block(self):
        self.legacy("csv");before=mx.inventory(self.root);p=migration.plan(self.root)
        actual=mx.atomic_copy;calls=0
        def fail_once(s,t):
            nonlocal calls
            calls+=1
            if calls==2: raise OSError("injected")
            return actual(s,t)
        with patch.object(mx,"atomic_copy",side_effect=fail_once),self.assertRaises(OSError):
            migration.apply(self.root,self.base/"backup",p["plan_sha256"])
        self.assertEqual(mx.inventory(self.root),before)
        cfg=mx.config(self.root);cfg["storage_mode"]="GOOGLE_DRIVE_STAGING";cfg["fallback_authorized"]=False
        (self.root/mx.MGMT/"PROJECT_CONFIG.json").write_text(json.dumps(cfg))
        p=migration.plan(self.root)
        with self.assertRaisesRegex(ValueError,"REMOTE_MIGRATION_BLOCKED"): migration.apply(self.root,self.base/"remote",p["plan_sha256"])
    def test_two_host_stages_reject_stale_and_stage_lock(self):
        a=self.base/"a";b=self.base/"b";mx.prepare(self.root,a);mx.prepare(self.root,b)
        for stage in (a,b):
            f=stage/"project"/mx.MGMT/"CONTINUIDADE.md";f.write_text(f.read_text()+"\n"+stage.name)
        # A different process tries to commit while another writer holds stage.
        with project_write_lock(a/"project"):
            result=subprocess.run([sys.executable,str(ROOT/"scripts/matrix_workspace.py"),"commit",str(self.root),str(a),"--apply"],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0);self.assertIn("LOCAL_RESEARCH_WRITE_IN_PROGRESS",result.stderr)
        mx.commit(self.root,a)
        with self.assertRaisesRegex(ValueError,"STALE_PROJECT_BASELINE"):mx.commit(self.root,b)
        self.assertIn("\na",(self.root/mx.MGMT/"CONTINUIDADE.md").read_text())
if __name__=="__main__": unittest.main()
