"""Read-only checks for RC.6. Input is an explicit projection of canonical evidence.
No writes, approvals, connectors or claims of independent validation.
"""
import argparse, json, math
from pathlib import Path
from drive_hierarchy_policy import validate as validate_drive
import re
import hashlib
import json
from methodology_receipt import validate as validate_method_receipt, TRIGGERS, PINNED_CORPUS
from decision_presentation_guard import interaction_issues

ROUTINE_STOPS={'host_limit','cost_boundary','permission_boundary','material_conflict','scientific_choice','gate_review','completed','blocked'}
EVIDENCE_STAGES=('search_attempts','sources_identified','abstracts_read','texts_read','claims_supported','independent_reviews')
DIMENSIONS=('search','comprehension','procedural','documents','redundancy','transitions','authentication','tracking','recovery','support')

GATE_IDS = {f'GATE-{i:04d}' for i in range(1,8)}
GATE_STATES = {'PENDING','READY','IN_PROGRESS','BLOCKED','IN_REVIEW','APPROVED','APPROVED_WITH_CHANGES','APPROVED_WITH_CAVEATS','REJECTED','NOT_APPLICABLE','COMPLETED'}
HUMAN_GATE_STATES = {'APPROVED','APPROVED_WITH_CHANGES','APPROVED_WITH_CAVEATS','REJECTED','NOT_APPLICABLE','COMPLETED'}

def nonblank(value):
    return isinstance(value, str) and bool(value.strip())

def count(value):
    return type(value) is int and value >= 0

def invalid_projection(state):
    """Reject malformed shapes before dereferencing or testing set membership."""
    if not isinstance(state, dict):
        return True
    for key in ('turn','remaining_authorized_routine','net_work'):
        if key in state and not count(state[key]):
            return True
    for key in ('project_id','root_id','target_project_id','target_root_id','pause_reason','presentation_mode','storage_provider','zero_gain_reason_code'):
        if key in state and state[key] is not None and not isinstance(state[key], str):
            return True
    for key in ('decisions','gates','queue','sources','tools','record_dispositions'):
        rows=state.get(key,[])
        if not isinstance(rows,list) or any(not isinstance(row,dict) for row in rows):
            return True
        for row in rows:
            for field in ('id','status','project_id','record_id'):
                if field in row and not nonblank(row[field]):
                    return True
            for field in ('artifact_readback','criteria_met','readback_verified','transition_requested','redistribute','redistribution_allowed','claims_text_read','claims_semantic_support','claimed_executed','optional','blocked_whole_project','scientific_dependency'):
                if field in row and type(row[field]) is not bool:
                    return True
            if key=='gates':
                reservations=row.get('reservations',[])
                previous=row.get('previous_open_reservation_ids',[])
                if not isinstance(reservations,list) or any(not isinstance(r,dict) or not nonblank(r.get('id')) or type(r.get('blocking')) is not bool or type(r.get('resolved')) is not bool for r in reservations):
                    return True
                if not isinstance(previous,list) or any(not nonblank(r) for r in previous):
                    return True
    raw=state.get('raw_record_ids',[])
    if not isinstance(raw,list) or any(not nonblank(r) for r in raw):
        return True
    for key in ('batch_counts','evidence_counts'):
        if key in state and not isinstance(state[key],dict):
            return True
    for key in ('storage_authorized','continuity_verified','matrix_verified','substantive_work','write_requested','schema_compatible','reported_synced','readback_verified','partial_write','pending_scientific_decision','show_continue','plain_continue','stopping','round_finished','changed_mode','legacy_project','user_mode_choice','reask_confirmed_decision','material_change','claims_independent_validation','methodology_applied'):
        if key in state and type(state[key]) is not bool:
            return True
    return False

def blocked(issue):
    return {'status':'BLOCK_OR_RECONCILE','issues':[issue],'warnings':[],
            'initialized_projection':False,'distinct_queue_records':0,
            'validation_scope':'LOCAL_PROJECTION_ONLY_NOT_HOST_OR_SCIENTIFIC_VALIDATION'}

