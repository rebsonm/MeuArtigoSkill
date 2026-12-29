"""Synthetic fail-closed regressions, not host or scientific validation."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from rc6_guard import check
from rc61_screening_check import validate
from drive_hierarchy_policy import validate as hierarchy
from transaction_coordinator import MGMT, project_write_lock
from test_rc6_candidate import base, all_gates
from test_drive_hierarchy_policy import good
from test_rc61_screening import panel

class Phase1(unittest.TestCase):
    def reject(self, state, code):
        result=check(state)
        self.assertEqual(result['status'],'BLOCK_OR_RECONCILE')
        self.assertIn(code,result['issues'])

    def test_empty(self):
        self.reject({},'INITIALIZATION_INCOMPLETE')

    def test_gate_set(self):
        self.reject(dict(base(),gates=all_gates()[:1]),'SEVEN_GATES_REQUIRED')

    def test_queue_missing(self):
        self.reject(dict(base(),raw_record_ids=['r1','r2'],queue=[]),'QUEUE_COVERAGE_INCOMPLETE')

    def test_queue_disposition(self):
        s=dict(base(),raw_record_ids=['r1','r2'],queue=[dict(record_id='r1',project_id='p1')],
               record_dispositions=[dict(record_id='r2',project_id='p1',status='DUPLICATE',duplicate_of='r1',reason='Same normalized DOI',evidence='dedupe ledger row')])
        self.assertEqual(check(s)['status'],'CHECKS_PASS')
        s['record_dispositions'][0]['duplicate_of']='absent'
        self.reject(s,'INVALID_RECORD_DISPOSITION')

    def test_approval_with_changes(self):
        for status in ('APPROVED_WITH_CHANGES','APPROVED_WITH_CAVEATS','NOT_APPLICABLE','REJECTED'):
            gates=all_gates(); gates[0]['status']=status
            self.reject(dict(base(),gates=gates),'GATE_HUMAN_APPROVAL_MISSING')

    def test_zero_work(self):
        self.reject(dict(base(),round_finished=True,net_work=0,zero_gain_reason='x',next_action='x'),'ZERO_GAIN_UNEXPLAINED')
        s=dict(base(),round_finished=True,net_work=0,zero_gain_reason='Provider denied access to requested source',zero_gain_reason_code='ACCESS',zero_gain_evidence='Access attempt receipt',next_action='Recover source through authorized library')
        self.assertEqual(check(s)['status'],'CHECKS_PASS')

    def test_stopping_without_count(self):
        self.reject(dict(base(),stopping=True,pause_reason='host_limit'),'REMAINING_WORK_UNKNOWN')

    def test_screening(self):
        self.assertFalse(validate([panel()]))
        for updates in (dict(claims_full_text=True),dict(options=['BORDERLINE']),dict(title='  '),dict(options=[{}]),dict(description=[])):
            self.assertTrue(validate([dict(panel(),**updates)]))

    def test_malformed(self):
        for s in (None,[],dict(base(),gates={}),dict(base(),turn=True),dict(base(),net_work=-1),dict(base(),raw_record_ids=[{}])):
            self.reject(s,'PROJECTION_SHAPE_INVALID')

    def test_sync(self):
        s=dict(base(),reported_synced=True,readback_verified=True,partial_write=False)
        self.reject(s,'SYNC_NOT_VERIFIED')
        s['sync_receipt']=dict(project_id='p1',root_id='root1',provider='WORK_FALLBACK',artifact_id='file1',version='rev1',write_reference='fixture write',readback_reference='fixture read')
        self.assertEqual(check(s)['status'],'CHECKS_PASS')
        s['sync_receipt']['root_id']='other'
        self.reject(s,'SYNC_NOT_VERIFIED')

    def test_identity(self):
        s=base(); del s['installation_identity']
        self.reject(s,'INSTALLATION_IDENTITY_NOT_VERIFIED')
        s=base(); s['installation_identity']['observed_commit']='c'*40
        self.reject(s,'INSTALLATION_IDENTITY_NOT_VERIFIED')

    def test_drive_legacy(self):
        s=good(); s['project_folder']['parent_id']='legacyParent001'
        s['legacy_authorization']=dict(existing_project=True,operation='RESUME_EXISTING',project_folder_id=s['project_folder']['id'],parent_id='legacyParent001',human_authorization_receipt='fixture human authorization')
        self.assertTrue(hierarchy(s)['legacy_existing_project_exception'])
        s['legacy_authorization']['operation']='CREATE'
        self.assertEqual(hierarchy(s)['status'],'BLOCK_OR_RECONCILE')

    def test_drive_counts(self):
        for missing in ('duplicate_meuartigo_folders','project_duplicate_count'):
            s=good(); del s[missing]
            self.assertEqual(hierarchy(s)['status'],'BLOCK_OR_RECONCILE')
            s=good(); s[missing]=False
            self.assertEqual(hierarchy(s)['status'],'BLOCK_OR_RECONCILE')

    def test_concurrent_local_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/MGMT).mkdir()
            script="from transaction_coordinator import project_write_lock; import sys; from pathlib import Path;\nwith project_write_lock(Path(sys.argv[1])): print('acquired')"
            env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'scripts'))
            with project_write_lock(root):
                with project_write_lock(root):
                    child=subprocess.run([sys.executable,'-c',script,str(root)],env=env,capture_output=True,text=True)
                    self.assertNotEqual(child.returncode,0)
                    self.assertIn('LOCAL_RESEARCH_WRITE_IN_PROGRESS',child.stderr)
            child=subprocess.run([sys.executable,'-c',script,str(root)],env=env,capture_output=True,text=True)
            self.assertEqual(child.returncode,0,child.stderr)

if __name__=='__main__': unittest.main()
