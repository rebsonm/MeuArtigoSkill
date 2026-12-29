"""Synthetic graph scale and directional impact exercise.
No real projects, raw text output, host token telemetry, or science validation.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path
import sys
import tempfile
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from init_project import TABLES
from method_routes import MGMT,new_profile
from scientific_context import REGISTERS,graph,compare_context

def write(root,file,records):
    path=root/MGMT/file
    with path.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=TABLES[MGMT+"/"+file])
        writer.writeheader(); writer.writerows(records)

def exercise(size):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); m=root/MGMT; m.mkdir()
        for file in (*REGISTERS,"04_FullText_Tracker.csv"): write(root,file,[])
        (m/"METHOD_PROFILE.json").write_text(json.dumps(new_profile("QUALITATIVE")))
        write(root,"03_Screening.csv",[{"Record_ID":f"REC-{i:04}"} for i in range(1,size+1)])
        write(root,"04_FullText_Tracker.csv",[{"Record_ID":f"REC-{i:04}","Evidence_matrix_id":f"EVID-{i:04}"} for i in range(1,size+1)])
        matrix=[{"Evidence_ID":f"EVID-{i:04}","Definition_or_claim":"Synthetic evidence sentence for indexing rehearsal.",
                 "Limitations":"Synthetic limitation, no scientific validation."} for i in range(1,size+1)]
        write(root,"05_Evidence_Matrix.csv",matrix)
        write(root,"09_Claims_Ledger.csv",[{"Claim_ID":f"CLAIM-{i:04}","Evidence_IDs":f"EVID-{i:04}",
                "Counter_Evidence_IDs":f"EVID-{(i%size)+1:04}","Claim_type":"L"} for i in range(1,size+1)])
        write(root,"17_Decision_Log.csv",[{"DEC_ID":"DEC-0001","Evidence_IDs":f"EVID-{size:04}"}])
        write(root,"18_Human_Validation_Gates.csv",[{"GATE_ID":"GATE-0001","DEC_IDs":"DEC-0001"}])
        write(root,"19_Snapshots.csv",[{"SNAP_ID":"SNAP-0001","Gate_ID":"GATE-0001"}])
        before={p.name:p.read_bytes() for p in m.iterdir()}
        start=time.perf_counter(); result=graph(root,anchor=f"REC-{size:04}",direction="impact",depth=6)
        elapsed=(time.perf_counter()-start)*1000
        unchanged=before=={p.name:p.read_bytes() for p in m.iterdir()}
        ids={n["id"] for n in result["nodes"]}
        expected={f"REC-{size:04}",f"FULLTEXT:REC-{size:04}",f"EVID-{size:04}",f"CLAIM-{size:04}",
                  f"CLAIM-{size-1:04}","DEC-0001","GATE-0001","SNAP-0001"}
        assert expected<=ids
        matrix[-1]["Limitations"]="Synthetic changed limitation."
        write(root,"05_Evidence_Matrix.csv",matrix)
        after=graph(root,anchor=f"REC-{size:04}",direction="impact",depth=6)
        delta=compare_context(result,after)
        assert f"EVID-{size:04}" in delta["changed_node_digests"]
        return {"records":size,"canonical_register_bytes":sum(map(len,before.values())),
                "bounded_projection_bytes":len(json.dumps({k:v for k,v in result.items() if k!="local_project_binding"},separators=(",",":")).encode()),
                "nodes_returned":len(ids),"known_related_nodes_expected":len(expected),
                "known_related_nodes_recovered":len(expected&ids),"unrelated_nodes_returned":len(ids-expected),
                "build_and_query_ms":round(elapsed,3),"read_only_verified":unchanged,
                "changed_evidence_detected":True,"semantic_support_verified":False}
if __name__=="__main__":
    print(json.dumps({"synthetic_only":True,"runs":[exercise(n) for n in (100,1000,5000)],
                      "token_savings_measured":False,"independent_relevance_review":False},indent=2))
