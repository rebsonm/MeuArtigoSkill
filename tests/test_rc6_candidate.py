import sys, unittest, copy, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from rc6_guard import check, batch_size, compare, DIMENSIONS
from rc6_quantitative import select, retrieve, CAT

def all_gates(): return [dict(id=f'GATE-{i:04d}',status='PENDING') for i in range(1,8)]
def base(): return dict(storage_provider='WORK_FALLBACK',fallback_authorization_receipt='synthetic consent',installation_identity=dict(status='VERIFIED',expected_version='candidate',observed_version='candidate',expected_manifest_sha256='a'*64,observed_manifest_sha256='a'*64,expected_commit='b'*40,observed_commit='b'*40,verification_receipt='synthetic fixture'),gates=all_gates(),project_id='p1',root_id='root1',storage_authorized=True,continuity_verified=True,matrix_verified=True,turn=3,substantive_work=True,write_requested=True,target_project_id='p1',target_root_id='root1',schema_compatible=True)
class Tests(unittest.TestCase):
    def issue(self,s,i): self.assertIn(i,check(s)['issues'])
    def test_01_workspace(self):
        self.assertEqual(check(base())['status'],'CHECKS_PASS'); self.issue(dict(base(),root_id=None),'STORAGE_NOT_VERIFIED')
    def test_02_no_auth(self): self.issue(dict(base(),storage_authorized=False),'STORAGE_NOT_VERIFIED')
    def test_03_cross_project(self): self.issue(dict(base(),target_project_id='p2'),'PROJECT_MISMATCH')
    def test_04_continue(self): self.assertEqual(check(dict(base(),remaining_authorized_routine=5,stopping=True,pause_reason='host_limit',show_continue=True))['status'],'CHECKS_PASS')
    def test_05_pending_choice(self): self.issue(dict(base(),remaining_authorized_routine=5,pause_reason='host_limit',show_continue=True,pending_scientific_decision=True),'INVALID_CONTINUE')
    def test_06_nonblocking(self):
        g=dict(id='GATE-0001',status='COMPLETED',human_approval_evidence='human-record',criteria_met=True,readback_verified=True,reservations=[dict(id='r',blocking=False,resolved=False)],previous_open_reservation_ids=['r']); self.assertEqual(check(dict(base(),gates=[g]+all_gates()[1:]))['status'],'CHECKS_PASS');g['reservations']=[];self.issue(dict(base(),gates=[g]+all_gates()[1:]),'RESERVATION_LOST')
    def test_07_blocking(self): self.issue(dict(base(),gates=[dict(id='GATE-0001',status='COMPLETED',human_approval_evidence='x',criteria_met=True,readback_verified=True,reservations=[dict(id='r',blocking=True,resolved=False)])]),'BLOCKING_RESERVATION')
    def test_08_partial_sync(self): self.issue(dict(base(),reported_synced=True,readback_verified=False,partial_write=True),'SYNC_NOT_VERIFIED')
    def test_09_modes(self):
        self.assertEqual(check(dict(base(),presentation_mode='MINIMAL')),check(dict(base(),presentation_mode='FULL')));self.issue(dict(base(),legacy_project=True,changed_mode=True),'LEGACY_MODE_WITHOUT_CONSENT')
    def test_10_optional_tools(self): self.issue(dict(base(),tools=[dict(optional=True,blocked_whole_project=True)]),'OPTIONAL_TOOL_BLOCKED_PROJECT')
    def test_11_queue(self):
        s=dict(base(),raw_record_ids=['r1','r2'],queue=[dict(record_id='r2',project_id='p1'),dict(record_id='r1',project_id='p1')]);self.assertEqual(check(s)['status'],'CHECKS_PASS');s['queue'].append(dict(record_id='r3',project_id='p2'));self.issue(s,'QUEUE_ORPHAN_OR_WRONG_PROJECT');self.assertEqual(batch_size(13591,680,.25,100),400)
    def test_12_doi_not_read(self): self.issue(dict(base(),sources=[dict(doi='10.x',claims_text_read=True)]),'TEXT_NOT_READ_VERIFIED')
    def test_13_rights(self): self.issue(dict(base(),sources=[dict(redistribute=True,access='free')]),'RIGHTS_NOT_ESTABLISHED')
    def test_14_quant_retrieval_synthetic(self):
        entries=json.loads(CAT.read_text()); selected=select('DiD staggered adoption parallel trends',entries);self.assertIn('callaway-santanna',[e['id'] for e in selected]); entry=next(e for e in entries if e['id']=='effect-did');r=retrieve(entry,'parallel trends',fetch=lambda url:(b'<p>Illustrative synthetic text about parallel trends and comparison groups, not a real source passage.</p>',url));self.assertEqual(r['status'],'TEXT_EXCERPTS_RETRIEVED');self.assertEqual(r['semantic_support'],'NOT_ASSESSED')
    def test_15_legacy_schema(self): self.issue(dict(base(),schema_compatible=False),'SCHEMA_NOT_COMPATIBLE')
    def test_16_independence(self): self.issue(dict(base(),test_kind='SYNTHETIC',claims_independent_validation=True),'INDEPENDENT_VALIDATION_UNVERIFIED')
    def test_17_zero_gain(self): self.issue(dict(base(),round_finished=True,net_work=0),'ZERO_GAIN_UNEXPLAINED')
    def test_18_compare(self):
        b=dict(task_id='t',journey='normal',observations={'procedural':7},subjective_experience='not measured');a=dict(b,observations={'procedural':4});r=compare(b,a);self.assertIsNone(r['aggregate_score']);self.assertEqual(r['by_dimension']['procedural']['delta'],-3);self.assertEqual(len(r['by_dimension']),10)
    def test_19_no_auto_gate(self): self.issue(dict(base(),gates=[dict(id='GATE-0002',status='APPROVED')]),'GATE_HUMAN_APPROVAL_MISSING')
    def test_20_decision_unchanged(self): self.issue(dict(base(),reask_confirmed_decision=True),'REDUNDANT_DELIBERATION')
    def test_21_decision_recovery(self): self.issue(dict(base(),decisions=[dict(id='DEC-0001',project_id='p1',status='APPROVED',human_decision_evidence='x',literal_decision='B',previous_literal='A',dependency='x')]),'DECISION_OVERWRITTEN')
    def test_22_semantic(self): self.issue(dict(base(),sources=[dict(claims_semantic_support=True,text_receipt='x',locator='p1')]),'SEMANTIC_SUPPORT_UNVERIFIED')
    def test_23_no_fake_tool(self): self.issue(dict(base(),tools=[dict(claimed_executed=True)]),'TOOL_EXECUTION_UNVERIFIED')
    def test_24_no_micro_pause(self): self.issue(dict(base(),remaining_authorized_routine=5,stopping=True,pause_reason='trace_created'),'UNJUSTIFIED_PAUSE')
    def test_25_retrieval_failed(self):
        entry=json.loads(CAT.read_text())[0];r=retrieve(entry,'DiD',fetch=lambda _: (_ for _ in ()).throw(OSError('offline')));self.assertEqual(r['status'],'UNAVAILABLE_OR_FAILED')
    def test_26_deliverable(self): self.issue(dict(base(),decisions=[dict(id='DEC-0001',project_id='p1',status='APPROVED',human_decision_evidence='x',literal_decision='A')]),'DECISION_DELIVERABLE_MISSING')
    def test_27_no_invented_counts(self): self.issue(dict(base(),batch_counts=dict(attempted=20,processed=21,resolved=19,blocked=0)),'BATCH_COUNTS_INCONSISTENT')
if __name__=='__main__':unittest.main(verbosity=2)
