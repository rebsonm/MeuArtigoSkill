import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from rc61_screening_check import validate
def panel():
    return dict(record_id='R-26',title='Example full title',authors_year='Author (2025)',description='Synthetic abstract description.',evidence_scope='ABSTRACT',relevance='Matches hybrid projects.',limitation='No Scrum/Kanban detail.',recommendation='BORDERLINE',recommendation_reason='Needs deeper inspection.',source_locator='DOI unavailable',options=['INCLUDE','BORDERLINE','EXCLUDE','DEFER'],justification_field=True,decision_surface_id='card26',evidence_surface_id='card26',selected=None)
class Screening(unittest.TestCase):
    def test_contextual(self): self.assertEqual(validate([panel()]),[])
    def test_name_only(self): self.assertTrue(validate([{'authors_year':'Author'}]))
    def test_detached(self): p=panel();p['evidence_surface_id']='summary';self.assertTrue(validate([p]))
    def test_missing_recommendation_reason(self): p=panel();del p['recommendation_reason'];self.assertTrue(validate([p]))
    def test_missing_description(self): p=panel();del p['description'];self.assertTrue(validate([p]))
    def test_no_preselection(self): p=panel();p['selected']='BORDERLINE';self.assertTrue(validate([p]))
    def test_duplicate(self): self.assertTrue(validate([panel(),panel()]))
    def test_no_rationale_field(self): p=panel();p['justification_field']=False;self.assertTrue(validate([p]))
    def test_evidence_scope(self): p=panel();p.update(evidence_scope='TITLE_ONLY',claims_full_text=True);self.assertTrue(validate([p]))
    def test_two_cards(self): p=panel();q=panel();q.update(record_id='R-27',decision_surface_id='card27',evidence_surface_id='card27');self.assertFalse(validate([p,q]))
if __name__=='__main__':unittest.main()
