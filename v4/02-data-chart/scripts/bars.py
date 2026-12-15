"""Draw reported estimates and asymmetric intervals without inferring a statistic."""
from pathlib import Path
import csv,sys,json,math,hashlib
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from figure import choose_font, check
import xml.etree.ElementTree as ET

def run(spec,out):
    readonly='--check' in sys.argv
    cfg=json.loads(spec.read_text(encoding='utf-8-sig'))
    src=spec.parent/cfg['table']
    with src.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    check(len(set(r['id'] for r in rows))==len(rows)>0,'empty or duplicate IDs')
    check(len(set(r['label'] for r in rows))==len(rows),'duplicate category')
    labels=[r['label'] for r in rows]
    desc=cfg['axis']+' ('+cfg['unit']+')'
    title=cfg['title']
    notes=cfg['interval']
    check(bool(notes) and all(r['interval']==notes and r['unit']==cfg['unit'] for r in rows),'interval or unit mismatch')
    if readonly:
        from geometry import verify_intervals
        meta=json.loads((out/'mapping.json').read_text(encoding='utf8'))
        check(cfg==meta['spec'] and hashlib.sha256(src.read_bytes()).hexdigest()==meta['table_sha256'],'stale table or configuration')
        verify_intervals(ET.parse(out/'figure.svg'),rows,*cfg['limits'])
        for name,digest in meta['files'].items():
            check(hashlib.sha256((out/name).read_bytes()).hexdigest()==digest,'export changed '+name)
        print('reopened',len(rows),'intervals')
        return
    font=choose_font(cfg.get('font'),[title,notes,desc,*labels])
    mpl.rcParams.update({'font.family':font,'svg.fonttype':'none','pdf.fonttype':42,'axes.unicode_minus':False})
    fig,ax=plt.subplots(figsize=(8,max(3,1.6+.58*len(rows))),layout='constrained')
    index=[]
    lo,hi=cfg['limits']
    check(math.isfinite(lo) and math.isfinite(hi) and lo<=0<=hi and lo<hi,'need visible baseline')
    for i,r in enumerate(rows):
        a,b,c=[float(r[t]) for t in ['low','value','high']]
        check(lo<=a<=b<=c<=hi,'interval order or clipping '+r['id'])
        gid='estimate-'+str(i)
        bar=ax.barh(i,b,height=.55,color='#167B7D')[0]
        bar.set_gid(gid)
        err=ax.errorbar(b,i,xerr=[[b-a],[c-b]],color='#122339',capsize=5,lw=1.8)
        err.lines[2][0].set_gid('range-'+str(i))
        check(abs(bar.get_width()-b)<1e-10 and all(math.isclose(x,y,abs_tol=1e-10) for x,y in zip(err.lines[2][0].get_segments()[0][:,0],[a,c])),'geometry')
        index.append(dict(record=i+2,svg=gid,**r))
    ax.set_yticks(range(len(rows)),labels)
    ax.invert_yaxis()
    ax.set_xlim(lo,hi)
    ax.set_xlabel(desc+'    /    '+notes)
    ax.set_title(title,loc='left',pad=16,fontweight='bold',fontsize=16)
    ax.spines[:].set_visible(False)
    ax.axvline(0,color='#536173',lw=.9)
    ax.grid(axis='x',color='#D9E1E8')
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=8)
    out.mkdir(parents=True,exist_ok=True)
    for suffix in ['svg','png','pdf']:fig.savefig(out/('figure.'+suffix),dpi=300)
    plt.close(fig)
    svg=ET.parse(out/'figure.svg')
    check(all(svg.find(".//*[@id='%s%d']"%(p,i)) is not None for i in range(len(rows)) for p in ['estimate-','range-']),'missing svg marks')
    from geometry import verify_intervals
    verify_intervals(svg,rows,lo,hi)
    digest=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
    meta=dict(rows=index,table_sha256=digest(src),spec=cfg,files={p.name:digest(p) for p in out.glob('figure.*')})
    (out/'mapping.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    print('validated',len(rows),'records')

if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
