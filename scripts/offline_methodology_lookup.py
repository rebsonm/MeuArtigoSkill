"""Shared metadata-only shortlist; no network, document reading or evidence claim."""
import argparse
import hashlib
import json
from pathlib import Path
from methodology_rank import rank, tokens, expand
from methodology_snapshot import PINNED_CORPUS, CATALOG_SHA256
from methodology_receipt import source_pins

ROOT = Path(__file__).resolve().parents[1]
INDEX_SHA256 = "7a73c463c76d719ed4a16a665754d205e7793c218c417209e362dd945ea01611"

DOI_INDEX_SHA256 = "e17d6432b479a68a9ca262fa9ac0dc1e4de7c92886c8652caccb051f58e6579d"

def verified_index(root=ROOT):
    raw = (root / "references/methodology-lookup-index.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != INDEX_SHA256:
        raise ValueError("INDEX_METADATA_DIGEST_MISMATCH")
    index = json.loads(raw)
    if index["commit"] != PINNED_CORPUS or index["catalog_sha256"] != CATALOG_SHA256:
        raise ValueError("INDEX_CORPUS_PIN_MISMATCH")
    pins = source_pins()
    rows = index["records"]
    if len(rows) != len(pins) or {d["path"] for d in rows} != set(pins):
        raise ValueError("INDEX_COVERAGE_MISMATCH")
    for d in rows:
        pin = pins[d["path"]]
        if (d["kind"], d["sha256"], d["eligible"]) != (pin[1], pin[2], pin[3]):
            raise ValueError("INDEX_RECORD_PIN_MISMATCH")
    return rows

def lookup(question, top=5, root=ROOT):
    rows=verified_index(root)
    from methodology_quality import fallback, lead_limitation
    def score(q, d):
        terms = expand(q)
        return 3 * len(terms & tokens(d["title"])) + len(terms & tokens(" ".join(d.get("keywords", [])) + " " + d.get("topic", "")))
    channels={kind: rank(question, [d for d in rows if d["kind"] == kind and d["eligible"]], score, top=top) for kind in ("EDITORIAL", "LEAD", "PDF")}
    # Keep existing shortlist; separately display guarded concept candidates.
    candidates=fallback(question,[d for d in rows if d["kind"]=="EDITORIAL" and d["eligible"]],top=min(2,top))
    for d in channels["LEAD"]: d["mandatory_limitation"]=lead_limitation(d["source_id"])
    return {"status": "METADATA_SHORTLIST_ONLY", "commit": PINNED_CORPUS,
            "query_sha256": hashlib.sha256(question.encode()).hexdigest(),
            "source_read": False, "scientific_gate_approved": False,
            "channels": channels,"guarded_editorial_candidates":candidates}

def related_metadata(hits, root=ROOT):
    """Exact DOI only; linked metadata never implies reading or same version."""
    import re
    rows=verified_index(root)
    def doi(value):
        if not isinstance(value,str): return None
        value=value.strip().lower().removeprefix("https://doi.org/").removeprefix("http://doi.org/")
        return value if re.fullmatch(r"10\.\d{4,9}/\S+",value) else None
    raw=(root/"references/methodology-doi-links.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DOI_INDEX_SHA256:
        raise ValueError("DOI_METADATA_DIGEST_MISMATCH")
    indexed=json.loads(raw)
    if indexed["commit"]!=PINNED_CORPUS: raise ValueError("DOI_PIN_MISMATCH")
    dois=indexed["paths"]
    by_path={d["path"]:d for d in rows if d["eligible"]}
    links=[]
    for h in hits:
        original=by_path.get(h.get("path"))
        if not original: continue
        key=doi(dois.get(original["path"]))
        if not key: continue
        for d in rows:
            if d["eligible"] and d["kind"]!=original["kind"] and doi(dois.get(d["path"]))==key:
                links.append({"from":original["path"],"to":d["path"],"kind":d["kind"],
                              "sha256":d["sha256"],"doi":key,"status":"SAME_CATALOGUED_DOI_VERSION_AND_CONTENT_UNVERIFIED"})
    return {"status":"METADATA_LINKS_ONLY","links":links[:12],"truncated":len(links)>12,
            "source_read":False,"scientific_validation":False}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("question", help="Generic public methodology query only")
    p.add_argument("--top", type=int, default=5)
    a = p.parse_args()
    print(json.dumps(lookup(a.question, a.top), ensure_ascii=False, indent=2))
