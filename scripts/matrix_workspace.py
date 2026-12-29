#!/usr/bin/env python3
"""One authoritative XLSX, lossless temporary CSV projections, local transactions.

No cloud writes or gate approvals. The caller must verify remote identity and
conditional write capability separately. Legacy projects are never auto-migrated.
"""
from __future__ import annotations
import argparse
from contextlib import contextmanager
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
from transaction_coordinator import MGMT, project_write_lock, require_no_conflict

MODE = 'XLSX_MASTER_V1'
JOURNAL = '.pending_matrix_commit'
STATE = 'WORKBOOK_STAGE_BASELINE.json'
MAX_BYTES = 1024 * 1024 * 1024


def schema():
    from init_project import TABLES
    return TABLES


def sheet_name(rel):
    return Path(rel).stem


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def config(root):
    p = root / MGMT / 'PROJECT_CONFIG.json'
    if p.is_symlink() or not p.is_file():
        raise ValueError('PROJECT_CONFIG_MISSING_OR_UNSAFE')
    data=json.loads(p.read_text(encoding='utf-8'))
    if not isinstance(data,dict): raise ValueError('PROJECT_CONFIG_INVALID')
    return data


def workbook_path(root):
    cfg = config(root)
    name = cfg.get('master_matrix_file')
    if cfg.get('matrix_storage') != MODE or not isinstance(name, str) or Path(name).name != name or not name.startswith('MATRIZ_MESTRA_') or not name.endswith('.xlsx'):
        raise ValueError('MASTER_MATRIX_MIGRATION_REQUIRED')
    paths = list((root/MGMT).glob('MATRIZ_MESTRA_*.xlsx'))
    p = root/MGMT/name
    if paths != [p] or not p.is_file() or p.is_symlink():
        raise ValueError('MASTER_MATRIX_MISSING_DUPLICATE_OR_UNSAFE')
    return p


def read_csv(path, headers):
    if path.is_symlink() or not path.is_file():
        raise ValueError('REGISTER_MISSING_OR_UNSAFE: ' + path.name)
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f, strict=True))
    if not rows or rows[0] != headers or any(len(r) != len(headers) for r in rows):
        raise ValueError('REGISTER_SCHEMA_MISMATCH: ' + path.name)
    return rows[1:]


def read_registers(root):
    return {rel: read_csv(root/rel, headers) for rel, headers in schema().items()}


def safe_value(x):
    # Excel has a 32767-character cell limit; fail rather than silently truncate.
    if not isinstance(x, str) or len(x.encode('utf-16-le'))//2 > 32767:
        raise ValueError('REGISTER_CELL_NOT_LOSSLESS')
    return x


def engine():
    try:
        import openpyxl
        return openpyxl
    except ImportError as exc:
        raise ValueError('XLSX_ENGINE_UNAVAILABLE: openpyxl required; do not publish CSV staging') from exc


def read_workbook(p):
    op = engine()
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 100_000_000:
        raise ValueError('MASTER_MATRIX_UNSAFE')
    with zipfile.ZipFile(p) as z:
        if len(z.infolist()) > 5000 or sum(i.file_size for i in z.infolist()) > 256_000_000:
            raise ValueError('MASTER_MATRIX_OVERSIZED')
    w = op.load_workbook(p, read_only=True, data_only=False, keep_links=False)
    try:
        expected = [sheet_name(rel) for rel in schema()] + ['20_MAPA_CORPUS']
        if w.sheetnames != expected:
            raise ValueError('MASTER_MATRIX_SHEETS_MISMATCH')
        data = {}
        for rel, headers in schema().items():
            ws = w[sheet_name(rel)]
            # Disregard only trailing entirely blank spreadsheet rows.
            rows = []
            for line in ws.iter_rows():
                if any(c.data_type in ('f','e') for c in line):
                    raise ValueError('FORMULA_OR_ERROR_IN_REGISTER: ' + ws.title)
                values = [c.value for c in line]
                if any(v is not None for v in values[len(headers):]):
                    raise ValueError('REGISTER_EXTRA_COLUMN: ' + ws.title)
                row = [v if v is not None else '' for v in values[:len(headers)]]
                row += [''] * (len(headers)-len(row))
                if any(not isinstance(v,str) for v in row):
                    raise ValueError('NON_TEXT_REGISTER_CELL: ' + ws.title)
                rows.append(row)
            while rows and not any(rows[-1]): rows.pop()
            if not rows or rows[0] != headers:
                raise ValueError('MASTER_MATRIX_HEADER_MISMATCH: ' + ws.title)
            data[rel] = rows[1:]
        return data
    finally:
        w.close()


