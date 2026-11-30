"""Compute a same-issue semantic cache key; it is not an image-content quality check."""
import argparse,hashlib,json
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read,asset_path

def key(issue,asset,project=None):
    references=[]
    for ref in asset.get('reference_images',[]):
        path=asset_path(Path(project) if project is not None else Path.cwd(),ref)
        references.append({'path':ref['path'],'use':ref['use'],'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    fields={'issue_id':issue['issue_id'],'cast':issue['story']['cast'],'style':asset.get('style','healing-2d-v1'),
            'scene':asset.get('scene'),'camera':asset.get('camera'),'aspect_ratio':asset.get('aspect_ratio'),
            'purpose':asset.get('purpose'),'text_safe':asset.get('text_safe'),'reference_images':references}
    return hashlib.sha256(json.dumps(fields,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('issue');p.add_argument('asset_id');a=p.parse_args();i=read(a.issue)
    print(key(i,next(x for x in i['assets'] if x['id']==a.asset_id),Path(a.issue).resolve().parent))
