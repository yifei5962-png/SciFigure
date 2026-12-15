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
    graph={k:set() for k in nodes}
    sinks=set()
    ports=set()
    for e in edges:
        u,v=e['from'],e['to']
        a,b=e['ports']
        category=e['medium']
        need((u,a,v,b) not in ports,'duplicate interface')
        ports.add((u,a,v,b))
        need((v,b) not in sinks or b in nodes[v].get('shared_inputs',[]),'multiple sources on one input')
        sinks.add((v,b))
        need(nodes[u]['out'][a]==nodes[v]['in'][b]==category,'incompatible ports '+e['id'])
        need(e['kind']=='flow' and e.get('label'),'identify each stream')
        if not e.get('feedback'):graph[u].add(v)
        else:need(e.get('trigger') and e['trigger'] in refs[e['id']]['text'],'missing feedback condition')
        refs[e['id']].update(ports=[a,b],medium=category,trigger=e.get('trigger'))
    need(set(data['starts'])==set(nodes)-set().union(*graph.values()),'wrong starting points')
    need(set(data['ends'])=={k for k,v in graph.items() if not v},'wrong endpoints')
    for e in edges:
        if e.get('feedback'):
            todo=[e['to']];seen=set()
            while todo:
                current=todo.pop()
                if current not in seen:
                    seen.add(current);todo.extend(graph[current])
            need(e['from'] in seen and e['to']!=e['from'],'feedback does not close a forward path')
        if nodes[e['from']].get('decision') and not e.get('feedback'):
            need(e.get('condition') and e['condition'] in e['label'] and e['condition'] in refs[e['id']]['text'],'condition not traceable')
    encodings={'optical':('#996008','-'),'voltage':('#2C50A0','--'),'control':('#804390','-.'),'data':('#0B696E',':'),'material':('#106D56','-')}
    for e in edges:
        color,style=encodings.get(e['medium'],('#475970','-'))
        e.setdefault('stroke',color);e.setdefault('style',style)
        if e.get('feedback'):e['style']='-.'
    order=[]
    while graph:
        stage=sorted(set(graph)-set().union(*graph.values()))
        need(stage,'undeclared cycle')
        order.append(stage)
        for k in stage:del graph[k]
    reachable=set(data['starts'])
    for stage in order:
        for k in stage:
            need(k in reachable,'unreachable '+k)
            links=[e for e in edges if e['from']==k and not e.get('feedback')]
            need(bool(links)==(k not in data['ends']),'bad terminal '+k)
            reachable.update(e['to'] for e in links)
            if nodes[k].get('decision'):
                need(len({e['condition'] for e in links if e.get('condition')})==len(links)>=2,'branch labels')
    refs['_parallel_stages']=order
    refs['_terminal_paths']={}
    for u in reversed(order):
        for k in u:
            links=[e['to'] for e in edges if e['from']==k and not e.get('feedback')]
            refs['_terminal_paths'][k]=sorted({v for j in links for v in refs['_terminal_paths'][j]}) if links else [k]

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
    report=verify(out,src.parent)
    write(out/'verification.json',report)
    need(not report['errors'],str(report['errors']))
    print('objects',len(refs),'review',report['manual'])

if __name__=='__main__':
    compile_model(*map(Path,sys.argv[1:]))