def write_workbook(p, data, template=None):
    op = engine()
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    if set(data) != set(schema()): raise ValueError('INCOMPLETE_REGISTER_SET')
    # Edit the established workbook when possible, retaining its non-register view.
    w = op.load_workbook(template, keep_links=False) if template else op.Workbook()
    if not template: w.remove(w.active)
    for rel, headers in schema().items():
        name = sheet_name(rel)
        ws = w[name] if template else w.create_sheet(name)
        if template: ws.delete_rows(1, ws.max_row)
        for i, row in enumerate([headers] + data[rel], 1):
            if len(row) != len(headers): raise ValueError('REGISTER_ROW_WIDTH_MISMATCH')
            for j, value in enumerate(row, 1):
                cell = ws.cell(i,j,safe_value(value)); cell.data_type = 's'
                cell.number_format = '@'
                if i == 1:
                    cell.font = Font(name='Calibri', color='FFFFFF', bold=True)
                    cell.fill = PatternFill('solid',fgColor='17324D')
                    cell.alignment = Alignment(wrap_text=True,vertical='center')
                else: cell.alignment = Alignment(vertical='top',wrap_text=True)
        ws.freeze_panes = 'B2'; ws.auto_filter.ref = ws.dimensions
        ws.row_dimensions[1].height = 32
        for col, field in enumerate(headers, 1):
            ws.column_dimensions[get_column_letter(col)].width = min(48,max(16,len(field)+3))
    if not template:
        map_view = w.create_sheet('20_MAPA_CORPUS')
        map_view.append(['Derived view','Source','Status'])
        map_view.append(['Corpus Map','04_Evidencias_e_Sintese/MAPA_CORPUS.json','NOT_GENERATED'])
    w.active = w.sheetnames.index('15_CADA_Dashboard')
    w.save(p); w.close()
    if read_workbook(p) != data:
        raise ValueError('MASTER_MATRIX_ROUNDTRIP_MISMATCH')


def copy_frozen_artifact(root, source, target):
    """A snapshot/export taken in a stage must freeze current register values,
    not copy the old workbook baseline. Historical CSV payloads remain audit
    projections, not active project files.
    """
    from transaction_coordinator import matrix_stage_state
    state=matrix_stage_state(root)
    if state and source==workbook_path(root):
        write_workbook(target,read_registers(root),template=source)
    else: shutil.copy2(source,target)


def persistent_ref(root, path):
    from transaction_coordinator import matrix_stage_state
    path=Path(path)
    if matrix_stage_state(root) and path.resolve().is_relative_to(Path(root).resolve()):
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    return path.as_posix()


def export_registers(root, data):
    for rel, headers in schema().items():
        p = root/rel
        if p.exists() or p.is_symlink(): raise ValueError('STAGING_REGISTER_ALREADY_EXISTS')
        with p.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f); writer.writerow(headers); writer.writerows(data[rel])


def inventory(root):
    result={}; total=0
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root).as_posix()
        if p.is_symlink(): raise ValueError('SYMLINK_IN_PROJECT: '+rel)
        if p.is_dir(): continue
        if not p.is_file(): raise ValueError('UNSAFE_PROJECT_ENTRY')
        total+=p.stat().st_size
        if total>MAX_BYTES: raise ValueError('PROJECT_STAGING_LIMIT')
        result[rel]=digest(p)
    return result


def verify(root):
    p=workbook_path(root)
    if any((root/rel).exists() or (root/rel).is_symlink() for rel in schema()):
        raise ValueError('DUPLICATE_ACTIVE_REGISTER_AUTHORITY')
    if (root/MGMT/JOURNAL).exists(): raise ValueError('MATRIX_COMMIT_RECOVERY_REQUIRED')
    data=read_workbook(p)
    return {'status':'VERIFIED_LOCAL_XLSX','matrix':p.name,'sha256':digest(p),'sheets':21,
            'registers':20,'row_counts':{sheet_name(k):len(v) for k,v in data.items()},'drive_sync_verified':False}


