"""Validate a screening presentation projection. No writes or scientific approvals."""
import argparse, json
from pathlib import Path
REQUIRED = ('record_id','title','authors_year','description','evidence_scope','relevance','limitation','recommendation','recommendation_reason','source_locator','options','justification_field','decision_surface_id','evidence_surface_id')
SCOPES = {'TITLE_ONLY','METADATA','ABSTRACT','FULL_TEXT'}
def validate(panels):
    errors=[]; seen=set(); surfaces=set()
    for i,p in enumerate(panels):
        tag=f'panel {i+1}'
        for k in REQUIRED:
            if k not in p or p[k] is None or p[k] == '' or p[k] == []: errors.append(f'{tag}: missing {k}')
        rid=p.get('record_id'); sid=p.get('decision_surface_id')
        if rid in seen: errors.append(f'{tag}: duplicate record_id')
        if sid in surfaces: errors.append(f'{tag}: shared decision surface')
        seen.add(rid); surfaces.add(sid)
        if sid != p.get('evidence_surface_id'): errors.append(f'{tag}: detached evidence')
        if p.get('selected') not in (None,''): errors.append(f'{tag}: preselected classification')
        if p.get('evidence_scope') not in SCOPES: errors.append(f'{tag}: invalid evidence scope')
        if p.get('justification_field') is not True: errors.append(f'{tag}: no visible justification field')
        if p.get('recommendation') not in p.get('options',[]): errors.append(f'{tag}: recommendation not among options')
        if p.get('evidence_scope')=='TITLE_ONLY' and p.get('claims_full_text'): errors.append(f'{tag}: unsupported full text claim')
    if not panels: errors.append('no panels')
    return errors
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('projection'); args=ap.parse_args()
    data=json.loads(Path(args.projection).read_text()); errors=validate(data['panels']); print(json.dumps({'valid':not errors,'errors':errors},ensure_ascii=False)); raise SystemExit(bool(errors))
