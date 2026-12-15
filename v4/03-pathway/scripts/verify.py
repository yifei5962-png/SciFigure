"""Independent output and evidence checks for SciFigure; optional PDF reopen via PyMuPDF."""
import re,json,hashlib,sys, argparse, csv
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as ET
from PIL import Image,ImageChops
def load(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def compact(s):return ''.join(s.split())

ARROW = re.compile(r'<-->|<->|-->|<--|->|<-|[→←⟶⟵↔⇌⇄⇆⇒⇐⇔⟷⊣⊢]')

def direction(quote, start, end, kind):
    """Only a single, literal binary expression establishes an endpoint order."""
    if kind in ('associate','both'):
        return 'manual', 'relation requires semantic review'
    if not start.strip() or not end.strip() or start.strip()==end.strip():
        return 'manual', 'indistinguishable endpoints'
    arrows=list(ARROW.finditer(quote))
    if len(arrows)!=1:
        return 'manual', 'multiple arrows' if arrows else 'no explicit arrow'
    arrow=arrows[0]
    left=quote[:arrow.start()].strip()
    right=quote[arrow.end():].strip()
    if arrow.group() in ('←','⟵','<-','<--'):
        left,right=right,left
    elif arrow.group() not in ('→','⟶','->','-->'):
        return 'manual', 'ambiguous arrow'
    if (left,right)==(start.strip(),end.strip()):
        return 'aligned', arrow.group()
    if (right,left)==(start.strip(),end.strip()):
        return 'reversed', arrow.group()
    return 'manual', 'check aliases, qualifiers or repeated endpoints'

def verify(root,sources=None,original=None,allow=()):
    model=load(root/'model.json');audit=load(root/'audit.json')
    errors=list(audit['issues']);notes=[];evidence={};stats={}
    def require(ok,msg):
        if not ok:errors.append(msg)
    for filename,digest in audit['files'].items():
        require(sha(root/filename)==digest,'checksum '+filename)
    tree=ET.parse(root/'figure.svg')
    ids={x.get('id'):x for x in tree.iter() if 'id' in x.attrib}
    require(len(ids)==len(tree.findall('.//*[@id]')),'nonunique SVG ids')
    require(not tree.findall('.//{*}image'),'unexpected raster layer')
    index={o['id']:o for o in model['nodes']}
    elements=model['nodes']+model.get('edges',[])+model.get('groups',[])
    require(elements==audit['elements'],'audit/model mismatch')
    if 'table' in model:
        t=root/model['table']
        require(sha(t) in audit['tables'].values(),'stale CSV')
        with t.open(encoding='utf-8-sig',newline='') as f:rows={r['id']:r for r in csv.DictReader(f)}
        for o in model['nodes']:
            if 'row' in o:
                require(all(o[k]==rows[o['row']][k] for k in ('value','unit','class')),'table mismatch '+o['id'])
    for o in elements:
        k=o['id'];tag=('node-' if k in index else 'edge-' if 'kind' in o else 'group-')+k
        require(tag in ids and ids[tag].get('data-source')==o['source'],'source link '+k)
        if o.get('label'):
            tx=ids.get('text-'+tag)
            require(tx is not None and compact(''.join(tx.itertext()))==compact(o['label']),'label mismatch '+k)
        if k in index:
            stroke=model['palette'][o['class']].lower()
            require(stroke in ET.tostring(ids[tag],encoding='unicode').lower(),'color mismatch '+k)
            if 'value' in o:
                tx=ids.get('text-value-'+k)
                require(tx is not None and compact(''.join(tx.itertext()))==compact(str(o['value'])+o['unit']),'numeric label '+k)
        elif 'kind' in o:
            from geometry import verify_edge
            try:verify_edge(tree,o,audit['routes'][k])
            except ValueError as exc:errors.append(str(exc))
            kind=o['kind']
            require(('bar-'+k in ids)==(kind=='inhibit'),'inhibition '+k)
            require(('arrow-'+k+'_end' in ids)==(kind not in ('inhibit','associate')),'arrow '+k)
            require(('arrow-'+k+'_start' in ids)==(kind=='both'),'reverse arrow '+k)
            for p,nid in [(audit['routes'][k][0],o['from']),(audit['routes'][k][-1],o['to'])]:
                x,y,w,h=audit['layout'][nid];a=abs(p[0]-x)*2/w;b=abs(p[1]-y)*2/h
                shape=index[nid].get('shape','box')
                require(abs({'box':max(a,b),'ellipse':a*a+b*b,'diamond':a+b}[shape]-1)<.001,'endpoint '+k)
        if sources:
            match=re.fullmatch(r'(.+)#L(\d+)',o['source'])
            if not match:notes.append('manual source review '+k);continue
            relative=match[1].replace('\\','/')
            try:
                if PureWindowsPath(relative).anchor or ':' in relative:
                    raise ValueError('absolute reference')
                f=(sources/relative).resolve()
                if not f.is_relative_to(sources.resolve()) or not f.is_file():
                    raise ValueError('unavailable reference')
                raw=f.read_bytes()
            except (OSError, ValueError, RuntimeError):
                errors.append('missing material '+k);continue
            try:lines=raw.decode('utf-8-sig').splitlines()
            except UnicodeDecodeError:
                notes.append('manual source review '+k+' (expected UTF-8 text)');continue
            line=int(match[2])
            if not 1<=line<=len(lines):errors.append('missing line '+k);continue
            quote=lines[line-1];evidence[k]={'locator':o['source'],'sha256':hashlib.sha256(raw).hexdigest(),'line':quote}
            if 'kind' in o:
                start,end=[index[o[z]]['label'] for z in ['from','to']]
                status,detail=direction(quote,start,end,o['kind'])
                evidence[k].update(direction=status,detail=detail)
                if status=='manual':notes.append('manual direction review '+k+' ('+detail+')')
                if status=='reversed':errors.append('reversed evidence '+k)
            elif o.get('source_terms') or o.get('through'):notes.append('review excerpt span and alias '+k)
            elif o.get('label'):require(o.get('term',o['label']) in quote,'check alias '+k)
    if not sources:notes.append('source text not supplied')
    if model.get('legend',True):
        for i,(key,c) in enumerate(model['palette'].items()):
            require(c.lower() in ET.tostring(ids['key-'+str(i)],encoding='unicode').lower(),'legend color '+key)
            require(key==''.join(ids['text-legend-'+str(i)].itertext()).strip(),'legend label '+key)
    with Image.open(root/'figure.png') as im:
        stats['pixels']=im.size
        require(all(abs(px-pt*audit['dpi']/72)<1.1 for px,pt in zip(im.size,audit['size_pt'])),'pixel count')
        require(all(abs(d-audit['dpi'])<.1 for d in im.info.get('dpi',(0,0))),'DPI')
        if original:
            before=load(original/'audit.json')
            old={o['id']:o for o in before['elements']};new={o['id']:o for o in elements}
            stats['changed_ids']=sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k))
            require(set(stats['changed_ids'])==set(allow),'unexpected semantic delta')
            require(before['layout']==audit['layout'] and before['routes']==audit['routes'],'geometry changed')
            with Image.open(original/'figure.png') as oldim:
                require(oldim.size==im.size,'canvas changed')
                if oldim.size==im.size:
                    from PIL import ImageDraw
                    delta=ImageChops.difference(im.convert('RGB'),oldim.convert('RGB'))
                    stats['changed_box']=delta.getbbox()
                    painter=ImageDraw.Draw(delta)
                    for k in allow:
                        if k not in index:errors.append('only node edit supported '+k);continue
                        x,y,w,h=audit['layout'][k];scale=audit['dpi']/72
                        painter.rectangle([(p*scale) for p in (x-w/2,y-h/2,x+w/2,y+h/2)],fill='black')
                    stats['outside_box']=delta.getbbox()
                    require(not stats['outside_box'],'unexpected pixel change')
    try:
        import pymupdf as pdf
    except ImportError:notes.append('PDF reopen needs pymupdf')
    else:
        with pdf.open(root/'figure.pdf') as doc:
            page=doc[0];stats['pdf_fonts']=[f[3] for f in page.get_fonts()]
            require(all(abs(x-y)<.1 for x,y in zip(page.rect[2:],audit['size_pt'])),'PDF page size')
            require(all(doc.extract_font(f[0])[3] for f in page.get_fonts()),'PDF embedded fonts')
            content=compact(page.get_text())
            for k,o in index.items():require(compact(o['label']) in content,'PDF text '+k)
            require(len(set(page.get_pixmap(matrix=pdf.Matrix(.5,.5)).samples))>2,'blank PDF')
    return dict(errors=errors,manual=notes,measurements=stats,evidence=evidence,scope='Structural checks only. Confirm meaning, figure and case contract separately.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--original',type=Path);p.add_argument('--allow',nargs='*',default=[])
    a=p.parse_args();report=verify(a.root,a.sources,a.original,a.allow)
    (a.root/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(report['errors'],report['manual'],report['measurements']);sys.exit(2 if report['errors'] else 0)