def check(state):
    if invalid_projection(state): return blocked("PROJECTION_SHAPE_INVALID")
    issues=[]; warnings=[]
    def require(ok,msg):
        if not ok: issues.append(msg)
    project=state.get('project_id'); root=state.get('root_id'); allowed=state.get('storage_authorized') is True
    initialized=bool(nonblank(project) and nonblank(root) and state.get('continuity_verified') is True and state.get('matrix_verified') is True)
    require(initialized, 'INITIALIZATION_INCOMPLETE')
    if state.get('storage_provider') == 'DRIVE' or 'drive_hierarchy' in state:
        hierarchy=state.get('drive_hierarchy')
        require(isinstance(hierarchy,dict), 'DRIVE_HIERARCHY_MISSING')
        if isinstance(hierarchy,dict):
            result=validate_drive(hierarchy)
            issues.extend(result['issues'])
            folder=hierarchy.get('project_folder')
            require(isinstance(folder,dict) and folder.get('id')==root,'DRIVE_ROOT_MISMATCH')
    if state.get('turn',0)>=3 and not initialized:
        require(bool(state.get('blocker') and state.get('next_action')), 'INIT_DEADLINE_OR_BLOCKER')
    if state.get('substantive_work') or state.get('write_requested') or 'installation_identity' in state:
        identity=state.get('installation_identity')
        require(isinstance(identity,dict) and identity.get('status')=='VERIFIED'
                and nonblank(identity.get('expected_version')) and identity.get('expected_version')==identity.get('observed_version')
                and isinstance(identity.get('expected_manifest_sha256'),str)
                and re.fullmatch(r'[0-9a-f]{64}',identity['expected_manifest_sha256']) is not None
                and identity.get('expected_manifest_sha256')==identity.get('observed_manifest_sha256')
                and isinstance(identity.get('expected_commit'),str)
                and re.fullmatch(r'[0-9a-f]{40}',identity['expected_commit']) is not None
                and identity.get('expected_commit')==identity.get('observed_commit')
                and nonblank(identity.get('verification_receipt')), 'INSTALLATION_IDENTITY_NOT_VERIFIED')
    if state.get('methodology_applied') or state.get('methodology_trigger'):
        require(isinstance(state.get('methodology_trigger'),str) and state.get('methodology_trigger') in TRIGGERS, 'METHODOLOGY_TRIGGER_INVALID')
        receipt=state.get('methodology_receipt')
        fallback=state.get('methodology_fallback')
        explicit_not_run=(isinstance(fallback,dict) and fallback.get('status')=='NOT_RUN'
                          and nonblank(fallback.get('capability_blocker')) and nonblank(fallback.get('foundation_reference'))
                          and fallback.get('trigger')==state.get('methodology_trigger') and not state.get('methodology_applied'))
        require((validate_method_receipt(receipt) and receipt.get('trigger')==state.get('methodology_trigger')) or explicit_not_run, 'METHODOLOGY_LOOKUP_RECEIPT_REQUIRED')
        if explicit_not_run: warnings.append('METHODOLOGY_LOOKUP_NOT_RUN')
        if state.get('methodology_applied'):
            require(validate_method_receipt(receipt) and receipt.get('status')=='RETRIEVED_WITH_REVIEW_REQUIRED' and receipt.get('commit')==PINNED_CORPUS, 'METHODOLOGY_APPLICATION_SOURCE_UNVERIFIED')
            binding=state.get('methodology_application_binding')
            require(isinstance(binding,dict) and binding.get('project_id')==project and binding.get('root_id')==root
                    and isinstance(state.get('methodology_application_trace'),str)
                    and re.fullmatch(r'TRACE-[0-9]{4,8}',state['methodology_application_trace'])
                    and nonblank(state.get('methodology_application_artifact'))
                    and binding.get('trace_id')==state.get('methodology_application_trace')
                    and binding.get('artifact')==state.get('methodology_application_artifact')
                    and validate_method_receipt(receipt)
                    and binding.get('lookup_query_sha256')==receipt.get('query_sha256')
                    and isinstance(binding.get('artifact_sha256'),str)
                    and re.fullmatch(r'[a-f0-9]{64}',binding['artifact_sha256'])
                    and isinstance(binding.get('source_sha256'),str)
                    and binding['source_sha256'] in {h['sha256'] for h in receipt['hits'] if h['kind'] in ('EDITORIAL','PDF')},
                    'METHODOLOGY_APPLICATION_NOT_TRACED')
    if state.get('substantive_work') or state.get('write_requested'):
        require(allowed and initialized,'STORAGE_NOT_VERIFIED')
        require(state.get('storage_provider') in ('DRIVE','WORK_FALLBACK'),'STORAGE_PROVIDER_UNKNOWN')
        if state.get('storage_provider')=='WORK_FALLBACK':
            require(nonblank(state.get('fallback_authorization_receipt')),'FALLBACK_AUTHORIZATION_MISSING')
    if state.get('write_requested'):
        require(project==state.get('target_project_id') and root==state.get('target_root_id'),'PROJECT_MISMATCH')
        require(state.get('schema_compatible') is True,'SCHEMA_NOT_COMPATIBLE')
    if state.get('reported_synced'):
        receipt=state.get('sync_receipt')
        require(state.get('readback_verified') is True and state.get('partial_write') is False
                and isinstance(receipt,dict) and receipt.get('project_id')==project
                and receipt.get('root_id')==root and nonblank(receipt.get('provider'))
                and nonblank(receipt.get('write_reference')) and nonblank(receipt.get('readback_reference'))
                and nonblank(receipt.get('artifact_id')) and nonblank(receipt.get('version')),
                'SYNC_NOT_VERIFIED')
    seen={}
    for d in state.get('decisions',[]):
        key=d.get('id'); require(bool(key) and d.get('project_id')==project,'DECISION_IDENTITY')
        require(key not in seen,'DUPLICATE_DECISION'); seen[key]=d
        if d.get('status') in ('APPROVED','FROZEN','IMPLEMENTED','VERIFIED'):
            require(bool(d.get('human_decision_evidence') and d.get('literal_decision')),'HUMAN_DECISION_REQUIRED')
            require(bool(d.get('artifact') or d.get('dependency')),'DECISION_DELIVERABLE_MISSING')
        if d.get('status')=='VERIFIED': require(d.get('artifact_readback') is True,'DECISION_READBACK_MISSING')
        if d.get('previous_literal') is not None and d.get('literal_decision')!=d.get('previous_literal'):
            require(bool(d.get('supersedes') and d.get('new_author_evidence')),'DECISION_OVERWRITTEN')
    pending=bool(state.get('pending_scientific_decision'))
    gates=state.get('gates',[])
    require(len({g.get('id') for g in gates})==len(gates),'DUPLICATE_GATE')
    require({g.get('id') for g in gates} == GATE_IDS,'SEVEN_GATES_REQUIRED')
    for g in gates:
        require(g.get('id') in {f'GATE-{i:04d}' for i in range(1,8)},'UNKNOWN_GATE')
        require(g.get('status') in GATE_STATES,'INVALID_GATE_STATUS')
        if g.get('status') in HUMAN_GATE_STATES:
            require(nonblank(g.get('human_approval_evidence')),'GATE_HUMAN_APPROVAL_MISSING')
        if g.get('status')=='COMPLETED' or g.get('transition_requested'):
            require(g.get('status') in {'APPROVED','APPROVED_WITH_CHANGES','APPROVED_WITH_CAVEATS','COMPLETED'} and g.get('criteria_met') is True and g.get('readback_verified') is True and nonblank(g.get('human_approval_evidence')),'GATE_CLOSURE_NOT_VERIFIED')
            require(not any(x.get('blocking') and not x.get('resolved') for x in g.get('reservations',[])),'BLOCKING_RESERVATION')
        current={x.get('id') for x in g.get('reservations',[])}
        require(len(current)==len(g.get('reservations',[])),'DUPLICATE_RESERVATION')
        require(set(g.get('previous_open_reservation_ids',[]))<=current,'RESERVATION_LOST')
    remaining=state.get('remaining_authorized_routine',0); reason=state.get('pause_reason')
    if state.get('show_continue') or state.get('plain_continue'):
        require(remaining>0 and allowed and initialized and not pending and reason=='host_limit','INVALID_CONTINUE')
    if state.get('stopping'):
        require('remaining_authorized_routine' in state,'REMAINING_WORK_UNKNOWN')
        require(reason in ROUTINE_STOPS,'UNJUSTIFIED_PAUSE')
        require(reason!='completed' or remaining==0,'UNFINISHED_WORK')
    if remaining>0 and state.get('stopping'):
        require(reason in ROUTINE_STOPS and reason!='completed','UNJUSTIFIED_PAUSE')
        if reason=='host_limit' and not pending:
            require(state.get('show_continue') is True or state.get('plain_continue') is True,'CONTINUATION_MISSING')
    issues.extend(interaction_issues(state))
    if state.get('reask_confirmed_decision') and not state.get('material_change'):
        issues.append('REDUNDANT_DELIBERATION')
    if state.get('round_finished'):
        require('net_work' in state,'NET_WORK_UNKNOWN')
        require(nonblank(state.get('next_action')) and len(state['next_action'].strip())>=8,'NEXT_ACTION_MISSING')
        if state.get('net_work',0)==0:
            require(nonblank(state.get('zero_gain_reason')) and len(state['zero_gain_reason'].strip())>=12
                    and state.get('zero_gain_reason_code') in ('ACCESS','PERMISSION','COST','HOST_LIMIT','CONFLICT','SCIENTIFIC_CHOICE','NO_NEW_EVIDENCE')
                    and nonblank(state.get('zero_gain_evidence')),'ZERO_GAIN_UNEXPLAINED')
    raw=state.get('raw_record_ids',[]); eligible=set(raw); queue=state.get('queue',[]); ids=[]
    require(len(raw)==len(eligible),'RAW_RECORD_ID_DUPLICATE')
    for row in queue:
        rid=row.get('record_id'); ids.append(rid)
        require(rid in eligible and row.get('project_id')==project,'QUEUE_ORPHAN_OR_WRONG_PROJECT')
    require(len(ids)==len(set(ids)),'QUEUE_DUPLICATE')
    disposed=[]
    for row in state.get('record_dispositions',[]):
        rid=row.get('record_id'); disposed.append(rid)
        require(rid in eligible and row.get('project_id')==project
                and row.get('status') in ('DUPLICATE','INELIGIBLE')
                and nonblank(row.get('reason')) and nonblank(row.get('evidence'))
                and (row.get('status')!='DUPLICATE' or (row.get('duplicate_of') in ids and row.get('duplicate_of')!=rid)),
                'INVALID_RECORD_DISPOSITION')
    require(len(disposed)==len(set(disposed)) and not set(ids)&set(disposed),'DUPLICATE_RECORD_DISPOSITION')
    require(eligible==set(ids)|set(disposed),'QUEUE_COVERAGE_INCOMPLETE')
    counts=state.get('batch_counts',{})
    if counts:
        require(all(isinstance(counts.get(k),int) and not isinstance(counts.get(k),bool) and counts[k]>=0 for k in ('attempted','processed','resolved','blocked')),'BATCH_COUNTS_INVALID')
        if not any(x=='BATCH_COUNTS_INVALID' for x in issues):
            require(counts['resolved']<=counts['processed']<=counts['attempted'] and counts['resolved']+counts['blocked']<=counts['attempted'],'BATCH_COUNTS_INCONSISTENT')
    ev=state.get('evidence_counts',{})
    if ev:
        require(set(ev)==set(EVIDENCE_STAGES) and all(type(v) is int and v>=0 for v in ev.values()),'EVIDENCE_COUNTERS_NOT_DISTINCT')
    for src in state.get('sources',[]):
        if src.get('redistribute'): require(bool(src.get('rights_evidence') and src.get('redistribution_allowed') is True),'RIGHTS_NOT_ESTABLISHED')
        if src.get('claims_text_read'): require(nonblank(src.get('text_receipt')) and nonblank(src.get('locator')) and src.get('evidence_scope') in ('FULL_TEXT','TEXT_EXCERPT'),'TEXT_NOT_READ_VERIFIED')
        if src.get('claims_semantic_support'): require(bool(src.get('text_receipt') and src.get('locator') and src.get('semantic_assessment')),'SEMANTIC_SUPPORT_UNVERIFIED')
    if state.get('claims_independent_validation'):
        require(state.get('test_kind')=='INDEPENDENT_REVIEW' and bool(state.get('independent_review_receipt')),'INDEPENDENT_VALIDATION_UNVERIFIED')
    for t in state.get('tools',[]):
        if t.get('claimed_executed'): require(bool(t.get('receipt')),'TOOL_EXECUTION_UNVERIFIED')
        if t.get('optional') and t.get('blocked_whole_project') and not t.get('scientific_dependency'): issues.append('OPTIONAL_TOOL_BLOCKED_PROJECT')
    if state.get('presentation_mode') not in (None,'MINIMAL','FULL'): issues.append('INVALID_PRESENTATION_MODE')
    if state.get('changed_mode') and state.get('legacy_project') and not state.get('user_mode_choice'): issues.append('LEGACY_MODE_WITHOUT_CONSENT')
    if not initialized and not state.get('substantive_work'): warnings.append('INITIALIZATION_INCOMPLETE')
    return {'status':'CHECKS_PASS' if not issues else 'BLOCK_OR_RECONCILE','issues':sorted(set(issues)),'warnings':warnings,'initialized_projection':initialized,'distinct_queue_records':len(set(ids)),'validation_scope':'LOCAL_PROJECTION_ONLY_NOT_HOST_OR_SCIENTIFIC_VALIDATION'}

