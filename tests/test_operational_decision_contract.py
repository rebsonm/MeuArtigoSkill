"""Synthetic interaction contract checks. No host rendering or research project writes."""
import copy
import unittest
from test_rc6_candidate import base
from rc6_guard import check

def menu(mode='NATIVE'):
    return dict(project_id='p1',root_id='root1',action_code='REVIEW_SYNTHETIC_CHOICE',
                question='Which synthetic method fits?',context_reference='fixture:protocol',
                options=[dict(id=k,label='Option '+k,pros='Benefit '+k,cons='Limitation '+k,
                              next_action='Next '+k) for k in 'ABCD'],
                recommended='A',recommendation_reason='Fits the fixture with a tradeoff.',
                initial_selection=None,auto_submit=False,gate_approval=False,mode=mode,
                single_select=True,d_editable=True,d_always_visible=True,d_typing_selects_d=True,
                explicit_submit=True,submit_disabled_until_valid=True,native_limitation='Fixture host lacks controls',
                d_free_text=True,explicit_chat_submission=True)

def pending(**kw):
    state=dict(base(),pending_scientific_decision=True,stopping=True,
               remaining_authorized_routine=0,pause_reason='scientific_choice')
    state.update(kw)
    return state

class DecisionContract(unittest.TestCase):
    def issue(self,state,code):
        result=check(state)
        self.assertEqual(result['status'],'BLOCK_OR_RECONCILE')
        self.assertIn(code,result['issues'])
    def test_missing_menu(self):
        self.issue(pending(),'DECISION_SURFACE_MISSING')
    def test_three_options(self):
        m=menu();m['options'].pop()
        self.issue(pending(decision_surface=m),'DECISION_OPTIONS_INCOMPLETE')
    def test_plain_continue_cannot_bypass(self):
        self.issue(pending(plain_continue=True),'INVALID_CONTINUE')
    def test_native_continue_cannot_bypass(self):
        self.issue(pending(show_continue=True),'INVALID_CONTINUE')
    def test_native_surface_projection_passes(self):
        self.assertEqual(check(pending(decision_surface=menu()))['status'],'CHECKS_PASS')
    def test_plain_chat_surface_projection_passes(self):
        self.assertEqual(check(pending(decision_surface=menu('PLAIN_CHAT')))['status'],'CHECKS_PASS')
    def test_no_preselected_recommendation(self):
        m=menu();m['initial_selection']='A'
        self.issue(pending(decision_surface=m),'DECISION_CONSENT_UNSAFE')
    def test_no_auto_submit(self):
        m=menu();m['auto_submit']=True
        self.issue(pending(decision_surface=m),'DECISION_CONSENT_UNSAFE')
    def test_no_gate_approval(self):
        m=menu();m['gate_approval']=True
        self.issue(pending(decision_surface=m),'DECISION_CONSENT_UNSAFE')
    def test_d_editable_and_visible(self):
        m=menu();m['d_always_visible']=False
        self.issue(pending(decision_surface=m),'NATIVE_DECISION_CONTROL_SPEC_MISSING')
    def test_submit_disabled_until_valid(self):
        m=menu();m['submit_disabled_until_valid']=False
        self.issue(pending(decision_surface=m),'NATIVE_DECISION_CONTROL_SPEC_MISSING')
    def test_fallback_requires_d(self):
        m=menu('PLAIN_CHAT');m['d_free_text']=False
        self.issue(pending(decision_surface=m),'DECISION_FALLBACK_INCOMPLETE')
    def test_context_and_pros_cons(self):
        m=menu();m['options'][0]['cons']=''
        self.issue(pending(decision_surface=m),'DECISION_TRADEOFFS_MISSING')
    def test_scope(self):
        m=menu();m['root_id']='other'
        self.issue(pending(decision_surface=m),'DECISION_SURFACE_SCOPE_MISMATCH')
    def test_implicit_pending_from_stop_reason(self):
        s=pending();del s['pending_scientific_decision']
        self.issue(s,'DECISION_SURFACE_MISSING')
    def test_resume_human_decision(self):
        s=dict(base(),resume_brief=dict(status='HUMAN_DECISION_REQUIRED',
            next_step=dict(code='REVIEW_SYNTHETIC_CHOICE')))
        self.issue(s,'DECISION_SURFACE_MISSING')
        self.issue(dict(s,pending_scientific_decision=False),'PENDING_DECISION_CONTRADICTS_RESUME')
        self.assertEqual(check(dict(s,decision_surface=menu()))['status'],'CHECKS_PASS')
    def test_resume_wrong_action(self):
        s=dict(base(),resume_brief=dict(status='HUMAN_DECISION_REQUIRED',next_step=dict(code='OTHER')))
        self.issue(dict(s,decision_surface=menu()),'DECISION_SURFACE_ACTION_MISMATCH')
    def test_legacy_conflict_requires_recovery_not_artificial_menu(self):
        s=pending(pause_reason='material_conflict')
        self.issue(s,'ACTIONABLE_RECOVERY_MISSING')
        s['recovery_action']=dict(blocker='Fixture identity conflict',action='Verify installed manifest',
                                  verification_criterion='Independently pinned digest matches')
        self.assertEqual(check(s)['status'],'CHECKS_PASS')
    def test_method_activity_without_trigger(self):
        self.issue(dict(base(),method_activity='DESIGN_CHANGE'),'METHODOLOGY_TRIGGER_REQUIRED_FOR_ACTIVITY')
    def test_method_trigger_without_receipt(self):
        self.issue(dict(base(),method_activity='DESIGN_CHANGE',methodology_trigger='DESIGN_CHANGE'),
                   'METHODOLOGY_LOOKUP_RECEIPT_REQUIRED')
    def test_resume_method_route_detects_omitted_trigger(self):
        s=dict(base(),resume_brief=dict(status='HUMAN_DECISION_REQUIRED',
            next_step=dict(code='RESEARCHER_CHOOSE_AND_JUSTIFY_METHOD_ROUTE')))
        self.issue(s,'METHODOLOGY_TRIGGER_REQUIRED_FOR_ACTIVITY')
    def test_routine_has_no_artificial_menu(self):
        self.assertEqual(check(dict(base(),method_activity='ROUTINE'))['status'],'CHECKS_PASS')
    def test_read_only_no_mutation(self):
        s=pending(decision_surface=menu());before=copy.deepcopy(s)
        check(s);self.assertEqual(s,before)

if __name__=='__main__':
    unittest.main()
