"""Final structural and geometry checks plus page previews. Does not replace reading."""
import argparse,itertools
from pathlib import Path
import sys
from pathlib import Path
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import read,write,asset_path
from preflight import check
from series_quality import COPYRIGHT_FOOTER
from reader_review import check_reader_review,reading_hints

def main():
    import fitz
    from PIL import Image,ImageOps,ImageDraw
    p=argparse.ArgumentParser();p.add_argument('issue');p.add_argument('pdf');p.add_argument('--draft',action='store_true');a=p.parse_args()
    ip=Path(a.issue).resolve();pdf=Path(a.pdf).resolve();data=read(ip)
    errors,warnings=check(data,ip.parent,final=not a.draft)
    if not a.draft:errors.extend(check_reader_review(data,ip.parent,pdf))
    doc=fitz.open(pdf)
    if not a.draft and pdf.stat().st_size>=25_000_000:errors.append('Final PDF must be smaller than 25MB')
    if len(doc)!=len(data['pages']):errors.append('Rendered page count differs from plan')
    if len(doc)>26 and not data.get('over_page_approval'):errors.append('Rendered PDF exceeds 26 without approval')
    geo=pdf.with_suffix('.geometry.json')
    if geo.exists():
        report=read(geo);errors.extend(report['problems'])
        if report.get('draft') and not a.draft:errors.append('Draft renderer output cannot pass final acceptance')
        boxes=report['text_boxes']
        # Check actual text rectangles from different elements; intentional image overlap is separate.
        for x,y in itertools.combinations(boxes,2):
            if x['page']!=y['page'] or x['node']==y['node']:continue
            ax,ay,aw,ah=x['bbox'];bx,by,bw,bh=y['bbox']
            if min(ax+aw,bx+bw)-max(ax,bx)>2 and min(ay+ah,by+bh)-max(ay,by)>2:
                errors.append(f'Page {x["page"]}: text collision {x["node"]} / {y["node"]}')
        assets={x['id']:x for x in data.get('assets',[])}
        for page_no,page in enumerate(data['pages'],1):
            for node in page['elements']:
                if node.get('type')!='image':continue
                asset=assets[node['asset_id']];protected=asset.get('protected_boxes',[])
                if node.get('teacher_identity') and not protected:protected=[[.12,0,.76,.36]]
                path=asset_path(ip.parent,asset)
                if not path.is_file():continue
                image=Image.open(path);iw,ih=image.size;nx,ny,nw,nh=node['bbox']
                scale=(max if node.get('fit')=='cover' else min)(nw/iw,nh/ih)
                ox=nx+(nw-iw*scale)/2;oy=ny+(nh-ih*scale)/2
                for px,py,pw,ph in protected:
                    ax,ay,aw,ah=ox+px*iw*scale,oy+py*ih*scale,pw*iw*scale,ph*ih*scale
                    for line in boxes:
                        if line['page']!=page_no:continue
                        bx,by,bw,bh=line['bbox']
                        if min(ax+aw,bx+bw)-max(ax,bx)>2 and min(ay+ah,by+bh)-max(ay,by)>2:
                            errors.append(f'Page {page_no}: text {line["node"]} overlaps protected art in {node["id"]}')
    else:errors.append('No measured geometry report: provide equivalent line bounds if using another renderer')
    out=pdf.parent/(pdf.stem+'-pages');out.mkdir(exist_ok=True)
    thumbs=[]
    for i,page in enumerate(doc,1):
        text=page.get_text()
        if not a.draft and text.count(COPYRIGHT_FOOTER)!=1:errors.append(f'Page {i}: full copyright footer must appear exactly once')
        if '\ufffd' in text or '\u25a1' in text:errors.append(f'Page {i}: possible missing font glyph')
        if not text.strip():errors.append(f'Page {i}: no extractable learning text')
        pix=page.get_pixmap(matrix=fitz.Matrix(1.2,1.2),alpha=False);pix.save(out/f'{i:02}.png')
        thumb=Image.frombytes('RGB',[pix.width,pix.height],pix.samples);thumb.thumbnail((238,337))
        tile=Image.new('RGB',(250,365),'white');tile.paste(thumb,((250-thumb.width)//2,8));ImageDraw.Draw(tile).text((10,346),str(i),fill='black');thumbs.append(tile)
    sheet=Image.new('RGB',(250*4,365*((len(thumbs)+3)//4)),'#d9dfda')
    for i,thumb in enumerate(thumbs):sheet.paste(thumb,((i%4)*250,(i//4)*365))
    sheet.save(out/'contact-sheet.jpg',quality=86)
    errors=sorted(set(errors));write(pdf.with_suffix('.audit.json'),{
        'errors':errors,'warnings':warnings,'preview_directory':str(out),
        'reading_hints':reading_hints(data),
        'reader_evidence':None if a.draft else data.get('review',{}).get('quality_report'),
        'status':'blocked' if errors else ('mechanical checks passed; reader review still required' if a.draft else 'mechanical checks passed; version-matched model reader review recorded, not independently verified')})
    for e in errors:print('BLOCK:',e)
    for w in warnings:print('REVIEW:',w)
    print(out/'contact-sheet.jpg');print(f'{len(errors)} blockers; inspect every page, not just this sheet')
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
