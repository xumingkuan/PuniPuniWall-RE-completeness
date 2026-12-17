"""Finite certificate for the periodic interior of the PPW unary counter.
Uses the tile-level model and verifies the splice that pumps two columns.
The mathematical argument for arbitrary repetitions is in the proof notes.
"""
from ppw_controller import *
from collections import deque,defaultdict

PERIOD=2*PITCH
CUT=X+4*PITCH

def pump(d):
    out={}
    for (x,y),v in d.items():
        if x<CUT:
            out[x,y]=v
            if x>=CUT-PERIOD:out[x+PERIOD,y]=v
        else:out[x+PERIOD,y]=v
    return out

def motion(b,seen):
    mov={p:d for p,d in seen.items() if b[p] in 'BP'}
    todo=deque(p for p,d in mov.items() if step(p,d) in b and mov.get(step(p,d))!=d)
    while todo:
        p=todo.popleft()
        if p not in mov:continue
        d=mov.pop(p);q=step(p,(d+2)%4)
        if mov.get(q)==d:todo.append(q)
    return mov

def edges(b,t):
    es=[]
    for p,d in t.items():
        for a in ([d] if b[p] in 'BP' else [(d+1)%4,(d-1)%4]):
            q=step(p,a)
            if q in b and b[q]!='#':
                assert t.get(q)==a
                es.append((p,q))
    return es

def slab_certificate(b,t):
    lo=CUT-PERIOD;hi=CUT
    inside=lambda p:lo<=p[0]<hi
    ed=edges(b,t)
    I={p for p in t if inside(p)}
    inn=[(p,q) for p,q in ed if not inside(p) and inside(q)]
    out=[(p,q) for p,q in ed if inside(p) and not inside(q)]
    # Each entering edge reaches a disjoint directed tree with one exit on
    # the opposite side. Dead-end elastic-wall branches are allowed.
    adj=defaultdict(list);ind=defaultdict(int)
    for p,q in ed:
        if p in I:adj[p].append(q)
        if q in I:ind[q]+=1
    assert all(ind[p]==1 for p in I)
    def side(p):return -1 if p[0]<lo else 1
    vis=set();pairs=[]
    for a,p in inn:
        todo=[p];exits=[]
        while todo:
            p=todo.pop()
            if p not in I:exits.append(p);continue
            assert p not in vis;vis.add(p);todo.extend(adj[p])
        assert len(exits)==1 and side(a)!=side(exits[0])
        pairs.append((side(a),a[1],exits[0][1]))
    assert vis==I and len(inn)==len(out)
    # The left and right boundary crossing edges agree by translation.
    left={(p[0]-lo,p[1],q[0]-lo,q[1]) for p,q in ed if min(p[0],q[0])<lo<=max(p[0],q[0])}
    right={(p[0]-hi,p[1],q[0]-hi,q[1]) for p,q in ed if min(p[0],q[0])<hi<=max(p[0],q[0])}
    assert left==right,(left,right)
    # The two through-paths (if a return exists) are non-branching; also
    # verify the y-coordinate is unchanged across a period for each path.
    assert all(y==z for _,y,z in pairs),pairs
    assert not any(inside(p) for p in motion(b,t))
    return len(inn)

def cases(n):
    eq=(n,)*4; inc=(n,n+1,n+1,n+1); dec=(max(0,n-1),max(0,n-1),n,max(0,n-1))
    return [(0,eq,inc),(0,inc,inc),(1,inc,(n+1,)*4),(1,(n+1,)*4,(n+1,)*4),
            (2,eq,dec),(2,dec,dec),(3,dec,(max(0,n-1),)*4),(3,(max(0,n-1),)*4,(max(0,n-1),)*4)]

def main():
    tested=0
    for n in range(8):
        N=n+6
        for k,(r,before,after) in enumerate(cases(n)):
            b=board(make(before,N));new,t=push(b,(X,YS[r]+3),RIGHT)
            assert new==board(make(after,N))
            assert max(x for x,y in t)<X+PITCH*(N-2)
            # The four input leads and the two output leads can be attached
            # at the finite boundary without contacting internal wiring.
            for y in YS:assert all((x,y+3) not in b for x in range(-10,X))
            for y in (-10,200):
                assert b[-10,y]=='W'
                assert all((-10,y+k) not in b for k in (-1,1,2,3,4))
            if r==2:
                assert ((-10,200) in t)==(n==0)
                assert ((-10,-10) in t)==(n>0)
            else:assert (-10,200) not in t and (-10,-10) not in t
            tested+=1
            if n in (6,7):
                paths=slab_certificate(b,t)
                rr,bb,aa=cases(n+2)[k];assert rr==r
                b2=board(make(bb,N+2));new2,t2=push(b2,(X,YS[r]+3),RIGHT)
                assert pump(b)==b2 and pump(new)==new2==board(make(aa,N+2))
                assert pump(t)==t2 and pump(motion(b,t))==motion(b2,t2)
                print(f'periodic splice n={n}, phase={r}, case={k}, through paths={paths} PASS')
    print(f'{tested} boundary/interior phase cases; 16 periodic splice cases PASS')
if __name__=='__main__':main()
