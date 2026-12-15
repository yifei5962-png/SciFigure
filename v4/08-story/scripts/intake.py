"""Inventory a case before modelling. Never writes into the input tree."""
import json,sys,hashlib,csv,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
def scan(p):
    a={'bytes':p.stat().st_size}
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    a['sha256']=h.hexdigest()
    ext=p.suffix.lower()
    if ext=='.svg':
        root=ET.parse(p).getroot()
        a['viewBox']=root.get('viewBox')
        a['objects']=[dict(tag=e.tag.split('}')[-1],id=e.get('id'),label=''.join(e.itertext())[:160] if e.tag.endswith(('text','tspan')) else None) for e in root.iter() if e.get('id') or e.tag.endswith('text')]
    if ext=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f);a['fields']=next(reader);a['records']=sum(1 for _ in reader)
    if ext in ['.pptx','.xlsx']:
        with zipfile.ZipFile(p) as z:
            for k in ['slides/slide','slideLayouts/slideLayout','slideMasters/slideMaster','charts/chart','worksheets/sheet','notesSlides/notesSlide']:
                a[k]=sum(x.endswith('.xml') and x.startswith(('ppt/'+k,'xl/'+k)) for x in z.namelist())
    if ext=='.pdf':
        import pymupdf
        with pymupdf.open(p) as doc:a['pages']=[dict(page=i+1,chars=len(page.get_text()),images=len(page.get_images())) for i,page in enumerate(doc)]
    return a
def run(src,dest):
    need=json.loads((src/'case.json').read_text('utf-8-sig'))
    out=dict(case_id=need['case_id'],output_contract=need['output_contract'],materials={},review=[])
    if src.resolve() in dest.resolve().parents:raise ValueError('keep input read-only')
    for p in sorted(src.rglob('*')):
        if p.is_symlink() or not p.is_file() or src.resolve() not in p.resolve().parents:continue
        name=p.relative_to(src).as_posix()
        try:out['materials'][name]=scan(p)
        except Exception as exc:out['review'].append([name,type(exc).__name__])
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    print('inputs',len(out['materials']),'review',out['review'])
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

