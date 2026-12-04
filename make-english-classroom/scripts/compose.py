"""A free canvas compositor. Positions are authored for the current issue, not cloned pages.
Requires weasyprint and PyMuPDF. Draft mode exists only to plan before image generation.
"""
import argparse,html,re,sys
from pathlib import Path
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT,CATEGORIES,DEFAULT_SIZES,read,write,asset_path
from preflight import check
from series_quality import COPYRIGHT_FOOTER

def inline(value):
    value=html.escape(str(value))
    value=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',value)
    value=re.sub(r'\*(.+?)\*',r'<em>\1</em>',value)
    return value.replace('\n','<br>')

def pair(n):
    if n.get('formula'):
        return '<div class="formula">'+inline(n['formula'])+'</div><div class="cn">'+inline(n['cn'])+'</div>'
    return '<div class="en">'+inline(n.get('en',''))+'</div><div class="cn">'+inline(n.get('cn',''))+'</div>'

def css_style(n):
    x,y,w,h=n['bbox'];en,cn=DEFAULT_SIZES.get(n.get('role'),(22,20));s=n.get('size',{})
    values={'left':f'{x}px','top':f'{y}px','width':f'{w}px','height':f'{h}px',
            '--en':f'{s.get("en",en)}px','--cn':f'{s.get("cn",cn)}px',
            'z-index':n.get('z',2),'color':n.get('color','#26575a'),
            'text-align':n.get('align','left'),'line-height':n.get('line_height',1.42),
            'background':n.get('fill','transparent'),'padding':f'{n.get("padding",0)}px',
            'border-radius':f'{n.get("radius",0)}px'}
    return ';'.join(f'{k}:{html.escape(str(v),quote=True)}' for k,v in values.items())

def build(data,project,draft):
    assets={a['id']:a for a in data.get('assets',[])};pages=[]
    for pno,page in enumerate(data['pages'],1):
        elements=[]
        if page.get('category'):
            cn,en=CATEGORIES[page['category']]
            elements.append(f'<div class="category" data-node="__category_{pno}">{cn}<span>{en}</span></div>')
        for n in page['elements']:
            typ=n['type'];role=n['role'];nid=html.escape(n['id'],quote=True);style=css_style(n)
            cl=f'node {role} {typ}';body=''
            if typ in ('text','teacher'):body=pair(n)
            if typ=='teacher':
                cl+=' bubble';style+=';padding:16px 19px;background:#fffdf1;border:1.2px solid #95b3a2;border-radius:23px 23px 23px 7px'
                if n.get('tail') in ('left','right'):cl+=' tail-'+n['tail']
            elif typ in ('image','svg'):
                a=assets[n['asset_id']];path=asset_path(project,a).resolve()
                if path.is_file():body=f'<img src="{path.as_uri()}" alt="{html.escape(a.get("purpose",""),quote=True)}" style="object-fit:{n.get("fit","contain")}">'
                elif draft:body='<div class="placeholder">'+inline(a.get('purpose','planned art'))+'</div>'
                else:raise ValueError(f'Final artwork missing: {path}')
            elif typ=='answers':
                answers=data['answers'];cut=(len(answers)+1)//2
                cols=[]
                for group in (answers[:cut],answers[cut:]):
                    cols.append('<div class="answer-column">'+''.join('<div class="answer-item"><strong>'+inline(a['task_id'])+'</strong> '+pair(a)+'</div>' for a in group)+'</div>')
                body='<div class="answer-columns">'+''.join(cols)+'</div>'
            elements.append(f'<div id="{nid}" data-node="{nid}" class="{cl}" style="{style}">{body}</div>')
        footer=f'<div class="footer" data-node="__footer_{pno}">英语小课堂<span>{pno:02}/{len(data["pages"]):02}</span></div>'
        footer += f'<div class="copyright" data-node="__copyright_{pno}">{html.escape(COPYRIGHT_FOOTER)}</div>'
        pages.append('<section class="page" style="background:'+html.escape(page.get('background','#e8f3f2'),quote=True)+'">'+''.join(elements)+footer+'</section>')
    fonts=ROOT/'assets/fonts'
    css=f'''@font-face{{font-family:EN;src:url('{(fonts/'NunitoSans.ttf').as_uri()}');font-weight:100 900}}
    @font-face{{font-family:EN;src:url('{(fonts/'NunitoSans-Italic.ttf').as_uri()}');font-weight:100 900;font-style:italic}}
    @font-face{{font-family:CN;src:url('{(fonts/'NotoSansSC.woff2').as_uri()}');font-weight:100 900}}
    @font-face{{font-family:Cover;src:url('{(fonts/'Fraunces-Cover-BoldItalic.ttf').as_uri()}');font-weight:700;font-style:italic}}
    @page{{size:794px 1123px;margin:0}}*{{box-sizing:border-box}}html,body{{margin:0;padding:0}}
    body{{font-family:EN,CN,sans-serif;color:#26575a}}.page{{position:relative;width:794px;height:1123px;break-after:page}}
    .page:last-child{{break-after:auto}}.node{{position:absolute}}.en,.formula{{font-size:var(--en);line-height:inherit}}
    .cn{{font-family:CN,EN,sans-serif;font-size:var(--cn);margin-top:8px;line-height:1.48;color:#4e7069}}
    .title .en{{font-weight:750;line-height:1.15}}.title .cn{{font-weight:600;line-height:1.25}}
    .title.cover-font .en{{font-family:Cover;font-style:italic;font-weight:700}}
    .example .en{{font-weight:650}}em{{font-style:italic}}.image img,.svg img{{display:block;width:100%;height:100%}}
    .bubble{{position:absolute}}.tail-left:before,.tail-right:before{{content:'';position:absolute;top:29px;border-top:9px solid transparent;border-bottom:9px solid transparent}}
    .tail-left:before{{left:-15px;border-right:15px solid #95b3a2}}.tail-right:before{{right:-15px;border-left:15px solid #95b3a2}}
    .category{{position:absolute;right:44px;top:22px;font-family:CN;font-size:15px;color:#53756e;z-index:8}}
    .category span{{font-family:EN;margin-left:7px;font-size:13px}}.footer{{position:absolute;left:48px;right:48px;bottom:22px;font-size:11px;color:#628178}}
    .copyright{{position:absolute;left:48px;right:48px;bottom:9px;font-family:EN,sans-serif;font-size:8.7px;line-height:1.2;color:#546e66;z-index:9}}.footer span{{float:right}}.answer-columns{{display:flex;gap:30px}}.answer-column{{width:calc((100% - 30px)/2)}}
    .answer-item{{break-inside:avoid;margin-bottom:17px}}.answer-item .cn{{margin-top:5px}}.placeholder{{background:#d6dbd9;border:1px dashed #6e827b;width:100%;height:100%;padding:15px;font-size:15px}}
    '''
    # Cover font is an explicit choice of one title element, never a fixed cover layout.
    for page in data['pages']:
        for n in page['elements']:
            if n.get('cover_font'):
                css+=f'#{n["id"]} .en{{font-family:Cover;font-weight:700;font-style:italic}}'
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>'+html.escape(data['title']['en'])+'</title><style>'+css+'</style><body>'+''.join(pages)+'</body></html>'

