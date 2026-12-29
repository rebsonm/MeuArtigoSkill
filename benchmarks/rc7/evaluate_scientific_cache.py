"""Reproduce measured fixture calls and projection bytes; no network/LLM use."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
import consult_live_methodology as live
from methodology_snapshot import PINNED_CORPUS
import bibliographic_connectors as bc
import bibliographic_workflow as bw
import init_project

def size(x): return len(json.dumps(x,ensure_ascii=False,separators=(",",":")).encode())

def measure():
    counts={"baseline":0,"candidate":0}
    topics=["qualitative case study","thematic analysis","repair a leaking kitchen faucet"]*10
    full=compact=0; equal=0
    def fetch_for(label):
        def fetch(ref,path,cap):
            assert ref==PINNED_CORPUS
            counts[label]+=1
            raw=(ROOT/path).read_bytes()
            if len(raw)>cap: raise ValueError("cap")
            return raw
        return fetch
    with tempfile.TemporaryDirectory() as name:
        base=Path(name);cache=base/"private";cache.mkdir(mode=0o700)
        for q in topics:
            f=fetch_for("baseline")
            b=live.query(q,ref=PINNED_CORPUS,card_fetch=f,pdf_fetch=f,registry_fetch=f)
            f=fetch_for("candidate")
            r=live.query(q,ref=PINNED_CORPUS,card_fetch=f,pdf_fetch=f,registry_fetch=f,cache_dir=cache)
            if b=={k:v for k,v in r.items() if k!="transport_cache"}: equal+=1
            # Optional metadata-only projection of same selected originals.
            # No new fetch allowed after the cached query.
            def nofetch(*a): raise AssertionError("warm lookup unexpectedly contacted fixture")
            c=live.query(q,ref=PINNED_CORPUS,card_fetch=nofetch,pdf_fetch=nofetch,registry_fetch=nofetch,
                         cache_dir=cache,compact=True)
            full+=size(r);compact+=size(c)
        with contextlib.redirect_stdout(io.StringIO()):
            init_project.main(["--path",str(base),"--name","Benchmark","--problem","Synthetic",
              "--storage-mode","WORK_FALLBACK","--fallback-authorized-by","Fixture"])
        root=next(base.glob("ARTIGO_*"))
        bcounts={"baseline":0,"candidate":0}
        def fake(label):
            def search(provider,query,*,limit,execute,**kw):
                def fetch(*a):
                    bcounts[label]+=1
                    return {"meta":{"count":1},"results":[{"id":"https://openalex.org/W123","display_name":"Fixture paper",
                        "doi":"https://doi.org/10.1234/fixture","publication_year":2025,"authorships":[]}]}
                return bc.search(provider,query,limit=limit,execute=execute,fetcher=fetch)
            return search
        # Predetermined repeated discovery workload + always-fresh update.
        workload=[("synthetic governance","DISCOVERY")]*10+[("synthetic governance","UPDATE")]
        hits=0
        for label in ("baseline","candidate"):
            for query,intent in workload:
                argv=["search","--provider","openalex","--query",query,"--limit","5","--intent",intent,
                    "--project",str(root),"--out-dir",str(root/label),"--allow-network"]
                if label=="candidate":argv+=["--cache-dir",str(cache)]
                out=io.StringIO()
                with contextlib.redirect_stdout(out),patch.object(bw,"search",side_effect=fake(label)):
                    assert bw.run(argv)==0
                if json.loads(out.getvalue())["status"]=="REUSED_LOCAL_EXPORT":hits+=1
        return {"scope":"PURPOSIVE_REPEATED_LOCAL_FIXTURE_WORKLOAD_NOT_PRODUCTION_TELEMETRY",
                "methodology_requests":counts,"methodology_queries":len(topics),"identical_methodology_results":equal,
                "bibliographic_provider_fixture_calls":bcounts,"bibliographic_requests":len(workload),
                "bibliographic_reused_exports":hits,"full_json_bytes":full,"compact_metadata_json_bytes":compact,
                "network_requests_measured":False,"model_tokens_measured":False,"scientific_quality_validated":False}

if __name__=="__main__": print(json.dumps(measure(),indent=2))
