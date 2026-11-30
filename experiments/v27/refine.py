"""Certified dual-coordinate refinement with neural and memory initialization."""
import sys,json,time,random,heapq,itertools
from pathlib import Path
import numpy as np
import torch
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'v26'))
from experiment import m,base,Problem,Net,graph_data,predict,train,SEEDS
RUN=ROOT/'run'; CAP=8; SWEEPS=(0,1,4,16)
METHODS=('cheap','zero4','neural4','memory4','fusion4','zero16','neural16','root_lp','fresh')
def dataset():
    out=[];k=270000
    for split,fams,count,sizes in [('train',('blocks','dense','grid'),6,(15,19,23)),('validation',('blocks','dense','grid'),3,(25,29,33)),('test',('blocks','dense','grid','ladder'),3,(30,38,46))]:
        for fam in fams:
            for i in range(count):
                t=base.task(k,sizes[i%len(sizes)],fam,split);k+=1;t['regime']='novel';out.append(t)
    for t in list(out):
        if t['split']!='train':continue
        r=random.Random(t['seed']+10000);q=json.loads(json.dumps(t));q['split']='test';q['regime']='related';q['source']=t['id'];q['values']=[[0]+[max(1,v+r.randint(-6,6)) for v in row[1:]] for row in t['values']];q['id']=base.digest([q['n'],q['edges'],q['values']]);out.append(q)
    return out

def objective(c,rr,f,y):
    residual=[v*m.S for v in c];total=f*m.S
    for i,row in rr:
        total+=y[i]
        for j in row:residual[j]-=y[i]
    return total+sum(max(0,v) for v in residual)

def refine(c,rr,f,y,sweeps):
    if any(type(v)!=int or v<0 for v in y):raise ValueError('invalid price')
    y=y.copy();residual=[v*m.S for v in c]
    for i,row in rr:
        for j in row:residual[j]-=y[i]
    history=[objective(c,rr,f,y)];active=sorted(rr,key=lambda x:(-len(x[1]),x[0]))
    for s in range(sweeps):
        for i,row in (active if s%2==0 else reversed(active)):
            old=y[i];q=sorted((max(0,residual[j]+old) for j in row),reverse=True)
            low=q[1] if len(q)>1 else 0;new=min(q[0],max(low,old));d=new-old;y[i]=new
            for j in row:residual[j]-=d
        v=objective(c,rr,f,y);assert v<=history[-1];history.append(v)
    return y,history

def setup(t,net,db):
    p=Problem(t);rows=m.rows_for(p);c,rr,f=m.restricted(p,rows,{})
    zero=[0]*len(rows);neural=predict(net,p,rows);rec=m.get(db,p,rows);mem=rec['y'] if rec else zero
    fusion=min((zero,neural,mem),key=lambda y:objective(c,rr,f,y))
    return p,rows,c,rr,f,dict(zero=zero,neural=neural,memory=mem,fusion=fusion),bool(rec)

def search(t,method,net,db):
    tick=time.perf_counter_ns();p=Problem(t);rows=m.rows_for(p);c,rr,f=m.restricted(p,rows,{});root=None;hist=[];calls=0;hit=False
    if method=='root_lp':root=m.solve(c,rr,f,len(rows));calls=1
    elif method not in ('cheap','fresh'):
        name=method.rstrip('0123456789');s=int(method[len(name):]);zero=[0]*len(rows);y=zero
        if name in ('neural','fusion'):y=predict(net,p,rows)
        if name in ('memory','fusion'):
            rec=m.get(db,p,rows);hit=rec is not None;mem=rec['y'] if rec else zero
            y=mem if name=='memory' else min((zero,y,mem),key=lambda z:objective(c,rr,f,z))
        root,hist=refine(c,rr,f,y,s)
    L,x=p.completion({});heap=[(-p.simple({}),0,{})];serial=0;trace=[]
    while heap and len(trace)<CAP:
        neg,_,f=heapq.heappop(heap);u=-neg
        if u<=L:continue
        score,a=p.completion(f)
        if score>L:L,x=score,a
        b=min(u,p.simple(f),m.cover(p,f)[0]);c,rr,fix=m.restricted(p,rows,f);y=None
        if method=='fresh' and b>L:y=m.solve(c,rr,fix,len(rows));calls+=1
        elif root is not None:y=root
        if y is not None:b=min(b,m.evaluate(c,rr,fix,y))
        assert score<=b
        trace.append(dict(fixed=sorted(f.items()),parent=u,upper=b,lower=L,dual=y if method=='fresh' else None))
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child))
    U=max([L]+[-z for z,*_ in heap]);assert base.verify(t,x)==L<=U
    return dict(lower=L,upper=U,assignment=x,lp=calls,nodes=len(trace),root=root,history=hist,hit=hit,trace=trace,ms=(time.perf_counter_ns()-tick)/1e6)

