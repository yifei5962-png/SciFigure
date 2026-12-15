"""Draw vector cells, retain missingness, and independently verify SVG color mapping."""
import csv,sys,math,hashlib,json
from pathlib import Path
import xml.etree.ElementTree as ET
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from figure import choose_font,check
def run(spec,out):
    cfg=json.loads(spec.read_text('utf-8-sig'))
    src=spec.parent/cfg['table']
    with src.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.reader(f))
    head=rows[0][1:];labels=[r[0] for r in rows[1:]]
    check(all(len(set(x))==len(x)>0 and all(x) for x in (head,labels)),'duplicate axes')
    check(all(len(r)==len(head)+1 for r in rows),'ragged table')
    lo,hi=cfg['limits'];check(math.isfinite(lo) and math.isfinite(hi) and lo<hi,'bad limits')
    check(cfg['unit'] and cfg['title'],'labels')
    font=choose_font(cfg.get('font'),head+labels+[cfg['title'],cfg['unit']])
    mpl.rcParams.update({'font.family':font,'svg.fonttype':'none','pdf.fonttype':42,'axes.unicode_minus':False})
    palette=mpl.colormaps[cfg.get('palette','viridis')]
    norm=mpl.colors.Normalize(lo,hi)
    m,n=len(labels),len(head)
    fig,ax=plt.subplots(figsize=(max(6,n*1.25+2),max(3,m*.7+1.6)),layout='constrained')
    index=[]
    for i,row in enumerate(rows[1:]):
        for j,raw in enumerate(row[1:]):
            val=None if raw in cfg['missing'] else float(raw)
            check(val is None or lo<=val<=hi,'value outside scale')
            color='#e4e8ef' if val is None else mpl.colors.to_hex(palette(norm(val)))
            key=f'r{i+2}c{j+2}'
            ax.add_patch(Rectangle((j,i),1,1,facecolor=color,edgecolor='white',gid=key))
            lum=sum(a*b for a,b in zip(mpl.colors.to_rgb(color),[.213,.715,.072]))
            ax.text(j+.5,i+.5,raw if val is not None else 'NA',ha='center',va='center',color='white' if lum<.48 else '#071529',gid='value-'+key)
            index.append(dict(id=key,row=row[0],column=head[j],raw=raw,value=val,color=color))
    ax.set(xlim=(0,n),ylim=(m,0))
    ax.set_xticks([j+.5 for j in range(n)],head)
    ax.set_yticks([i+.5 for i in range(m)],labels)
    ax.spines[:].set_visible(False);ax.tick_params(length=0,pad=8)
    ax.set_title(cfg['title'],loc='left',pad=12,weight='bold')
    fig.colorbar(mpl.cm.ScalarMappable(norm=norm,cmap=palette),ax=ax,label=cfg['unit'])
    out.mkdir(exist_ok=True,parents=True)
    for ext in ['svg','pdf','png']:fig.savefig(out/('figure.'+ext),dpi=300)
    plt.close(fig)
    root=ET.parse(out/'figure.svg')
    for cell in index:
        k=cell['id']
        check(cell['color'] in root.find(".//*[@id='%s']/{*}path"%k).get('style'),'color '+k)
        check(''.join(root.find(".//*[@id='value-%s']"%k).itertext()).strip()==(cell['raw'] if cell['value'] is not None else 'NA'),'text '+k)
    (out/'mapping.json').write_text(json.dumps(dict(spec=cfg,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),cells=index),ensure_ascii=False,indent=2),encoding='utf8')
    print(len(index),'cells',sum(c['value'] is None for c in index),'missing')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

