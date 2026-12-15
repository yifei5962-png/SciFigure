"""Apply guarded changes to the supplied SVG and compare rendered differences."""
import sys,hashlib,json,io,shutil,subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import Image,ImageChops
from revise import edit
import pymupdf as pdf

def require(ok,why):
    if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def render(src,out,dpi):
    inkscape=shutil.which('inkscape')
    if inkscape and src.suffix.lower()=='.svg':
        subprocess.run([inkscape,str(src),'--export-filename='+str(out)],check=True,timeout=80)
        engine='Inkscape'
    else:
        try:import cairosvg
        except (ImportError,OSError):
            with pdf.open(stream=src.read_bytes(),filetype='svg') as doc:
                out.write_bytes(doc.convert_to_pdf())
            engine='MuPDF (check fonts, masks, CSS, markers manually)'
        else:
            cairosvg.svg2pdf(bytestring=src.read_bytes(),write_to=str(out))
            engine='CairoSVG'
    with pdf.open(out) as doc:
        require(len(doc)==1,'expected one artboard')
        require(doc[0].rect.get_area()*(dpi/72)**2<65000000,'preview too large')
        pix=doc[0].get_pixmap(dpi=dpi,alpha=False)
        pix.save(out.with_suffix('.png'))
    return engine
def run(src,plan,out):
    cfg=json.loads(plan.read_text('utf-8-sig'))
    raw=src.read_bytes()
    require(b'<!ENTITY' not in raw and b'@import' not in raw,'unsafe reference')
    import re
    require(not re.search(rb'url\(\s*[^#\s]',raw,re.I),'inline styles must use only local IDs')
    root=ET.fromstring(raw)
    for node in root.iter():
        require(node.tag.split('}')[-1] not in ('script','foreignObject'),'active content')
        for k,v in node.attrib.items():
            require(not k.lower().startswith('on'),'event handler')
            if k.endswith('href'):require(v.startswith('#'),'embed plain vectors first')
    out.mkdir(parents=True,exist_ok=False)
    final=out/'figure.svg'
    require(cfg['operations'],'empty patch')
    edit(src,cfg['operations'],final)
    require(sha(src)!=sha(final),'no change')
    dpi=cfg.get('dpi',300)
    engine=render(src,out/'before.pdf',dpi)
    render(final,out/'figure.pdf',dpi)
    with Image.open(out/'before.png') as a,Image.open(out/'figure.png') as b:
        require(a.size==b.size,'artboard changed')
        delta=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
        changed=delta.getbbox()
        delta.save(out/'difference.png')
        require(changed,'edit invisible in rendered output')
        for box in cfg['allowed_regions']:
            x,y,u,v=box
            require(0<=x<u<=1 and 0<=y<v<=1,'use normalized coordinates')
            delta.paste((0,0,0),(int(x*a.width),int(y*a.height),round(u*a.width),round(v*a.height)))
        outside=delta.getbbox()
        report=dict(source=sha(src),engine=engine,edited=sha(final),png=sha(out/'figure.png'),pdf=sha(out/'figure.pdf'),dpi=dpi,changed=changed,outside=outside,plan=cfg)
        (out/'diff.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        require(not outside,'unexpected pixel changes beyond approved regions')
        print('verified',changed,engine)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
