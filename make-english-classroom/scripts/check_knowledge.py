"""Structural completeness only; editorial/grammar review is a separate gate."""
import re
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT,read

def main():
    topics=read(ROOT/'references/topics.json')['topics'];errors=[]
    if [t['id'] for t in topics]!=[f'{i:02}' for i in range(1,64)]:errors.append('Topic IDs must match the original 01–63 catalog')
    total=0
    for t in topics:
        f=ROOT/t['path']
        if not f.is_file():errors.append(f'{t["id"]}: missing knowledge file');continue
        s=f.read_text(encoding='utf-8');r=re.findall(r'^### (\d{2}-R\d{2}) ',s,re.M);total+=len(r)
        if r!=t.get('rule_ids') or len(r)<4:errors.append(f'{t["id"]}: missing/mismatched rule IDs')
        for h in ('内容边界','先讲懂这个意思','小老师可用的讲解','生活对话','理解与应用练习素材','教学示意与准确性检查'):
            if f'## {h}' not in s:errors.append(f'{t["id"]}: missing {h}')
        if len(re.findall(r'参考：',s))<4:errors.append(f'{t["id"]}: needs four exercise prototypes')
        if len(re.findall(r'Why:',s))<4:errors.append(f'{t["id"]}: missing English answer explanations')
        for section in re.split(r'^### ',s,flags=re.M)[1:]:
            # Each rule has at least two bilingual examples, not just a heading/outline.
            if len(re.findall(r'^- \*“',section.split('## 小老师')[0],re.M))<2:errors.append(f'{t["id"]}: a rule lacks two examples')
        if re.search(r'\b(TODO|TBD|lorem ipsum)\b|Explain this briefly in natural English',s,re.I):errors.append(f'{t["id"]}: unfinished content')
    print(f'{len(topics)} topics; {total} rules; {sum(1 for t in topics if (ROOT/t["path"]).is_file())} Markdown files')
    for e in errors:print('BLOCK:',e)
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
