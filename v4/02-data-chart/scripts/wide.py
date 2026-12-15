"""Reshape a user-selected sheet without imputation, grouping, or unit conversion."""
from pathlib import Path
import csv,hashlib,json,math,sys

def run(spec,out):
    cfg=json.loads(spec.read_text(encoding='utf-8-sig'))
    src=spec.parent/cfg['file']
    if src.suffix.lower()=='.xlsx':
        import openpyxl
        wb=openpyxl.load_workbook(src,read_only=True,data_only=False)
        try:table=list(wb[cfg['sheet']].values)
        finally:wb.close()
    else:
        with src.open(encoding='utf-8-sig',newline='') as f:table=list(csv.reader(f))
    headers=table[cfg.get('header_row',1)-1]
    if len(set(headers))!=len(headers):raise ValueError('duplicate header')
    x=headers.index(cfg['x'])
    records=[];refs={}
    for key,label in cfg['series'].items():
        y=headers.index(key)
        if x==y:raise ValueError('duplicate coordinate column')
        for n,line in enumerate(table[cfg.get('header_row',1):],cfg.get('header_row',1)+1):
            def value(j):
                v=line[j]
                if v is None or isinstance(v,bool) or str(v).startswith('=') or not math.isfinite(float(v)):
                    raise ValueError(f'check row {n}, column {j+1}. Resolve missing values or formulas explicitly.')
                return str(v)
            uid=f'r{n}c{y+1}'
            records.append([uid,label,value(x),value(y),cfg['x_unit'],cfg['y_unit']])
            refs[uid]=dict(row=n,columns=[x+1,y+1],header=[headers[x],headers[y]])
    if not records or len(set(cfg['series'].values()))!=len(cfg['series']):raise ValueError('missing or merged series')
    out.mkdir(parents=True,exist_ok=True)
    with (out/'points.csv').open('x',encoding='utf8',newline='') as f:
        writer=csv.writer(f);writer.writerow('id series x y x_unit y_unit'.split());writer.writerows(records)
    (out/'cells.json').write_text(json.dumps(dict(source=cfg,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),records=refs),ensure_ascii=False,indent=2),encoding='utf8')
    print(len(records),'source coordinates')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

