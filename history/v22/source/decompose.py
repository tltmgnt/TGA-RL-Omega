"""Synthetic fixed-window multi-resource reservation; exact max-sum elimination."""
import json, hashlib, time, random, itertools, math
from pathlib import Path
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
ROOT=Path(__file__).parent; RUN=ROOT/'run'; D=4; CAP=262144; TOTAL=1000000

def dump(p,obj): p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def digest(o): return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def task(seed,n,family,split):
    r=random.Random(seed); e=set()
    def edge(a,b):
        if a!=b:e.add(tuple(sorted((a,b))))
    if family=='tree':
        for i in range(1,n):edge(i,r.randrange(i))
    elif family=='blocks':
        for i in range(0,n,4):
            for a,b in itertools.combinations(range(i,min(n,i+4)),2):edge(a,b)
            if i:edge(i-1,i)
    elif family=='ladder':
        for i in range(n-1):edge(i,i+1)
        for i in range(n-2):
            if i%2==0:edge(i,i+2)
    elif family=='disconnected':
        for i in range(0,n,5):
            for a,b in itertools.combinations(range(i,min(i+5,n)),2):edge(a,b)
    elif family=='dense':
        for a,b in itertools.combinations(range(n),2):
            if r.random()<.28:edge(a,b)
    elif family=='grid':
        w=int(math.sqrt(n))
        for i in range(n):
            if i%w!=w-1 and i+1<n:edge(i,i+1)
            if i+w<n:edge(i,i+w)
    # Every edge represents a shared machine; every job also has a private machine.
    # Three unit-duration reservation alternatives at times 0,1,2; option 0 rejects.
    perm=list(range(n));r.shuffle(perm);e=sorted(tuple(sorted((perm[a],perm[b]))) for a,b in e)
    values=[[0]+[r.randint(3,25) for _ in range(3)] for i in range(n)]
    t=dict(n=n,edges=e,values=values,family=family,split=split,seed=seed);t['id']=digest([n,e,values]);return t

def dataset():
    out=[]; seed=22000
    for split,count,fams in [('train',12,['tree','blocks','dense']),('validation',6,['tree','blocks','dense']),('test',10,['tree','blocks','dense','ladder','grid','disconnected'])]:
        for fam in fams:
            for i in range(count):
                n=([12,16,20][i%3] if split!='test' else [24,32,40,48,64][i%5]);
                if fam=='dense':n=([12,16,20][i%3] if split!='test' else [20,24,28,32,36][i%5])
                out.append(task(seed,n,fam,split));seed+=1
    return out

def graph(t):
    g={i:set() for i in range(t['n'])}
    for a,b in t['edges']:g[a].add(b);g[b].add(a)
    return g

def order(t,method):
    g=graph(t); seq=[]; cells=0; peak=0; width=0
    while g:
        def key(v):
            nb=g[v];fill=sum(b not in g[a] for a,b in itertools.combinations(nb,2))
            return (v,) if method=='natural' else ((len(nb),fill,v) if method=='degree' else (fill,len(nb),v))
        v=min(g,key=key);ns=g[v].copy();c=D**(len(ns)+1);cells+=c;peak=max(peak,c);width=max(width,len(ns));seq.append(v)
        for a in ns:g[a].remove(v);g[a].update(ns-{a})
        del g[v]
    return seq,dict(cells=cells,peak=peak,width=width,eligible=peak<=CAP and cells<=TOTAL)

def verify(t,x):
    assert len(x)==t['n'] and all(type(v)==int and 0<=v<D for v in x)
    # Independently interpret explicit reservation on each shared machine.
    bookings=set()
    for k,(a,b) in enumerate(t['edges']):
        for v in [a,b]:
            if x[v]:
                key=(k,x[v]-1);assert key not in bookings;bookings.add(key)
    return sum(t['values'][i][v] for i,v in enumerate(x))

def eliminate(t,method='fill'):
    start=time.perf_counter_ns();seq,stats=order(t,method)
    if not stats['eligible']:return dict(status='cap',**stats,ms=(time.perf_counter_ns()-start)/1e6)
    factors=[((i,),np.array(t['values'][i],dtype=np.int64)) for i in range(t['n'])]
    conflict=np.zeros((D,D),dtype=np.int64)
    for i in range(1,D):conflict[i,i]=-10**9
    factors += [((a,b),conflict) for a,b in t['edges']];records=[];h=hashlib.sha256()
    for v in seq:
        use=[(s,f) for s,f in factors if v in s];factors=[(s,f) for s,f in factors if v not in s];scope=tuple(sorted(set().union(*(set(s) for s,f in use))))
        val=np.zeros((D,)*len(scope),dtype=np.int64)
        for s,f in use:val+=f.reshape(tuple(D if a in s else 1 for a in scope))
        ax=scope.index(v);arg=val.argmax(axis=ax);best=val.max(axis=ax);rem=tuple(a for a in scope if a!=v)
        h.update(str((v,rem)).encode());h.update(best.astype('<i8').tobytes());h.update(arg.astype('<i8').tobytes());records.append((v,rem,arg));factors.append((rem,best))
    opt=int(sum(int(f) for s,f in factors)); x=[0]*t['n']
    for v,rem,arg in reversed(records):x[v]=int(arg[tuple(x[a] for a in rem)])
    assert verify(t,x)==opt
    return dict(status='exact',objective=opt,upper=opt,assignment=x,table_digest=h.hexdigest(),**stats,ms=(time.perf_counter_ns()-start)/1e6)

def greedy(t):
    g=graph(t);x=[0]*t['n']
    for v in sorted(g,key=lambda i:(-max(t['values'][i]),len(g[i]),i)):
        x[v]=max([a for a in range(D) if not a or all(x[u]!=a for u in g[v])],key=lambda a:t['values'][v][a])
    return x

