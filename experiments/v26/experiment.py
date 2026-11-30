"""Bipartite neural dual prediction with exact bounded-search certificates."""
import sys, json, time, heapq, random, itertools
from pathlib import Path
from collections import defaultdict
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'v25'))
import memory as m
from audit import independent_bound,validrows
from minibucket import Problem
import legacy as base
RUN=ROOT/'run'; SEEDS=(11,22,33); CAP=8; SCALE=25.; COST=.002
METHODS=('cheap','root_lp','fresh','adaptive_cold','neural','neural_adaptive','neural_rl')
torch.set_num_threads(1)

def dataset():
    out=[]; k=260000
    for split,fams,count,sizes in [('train',('blocks','dense','grid'),8,(16,20,24)),('validation',('blocks','dense','grid'),3,(24,28,32)),('test',('blocks','dense','grid','ladder'),6,(28,36,44))]:
        for fam in fams:
            for i in range(count):
                out.append(base.task(k,sizes[i%len(sizes)],fam,split));k+=1
    return out

def graph_data(p,rows):
    A=torch.zeros(len(rows),3*p.n)
    for i,r in enumerate(rows): A[i,list(r)]=1
    c=torch.tensor([v for row in p.values for v in row[1:]],dtype=torch.float32)/SCALE
    return A,c

class Net(nn.Module):
    def __init__(self):
        super().__init__();self.v=nn.Linear(2,16);self.r=nn.Linear(3,16)
        self.vstep=nn.Linear(32,16);self.rstep=nn.Linear(32,16);self.out=nn.Linear(16,1)
    def forward(self,A,c):
        rd=A.sum(1).clamp_min(1);vd=A.sum(0).clamp_min(1)
        v=F.relu(self.v(torch.stack((c,vd/20),1)))
        r=F.relu(self.r(torch.stack((rd/4,A@c/rd,(A@c)/4),1)))
        for _ in range(2):
            r=F.relu(self.rstep(torch.cat((r,(A@v)/rd[:,None]),1)))
            v=F.relu(self.vstep(torch.cat((v,(A.T@r)/vd[:,None]),1)))
        return F.softplus(self.out(r).squeeze(-1))

def train(data,seed):
    torch.manual_seed(seed);rng=random.Random(seed);net=Net();opt=torch.optim.Adam(net.parameters(),lr=.003)
    for step in range(240):
        A,c,y=data[rng.randrange(len(data))];pred=net(A,c)
        # Match LP witnesses, then optimize the valid dual objective directly.
        imitation=F.mse_loss(pred,y);dual=(pred.sum()+F.relu(c-A.T@pred).sum())/len(c)
        loss=imitation if step<120 else .1*imitation+dual
        opt.zero_grad();loss.backward();opt.step()
    return net

def predict(net,p,rows):
    A,c=graph_data(p,rows)
    with torch.no_grad(): y=net(A,c)
    if not torch.isfinite(y).all():raise ValueError('nonfinite prediction')
    return [max(0,round(float(z)*SCALE*m.S)) for z in y]

def state(b,L,f):return (min(4,int(10*(b-L)/max(1,b))),min(2,len(f)//3))
def search(t,method,net=None,q=None,rng=None,learn=False,threshold=.12):
    tick=time.perf_counter_ns();p=Problem(t);rows=m.rows_for(p);L,x=p.completion({});initial=L
    neural=method.startswith('neural');root=predict(net,p,rows) if neural else None
    heap=[(-p.simple({}),0,{},None)];serial=calls=0;trace=[];last=None
    while heap and len(trace)<CAP:
        neg,_,f,parent=heapq.heappop(heap);u=-neg
        if u<=L:continue
        score,a=p.completion(f)
        if score>L:L,x=score,a
        b=min(u,p.simple(f),m.cover(p,f)[0]);c,rr,fix=m.restricted(p,rows,f)
        candidates=[(m.evaluate(c,rr,fix,y),name,y) for name,y in [('neural',root),('parent',parent)] if y is not None]
        old,source,w=min(candidates) if candidates else (None,None,None)
        if old is not None:b=min(b,old)
        s=state(b,L,f);action=0;y=None;fresh=None
        if b>L:
            if method=='fresh' or (method=='root_lp' and not f) or (method in ('adaptive_cold','neural_adaptive') and (b-L)/max(1,b)>threshold):action=1
            if method=='neural_rl':
                action=int(np.argmax(q.get(s,[0.,0.])))
                if learn and rng.random()<.25:action=rng.randrange(2)
        if action:
            y=m.solve(c,rr,fix,len(rows));fresh=m.evaluate(c,rr,fix,y);calls+=1
            if old is None or fresh<old:w=y
            b=min(b,fresh)
        assert score<=b
        trace.append(dict(fixed=sorted(f.items()),parent_upper=u,upper=b,lower=L,reused=old,source=source,fresh=fresh,dual=y,state=list(s),action=action))
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child,w))
        U=max([L]+[-z for z,*_ in heap]);g=(U-L)/max(1,U)
        if learn:
            before=(max(L,u, *[-z for z,*_ in heap])-L)/max(1,L,u,*[-z for z,*_ in heap]);reward=before-g-COST*action
            if last is not None:
                ps,pa,pr=last;arr=q.setdefault(ps,[0.,0.]);arr[pa]+=.2*(pr+.97*max(q.get(s,[0.,0.]))-arr[pa])
            last=(s,action,reward)
    if learn and last is not None:
        s,a,r=last;arr=q.setdefault(s,[0.,0.]);arr[a]+=.2*(r-arr[a])
    U=max([L]+[-z for z,*_ in heap]);assert base.verify(t,x)==L<=U
    return dict(lower=L,upper=U,assignment=x,lp=calls,nodes=len(trace),root=root,trace=trace,ms=(time.perf_counter_ns()-tick)/1e6)

