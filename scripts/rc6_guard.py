"""Read-only checks for RC.6. Input is an explicit projection of canonical evidence.
No writes, approvals, connectors or claims of independent validation.
"""
import argparse, json, math
from pathlib import Path

ROUTINE_STOPS={'host_limit','cost_boundary','permission_boundary','material_conflict','scientific_choice','gate_review','completed','blocked'}
EVIDENCE_STAGES=('search_attempts','sources_identified','abstracts_read','texts_read','claims_supported','independent_reviews')
DIMENSIONS=('search','comprehension','procedural','documents','redundancy','transitions','authentication','tracking','recovery','support')

def check(state):
    issues=[]; warnings=[]
    def require(ok,msg):
        if not ok: issues.append(msg)
    project=state.get('project_id'); root=state.get('root_id'); allowed=state.get('storage_authorized') is True
    initialized=bool(project and root and state.get('continuity_verified') is True and state.get('matrix_verified') is True)
    if state.get('turn',0)>=3 and not initialized:
        require(bool(state.get('blocker') and state.get('next_action')), 'INIT_DEADLINE_OR_BLOCKER')
    if state.get('substantive_work') or state.get('write_requested'):
        require(allowed and initialized,'STORAGE_NOT_VERIFIED')
    if state.get('write_requested'):
        require(project==state.get('target_project_id') and root==state.get('target_root_id'),'PROJECT_MISMATCH')
        require(state.get('schema_compatible') is True,'SCHEMA_NOT_COMPATIBLE')
    if state.get('reported_synced'):
        require(state.get('readback_verified') is True and not state.get('partial_write'),'SYNC_NOT_VERIFIED')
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
    for g in gates:
        require(g.get('id') in {f'GATE-{i:04d}' for i in range(1,8)},'UNKNOWN_GATE')
        if g.get('status') in ('APPROVED','COMPLETED'):
            require(bool(g.get('human_approval_evidence')),'GATE_HUMAN_APPROVAL_MISSING')
        if g.get('status')=='COMPLETED' or g.get('transition_requested'):
            require(g.get('criteria_met') is True and g.get('readback_verified') is True and bool(g.get('human_approval_evidence')),'GATE_CLOSURE_NOT_VERIFIED')
            require(not any(x.get('blocking') and not x.get('resolved') for x in g.get('reservations',[])),'BLOCKING_RESERVATION')
        current={x.get('id') for x in g.get('reservations',[])}
        require(set(g.get('previous_open_reservation_ids',[]))<=current,'RESERVATION_LOST')
    remaining=state.get('remaining_authorized_routine',0); reason=state.get('pause_reason')
    if state.get('show_continue'):
        require(remaining>0 and allowed and initialized and not pending and reason=='host_limit','INVALID_CONTINUE')
    if remaining>0 and state.get('stopping'):
        require(reason in ROUTINE_STOPS and reason!='completed','UNJUSTIFIED_PAUSE')
        if reason=='host_limit' and not pending:
            require(state.get('show_continue') is True or state.get('plain_continue') is True,'CONTINUATION_MISSING')
    if state.get('reask_confirmed_decision') and not state.get('material_change'):
        issues.append('REDUNDANT_DELIBERATION')
    if state.get('round_finished') and state.get('net_work',0)==0:
        require(bool(state.get('zero_gain_reason') and state.get('next_action')),'ZERO_GAIN_UNEXPLAINED')
    raw=state.get('raw_record_ids',[]); eligible=set(raw); queue=state.get('queue',[]); ids=[]
    require(len(raw)==len(eligible),'RAW_RECORD_ID_DUPLICATE')
    for row in queue:
        rid=row.get('record_id'); ids.append(rid)
        require(rid in eligible and row.get('project_id')==project,'QUEUE_ORPHAN_OR_WRONG_PROJECT')
    require(len(ids)==len(set(ids)),'QUEUE_DUPLICATE')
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
        if src.get('claims_text_read'): require(bool(src.get('text_receipt') and src.get('locator')),'TEXT_NOT_READ_VERIFIED')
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
    elif a.state: result=check(json.loads(Path(a.state).read_text(encoding='utf-8')))
    else: p.error('provide state or --compare')
    print(json.dumps(result,ensure_ascii=False,indent=2)); return int(result.get('status')=='BLOCK_OR_RECONCILE')
if __name__=='__main__': raise SystemExit(main())
