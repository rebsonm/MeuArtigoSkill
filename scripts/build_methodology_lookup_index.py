"""Generate only public metadata from the reviewed pinned methodology catalogs."""
import hashlib
import json
from pathlib import Path
from methodology_snapshot import PINNED_CORPUS, CATALOG_SHA256

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "references/methodology-lookup-index.json"

def generate(root):
    rows = []
    kinds = ("EDITORIAL", "LEAD", "PDF")
    for (path, digest), kind in zip(CATALOG_SHA256.items(), kinds):
        raw = (root / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("METHODOLOGY_CATALOG_PIN_MISMATCH")
        for d in json.loads(raw)["documents"]:
            row = {k: d[k] for k in ("path", "title", "keywords", "topic", "source_id",
                   "operational_disposition", "doi", "license", "source_url") if k in d}
            row["kind"] = kind
            row["sha256"] = d["sha256"]
            row["eligible"] = d.get("operational_disposition") not in {
                "BLOQUEADO_POR_EVIDENCIA", "EXCLUIDO_COM_JUSTIFICATIVA"}
            rows.append(row)
    return (json.dumps({"schema": "METHOD_LOOKUP_METADATA_V1", "commit": PINNED_CORPUS,
            "catalog_sha256": CATALOG_SHA256, "records": rows,
            "source_evidence": False}, ensure_ascii=False, sort_keys=True,
            separators=(",", ":")) + "\n").encode()

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    expected = generate(ROOT)
    target = ROOT / OUTPUT
    if args.check:
        if target.read_bytes() != expected:
            raise SystemExit("METHOD_LOOKUP_INDEX_STALE")
    else:
        target.write_bytes(expected)
