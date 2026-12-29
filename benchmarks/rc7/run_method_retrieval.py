"""Reproducible local editorial metadata benchmark. Developer labels, NOT blind review."""
import csv, json, math, sys, time, hashlib, statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from consult_github_methodology import _relevance, _catalog
from methodology_rank import rank

def run():
    catalog=ROOT/'knowledge/methodology/catalog.json'
    data=catalog.read_bytes()
    docs=_catalog(data)
    queries=Path(__file__).with_name('method_queries.tsv')
    rows=list(csv.DictReader(queries.open(encoding='utf-8'),delimiter='\t'))
    assert len(rows)==60 and len({r['family'] for r in rows})==6
    ids={Path(d['path']).stem for d in docs}
    results=[]
    for i,row in enumerate(rows,1):
        targets=[] if row['targets']=='-' else row['targets'].split(';')
        assert set(targets)<=ids,(i,set(targets)-ids)
        q=row['query']; results_row=dict(row,id=i,targets=targets)
        for name,fn in (
            ('baseline',lambda:[d for d in sorted(docs,key=lambda d:(-_relevance(q,d),d['path'])) if _relevance(q,d)>0][:5]),
            ('hybrid',lambda:rank(q,docs,_relevance,top=5))):
            start=time.perf_counter()
            hits=[Path(d['path']).stem for d in fn()]
            ms=(time.perf_counter()-start)*1000
            gain={t:2 if j==0 else 1 for j,t in enumerate(targets)}
            dcg=sum((2**gain.get(h,0)-1)/math.log2(j+2) for j,h in enumerate(hits))
            ideal=sum((2**g-1)/math.log2(j+2) for j,g in enumerate(sorted(gain.values(),reverse=True)[:5]))
            results_row[name]=dict(hits=hits,recall=len(set(hits)&set(targets))/len(targets) if targets else None,ndcg=dcg/ideal if ideal else None,precision=len(set(hits)&set(targets))/len(hits) if hits and targets else (0 if targets else None),false_match=bool(hits) if not targets else None,ms=ms)
        results.append(results_row)
    def aggregate(rs,name):
        p=[r[name] for r in rs if r['targets']]
        n=[r[name] for r in rs if not r['targets']]
        return dict(recall_at_5=statistics.mean(x['recall'] for x in p),ndcg_at_5=statistics.mean(x['ndcg'] for x in p),precision_at_5=statistics.mean(x['precision'] for x in p),negative_false_matches=sum(x['false_match'] for x in n),negative_count=len(n),median_ms=statistics.median(r[name]['ms'] for r in rs))
    agg={name:aggregate(results,name) for name in ('baseline','hybrid')}
    # Gate is deliberately conservative. No promotion based on developer labels alone.
    b,h=agg['baseline'],agg['hybrid']
    meets=(h['recall_at_5']-b['recall_at_5']>=.10 or h['ndcg_at_5']-b['ndcg_at_5']>=.05) and h['precision_at_5']>=b['precision_at_5'] and h['negative_false_matches']<=b['negative_false_matches']
    return dict(scope='LOCAL_EDITORIAL_METADATA_DEVELOPER_ANNOTATED_NOT_INDEPENDENT_NOT_SCIENTIFIC_SUPPORT',catalog_sha256=hashlib.sha256(data).hexdigest(),queries_sha256=hashlib.sha256(queries.read_bytes()).hexdigest(),query_count=len(rows),metrics=agg,by_family={f:{k:aggregate([r for r in results if r['family']==f],k) for k in agg} for f in sorted({r['family'] for r in results})},meets_proposed_gate=meets,default_promotion=False,rows=results)

if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
