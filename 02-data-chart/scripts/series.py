"""Source-bound point/line chart for numeric CSV; never aggregate or impute."""
import argparse,shutil,math,csv,re
from pathlib import Path
from xml.etree import ElementTree as ET
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from figure import read,save,sha,check,unique,choose_font
from PIL import Image

def records(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows=list(csv.DictReader(f))
    unique(rows)
    return rows

def check_chart(spec,out):
    """Reopen original CSV and exported SVG. Recalculate points without ax.transData."""
    d=read(spec)
    src=spec.parent/d['table']
    mapping=read(out/'mapping.json')
    check(sha(src)==mapping['sha256']==sha(out/'points.csv'),'stale CSV')
    check(read(out/'series.json')==dict(d,table='points.csv'),'stale series specification')
    rows=records(src)
    points=unique(mapping['points'])
    check(set(points)=={r['id'] for r in rows},'point id mismatch')
    check(list(mapping['palette'].items())==list(d['palette'].items()),'palette mismatch')
    check(set(d['palette'])=={r['series'] for r in rows},'series mismatch')
    root=ET.parse(out/'figure.svg').getroot()
    ids={el.get('id'):el for el in root.iter() if el.get('id')}
    check(len(ids)==len(root.findall('.//*[@id]')),'duplicate SVG ids')
    rects=root.findall('.//{*}clipPath/{*}rect')
    check(len(rects)==1,'expected a single rectangular plotting area')
    left,top,width,height=[float(rects[0].get(k)) for k in ('x','y','width','height')]
    check(width>0 and height>0,'invalid plot area')
    def label(tag):
        check(tag in ids,'missing '+tag)
        return ''.join(ids[tag].itertext()).strip()
    def marker(el):
        href=el.get('{http://www.w3.org/1999/xlink}href',el.get('href',''))
        check(href.startswith('#') and href[1:] in ids,'broken marker reference')
        style=dict(pair.strip().split(':',1) for pair in el.get('style','').split(';') if ':' in pair)
        return href,style.get('fill','').strip().lower()
    def fraction(axis,value):
        cfg=d[axis]
        lo,hi=mapping['limits'][axis]
        if cfg.get('scale','linear')=='log':lo,hi,value=map(math.log10,(lo,hi,value))
        return (value-lo)/(hi-lo)
    for axis in 'xy':
        cfg=d[axis]
        if 'limits' in cfg:check(mapping['limits'][axis]==cfg['limits'],'axis limits '+axis)
        check(label('axis-'+axis)==cfg['label']+' ('+cfg['unit']+')','axis label '+axis)
    check(len(ids['legend'].findall('.//{*}use'))==len(d['palette']),'legend size')
    for i,(name,color) in enumerate(d['palette'].items()):
        tag='series-'+str(i)
        check(label('legend-name-'+str(i))==name,'legend name '+name)
        key=ids['legend-mark-'+str(i)].findall('.//{*}use')
        check(len(key)==1 and marker(key[0])[1]==color.lower(),'legend color '+name)
        marks=ids[tag].findall('.//{*}use')
        source=[(line,r) for line,r in enumerate(rows,2) if r['series']==name]
        check(len(marks)==len(source),'SVG point count '+name)
        for el,(line,r) in zip(marks,source):
            rid=r['id'];p=points[rid]
            xy=[float(r[k]) for k in 'xy']
            check(all(r[k+'_unit']==d[k]['unit'] for k in 'xy'),'unit mismatch '+rid)
            check((p['xy'],p['series'],p['svg'],p['source'])==
                  (xy,name,tag,'points.csv#record='+str(line)),'mapping mismatch '+rid)
            check(marker(el)==marker(key[0]),'marker or color mismatch '+rid)
            target=[left+width*fraction('x',xy[0]),top+height*(1-fraction('y',xy[1]))]
            pos=[float(el.get(k)) for k in 'xy']
            check(math.dist(pos,target)<.01 and math.dist(p['pt'],target)<.01,'SVG point displacement '+rid)
    print('Verified',len(points),'CSV records and SVG markers,',len(d['palette']),'legend entries')

def chart(spec,out):
    d=read(spec);path=spec.parent/d['table']
    rows=records(path);palette=d['palette']
    check(rows and set(palette)=={r['series'] for r in rows},'series and palette differ')
    check(len(palette)<=8 and len({c.lower() for c in palette.values()})==len(palette),'ambiguous palette')
    check(all(re.fullmatch('#[a-fA-F0-9]{6}',v) for v in palette.values()),'RGB required')
    width,height=d.get('size_pt',[560,330]);dpi=d.get('dpi',300)
    check(min(width,height,dpi)>0 and width*height*(dpi/72)**2<80000000,'invalid canvas')
    labels=[d['title'],*palette]+[d[k][field] for k in 'xy' for field in ('unit','label')]
    font=choose_font(d.get('font'),labels)
    mpl.rcParams.update({'font.family':font,'svg.fonttype':'none','pdf.fonttype':42,'text.parse_math':False,'svg.hashsalt':'series'})
    fig=plt.figure(figsize=(width/72,height/72),dpi=72)
    ax=fig.add_axes([.14,.18,.80,.57]);ax.set_axisbelow(True)
    fig.text(.065,.91,d['title'],weight='bold',size=15,color='#162C43',gid='heading')
    ax.spines[['top','right']].set_visible(False)
    for sp in ('bottom','left'):ax.spines[sp].set_color('#92A6B5')
    ax.grid(axis='y',color='#DCE5ED',linewidth=.65)
    ax.tick_params(colors='#405669',labelsize=9)
    for key in 'xy':
        cfg=d[key]
        check(cfg['unit'] and cfg['label'],'label and unit required')
        getattr(ax,'set_'+key+'label')(cfg['label']+' ('+cfg['unit']+')',color='#24394F',labelpad=7,gid='axis-'+key)
        scale=cfg.get('scale','linear')
        check(scale in ('linear','log'),'unsupported axis scale')
        getattr(ax,'set_'+key+'scale')(scale)
        if scale=='log':
            # Math parsing is off to keep literal scientific labels editable in SVG.
            axis=getattr(ax,key+'axis')
            axis.set_major_formatter(mpl.ticker.LogFormatter())
            axis.set_minor_formatter(mpl.ticker.LogFormatter())
        if 'limits' in cfg:
            lo,hi=cfg['limits']
            check(math.isfinite(lo) and math.isfinite(hi) and lo!=hi,'invalid limits')
            check(scale!='log' or min(lo,hi)>0,'nonpositive log limits')
            getattr(ax,'set_'+key+'lim')(lo,hi)
    marks=[];points=[];mode=d.get('mode','scatter')
    marker_pt=d.get('marker_pt',6)
    check(math.isfinite(marker_pt) and marker_pt>0,'invalid marker size')
    check(mode in ('line','scatter'),'unsupported chart')
    for i,(series,color) in enumerate(palette.items()):
        data=[]
        for line,r in enumerate(rows,2):
            if r['series']!=series:continue
            xy=tuple(float(r[k]) for k in 'xy')
            for k,val in zip('xy',xy):
                check(r[k+'_unit']==d[k]['unit'] and math.isfinite(val),'unit/value error '+r['id'])
                if d[k].get('scale')=='log':check(val>0,'nonpositive log value')
            data.append((xy,line,r['id']))
        if mode=='line':
            check(all(a[0][0]<b[0][0] for a,b in zip(data,data[1:])),'line needs strictly increasing x in source order')
        xy=[v[0] for v in data]
        obj,=ax.plot(*zip(*xy),ls='-' if mode=='line' else 'none',color=color,marker='os^DvP<X'[i],
            ms=marker_pt,mec='white',mew=.7,lw=1.7,label=series,gid='series-'+str(i))
        marks.append(obj)
        for coords,line,rid in data:points.append(dict(id=rid,series=series,xy=coords,source='points.csv#record='+str(line),svg='series-'+str(i)))
    legend=ax.legend(handles=marks,loc='lower left',bbox_to_anchor=(0,1.01),ncol=min(4,len(marks)),frameon=False,borderaxespad=0)
    legend.set_gid('legend')
    for i,(line,text) in enumerate(zip(legend.get_lines(),legend.get_texts())):
        line.set_gid('legend-mark-'+str(i))
        text.set_gid('legend-name-'+str(i))
    import warnings
    with warnings.catch_warnings():
        warnings.filterwarnings('error',message='Glyph .*')
        fig.canvas.draw()
    check([t.get_text() for t in legend.get_texts()]==list(palette),'legend drift')
    for p in points:
        pos=ax.transData.transform(p['xy'])
        check(ax.bbox.contains(*pos),'clipped point '+p['id'])
        check(all(math.isclose(x,y,abs_tol=1e-8) for x,y in zip(ax.transData.inverted().transform(pos),p['xy'])),'transform error')
        p['pt']=[float(pos[0]),height-float(pos[1])]
    for txt in fig.findobj(mpl.text.Text):
        if txt.get_visible() and txt.get_text() and txt in [*fig.texts,*ax.get_xticklabels(),*ax.get_yticklabels(),ax.xaxis.label,ax.yaxis.label,*legend.get_texts()]:
            x,y,u,v=txt.get_window_extent().extents
            if txt in ax.get_xticklabels() and not 0<=(x+u)/2<=width:continue
            if txt in ax.get_yticklabels() and not 0<=(v+y)/2<=height:continue
            check(x>=0 and y>=0 and u<=width and v<=height,'cropped text '+txt.get_text())
    out.mkdir(exist_ok=True,parents=True)
    for ext in ['svg','pdf','png']:fig.savefig(out/('figure.'+ext),dpi=dpi)
    limits={k:[float(x) for x in getattr(ax,'get_'+k+'lim')()] for k in 'xy'}
    plt.close(fig)
    if path.resolve()!=(out/'points.csv').resolve():shutil.copyfile(path,out/'points.csv')
    d['table']='points.csv';save(out/'series.json',d)
    with Image.open(out/'figure.png') as im:im.load();size=im.size
    save(out/'mapping.json',dict(sha256=sha(path),pixels=size,points=points,palette=palette,font=font,limits=limits))
    check_chart(spec,out)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--check',action='store_true',help='reopen existing chart against source without writing')
    a=p.parse_args()
    try:(check_chart if a.check else chart)(a.spec,a.out)
    except (ValueError,KeyError,TypeError,OSError,ET.ParseError,UserWarning,ZeroDivisionError) as exc:
        p.error(str(exc))
