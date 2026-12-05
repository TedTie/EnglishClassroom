"""Validate the content/layout gate before paid images. Human judgement is still required."""
import argparse,re
from pathlib import Path
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT,CATEGORIES,ROLES,DEFAULT_SIZES,read,topic,content,box,asset_path
from reader_review import check_reader_review
from series_quality import check_series_plan
from instructional_scope import check_scope_plan

def check(data,project,final=False):
    errors=check_series_plan(data,project);warnings=[]
    scope_errors,optional_pages=check_scope_plan(data);errors.extend(scope_errors)
    def require(ok,message):
        if not ok:errors.append(message)
    try:t=topic(data.get('topic_id',0))
    except (StopIteration,ValueError,TypeError): return ['Unknown topic ID'],[]
    require(bool(data.get('issue_id')),'Missing persistent issue_id')
    require(all(data.get('title',{}).get(k) for k in ('en','cn')),'Both title languages required')
    story=data.get('story',{});cast=story.get('cast',[])
    require(all(story.get(k) for k in ('setting','conflict','resolution')),'Write the story setting, conflict and resolution')
    require(bool(cast),'New story cast required; the fixed teacher is not the story cast')
    names=[c.get('name','').casefold() for c in cast]
    require(all(c.get('name') and c.get('appearance') and c.get('species') for c in cast),'Cast needs name, species and appearance')
    design=data.get('design',{})
    require(bool(design.get('signature') and design.get('rationale')),'A new design signature and rationale are required')
    hc=data.get('history_check',{});lp=project/hc.get('ledger_path','ledger.json')
    require(lp.is_file(),'Materialize the latest persistent issue ledger to the project before planning')
    if lp.is_file():
        ledger=read(lp);others=[i for i in ledger.get('issues',[])+ledger.get('reservations',[]) if i.get('issue_id')!=data.get('issue_id')]
        reviewed=set(hc.get('reviewed_issue_ids',[]))
        require(all(i.get('issue_id') in reviewed for i in others),'Read and record all ledger entries before claiming novelty')
        require(bool(hc.get('novelty_notes')),'Explain the concrete story/scene/layout differences from recent issues')
        for old in others:
            previous=[c.get('name','').casefold() if isinstance(c,dict) else c.casefold() for c in old.get('cast',[])]
            require(not(set(previous)&set(names)),f'Story cast name reused from {old.get("issue_id")}')
            require(design.get('signature')!=old.get('design_signature'),f'Design signature reused from {old.get("issue_id")}')
    pages=data.get('pages',[])
    require(bool(pages),'No planned pages')
    if len(pages)>26:
        approval=data.get('over_page_approval') or {}
        require(bool(approval.get('user_message') and approval.get('max_pages',0)>=len(pages)),f'{len(pages)} pages exceeds 26: ask for a concrete user decision and wait; do not invent approval')
    ids=set();node_by_id={};rule_nodes=set();answer_pages=[];task_nodes=set();layout_sigs=[]
    assets={a.get('id'):a for a in data.get('assets',[])}
    for n,page in enumerate(pages,1):
        require(page.get('id') not in ids,f'Page {n}: duplicate ID');ids.add(page.get('id'))
        kind=page.get('kind');cat=page.get('category')
        require(kind in ('cover','story','learning','talk','practice','review','answers'),f'Page {n}: unknown kind')
        require(cat in CATEGORIES if kind not in ('cover','story') else cat is None,f'Page {n}: use a plain standard category; story/cover has none')
        require(bool(page.get('reading_order')),f'Page {n}: missing reading_order')
        require(bool(page.get('layout_intent')),f'Page {n}: state its reading and layout intention')
        nodes=page.get('elements',[]);page_ids=[]
        layout_sigs.append(str([(x.get('type'),x.get('bbox')) for x in nodes]))
        for node in nodes:
            nid=node.get('id');page_ids.append(nid)
            require(bool(nid) and nid not in node_by_id,f'Page {n}: missing/duplicate element ID {nid}')
            node_by_id[nid]=(n,node)
            role=node.get('role');typ=node.get('type')
            require(role in ROLES,f'{nid}: unknown semantic role')
            require(typ in ('text','teacher','image','svg','answers','shape'),f'{nid}: unsupported element type')
            bb=node.get('bbox')
            require(box(bb),f'{nid}: bbox must be [x,y,width,height]')
            if box(bb):
                x,y,w,h=bb
                require(x>=0 and y>=0 and x+w<=794.5 and y+h<=1123.5,f'{nid}: planned box outside page')
            if typ in ('text','teacher'):
                require(bool(node.get('en') and node.get('cn')) or bool(node.get('formula') and node.get('cn')),f'{nid}: bilingual content or bilingual-labelled formula required')
                require(not re.search(r'\b(TODO|TBD|placeholder|lorem ipsum)\b',content(node),re.I),f'{nid}: unresolved placeholder')
                if role=='teacher': require(typ=='teacher',f'{nid}: all teacher speech must be in a teacher bubble')
                if typ=='teacher':
                    require(role=='teacher' and not node.get('heading'),f'{nid}: bubble only, no teacher/Why heading')
                    require(bool(node.get('figure_id')),f'{nid}: link the visible full-body teacher figure')
                en,cn=DEFAULT_SIZES.get(role,(22,20));size=node.get('size',{})
                if role not in ('support','caption','answers') and (size.get('en',en)<20 or size.get('cn',cn)<18):warnings.append(f'{nid}: main text below baseline; inspect actual PDF and simplify before shrinking')
                if cat=='basics' and node.get('formula') and re.search(r'\bbe\b',node['formula'],re.I) and not node.get('terms_explained'):
                    errors.append(f'{nid}: basic formula uses unexplained be; show actual forms or introduce the term')
            if typ in ('image','svg'):
                aid=node.get('asset_id');require(aid in assets,f'{nid}: unknown asset {aid}')
                if aid in assets and final:require(asset_path(project,assets[aid]).is_file(),f'{nid}: final artwork missing')
            if node.get('task_id'):task_nodes.add(node['task_id'])
            if node.get('rule_ids'):
                require(typ in ('text','teacher','svg'),f'{nid}: coverage must point to actual teaching, not decoration')
                if typ=='svg':require(bool(node.get('teaching_meaning')),f'{nid}: describe the exact rule explained by the diagram')
                rule_nodes.update(node['rule_ids'])
            if typ=='answers':
                require(kind=='answers' and node.get('columns')==2,f'{nid}: answers must be one page with two columns')
                answer_pages.append(n)
        require(set(page.get('reading_order',[]))==set(page_ids),f'Page {n}: reading_order must include every element exactly once')
        require(len(page.get('reading_order',[]))==len(page_ids),f'Page {n}: repeated reading-order ID')
        for node in nodes:
            if node.get('type')=='teacher':
                f=next((e for e in nodes if e.get('id')==node.get('figure_id')),None)
                require(bool(f and f.get('type')=='image' and f.get('teacher_identity')),f'{node.get("id")}: bubble needs a linked teacher identity figure on the same page')
                if f:require(assets.get(f.get('asset_id'),{}).get('kind')=='teacher',f'{node.get("id")}: linked figure asset must be the fixed teacher identity')
    required=set(t['rule_ids']);coverage=data.get('coverage',{})
    core_rules={r for n,node in node_by_id.values() if n not in optional_pages for r in node.get('rule_ids',[])}
    require(required<=core_rules,'Required rules cannot be taught only in optional previews: '+', '.join(sorted(required-core_rules)))
    require(required<=rule_nodes,'Some required rules are absent from teaching elements: '+', '.join(sorted(required-rule_nodes)))
    for rule in required:
        refs=coverage.get(rule,[])
        require(bool(refs) and all(r in node_by_id and rule in node_by_id[r][1].get('rule_ids',[]) for r in refs),f'{rule}: coverage map must reference teaching element IDs carrying that rule')
    require(len(answer_pages)==1,'Exactly one answers component on one page is required')
    tasks=data.get('tasks',[]);answers=data.get('answers',[])
    tids=[x.get('id') for x in tasks];aids=[x.get('task_id') for x in answers]
    require(bool(tids) and len(tids)==len(set(tids)),'Exercises need unique IDs')
    require(set(tids)==set(aids) and len(aids)==len(set(aids)),'Exactly one reference answer per exercise')
    require(set(tids)==task_nodes,'Every exercise ID must appear in a question element')
    require(all(a.get('en') and a.get('cn') for a in answers),'Answer content must be bilingual')
    require(any(t.get('mode') in ('meaning','correct','context','create') for t in tasks),'Include an understanding or application exercise')
    for a in assets.values():
        require(bool(a.get('purpose') and a.get('aspect_ratio')),f'{a.get("id")}: artwork purpose and ratio needed')
        if a.get('generate'):
            aid=a.get('id');subjects=a.get('subject_types',[]);refs=a.get('reference_images',[])
            valid_subjects=isinstance(subjects,list) and bool(subjects) and all(s in ('human','animal','teacher','none') for s in subjects)
            require(valid_subjects,f'{aid}: name the actual subject_types for reference selection')
            if not valid_subjects:subjects=[]
            valid_refs=isinstance(refs,list) and bool(refs) and all(isinstance(r,dict) and isinstance(r.get('path'),str) and bool(r['path']) and r.get('use') in ('style','identity') for r in refs)
            require(valid_refs,f'{aid}: actual reference_images with path/use required; text-only generation is not image-guided')
            if valid_refs:
                paths={r['path'] for r in refs};styles={r['path'] for r in refs if r['use']=='style'}
                if 'human' in subjects or 'none' in subjects:require('skill:assets/style-reference.jpg' in styles,f'{aid}: attach the bundled human/overall style image')
                if 'animal' in subjects:require('skill:assets/animal-style-reference.jpg' in styles,f'{aid}: attach the bundled animal style image')
                if 'teacher' in subjects:require(any(r['use']=='identity' and r['path'].startswith('skill:assets/teacher/') for r in refs),f'{aid}: new teacher art needs its fixed identity reference')
                for r in refs:
                    ref_path=asset_path(project,r)
                    planned=any(other.get('id')!=aid and other.get('generate') and other.get('path')==r['path'] for other in assets.values())
                    require(ref_path.is_file() or (not final and r['use']=='identity' and planned),f'{aid}: missing reference image {r["path"]}')
                    require(r['path']!=a.get('path'),f'{aid}: an image cannot be its own pre-generation identity reference')
                if final:
                    record=a.get('generation_record',{})
                    require(isinstance(record,dict) and bool(record.get('tool')) and isinstance(record.get('reference_images'),list) and all(isinstance(p,str) for p in record['reference_images']) and paths<=set(record['reference_images']),f'{aid}: record the actual reference images submitted to the generation tool')
                    require(a.get('reference_fidelity_review') is True,f'{aid}: compare actual subject style/identity with references before final acceptance')
        if a.get('kind')=='story':
            require(a.get('issue_id')==data.get('issue_id'),f'{a.get("id")}: story asset belongs to another issue')
            require(bool(a.get('scene') and a.get('camera') and a.get('text_safe')),f'{a.get("id")}: scene/camera/text-safe plan missing')
            require(not a.get('path','').startswith('skill:'),f'{a.get("id")}: do not reuse demo story art')
    # Planned identity images form generation dependencies; a cycle has no usable first image.
    dependencies={a.get('id'):[] for a in assets.values() if a.get('generate')}
    for aid in dependencies:
        refs=assets[aid].get('reference_images',[])
        if not isinstance(refs,list):continue
        for r in refs:
            if isinstance(r,dict) and r.get('use')=='identity':
                dependencies[aid].extend(other for other in dependencies if assets[other].get('path')==r.get('path'))
    done=set();visiting=set()
    def visit(aid):
        if aid in visiting:return False
        if aid in done:return True
        visiting.add(aid)
        if not all(visit(other) for other in dependencies[aid]):return False
        visiting.remove(aid);done.add(aid);return True
    require(all(visit(aid) for aid in dependencies),'Identity reference dependency cycle: establish a first usable character image')
    if final:
        import hashlib
        story_assets=[a for a in assets.values() if a.get('kind')=='story' and asset_path(project,a).is_file()]
        hashes=[hashlib.sha256(asset_path(project,a).read_bytes()).hexdigest() for a in story_assets]
        require(len(hashes)==len(set(hashes)),'Independent story scenes reuse the same image bytes')
        if lp.is_file():
            previous=set()
            for item in read(lp).get('issues',[]):
                if item.get('issue_id')!=data.get('issue_id'):
                    stored=item.get('story_asset_hashes',{})
                    previous.update(stored.values() if isinstance(stored,dict) else stored)
            require(not(previous&set(hashes)),'A previous issue story illustration was reused')
    new=sum(bool(a.get('generate')) for a in assets.values())
    require(data.get('budget',{}).get('planned_new_images')==new,'Image count budget must match the planned generation list')
    if len(layout_sigs)>4 and len(set(layout_sigs))<3:warnings.append('Very repetitive geometry: inspect whether these pages feel like a copied template')
    if final:
        rev=data.get('review',{})
        for key in ('english_only','bilingual','grammar'):require(rev.get(key) is True,f'Final review unfinished: {key}')
        require(set(rev.get('visual_pages',[]))==set(range(1,len(pages)+1)),'Visually inspect every final PDF page and record its page number')
        errors.extend(check_reader_review(data,project))
    return errors,warnings

def main():
    p=argparse.ArgumentParser();p.add_argument('issue');p.add_argument('--final',action='store_true');a=p.parse_args()
    path=Path(a.issue).resolve();errors,warnings=check(read(path),path.parent,a.final)
    for w in warnings:print('REVIEW:',w)
    for e in errors:print('BLOCK:',e)
    print(f'{len(errors)} blocking issues; {len(warnings)} review notes')
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
