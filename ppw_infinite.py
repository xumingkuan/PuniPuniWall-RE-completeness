"""Compile and simulate an actual infinite PPW board, not a finite truncation.
Base: finite prefix and a period-480 half-strip, with sparse changes after pushes.
Only the conflict-free abstract model is implemented. Python 3 standard library.
"""
import argparse,json
from collections import defaultdict,deque
from ppw_controller import MachineBoard,AbstractMachine,UP,DOWN,LEFT,RIGHT,step,PITCH,X,YS

PERIOD=2*PITCH
DIRS={'U':UP,'D':DOWN,'L':LEFT,'R':RIGHT}

class InfiniteBoard:
    def __init__(self,prefix,tile,cut,start,goal):
        self.prefix=prefix;self.tile=tile;self.cut=cut
        self.start=tuple(start);self.goal=tuple(goal);self.delta={}
    def base(self,p):
        x,y=p
        return self.prefix.get(p) if x<self.cut else self.tile.get(((x-self.cut)%PERIOD,y))
    def get(self,p):return self.delta[p] if p in self.delta else self.base(p)
    def put(self,p,c):
        if self.base(p)==c:self.delta.pop(p,None)
        else:self.delta[p]=c
    def push(self,d):
        active={(self.start,d)};seen={}
        while active:
            incoming=defaultdict(list)
            for p,a in active:
                if self.get(p) not in (None,'#'):incoming[p].append(a)
            active=set()
            for p,ds in incoming.items():
                if len(ds)!=1 or p in seen:raise AssertionError(('conflict',p,ds,seen.get(p)))
                a=ds[0];seen[p]=a
                for f in ([a] if self.get(p) in 'BP' else [(a+1)%4,(a-1)%4]):
                    q=step(p,f)
                    # Same-direction duplicate pending hits are also forbidden.
                    if self.get(q) not in (None,'#') and (q,f) in active:
                        raise AssertionError(('duplicate hit',q,f))
                    active.add((q,f))
        moving={p:a for p,a in seen.items() if self.get(p) in 'BP'}
        todo=deque(p for p,a in moving.items() if self.get(step(p,a)) is not None and moving.get(step(p,a))!=a)
        while todo:
            p=todo.popleft()
            if p not in moving:continue
            a=moving.pop(p);q=step(p,(a+2)%4)
            if moving.get(q)==a:todo.append(q)
        dest={}
        for p,a in moving.items():
            q=step(p,a)
            assert q not in dest
            dest[q]=self.get(p)
        for p in moving:self.put(p,None)
        for p,c in dest.items():
            assert self.get(p) is None
            self.put(p,c)
        assert self.get(self.start)=='P'
        return seen
    @property
    def won(self):return self.get(self.goal)=='B'
    def export(self):
        assert not self.delta
        return dict(model='conflict-free PPW',period=PERIOD,cut=self.cut,start=self.start,goal=self.goal,
                    prefix=[[x,y,c] for (x,y),c in sorted(self.prefix.items())],
                    tile=[[x,y,c] for (x,y),c in sorted(self.tile.items())])
    @classmethod
    def load(cls,d):
        assert d['period']==PERIOD
        return cls({(x,y):c for x,y,c in d['prefix']},{(x,y):c for x,y,c in d['tile']},d['cut'],d['start'],d['goal'])

def validate(prog,counts):
    assert len(prog)>0 and len(counts)==2 and all(type(v)==int and v>=0 for v in counts)
    for op in prog:
        assert op and op[0] in ('I','D','H')
        if op[0]=='H':assert len(op)==1;continue
        assert len(op)==(3 if op[0]=='I' else 4) and op[1] in (0,1)
        assert all(type(t)==int and 0<=t<len(prog) for t in op[2:])

def compile_machine(prog,counts=(0,0)):
    validate(prog,counts)
    k=max(counts)+4
    k+=k%2  # even counter column: both tiles have the same phase
    m=MachineBoard(prog,k+6);a=AbstractMachine(m,counts)
    finite=m.build(a.qa,a.qb,a.flags,a.cs)
    cut=m.rcx+X+PITCH*k
    prefix={p:c for p,c in finite.items() if p[0]<cut}
    tile={(x-cut,y):c for (x,y),c in finite.items() if cut<=x<cut+PERIOD}
    tile2={(x-cut-PERIOD,y):c for (x,y),c in finite.items() if cut+PERIOD<=x<cut+2*PERIOD}
    assert tile==tile2
    # Verify the periodic description agrees with all but the last two columns
    # of the construction; the last columns have artificial finite ends.
    b=InfiniteBoard(prefix,tile,cut,m.start,m.goal)
    upper=cut+2*PERIOD
    assert all(b.get(p)==c for p,c in finite.items() if p[0]<upper)
    assert len(prefix)+2*len(tile)==sum(x<upper for x,y in finite)
    return m,b,a

