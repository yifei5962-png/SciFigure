"""Offline runtime for the installed Skill. Input JSON is treated as data."""
from pathlib import Path
import hashlib,sys,zipfile,json,io,re,subprocess,shutil,tempfile
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn
from pptx.util import Pt
from lxml import etree as ET
from PIL import Image

TRACK='story'
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def write(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def pages(src):
    if src.suffix.lower()=='.pdf':
        import pymupdf
        with pymupdf.open(src) as doc:return [p.get_text(sort=True) for p in doc]
    return src.read_text(encoding='utf-8-sig').split('\f')
def compact(s):return ''.join(s.split())
def source(path):
    with zipfile.ZipFile(path) as z:
        need(len(z.namelist())==len(set(z.namelist())),'duplicate part')
        need(not any('vbaProject' in n for n in z.namelist()),'macro-enabled input')
    return Presentation(str(path))
def layout_bank(d):
    return [l for m in d.slide_masters for l in m.slide_layouts]
def shapes(group):
    for s in group:
        yield s
        if hasattr(s,'shapes'):yield from shapes(s.shapes)
def shape_info(s):
    r=dict(id=s.shape_id,name=s.name,box_pt=[round(v.pt,2) if v is not None else None for v in (s.left,s.top,s.width,s.height)])
    if s.is_placeholder:r.update(idx=s.placeholder_format.idx,kind=str(s.placeholder_format.type))
    if s.has_text_frame:r['paragraphs']=[[u.text for u in p.runs] for p in s.text_frame.paragraphs]
    if s.has_chart:r['chart']=str(s.chart.chart_type)
    if s.has_table:r['table']=[[c.text for c in row.cells] for row in s.table.rows]
    return r
def pedigree(layout):
    master=layout.slide_master
    theme=master.part.part_related_by(RT.THEME)
    return dict(layout=str(layout.part.partname),master=str(master.part.partname),
        theme_sha256=sha(theme.blob),slots=sorted((x.placeholder_format.idx,str(x.placeholder_format.type)) for x in layout.placeholders))

def rehearsal(out,records):
    def stamp(n):return f'{n//60:02d}:{n%60:02d}'
    lines=['# 排练与证据索引']
    for r in records:
        s=r['plan']
        lines.extend(['',f"## {r['page']}　{stamp(r['start'])}–{stamp(r['stop'])}　{s['title']}",''])
        for key in ['question','notes','transition','caveat']:
            if s.get(key):lines.extend([s[key],''])
        if r.get('pace_review'):lines.extend(['请实测语速并压缩本页讲解。',''])
        for e in r['refs']:lines.append(f"- {e['file']}　p.{e['page']}　{e['quote']}")
    (out/'rehearsal.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
def inventory(d):
    return dict(size=[d.slide_width,d.slide_height],layouts=[dict(index=i,name=l.name,master=str(l.slide_master.part.partname),slots=[shape_info(s) for s in l.placeholders]) for i,l in enumerate(layout_bank(d))],
        slides=[dict(page=i,layout=s.slide_layout.name,design=pedigree(s.slide_layout),layout_part=str(s.slide_layout.part.partname),shapes=[shape_info(t) for t in shapes(s.shapes)],notes=s.notes_slide.notes_text_frame.text if s.has_notes_slide and s.notes_slide.notes_text_frame is not None else '') for i,s in enumerate(d.slides,1)])
def evidence(plan,base):
    spec=plan['brief']
    slides=plan['slides']
    need(spec['audience'] and spec['goal'] and len(slides)==spec['count']>0,'brief/count mismatch')
    need(all(type(s['seconds']) is int and s['seconds']>0 for s in slides),'timing')
    if spec.get('redistribute'):
        import math
        minimum=[s.get('fixed_seconds',max(1,math.ceil(len(re.findall(r'[\u3400-\u9fff]|[a-zA-Z0-9]+',s['notes']+s.get('transition','')))/spec['units_per_second'])+s.get('pause',0))) for s in slides]
        spare=spec['seconds']-sum(minimum)
        weights=[s['seconds'] if 'fixed_seconds' not in s else 0 for s in slides]
        need(spare>=0 and all(v>0 for v in minimum) and (sum(weights) or spare==0),'insufficient speaking time')
        raw=[spare*w/(sum(weights) or 1) for w in weights]
        values=[a+int(b) for a,b in zip(minimum,raw)]
        for j in sorted(range(len(values)),key=lambda j:raw[j]%1,reverse=True)[:spec['seconds']-sum(values)]:values[j]+=1
        for j,s in enumerate(slides):s['seconds']=values[j]
    need(sum(s['seconds'] for s in slides)==spec['seconds'],'time mismatch')
    files={};result=[];elapsed=0
    for i,s in enumerate(slides,1):
        need(s['title'] and s['notes'] and s['role'] and s['evidence'],'page incomplete')
        refs=[]
        for e in s['evidence']:
            src=base/e['file']
            if src not in files:files[src]=(sha(src.read_bytes()),pages(src))
            h,items=files[src]
            n=e['page']
            need(1<=n<=len(items) and compact(e['quote']) and compact(e['quote']) in compact(items[n-1]),'quote mismatch on slide '+str(i))
            refs.append(dict(e,sha256=h))
        result.append(dict(page=i,start=elapsed,stop=elapsed+s['seconds'],refs=refs,plan=s))
        elapsed+=s['seconds']
    specialize(plan,result)
    return result

def specialize(plan,rows):
    past=set()
    titles=set()
    for i,r in enumerate(rows):
        s=r['plan']
        need(s['title'] not in titles,'duplicated claim')
        titles.add(s['title'])
        need(s['question'] and s['takeaway'],'missing audience question or takeaway')
        need(set(s['requires'])<=past,'explain prerequisite first')
        need(not past.intersection(s['introduces']),'concept already introduced')
        past.update(s['introduces'])
        if i<len(rows)-1:
            need(s['transition'] and s['next']==rows[i+1]['plan']['role'],'missing handoff')
        r['speech_units']=len(re.findall(r'[\u3400-\u9fff]|[a-zA-Z0-9]+',s['notes']+s.get('transition','')))
        r['pace_review']=r['speech_units']>s['seconds']*plan['brief']['units_per_second']
    need(set(plan['brief']['goals_covered'])<=past,'unanswered objective')

def patch(slide,edits):
    log=[]
    for e in edits:
        matches=[s for s in shapes(slide.shapes) if s.shape_id==e['id']]
        need(len(matches)==1 and e['reason'] and e['old']!=e['new'],'bad target or reason')
        s=matches[0]
        frame=s.table.cell(*e['cell']).text_frame if 'cell' in e else s.text_frame
        r=frame.paragraphs[e['paragraph']].runs[e['run']]
        need(r.text==e['old'],'stale run on '+s.name)
        r.text=e['new'];log.append(e)
    return log

def chart_source(item,base):
    import csv,math
    src=base/item['file']
    need(sha(src.read_bytes())==item['sha256'] and item['locator'],'stale chart source')
    with src.open(encoding='utf-8-sig',newline='') as fp:rows=list(csv.reader(fp))
    fields=rows[0];labels=[r[0] for r in rows[1:]]
    need(len(fields)>=2 and len(rows)>1 and all(len(row)==len(fields) for row in rows),'chart shape')
    need(len(set(fields))==len(fields) and len(set(labels))==len(labels) and all(labels),'duplicate category')
    need(item['unit'] and all(h.endswith(' ('+item['unit']+')') for h in fields[1:]),'chart unit')
    series={key:[float(r[j]) for r in rows[1:]] for j,key in enumerate(fields) if j}
    need(all(math.isfinite(v) for col in series.values() for v in col),'chart values')
    return labels,series
def chart_fill(slide,item,base):
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE,XL_LEGEND_POSITION
    labels,series=chart_source(item,base)
    data=CategoryChartData()
    data.categories=labels
    for name,values in series.items():data.add_series(name,values)
    ph=slide.placeholders[item['idx']]
    need(not ph.text,'chart needs an empty placeholder')
    kind={'column':XL_CHART_TYPE.COLUMN_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS}[item['kind']]
    box=slide.shapes.add_chart(kind,ph.left,ph.top,ph.width,ph.height,data)
    box.name=item['locator']
    ph._element.getparent().remove(ph._element)
    chart=box.chart;chart.has_legend=True
    chart.legend.position=XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout=False
    chart.value_axis.has_title=True
    chart.value_axis.axis_title.text_frame.text=item['unit']
    if item['kind']=='column' and min(min(a) for a in series.values())>=0:chart.value_axis.minimum_scale=0
def audit_chart(slide,item,base):
    labels,series=chart_source(item,base)
    ch,=[s.chart for s in slide.shapes if s.has_chart and s.name==item['locator']]
    need([v.label for v in ch.plots[0].categories]==labels,'category drift')
    need({s.name:list(s.values) for s in ch.series}==series,'chart cache drift')
    import openpyxl
    book=openpyxl.load_workbook(io.BytesIO(ch.part.chart_workbook.xlsx_part.blob),read_only=True,data_only=True)
    try:
        rows=list(book.active.values)
        need(list(rows[0][1:])==list(series) and [r[0] for r in rows[1:]]==labels,'workbook drift')
        for i,v in enumerate(series.values(),1):need([r[i] for r in rows[1:]]==v,'workbook values')
    finally:book.close()
def reflow(deck,tpl):
    ratio=min(tpl.slide_width/deck.slide_width,tpl.slide_height/deck.slide_height)
    x=(tpl.slide_width-deck.slide_width*ratio)/2
    y=(tpl.slide_height-deck.slide_height*ratio)/2
    for slide in deck.slides:
        for shape in slide.shapes:
            if shape.is_placeholder and shape.has_text_frame:continue
            left,top,w,h=shape.left,shape.top,shape.width,shape.height
            need(None not in (left,top,w,h),'missing free object geometry')
            shape.left=round(x+ratio*left);shape.top=round(y+ratio*top)
            shape.width=round(ratio*w);shape.height=round(ratio*h)
            if shape.has_table:
                for col in shape.table.columns:col.width=round(col.width*ratio)
                for row in shape.table.rows:row.height=round(row.height*ratio)
    deck.slide_width=tpl.slide_width;deck.slide_height=tpl.slide_height
    return dict(scale=ratio,offset_emu=[x,y])
def audience(rows,out):
    script=[]
    for r in rows:
        s=r['plan']
        if 'question' in s:
            script.append(dict(page=r['page'],question=s['question'],answer=s['takeaway'],proof=[x['quote'] for x in r['refs']],time=[r['start'],r['stop']],transition=s.get('transition',''),review=r.get('pace_review')))
    if script:write(out/'questions.json',script)

def fill(slide,s,base):
    if 'chart' in s:chart_fill(slide,s['chart'],base)
    for idx,text in s['slots'].items():
        slot=slide.placeholders[int(idx)]
        need(slot.has_text_frame,'non-text slot')
        slot.text=text
    if 'image' in s:
        im=s['image']
        p=base/im['file']
        need(sha(p.read_bytes())==im['sha256'] and im['locator'],'image evidence')
        box=slide.placeholders[im['idx']]
        need(not box.text,'occupied image slot')
        with Image.open(p) as img:w,h=img.size
        scale=min(box.width/w,box.height/h)
        cx,cy=round(w*scale),round(h*scale)
        pic=slide.shapes.add_picture(str(p),box.left+(box.width-cx)//2,box.top+(box.height-cy)//2,cx,cy)
        pic.name=im['locator']
        box._element.getparent().remove(box._element)
    if 'table' in s:
        t=s['table'];box=slide.placeholders[t['idx']]
        rows=t['rows']
        need(not box.text and rows and rows[0] and all(len(r)==len(rows[0]) for r in rows),'table')
        height=min(box.height,Pt(t.get('pt',18)*2.6*len(rows)))
        tbl=slide.shapes.add_table(len(rows),len(rows[0]),box.left,box.top+(box.height-height)//3,box.width,height).table
        for i,row in enumerate(rows):
            for j,v in enumerate(row):
                cell=tbl.cell(i,j)
                cell.text=str(v)
                from pptx.enum.text import MSO_ANCHOR,PP_ALIGN
                cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                for par in cell.text_frame.paragraphs:
                    par.alignment=PP_ALIGN.CENTER
                    if 'pt' in t:par.font.size=Pt(t['pt'])
        box._element.getparent().remove(box._element)
def import_design(deck,tpl):
    need((deck.slide_width,deck.slide_height)==(tpl.slide_width,tpl.slide_height),'reflow required for aspect/size change')
    seen=set()
    def rename(part):
        if part in seen:return
        seen.add(part)
        original=str(part.partname)
        folder,leaf=original.rsplit('/',1)
        need('/slides/' not in original and original!='/ppt/presentation.xml','unsupported design link')
        part.partname=PackURI(folder+'/design_'+leaf)
        for rel in part.rels.values():
            if not rel.is_external:rename(rel.target_part)
    masters=list(tpl.slide_masters)
    for master in masters:rename(master.part)
    taken={str(part.partname) for part in deck.part.package.iter_parts()}
    need(not any(str(part.partname) in taken for part in seen),'design collision')
    lst=deck._element.find(qn('p:sldMasterIdLst'))
    for el in list(lst):
        rid=el.get(qn('r:id'));lst.remove(el);deck.part.drop_rel(rid)
    unique=2147483648
    for master in masters:
        rid=deck.part.relate_to(master.part,RT.SLIDE_MASTER)
        el=ET.SubElement(lst,qn('p:sldMasterId'),id=str(unique));el.set(qn('r:id'),rid);unique+=1
        for link in master._element.iter(qn('p:sldLayoutId')):
            link.set('id',str(unique));unique+=1
def adapt(slide,layout,s):
    slots={v.placeholder_format.idx:v for v in layout.placeholders}
    ids=set()
    for ph in slide.placeholders:
        idx=ph.placeholder_format.idx
        target=s.get('map',{}).get(str(idx),idx)
        need(target in slots and target not in ids,'missing/duplicate template slot '+str(target))
        ids.add(target)
        new=slots[target]
        need(ph.placeholder_format.type==new.placeholder_format.type or str(idx) in s.get('map',{}),'slot kind changed')
        old=ph._element.find('.//'+qn('p:ph'))
        old.attrib.clear();old.attrib.update(new._element.find('.//'+qn('p:ph')).attrib)
        if ph.has_text_frame:
            for node in ph._element.findall('./p:spPr/a:xfrm',ph._element.nsmap):
                node.getparent().remove(node)
            if s.get('inherit_text'):
                for rp in ph._element.iter(qn('a:rPr')):
                    rp.attrib.pop('sz',None)
                    for item in list(rp):
                        if ET.QName(item).localname in ['latin','ea','cs','solidFill']:rp.remove(item)
    for rel in list(slide.part.rels.values()):
        if rel.reltype==RT.SLIDE_LAYOUT:slide.part.drop_rel(rel.rId)
    slide.part.relate_to(layout.part,RT.SLIDE_LAYOUT)
def run(planfile,out):
    plan=json.loads(planfile.read_text(encoding='utf-8-sig'));base=planfile.parent
    mode=plan['mode']
    records=evidence(plan,base)
    path=base/plan['template' if mode=='build' else 'original']
    deck=source(path)
    out.mkdir(parents=True,exist_ok=True)
    final=out/'talk.pptx'
    need(final.resolve()!=path.resolve() and not final.exists(),'use fresh output directory')
    before=inventory(deck)
    write(out/'before.json',before)
    bank=layout_bank(deck)
    if mode=='build':
        for entry in list(deck.slides._sldIdLst):
            deck.slides._sldIdLst.remove(entry);deck.part.drop_rel(entry.rId)
    else:
        need(mode in ['edit','adapt'] and len(deck.slides)==len(records),'starting slide count')
        if mode=='adapt':
            template=source(base/plan['template']);bank=layout_bank(template)
            if plan.get('fit_template'):
                write(out/'reflow.json',reflow(deck,template))
            import_design(deck,template)
    expected=[];designs=[]
    for i,row in enumerate(records):
        s=row['plan']
        if mode=='build':
            slide=deck.slides.add_slide(bank[s['layout']]);fill(slide,s,base)
        else:
            slide=deck.slides[i]
            if mode=='adapt':adapt(slide,bank[s['layout']],s)
            row['changes']=patch(slide,s.get('edits',[]))
        if mode!='edit':
            need(0<=s['layout']<len(bank),'layout index')
        target=bank[s['layout']] if mode!='edit' else slide.slide_layout
        designs.append(pedigree(target))
        expected.append(str(target.part.partname))
        if mode=='build' or s.get('update_notes'):
            notes=slide.notes_slide.notes_text_frame
            need(notes is not None,'notes placeholder missing')
            notes.text='\n'.join(filter(None,[s['notes'],s.get('transition'),str(s['seconds'])+' s',' / '.join(e['file']+' p.'+str(e['page']) for e in row['refs'])]))
        elif s['notes']!=before['slides'][i]['notes']:
            raise ValueError('explicitly enable update_notes or use existing notes')
    buf=io.BytesIO();deck.save(buf)
    with zipfile.ZipFile(buf) as z,zipfile.ZipFile(path) as old:
        need(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),'invalid package')
        for name in old.namelist():
            if mode!='build' and name.startswith(('ppt/media/','ppt/charts/','ppt/embeddings/')):
                need(name in z.namelist() and old.read(name)==z.read(name),'media/chart changed '+name)
        diff=[n for n in set(z.namelist())|set(old.namelist()) if n not in z.namelist() or n not in old.namelist() or z.read(n)!=old.read(n)]
    buf.seek(0);after=inventory(Presentation(buf))
    need([p['layout_part'] for p in after['slides']]==expected,'layout drift')
    need([p['design'] for p in after['slides']]==designs,'template chain drift')
    if mode=='edit':
        import copy
        for rec,old,new in zip(records,before['slides'],after['slides']):
            expected_shapes=copy.deepcopy(old['shapes'])
            for e in rec.get('changes',[]):
                item=next(x for x in expected_shapes if x['id']==e['id'])
                if 'cell' in e:
                    x,y=e['cell']
                    item['table'][x][y]=item['table'][x][y].replace(e['old'],e['new'],1)
                else:item['paragraphs'][e['paragraph']][e['run']]=e['new']
            need(expected_shapes==new['shapes'],'unrequested edit on slide '+str(rec['page']))
            if not rec['plan'].get('update_notes'):need(old['notes']==new['notes'],'unrequested notes edit')
    buf.seek(0)
    reopened=Presentation(buf)
    for slide,r in zip(reopened.slides,records):
        if 'chart' in r['plan']:audit_chart(slide,r['plan']['chart'],base)
    audience(records,out)
    rehearsal(out,records)
    warnings=[]
    for row,p in zip(records,after['slides']):
        if mode=='edit' and not row.get('changes') and not row['plan'].get('update_notes'):
            need(p==before['slides'][row['page']-1],'locked slide changed')
        texts=[''.join(r) for s in p['shapes'] for r in s.get('paragraphs',[])]
        need(row['plan']['title'] in texts,'title not found '+str(row['page']))
        need(row['plan']['notes'] in p['notes'],'notes drift')
        for s in p['shapes']:
            x,y,w,h=s['box_pt']
            if None in [x,y,w,h] or x<0 or y<0 or x+w>deck.slide_width.pt+.1 or y+h>deck.slide_height.pt+.1:
                warnings.append([p['page'],s['id'],'inspect bounds'])
    final.write_bytes(buf.getvalue())
    write(out/'after.json',after)
    write(out/'evidence.json',dict(mode=mode,brief=plan['brief'],source=sha(path.read_bytes()),template=sha((base/plan['template']).read_bytes()) if mode!='edit' else None,output=sha(final.read_bytes()),changes=sorted(diff),review=warnings,pages=records))
    print(TRACK,mode,len(records),'pages;',len(warnings),'bounds warnings')

def preview(out):
    import pymupdf
    file=out/'talk.pdf'
    if not file.exists():
        office=shutil.which('soffice') or shutil.which('libreoffice')
        need(office,'export talk.pptx as talk.pdf in an actual renderer first')
        with tempfile.TemporaryDirectory() as temp:
            subprocess.run([office,'-env:UserInstallation='+Path(temp).as_uri(),'--headless','--convert-to','pdf','--outdir',str(out),str(out/'talk.pptx')],check=True,timeout=120)
    info=json.loads((out/'evidence.json').read_text('utf8'))
    need(sha((out/'talk.pptx').read_bytes())==info['output'] and file.stat().st_mtime>=(out/'talk.pptx').stat().st_mtime,'stale render')
    log=[]
    actual=inventory(source(out/'talk.pptx'))['slides']
    with pymupdf.open(file) as doc:
        need(len(doc)==len(info['pages']),'page count')
        for p,row in zip(doc,info['pages']):
            png=out/f'page-{p.number+1:02d}.png'
            pix=p.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5));pix.save(png)
            need(len(set(pix.samples))>2,'blank page')
            shapes_on_page=actual[p.number]['shapes']
            strings=[''.join(line) for shape in shapes_on_page for line in shape.get('paragraphs',[])]
            strings.extend(cell for shape in shapes_on_page for cells in shape.get('table',[]) for cell in cells)
            content=compact(p.get_text())
            missing=[s for s in strings if compact(s) and compact(s) not in content]
            log.append(dict(page=p.number+1,missing_text=missing,checked=len(strings),title_found=compact(row['plan']['title']) in compact(p.get_text()),fonts=sorted(set(f[3] for f in p.get_fonts())),images=len(p.get_images()),png_sha256=sha(png.read_bytes())))
    write(out/'render.json',dict(pdf=sha(file.read_bytes()),pages=log))
    need(all(p['title_found'] for p in log),'inspect PDF titles or font substitution')
    need(not any(p['missing_text'] for p in log),'missing text or table cells in PDF, inspect render.json')
    print('PDF pages checked',len(log))
if __name__=='__main__':
    cmd,*args=sys.argv[1:];args=list(map(Path,args))
    if cmd=='inspect':write(args[1],inventory(source(args[0])))
    elif cmd=='extract':write(args[1],pages(args[0]))
    elif cmd=='preview':preview(*args)
    elif cmd=='run':run(*args)
    elif cmd=='plan':print('checked',len(evidence(json.loads(args[0].read_text(encoding='utf-8-sig')),args[0].parent)),'pages')
    else:raise ValueError('inspect | extract | plan | run | preview')
