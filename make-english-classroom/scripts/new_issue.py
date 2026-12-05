"""Create an empty issue, never clone demo pages. Fill the manuscript before preflight."""
import argparse,datetime,shutil,uuid
from pathlib import Path
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT,topic,write
from series_quality import PLAN_KEYS

def main():
    p=argparse.ArgumentParser();p.add_argument('--topic',type=int,required=True);p.add_argument('--out',required=True)
    a=p.parse_args();t=topic(a.topic);dest=Path(a.out).resolve()
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'issue.json').exists(): p.error('Existing issue: resume it; do not reset its ID or assets.')
    for n in ('art','diagrams','output','checkpoints'): (dest/n).mkdir(exist_ok=True)
    shutil.copy(ROOT/t['path'], dest/'knowledge.md')
    data={'schema_version':1,'issue_id':str(uuid.uuid4()),'topic_id':t['id'],
          'created':datetime.date.today().isoformat(),'title':{'en':'','cn':''},'phase':'writing',
          'knowledge_source':t['path'],'story':{'setting':'','conflict':'','resolution':'','cast':[]},
          'design':{'signature':'','rationale':'','palette':[],
                    'series_plan':{key:'' for key in PLAN_KEYS}},
          'history_check':{'ledger_path':'ledger.json','reviewed_issue_ids':[],
                           'novelty_notes':'','visual_comparison':[]},
          'coverage':{r:[] for r in t['rule_ids']},'pages':[],'assets':[],
          'budget':{'planned_new_images':0,'notes':''},'tasks':[],'answers':[],
          'instructional_scope':{'basic_definition':'','in_topic_more_uses':[],
                                 'optional_previews':[],'not_tested':[]},
          'review':{'english_only':False,'bilingual':False,'grammar':False,'visual_pages':[], 'quality_report':'reader-review.json','notes':''},
          'over_page_approval':None}
    write(dest/'issue.json',data)
    print(dest/'issue.json')
    print('Write the new bilingual script and free page plan. Plan actual style/identity image references before generation; see references/workflow-and-data.md and subject-style.md.')

if __name__=='__main__':main()
