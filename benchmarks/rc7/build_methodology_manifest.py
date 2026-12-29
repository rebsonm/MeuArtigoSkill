"""Build deterministic metadata-only inventory and native fallback from public corpus."""
import csv, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import consult_github_methodology as gh
import consult_source_registry as reg
import public_method_pdf as pdf
PIN="970f6f3d599532071234a4550d1d2e09a9616874"

def generate():
    defs=[("EDITORIAL",gh.INDEX_PATH,gh._catalog),("LEAD",reg.INDEX,reg._catalog),("PDF",pdf.CATALOG,pdf.metadata)]
    rows=[]; catalogs={}
    for kind,path,parse in defs:
        raw=(ROOT/path).read_bytes(); catalogs[path]=hashlib.sha256(raw).hexdigest()
        for idx,d in enumerate(parse(raw),1):
            f=ROOT/d["path"]
            if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(ROOT):
                raise ValueError("UNSAFE_FILE: "+d["path"])
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            if digest!=d["sha256"] or (kind=="PDF" and f.stat().st_size!=d["size"]):
                raise ValueError("DIGEST_OR_SIZE_MISMATCH: "+d["path"])
            slug=f.stem
            canonical=d.get("source_id") if kind=="LEAD" else kind+":"+slug
            rows.append(dict(id=canonical,legacy_alias=f"EC-{idx:04d}" if kind=="EDITORIAL" else "",kind=kind,path=d["path"],sha256=digest,bytes=f.stat().st_size,disposition=d.get("operational_disposition","LICENSE_CATALOG_ONLY"),rights=d.get("license") or d.get("rights_review") or d.get("rights"),scientific_status="INDEPENDENT_REVIEW_NOT_ESTABLISHED",title=d["title"]))
    assert len(rows)==700 and len({r["id"] for r in rows})==700
    assert len({r["path"] for r in rows})==700
    return rows,catalogs

def main():
    rows,catalogs=generate()
    out=ROOT/'knowledge/methodology/retrieval_manifest.json'
    out.write_text(json.dumps(dict(schema='MEU_ARTIGO_CORPUS_MANIFEST_V1',pinned_corpus=PIN,catalogs=catalogs,columns=list(rows[0]),records=[list(r.values()) for r in rows]),ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    native=ROOT/'references/rc7-methodology-native-index.md'
    header=f"""# RC.7 native methodological lookup (metadata only)

Pinned public corpus: `{PIN}`. This index is not the contents of the cards or proof of reading.
Use a generic method query, never a private project name, raw research data or identifiers.
Select relevant editorial IDs below and open their exact paths at the pinned commit using the authorized GitHub read tool.
Paths are `knowledge/methodology/cards/<slug>.md`, and the source/PDF catalogues are
`knowledge/methodology/source_registry_catalog.json` and `knowledge/methodology/pdf_catalog.json`.
Verify status and digest against `knowledge/methodology/catalog.json` at the same commit, or disclose NOT_HASH_VERIFIED.
Editorial [I] guidance is not [L] primary support; registry [P] is only a lead. Excluded record SRC-0385 is audit-only **if its catalogue disposition confirms exclusion**; always check actual catalogue.
Do not infer a card was consulted from index lookup. If connection or retrieval fails, identify the fallback and record the actual status.

Catalog SHA-256:
"""
    # Do not guess the excluded ID: derive from the canonical manifest.
    excluded=[r['id'] for r in rows if r['disposition']=='EXCLUIDO_COM_JUSTIFICATIVA']
    header=header.replace("Excluded record SRC-0385 is audit-only **if its catalogue disposition confirms exclusion**",f"Excluded record {', '.join(excluded)} is audit-only")
    header+="\n".join(f"- `{p}`: `{h}`" for p,h in catalogs.items())+"\n\n## Editorial metadata — select only relevant records\n\n"
    header+="\n".join(f"- `{r['id'].split(':',1)[1]}` — {r['title']}" for r in rows if r['kind']=='EDITORIAL' and r['disposition'] not in {'BLOQUEADO_POR_EVIDENCIA','EXCLUIDO_COM_JUSTIFICATIVA'})+"\n"
    native.write_text(header,encoding='utf-8')
    print(json.dumps(dict(rows=len(rows),catalog_sha256=catalogs,excluded=excluded,manifest_sha256=hashlib.sha256(out.read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':main()
