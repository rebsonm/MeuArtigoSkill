"""Explicit, reversible local migration of historical registers to one workbook.

No remote writes. Ambiguous legacy visual workbooks require separately reviewed
authority; original bytes are retained in a private backup, not silently merged.
"""
from __future__ import annotations
import argparse,hashlib,json,shutil,tempfile
from pathlib import Path
import matrix_workspace as mx
from transaction_coordinator import project_write_lock,require_no_conflict

def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()

def plan(root):
    root=root.resolve();require_no_conflict(root)
    before=mx.inventory(root);cfg=mx.config(root)
    data=mx.read_registers(root)
    mgmt=root/mx.MGMT
    unknown=[p.name for p in mgmt.glob("*.csv") if p.relative_to(root).as_posix() not in mx.schema()]
    if unknown: raise ValueError("UNKNOWN_ACTIVE_REGISTER_REQUIRES_RECONCILIATION")
    books=list(mgmt.glob("MATRIZ_MESTRA_*.xlsx"))
    if len(books)>1: raise ValueError("MULTIPLE_LEGACY_WORKBOOKS")
    legacy=books[0] if books else None
    disposition="CSV_ONLY"
    if legacy:
        try: old=mx.read_workbook(legacy)
        except ValueError as exc:
            if str(exc)!="MASTER_MATRIX_SHEETS_MISMATCH": raise
            disposition="LEGACY_VISUAL_LAYOUT_REQUIRES_EXPLICIT_AUTHORITY_REVIEW"
        else:
            if old!=data: raise ValueError("DIVERGENT_CANONICAL_WORKBOOK_AND_CSV_RECONCILE_FIRST")
            disposition="EXACT_DUPLICATE_REGISTERS"
    if cfg.get("matrix_storage")==mx.MODE and disposition!="EXACT_DUPLICATE_REGISTERS":
        raise ValueError("DECLARED_XLSX_AUTHORITY_CONFLICT")
    if mx.inventory(root)!=before: raise ValueError("PROJECT_CHANGED_DURING_MIGRATION_PLAN")
    from init_project import slug
    name=legacy.name if legacy else "MATRIZ_MESTRA_"+slug(cfg["project_name"])+".xlsx"
    result={"schema":"RC7_MATRIX_MIGRATION_V1","root":str(root),"baseline":before,
            "workbook":name,"legacy_sha256":mx.digest(legacy) if legacy else None,
            "disposition":disposition,"register_counts":{mx.sheet_name(k):len(v) for k,v in data.items()},
            "all_register_values_sha256":hashlib.sha256(canonical(data)).hexdigest(),
            "remote_mutation":False,"human_gate_approval":False}
    return {**result,"plan_sha256":hashlib.sha256(canonical(result)).hexdigest()}

