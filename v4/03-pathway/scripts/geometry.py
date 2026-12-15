"""Read the emitted SVG path, independently of the drawing metadata."""
import math,re

def vertices(root,identifier):
    found=root.findall(".//*[@id='%s']"%identifier)
    if len(found)!=1:raise ValueError('missing or duplicate '+identifier)
    group=found[0]
    path=group.find('{*}path')
    if path is None or 'transform' in path.attrib or 'transform' in group.attrib:
        raise ValueError('unexpected path transform '+identifier)
    raw=path.attrib['d']
    if re.search('[^0-9.eE+MLzZ,\\s-]',raw):raise ValueError('nonlinear '+identifier)
    v=list(map(float,re.findall(r'[-+]?(?:\d*\.?\d+)(?:[eE][+-]?\d+)?',raw)))
    if len(v)%2 or not all(map(math.isfinite,v)):raise ValueError('coordinates '+identifier)
    return list(zip(v[::2],v[1::2]))

def compare(root,key,expected):
    seen=vertices(root,key)
    if len(seen)!=len(expected) or any(math.dist(x,y)>.002 for x,y in zip(seen,expected)):
        raise ValueError('SVG geometry mismatch '+key)

def verify_edge(root,e,points):
    k=e['id']
    kind=e['kind']
    compare(root,'edge-'+k,points)
    if kind=='associate':return
    def cap(p,q,suffix):
        dx,dy=q[0]-p[0],q[1]-p[1]
        d=math.hypot(dx,dy)
        def at(l,w):return (q[0]-(l*dx+w*dy)/d,q[1]+(w*dx-l*dy)/d)
        if kind=='inhibit':compare(root,'bar-'+k,[at(2,-6),at(2,6)])
        else:compare(root,'arrow-'+k+suffix,[at(1,0),at(8,3.3),at(8,-3.3)])
    cap(points[-2],points[-1],'_end')
    if kind=='both':cap(points[1],points[0],'_start')

def verify_intervals(root,rows,lo,hi):
    clips=root.findall('.//{*}clipPath/{*}rect')
    if len(clips)!=1:raise ValueError('need one plot')
    x,y,w,h=[float(clips[0].get(k)) for k in ('x','y','width','height')]
    scale=lambda v:x+w*(float(v)-lo)/(hi-lo)
    for i,r in enumerate(rows):
        bar=vertices(root,'estimate-'+str(i))
        interval=vertices(root,'range-'+str(i))
        if len(bar)!=4 or len(interval)!=2:raise ValueError('wrong glyph')
        a,b=bar[0][1],bar[2][1]
        t=(a+b)/2
        if not y<=t<=y+h or (i and t<=last):raise ValueError('category order')
        last=t
        zero,end=scale(0),scale(r['value'])
        compare(root,'estimate-'+str(i),[(zero,a),(end,a),(end,b),(zero,b)])
        compare(root,'range-'+str(i),[(scale(r['low']),t),(scale(r['high']),t)])

