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
    groups={g['id']:g for g in data['figure']['groups']}
    identities=set()
    aliases={}
    import re
    for k,n in nodes.items():
        compartment=n['compartment']
        need(k in groups[compartment]['members'],'wrong compartment '+k)
        key=(n['organism'],n['entity_type'],n['canonical'],n['state'],compartment)
        need(all(key) and key not in identities,'ambiguous identity '+k)
        identities.add(key)
        need(n.get('term',n['label']) in [n['canonical'],*n.get('aliases',[])],'unmapped alias '+k)
        for alias in [n['canonical'],*n.get('aliases',[])]:
            alias_id=(n['organism'],n['entity_type'],alias.strip())
            need(aliases.setdefault(alias_id,n['canonical'])==n['canonical'],'ambiguous alias '+alias)
        refs[k]['identity']=key
    for k,n in nodes.items():
        if n['entity_type'] in ('protein','complex'):n.setdefault('shape','ellipse')
        elif n['entity_type']=='gene':n.setdefault('shape','box')
    shapes={'activation':'activate','inhibition':'inhibit','binding':'associate',
            'association':'associate','transport':'flow','proposed':'uncertain'}
    for e in edges:
        a,b=nodes[e['from']],nodes[e['to']]
        need(shapes[e['relation']]==e['kind'],'symbol conflict '+e['id'])
        quote=refs[e['id']]['text']
        cue=e['cue']
        vocab={'激活':'activation','抑制':'inhibition','结合':'binding','转运':'transport','activates':'activation','inhibits':'inhibition'}
        if cue in vocab and e['relation']!='proposed':
            need(vocab[cue]==e['relation'],'verb polarity '+e['id'])
        if re.search(r'(未见|不能|未能|并未|不|无证据|does not |cannot |no evidence of )\s*'+re.escape(cue),quote,re.I):
            raise ValueError('negated evidence '+e['id'])
        if re.search('可能|推测|假设|may |might |suggests ',quote,re.I):
            need(e['kind']=='uncertain','unqualified inference')
        if e['strength']=='direct':
            need(not re.search('间接|indirect',quote,re.I),'directness conflict')
        if e['strength']=='indirect':
            need(e.get('label') and any(t in e['label'].lower() for t in ['间接','indirect']),'identify indirect effects')
        if e['kind']=='activate':e.setdefault('stroke','#00786D')
        if e['relation']=='transport':
            need(a['canonical']==b['canonical'] and a['compartment']!=b['compartment'],'transport endpoints')
        need(e['strength'] in ['direct','indirect','hypothesis','unspecified'],'unknown strength')
        if e['strength']=='hypothesis':need(e['kind']=='uncertain','mark uncertainty')
        if e['kind']!='associate' and e.get('order','forward')!='manual':
            x,y=a.get('term',a['label']),b.get('term',b['label'])
            if e.get('order')=='reverse':x,y=y,x
            line=refs[e['id']]['text']
            need(x in line and y in line and e['cue'] in line and line.find(x)<line.find(e['cue'])<line.rfind(y),'review direction '+e['id'])
        if e['relation']=='binding':need(e['kind']=='associate','binding is undirected')
        refs[e['id']].update(relation=e['relation'],strength=e['strength'],order=e.get('order','forward'))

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