def apply(root,backup,expected_plan,*,reviewed_legacy_sha=None):
    root=root.resolve();backup=backup.absolute()
    if backup.exists() or backup.resolve()!=backup or root==backup or root in backup.parents or backup in root.parents:
        raise ValueError("PRIVATE_NEW_BACKUP_OUTSIDE_PROJECT_REQUIRED")
    with project_write_lock(root,allow_matrix=True):
        p=plan(root);cfg=mx.config(root)
        if p["plan_sha256"]!=expected_plan: raise ValueError("STALE_MIGRATION_PLAN")
        if cfg.get("storage_mode")!="WORK_FALLBACK" or cfg.get("fallback_authorized") is not True:
            raise ValueError("REMOTE_MIGRATION_BLOCKED_NO_ATOMIC_MULTI_FILE_TRANSACTION")
        if p["disposition"]=="LEGACY_VISUAL_LAYOUT_REQUIRES_EXPLICIT_AUTHORITY_REVIEW" and reviewed_legacy_sha!=p["legacy_sha256"]:
            raise ValueError("LEGACY_VISUAL_CONTENT_REVIEW_REQUIRED")
        data=mx.read_registers(root);before=p["baseline"]
        # Full immutable-by-digest backup. The caller is responsible for private storage.
        backup.mkdir(mode=0o700,parents=False)
        original=backup/"original"
        shutil.copytree(root,original)
        if mx.inventory(original)!=before or mx.inventory(root)!=before:
            raise ValueError("BACKUP_OR_SOURCE_CHANGED")
        (backup/"migration-plan.json").write_bytes(canonical(p))
        with tempfile.TemporaryDirectory(prefix="matrix-migration-") as temporary:
            t=Path(temporary); name=p["workbook"]; matrix_rel=f"{mx.MGMT}/{name}"
            matrix=t/name
            # Exact duplicate modern workbook preserves its derived sheet; legacy
            # visual layout is preserved byte-for-byte in the reviewed backup.
            if p["disposition"]=="EXACT_DUPLICATE_REGISTERS":
                shutil.copyfile(root/matrix_rel,matrix)
            else: mx.write_workbook(matrix,data)
            if mx.read_workbook(matrix)!=data: raise ValueError("MIGRATION_VALUE_CHECK_FAILED")
            cfg.update(matrix_storage=mx.MODE,master_matrix_file=name,visual_matrix_status="CREATED_VERIFIED")
            config_rel=f"{mx.MGMT}/PROJECT_CONFIG.json"
            c=t/"config.json";c.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            cont_rel=f"{mx.MGMT}/CONTINUIDADE.md";cont=t/"continuity.md"
            content=(root/cont_rel).read_text(encoding="utf-8")
            content=content.replace(" when generator is available; CSV mirrors remain canonical-compatible"," (single authoritative workbook)")
            for rel in mx.schema(): content=content.replace(rel,f"{matrix_rel}#{mx.sheet_name(rel)}")
            cont.write_text(content,encoding="utf-8")
            changes={matrix_rel:matrix,config_rel:c,cont_rel:cont}
            for rel in mx.schema(): changes[rel]=None
            if mx.inventory(root)!=before: raise ValueError("STALE_MIGRATION_PLAN")
            journal=root/mx.MGMT/mx.JOURNAL;journal.mkdir()
            entries={rel:{"before":before.get(rel),"after":mx.digest(source) if source else None} for rel,source in changes.items()}
            try:
                for rel,e in entries.items():
                    if e["before"] is not None:
                        dest=journal/"before"/rel;dest.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(original/rel,dest)
                        if mx.digest(dest)!=e["before"]: raise ValueError("BACKUP_HASH_MISMATCH")
                (journal/"plan.json").write_text(json.dumps(entries,sort_keys=True),encoding="utf-8")
                for rel,e in entries.items():
                    f=root/rel
                    if (mx.digest(f) if f.is_file() else None)!=e["before"]: raise ValueError("MIGRATION_CONCURRENT_CHANGE")
                    source=changes[rel]
                    if source is None: f.unlink()
                    else: mx.atomic_copy(source,f)
                    if (mx.digest(f) if f.is_file() else None)!=e["after"]: raise ValueError("MIGRATION_READBACK_FAILED")
                if mx.read_workbook(root/matrix_rel)!=data: raise ValueError("MIGRATION_VALUE_CHECK_FAILED")
            except BaseException:
                if (journal/"plan.json").exists(): mx.recover(root)
                else: shutil.rmtree(journal)
                raise
            shutil.rmtree(journal)
        return {**mx.verify(root),"status":"MIGRATED_LOCAL_VERIFIED","backup":str(backup),
                "plan_sha256":expected_plan,"all_register_values_preserved":True,
                "legacy_workbook_bytes_preserved_in_backup":bool(p["legacy_sha256"]),
                "legacy_visual_values_automatically_merged":False,"scientific_gate_approved":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    q=sub.add_parser("plan");q.add_argument("project",type=Path)
    a=sub.add_parser("apply");a.add_argument("project",type=Path);a.add_argument("--backup",type=Path,required=True)
    a.add_argument("--plan-sha256",required=True);a.add_argument("--reviewed-legacy-sha256");a.add_argument("--apply",action="store_true",required=True)
    v=parser.parse_args()
    try:
        r=plan(v.project) if v.command=="plan" else apply(v.project,v.backup,v.plan_sha256,reviewed_legacy_sha=v.reviewed_legacy_sha256)
        print(json.dumps(r,ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError):
        print(json.dumps({"status":"BLOCKED_RECONCILE_OR_RECOVER","remote_mutation":False}));return 2
if __name__=="__main__": raise SystemExit(main())
