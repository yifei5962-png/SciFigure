"""SciFigure • evidence-bound diagrams. Python 3.9+, Matplotlib 3.6+."""
import argparse, csv, hashlib, json, math, os, re, sys
from pathlib import Path
import xml.etree.ElementTree as ET
from route import orthogonal, simplify
from collections import defaultdict
from itertools import combinations

def check(ok,msg):
    if not ok: raise ValueError(msg)

def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def unique(rows):
    ans={}
    for row in rows:
        k=row['id']
        check(re.fullmatch('[A-Za-z][A-Za-z0-9_.-]*',k) and k not in ans,'duplicate/invalid id '+k)
        ans[k]=row
    return ans

def choose_font(requested, labels):
    """Resolve the regular and bold faces that Matplotlib will actually use."""
    from matplotlib import font_manager as fm
    available={f.name for f in fm.fontManager.ttflist}
    if requested and requested not in available:
        raise ValueError('font unavailable: '+requested)
    # Most Linux TTC installations expose the Japanese face of Noto Sans CJK.
    families=['Microsoft YaHei','Noto Sans CJK SC','Noto Sans SC','Source Han Sans SC',
              'WenQuanYi Zen Hei','Noto Sans CJK JP','Source Han Sans CN','PingFang SC',
              'DengXian','SimHei','SimSun','Arial Unicode MS','DejaVu Sans']
    codes={ord(c) for value in labels for c in str(value) if not c.isspace()}
    for name in ([requested] if requested else families):
        if name not in available:continue
        try:
            for weight in ('normal','bold'):
                path=fm.findfont(fm.FontProperties(family=[name],weight=weight),fallback_to_default=False)
                if codes.difference(fm.get_font(path).get_charmap()):break
            else:return name
        except (OSError,RuntimeError,ValueError):
            continue
    raise ValueError('missing glyphs or unreadable font ('+(requested or 'auto')+
                     '); install a font covering all labels and set font to its family name')

