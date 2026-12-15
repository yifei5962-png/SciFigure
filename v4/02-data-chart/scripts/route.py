"""Rectilinear visibility graph on obstacle offsets and ports."""
from heapq import heappop,heappush
from collections import defaultdict
from math import dist

def orthogonal(src,dst,boxes,viewport,occupied):
    l,t,r,b=viewport
    expanded={k:(x-11,y-11,u+11,v+11) for k,(x,y,u,v) in boxes.items()}
    def ports(k):
        x,y,u,v=expanded[k]
        return [(x,(y+v)/2), (u,(y+v)/2), ((x+u)/2,y), ((x+u)/2,v)]
    starts=ports(src); ends=ports(dst)
    # Try two offset lanes before the general visibility graph.
    if starts[0][1]==ends[0][1] and abs(starts[0][0]-ends[0][0])>40:
        left,right=sorted([starts[2][0],ends[2][0]])
        corridor=[v for v in expanded.values() if v[0]<right and v[2]>left and v[1]<=starts[0][1]<=v[3]]
        for i,y in [(2,min(v[1] for v in corridor)-8),(3,max(v[3] for v in corridor)+8)]:
            if not t<y<b:continue
            if any(a<right and c>left and f<y<h for a,f,c,h in expanded.values()):continue
            if any(left+3<pt[0]<right-3 and min(pt[1],qt[1])<=y<=max(pt[1],qt[1]) for pt,qt in occupied):continue
            if any(a<x<c and min(y,starts[i][1])<h and max(y,starts[i][1])>f
                   for x in (left,right) for a,f,c,h in expanded.values()):continue
            return [(starts[i][0],y),(ends[i][0],y)]
    xs={p[0] for p in starts+ends};ys={p[1] for p in starts+ends}
    for x,y,u,v in expanded.values():
        xs.update([x,u]);ys.update([y,v])
    rects=list(expanded.values())
    rows=defaultdict(list);cols=defaultdict(list)
    for x in sorted(xs):
        for y in sorted(ys):
            if l<=x<=r and t<=y<=b and not any(a<x<c and f<y<h for a,f,c,h in rects):
                rows[y].append((x,y));cols[x].append((x,y))
    graph=defaultdict(list)
    for axis,lines in enumerate((rows,cols)):
        for pts in lines.values():
            for p,q in zip(pts,pts[1:]):
                x=(p[0]+q[0])/2;y=(p[1]+q[1])/2
                if any(a<x<c and f<y<h for a,f,c,h in rects):continue
                cost=dist(p,q)
                for m,n in occupied:
                    if m[1-axis]==n[1-axis]==p[1-axis]:
                        cost+=6*max(0,min(max(m[axis],n[axis]),q[axis])-max(min(m[axis],n[axis]),p[axis]))
                    elif p[axis]<=m[axis]<q[axis] and min(m[1-axis],n[1-axis])<p[1-axis]<max(m[1-axis],n[1-axis]):
                        cost+=42
                graph[p].append((q,axis,cost));graph[q].append((p,axis,cost))
    heap=[]; seen=set()
    def penalty(k,i):
        x,y,u,v=boxes[k]
        q=[(x,(y+v)/2),(u,(y+v)/2),((x+u)/2,y),((x+u)/2,v)][i]
        return 12 if any(dist(q,z)<7 for pair in occupied for z in pair) else 0
    for i,p in enumerate(starts):heappush(heap,(penalty(src,i),p,i//2,[p]))
    best=(float('inf'),[])
    while heap:
        cost,p,d,path=heappop(heap)
        if (p,d) in seen or cost>=best[0]:continue
        seen.add((p,d))
        if p in ends:
            score=cost+24*(d!=ends.index(p)//2)+penalty(dst,ends.index(p))
            if score<best[0]:best=(score,path)
        for q,axis,step in graph[p]:
            if (q,axis) not in seen:
                heappush(heap,(cost+step+24*(axis!=d),q,axis,path+[q]))
    if not best[1]:raise ValueError('No clear route: '+src+' to '+dst+'; increase gap or set via')
    return best[1]

def simplify(pts):
    result=[]
    for p in pts:
        if len(result)>1 and any(result[-2][i]==result[-1][i]==p[i] for i in (0,1)):result.pop()
        result.append(p)
    return result
