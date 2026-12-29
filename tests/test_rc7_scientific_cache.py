"""Pinned public replay + synthetic provider calls; no external requests."""
import contextlib
import csv
import io
import json
from datetime import datetime,timezone,timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import scientific_cache as sc
import consult_live_methodology as live
import methodology_receipt as mr
from methodology_snapshot import PINNED_CORPUS,CATALOG_SHA256
import bibliographic_workflow as bw
import bibliographic_connectors as bc
import init_project
import matrix_workspace as mx
import scientific_memory as mem

def public_fetch(ref,path,cap):
    if ref!=PINNED_CORPUS: raise ValueError("fixture pin")
    data=(ROOT/path).read_bytes()
    if len(data)>cap: raise ValueError("fixture cap")
    return data

QUERY="qualitative case study"
BIB="fixture scientific governance"

class Cache(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.cache=self.base/"private";self.cache.mkdir(mode=0o700)
        self.root=self.new("Fixture")
        self.calls=0

    def new(self,name):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(init_project.main(["--path",str(self.base),"--name",name,
                "--problem","Fixture problem","--storage-mode","WORK_FALLBACK","--fallback-authorized-by","Fixture researcher"]),0)
        return next(self.base.glob(f"ARTIGO_{name}_*"))

    def public(self,fetch=public_fetch,**kwargs):
        return live.query(QUERY,ref=PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch,cache_dir=self.cache,**kwargs)

    def provider(self,provider,q,*,limit,execute,**kw):
        def fake(url,headers):
            self.calls+=1
            return {"meta":{"count":1},"results":[{"id":"https://openalex.org/W123","display_name":"Synthetic governance",
               "doi":"https://doi.org/10.1234/example","publication_year":2025,"authorships":[]}]}
        return bc.search(provider,q,limit=limit,execute=execute,fetcher=fake)

    def cli(self,root=None,query=BIB,extra=(),enabled=True):
        root=root or self.root
        argv=["search","--provider","openalex","--query",query,"--limit","5","--project",str(root),
              "--out-dir",str(root/"fixture-exports"),"--cache-dir",str(self.cache),*extra]
        if enabled: argv.append("--allow-network")
        out=io.StringIO()
        with patch.object(bw,"search",side_effect=self.provider),contextlib.redirect_stdout(out):
            status=bw.run(argv)
        return status,json.loads(out.getvalue())

    def test_native_history_exact_and_related_never_reuses(self):
        stage=self.base/"history-stage"; mx.prepare(self.root,stage); work=stage/"project"
        rel=mx.MGMT+"/02_Search_Log.csv"
        trace_rel=mx.MGMT+"/13_Traceability_Log.csv"
        query="private fixture governance"
        with (work/rel).open("a",encoding="utf-8",newline="") as out:
            writer=csv.DictWriter(out,fieldnames=mx.schema()[rel])
            writer.writerow({"Search_ID":"S-0001","Literal_query":query,"Database_or_source":"Native Web A","Filters":"2019-2026","Status":"COMPLETE","Notes":"private fixture note"})
            writer.writerow({"Search_ID":"S-0002","Literal_query":query,"Database_or_source":"Native Web B","Filters":"2026","Status":"COMPLETE"})
            writer.writerow({"Search_ID":"S-0003","Literal_query":query+" new","Database_or_source":"Native Web A","Filters":"2019-2026","Status":"COMPLETE"})
        with (work/trace_rel).open("a",encoding="utf-8",newline="") as out:
            writer=csv.DictWriter(out,fieldnames=mx.schema()[trace_rel])
            writer.writerow({"Trace_ID":"TRACE-9999","Related_Search_IDs":"S-0001 | S-0002"})
        mx.commit(self.root,stage)
        before=mx.inventory(self.root)
        h=sc.history(self.root,query,provider="Native Web A",filters="2019-2026",limit=3)
        self.assertEqual([a["search_id"] for a in h["matches"]],["S-0001","S-0002","S-0003"])
        self.assertEqual(h["matches"][0]["trace_ids"],["TRACE-9999"])
        self.assertTrue(h["matches"][0]["provider_match"])
        self.assertTrue(h["matches"][0]["filters_match"])
        self.assertFalse(h["matches"][1]["provider_match"])
        self.assertEqual(h["matches"][2]["match"],"LEXICAL_ONLY")
        self.assertFalse(h["cache_hit"])
        self.assertFalse(h["automatic_search_suppression"])
        self.assertFalse(h["network_called"])
        self.assertNotIn(query,json.dumps(h))
        self.assertNotIn("private fixture note",json.dumps(h))
        self.assertEqual(mx.inventory(self.root),before)
        for intent in ("UPDATE","REPLICATION","COUNTER_EVIDENCE"):
            self.assertTrue(sc.history(self.root,query,intent=intent)["fresh_search_required"])
        self.assertTrue(sc.history(self.root,query,limit=1)["truncated"])
        self.assertEqual(sc.history(self.root,"nonmatching xyz")["status"],"NO_MATCH_NOT_PROOF_OF_ABSENCE")
        with self.assertRaises(ValueError): sc.history(self.root,query,limit=21)
        # Duplicate active authority cannot be ignored.
        (self.root/rel).write_text("duplicate",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"DUPLICATE_ACTIVE_REGISTER_AUTHORITY"):
            sc.history(self.root,query)

    def test_pinned_replay_and_compact_no_upstream(self):
        first=self.public()
        self.assertGreater(first["transport_cache"]["upstream_fetch_calls"],0)
        def unexpected(*a): raise AssertionError("No upstream fetch allowed")
        second=self.public(fetch=unexpected)
        self.assertEqual(second["transport_cache"]["upstream_fetch_calls"],0)
        self.assertEqual(first["methodology"],second["methodology"])
        self.assertEqual(first["bibliographic_leads"],second["bibliographic_leads"])
        self.assertGreater(second["transport_cache"]["cache_hits"],0)
        receipt=mr.build(QUERY,"DESIGN_CHANGE",second)
        self.assertTrue(mr.validate(receipt))
        self.assertFalse(receipt["claims_full_text_read"])
        compact=self.public(fetch=unexpected,compact=True)
        self.assertLess(len(json.dumps(compact)),len(json.dumps(second)))
        self.assertTrue(mr.validate(mr.build(QUERY,"DESIGN_CHANGE",compact)))
        self.assertEqual(compact["methodology"]["returned_context_chars"],0)

    def test_corrupt_cache_blocked_and_unpinned_no_hit(self):
        self.public()
        path=next(self.cache.glob("public-*-"+CATALOG_SHA256["knowledge/methodology/catalog.json"]+".cache"))
        path.write_bytes(b"tampered")
        result=self.public()
        self.assertEqual(result["methodology"]["card_status"],"UNAVAILABLE_OR_BLOCKED")
        wrapper=sc.PinnedBytes(self.cache)
        n=[]
        f=wrapper.wrap(lambda *args:n.append(args) or b"fixture")
        f("a"*40,"knowledge/methodology/catalog.json",100)
        f("a"*40,"knowledge/methodology/catalog.json",100)
        self.assertEqual(len(n),2)

    def test_actual_cli_exact_reuse_zero_provider_calls_and_no_duplicate_export(self):
        status,first=self.cli()
        self.assertEqual(status,0);self.assertTrue(first["cache_recorded"])
        self.assertEqual(self.calls,1)
        original=mx.inventory(self.root)
        status,second=self.cli(enabled=False)
        self.assertEqual(status,0);self.assertEqual(second["status"],"REUSED_LOCAL_EXPORT")
        self.assertFalse(second["network_called"]);self.assertEqual(self.calls,1)
        self.assertEqual(mx.inventory(self.root),original)
        self.assertFalse(second["new_search_event"])
        self.assertEqual(second["original_receipt"],first["receipt"])
        self.assertNotIn("rows",second)

    def test_changed_scope_and_fresh_intents(self):
        self.cli()
        _,new=self.cli(query=BIB+" updated")
        self.assertEqual(new["cache_preflight"]["status"],"MISS")
        for intent in ("UPDATE","REPLICATION","COUNTER_EVIDENCE"):
            _,r=self.cli(extra=["--intent",intent])
            self.assertEqual(r["cache_preflight"]["status"],"FRESH_SEARCH_REQUIRED")
            self.assertFalse(r["cache_recorded"])
        _,r=self.cli(extra=["--force-refresh"])
        self.assertEqual(r["cache_preflight"]["status"],"FORCED_REFRESH")
        self.assertEqual(self.calls,6)

    def test_expiry_protocol_and_project_isolation(self):
        _,r=self.cli()
        s=sc.scope(self.root,"openalex",BIB,5,"DISCOVERY")
        date=json.loads(Path(r["receipt"]).read_bytes())["executed_at"]
        when=datetime.fromisoformat(date)
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB,now=when+timedelta(hours=25))["reason"],"EXPIRED_OR_FUTURE_TIMESTAMP")
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB,now=when-timedelta(seconds=1))["reason"],"EXPIRED_OR_FUTURE_TIMESTAMP")
        other=self.new("Isolated")
        s2=sc.scope(other,"openalex",BIB,5,"DISCOVERY")
        self.assertEqual(sc.lookup(self.cache,other,s2,BIB)["status"],"MISS")
        p=self.root/mx.MGMT/"PROTOCOLO.md";p.write_text(p.read_text()+"\nChanged protocol")
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB)["reason"],"SCOPE_CHANGED")
        _,new=self.cli();self.assertTrue(new["cache_recorded"])
        self.assertEqual(self.calls,2)

    def test_changed_export_and_partial_never_reused(self):
        _,r=self.cli()
        receipt=Path(r["receipt"])
        export=receipt.parent/"openalex_metadata.csv"
        export.write_text("tampered")
        s=sc.scope(self.root,"openalex",BIB,5,"DISCOVERY")
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB)["reason"],"STALE_OR_INVALID_LOCAL_PROOF")
        _,r=self.cli()
        self.assertEqual(self.calls,2)
        outcome=bc.SearchOutcome("openalex",BIB,status="PARTIAL",executed_at=datetime.now(timezone.utc).isoformat())
        dest=self.root/"partial";bw.export_staging(self.root,dest,outcome,reuse_scope=s)
        self.assertFalse(sc.register(self.cache,self.root,s,BIB,dest/"retrieval_receipt.json"))

    def test_empty_complete_expires_sooner(self):
        s=sc.scope(self.root,"openalex",BIB,5,"DISCOVERY")
        outcome=bc.search("openalex",BIB,limit=5,execute=True,fetcher=lambda *a:{"results":[],"meta":{"count":0}})
        dest=self.root/"empty";bw.export_staging(self.root,dest,outcome,reuse_scope=s)
        self.assertTrue(sc.register(self.cache,self.root,s,BIB,dest/"retrieval_receipt.json"))
        now=datetime.fromisoformat(outcome.executed_at)
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB,now=now+timedelta(minutes=10))["status"],"REUSED_LOCAL_EXPORT")
        self.assertEqual(sc.lookup(self.cache,self.root,s,BIB,now=now+timedelta(minutes=61))["status"],"MISS")

    def test_committed_api_ids_and_cross_stage_reuse(self):
        stage=self.base/"stage";mx.prepare(self.root,stage)
        work=stage/"project"
        status,r=self.cli(root=work,extra=["--commit-local"])
        self.assertEqual(status,0)
        self.assertTrue(r["cache_recorded"])
        self.assertTrue(r["project_registry_updated"])
        mx.commit(self.root,stage)
        view=mem.view(self.root,query=BIB,limit=30)
        self.assertTrue(any(m["id"]=="SEARCH-API-000001" for m in view["matches"]))
        self.assertTrue(any(m["id"]=="TRACE-API-000001" or m["id"]=="SEARCH-API-000001" for m in view["matches"]))
        status,second=self.cli(extra=["--commit-local"],enabled=False)
        self.assertEqual(status,0)
        self.assertEqual(second["status"],"REUSED_LOCAL_EXPORT")
        self.assertEqual(second["existing_registration"]["Search_ID"],"SEARCH-API-000001")
        self.assertEqual(self.calls,1)
        self.assertFalse(second["project_registry_updated"])

    def test_local_trace_artifact_reuse_and_invalidation(self):
        import trace_execution as te
        stage=self.base/"trace-stage";mx.prepare(self.root,stage)
        work=stage/"project"
        paths=[f"{mx.MGMT}/{name}" for name in ("METHOD_PROFILE.json","PROTOCOLO.md","PROJECT_CONFIG.json","05_Evidence_Matrix.csv")]
        output=f"{mx.MGMT}/SOURCE_VERIFICATION.json"
        with contextlib.redirect_stdout(io.StringIO()):
            code=te.main(["run","--action","SOURCE_CHECK","--summary","Local fixture verification",
                          "--script","verify_sources.py","--output",output,
                          *[arg for path in paths for arg in ("--input",path)],str(work),"--","--offline"])
        self.assertEqual(code,0)
        row=te.trace_rows(work)[-1]
        tid=row["Trace_ID"]
        receipt=json.loads((work/mx.MGMT/"TRACE_RECEIPTS"/(tid+".json")).read_text())
        digest=receipt["arguments_sha256"]
        # Input CSV is a projection, so this proof is intentionally stage-local.
        self.assertFalse(sc.trace_reuse(work,tid,digest)["scientific_validation"])
        (work/output).write_text("changed")
        with self.assertRaises(ValueError):sc.trace_reuse(work,tid,digest)

    def test_retained_artifact_digest_not_reading_and_private_dir(self):
        p=self.root/"fixture.pdf";p.write_bytes(b"synthetic bytes, not PDF text")
        proof=sc.artifact(p,sc.digest(p.read_bytes()))
        self.assertFalse(proof["source_reading_verified"])
        p.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError,"CHANGED"):sc.artifact(p,proof["sha256"])
        with self.assertRaises(ValueError):sc.private_dir(self.root,self.root)
        self.assertEqual(sc.CONNECTOR_CONTRACT_SHA256,sc.digest((ROOT/"scripts/bibliographic_connectors.py").read_bytes()))

if __name__=="__main__": unittest.main()
