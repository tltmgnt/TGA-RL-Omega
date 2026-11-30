import math,random,time,heapq,json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
import legacy as base
from minibucket import Problem,bound
RUN=Path(__file__).parent/'run'; S=1000000; NODE=16
FAMILIES=['dense','blocks','grid']; METHODS=['simple','clique','mini','lp','both','threshold']; SEEDS=[11,22,33]
def dataset():
    ts=[]; seed=24000
    for split,k in [('train',4),('validation',3),('test',8)]:
        for f in FAMILIES:
            for i in range(k):
                n=([12,16,20] if split!='test' else [24,32,40])[i%3];ts.append(base.task(seed,n,f,split));seed+=1
    return ts

def cover(p,f):
    total=sum(p.values[v][a] for v,a in f.items()); groups=[]
    for a in (1,2,3):
        cl=[]
        for v in p.branch:
            if v in f or a not in p.allowed(v,f):continue
            for c in cl:
                if all(u in p.g[v] for u in c):c.append(v);break
            else:cl.append([v])
        total+=sum(max(p.values[v][a] for v in c) for c in cl);groups.append(cl)
    return min(p.simple(f),total),groups

def matrix(p,f):
    vs=[(v,a) for v in range(p.n) if v not in f for a in p.allowed(v,f) if a]; idx={va:i for i,va in enumerate(vs)}; rows=[]
    for v in range(p.n):
        z=[idx[v,a] for a in (1,2,3) if (v,a) in idx]
        if z:rows.append(z)
    for u,v in p.t['edges']:
        for a in (1,2,3):
            if (u,a) in idx and (v,a) in idx:rows.append([idx[u,a],idx[v,a]])
    for a,cs in enumerate(cover(p,f)[1],1):
        for c in cs:
            if len(c)>2:rows.append([idx[v,a] for v in c])
    return vs,rows

def dual_upper(p,f,vs,rows,y):
    assert len(y)==len(rows) and all(type(a)==int and a>=0 for a in y)
    r=[p.values[v][a]*S for v,a in vs]
    for z,cols in zip(y,rows):
        for j in cols:r[j]-=z
    return sum(p.values[v][a] for v,a in f.items())+(sum(y)+sum(max(0,a) for a in r))//S

def lp(p,f):
    vs,rows=matrix(p,f)
    if not vs:return sum(p.values[v][a] for v,a in f.items()),[]
    rr=[i for i,c in enumerate(rows) for j in c];cc=[j for c in rows for j in c]; A=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(rows),len(vs))).tocsc();c=-np.array([p.values[v][a] for v,a in vs],dtype=float)
    res=linprog(c,A_ub=A,b_ub=np.ones(len(rows)),bounds=(0,1),method='highs'); y=[max(0,round(float(-a)*S)) for a in res.ineqlin.marginals] if res.success else [0]*len(rows)
    return dual_upper(p,f,vs,rows,y),y

