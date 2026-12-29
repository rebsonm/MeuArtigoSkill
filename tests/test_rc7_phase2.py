"""Phase 2 regressions against pinned public corpus and synthetic negative controls."""
import argparse, csv, hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import consult_live_methodology as live
import consult_full_library as lib
import consult_github_methodology as gh
import methodology_rank as rank
import methodology_receipt as receipt
from methodology_snapshot import PINNED_CORPUS,CATALOG_SHA256
from rc6_guard import check
from test_rc6_candidate import base
from bibliographic_connectors import SearchOutcome
from bibliographic_workflow import export_staging

def fetch(ref,path,cap):
    assert ref==PINNED_CORPUS
    raw=(ROOT/path).read_bytes()
    if len(raw)>cap: raise ValueError("cap")
    return raw

def actual(q):
    return live.query(q,ref=PINNED_CORPUS,card_fetch=fetch,pdf_fetch=fetch,registry_fetch=fetch)

class Phase2(unittest.TestCase):
    def test_manifest(self):
        m=json.loads((ROOT/'knowledge/methodology/retrieval_manifest.json').read_text())
        self.assertEqual(m['pinned_corpus'],PINNED_CORPUS)
        self.assertEqual(m['catalogs'],CATALOG_SHA256)
        rows=[dict(zip(m['columns'],v)) for v in m['records']]
        self.assertEqual(len(rows),700)
        self.assertEqual(len({x['id'] for x in rows}),700)
        self.assertEqual([x['id'] for x in rows if x['disposition']=='EXCLUIDO_COM_JUSTIFICATIVA'],['SRC-0385'])
        for r in rows:
            self.assertEqual(hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest(),r['sha256'])

    def test_stable_ids(self):
        rows=lib.load(PINNED_CORPUS,fetch)
        first=[x for x in rows if x['id']=='EC-0001'][0]
        self.assertEqual(first['canonical_id'],'EDITORIAL:reviews')
        self.assertEqual(lib.select(rows,card_id='EDITORIAL:reviews')[0]['id'],'EC-0001')
        self.assertEqual(lib.select(rows,card_id='SRC-0385'),[])
        self.assertEqual(len(lib.select(rows,card_id='SRC-0385',mode='audit')),1)

    def test_pins(self):
        self.assertEqual(gh.DEFAULT_REF,PINNED_CORPUS)
        self.assertEqual(live.FALLBACK_SNAPSHOT,PINNED_CORPUS)
        self.assertEqual(live.registry.DEFAULT_REF,PINNED_CORPUS)

    def test_budget_calls(self):
        b=live.RetrievalBudget('a'*40,max_calls=1,max_bytes=10)
        f=b.wrap(lambda ref,path,cap:b'abc')
        self.assertEqual(f('a'*40,'x',10),b'abc')
        with self.assertRaises(ValueError):f('a'*40,'x',10)

    def test_pin_tamper(self):
        b=live.RetrievalBudget(PINNED_CORPUS)
        f=b.wrap(lambda ref,path,cap:b'tampered')
        with self.assertRaisesRegex(ValueError,'DIGEST'): f(PINNED_CORPUS,gh.INDEX_PATH,100)

    def test_context_diversity(self):
        result=gh.query('thematic analysis',ref=PINNED_CORPUS,top=3,max_chars=1200,fetch=fetch)
        self.assertGreaterEqual(len(result['hits']),2)
        self.assertLessEqual(sum(len(h['excerpt']) for h in result['hits']),1200)
        self.assertTrue(all(h['mandatory_limitation'] and h['canonical_id'] for h in result['hits']))

    def test_actual_lookup(self):
        result=actual('qualitative case study')
        r=receipt.build('qualitative case study','DESIGN_CHANGE',result)
        self.assertTrue(receipt.validate(r))
        self.assertFalse(r['claims_full_text_read'])
        self.assertFalse(r['scientific_gate_approved'])
        self.assertEqual(r['application_status'],'NOT_ASSESSED')
        self.assertTrue(r['hits'])
        self.assertTrue(all(h['sha256'] and h['commit']==PINNED_CORPUS for h in r['hits']))

    def test_excluded_no_match(self):
        r=actual('SRC-0385')
        self.assertEqual(r['status'],'NO_MATCH')

    def test_no_match_and_failure(self):
        r=actual('repair a leaking kitchen faucet')
        self.assertEqual(r['status'],'NO_MATCH')
        self.assertTrue(receipt.validate(receipt.build('repair a leaking kitchen faucet','FIRST_METHOD_QUESTION',r)))
        fail=lambda *args: (_ for _ in ()).throw(OSError('offline'))
        x=live.query('case study',ref=PINNED_CORPUS,card_fetch=fail,pdf_fetch=fail,registry_fetch=fail)
        self.assertEqual(x['status'],'PARTIAL_OR_UNAVAILABLE')
        self.assertTrue(receipt.validate(receipt.build('case study','FIRST_METHOD_QUESTION',x)))

    def test_guard_trigger(self):
        s=dict(base(),methodology_trigger='DESIGN_CHANGE')
        self.assertIn('METHODOLOGY_LOOKUP_RECEIPT_REQUIRED',check(s)['issues'])
        s['methodology_receipt']=receipt.build('qualitative case study','DESIGN_CHANGE',actual('qualitative case study'))
        self.assertEqual(check(s)['status'],'CHECKS_PASS')
        s['methodology_applied']=True
        self.assertIn('METHODOLOGY_APPLICATION_NOT_TRACED',check(s)['issues'])

    def test_explicit_native_fallback(self):
        s=dict(base(),methodology_trigger='DESIGN_CHANGE',methodology_fallback=dict(status='NOT_RUN',capability_blocker='No authorized connector',foundation_reference='methodological-foundations.md',trigger='DESIGN_CHANGE'))
        r=check(s)
        self.assertEqual(r['status'],'CHECKS_PASS')
        self.assertIn('METHODOLOGY_LOOKUP_NOT_RUN',r['warnings'])

    def test_trace_receipt_binding(self):
        from trace_execution import run_script, MGMT, trace_rows
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/MGMT).mkdir()
            (root/MGMT/'PROJECT_CONFIG.json').write_text(json.dumps(dict(storage_mode='WORK_FALLBACK',fallback_authorized=True)))
            rel=MGMT+'/method_lookup.json'
            q='qualitative case study'; trig='DESIGN_CHANGE'
            args=argparse.Namespace(project=str(root),script='consult_live_methodology.py',script_args=['--question',q,'--trigger',trig,'--receipt-output',rel],outputs=[rel],inputs=[],stage='02',cada_id='',action='DECLARED',summary='Generic method lookup',materiality='ASSISTIVE')
            def simulated(*a,**kw):
                (root/rel).write_text(json.dumps(receipt.build(q,trig,actual(q))))
                return subprocess.CompletedProcess(a[0],0,b'synthetic subprocess',b'')
            with patch('trace_execution.subprocess.run',side_effect=simulated):
                self.assertEqual(run_script(args),0)
            self.assertEqual(trace_rows(root)[0]['Action_type'],'METHODOLOGY_LOOKUP_ATTEMPT')
            self.assertEqual(trace_rows(root)[0]['Status'],'CONFIRMED')
            with self.assertRaises(ValueError):run_script(args)

    def test_forged_receipt(self):
        self.assertFalse(receipt.validate({'trigger':[]}))
        r=receipt.build('case study','DESIGN_CHANGE',actual('case study'))
        r['claims_full_text_read']=True
        self.assertFalse(receipt.validate(r))

    def test_benchmark_rejection(self):
        data=json.loads((ROOT/'benchmarks/rc7/method_retrieval_results.json').read_text())
        self.assertEqual(data['query_count'],60)
        self.assertFalse(data['default_promotion'])
        self.assertFalse(data['meets_proposed_gate'])

    def test_hybrid_is_opt_in(self):
        docs=gh._catalog((ROOT/gh.INDEX_PATH).read_bytes())
        self.assertFalse(rank.rank('cook a chocolate cake',docs,gh._relevance))
        self.assertTrue(rank.rank('análise temática reflexiva',docs,gh._relevance))
        result=gh.query('análise temática reflexiva',ref=PINNED_CORPUS,fetch=fetch)
        self.assertEqual(result['retrieval_mode'],'GITHUB_METADATA_LEXICAL')

    def test_counterevidence_intent(self):
        with tempfile.TemporaryDirectory() as tmp:
            outcome=SearchOutcome(provider='crossref',query='method limitations',status='COMPLETE',search_intent='COUNTER_EVIDENCE')
            r=export_staging(None,Path(tmp),outcome)
            self.assertEqual(r['search_intent'],'COUNTER_EVIDENCE')
            self.assertEqual(r['coverage_scope'],'BOUNDED_PROVIDER_RESPONSE_NOT_EXHAUSTIVE_LITERATURE')

if __name__=='__main__':unittest.main()