def summarize(rs):
    return dict(n=len(rs),gap=float(np.mean([m.gap(r) for r in rs])),lp=float(np.mean([r['lp'] for r in rs])),objective=float(np.mean([r['lower'] for r in rs])),exact=sum(r['lower']==r['upper'] for r in rs),median_ms=float(np.median([r['ms'] for r in rs])))

def main():
    RUN.mkdir(exist_ok=True);ts=dataset();base.dump(RUN/'tasks.json',ts)
    trainset=[t for t in ts if t['split']=='train'];val=[t for t in ts if t['split']=='validation'];test=[t for t in ts if t['split']=='test'];data=[]
    for t in trainset:
        p=Problem(t);rows=m.rows_for(p);A,c=graph_data(p,rows);cc,rr,f=m.restricted(p,rows,{});y=m.solve(cc,rr,f,len(rows));data.append((A,c,torch.tensor(y,dtype=torch.float32)/(m.S*SCALE)))
    traces=[];validation=[];models=[];permutation=[]
    for seed in SEEDS:
        net=train(data,seed);torch.save(net.state_dict(),RUN/f'{seed}.pt');q={};rng=random.Random(seed)
        for _ in range(1):
            order=trainset.copy();rng.shuffle(order)
            for t in order:search(t,'neural_rl',net,q,rng,True)
        base.dump(RUN/f'{seed}_q.json',[[list(k),v] for k,v in sorted(q.items())]);models.append((net,q))
        for t in val:
            for method in ('adaptive_cold','neural_adaptive','neural_rl'):
                validation.append(dict(id=t['id'],seed=seed,method=method,**search(t,method,net,q)))
        for t in test:
            p=Problem(t);rows=m.rows_for(p);A,c=graph_data(p,rows);g=torch.Generator().manual_seed(seed+t['seed']);rp=torch.randperm(len(rows),generator=g);vp=torch.randperm(len(c),generator=g)
            with torch.no_grad():err=float((net(A[rp][:,vp],c[vp])-net(A,c)[rp]).abs().max())
            assert err<1e-4;permutation.append(err)
            order=list(METHODS);rng.shuffle(order)
            for method in order:traces.append(dict(id=t['id'],seed=seed,family=t['family'],method=method,**search(t,method,net,q)))
    vs={a:summarize([r for r in validation if r['method']==a]) for a in ('adaptive_cold','neural_adaptive','neural_rl')}
    # Predeclared validation-only gate: preserve gap, objective, and reduce LP calls.
    incumbent=vs['adaptive_cold'];gate={a:(v['gap']<=incumbent['gap'] and v['objective']>=incumbent['objective'] and v['lp']<incumbent['lp']) for a,v in vs.items() if a!='adaptive_cold'}
    base.dump(RUN/'validation.json',validation);base.dump(RUN/'traces.json',traces)
    res={fam:{a:summarize([r for r in traces if r['method']==a and (fam=='all' or r['family']==fam)]) for a in METHODS} for fam in ('all','blocks','dense','grid','ladder')}
    out=dict(tasks=len(ts),train=len(trainset),validation=len(val),test=len(test),parameters=sum(p.numel() for p in models[0][0].parameters()),updates=720,rl_episodes=72,permutation_max=max(permutation),results=res,validation_metrics=vs,promotion=gate)
    base.dump(RUN/'results.json',out);print(json.dumps(out,indent=2))

if __name__=='__main__':main()
