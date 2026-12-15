"""Offline smoke tests. No official data or benchmark claims."""
import tempfile,json,sys
from pathlib import Path
from figure import read,save,render
from revise import edit
def test(t):
    ex=Path(__file__).resolve().parents[1]/'examples'
    assert render(ex/'demo.json',t/'a')==0
    assert render(t/'a/model.json',t/'b',ex/'edit.json')==0
    def audit(k):return read(t/k/'audit.json')
    a,b=audit('a'),audit('b')
    assert a['layout']==b['layout'] and a['routes']==b['routes']
    assert [u['id'] for u,v in zip(a['elements'],b['elements']) if u!=v]==['d']
    f=t/'b/source.csv';f.write_text(f.read_text(encoding='utf8').replace('200','125'),encoding='utf8')
    assert render(t/'b/model.json',t/'c')==0 and audit('c')['elements'][0]['value']=='125'
    d={'palette':{'A':'#123456'},'nodes':[dict(id=k,label=k,source='demo',**{'class':'A'}) for k in 'abc'],
        'edges':[dict(id='ab',kind='inhibit',source='x',to='b',**{'from':'a'}),dict(id='bc',kind='associate',source='y',to='c',**{'from':'b'})]}
    d['edges'][1]['kind']='flow'
    save(t/'d.json',d); assert render(t/'d.json',t/'d')==0
    assert 'bar-ab' in (t/'d/figure.svg').read_text(encoding='utf8')
    d['nodes'][0]['label']='long '*30;save(t/'d.json',d);assert render(t/'d.json',t/'e')==2
    for field,value in [('source',''),('class','Z'),('id','b')]:
        x=read(t/'d.json');x['nodes'][0][field]=value;save(t/'bad.json',x)
        try:render(t/'bad.json',t/'bad')
        except ValueError:pass
        else:raise AssertionError(field)
    svg=t/'in.svg';raw='<svg xmlns="http://www.w3.org/2000/svg"><text id="a">甲</text><text id="b">甲</text></svg>'
    svg.write_bytes(raw.encode())
    edit(svg,[dict(id='b',old='甲',new='乙',reason='test',source='v2',key='text')],t/'out.svg')
    assert (t/'out.svg').read_bytes()==raw.replace('b">甲','b">乙').encode()
    print('PASS: render, stable edit, CSV update, inhibition, overflow, provenance, palette, duplicate, native SVG')
with tempfile.TemporaryDirectory() as root:test(Path(root))
