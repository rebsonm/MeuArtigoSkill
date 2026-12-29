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

def lookup(question, top=5, root=ROOT):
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
    def score(q, d):
        terms = expand(q)
        return 3 * len(terms & tokens(d["title"])) + len(terms & tokens(" ".join(d.get("keywords", [])) + " " + d.get("topic", "")))
    return {"status": "METADATA_SHORTLIST_ONLY", "commit": PINNED_CORPUS,
            "query_sha256": hashlib.sha256(question.encode()).hexdigest(),
            "source_read": False, "scientific_gate_approved": False,
            "channels": {kind: rank(question, [d for d in rows if d["kind"] == kind and d["eligible"]], score, top=top)
                         for kind in ("EDITORIAL", "LEAD", "PDF")}}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("question", help="Generic public methodology query only")
    p.add_argument("--top", type=int, default=5)
    a = p.parse_args()
    print(json.dumps(lookup(a.question, a.top), ensure_ascii=False, indent=2))
