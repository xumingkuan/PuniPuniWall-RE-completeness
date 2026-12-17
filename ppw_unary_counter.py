"""PPW counter: actual grid layout for a four-copy unary counter.
Uses the conflict-free model of force propagation, NOT the original game engine.
Any repeated hit is rejected. The finite board is a truncation of a
half-infinite strip with interior period 480 columns. Four READ injection
ports implement INC-prepare, INC-commit, DEC-prepare, DEC-commit.
Two output terminals distinguish zero and nonzero in DEC-prepare.
Run: python ppw_unary_counter.py
Export: python ppw_unary_counter.py --dump 3 --value 1 > board.txt
"""
from collections import defaultdict

RIGHT, DOWN, LEFT, UP = range(4)
DIR = [(1,0),(0,1),(-1,0),(0,-1)]

def parse(rows, x0=0, y0=0):
    return {(x+x0,y+y0):c for y,row in enumerate(rows) for x,c in enumerate(row) if c not in '.G'}

def step(p, d):
    dx,dy=DIR[d]
    return p[0]+dx,p[1]+dy

def push(board, pos, direction):
    """Return (new board, visited forces). Fail on any repeated/conflicting hit."""
    active={(pos,direction)}
    seen={}
    while active:
        incoming=defaultdict(set)
        for p,d in active:
            if p in board and board[p]!='#': incoming[p].add(d)
        active=set()
        for p,ds in incoming.items():
            if len(ds)!=1 or p in seen:
                raise AssertionError(f'non-conflict-free propagation: {p}, {ds}, {seen.get(p)}')
            d=next(iter(ds)); seen[p]=d
            outgoing=[d] if board[p] in 'BP' else [(d+1)%4,(d-1)%4]
            for a in outgoing: active.add((step(p,a),a))
    moving={p:d for p,d in seen.items() if board[p] in 'BP'}
    while True:
        blocked={p for p,d in moving.items() if step(p,d) in board and moving.get(step(p,d))!=d}
        if not blocked: break
        for p in blocked: del moving[p]
    assert len({step(p,d) for p,d in moving.items()})==len(moving)
    out={p:c for p,c in board.items() if p not in moving}
    for p,d in moving.items():
        assert step(p,d) not in out
        out[step(p,d)]=board[p]
    return out,seen

def bit(state, x=0, y=0):
    return parse(['....W','BBBWB','..WBW' if state else '..W.W','BBWB.',
                  '..W.W' if state else '..WBW','BBBWB','....W'],x,y)


def add(b,p,c):
    if p in b and b[p]!=c: raise ValueError((p,b[p],c))
    b[p]=c

