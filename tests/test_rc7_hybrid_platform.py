"""Cross-host archive parity and real local handoff with synthetic research data."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_gemini_bundle as gemini
import build_plugin_bundle as chatgpt
import build_methodology_lookup_index as index
import offline_methodology_lookup as lookup
import matrix_workspace as mx
from version_info import read_version
from verify_installed_bundle import verify

class Hybrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        version = read_version(ROOT)
        cls.plugin = cls.base / f"MeuArtigoPlugin-v{version}.zip"
        cls.gemini = cls.base / f"MeuArtigoGemini-v{version}.zip"
        chatgpt.package(ROOT, cls.plugin)
        gemini.package(ROOT, cls.gemini)
        with ZipFile(cls.plugin) as z:
            z.extractall(cls.base / "chatgpt")
        with ZipFile(cls.gemini) as z:
            z.extractall(cls.base / "gemini")
        cls.c = cls.base / "chatgpt/meu-artigo/skills/meu-artigo"
        cls.g = cls.base / "gemini"

    def run_script(self, host, script, *args):
        return subprocess.run([sys.executable, str(host / "scripts" / script), *map(str,args)],
                              check=True, capture_output=True, text=True).stdout

    def test_archive_parity_and_profile(self):
        r = gemini.verify_pair(self.plugin, self.gemini)
        self.assertEqual(r["status"], "PASS")
        self.assertFalse(r["host_acceptance_verified"])
        self.assertGreater(r["identical_shared_files"], 180)
        self.assertIn("scripts/consult_live_methodology.py", r["excluded_files"])
        for p in ("SKILL.md", "scripts/matrix_workspace.py", "scripts/next_step_router.py",
                  "scripts/scientific_cache.py", "scripts/matrix_migration.py", "scripts/methodology_quality.py", "references/methodology-doi-links.json", "scripts/scientific_context.py", "scripts/scientific_memory.py", "scripts/methodology_receipt.py",
                  "references/methodology-lookup-index.json"):
            self.assertEqual((self.c/p).read_bytes(), (self.g/p).read_bytes())
        self.assertEqual(verify(self.g, expected_version=read_version(ROOT))["status"], "PASS")
        self.assertEqual(verify(self.g, expected_version=read_version(ROOT))["activation_identity"], "UNKNOWN")

    def test_pinned_metadata_index_and_excluded_record(self):
        self.assertEqual(index.generate(ROOT), (ROOT/index.OUTPUT).read_bytes())
        records = json.loads((ROOT/index.OUTPUT).read_bytes())["records"]
        self.assertEqual(len(records), 700)
        self.assertEqual(sum(r["eligible"] for r in records), 699)
        first = lookup.lookup("analise tematica reflexiva", 3)
        self.assertFalse(first["source_read"])
        self.assertFalse(first["scientific_gate_approved"])
        self.assertTrue(first["channels"]["EDITORIAL"])
        self.assertFalse(lookup.lookup("SRC-0385")["channels"]["LEAD"])
        for host in (self.c,self.g):
            self.assertEqual(first, json.loads(self.run_script(host, "offline_methodology_lookup.py",
                             "analise tematica reflexiva", "--top", "3")))

    def test_cross_host_project_handoff_and_no_auto_gate(self):
        projects = self.base / "projects"
        projects.mkdir()
        self.run_script(self.c, "init_project.py", "--path", projects, "--name", "HybridFixture",
                        "--problem", "Synthetic question", "--storage-mode", "WORK_FALLBACK",
                        "--fallback-authorized-by", "Fixture researcher")
        project = next(projects.glob("ARTIGO_*"))
        before = self.run_script(self.c, "next_step_router.py", project)
        self.assertEqual(json.loads(before), json.loads(self.run_script(self.g, "next_step_router.py", project)))
        stage = self.base / "handoff-stage"
        mx.prepare(project, stage)
        self.run_script(self.g, "governance_events.py", "decision", stage / "project",
                        "--type", "METHOD", "--question", "Synthetic question", "--decision", "Proposed fixture")
        mx.commit(project, stage)
        data = mx.read_workbook(mx.workbook_path(project))
        self.assertEqual(data[mx.MGMT+"/17_Decision_Log.csv"][0][13], "PROPOSED")
        self.assertTrue(all(r[10]=="PENDING" for r in data[mx.MGMT+"/18_Human_Validation_Gates.csv"]))
        first = json.loads(self.run_script(self.c, "scientific_memory.py", project, "--query", "Synthetic question"))
        second = json.loads(self.run_script(self.g, "scientific_memory.py", project, "--query", "Synthetic question"))
        self.assertEqual(first, second)
        self.assertTrue(any(r["id"]=="DEC-0001" and r["disposition"]=="PROPOSED_NOT_APPROVED" for r in second["matches"]))
        checkpoint = self.base / "hybrid-memory-checkpoint.json"
        self.run_script(self.c, "scientific_memory.py", project, "--checkpoint-out", checkpoint)
        delta = json.loads(self.run_script(self.g, "scientific_memory.py", project, "--since", checkpoint))
        self.assertEqual(delta["delta"]["counts"], {"added":0,"changed":0,"absent":0})
        self.assertEqual(mx.verify(project)["sheets"], 21)
        self.assertFalse(list((project / mx.MGMT).glob("*.csv")))
        self.assertEqual(json.loads(self.run_script(self.c, "next_step_router.py", project)),
                         json.loads(self.run_script(self.g, "next_step_router.py", project)))

    def test_cross_host_cache_lookup(self):
        import scientific_cache as sc
        import bibliographic_connectors as bc
        import bibliographic_workflow as bw
        cache=self.base/"private-cache";cache.mkdir(mode=0o700)
        base=self.base/"cache-projects";base.mkdir()
        self.run_script(self.c,"init_project.py","--path",base,"--name","CacheFixture",
                        "--problem","Synthetic question","--storage-mode","WORK_FALLBACK",
                        "--fallback-authorized-by","Fixture researcher")
        project=next(base.glob("ARTIGO_*"))
        q="Synthetic governance"
        scope=sc.scope(project,"openalex",q,5,"DISCOVERY")
        outcome=bc.search("openalex",q,limit=5,execute=True,
                          fetcher=lambda *a:{"results":[],"meta":{"count":0}})
        export=project/"fixture-export"
        bw.export_staging(project,export,outcome,reuse_scope=scope)
        self.assertTrue(sc.register(cache,project,scope,q,export/"retrieval_receipt.json"))
        results=[json.loads(self.run_script(h,"scientific_cache.py","lookup",project,
                  "--cache-dir",cache,"--provider","openalex","--query",q,"--limit",5))
                 for h in (self.c,self.g)]
        self.assertEqual(results[0],results[1])
        self.assertEqual(results[0]["status"],"REUSED_LOCAL_EXPORT")
        self.assertFalse(results[0]["network_called"])

    def test_tampered_gemini_rejected(self):
        bad = self.base / "tampered.zip"
        with ZipFile(self.gemini) as original, ZipFile(bad, "w") as out:
            for n in original.namelist():
                out.writestr(n, original.read(n) + (b"\nchanged" if n == "SKILL.md" else b""))
        with self.assertRaisesRegex(ValueError, "HASH_MISMATCH"):
            gemini.verify_package(bad)

if __name__ == "__main__":
    unittest.main()