def mono(t):
    start=time.perf_counter_ns();n=t['n']; rr=[];cc=[];row=0
    for i in range(n):
        for a in range(3):rr.append(row);cc.append(3*i+a)
        row+=1
    for i,j in t['edges']:
        for a in range(3):rr.extend([row,row]);cc.extend([3*i+a,3*j+a]);row+=1
    A=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(row,3*n)).tocsc();c=-np.array(t['values'])[:,1:].ravel();x=greedy(t);obj=verify(t,x)
    res=milp(c,integrality=np.ones(3*n),bounds=Bounds(0,1),constraints=LinearConstraint(A,-np.inf,1),options={'time_limit':.15,'mip_rel_gap':0.0})
    if res.x is not None:
        z=np.rint(res.x).astype(int).reshape(n,3);cand=[int(np.argmax(a))+1 if a.max()>0 else 0 for a in z]
        try:
            score=verify(t,cand)
            if score>obj:obj,x=score,cand
        except AssertionError:pass
    numeric_bound=getattr(res,'mip_dual_bound',None)
    return dict(status='solver_optimal' if res.status==0 else 'limited',assignment=x,objective=obj,upper=sum(max(a) for a in t['values']),numeric_upper=float(-numeric_bound) if numeric_bound is not None and np.isfinite(numeric_bound) else None,solver_status=int(res.status),ms=(time.perf_counter_ns()-start)/1e6)

def features(t):
    g=graph(t);n=t['n'];deg=[len(a) for a in g.values()];return [n,len(t['edges'])/max(1,n*(n-1)/2),max(deg),sum(deg)/n,float(np.std(deg))]

def brute(t):
    return max(sum(t['values'][i][v] for i,v in enumerate(x)) for x in itertools.product(range(D),repeat=t['n']) if all(not x[a] or x[a]!=x[b] for a,b in t['edges']))

def main():
    RUN.mkdir(exist_ok=True);tasks=dataset();dump(RUN/'tasks.json',tasks);rows=[]
    for i,t in enumerate(tasks):
        a={m:eliminate(t,m) for m in ['natural','degree','fill']};a['milp']=mono(t);rows.append(dict(id=t['id'],split=t['split'],family=t['family'],methods=a))
        if i%20==0:print(i,flush=True)
    dump(RUN/'traces.json',rows)
    # Fit only on training; use capped-DP fallback to MILP for every policy.
    train=[(t,r) for t,r in zip(tasks,rows) if t['split']=='train'];model=make_pipeline(StandardScaler(),LogisticRegression(random_state=22,C=1))
    y=[int(r['methods']['fill']['status']=='exact' and r['methods']['fill']['ms']<r['methods']['milp']['ms']) for t,r in train]
    model.fit([features(t) for t,r in train],y);sc,lr=model.steps[0][1],model.steps[1][1];params=dict(mean=sc.mean_.tolist(),scale=sc.scale_.tolist(),coef=lr.coef_[0].tolist(),intercept=float(lr.intercept_[0]),training_positive=sum(y),training_count=len(y));dump(RUN/'router.json',params)
    def prob(t):return float(model.predict_proba([features(t)])[0,1])
    def choice(t,r,kind,threshold):
        ok=r['methods']['fill']['status']=='exact';return 'fill' if ok and (kind=='cap' or kind=='threshold' and r['methods']['fill']['cells']<=threshold or kind=='learned' and prob(t)>=threshold) else 'milp'
    # threshold selection based on recorded validation times, including fill planning for all routing policies
    val=[(t,r) for t,r in zip(tasks,rows) if t['split']=='validation']
    def cost(t,r,k,b):
        m=choice(t,r,k,b);return r['methods'][m]['ms'] # counterfactual timing, no router overhead
    configs={k:min(bs,key=lambda b:sum(cost(t,r,k,b) for t,r in val)) for k,bs in [('threshold',[256,1024,4096,16384,65536,262144,1000000]),('learned',[.2,.4,.5,.6,.8])]}
    dump(RUN/'routing.json',dict(thresholds=configs,validation_count=len(val)))
    def summarize(items):
        out={}
        for method in ['natural','degree','fill','milp','cap','threshold','learned']:
            rec=[]
            for t,r in items:
                m=method if method in r['methods'] else choice(t,r,method,configs.get(method,0));a=r['methods'][m];ref=r['methods']['fill'];ref=ref['objective'] if ref['status']=='exact' else r['methods']['milp']['objective'] if r['methods']['milp']['status']=='solver_optimal' else None
                rec.append((m,a,ref))
            valid=[(m,a,ref) for m,a,ref in rec if 'objective' in a];matched=[(a,ref) for m,a,ref in valid if ref is not None]
            out[method]=dict(n=len(rec),resolved=len(valid),exact_dp=sum(a['status']=='exact' for m,a,ref in rec),solver_optimal=sum(a['status']=='solver_optimal' for m,a,ref in rec),mean_ms=float(np.mean([a['ms'] for m,a,ref in rec])),median_ms=float(np.median([a['ms'] for m,a,ref in rec])),mean_objective=float(np.mean([a['objective'] for m,a,ref in valid])) if valid else None,ref_count=len(matched),mean_regret=float(np.mean([(ref-a['objective'])/ref for a,ref in matched])) if matched else None,fill_calls=sum(m=='fill' for m,a,ref in rec))
        return out
    test=[(t,r) for t,r in zip(tasks,rows) if t['split']=='test'];results=dict(overall=summarize(test),families={f:summarize([(t,r) for t,r in test if t['family']==f]) for f in sorted({t['family'] for t,r in test})},validation=summarize(val));dump(RUN/'results.json',results);print(json.dumps(results['overall'],indent=2))
if __name__=='__main__':main()
