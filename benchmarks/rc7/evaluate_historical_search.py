"""Read-only benchmark on an explicitly selected local canonical project.

Reports aggregate local ledger retrieval/projection sizes only. No queries,
source prose, record identifiers, paths, network or model telemetry.
"""
import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
import matrix_workspace as mx
import scientific_memory as mem
import scientific_cache as sc


def compact(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"))


def measure(project):
    project=Path(project).resolve()
    before=mx.inventory(project)
    data,*_=mem.load(project)
    rel=f"{mx.MGMT}/02_Search_Log.csv"
    ledger=[dict(zip(mx.schema()[rel],v)) for v in data[rel] if any(v)]
    if not ledger:
        raise ValueError("NO_HISTORY_TO_BENCHMARK")
    queries=[r for r in ledger if r["Literal_query"].strip() and len(r["Literal_query"])<=800]
    if not queries:
        raise ValueError("NO_ELIGIBLE_QUERY")
    baseline=compact(ledger)
    byte_sizes=[];char_sizes=[];retrieved=top1=exact=updates=hits=0
    for original in queries:
        h=sc.history(project,original["Literal_query"],
                     provider=original["Database_or_source"],filters=original["Filters"],limit=5)
        ids=[r["search_id"] for r in h["matches"]]
        matching={r["search_id"] for r in h["matches"]
                  if r["match"]=="EXACT_LITERAL" and r["provider_match"] and r["filters_match"]}
        retrieved+=original["Search_ID"] in ids
        top1+=bool(ids and ids[0]==original["Search_ID"])
        exact+=original["Search_ID"] in matching
        hits+=h["cache_hit"]
        output=compact({"preflight":h,"original_records":[r for r in ledger if r["Search_ID"] in matching]})
        byte_sizes.append(len(output.encode()))
        char_sizes.append(len(output))
        updates+=sc.history(project,original["Literal_query"],intent="UPDATE")["fresh_search_required"]
    if mx.inventory(project)!=before:
        raise ValueError("PROJECT_CHANGED_DURING_BENCHMARK")
    return {"scope":"RECORDED_LITERAL_QUERY_REPLAY_LOCAL_CONTEXT_PROXY_NOT_MODEL_TELEMETRY",
            "eligible_queries":len(queries),"ledger_rows":len(ledger),
            "retrieved":retrieved,"top1":top1,"exact_recorded_scope":exact,
            "fresh_update_required":updates,"verified_cache_hits":hits,
            "baseline_bytes_per_query":len(baseline.encode()),
            "mean_preflight_plus_exact_original_bytes":round(statistics.mean(byte_sizes),2),
            "byte_reduction_percent":round(100*(1-statistics.mean(byte_sizes)/len(baseline.encode())),2),
            "character_reduction_percent":round(100*(1-statistics.mean(char_sizes)/len(baseline)),2),
            "network_called":False,"model_tokens_measured":False,
            "canonical_state_modified":False,"scientific_quality_validated":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("project",type=Path)
    print(json.dumps(measure(p.parse_args().project),indent=2))
