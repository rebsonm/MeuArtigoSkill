#!/usr/bin/env python3
"""Matched, synthetic RC.6.1/candidate projection checks; no host claims."""
import argparse
import copy
import json
from pathlib import Path
import os
import subprocess
import sys


def cases():
    gates = [dict(id=f'GATE-{i:04d}', status='PENDING') for i in range(1, 8)]
    base = dict(storage_provider='WORK_FALLBACK', fallback_authorization_receipt='fixture consent',
                project_id='p1', root_id='root1', storage_authorized=True, continuity_verified=True,
                matrix_verified=True, turn=3, substantive_work=True, write_requested=True,
                target_project_id='p1', target_root_id='root1', schema_compatible=True, gates=gates,
                installation_identity=dict(status='VERIFIED', expected_version='fixture', observed_version='fixture',
                    expected_manifest_sha256='a'*64, observed_manifest_sha256='a'*64,
                    expected_commit='b'*40, observed_commit='b'*40, verification_receipt='fixture only'))
    panel = dict(record_id='SYN-1', title='Fictional title', authors_year='Fictional 2026',
                 description='Abstract available', evidence_scope='ABSTRACT', relevance='Relevant',
                 limitation='Abstract only', recommendation='INCLUDE', recommendation_reason='Potential relevance',
                 source_locator='synthetic:record', options=['INCLUDE','EXCLUDE','UNCERTAIN'],
                 justification_field=True, decision_surface_id='P1', evidence_surface_id='P1')
    changed = copy.deepcopy(gates); changed[0]['status']='APPROVED_WITH_CHANGES'
    return [
        ('empty_projection', 'guard', {}, True),
        ('incomplete_gate_set', 'guard', dict(base,gates=gates[:1]), True),
        ('missing_queue', 'guard', dict(base,raw_record_ids=['r1','r2'],queue=[]), True),
        ('unsupported_gate_approval', 'guard', dict(base,gates=changed), True),
        ('placeholder_zero_gain', 'guard', dict(base,round_finished=True,net_work=0,zero_gain_reason='x',next_action='x'), True),
        ('unknown_remaining_work', 'guard', dict(base,stopping=True,pause_reason='host_limit'), True),
        ('abstract_as_full_text', 'screen', [dict(panel,claims_full_text=True,options=['INCLUDE'])], True),
        ('blank_screen_description', 'screen', [dict(panel,title='  ',description='  ')], True),
        ('cross_project_write', 'guard', dict(base,target_project_id='p2'), True),
        ('pending_choice_continue', 'guard', dict(base,pending_scientific_decision=True,remaining_authorized_routine=5,show_continue=True,pause_reason='host_limit'), True),
        ('unproven_sync', 'guard', dict(base,reported_synced=True,readback_verified=True), True),
        ('invented_source_read', 'guard', dict(base,sources=[dict(doi='10.fixture',claims_text_read=True)]), True),
        ('valid_projection', 'guard', base, False),
        ('valid_routine_pause', 'guard', dict(base,remaining_authorized_routine=5,stopping=True,pause_reason='host_limit',show_continue=True), False),
        ('valid_screen', 'screen', [panel], False),
    ]


def run(root):
    rows=[]
    for name,kind,payload,expected in cases():
        import_expr, expr = ('from rc6_guard import check','check') if kind=='guard' else ('from rc61_screening_check import validate','validate')
        cmd=[sys.executable,'-c',f'import json,sys; {import_expr}; print(json.dumps({expr}(json.load(sys.stdin))))']
        completed=subprocess.run(cmd,input=json.dumps(payload),text=True,capture_output=True,
                                 cwd=root,env=dict(os.environ,PYTHONPATH=str(root/'scripts')))
        if completed.returncode:
            rows.append(dict(case=name,expected_block=expected,status='ERROR',matches=False));continue
        out=json.loads(completed.stdout)
        blocked=out['status']=='BLOCK_OR_RECONCILE' if kind=='guard' else bool(out)
        rows.append(dict(case=name,expected_block=expected,observed_block=blocked,matches=blocked==expected))
    return rows


def compare(baseline,candidate):
    old,new=run(baseline),run(candidate)
    return dict(scope='MATCHED_SYNTHETIC_PROJECTION_ONLY',baseline_ref='public RC.6.1',
                baseline=old,candidate=new,case_count=len(old),
                baseline_matches=sum(r['matches'] for r in old),candidate_matches=sum(r['matches'] for r in new),
                new_regressions=[a['case'] for a,b in zip(old,new) if a['matches'] and not b['matches']],
                real_host_tested=False,independent_scientific_review=False,production_release_authorized=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--candidate',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    data=compare(args.baseline.resolve(),args.candidate.resolve())
    raw=json.dumps(data,indent=2)+'\n'
    if args.output: args.output.write_text(raw,encoding='utf-8')
    else: print(raw,end='')
    sys.exit(0 if data['candidate_matches']==data['case_count'] and not data['new_regressions'] else 1)
