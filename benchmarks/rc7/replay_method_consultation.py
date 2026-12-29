"""Pinned actual local public bytes; no live host/network claim."""
import csv, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from consult_live_methodology import query
from methodology_snapshot import PINNED_CORPUS
from methodology_receipt import build,validate,TRIGGERS
def fetch(ref,path,limit):
    assert ref==PINNED_CORPUS
    target=ROOT/path
    if not target.is_file() or target.is_symlink() or not target.resolve().is_relative_to(ROOT): raise ValueError("invalid path")
    if target.stat().st_size>limit:raise ValueError("over budget")
    return target.read_bytes()
def run():
    records=[]
    with Path(__file__).with_name("method_queries.tsv").open(encoding="utf-8") as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    triggers=sorted(TRIGGERS)
    for i,r in enumerate(rows):
        result=query(r['query'],ref=PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch,ranker="legacy")
        receipt=build(r['query'],triggers[i%len(triggers)],result)
        records.append(dict(id=i+1,family=r['family'],negative=r['targets']=='-',valid_receipt=validate(receipt),status=result['status'],channels=receipt['channels'],hits=receipt['hits'],transport=result['transport'],trigger=receipt['trigger']))
    return dict(scope="PINNED_PUBLIC_CORPUS_LOCAL_FILES_NOT_HOST_NOT_SCIENTIFIC_VALIDATION",commit=PINNED_CORPUS,attempts=len(records),valid_receipts=sum(r['valid_receipt'] for r in records),rows=records)
if __name__=="__main__": print(json.dumps(run(),ensure_ascii=False,indent=2))
