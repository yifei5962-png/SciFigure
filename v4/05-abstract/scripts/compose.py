"""Build a linked, evidence-checked diagram from UTF-8 statements."""
import sys, json, hashlib
from pathlib import Path
from figure import render
from verify import verify

def need(ok, msg):
    if not ok: raise ValueError(msg)

def write(p, obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')

def domain(data,nodes,edges,refs):
    roles=['problem','method','finding']
    spine=data['spine']
    if len(spine)==4:roles.append('conclusion')
    need([nodes[k]['role'] for k in spine]==roles,'require a single narrative')
    need(all(any(e['from']==a and e['to']==b and e['kind']=='flow' for e in edges)
             for a,b in zip(spine,spine[1:])),'broken reading order')
    x,y=data['figure']['size_pt']
    lo,hi=data['ratio_range']
    need(lo<=x/y<=hi,'target aspect ratio')
    result=nodes[spine[2]]
    claim=refs[result['id']]['text']
    if len(spine)==4:
        limit=nodes[spine[-1]]
        need(any(t in limit['label'] for t in data['retain']),'show scope in conclusion')
        claim+=' '+refs[limit['id']]['text']
    caption=data['caption']
    need(all(t and t in claim and t in caption for t in data['retain']),'lost qualifier or value')
    import re
    numbers=lambda s:re.findall(r'[+−-]?\d+(?:\.\d+)?%?',s)
    for k,n in nodes.items():
        need(set(numbers(n['label']))<=set(numbers(refs[k]['text'])),'unsupported number '+k)
    need(set(numbers(caption))<=set(numbers(claim)),'caption drift')
    need(len(caption)<=data['caption_limit'],'caption budget')
    qty=lambda s:set(re.findall(r'[+−-]?\d+(?:\.\d+)?\s*(?:[a-zA-Zµμ°]+(?:/[a-zA-Zµμ]+)?|%|倍|秒|毫秒|分钟)',s))
    norm=lambda s:{re.sub(r'\s+','',x) for x in qty(s)}
    need(norm(caption)<=norm(claim),'caption unit drift')
    for k,n in nodes.items():need(norm(n['label'])<=norm(refs[k]['text']),'unit drift '+k)
    need(bool(data['retain']),'empty claim constraints')
    need(all(nodes[u]['xy'][0]<nodes[v]['xy'][0] for u,v in zip(spine,spine[1:])) or
         all(nodes[u]['xy'][1]<nodes[v]['xy'][1] for u,v in zip(spine,spine[1:])) or data.get('custom_reading_order'),'check panel order')
    refs['_caption']=dict(text=caption,reading_order=spine,retained=data['retain'])

def compile_model(src,out):
    data=json.loads(src.read_text(encoding='utf-8-sig'))
    out.mkdir(parents=True,exist_ok=True)
    refs={}
    model=data['figure']
    def evidence(item,terms):
        key=item['source']
        fn,n=key.rsplit('#L',1)
        path=(src.parent/fn).resolve()
        need(src.parent.resolve() in path.parents and int(n)>0,'invalid source')
        line=path.read_text(encoding='utf-8-sig').splitlines()[int(n)-1]
        # A multi-line reference keeps all original lines, without rewriting the evidence.
        if 'through' in item:
            lines=path.read_text(encoding='utf-8-sig').splitlines()
            need(int(n)<=item['through']<=len(lines),'bad evidence span')
            line=' '.join(lines[int(n)-1:item['through']])
        if item.get('source_terms'):
            need(item.get('mapping_reason'),'explain source aliases or paraphrase')
            terms=item['source_terms']
        need(bool(line.strip()) and all(t and t in line for t in terms),f"review {key}: {item['id']}")
        refs[item['id']]=dict(locator=key,text=line,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),terms=terms)
    nodes={i['id']:i for i in model['nodes']}
    edges=model['edges']
    for n in nodes.values(): evidence(n,[n.get('term',n['label'])])
    for e in edges:
        a,b=nodes[e['from']],nodes[e['to']]
        evidence(e,[a.get('term',a['label']),e['cue'],b.get('term',b['label'])])
    for g in model.get('groups',[]): evidence(g,[g['label']])
    domain(data,nodes,edges,refs)
    import csv
    with (out/'object-index.csv').open('w',encoding='utf-8-sig',newline='') as fh:
        table=csv.writer(fh)
        table.writerow(['svg_id','label','from','to','encoding','source','source_sha256','quote'])
        for item in list(nodes.values())+edges+model.get('groups',[]):
            k=item['id']
            prefix='node-' if k in nodes else 'edge-' if 'kind' in item else 'group-'
            table.writerow([prefix+k,item.get('label',''),item.get('from',''),item.get('to',''),item.get('kind',item.get('class','')),item['source'],refs[k]['sha256'],refs[k]['text']])
    write(out/'evidence.json',refs)
    write(out/'source-model.json',model)
    render(out/'source-model.json',out)
    from PIL import Image
    (out/'caption.txt').write_text(data['caption']+'\n',encoding='utf8')
    with Image.open(out/'figure.png') as im:
        im.thumbnail((640,640))
        im.convert('L').save(out/'thumbnail-gray.png')
    report=verify(out,src.parent)
    write(out/'verification.json',report)
    need(not report['errors'],str(report['errors']))
    print('objects',len(refs),'review',report['manual'])

if __name__=='__main__':
    compile_model(*map(Path,sys.argv[1:]))
