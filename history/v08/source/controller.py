"""Multi-step Q-learning over incremental definite-Horn proof search."""
import collections as C, json, random, statistics as S, time, math
from pathlib import Path
import cycle as c
ROOT=Path(__file__).parent; OUT=ROOT/'run'; SEEDS=(11,22,33)
CAP=96; FC=.008; DC=.015
ACTIONS=('distance16','distance4','scc16','scc4','fifo16','stop')
METHODS=('fixed32','fixed64','fixed96','escalate','structural','learned','exhaustive')
SPLITS=('standard','deep','cyclic','random_shift')
def dataset():
    rng=random.Random(81808); seen=set(); out={}
    for split,num in [('train',180),('validation',60),*((s,60) for s in SPLITS)]:
        arr=[]
        for i in range(num):
            while True:
                positive=i%2==0; family=(i//2)%3
                if split=='random_shift' or (split in ('train','validation') and family==2):
                    t=c.random_task(rng,rng.choice([64,96,128] if split=='random_shift' else [24,48,72]),positive)
                else:
                    depth=rng.choice({'train':[3,6,9,12,18,24,30], 'validation':[4,8,14,20,28], 'standard':[4,5,6,7], 'deep':[14,20,26,34], 'cyclic':[12,18,26,34]}[split]); cyclic=split=='cyclic' or (split in ('train','validation') and family==1)
                    t=c.make(rng,depth,positive,cyclic)
                fp=c.fingerprint(t)
                if fp not in seen:seen.add(fp);arr.append(t);break
        out[split]=arr
    return out
class Search:
    def __init__(self,t,top):
        self.t=t;self.d,self.comp,self.sizes=top;self.cone=set(self.d);self.known=set(t['facts']);self.steps=[];self.ready=set();self.users=C.defaultdict(list);self.pending={};self.inspections=0
        for i,(a,b) in enumerate(t['rules']):
            self.inspections+=1
            if b not in self.cone:continue
            missing=set(a)-self.known;self.inspections+=len(a);self.pending[i]=len(missing)
            for x in missing:self.users[x].append(i)
            if not missing and b not in self.known:self.ready.add(i)
    def status(self):
        return 'proved' if self.t['goal'] in self.known else 'refuted' if not self.ready else 'unknown'
    def state(self):
        rem=len(self.cone-self.known); left=CAP-len(self.steps); ready=len(self.ready)
        bucket=lambda v,edges:sum(v>=e for e in edges)
        nearest=min((self.d[self.t['rules'][i][1]] for i in self.ready),default=0)
        return (bucket(rem,[16,40,80]),bucket(left,[16,40,72]),bucket(ready,[3,10]),bucket(nearest,[2,6]),int(max(self.sizes)>1))
    def advance(self,kind,n,limit=CAP):
        for _ in range(min(n,limit-len(self.steps))):
            if self.status()!='unknown':break
            self.inspections+=len(self.ready)
            if kind=='distance':i=min(self.ready,key=lambda i:(self.d[self.t['rules'][i][1]],i))
            elif kind=='scc':i=min(self.ready,key=lambda i:(self.comp[self.t['rules'][i][1]],self.d[self.t['rules'][i][1]],i))
            elif kind=='fifo':i=min(self.ready)
            else:raise ValueError(kind)
            a,b=self.t['rules'][i];assert set(a)<=self.known and b not in self.known
            self.steps.append(i);self.known.add(b)
            for j in self.users[b]:
                self.inspections+=1;self.pending[j]-=1
                if self.pending[j]==0 and self.t['rules'][j][1] not in self.known:self.ready.add(j)
            self.inspections+=len(self.ready);self.ready={j for j in self.ready if self.t['rules'][j][1] not in self.known}
    def certificate(self):
        s=self.status();return self.steps[:] if s=='proved' else sorted(self.known|(set(range(self.t['n']))-self.cone)) if s=='refuted' else None
def choose(q,state):return max(range(len(ACTIONS)),key=lambda a:q.get(state,[.12]*len(ACTIONS))[a])
def run(t,top,method,q=None,rng=None,epsilon=0,learn=False):
    x=Search(t,top); decisions=[]; total=0.; limit={'fixed32':32,'fixed64':64,'exhaustive':t['n']}.get(method,CAP)
    while x.status()=='unknown' and len(x.steps)<limit:
        state=x.state(); before=len(x.steps)
        if method=='learned':
            ai=rng.randrange(len(ACTIONS)) if rng is not None and rng.random()<epsilon else choose(q,state); action=ACTIONS[ai]
        elif method.startswith('fixed') or method=='exhaustive':action='distance'+str(limit-before)
        elif method=='escalate':action='distance'+str([8,16,32,40][min(len(decisions),3)])
        elif method=='structural':action='scc16' if max(x.sizes)>1 and len(x.ready)>3 else 'distance16'
        else:raise ValueError(method)
        if action!='stop':
            kind=action.rstrip('0123456789'); n=int(action[len(kind):]);x.advance(kind,n,limit)
        done=action=='stop' or x.status()!='unknown' or len(x.steps)>=limit
        reward=-FC*(len(x.steps)-before)-DC+(1. if x.status()!='unknown' and done else 0.)
        total+=reward;decisions.append({'state':list(state),'action':action,'before':before,'after':len(x.steps),'reward':round(reward,9)})
        if learn:
            vals=q.setdefault(state,[.12]*len(ACTIONS));target=reward+(0 if done else max(q.get(x.state(),[.12]*len(ACTIONS))))
            vals[ai]+=.20*(target-vals[ai])
        if done:break
    if not decisions and x.status()!='unknown':total=1.
    return {'status':x.status(),'certificate':x.certificate(),'steps':x.steps,'decisions':decisions,'work_proxy':x.inspections,'utility':round(total,9),'limit':limit}
def fit(tasks,tops,seed):
    rng=random.Random(seed);q={}; logs=[]
    for epoch in range(6):
        order=list(range(len(tasks)));rng.shuffle(order)
        for j in order:
            r=run(tasks[j],tops[j],'learned',q,rng,max(.08,.35-.04*epoch),True)
            assert c.verify(tasks[j],r,CAP)
            logs.append({'epoch':epoch,'task':j,'status':r['status'],'utility':r['utility'],'decisions':r['decisions']})
    return q,logs
def packq(q):return {','.join(map(str,k)):v for k,v in sorted(q.items())}
def unpackq(q):return {tuple(map(int,k.split(','))):v for k,v in q.items()}
def summarize(rows):
    return {**{s:sum(r['status']==s for r in rows) for s in ('proved','refuted','unknown')},'n':len(rows),'mean_firings':S.mean(len(r['steps']) for r in rows),'mean_decisions':S.mean(len(r['decisions']) for r in rows),'mean_work_proxy':S.mean(r['work_proxy'] for r in rows),'mean_utility':S.mean(r['utility'] for r in rows),'mean_latency_ms':S.mean(r['latency_ns'] for r in rows)/1e6,'p95_latency_ms':sorted(r['latency_ns'] for r in rows)[math.ceil(.95*len(rows))-1]/1e6,'explicit_stops':sum(bool(r['decisions']) and r['decisions'][-1]['action']=='stop' for r in rows)}
def dump(name,obj): (OUT/name).write_text(json.dumps(obj,separators=(',',':')))
def main():
    ds=dataset();dump('dataset.json',ds);tops={s:[c.topology(t) for t in a] for s,a in ds.items()};qs={};logs={};traces=[];results=[]
    for seed in SEEDS:
        q,l=fit(ds['train'],tops['train'],seed);qs[str(seed)]=packq(q);logs[str(seed)]=l
        for split in ('validation',*SPLITS):
            groups={m:[] for m in METHODS}
            for j,t in enumerate(ds[split]):
                order=list(METHODS);random.Random(seed*100000+j).shuffle(order)
                for m in order:
                    tick=time.perf_counter_ns();top=c.topology(t);r=run(t,top,m,q);lat=time.perf_counter_ns()-tick
                    assert c.verify(t,r,r['limit']); row={'seed':seed,'split':split,'index':j,'method':m,'digest':c.digest(t),'latency_ns':lat,**r};groups[m].append(row);traces.append(row)
            for m,rows in groups.items():results.append({'seed':seed,'split':split,'method':m,**summarize(rows)})
        print('seed',seed,'complete',flush=True)
    for name,obj in [('q.json',qs),('training.json',logs),('traces.json',traces),('results.json',results)]:dump(name,obj)
if __name__=='__main__':main()