def finalize_seed(root, name):
    from init_project import slug
    data=read_registers(root)
    p=root/MGMT/f'MATRIZ_MESTRA_{slug(name)}.xlsx'
    if p.exists(): raise ValueError('UNEXPECTED_EXISTING_WORKBOOK')
    write_workbook(p,data)
    cfg=config(root); cfg.update(matrix_storage=MODE,master_matrix_file=p.name,visual_matrix_status='CREATED_VERIFIED',local_core_status='VERIFIED')
    (root/MGMT/'PROJECT_CONFIG.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    cont=root/MGMT/'CONTINUIDADE.md'; s=cont.read_text(encoding='utf-8')
    s=s.replace(' when generator is available; CSV mirrors remain canonical-compatible',' (single authoritative workbook)')
    for rel in schema(): s=s.replace(rel,f'{MGMT}/{p.name}#{sheet_name(rel)}')
    cont.write_text(s,encoding='utf-8')
    for rel in schema(): (root/rel).unlink()
    return verify(root)


def prepare(root, stage):
    root=root.resolve(); stage=stage.resolve()
    if stage.exists() or root==stage or root in stage.parents or stage in root.parents: raise ValueError('STAGE_MUST_BE_NEW_AND_OUTSIDE_PROJECT')
    with project_write_lock(root,allow_matrix=True):
        require_no_conflict(root); report=verify(root); before=inventory(root)
        stage.mkdir(mode=0o700,parents=True)
        try:
            work=stage/'project'; shutil.copytree(root,work)
            if inventory(root)!=before or inventory(work)!=before: raise ValueError('PROJECT_CHANGED_DURING_STAGING')
            export_registers(work,read_workbook(workbook_path(work)))
            (stage/STATE).write_text(json.dumps({'root':str(root),'baseline':before,'matrix':report['matrix']},sort_keys=True),encoding='utf-8')
        except BaseException:
            shutil.rmtree(stage); raise
    return {'status':'TEMPORARY_CSV_PROJECTION','stage_project':str(work),'canonical_writes':False,'upload_stage':False}


def projection_required(root):
    from transaction_coordinator import matrix_stage_state
    try: return config(Path(root)).get('matrix_storage')==MODE and matrix_stage_state(root) is None
    except (OSError,ValueError,KeyError,TypeError): return False


@contextmanager
def readonly_projection(root):
    root=Path(root).resolve()
    if not projection_required(root):
        yield root; return
    with tempfile.TemporaryDirectory(prefix='meu-artigo-matrix-read-') as t:
        stage=Path(t)/'stage'; prepare(root,stage)
        yield stage/'project'


def atomic_copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    fd, tmp=tempfile.mkstemp(prefix='.matrix-write-',dir=target.parent); os.close(fd)
    try:
        shutil.copyfile(source,tmp); os.replace(tmp,target)
    finally:
        Path(tmp).unlink(missing_ok=True)


def recover(root):
    journal=root/MGMT/JOURNAL
    meta=json.loads((journal/'plan.json').read_text(encoding='utf-8'))
    for rel, entry in meta.items():
        p=root/rel
        if not p.resolve().is_relative_to(root) or p.is_symlink(): raise ValueError('RECOVERY_TARGET_UNSAFE')
        actual=digest(p) if p.is_file() else None
        if actual not in (entry['before'],entry['after']): raise ValueError('RECOVERY_CONFLICT: '+rel)
    for rel, entry in meta.items():
        p=root/rel
        if entry['before'] is None: p.unlink(missing_ok=True)
        else:
            backup=journal/'before'/rel
            if digest(backup)!=entry['before']: raise ValueError('RECOVERY_BACKUP_MISMATCH')
            atomic_copy(backup,p)
    shutil.rmtree(journal)


def commit(root,stage):
    root=root.resolve(); stage=stage.resolve(); work=stage/'project'
    state=json.loads((stage/STATE).read_text(encoding='utf-8'))
    if state['root']!=str(root) or root in stage.parents or stage in root.parents: raise ValueError('STAGE_PROJECT_MISMATCH')
    with project_write_lock(root,allow_matrix=True), project_write_lock(work):
        require_no_conflict(root); verify(root)
        if inventory(root)!=state['baseline']: raise ValueError('STALE_PROJECT_BASELINE')
        require_no_conflict(work)
        original_cfg=config(root); staged_cfg=config(work)
        for key in ('project_name','storage_mode','canonical_storage_backend','google_drive_workspace_url','fallback_authorized','fallback_authorized_by','matrix_storage','master_matrix_file'):
            if original_cfg.get(key)!=staged_cfg.get(key): raise ValueError('STAGED_PROJECT_IDENTITY_CHANGED: '+key)
        matrix=workbook_path(work); original=workbook_path(root)
        if matrix.name!=state['matrix'] or digest(matrix)!=digest(original): raise ValueError('STAGED_WORKBOOK_CHANGED_OUTSIDE_REGISTER_PROJECTION')
        data=read_registers(work); before_data=read_workbook(original)
        with tempfile.TemporaryDirectory(prefix='matrix-commit-') as t:
            generated=Path(t)/matrix.name
            if data!=before_data: write_workbook(generated,data,template=original)
            else: shutil.copyfile(original,generated)
            after=inventory(work); before=state['baseline']; matrix_rel=matrix.relative_to(work).as_posix()
            for rel in before:
                if rel not in after: raise ValueError('STAGED_ARTIFACT_DELETION_REQUIRES_REVIEW: '+rel)
            changed={rel:work/rel for rel,sha in after.items() if rel not in schema() and rel!=matrix_rel and before.get(rel)!=sha}
            if digest(generated)!=before[matrix_rel]: changed[matrix_rel]=generated
            # Existing scripts may modify continuity/profile/snapshot files too.
            # Commit them with the workbook, or roll back together.
            if not changed: return {'status':'NO_CHANGE','drive_sync_verified':False}
            journal=root/MGMT/JOURNAL; journal.mkdir()
            plan={rel:{'before':before.get(rel),'after':digest(source)} for rel,source in changed.items()}
            try:
                for rel,entry in plan.items():
                    if entry['before'] is not None:
                        backup=journal/'before'/rel; backup.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(root/rel,backup)
                (journal/'plan.json').write_text(json.dumps(plan,sort_keys=True),encoding='utf-8')
                for rel,entry in plan.items():
                    p=root/rel
                    if (digest(p) if p.is_file() else None)!=entry['before']:
                        raise ValueError('PROJECT_CHANGED_DURING_COMMIT')
                for rel,source in changed.items():
                    if digest(source)!=plan[rel]["after"]: raise ValueError("STAGED_ARTIFACT_CHANGED_DURING_COMMIT")
                    p=root/rel
                    if (digest(p) if p.is_file() else None)!=plan[rel]["before"]: raise ValueError("PROJECT_CHANGED_DURING_COMMIT")
                    atomic_copy(source,p)
                    if digest(root/rel)!=plan[rel]['after']: raise ValueError('READBACK_MISMATCH')
                if read_workbook(original)!=data: raise ValueError('MASTER_MATRIX_READBACK_MISMATCH')
            except BaseException:
                if (journal/'plan.json').exists(): recover(root)
                else: shutil.rmtree(journal)
                raise
            shutil.rmtree(journal)
            report=verify(root)
            return {**report,'status':'COMMITTED_LOCAL_XLSX','files_updated':len(changed)}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    for cmd in ('verify','prepare','commit','recover'):
        a=sub.add_parser(cmd); a.add_argument('project',type=Path)
        if cmd in ('prepare','commit'): a.add_argument('stage',type=Path)
        if cmd in ('commit','recover'): a.add_argument('--apply',action='store_true',required=True)
    a=p.parse_args(); root=a.project.resolve()
    try:
        if a.command=='verify': result=verify(root)
        elif a.command=='prepare': result=prepare(root,a.stage)
        elif a.command=='commit': result=commit(root,a.stage)
        else:
            with project_write_lock(root,allow_matrix=True): recover(root)
            result=verify(root)
        print(json.dumps(result,sort_keys=True)); return 0
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:
        print(json.dumps({'status':'BLOCKED','reason':str(e)}),file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
