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
    need([nodes[k]['role'] for k in spine]==roles,'require a single narrative')
    need(all(any(e['from']==a and e['to']==b and e['kind']=='flow' for e in edges)
             for a,b in zip(spine,spine[1:])),'broken reading order')
    x,y=data['figure']['size_pt']
    lo,hi=data['ratio_range']
    need(lo<=x/y<=hi,'target aspect ratio')
    result=nodes[spine[-1]]
    claim=refs[result['id']]['text']
    caption=data['caption']
    need(all(t and t in claim and t in caption for t in data['retain']),'lost qualifier or value')
    import re
    numbers=lambda s:re.findall(r'[+−-]?\d+(?:\.\d+)?%?',s)
    for k,n in nodes.items():
        need(set(numbers(n['label']))<=set(numbers(refs[k]['text'])),'unsupported number '+k)
    need(set(numbers(caption))<=set(numbers(claim)),'caption drift')
    need(len(caption)<=data['caption_limit'],'caption budget')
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
    write(out/'evidence.json',refs)
    write(out/'source-model.json',model)
    render(out/'source-model.json',out)
    report=verify(out,src.parent)
    write(out/'verification.json',report)
    need(not report['errors'],str(report['errors']))
    print('objects',len(refs),'review',report['manual'])

if __name__=='__main__':
    compile_model(*map(Path,sys.argv[1:]))
