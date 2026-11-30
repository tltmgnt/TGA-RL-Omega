"""Exact-arithmetic dual transfer for repeated reservation workloads."""
import json,sqlite3,time,heapq,random,hashlib,itertools
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import legacy as base
from minibucket import Problem
from adaptive import cover
S=10**6; RUN=Path(__file__).parent/'run'; CAP=16
FAMS=('blocks','dense','grid'); METHODS=('cheap','transfer','root','fresh','adaptive','adaptive_cold'); THRESHOLDS=(.02,.06,.12,.20)
def topology(t):return base.digest([t['n'],t['edges']])
def dataset():
    out=[]
    for fi,f in enumerate(FAMS):
        for j in range(8):
            n=(24,32,40)[j%3]; src=base.task(25000+fi*100+j,n,f,'train' if j<4 else 'test')
            if j<4:out.append(src)
            for k in range(3 if j<4 else 2):
                r=random.Random(26000+fi*1000+j*10+k);t=json.loads(json.dumps(src));t['split']='validation' if j<4 and k==0 else 'test';t['regime']='related' if j<4 else 'novel';t['values']=[[0]+[max(1,min(40,x+r.randint(-5,5))) for x in row[1:]] for row in src['values']];t['id']=base.digest([n,t['edges'],t['values']]);out.append(t)
    assert len({t['id'] for t in out})==len(out);return out

def rows_for(p):
    rows=[tuple(3*v+a-1 for a in (1,2,3)) for v in range(p.n)]
    rows += [tuple(3*v+a-1 for v in (u,w)) for u,w in p.t['edges'] for a in (1,2,3)]
    cs=[]
    for v in sorted(p.g,key=lambda v:(-len(p.g[v]),v)):
        for cl in cs:
            if all(u in p.g[v] for u in cl):cl.append(v);break
        else:cs.append([v])
    for a in (1,2,3):
        rows += [tuple(sorted(3*v+a-1 for v in c)) for c in cs if len(c)>2]
    return sorted(set(rows))