def wire(b,points, ends=('W','B')):
    # Polyline of B with W at internal turns; endpoints supplied explicitly.
    for j,(p,q) in enumerate(zip(points,points[1:])):
        dx=q[0]-p[0];dy=q[1]-p[1]
        assert (dx==0) != (dy==0)
        n=abs(dx)+abs(dy);d=(dx//n,dy//n)
        for k in range(n+1):
            t=(p[0]+d[0]*k,p[1]+d[1]*k)
            c=ends[0] if j==k==0 else ends[1] if j==len(points)-2 and k==n else 'W' if k in (0,n) else 'B'
            add(b,t,c)


PITCH=240
X=30
YS=[40,140,240,340]
# (destination copy, index offset, SET value)
TARGETS=[[(1,0,0),(2,0,0),(3,0,0)],[(0,-1,0)],[(0,-1,1),(1,-1,1),(3,-1,1)],[(2,0,1)]]

def board(states):
    n=len(states[0]); out={}
    for r in range(4):
        for i in range(n):
            x=X+PITCH*i;y=YS[r]
            out.update(bit(states[r][i],x,y))
    for r in range(4):
        y=YS[r]
        for i in range(n):
            x=X+PITCH*i
            if i+1<n:
                wire(out,[(x+4,y+6),(x+190,y+6),(x+190,y+3),(x+PITCH,y+3)])
            targets=[(t,j,s) for t,j,s in TARGETS[r] if i+j>=0]
            if not targets:
                if r==2 and i==0:
                    # Zero-only output, no writes.
                    wire(out,[(x+4,y),(x+112,y),(x+112,200),(-10,200)],('W','W'))
                continue
            k=x+40+36*r
            wire(out,[(x+4,y),(k,y)],('W','W'))
            for sign in [-1,1]:
                ts=sorted([(t,j,s) for t,j,s in targets if (YS[t]-y)*sign>0],key=lambda v:sign*YS[v[0]])
                p=(k,y)
                for z,(t,j,s) in enumerate(ts):
                    tx=x+j*PITCH;ty=YS[t]
                    lane=ty+(-1 if s==0 else 1)*(20+10*(i%2))
                    endx=tx-(20 if s==0 else 10)
                    writey=ty+1+4*s
                    fork=(p[0],lane)
                    wire(out,[p,fork,(endx,lane),(endx,writey),(tx,writey)])
                    if z+1<len(ts) or (r==2 and sign==-1 and z+1==len(ts)):
                        np=(p[0]+6,lane)
                        wire(out,[fork,np],('W','W'))
                        p=np
                if r==2 and sign==-1 and ts:
                    # Nonzero-only return after the last upward branch.
                    wire(out,[p,(p[0],0)],('W','W'))
    # Nonzero return bus. One injection per index, toward the left only.
    for i in range(n):
        x=X+PITCH*i
        merge=x+124
        wire(out,[(merge,0),(merge-14,0),(merge-14,-10),
                  ((X+PITCH*(i-1)+124) if i else -10,-10)],('W','W'))
        if i+1<n:
            wire(out,[(merge,-10),(merge,0)],('W','W'))
    return out

def make(ns,N):return [[0]*k+[1]*(N-k) for k in ns]

def test():
    N=12
    for n in range(10):
        for name,phases,nslist in [('INC',[0,1],[(n,)*4,(n,n+1,n+1,n+1),(n+1,)*4]),('DEC',[2,3],[(n,)*4,(max(n-1,0),max(n-1,0),n,max(n-1,0)),(max(n-1,0),)*4])]:
            b=board(make(nslist[0],N))
            for r,ns in zip(phases,nslist[1:]):
                want=board(make(ns,N));new,seen=push(b,(X,YS[r]+3),RIGHT)
                if r==2:
                    assert ((-10,200) in seen)==(n==0)
                    assert ((-10,-10) in seen)==(n>0)
                else:
                    assert (-10,200) not in seen and (-10,-10) not in seen
                assert new==want,(name,n,r, list(set(new.items())^set(want.items()))[:30])
                assert push(new,(X,YS[r]+3),RIGHT)[0]==new
                b=new
            print(name,n,'PASS')


def mixed_test():
    # Includes zero, parity changes, repeated increment/decrement and revisits.
    ops="DDIIIIIDIDDDDDDDIIIIIIIDDDIIDDD"
    n=0; N=12; b=board(make((0,)*4,N))
    for op in ops:
        phases=(0,1) if op=='I' else (2,3)
        want=max(0,n+(1 if op=='I' else -1))
        for r in phases:
            b,seen=push(b,(X,YS[r]+3),RIGHT)
            if r==2:
                assert ((-10,200) in seen)==(n==0)
                assert ((-10,-10) in seen)==(n>0)
            assert push(b,(X,YS[r]+3),RIGHT)[0]==b
        n=want
        assert b==board(make((n,)*4,N))
    print(f'Mixed sequence: {len(ops)} instructions PASS; final value {n}')


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dump',type=int,metavar='CELLS',help='print a finite ASCII truncation')
    ap.add_argument('--value',type=int,default=0)
    args=ap.parse_args()
    if args.dump is None:
        test();mixed_test();return
    if not 0<=args.value<args.dump:ap.error('require 0 <= value < CELLS')
    b=board(make((args.value,)*4,args.dump))
    x0=min(x for x,y in b);x1=max(x for x,y in b)
    y0=min(y for x,y in b);y1=max(y for x,y in b)
    import sys
    print(f'Origin of ASCII: ({x0},{y0})',file=sys.stderr)
    print('READ ports:',[(X,y+3) for y in YS],file=sys.stderr)
    print('ZERO=(-10,200), NONZERO=(-10,-10)',file=sys.stderr)
    for y in range(y0,y1+1):print(''.join(b.get((x,y),'.') for x in range(x0,x1+1)))

if __name__=='__main__':main()
