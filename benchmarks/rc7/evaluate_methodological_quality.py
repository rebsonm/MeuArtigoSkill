"""Pinned replay + fresh developer-authored queries; not blind appraisal."""
import csv,json,sys,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
from consult_github_methodology import _catalog,_relevance
from methodology_quality import fallback
from consult_live_methodology import query
from methodology_receipt import build,validate
from replay_method_consultation import fetch
from methodology_snapshot import PINNED_CORPUS
HOLDOUT=[
 ("How can meaning and code saturation differ in interviews?",["hennink-kaiser-2022-saturation-review"]),
 ("Parallel trends assumption in difference-in-differences estimation",["roth-etal-2023-did-identification"]),
 ("Inputs and outputs for computational reproducibility audit",["reproducible-computational-workflow"]),
 ("Adequação na reutilização de bases públicas",["reusing-public-datasets"]),
 ("Compartilhamento e confidencialidade em pesquisa com seres humanos",["open-human-research-privacy"]),
 ("Prestígio e referenciamento responsável",["responsible-referencing-practice"]),
 ("Robustez de software versus validade científica",["research-software-robustness"]),
 ("Reflexividade tecnológica com chatbots",["ibrahim-voyer-2025-technological-reflexivity","ibrahim-voyer-2025-llm-reflexivity"]),
 ("Winter flowers for a garden",[]),("software for restaurant menu",[]),
 ("prestige of a celebrity",[]),("meaning of a song",[]),
]
def run():
    docs=_catalog((ROOT/"knowledge/methodology/catalog.json").read_bytes())
    rows=list(csv.DictReader(Path(__file__).with_name("method_queries.tsv").open(),delimiter="\t"))
    values=[(r["query"],[] if r["targets"]=="-" else r["targets"].split(";")) for r in rows]
    def rank(q):
        b=[d for d in sorted(docs,key=lambda d:(-_relevance(q,d),d["path"])) if _relevance(q,d)>0][:5]
        return [[Path(d["path"]).stem for d in x] for x in (b,b or fallback(q,docs))]
    def results(items):
        out=[]
        for q,t in items:
            b,c=rank(q);out.append({"query":q,"targets":t,"legacy":b,"guarded":c})
        return out
    frozen=results(values);fresh=results(HOLDOUT)
    def metrics(rs,k):
        positive=[r for r in rs if r["targets"]]
        return {"precision":statistics.mean(len(set(r[k])&set(r["targets"]))/len(r[k]) if r[k] else 0 for r in positive),
                "recall":statistics.mean(len(set(r[k])&set(r["targets"]))/len(r["targets"]) for r in positive),
                "negative_false_matches":sum(bool(r[k]) for r in rs if not r["targets"]),
                "positive_with_target":sum(bool(set(r[k])&set(r["targets"])) for r in positive)}
    gap_ids=[13,21,41,42,43,45,47,49,51,58]
    full=[]
    for i in gap_ids:
        q,t=values[i-1]
        r=query(q,ref=PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch)
        hits=[Path(h["path"]).stem for h in r["methodology"]["card_hits"]]
        full.append({"id":i,"query":q,"targets":t,"editorial":hits,"target_recovered":bool(set(hits)&set(t)),
                     "receipt_valid":validate(build(q,"DESIGN_CHANGE",r)),"requests":r["transport"]["requests"]})
    return {"scope":"DEVELOPER_ANNOTATED_PINNED_PUBLIC_FIXTURES_NOT_INDEPENDENT_SCIENTIFIC_VALIDATION",
            "legacy_nonempty_unchanged":all(r["legacy"]==r["guarded"] for r in frozen if r["legacy"]),
            "frozen_metrics":{k:metrics(frozen,k) for k in ("legacy","guarded")},
            "fresh_metrics":{k:metrics(fresh,k) for k in ("legacy","guarded")},
            "gap_replay":full,"fresh_cases":fresh,"frozen_cases":frozen}
if __name__=="__main__": print(json.dumps(run(),ensure_ascii=False,indent=2))