def expected_delta(m,b,a,initial):
    """Compute every expected difference from the initial board, not just a sample."""
    want={}
    def put(p,c):
        if b.base(p)!=c:want[p]=c
    def bit(x,y,s,mirror=False,flipy=False):
        x+=-3 if mirror else 3
        put((x,y-2 if flipy else y+2),'B' if s else None)
        put((x,y-4 if flipy else y+4),None if s else 'B')
    for i,y in enumerate(m.ay):bit(0,y,i==a.qa)
    for i,y in enumerate(m.by):bit(0,y,i==a.qb,True)
    for i,y in enumerate(m.fy):bit(0,y,a.flags[i],True)
    for j in range(2):
        for r,n in enumerate(a.cs[j]):
            # Outside this interval every cell agrees with its initial bit.
            for i in range(min(n,initial[j]),max(n,initial[j])):
                bit(m.rcx+X+PITCH*i,m.cy[j]-YS[r],i>=n,flipy=True)
    if a.won:
        gx,gy=m.goal;put((gx-1,gy),None);put(m.goal,'B')
    return want

def check_run(prog,counts,actions):
    m,b,a=compile_machine(prog,counts);peak=0;past=False
    for k,ch in enumerate(actions):
        a.apply(DIRS[ch]);seen=b.push(DIRS[ch]);peak=max(peak,len(seen))
        want=expected_delta(m,b,a,counts)
        assert b.delta==want,(k,ch,list(set(b.delta.items())^set(want.items()))[:20])
        past|=any(x>=b.cut+PERIOD for x,y in seen)
        assert b.won==a.won
    print(f'Infinite: {len(prog)} instructions, {len(actions)} pushes, counters {a.cs}, goal {b.won}, peak {peak} visits, passed initial tile={past} PASS',flush=True)
    return b,a,past

def test():
    p=[('I',0,1),('I',1,2),('D',0,4,3),('D',1,4,2),('H',)]
    check_run(p,(0,0),'DLRUUDDUDUDUDUDUDUUD')
    p=[('I',0,0)]
    b,a,past=check_run(p,(0,0),'UD'*24)
    assert past and a.cs[0]==(24,)*4 and not b.won
    p=[('D',1,1,0),('H',)]
    b,a,_=check_run(p,(0,18),'UUDDLR'*19+'U')
    assert b.won and a.cs[1]==(0,)*4
    p=[('D',i%2,i+1,i+1) for i in range(15)]+[('H',)]
    check_run(p,(2,2),'UD'*16)

def audit_program(prog,values=(0,1,6,7)):
    """Check all program states, both branches, and repeated phases on actual
    infinite geometry.  No assumption that the test configurations are reached
    by a particular program execution.  This is a regression audit, not a
    substitute for the periodic splice and layout lemmas.
    """
    m,b,_=compile_machine(prog,(0,0));n_push=0
    for q in range(len(prog)):
        for n in values:
            a=AbstractMachine(m,(0,0));a.qa=q;a.qb=(q+1)%m.nb
            a.flags=[(i+n)%2 for i in range(m.nf)];a.cs=[(n,)*4,(n,)*4]
            b.delta=expected_delta(m,b,a,(0,0))
            for ch in 'UULRDDLR':
                a.apply(DIRS[ch]);b.push(DIRS[ch]);n_push+=1
                assert b.delta==expected_delta(m,b,a,(0,0)),(q,n,ch)
                assert b.won==a.won
    print(f'All-state audit: {len(prog)} states x {len(values)} values, {n_push} complete pushes PASS',flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--compile',metavar='PROGRAM_JSON');ap.add_argument('--output',default='board.json')
    ap.add_argument('--audit',metavar='PROGRAM_JSON');ap.add_argument('--run',metavar='BOARD_JSON');ap.add_argument('--actions',default='')
    args=ap.parse_args()
    if args.compile:
        with open(args.compile) as f:p=json.load(f)
        _,b,_=compile_machine(p['program'],tuple(p.get('counters',[0,0])))
        with open(args.output,'w') as f:json.dump(b.export(),f,separators=(',',':'))
        print(f'Compiled: {len(b.prefix)} prefix cells, {len(b.tile)} period cells, period={PERIOD}, cut={b.cut}, goal={b.goal}')
    elif args.audit:
        with open(args.audit) as f:p=json.load(f)
        audit_program(p['program'])
    elif args.run:
        with open(args.run) as f:b=InfiniteBoard.load(json.load(f))
        for ch in args.actions.upper():
            t=b.push(DIRS[ch]);print(f'{ch}: {len(t)} force visits, {len(b.delta)} changed cells, won={b.won}')
    else:test()
if __name__=='__main__':main()
