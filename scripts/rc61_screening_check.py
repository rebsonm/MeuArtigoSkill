"""Validate a screening presentation projection. No writes or scientific approvals."""
import argparse, json
from pathlib import Path
REQUIRED = ('record_id','title','authors_year','description','evidence_scope','relevance','limitation','recommendation','recommendation_reason','source_locator','options','justification_field','decision_surface_id','evidence_surface_id')
SCOPES = {'TITLE_ONLY','METADATA','ABSTRACT','FULL_TEXT'}
OPTIONS = {'INCLUDE','EXCLUDE','BORDERLINE','DEFER','UNCERTAIN'}

def nonblank(value):
    return isinstance(value,str) and bool(value.strip())

def validate(panels):
    if not isinstance(panels,list) or not panels: return ['no valid panels']
    errors=[]; seen=set(); surfaces=set()
    for i,p in enumerate(panels):
        tag=f'panel {i+1}'
        if not isinstance(p,dict):
            errors.append(f'{tag}: invalid panel'); continue
        for k in REQUIRED:
            if k not in ('options','justification_field') and not nonblank(p.get(k)):
                errors.append(f'{tag}: missing or invalid {k}')
        rid=p.get('record_id'); sid=p.get('decision_surface_id')
        if nonblank(rid):
            if rid in seen: errors.append(f'{tag}: duplicate record_id')
            seen.add(rid)
        if nonblank(sid):
            if sid in surfaces: errors.append(f'{tag}: shared decision surface')
            surfaces.add(sid)
        if sid != p.get('evidence_surface_id'): errors.append(f'{tag}: detached evidence')
        if p.get('selected') not in (None,''): errors.append(f'{tag}: preselected classification')
        scope=p.get('evidence_scope')
        if not nonblank(scope) or scope not in SCOPES: errors.append(f'{tag}: invalid evidence scope')
        if p.get('justification_field') is not True: errors.append(f'{tag}: no visible justification field')
        options=p.get('options')
        if not isinstance(options,list) or any(not nonblank(o) or o not in OPTIONS for o in options) or len(options)!=len(set(options)) or not {'INCLUDE','EXCLUDE'}<=set(options):
            errors.append(f'{tag}: invalid or incomplete options')
        elif p.get('recommendation') not in options: errors.append(f'{tag}: recommendation not among options')
        if scope!='FULL_TEXT' and p.get('claims_full_text') is not None and p.get('claims_full_text') is not False:
            errors.append(f'{tag}: unsupported full text claim')
    return errors

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('projection'); args=ap.parse_args()
    try:
        data=json.loads(Path(args.projection).read_text(encoding='utf-8'))
        errors=validate(data['panels'])
    except (OSError,ValueError,TypeError,KeyError): errors=['invalid or unreadable projection']
    print(json.dumps({'valid':not errors,'errors':errors},ensure_ascii=False)); raise SystemExit(bool(errors))