def restricted(p,rows,f):
    vs=[3*v+a-1 for v in range(p.n) if v not in f for a in p.allowed(v,f) if a]; ix={v:i for i,v in enumerate(vs)}
    rr=[(i,[ix[v] for v in row if v in ix]) for i,row in enumerate(rows)];rr=[(i,r) for i,r in rr if r]
    c=[p.values[v//3][v%3+1] for v in vs];fixed=sum(p.values[v][a] for v,a in f.items());return c,rr,fixed

def evaluate(c,rr,fixed,y):
    if not all(type(z)==int and z>=0 for z in y):raise ValueError("invalid dual")
    residual=[v*S for v in c];total=fixed*S
    for i,row in rr:
        z=y[i];total+=z
        for j in row:residual[j]-=z
    return (total+sum(max(0,z) for z in residual))//S

def solve(c,rr,fixed,nrows):
    y=[0]*nrows
    if c:
        ix=[i for i,(_,row) in enumerate(rr) for _ in row];jx=[j for _,row in rr for j in row]
        A=coo_matrix((np.ones(len(ix)),(ix,jx)),shape=(len(rr),len(c))).tocsc()
        res=linprog(-np.array(c,dtype=float),A_ub=A,b_ub=np.ones(len(rr)),bounds=(0,1),method='highs');assert res.success
        for (i,_),z in zip(rr,res.ineqlin.marginals):y[i]=max(0,round(-float(z)*S))
    return y

def get(db,p,rows):
    rec=db.execute('SELECT payload,digest FROM witnesses WHERE topology=?',(topology(p.t),)).fetchone()
    if not rec:return None
    raw,h=rec
    if hashlib.sha256(raw.encode()).hexdigest()!=h:raise ValueError("memory digest mismatch")
    z=json.loads(raw)
    if z['rows']!=[list(r) for r in rows] or len(z['y'])!=len(rows) or not all(type(v)==int and v>=0 for v in z['y']):raise ValueError('invalid stored witness')
    return z

def create_db(ts,path):
    path.unlink(missing_ok=True);db=sqlite3.connect(path);db.execute('CREATE TABLE witnesses(topology TEXT PRIMARY KEY,payload TEXT NOT NULL,digest TEXT NOT NULL)')
    for t in ts:
        if t['split']!='train':continue
        p=Problem(t);rows=rows_for(p);c,rr,f=restricted(p,rows,{});y=solve(c,rr,f,len(rows));raw=json.dumps(dict(source=t['id'],rows=rows,y=y,upper=evaluate(c,rr,f,y)),separators=(',',':'));db.execute('INSERT INTO witnesses VALUES(?,?,?)',(topology(t),raw,hashlib.sha256(raw.encode()).hexdigest()))
    db.commit();return db

def search(t,method,db,threshold=.12,cap=CAP):
    tick=time.perf_counter_ns();p=Problem(t);rows=rows_for(p);mem=get(db,p,rows) if method in ('transfer','adaptive') else None;L,x=p.completion({});initial=L;heap=[(-p.simple({}),0,{},None)];serial=0;log=[];calls=hits=0
    while heap and len(log)<cap:
        neg,_,f,parent=heapq.heappop(heap);u=-neg
        if u<=L:continue
        l,a=p.completion(f)
        if l>L:L,x=l,a
        b=min(u,p.simple(f),cover(p,f)[0]);c,rr,fix=restricted(p,rows,f);witness=None;old=None;fresh=None;source=None
        if b>L and method!='cheap':
            candidates=[]
            if mem is not None:candidates.append(('memory',mem['y']))
            if parent is not None:candidates.append(('parent',parent))
            if candidates:
                old,source,witness=min((evaluate(c,rr,fix,y),name,y) for name,y in candidates);b=min(b,old);hits+=1
            if b>L and (method=='fresh' or (method=='root' and not f) or (method in ('adaptive','adaptive_cold') and (b-L)/max(1,b)>threshold)):
                y=solve(c,rr,fix,len(rows));fresh=evaluate(c,rr,fix,y);calls+=1
                if old is None or fresh<old:witness=y
                b=min(b,fresh)
            else:y=None
        else:y=None
        assert l<=b
        log.append(dict(fixed=sorted(f.items()),parent_upper=u,upper=b,lower=L,reused=old,source=source,fresh=fresh,dual=y))
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child,witness))
    U=max([L]+[-u for u,*_ in heap]);assert base.verify(t,x)==L<=U
    return dict(lower=L,upper=U,initial=initial,assignment=x,nodes=len(log),lp=calls,reuse=hits,memory=mem is not None,trace=log,ms=(time.perf_counter_ns()-tick)/1e6)
def gap(r):return (r['upper']-r['lower'])/max(1,r['upper'])
def summary(rs):return dict(n=len(rs),gap=float(np.mean([gap(r) for r in rs])),objective=float(np.mean([r['lower'] for r in rs])),exact=sum(r['upper']==r['lower'] for r in rs),lp=float(np.mean([r['lp'] for r in rs])),reuse=float(np.mean([r['reuse'] for r in rs])),median_ms=float(np.median([r['ms'] for r in rs])),mean_ms=float(np.mean([r['ms'] for r in rs])))
def main():
    ts=dataset();base.dump(RUN/'tasks.json',ts);db=create_db(ts,RUN/'memory.sqlite');val=[t for t in ts if t['split']=='validation'];test=[t for t in ts if t['split']=='test'];tuning=[]
    for th in THRESHOLDS:
        rs=[search(t,'adaptive',db,th) for t in val];tuning.append(dict(threshold=th,**summary(rs),traces=rs,utility=float(np.mean([gap(r)+.002*r['lp'] for r in rs]))))
    th=min(tuning,key=lambda x:x['utility'])['threshold'];base.dump(RUN/'tuning.json',tuning); traces=[]
    for t in test:
        for m in METHODS:traces.append(dict(id=t['id'],family=t['family'],regime=t['regime'],method=m,**search(t,m,db,th)))
    base.dump(RUN/'traces.json',traces);results={s:{m:summary([r for r in traces if r['method']==m and (s=='all' or r['regime']==s)]) for m in METHODS} for s in ('all','related','novel')};base.dump(RUN/'results.json',dict(threshold=th,results=results));print(json.dumps(results,indent=2));db.close()
if __name__=='__main__':main()