def geometry(document,data):
    result=[];byid={n['id']:n for p in data['pages'] for n in p['elements']}
    for i in range(1,len(data['pages'])+1):
        byid[f'__category_{i}']={'bbox':[0,0,794,1123]}
        byid[f'__footer_{i}']={'bbox':[0,0,794,1123]}
        byid[f'__copyright_{i}']={'bbox':[48,1100,698,15]}
    def walk(b,pno,nid=None):
        el=getattr(b,'element',None)
        if el is not None and el.get('data-node'):nid=el.get('data-node')
        if type(b).__name__=='TextBox' and nid:
            result.append({'page':pno,'node':nid,'text':b.text,'bbox':[b.position_x,b.position_y,b.width,b.height]})
        for c in getattr(b,'children',[]):walk(c,pno,nid)
    for i,p in enumerate(document.pages,1):walk(p._page_box,i)
    problems=[]
    for line in result:
        n=byid[line['node']];x,y,w,h=n['bbox'];a,b,c,d=line['bbox']
        pad=n.get('padding',0)
        if a<x-2 or b<y-2 or a+c>x+w+2 or b+d>y+h+2:
            problems.append(f'Page {line["page"]} {line["node"]}: text exceeds planned box: {line["text"][:70]}')
        if a<0 or b<0 or a+c>795 or b+d>1124:problems.append(f'{line["node"]}: text outside paper')
    return {'text_boxes':result,'problems':sorted(set(problems))}

def main():
    p=argparse.ArgumentParser();p.add_argument('issue');p.add_argument('--out');p.add_argument('--draft',action='store_true');a=p.parse_args()
    path=Path(a.issue).resolve();data=read(path);errors,warnings=check(data,path.parent)
    if errors:
        print('\n'.join(errors));raise SystemExit('Plan must pass preflight before rendering.')
    try:from weasyprint import HTML
    except ImportError:raise SystemExit('Install dependencies with the primary runtime: python -m pip install -r scripts/requirements.txt')
    dest=Path(a.out).resolve() if a.out else path.parent/'output'/('layout-draft.pdf' if a.draft else 'English-Classroom.pdf')
    dest.parent.mkdir(parents=True,exist_ok=True)
    markup=build(data,path.parent,a.draft);dest.with_suffix('.html').write_text(markup,encoding='utf-8')
    doc=HTML(string=markup,base_url=str(path.parent)).render()
    doc.write_pdf(dest);report=geometry(doc,data);report.update(draft=a.draft,pages=len(doc.pages),warnings=warnings)
    write(dest.with_suffix('.geometry.json'),report)
    print(dest);print(f'{len(report["problems"])} geometry problems')
    # A non-zero exit does not discard the PDF: inspect it and repair the content/layout.
    if report['problems']:print('\n'.join(report['problems']));raise SystemExit(1)

if __name__=='__main__':main()
