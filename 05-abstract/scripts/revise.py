"""Conservative named SVG edit. Reject ambiguous targets and preserve original bytes elsewhere."""
import argparse, hashlib, json, re
from xml.parsers import expat
from xml.sax.saxutils import escape
from pathlib import Path
def edit(src,plan,dest):
    if dest.resolve()==src.resolve() or dest.exists():raise ValueError('use a fresh destination')
    raw=src.read_bytes()
    if re.search(br'<!ENTITY|<script\b|<foreignObject\b',raw,re.I):raise ValueError('active SVG unsupported')
    def digest(x):return hashlib.sha256(x).hexdigest()
    original=digest(raw)
    for op in plan:
        parser=expat.ParserCreate()
        stack=[];found=[]
        def start(tag,attrs):
            i=parser.CurrentByteIndex
            stack.append((i,tag,attrs))
            if attrs.get('id')==op['id']:found.append([i,None,tag,attrs])
        def stop(tag):
            i,_,attrs=stack.pop()
            if attrs.get('id')==op['id']:found[-1][1]=parser.CurrentByteIndex
        parser.StartElementHandler=start;parser.EndElementHandler=stop
        parser.Parse(raw,True)
        if len(found)!=1 or not op.get('source') or not op.get('reason'):raise ValueError('ambiguous id or missing evidence')
        i,j,tag,attrs=found[0];key=op['key']
        end=re.match(br"""<(?:[^>"']|"[^"]*"|'[^']*')*>""",raw[i:]).end()+i
        if key=='text' and tag.split(':')[-1] in ('text','tspan','title','desc'):
            a,b=end,j
            if b'<' in raw[a:b] or b<a:raise ValueError('target a single leaf text element')
        elif key in ('fill','stroke','stroke-width','x','y','width','height','cx','cy','r','d','transform','points','opacity'):
            match=re.search(rb'\s'+key.encode()+br"""\s*=\s*(["'])(.*?)\1""",raw[i:end],re.S)
            if not match or key not in attrs:raise ValueError('missing attribute')
            a,b=i+match.start(2),i+match.end(2)
        else:raise ValueError('unsupported edit')
        if raw[a:b].decode('utf8')!=op['old']:raise ValueError('stale raw value')
        if key!='text' and 'url(' in op['new'].lower():raise ValueError('external style unsupported')
        raw=raw[:a]+escape(op['new'],{'"':'&quot;',"'":'&apos;'}).encode()+raw[b:]
    expat.ParserCreate().Parse(raw,True)
    dest.write_bytes(raw)
    dest.with_suffix('.changes.json').write_text(json.dumps(dict(before=original,after=digest(raw),operations=plan),ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('src','plan','dest'):p.add_argument(k,type=Path)
    a=p.parse_args();edit(a.src,json.loads(a.plan.read_text(encoding='utf8')),a.dest)
