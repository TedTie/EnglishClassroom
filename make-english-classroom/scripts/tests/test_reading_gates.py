"""Structural regression cases; these do not certify teaching or story quality."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from instructional_scope import check_scope_plan, check_scope_audit
from reader_review import check_transitions
from preflight import check


def planned():
    return {
        'instructional_scope': {
            'basic_definition':'Be states, identity and location; later formations are not prerequisites.',
            'in_topic_more_uses':['Be short forms and complete short answers.'],
            'optional_previews':[{'pages':[2], 'topic_ids':['18','39'], 'content':'A now-action and paper material example.'}],
            'not_tested':['Continuous and passive formation.']},
        'pages':[
            {'kind':'learning','category':'basics','elements':[]},
            {'kind':'learning','category':'more','learning_role':'optional_preview','assessment_required':False,'elements':[]},
            {'kind':'practice','category':'practice','elements':[]}],
        'answers':[]}


class ScopeTests(unittest.TestCase):
    def test_valid_scope(self):
        self.assertEqual(check_scope_plan(planned()), ([], {2}))

    def test_no_optional_examples_is_valid(self):
        d=planned();d['instructional_scope']['optional_previews']=[]
        d['pages'][1].pop('learning_role');d['pages'][1].pop('assessment_required')
        self.assertFalse(check_scope_plan(d)[0])

    def test_future_preview_cannot_be_basic(self):
        d=planned();d['pages'][1]['category']='basics'
        self.assertTrue(any('only in More uses' in e for e in check_scope_plan(d)[0]))

    def test_optional_cannot_be_required_assessment(self):
        d=planned();d['pages'][1]['assessment_required']=True
        self.assertTrue(check_scope_plan(d)[0])
        d=planned();d['pages'][1]['elements']=[{'task_id':'core-1'}]
        self.assertTrue(any('core tasks' in e for e in check_scope_plan(d)[0]))

    def test_unregistered_preview_and_boolean_page(self):
        d=planned();d['instructional_scope']['optional_previews']=[]
        self.assertTrue(check_scope_plan(d)[0])
        d=planned();d['instructional_scope']['optional_previews'][0]['pages']=[True]
        self.assertTrue(any('outside' in e for e in check_scope_plan(d)[0]))

    def test_concrete_scope_definition_required(self):
        d=planned();d['instructional_scope']['basic_definition']='TODO'
        self.assertTrue(check_scope_plan(d)[0])

    def test_editorial_notes_block_but_story_skip_does_not(self):
        for s in ['You can skip this page today.', '选读例子。今天可以跳过。']:
            d=planned();d['pages'][1]['elements']=[{'en':s,'cn':s}]
            self.assertTrue(any('editorial notes' in e for e in check_scope_plan(d)[0]))
        d=planned();d['pages'][0]['elements']=[{'en':'I never skip breakfast.','cn':'我从不跳过早餐。'}]
        self.assertFalse(check_scope_plan(d)[0])

    def test_required_rule_only_in_preview_blocks(self):
        d=planned();d.update(topic_id='02',issue_id='test',title={'en':'Boat','cn':'小船'},
                            story={},design={},coverage={})
        d['pages'][0].update(id='p1',layout_intent='Core meaning',reading_order=['r1'],
          elements=[{'id':'r1','type':'text','role':'rule','en':'Core be forms.','cn':'be形式。','bbox':[0,0,500,100],
                     'rule_ids':[f'02-R{i:02d}' for i in range(1,7)]}])
        d['pages'][1].update(id='p2',layout_intent='Extra meaning',reading_order=['r7'],
          elements=[{'id':'r7','type':'text','role':'example','en':'A paper example.','cn':'纸的例子。',
                     'bbox':[0,0,500,100],'rule_ids':['02-R07']}])
        d['pages'][2].update(id='p3',layout_intent='Practice',reading_order=[])
        with tempfile.TemporaryDirectory() as folder:
            errors,_=check(d,Path(folder))
        self.assertTrue(any('Required rules cannot be taught only in optional previews: 02-R07' == e for e in errors))

    def test_audit_covers_all_pages_and_actual_pdf_version(self):
        d=planned();d['issue_id']='scope-test'
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);pdf=p/'output.pdf';pdf.write_bytes(b'actual-version')
            report={'issue_id':d['issue_id'],'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
                    'pages':[{'page':n,'role':'example','decision':'Concrete prerequisite reviewed.','optional':n==2} for n in range(1,4)]}
            def save(r): (p/'scope-audit.json').write_text(json.dumps(r),encoding='utf-8')
            save(report);self.assertEqual(check_scope_audit(d,p,pdf),[])
            bad=copy.deepcopy(report);bad['pages'].pop();save(bad)
            self.assertTrue(check_scope_audit(d,p,pdf))
            bad=copy.deepcopy(report);bad['pages'][1]['optional']=False;save(bad)
            self.assertTrue(check_scope_audit(d,p,pdf))
            save(report);pdf.write_bytes(b'changed-version')
            self.assertTrue(any('stale' in e for e in check_scope_audit(d,p,pdf)))


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.d={'pages':[{'kind':'cover'}, {'kind':'story'},
                         {'kind':'learning','category':'basics'}, {'kind':'learning','category':'more'},
                         {'kind':'talk'}, {'kind':'story'}, {'kind':'practice'}, {'kind':'answers'}]}
        self.case={'transitions':[{'from_page':n,'to_page':n+1,'bridge':'The previous question is answered in the next scene.'} for n in range(2,8)]}

    def test_complete_adjacent_evidence(self):
        self.assertEqual(check_transitions(self.case,self.d),[])

    def test_missing_transition_blocks(self):
        self.case['transitions'].pop(2)
        self.assertTrue(any('missing functional transitions' in e for e in check_transitions(self.case,self.d)))

    def test_nonadjacent_boolean_repeated_and_generic_evidence(self):
        for change in [{'to_page':5}, {'from_page':True}, {'bridge':'自然衔接'}]:
            case=copy.deepcopy(self.case);case['transitions'][0].update(change)
            self.assertTrue(check_transitions(case,self.d))
        self.case['transitions'].append(self.case['transitions'][0])
        self.assertTrue(check_transitions(self.case,self.d))

    def test_same_category_still_needs_manual_reading(self):
        # The gate asks for functional switches, and never claims to prove story causality.
        d={'pages':[{'kind':'story'},{'kind':'story'}]}
        self.assertEqual(check_transitions({'transitions':[]},d),[])


if __name__=='__main__':unittest.main()
