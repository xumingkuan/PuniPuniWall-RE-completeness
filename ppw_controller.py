"""Candidate finite PPW controller, using the conflict-free model.
No claim about original engine. Includes tile-level crossbar and controller tests.
"""
from ppw_unary_counter import *
from collections import defaultdict

def push(board,pos,direction):
    # Linear-time movement resolution. Same semantics as the counter simulator.
    from collections import deque
    active={(pos,direction)};seen={}
    while active:
        incoming=defaultdict(set)
        for p,d in active:
            if p in board and board[p]!='#':incoming[p].add(d)
        active=set()
        for p,ds in incoming.items():
            if len(ds)!=1 or p in seen:raise AssertionError(f'conflict at {p}: {ds}, previously {seen.get(p)}')
            d=next(iter(ds));seen[p]=d
            for a in ([d] if board[p] in 'BP' else [(d+1)%4,(d-1)%4]):active.add((step(p,a),a))
    moving={p:d for p,d in seen.items() if board[p] in 'BP'}
    blocked=deque(p for p,d in moving.items() if step(p,d) in board and moving.get(step(p,d))!=d)
    while blocked:
        p=blocked.popleft()
        if p not in moving:continue
        d=moving.pop(p);q=step(p,(d+2)%4)
        if moving.get(q)==d:blocked.append(q)
    out={p:c for p,c in board.items() if p not in moving}
    for p,d in moving.items():
        q=step(p,d);assert q not in out;out[q]=board[p]
    return out,seen

# Crossbar cell: V enters north at x=10, exits south; H enters east
# at y=7, exits west. A selected V may also activate H west.
S=32
LO=-12; HI=19

def cell(branch):
    b={}
    if not branch:
        for y in range(LO,HI+1):add(b,(10,y),'B')
        for x in range(LO,HI+1):add(b,(x,7),'B')
    else:
        wire(b,[(10,LO),(10,-2),(6,-2),(6,0),(10,0),(10,HI)],('B','B'))
        wire(b,[(6,0),(2,0),(2,3)],('W','W'))
        wire(b,[(HI,7),(2,7),(2,3)],('B','W'))
        wire(b,[(2,3),(-2,3),(-2,7),(LO,7)],('W','B'))
    return b

def trans(b, f):return {f(x,y):c for (x,y),c in b.items()}
def merge(b,c):
    for p,t in c.items():add(b,p,t)

def crossbar(values):
    """Rows=targets (top to bottom), columns=sources (left to right).
    Input ports are B cells at top; output ports B at left.
    To make a complete physical circuit extend outputs into fixed receivers.
    """
    m=len(values); n=len(values[0]);b={}
    for r in range(m):
        for c in range(n):
            merge(b,trans(cell(values[r][c]),lambda x,y:(x+S*c,y+S*r)))
    inp=[(S*c+10,LO) for c in range(n)]
    out=[(LO,S*r+7) for r in range(m)]
    for c in range(n):add(b,(S*c+10,S*(m-1)+HI+1),'W')
    return b,inp,out

def test_cell():
    for e in (0,1):
        b=cell(e);add(b,(10,HI+1),'W');add(b,(LO-1,7),'W')
        for direction,port in [(DOWN,(10,LO)),(LEFT,(HI,7))]:
            new,seen=push(b,port,direction)
            assert new==b
            assert ((10,HI) in seen)==(direction==DOWN)
            assert ((LO,7) in seen)==(direction==LEFT or bool(e))
            assert (HI,7) not in seen if direction==DOWN else (10,LO) not in seen
    print('Crossbar cells: all four local input cases PASS')

def test_crossbar():
    import random
    rng=random.Random(181)
    for m,n in [(1,1),(3,4),(10,8)]:
        for _ in range(5):
            v=[[rng.randrange(2) for c in range(n)] for r in range(m)]
            b,inp,out=crossbar(v)
            for x,y in out:add(b,(x-1,y),'W')
            for c,p in enumerate(inp):
                new,seen=push(b,p,DOWN)
                assert new==b
                assert [int(p in seen) for p in out]==[v[r][c] for r in range(m)]
    print('crossbar: 65 single-column cases PASS')


# Instructions ('I', counter, successor), ('D',counter,zero,nonzero), ('H',).
# Counter number is 0 or 1. States numbered from 0; start state 0.

def add_bit(b,x,y,s,mirror=False):
    merge(b,trans(bit(s),lambda u,v:(x-u if mirror else x+u,y+v)))

