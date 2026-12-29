"""Structural audit of all public artifacts; stratified developer sample, not independent review."""
from pathlib import Path
import json, sys, hashlib, random, collections
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build_methodology_manifest import generate
import fitz

def run():
    rows,catalogs=generate()
    rng=random.Random(20261228)
    groups=collections.defaultdict(list)
    for r in rows: groups[(r['kind'],r['disposition'])].append(r)
    sample=[]
    for (kind,disposition), group in sorted(groups.items()):
        for r in rng.sample(sorted(group,key=lambda x:x['id']),min(4,len(group))):
            p=ROOT/r['path']
            result=dict(id=r['id'],kind=kind,disposition=disposition,sha256=r['sha256'],rights_metadata=r['rights'],independent_review="NOT_RUN")
            if kind=="PDF":
                with fitz.open(p) as doc:
                    result.update(page_count=len(doc),first_page_text_available=bool(doc[0].get_text("text").strip()),full_text_read=False)
            else:
                text=p.read_text(encoding='utf-8');lower=text.casefold()
                result.update(nonblank=bool(text.strip()),contains_limit_marker=any(w in lower for w in ('limit','limita','restri','warning','cautela')),contains_provenance_marker=any(w in lower for w in ('source','fonte','doi','bibliogr','provenance')),contains_evidence_boundary=any(w in lower for w in ('[i]','[p]','[l]','evidence grade','grau de evidência')),scientific_review="STRUCTURAL_ONLY")
            sample.append(result)
    pdfs=[]
    for r in rows:
        if r['kind']=='PDF':
            with fitz.open(ROOT/r['path']) as doc:
                pdfs.append(dict(id=r['id'],pages=len(doc),encrypted=doc.needs_pass,first_page_text_available=bool(doc[0].get_text("text").strip()),sha256=r['sha256'],full_text_read=False))
    return dict(scope="LOCAL_METADATA_DIGEST_AND_STRUCTURAL_AUDIT_NOT_INDEPENDENT_SCIENCE_OR_LEGAL_REVIEW",total=len(rows),catalogs=catalogs,counts={kind:sum(r['kind']==kind for r in rows) for kind in ("EDITORIAL","LEAD","PDF")},dispositions=dict(collections.Counter(r['disposition'] for r in rows)),hash_matches=len(rows),all_pdfs=pdfs,sampling_seed=20261228,sample=sample,independent_reviews=0)
if __name__=='__main__': print(json.dumps(run(),ensure_ascii=False,indent=2))
