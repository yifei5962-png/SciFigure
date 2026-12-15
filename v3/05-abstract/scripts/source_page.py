"""Export a traceable PDF excerpt. Coordinates are points in the unrotated page."""
from pathlib import Path
import hashlib,json,sys,math
import pymupdf as pdf

def export(source,number,out,box=()):
    if out.exists() and any(out.iterdir()):raise ValueError('use fresh excerpt directory')
    out.mkdir(parents=True,exist_ok=True)
    with pdf.open(source) as doc:
        if not 1<=number<=len(doc) or doc.needs_pass:raise ValueError('page or access')
        page=doc[number-1]
        angle=page.rotation
        page.set_rotation(0)
        area=pdf.Rect(box) if box else page.rect
        if not all(map(math.isfinite,area)) or area.is_empty or not page.rect.contains(area):
            raise ValueError('excerpt outside page')
        words=page.get_text('words',sort=True)
        cuts=[w[4] for w in words if pdf.Rect(w[:4]).intersects(area) and not area.contains(pdf.Rect(w[:4]))]
        blocks=page.get_text('dict',clip=area,flags=pdf.TEXTFLAGS_TEXT,sort=True)['blocks']
        rows=[]
        for block in blocks:
            for line in block.get('lines',[]):
                s=''.join(span['text'] for span in line['spans']).strip()
                if s:rows.append(dict(line=len(rows)+1,text=s,bbox=line['bbox']))
        pix=page.get_pixmap(clip=area,dpi=216,alpha=False,annots=False)
        pix.save(out/'excerpt.png')
        (out/'source.txt').write_text(''.join(r['text']+'\n' for r in rows),encoding='utf8')
        signature=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        result=dict(source=source.name,page=number,original_rotation=angle,clip=list(area),source_sha256=signature(source),
            file='excerpt.png',sha256=signature(out/'excerpt.png'),text_sha256=signature(out/'source.txt'),
            locator=source.name+' p.'+str(number),lines=rows,cut_words=cuts,requires_visual_review=True)
        (out/'locator.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        print('page',number,'lines',len(rows),'cut words',len(cuts))
        if not rows:print('No text layer. Read the page image and verify any transcription.')
if __name__=='__main__':
    export(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]),list(map(float,sys.argv[4:])))