def scan_bank(b, ys, states, mirror=False):
    sign=-1 if mirror else 1
    for y,s in zip(ys,states):add_bit(b,0,y,s,mirror)
    for y,z in zip(ys,ys[1:]):
        wire(b,[(4*sign,y+6),(12*sign,y+6),(12*sign,y+16),(-12*sign,y+16),(-12*sign,z+3),(0,z+3)])

def matrix_rot(b, vals, f):
    a,ins,outs=crossbar(vals);merge(b,trans(a,f));return [f(*p) for p in ins],[f(*p) for p in outs]

def onehot(n,k):return [int(j==k) for j in range(n)]

class MachineBoard:
    def __init__(self,prog,N=10):
        self.prog=prog;self.N=N;self.na=len(prog);self.nb=self.na+1
        # one flag per conditional instruction; two unused flags make the
        # construction uniform even for programs without conditional branches.
        self.flagq=[q for q,op in enumerate(prog) if op[0]=='D']+[-1,-2]
        self.fc=[prog[q][1] if q>=0 else -q-1 for q in self.flagq]
        self.nf=len(self.flagq)
        self.by=[1000+64*i for i in range(self.nb)]
        # Round flags to the same 32-grid as source columns.
        self.fy=[self.by[-1]+64+32*((self.nf+3)//4)+64*i for i in range(self.nf)]
        self.ay=[-1850-32*(self.na-1)+32*i for i in range(self.na)]
        self.ubase=64+32*((self.nf+7)//8)
        self.bports=[(i,s,y+1+4*s) for i,y in enumerate(self.by) for s in (0,1)]
        self.fports=[(i,s,y+1+4*s) for i,y in enumerate(self.fy) for s in (0,1)]
        self.aports=[(i,s,y+1+4*s) for i,y in enumerate(self.ay) for s in (0,1)]
        self.nbp=len(self.bports);self.nfp=len(self.fports)
        self.ucols=[self.ubase+7+32*r for r in range(self.nbp+self.nfp+5)]
        self.rcx=self.ucols[-1]+160+8*self.nf
        self.cy=[-1200,-700]
        self.dbase=-80-4*self.nf
        self.py=500
        self.goal=(self.ucols[-1]+2,-1550)
        self.start=(0,self.py)
    def build(self,qa,qb,flags,counts):
        b={}; p=self.prog; na=self.na; nb=self.nb; nf=self.nf
        scan_bank(b,self.ay,onehot(na,qa));scan_bank(b,self.by,onehot(nb,qb),True)
        for y,s in zip(self.fy,flags):add_bit(b,0,y,s,True)
        # U: write B onehot and optionally invoke INC-prepare / DEC-prepare.
        nr=self.nbp+self.nfp+5
        uv=[[0]*na for _ in range(nr)]
        for q,op in enumerate(p):
            col=na-1-q
            for r,(i,s,y) in enumerate(self.bports):uv[r][col]=int(s==int(i==q))
            if op[0]=='H':uv[-1][col]=1
            else:uv[self.nbp+self.nfp+2*op[1]+int(op[0]=='D')][col]=1
        uf=lambda x,y:(self.ubase+y,self.ay[-1]+10-x)
        ui,uo=matrix_rot(b,uv,uf)
        for q,y in enumerate(self.ay):wire(b,[(4,y),ui[na-1-q]])
        for r,(i,s,y) in enumerate(self.bports):
            x,t=uo[r];wire(b,[(x,t),(x,y),(0,y)],('B','B'))
        # two mirrored counter strips. Their return terminals lie below RC.
        for j in range(2):
            merge(b,trans(board(make(counts[j],self.N)),lambda x,y:(self.rcx+x,self.cy[j]-y)))
            for z,r in enumerate((0,2)):
                x,t=uo[self.nbp+self.nfp+2*j+z];y=self.cy[j]-YS[r]-3
                wire(b,[(x,t),(x,y),(self.rcx+X,y)],('B','B'))
        # halt signal: a turn isolates the goal box from the fixed matrix.
        gx,gy=self.goal;x,t=uo[-1];assert gx==x+2
        wire(b,[(x,t),(x,gy)],('B','W'));add(b,(x+1,gy),'B')
        if qa==-1:raise AssertionError('bad state')
        # Return matrix. 4 exclusive inputs: each counter ZERO, NONZERO.
        # Its output columns occupy the reserved dummy U columns.
        rv=[[0]*4 for _ in self.fports]
        for r,(i,s,y) in enumerate(self.fports):
            c=2*self.fc[i]+s;rv[self.nfp-1-r][3-c]=1
        fx=self.ucols[self.nbp+self.nfp-1]+7
        rf=lambda x,y:(fx-y,10+96-x)
        ri,ro=matrix_rot(b,rv,rf)
        for r,(i,s,y) in enumerate(self.fports):
            x,t=ro[self.nfp-1-r];wire(b,[(x,t),(x,y),(0,y)],('B','B'))
        for j in range(2):
            for s in (0,1):
                c=2*j+s; px=self.rcx-10;py=self.cy[j]+(10 if s else -200)
                lane=px-24-8*c; iy=ri[3-c][1]
                wire(b,[(px,py),(px,py+4),(lane,py+4),(lane,iy),ri[3-c]],('W','B'))
        # D selector outputs: nonconditional states go straight to matrix;
        # conditional states first read the dedicated zero/nonzero flag.
        # D source rows include unused rows to keep uniform spacing.
        dny=(self.fy[-1]+32-self.by[0])//32+1
        drows=4+len(self.aports)
        dv=[[0]*dny for _ in range(drows)]
        def dcol(y):return (y-self.by[0])//32
        def dtransition(y,q,commit):
            c=dcol(y)
            for k,(i,s,yy) in enumerate(self.aports):dv[4+len(self.aports)-1-k][c]=int(s==int(i==q))
            if commit is not None:dv[commit][c]=1
        for q,op in enumerate(p):
            if op[0]=='I':dtransition(self.by[q],op[2],2*op[1])
            elif op[0]=='H':dtransition(self.by[q],q,None)
            else:
                i=self.flagq.index(q)
                dtransition(self.fy[i],op[3],2*op[1]+1)
                dtransition(self.fy[i]+32,op[2],2*op[1]+1)
        dtransition(self.by[-1],0,None)
        df=lambda x,y:(self.dbase-y,self.by[0]-10+x)
        di,do=matrix_rot(b,dv,df)
        for q in range(nb):
            y=self.by[q]
            if q<na and p[q][0]=='D':
                i=self.flagq.index(q);xl=-24-4*i;xr=24+4*i;gap=self.by[-1]+24+4*i
                fy=self.fy[i]
                wire(b,[(-4,y),(xl,y),(xl,gap),(xr,gap),(xr,fy+3),(0,fy+3)])
            else:wire(b,[(-4,y),di[dcol(y)]])
        for i,y in enumerate(self.fy):
            if self.flagq[i]<0:continue
            wire(b,[(-4,y),di[dcol(y)]])
            wire(b,[(-4,y+6),(-12,y+6),(-12,y+32),di[dcol(y+32)]])
        for k,(i,s,y) in enumerate(self.aports):
            x,t=do[4+len(self.aports)-1-k];wire(b,[(x,t),(x,y),(0,y)],('B','B'))
        for j in range(2):
            for z,r in enumerate((1,3)):
                x,t=do[2*j+z];y=self.cy[j]-YS[r]-3
                wire(b,[(x,t),(x,y),(self.rcx+X,y)],('B','B'))
        # Stationary player. U and D activate exactly one selector.
        add(b,self.start,'P');add(b,(-1,self.py),'#');add(b,(1,self.py),'#')
        left=min(x for x,y in b)-20;right=self.ucols[-1]+40
        wire(b,[(0,self.py-1),(left,self.py-1),(left,self.ay[0]+3),(0,self.ay[0]+3)])
        wire(b,[(0,self.py+1),(right,self.py+1),(right,self.by[0]+3),(0,self.by[0]+3)])
        return b
    def state(self,b):
        qa=[i for i,y in enumerate(self.ay) if b.get((3,y+2))=='B']
        qb=[i for i,y in enumerate(self.by) if b.get((-3,y+2))=='B']
        assert len(qa)==len(qb)==1,(qa,qb)
        flags=[int(b.get((-3,y+2))=='B') for y in self.fy]
        cs=[]
        for j in range(2):
            ns=[]
            for r in range(4):
                vals=[int(b.get((self.rcx+X+PITCH*i+3,self.cy[j]-YS[r]-2))=='B') for i in range(self.N)]
                n=vals.index(1);assert vals==[0]*n+[1]*(self.N-n)
                ns.append(n)
            cs.append(tuple(ns))
        return qa[0],qb[0],flags,cs


def test_machine():
    # INC0, INC1, DEC0 branch, DEC1 branch, HALT.
    p=[('I',0,1),('I',1,2),('D',0,4,3),('D',1,4,2),('H',)]
    m=MachineBoard(p,4);b=m.build(0,m.nb-1,[0]*m.nf,[(0,)*4,(0,)*4]);print('board size',len(b),'initial',m.state(b))
    for d in [DOWN,UP,UP,DOWN,DOWN,UP,DOWN,UP,DOWN,UP,DOWN,UP,DOWN,UP]:
        new,seen=push(b,m.start,d)
        print('UD'[d==DOWN],m.state(new),m.goal in new,len(seen))
        b=new


    # End of example test.

def expected(m,template,qa,qb,flags,counts,won=False):
    out=template.copy()
    def setbit(x,y,s,mirror=False,flipy=False):
        a=(x-3 if mirror else x+3,y-2 if flipy else y+2)
        z=(a[0],y-4 if flipy else y+4)
        out.pop(a,None);out.pop(z,None);out[a if s else z]='B'
    for i,y in enumerate(m.ay):setbit(0,y,i==qa)
    for i,y in enumerate(m.by):setbit(0,y,i==qb,True)
    for i,y in enumerate(m.fy):setbit(0,y,flags[i],True)
    for j in range(2):
        for r in range(4):
            for i in range(m.N):setbit(m.rcx+X+PITCH*i,m.cy[j]-YS[r],i>=counts[j][r],flipy=True)
    if won:
        gx,gy=m.goal;out.pop((gx-1,gy),None);out[m.goal]='B'
    return out

class AbstractMachine:
    """Independent oracle for each push, including repeated stages and NOP."""
    def __init__(self,m,counts=(0,0)):
        self.m=m;self.qa=0;self.qb=m.nb-1;self.flags=[0]*m.nf
        self.cs=[(v,)*4 for v in counts];self.won=False
    def apply(self,d):
        if d==UP:
            q=self.qa;op=self.m.prog[q];self.qb=q
            if op[0]=='H':self.won=True;return
            j=op[1];a,b,c,e=self.cs[j]
            if op[0]=='I':self.cs[j]=(a,a+1,a+1,a+1)
            else:
                self.cs[j]=(max(c-1,0),max(c-1,0),c,max(c-1,0))
                for i,k in enumerate(self.m.fc):
                    if k==j:self.flags[i]=int(c>0)
        elif d==DOWN:
            if self.qb==self.m.nb-1:self.qa=0;return
            op=self.m.prog[self.qb]
            if op[0]=='H':self.qa=self.qb;return
            j=op[1];a,b,c,e=self.cs[j]
            if op[0]=='I':self.qa=op[2];self.cs[j]=(b,)*4
            else:
                flag=self.flags[self.m.flagq.index(self.qb)];self.qa=op[3] if flag else op[2]
                self.cs[j]=(e,)*4
    def board(self,template):return expected(self.m,template,self.qa,self.qb,self.flags,self.cs,self.won)

def full_test(prog,ops,counts=(0,0),N=10):
    m=MachineBoard(prog,N);a=AbstractMachine(m,counts)
    template=m.build(a.qa,a.qb,a.flags,a.cs);b=template
    peak=0
    for d in ops:
        a.apply(d);b,seen=push(b,m.start,d);peak=max(peak,len(seen))
        want=a.board(template)
        assert b==want,(d,a.qa,a.qb,list(set(b.items())^set(want.items()))[:12])
    print(f'Full board: {len(prog)} states, {len(ops)} pushes, {len(b)} occupied cells, peak {peak} force visits, state {a.qa}, counts {a.cs}, goal {a.won} PASS',flush=True)
    return m,b,a

def verify_all():
    test_cell();test_crossbar()
    p=[('I',0,1),('I',1,2),('D',0,4,3),('D',1,4,2),('H',)]
    ops=[DOWN,LEFT,RIGHT,UP,UP,DOWN,DOWN,UP,DOWN,UP,DOWN,UP,DOWN,UP,DOWN,UP,UP,DOWN]
    full_test(p,ops,N=6)
    # Exercises both ZERO branches, larger counts, repeat-U/D, and nontermination.
    p2=[('D',1,1,0),('I',0,2),('D',0,3,2),('D',1,4,3),('H',)]
    full_test(p2,[UP,UP,DOWN,DOWN,LEFT,RIGHT]*15,counts=(2,3),N=7)
    p3=[('I',0,1),('D',0,0,0)]
    full_test(p3,[UP,DOWN]*18,N=5)
    # A wide controller has many conditional flag lanes; verifies layout scaling.
    p4=[('D',i%2,i+1,i+1) for i in range(15)]+[('H',)]
    full_test(p4,[UP,DOWN]*16,N=5,counts=(2,2))

if __name__=='__main__':verify_all()
