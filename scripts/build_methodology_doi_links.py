"""Deterministic pinned catalogue DOI links, not source identity validation."""
import hashlib,json
from pathlib import Path
from methodology_snapshot import PINNED_CORPUS,CATALOG_SHA256
ROOT=Path(__file__).resolve().parents[1]
OUTPUT="references/methodology-doi-links.json"
def generate(root):
    paths={}
    for name,sha in CATALOG_SHA256.items():
        raw=(root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("CATALOG_PIN_MISMATCH")
        for row in json.loads(raw)["documents"]:
            value=row.get("doi") or row.get("source_doi") or (row.get("public_work_metadata_screen") or {}).get("doi")
            if isinstance(value,str) and value: paths[row["path"]]=value
    return (json.dumps({"commit":PINNED_CORPUS,"paths":paths},ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    data=generate(ROOT);target=ROOT/OUTPUT
    if a.check:
        if data!=target.read_bytes(): raise SystemExit("STALE_DOI_INDEX")
    else: target.write_bytes(data)