def gap(L,U):return (U-L)/max(1,U)
def state(p,f,L,U,c):return str((int(len(p.t['edges'])/max(1,p.n*(p.n-1)/2)>.18),min(2,len(f)//3),min(2,int(gap(L,max(L,U))*10)),min(2,int((U-c)/max(1,U)*20))))
def search(t,method,q=None,rng=None,learn=False,deadline=None):
    started=time.perf_counter_ns();p=Problem(t);L,x=p.completion({});heap=[(-p.simple({}),0,{})];serial=0; records=[];mini_calls=lp_calls=cells=0; last=None;reason='closed'; q=q if q is not None else {}; priorgap=gap(L,-heap[0][0]); initial=L
    while heap and len(records)<NODE:
        if deadline is not None and (time.perf_counter_ns()-started)/1e6>=deadline:reason='time';break
        neg,_,f=heapq.heappop(heap);u=-neg
        if u<=L:continue
        score,a=p.completion(f)
        if score>L:L,x=score,a
        simple=p.simple(f); c=cover(p,f)[0] if method!='simple' else simple;cheap=min(u,simple,c)
        st=state(p,f,L,u,cheap);opts=q.setdefault(st,[0.,0.,0.,0.]) if learn else q.get(st,[0.,0.,0.,0.]); act=0
        if cheap>L:
            if method=='mini':act=1
            elif method=='lp':act=2
            elif method=='both':act=3
            elif method=='threshold':act=2 if gap(L,cheap)>.15 and len(f)<4 else 0
            elif method=='rl':act=rng.randrange(4) if learn and rng.random()<.3 else max(range(4),key=lambda j:(opts[j],-j))
        if learn and last is not None:
            old,oa,reward=last;q[old][oa]+=.2*(reward+.95*max(opts)-q[old][oa]);last=None
        b=cheap;mb=None;dual=None;lpb=None;cell=0
        if act in (1,3):
            mb,cell,d=bound(p,f,3);b=min(b,mb);mini_calls+=1;cells+=cell
        if act in (2,3) and b>L:
            lpb,dual=lp(p,f);b=min(b,lpb);lp_calls+=1
        assert score<=b
        records.append(dict(fixed=sorted(f.items()),parent=u,cheap=cheap,action=act,state=st,mini=mb,cells=cell,lp=lpb,dual=dual,upper=b,lower=L))
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child))
        U=max([L]+[-z for z,_,_ in heap]);g=gap(L,U);reward=priorgap-g-.003*(act in (1,3))-.008*(dual is not None);priorgap=g
        if learn:last=(st,act,reward)
    U=max([L]+[-z for z,_,_ in heap]);assert base.verify(t,x)==L and L<=U
    if learn and last is not None:
        s,a,r=last;q[s][a]+=.2*(r-q[s][a])
    return dict(lower=L,upper=U,initial=initial,assignment=x,nodes=len(records),mini_calls=mini_calls,lp_calls=lp_calls,cells=cells,records=records,ms=(time.perf_counter_ns()-started)/1e6,reason='closed' if L==U else reason if reason=='time' else 'node_cap')
def summary(rows):
    return dict(n=len(rows),gap=float(np.mean([gap(r['lower'],r['upper']) for r in rows])),lower=float(np.mean([r['lower'] for r in rows])),exact=sum(r['lower']==r['upper'] for r in rows),nodes=float(np.mean([r['nodes'] for r in rows])),lp=float(np.mean([r['lp_calls'] for r in rows])),mini=float(np.mean([r['mini_calls'] for r in rows])),cells=float(np.mean([r['cells'] for r in rows])),median_ms=float(np.median([r['ms'] for r in rows])),mean_ms=float(np.mean([r['ms'] for r in rows])))
def main():
    ts=dataset();base.dump(RUN/'tasks.json',ts);train=[t for t in ts if t['split']=='train'];qs={}; training=[]
    for seed in SEEDS:
        rng=random.Random(seed);q={};order=train.copy();rng.shuffle(order)
        for t in order:training.append(dict(seed=seed,id=t['id'],result=search(t,'rl',q,rng,True)))
        qs[str(seed)]=q;print('trained',seed,flush=True)
    base.dump(RUN/'q.json',qs);base.dump(RUN/'training.json',training);rows=[]
    for t in ts:
        if t['split']=='train':continue
        methods={m:search(t,m) for m in METHODS};methods.update({f'rl{seed}':search(t,'rl',qs[str(seed)]) for seed in SEEDS});rows.append(dict(id=t['id'],split=t['split'],family=t['family'],methods=methods,milp=base.mono(t)))
        if len(rows)%6==0:print('evaluated',len(rows),flush=True)
    base.dump(RUN/'traces.json',rows)
    def sums(rs):
        d={m:summary([r['methods'][m] for r in rs]) for m in METHODS};d['rl']=summary([r['methods'][f'rl{s}'] for r in rs for s in SEEDS]);return d
    val=sums([r for r in rows if r['split']=='validation']);test=sums([r for r in rows if r['split']=='test']);best=min(METHODS,key=lambda m:val[m]['gap']);gate=val['rl']['gap']<=val[best]['gap'] and val['rl']['median_ms']<=val[best]['median_ms'] and (val['rl']['gap']<val[best]['gap'] or val['rl']['median_ms']<val[best]['median_ms']);res=dict(validation=val,test=test,families={f:sums([r for r in rows if r['split']=='test' and r['family']==f]) for f in FAMILIES},incumbent=best,promotion=bool(gate));base.dump(RUN/'results.json',res);print(json.dumps(res,indent=2))
    timed=[]
    for t in ts:
        if t['split']!='test':continue
        for limit in (10,30):
            methods=['simple','clique','mini','lp','both','threshold','rl'];random.Random(t['seed']+limit).shuffle(methods)
            for m in methods:timed.append(dict(id=t['id'],limit=limit,method=m,result=search(t,m,qs['11'] if m=='rl' else None,deadline=limit)))
    base.dump(RUN/'timed_traces.json',timed);base.dump(RUN/'timing.json',{str(l):{m:summary([r['result'] for r in timed if r['limit']==l and r['method']==m]) for m in ['simple','clique','mini','lp','both','threshold','rl']} for l in (10,30)})
if __name__=='__main__':main()
