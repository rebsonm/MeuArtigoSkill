"""Development-only offline evaluation using pinned public file bytes.
Field prompts have no independent relevance labels; report coverage only.
The historical 60 prompts are development data, not a blinded holdout.
"""
import csv
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from methodology_snapshot import PINNED_CORPUS
from method_routes import REQUIRED_DESIGN
from scientific_context import lookup_plan
import consult_github_methodology as reader

def fetch(ref,path,cap):
    if ref!=PINNED_CORPUS: raise ValueError("unexpected pin")
    data=(ROOT/path).read_bytes()
    if len(data)>cap: raise ValueError("cap")
    return data

def ids(query,ranker):
    return [x["canonical_id"].split(":",1)[1] for x in reader.query(query,ref=PINNED_CORPUS,fetch=fetch,ranker=ranker)["hits"]]

def main():
    fields=[]
    for route, names in REQUIRED_DESIGN.items():
        for field in names:
            plain=route.replace("_"," ").lower()+" "+field.replace("_"," ")
            refined=lookup_plan(route,field)["generic_query"]
            fields.append(dict(route=route,field=field,plain=ids(plain,"legacy"),
                              refined=ids(refined,"legacy"),progressive=ids(refined,"progressive_experimental")))
    with (ROOT/"benchmarks/rc7/method_queries.tsv").open(encoding="utf-8") as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    history=[]
    for row in rows:
        gold=set(row["targets"].split(";"))-{"-"}
        history.append(dict(query=row["query"],targets=sorted(gold),
            **{r:ids(row["query"],r) for r in ("legacy","hybrid_experimental","progressive_experimental")}))
    result={"pinned_corpus":PINNED_CORPUS,"field_coverage":{r:sum(bool(x[r]) for x in fields) for r in ("plain","refined","progressive")},
            "historical_results":{r:{"positive_hit_queries":sum(bool(set(x["targets"])&set(x[r])) for x in history),
              "negative_queries_with_hits":sum(not x["targets"] and bool(x[r]) for x in history),
              "cards_returned":sum(len(x[r]) for x in history)} for r in ("legacy","hybrid_experimental","progressive_experimental")},
            "fields":fields,"history":history,"independent_relevance_review":False}
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