def render(path,out,patch=None):
    import matplotlib as mpl
    mpl.use('Agg')
    from matplotlib import pyplot as plt
    from matplotlib.patches import FancyBboxPatch, Polygon, Ellipse
    from matplotlib.lines import Line2D
    d=read(path)
    out.mkdir(exist_ok=True,parents=True)
    nodes=d['nodes']; edges=d.get('edges',[]); groups=d.get('groups',[])
    index=unique(nodes+edges+groups)
    changes=[]
    if patch:
        for op in read(patch):
            obj=index[op['id']]; key=op['key']
            check(not ('row' in obj and key in ('value','class','unit')), 'edit the linked CSV instead')
            check(key!='id' and key in obj and obj[key]==op['old'] and op['reason'].strip(),'stale or invalid patch')
            obj[key]=op['new']; changes.append(op)
            if key in ('label','value','kind','from','to','class','unit'):
                check(op.get('source'),'new source required')
                obj['source']=op['source']
    n=unique(nodes); check(n,'no nodes')
    issues=[]
    for k,o in index.items():
        check(o.get('source','').strip(),'missing source '+k)
    colors=d['palette']
    check(all(re.fullmatch('#[0-9A-Fa-f]{6}',v) for v in colors.values()),'use #RRGGBB')
    for o in nodes:
        if 'row' not in o: check(o['class'] in colors,'unknown class '+o['id'])
        else: check('table' in d,'row requires table')
    kinds={'flow':'→','activate':'+','inhibit':'−','associate':'—','uncertain':'?','both':'↔'}
    for e in edges:
        check(e['from'] in n and e['to'] in n and e['kind'] in kinds,'invalid relation '+e['id'])
        check(e['from']!=e['to'],'draw self loop explicitly in custom layout')
    sources={}
    if 'table' in d:
        f=Path(path).parent/d['table']
        with f.open(encoding='utf-8-sig',newline='') as fp: rows=unique(list(csv.DictReader(fp)))
        sources[d['table']]=sha(f)
        for o in nodes:
            if 'row' not in o: continue
            r=rows[o['row']]
            check(r['class'] in colors and math.isfinite(float(r['value'])),'bad table row')
            check(r['unit'].strip(),'missing unit, use 1 for dimensionless')
            for key in ['value','class','unit']: o[key]=r[key]
            o['data_source']='source.csv#id='+r['id']
    if d.get('legend',True):
        unused=set(colors)-{o['class'] for o in nodes}
        if unused:issues.append('unused legend categories '+','.join(sorted(unused)))
        if len(set(c.lower() for c in colors.values()))!=len(colors):issues.append('duplicate legend color')
    width,height=d.get('size_pt',[720,400]); dpi=d.get('dpi',300)
    check(width>0 and height>0 and dpi>0 and width*height*(dpi/72)**2<80000000,'unsafe export size')
    labels=[d.get('title',''),d.get('subtitle','')]
    if d.get('legend',True):labels.extend(colors)
    labels.extend(o.get(key,'') for o in index.values() for key in ('label','value','unit'))
    font=choose_font(d.get('font'),labels)
    mpl.rcParams.update({'font.family':font,'svg.fonttype':'none','pdf.fonttype':42,'svg.hashsalt':'scifigure','text.parse_math':False})
    fig=plt.figure(figsize=(width/72,height/72),dpi=72,facecolor='white')
    ax=fig.add_axes([0,0,1,1]); ax.set(xlim=(0,width),ylim=(height,0));ax.axis('off')
    ink='#162C43'; muted='#48647C'; line='#CBD8DF'
    texts=[]; boxes={}; placements={}; fs=d.get('font_pt',11)
    def label(x,y,s,size,tag,align='center',color=ink,bold=False,bg=False):
        t=ax.text(x,y,str(s),va='center',ha=align,fontsize=size,color=color,weight='bold' if bold else 'normal',
                  gid='text-'+tag,zorder=7,linespacing=1.28,bbox=dict(facecolor='white',edgecolor='none',pad=1) if bg else None)
        texts.append((tag,t));return t
    def rect(x,y,w,h,fill,border,tag,level=2,r=6):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0,rounding_size='+str(r),
                    facecolor=fill,edgecolor=border,lw=1,gid=tag,zorder=level))
    def stroke(points,c,tag,lw=1.25,style='-',z=3):
        ax.add_line(Line2D(*zip(*points),color=c,lw=lw,ls=style,gid=tag,zorder=z,solid_capstyle='round'))
    if d.get('title'): label(22,23,d['title'],fs*1.48,'heading','left',bold=True)
    if d.get('subtitle'): label(23,46,d['subtitle'],fs*.88,'subheading','left',muted)
    if d.get('title'): stroke([(22,62),(width-22,62)],line,'rule',.7)
    ranks={k:0 for k in n}
    for _ in n:
        prev=dict(ranks)
        for e in edges:
            if e['kind'] in ('associate','both') or e.get('via'):continue
            a,b=e['from'],e['to'];ranks[b]=max(ranks[b],prev[a]+1)
        if prev==ranks:break
    check(prev==ranks or all('xy' in o for o in nodes),'cycle: specify xy and via for feedback')
    cols=defaultdict(list)
    for k in n:cols[ranks[k]].append(k)
    top=78 if d.get('title') else 12
    bottom=height-50
    for k,o in n.items():
        col=cols[ranks[k]]; cw=(width-28)/(max(ranks.values())+1)
        x,y=o.get('xy',[14+cw*(ranks[k]+.5),top+(bottom-top)*(col.index(k)+.5)/len(col)])
        w,h=o.get('wh',[min(158,cw*.72),58])
        check(w>0 and h>0,'nonpositive size')
        boxes[k]=(x-w/2,y-h/2,x+w/2,y+h/2)
        placements[k]=(x,y,w,h)
    def inside(a,b):return a[0]>=b[0] and a[1]>=b[1] and a[2]<=b[2] and a[3]<=b[3]
    def overlap(a,b):return min(a[2],b[2])-max(a[0],b[0])>.2 and min(a[3],b[3])-max(a[1],b[1])>.2
    page=(0,0,width,height)
    for a,b in combinations(n,2):
        if overlap(boxes[a],boxes[b]):issues.append('node collision '+a+' '+b)
    for g in groups:
        x,y,w,h=g['rect']; k=g['id']; bounds=(x,y,x+w,y+h)
        if not inside(bounds,page):issues.append('group cropped '+k)
        for j in g['members']:check(inside(boxes[j],bounds),'group containment '+k+'/'+j)
        rect(x,y,w,h,'#F3F7FA',line,'group-'+k,1,10)
        label(x+12,y+15,g['label'],fs*.9,'group-'+k,'left',muted,True)
    for k,(x,y,w,h) in placements.items():
        o=n[k]; c=colors[o['class']]
        if not inside(boxes[k],page): issues.append('cropped '+k)
        shape=o.get('shape','box');check(shape in ('box','ellipse','diamond'),'unknown shape')
        if shape=='box':
            rect(x-w/2,y-h/2,w,h,'white',c,'node-'+k,4)
            stroke([(x-w/2+9,y-h/2+1),(x+w/2-9,y-h/2+1)],c,'accent-'+k,2.8,z=5)
        else:
            kw=dict(facecolor='white',edgecolor=c,lw=1.5,gid='node-'+k,zorder=4)
            ax.add_patch(Ellipse((x,y),w,h,**kw) if shape=='ellipse' else Polygon([(x-w/2,y),(x,y-h/2),(x+w/2,y),(x,y+h/2)],**kw))
        val='value' in o
        s=o['label']
        if d.get('wrap',True) and '\n' not in s and not val:
            from matplotlib.font_manager import FontProperties
            prop=FontProperties(family=font,size=fs,weight='bold')
            measure=lambda v: fig.canvas.get_renderer().get_text_width_height_descent(v,prop,False)[0]
            limit=w*{'box':.89,'diamond':.58,'ellipse':.76}[shape]
            if measure(s)>limit:
                lines=['']
                for part in re.findall(r'[A-Za-z0-9_./+%-]+|.',s):
                    if lines[-1] and measure(lines[-1]+part)>limit:lines.append('')
                    lines[-1]+=part
                if len(lines)==2 and re.fullmatch('[一-鿿]+',s):
                    mid=(len(s)+1)//2
                    lines=[s[:mid],s[mid:]]
                s='\n'.join(z.strip() for z in lines)
        label(x,y-(fs*.85 if val else 0),s,fs,'node-'+k,bold=True)
        if val:
            check(str(o.get('unit','')).strip() and math.isfinite(float(o['value'])),'missing value/unit '+k)
            label(x,y+fs*.94,str(o['value'])+' '+o['unit'],fs*.94,'value-'+k,color=muted)
    def clip(k,p):
        x,y,w,h=placements[k];dx=p[0]-x;dy=p[1]-y
        a,b=abs(dx)*2/w,abs(dy)*2/h
        q={'box':max(a,b),'diamond':a+b,'ellipse':math.hypot(a,b)}[n[k].get('shape','box')]
        check(q>1,'route waypoint inside node '+k)
        return x+dx/q,y+dy/q
    def crossing(p,q,r):
        lo,hi=0,1
        for i in (0,1):
            delta=q[i]-p[i]
            if not delta:
                if not r[i]<p[i]<r[i+2]:return False
            else:
                u,v=sorted(((r[i]-p[i])/delta,(r[i+2]-p[i])/delta))
                lo,hi=max(lo,u),min(hi,v)
        return lo<hi
    routes={};occupied=[];rerouted=[]
    def obstructed(e):
        a,b=e['from'],e['to']
        return not e.get('via') and any(j not in (a,b) and crossing(placements[a][:2],placements[b][:2],
                (x-4,y-4,u+4,v+4)) for j,(x,y,u,v) in boxes.items())
    for e in sorted(edges,key=obstructed):
        a,b,k,kind=e['from'],e['to'],e['id'],e['kind']
        start,end=placements[a][:2],placements[b][:2]
        via=e.get('via',[])
        mode=e.get('routing',d.get('routing','auto'))
        if not via and (mode=='orthogonal' or (mode=='auto' and obstructed(e))):
            via=orthogonal(a,b,boxes,(6,top-6,width-6,height-47 if d.get('legend',True) else height-6),occupied)
            rerouted.append(k)
        pts=[start]+via+[end]
        pts[0],pts[-1]=clip(a,pts[1]),clip(b,pts[-2])
        if k in rerouted:
            pts=simplify(pts)
            if len(pts)==4:
                for j,node,step in [(0,a,1),(-1,b,-1)]:
                    if n[node].get('shape','box')!='box':continue
                    axis=0 if pts[j][0]==pts[j+step][0] else 1
                    if any(math.dist(pts[j],z)<7 for pair in occupied for z in pair):
                        amount=math.copysign(placements[node][axis+2]*.28,pts[j+2*step][axis]-pts[j][axis])
                        for idx in (j,j+step):
                            v=list(pts[idx]);v[axis]+=amount;pts[idx]=tuple(v)
        occupied.extend(zip(pts,pts[1:]))
        routes[k]=pts
        c='#AA3B34' if kind=='inhibit' else muted
        for p,q in zip(pts,pts[1:]):
            for j,r in boxes.items():
                if j not in (a,b) and crossing(p,q,r): issues.append('edge crosses node '+k+'/'+j)
            if not all(0<=xx<=width and 0<=yy<=height for xx,yy in (p,q)):issues.append('route cropped '+k)
        stroke(pts,c,'edge-'+k,1.45,'--' if kind=='uncertain' else '-')
        def head(p,q,suffix):
            dx=q[0]-p[0];dy=q[1]-p[1];length=math.hypot(dx,dy)
            check(length>=8,'short terminal segment '+k)
            u,v=dx/length,dy/length
            def pt(l,t):return (q[0]-l*u-t*v,q[1]-l*v+t*u)
            if kind=='inhibit':stroke([pt(2,-6),pt(2,6)],c,'bar-'+k,2.3)
            else:ax.add_patch(Polygon([pt(1,0),pt(8,3.3),pt(8,-3.3)],color=c,gid='arrow-'+k+suffix,zorder=3))
        if kind!='associate':head(pts[-2],pts[-1],'_end')
        if kind=='both':head(pts[1],pts[0],'_start')
        if e.get('label'):
            p,q=max(zip(pts,pts[1:]),key=lambda z:math.dist(*z))
            x,y=e.get('label_xy',[(p[0]+q[0])/2,(p[1]+q[1])/2-12])
            label(x,y,e['label'],fs*.82,'edge-'+k,color=c,bg=True)
    if d.get('legend',True):
        stroke([(22,height-43),(width-22,height-43)],line,'legend-rule',.7)
        for i,(name,c) in enumerate(colors.items()):
            x=24+i*(width-42)/len(colors)
            rect(x,height-27,9,9,c,c,'key-'+str(i),2,2)
            label(x+16,height-22,name,fs*.9,'legend-'+str(i),'left')
    import warnings
    with warnings.catch_warnings(record=True) as ws:
        warnings.simplefilter('always')
        fig.canvas.draw()
        bounds={}
        for tag,t in texts:
            r=t.get_window_extent(); box=(r.x0,height-r.y1,r.x1,height-r.y0)
            bounds[tag]=box
            if not inside(box,page): issues.append('text cropped '+tag)
            owner=tag.split('-',1)[1] if tag.startswith(('node-','value-')) else None
            if owner and not inside(box,boxes[owner]):issues.append('label overflow '+tag)
            for j,r in boxes.items():
                if j!=owner and overlap(box,r):issues.append('text hits node '+tag+'/'+j)
        for a,b in combinations(bounds,2):
            if overlap(bounds[a],bounds[b]):issues.append('text collision '+a+'/'+b)
        for ext in ['svg','png','pdf']:
            fig.savefig(out/('figure.'+ext),dpi=dpi,metadata={'Creator':'SciFigure'} if ext!='png' else None)
        issues.extend(str(w.message) for w in ws if 'Glyph' in str(w.message))
    plt.close(fig)
    svg=out/'figure.svg'
    import html
    raw=svg.read_text(encoding='utf8')
    for k,obj in index.items():
        prefix='node-' if k in n else 'group-' if obj in groups else 'edge-'
        marker='<g id="'+prefix+k+'">'
        desc=html.escape(obj['source'],quote=True)
        raw=raw.replace(marker,marker[:-1]+' data-source="'+desc+'"><title>'+html.escape(obj.get('label') or k)+'</title>')
    svg.write_text(raw,encoding='utf8')
    root=ET.parse(svg).getroot()
    ids={a.get('id') for a in root.iter()}
    check(all('node-'+k in ids for k in n) and all('edge-'+e['id'] in ids for e in edges),'missing SVG objects')
    check(root.findall('.//{http://www.w3.org/2000/svg}text'),'flattened labels')
    from PIL import Image
    with Image.open(out/'figure.png') as img:
        img.load(); px=img.size
        check(any(lo!=hi for lo,hi in img.convert('RGB').getextrema()),'blank PNG')
    pdf=(out/'figure.pdf').read_bytes()
    check(pdf.startswith(b'%PDF-') and b'%%EOF' in pdf[-100:],'broken PDF')
    if b'/FontFile' not in pdf:issues.append('PDF font embedding unverified')
    save(out/'model.json',d)
    if 'table' in d:
        import shutil
        target=out/'source.csv'
        if f.resolve()!=target.resolve():shutil.copyfile(f,target)
        d['table']='source.csv'; save(out/'model.json',d)
    save(out/'audit.json',dict(input_sha256=sha(Path(path)),tables=sources,changes=changes,
        elements=list(index.values()),layout=placements,routes=routes,rerouted=rerouted,palette=colors,font=font,size_pt=[width,height],
        png_px=px,dpi=dpi,issues=sorted(set(issues)),files={p.name:sha(p) for p in out.glob('figure.*')},
        scope='Geometry and export checks only. Inspect appearance, evidence and case contract separately.'))
    print(json.dumps(dict(issues=sorted(set(issues)),png_px=px)))
    return 2 if issues else 0

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('model',type=Path);p.add_argument('out',type=Path);p.add_argument('--patch',type=Path)
    a=p.parse_args()
    try: sys.exit(render(a.model,a.out,a.patch))
    except (ValueError,KeyError,TypeError,OSError,ImportError) as e:
        sys.exit('Input or environment error: '+str(e))
