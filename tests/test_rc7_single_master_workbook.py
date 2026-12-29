"""Single-workbook regression tests; disposable data only, no Drive or approvals."""
import contextlib
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import init_project
import matrix_workspace as mx
from transaction_coordinator import project_binding, project_write_lock
from scientific_context import graph
from next_step_router import resolve
from native_chat_dashboard import panel


class SingleMaster(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.root=self.base/f'ARTIGO_Fixture_{init_project.date.today().year}'
        self.args=['--path',str(self.base),'--name','Fixture','--problem','Fictional question',
                   '--storage-mode','WORK_FALLBACK','--fallback-authorized-by','Fixture author']
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(init_project.main(self.args),0)
        self.workbook=mx.workbook_path(self.root)
    def stage(self,name='stage'):
        path=self.base/name; mx.prepare(self.root,path); return path,path/'project'
    def add_row(self,work,rel,changes):
        with (work/rel).open('a',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=mx.schema()[rel]); writer.writerow(changes)
    def test_default_has_exactly_one_matrix_and_all_scientific_registers(self):
        report=mx.verify(self.root); self.assertEqual(report['sheets'],21)
        self.assertEqual(report['registers'],20)
        self.assertFalse(list((self.root/mx.MGMT).glob('*.csv')))
        self.assertEqual(len(mx.read_workbook(self.workbook)[mx.MGMT+'/18_Human_Validation_Gates.csv']),7)
        self.assertTrue(all(row[10]=='PENDING' for row in mx.read_workbook(self.workbook)[mx.MGMT+'/18_Human_Validation_Gates.csv']))
        self.assertIn('06_Journal_Dialogue',report['row_counts']);self.assertIn('07_Normative_Corpus',report['row_counts'])
        before=mx.digest(self.workbook)
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(init_project.main(self.args),0)
        self.assertEqual(mx.digest(self.workbook),before)
    def test_direct_readonly_resume_does_not_publish_csv(self):
        before=mx.inventory(self.root)
        self.assertEqual(resolve(self.root)['next_task_id'],'CADA-0002')
        self.assertEqual(panel(self.root)['gates']['registered_total'],7)
        graph(self.root,anchor='CADA-0002')
        self.assertEqual(mx.inventory(self.root),before)
    def test_real_decision_script_roundtrip_and_reopen(self):
        stage,work=self.stage()
        subprocess.run([sys.executable,str(ROOT/'scripts/governance_events.py'),'decision',str(work),'--type','METHOD','--question','Fixture question','--decision','Unapproved fixture'],check=True,capture_output=True)
        rel=mx.MGMT+'/02_Search_Log.csv'
        self.add_row(work,rel,{'Search_ID':'SEARCH-0001','Literal_query':'=1+1,\n"literal"','Records_found':'0007'})
        report=mx.commit(self.root,stage); self.assertEqual(report['status'],'COMMITTED_LOCAL_XLSX')
        data=mx.read_workbook(self.workbook); self.assertEqual(data[rel][0][4],'=1+1,\n"literal"');self.assertEqual(data[rel][0][6],'0007')
        self.assertEqual(data[mx.MGMT+'/17_Decision_Log.csv'][0][13],'PROPOSED')
        self.assertFalse(list((self.root/mx.MGMT).glob('*.csv')))
        _, second=self.stage('second'); self.assertEqual(mx.read_registers(second),data)
        self.assertEqual(project_binding(work),project_binding(second));self.assertEqual(project_binding(work),project_binding(self.root))
        self.assertEqual(graph(work,anchor='DEC-0001')['local_project_binding'],graph(second,anchor='DEC-0001')['local_project_binding'])
    def test_snapshot_freezes_current_workbook_and_project_relative_paths(self):
        stage,work=self.stage(); rel=mx.MGMT+'/02_Search_Log.csv'
        self.add_row(work,rel,{'Search_ID':'SEARCH-0001','Literal_query':'fictional'})
        subprocess.run([sys.executable,str(ROOT/'scripts/create_snapshot.py'),str(work),'--milestone','Fixture checkpoint'],check=True,capture_output=True)
        mx.commit(self.root,stage)
        data=mx.read_workbook(self.workbook)
        snap=data[mx.MGMT+'/19_Snapshots.csv'][0]
        self.assertFalse(Path(snap[9]).is_absolute())
        self.assertTrue((self.root/snap[10]).is_file())
        frozen=self.root/snap[9]/'payload'/mx.MGMT/self.workbook.name
        self.assertEqual(mx.read_workbook(frozen)[rel],data[rel])
        self.assertFalse(list((self.root/mx.MGMT).glob('*.csv')))
    def test_stale_baseline_and_duplicate_active_authority_block(self):
        stage,work=self.stage(); cont=self.root/mx.MGMT/'CONTINUIDADE.md'; cont.write_text(cont.read_text()+'\nNew outside edit\n')
        with self.assertRaisesRegex(ValueError,'STALE_PROJECT_BASELINE'): mx.commit(self.root,stage)
        rel=next(iter(mx.schema())); (self.root/rel).write_text('duplicate')
        with self.assertRaisesRegex(ValueError,'DUPLICATE_ACTIVE_REGISTER'): mx.verify(self.root)
    def test_direct_legacy_write_rejected(self):
        with self.assertRaisesRegex(ValueError,'XLSX_MASTER_REQUIRES_PRIVATE_MATRIX_PROJECTION'):
            with project_write_lock(self.root): pass
    def test_changed_identity_and_unsafe_deletion_rejected(self):
        stage,work=self.stage(); p=work/mx.MGMT/'PROJECT_CONFIG.json'; c=json.loads(p.read_text());c['project_name']='different';p.write_text(json.dumps(c))
        with self.assertRaisesRegex(ValueError,'STAGED_PROJECT_IDENTITY_CHANGED'): mx.commit(self.root,stage)
        stage2,work2=self.stage('other');(work2/mx.MGMT/'CONTINUIDADE.md').unlink()
        with self.assertRaisesRegex(ValueError,'DELETION_REQUIRES_REVIEW'): mx.commit(self.root,stage2)
    def test_rollback_includes_non_tabular_artifacts(self):
        stage,work=self.stage(); before=mx.inventory(self.root)
        self.add_row(work,mx.MGMT+'/02_Search_Log.csv',{'Search_ID':'SEARCH-0001','Literal_query':'fictional'})
        cont=work/mx.MGMT/'CONTINUIDADE.md';cont.write_text(cont.read_text()+'\nFixture update\n')
        actual=mx.atomic_copy; calls=0
        def fail_once(source,target):
            nonlocal calls
            calls+=1
            if calls==2: raise OSError('simulated write failure')
            return actual(source,target)
        with patch.object(mx,'atomic_copy',side_effect=fail_once):
            with self.assertRaisesRegex(OSError,'simulated'): mx.commit(self.root,stage)
        self.assertEqual(mx.inventory(self.root),before);mx.verify(self.root)
    def test_missing_engine_blocks_new_project_without_csv_fallback(self):
        new=self.args.copy();new[new.index('Fixture')]='Other'
        with patch.object(mx,'engine',side_effect=ValueError('XLSX_ENGINE_UNAVAILABLE')),contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(init_project.main(new),2)
        self.assertEqual(len(list(self.base.glob('ARTIGO_*'))),1)
    def test_register_invalid_header_blocks_commit(self):
        stage,work=self.stage();before=mx.digest(self.workbook)
        (work/mx.MGMT/'17_Decision_Log.csv').write_text('bad,header\n')
        with self.assertRaisesRegex(ValueError,'REGISTER_SCHEMA_MISMATCH'): mx.commit(self.root,stage)
        self.assertEqual(mx.digest(self.workbook),before)

if __name__=='__main__': unittest.main()