def batch_size(remaining, capacity, cost_per_item=None, budget=None):
    if type(remaining) is not int or type(capacity) is not int or min(remaining,capacity)<0: raise ValueError('invalid capacity')
    cap=min(remaining,capacity)
    if budget is not None:
        if cost_per_item is None or not math.isfinite(cost_per_item) or cost_per_item<=0 or not math.isfinite(budget) or budget<0: raise ValueError('unverified cost/budget')
        cap=min(cap,math.floor(budget/cost_per_item))
    return cap

def compare(before,after):
    if not before.get('task_id') or before['task_id']!=after.get('task_id') or before.get('journey')!=after.get('journey') or before.get('journey') not in ('normal','exception'):
        raise ValueError('only equivalent identified journeys')
    out={}
    for dim in DIMENSIONS:
        b=before.get('observations',{}).get(dim); a=after.get('observations',{}).get(dim)
        if type(b) in (int,float) and type(a) in (int,float) and math.isfinite(b) and math.isfinite(a) and b>=0 and a>=0: out[dim]={'before':b,'after':a,'delta':a-b}
        else: out[dim]={'before':b,'after':a,'delta':None}
    return {'task_id':before['task_id'],'journey':before['journey'],'by_dimension':out,'quality_before':before.get('quality_review'),'quality_after':after.get('quality_review'),'subjective_before':before.get('subjective_experience'),'subjective_after':after.get('subjective_experience'),'aggregate_score':None,'scope':'DESCRIPTIVE_COMPARISON_NOT_CAUSAL_VALIDATION'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('state',nargs='?'); p.add_argument('--compare',nargs=2); a=p.parse_args()
    if a.compare: result=compare(*[json.loads(Path(x).read_text(encoding='utf-8')) for x in a.compare])
    elif a.state:
        try: result=check(json.loads(Path(a.state).read_text(encoding='utf-8')))
        except (OSError,ValueError,TypeError,KeyError): result=blocked('PROJECTION_INVALID_OR_UNREADABLE')
    else: p.error('provide state or --compare')
    print(json.dumps(result,ensure_ascii=False,indent=2)); return int(result.get('status')=='BLOCK_OR_RECONCILE')
if __name__=='__main__': raise SystemExit(main())