def summary(rs):
    return dict(n=len(rs),gap=float(np.mean([m.gap(r) for r in rs])),lp=float(np.mean([r['lp'] for r in rs])),objective=float(np.mean([r['lower'] for r in rs])),exact=sum(r['lower']==r['upper'] for r in rs),median_ms=float(np.median([r['ms'] for r in rs])))
def aggregate(ts,traces,roots):
    by={t['id']:t for t in ts};val={a:summary([r for r in traces if r['split']=='validation' and r['method']==a]) for a in METHODS};inc=min(('zero4','zero16','root_lp','fresh'),key=lambda a:val[a]['gap']+.002*val[a]['lp']);gate={a:val[a]['gap']<=val[inc]['gap'] and val[a]['objective']>=val[inc]['objective'] and val[a]['median_ms']<val[inc]['median_ms'] for a in ('neural4','neural16','fusion4')}
    res={s:{a:summary([r for r in traces if r['split']=='test' and r['method']==a and (s=='all' or r['regime']==s)]) for a in METHODS} for s in ('all','related','novel')}
    stats={s:{a:{str(k):float(np.mean([(r['history'][k]-r['lp'])/max(1,r['lp']) for r in roots if r['method']==a and by[r['id']]['split']=='test' and (s=='all' or by[r['id']]['regime']==s)])) for k in SWEEPS} for a in ('zero','neural','memory','fusion')} for s in ('all','related','novel')}
    return dict(validation_metrics=val,reference=inc,promotion=gate,results=res,root_excess=stats)
def main():
    RUN.mkdir(exist_ok=True);ts=dataset();base.dump(RUN/'tasks.json',ts);training=[t for t in ts if t['split']=='train'];db=m.create_db(training,RUN/'memory.sqlite');data=[]
    for t in training:
        p=Problem(t);rows=m.rows_for(p);A,c=graph_data(p,rows);y=m.get(db,p,rows)['y'];data.append((A,c,torch.tensor(y,dtype=torch.float32)/(m.S*25)))
    traces=[];roots=[]
    for seed in SEEDS:
        net=train(data,seed);torch.save(net.state_dict(),RUN/f'{seed}.pt');rng=random.Random(seed)
        for t in ts:
            if t['split']=='train':continue
            p,rows,c,rr,f,prices,hit=setup(t,net,db);ref=m.solve(c,rr,f,len(rows));lp=objective(c,rr,f,ref)
            for name,y in prices.items():
                z,h=refine(c,rr,f,y,max(SWEEPS));roots.append(dict(id=t['id'],seed=seed,method=name,hit=hit,lp=lp,history=h,final=z,reference=ref))
            order=list(METHODS);rng.shuffle(order)
            for method in order:traces.append(dict(id=t['id'],seed=seed,split=t['split'],regime=t['regime'],family=t['family'],method=method,**search(t,method,net,db)))
        print('completed seed',seed,flush=True)
    base.dump(RUN/'traces.json',traces);base.dump(RUN/'roots.json',roots)
    out=dict(tasks=len(ts),training=len(training),validation=sum(t['split']=='validation' for t in ts),test=sum(t['split']=='test' for t in ts),updates=720,parameters=sum(x.numel() for x in net.parameters()),**aggregate(ts,traces,roots));base.dump(RUN/'results.json',out);print(json.dumps(out,indent=2));db.close()
if __name__=='__main__':main()
