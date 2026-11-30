"""Cycle-aware definite-Horn proof search and contextual-bandit scheduling."""
import collections as C, hashlib, json, random, statistics
from pathlib import Path
import numpy as np
ROOT=Path(__file__).parent
SEEDS=(11,22,33); BUDGET=32
ARMS=('full_fifo','full_distance','cone_distance','scc_topological','scc_adaptive')

def digest(t):return hashlib.sha256(json.dumps(t,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def fingerprint(t):return digest({'n':t['n'],'facts':t['facts'],'rules':sorted(t['rules'])})
def reference(t):
    k=set(t['facts'])
    while True:
        new=k|{b for a,b in t['rules'] if set(a)<=k}
        if new==k:return k
        k=new

def make(rng,depth,positive,cyclic):
    n=2; facts=[0,1] if positive else [0]; rules=[]; prev=1
    for j in range(depth):
        a,b,c=n,n+1,n+2;n+=3
        rules.extend([([prev,0],a),([prev,0],b),([a,b],c)])
        if cyclic:rules.extend([([c],a),([c],b)])
        prev=c
    goal=prev; distract=list(range(n,n+depth*3+8));n+=len(distract)
    facts.extend(distract[:2]); blocked=distract[-1]
    for j,x in enumerate(distract[2:-1],2):rules.append(([rng.choice(distract[:j])],x))
    for x in rng.sample(distract[2:-1],depth):rules.append(([x,blocked],goal))
    if cyclic:rules.extend([([goal],blocked),([blocked],1)])
    tail=list(range(n,n+depth*2));n+=len(tail);facts.append(tail[0]);rules.extend(([a],b) for a,b in zip(tail,tail[1:]))
    p=list(range(n));rng.shuffle(p)
    rules=sorted({(tuple(sorted(p[x] for x in a)),p[b]) for a,b in rules});rng.shuffle(rules)
    t={'n':n,'facts':sorted(p[x] for x in facts),'rules':[[list(a),b] for a,b in rules],'goal':p[goal]}
    assert (t['goal'] in reference(t))==positive;return t

def random_task(rng,n,positive):
    while True:
        facts=sorted(rng.sample(range(n),max(2,n//9)));rules=set()
        for _ in range(n*2):
            b=rng.randrange(n);a=tuple(sorted(rng.sample([x for x in range(n) if x!=b],rng.choice([1,2,2,3]))));rules.add((a,b))
        rules=sorted(rules);rng.shuffle(rules);t={'n':n,'facts':facts,'rules':[[list(a),b] for a,b in rules]}
        k=reference(t);choices=sorted((k if positive else set(range(n))-k)-set(facts))
        if choices:t['goal']=rng.choice(choices);return t

def dataset():
    rng=random.Random(70711);ds={};seen=set()
    for split,count in [('train',240),('standard',100),('deep',100),('cyclic',100),('random_shift',100)]:
        out=[]
        for i in range(count):
            while True:
                family=(i//2)%3 if split=='train' else {'standard':0,'deep':0,'cyclic':1,'random_shift':2}[split]
                if family==2:t=random_task(rng,rng.choice([24,36,48] if split=='train' else [64,80]),i%2==0)
                else:t=make(rng,rng.choice([3,4,5,6,7] if split=='train' else [4,5] if split=='standard' else [8,9,10,11]),i%2==0,bool(family))
                f=fingerprint(t)
                if f not in seen:seen.add(f);out.append(t);break
        ds[split]=out
    return ds

def topology(t):
    n=t['n'];adj=[set() for _ in range(n)];rev=[set() for _ in range(n)]
    for a,b in t['rules']:
        for x in a:adj[x].add(b);rev[b].add(x)
    d={t['goal']:0};q=C.deque(d)
    while q:
        b=q.popleft()
        for x in sorted(rev[b]):
            if x not in d:d[x]=d[b]+1;q.append(x)
    seen=set();order=[]
    def dfs(v):
        seen.add(v)
        for w in sorted(adj[v]):
            if w not in seen:dfs(w)
        order.append(v)
    for v in range(n):
        if v not in seen:dfs(v)
    comp={};sizes=[]
    def assign(v,i):
        comp[v]=i;sizes[i]+=1
        for w in sorted(rev[v]):
            if w not in comp:assign(w,i)
    for v in reversed(order):
        if v not in comp:sizes.append(0);assign(v,len(sizes)-1)
    # Kosaraju discovers components in source-to-sink order.
    assert all(comp[v]<=comp[w] for v in range(n) for w in adj[v])
    return d,comp,sizes

def features(t,top):
    d,c,s=top;n=t['n'];f=set(t['facts']);cone=set(d)
    return np.array([1,n/100,len(t['rules'])/200,len(cone)/n,len(f)/n,len(f&cone)/len(cone),max(s)/n,sum(x>1 for x in s)/len(s),max(d.values())/20,s[c[t['goal']]]/n],dtype=float)

def search(t,method,budget,top=None):
    if top is None:top=topology(t)
    d,comp,sizes=top;cone=set(d);known=set(t['facts']);steps=[];switches=0;last=None
    scoped=method in ('cone_distance','scc_topological','scc_adaptive')
    ids=[i for i,(a,b) in enumerate(t['rules']) if not scoped or b in cone]
    pending={};users=C.defaultdict(list);ready=set()
    for i in ids:
        a,b=t['rules'][i];missing=set(a)-known;pending[i]=len(missing)
        for x in missing:users[x].append(i)
        if not missing and b not in known:ready.add(i)
    while ready and t['goal'] not in known and len(steps)<budget:
        if method=='full_fifo':i=min(ready)
        elif method in ('full_distance','cone_distance'):i=min(ready,key=lambda i:(d.get(t['rules'][i][1],t['n']+1),i))
        elif method=='scc_topological':i=min(ready,key=lambda i:(comp[t['rules'][i][1]],d[t['rules'][i][1]],i))
        elif method=='scc_adaptive':i=min(ready,key=lambda i:(t['rules'][i][1]!=t['goal'],comp[t['rules'][i][1]]!=last,d[t['rules'][i][1]],i))
        else:raise ValueError(method)
        a,b=t['rules'][i];assert set(a)<=known and b not in known
        co=comp[b];switches+=int(last is not None and co!=last);last=co
        steps.append(i);known.add(b)
        for j in users[b]:
            pending[j]-=1
            if pending[j]==0 and t['rules'][j][1] not in known:ready.add(j)
        ready={j for j in ready if t['rules'][j][1] not in known}
    if t['goal'] in known:status='proved';cert=steps
    elif not ready:status='refuted';cert=sorted(known|(set(range(t['n']))-cone) if scoped else known)
    else:status='unknown';cert=None
    return {'status':status,'certificate':cert,'steps':steps,'scc_switches':switches,'scope_rules':len(ids)}

def verify(t,r,budget):
    known=set(t['facts']);steps=r['steps']
    if len(steps)>budget:return False
    for i in steps:
        if type(i)!=int or not 0<=i<len(t['rules']):return False
        a,b=t['rules'][i]
        if b in known or not all(x in known for x in a):return False
        known.add(b)
    s,cert=r['status'],r['certificate']
    if s=='proved':return cert==steps and t['goal'] in known
    if s=='refuted':
        if not isinstance(cert,list) or any(type(x)!=int or not 0<=x<t['n'] for x in cert):return False
        k=set(cert);return known<=k and t['goal'] not in k and all(b in k or any(x not in k for x in a) for a,b in t['rules'])
    return s=='unknown' and cert is None and t['goal'] not in known

def fit_bandit(train,seed):
    rng=random.Random(seed);a=np.repeat(np.eye(10)[None,:,:],len(ARMS),axis=0);b=np.zeros((len(ARMS),10));log=[]
    order=list(range(len(train)));rng.shuffle(order)
    for j in order:
        t=train[j];top=topology(t);x=features(t,top);scores=[]
        for i in range(len(ARMS)):
            z=np.linalg.solve(a[i],x);scores.append(float(b[i]@z+.7*np.sqrt(x@z)))
        i=rng.randrange(len(ARMS)) if rng.random()<.15 else int(np.argmax(scores));r=search(t,ARMS[i],BUDGET,top);assert verify(t,r,BUDGET)
        reward=float(r['status']!='unknown')-.15*len(r['steps'])/BUDGET
        a[i]+=np.outer(x,x);b[i]+=reward*x;log.append({'task':j,'arm':ARMS[i],'reward':reward,'status':r['status'],'firings':len(r['steps'])})
    return np.stack([np.linalg.solve(aa,bb) for aa,bb in zip(a,b)]),log

def main():
    out=ROOT/'run';out.mkdir(exist_ok=True);ds=dataset();(out/'dataset.json').write_text(json.dumps(ds));results=[];traces=[];trainlogs={};weights={}
    tops={s:[topology(t) for t in a] for s,a in ds.items()}
    for seed in SEEDS:
        w,log=fit_bandit(ds['train'],seed);weights[str(seed)]=w.tolist();trainlogs[str(seed)]=log
        for split in ('standard','deep','cyclic','random_shift'):
            for budget in (32,64):
                for method in (*ARMS,'learned_scheduler','exhaustive'):
                    counts=C.Counter();works=[];switch=[];arms=C.Counter()
                    for j,t in enumerate(ds[split]):
                        top=tops[split][j];arm=ARMS[int(np.argmax(w@features(t,top)))] if method=='learned_scheduler' else 'full_fifo' if method=='exhaustive' else method
                        limit=t['n'] if method=='exhaustive' else budget;r=search(t,arm,limit,top);assert verify(t,r,limit);assert r['status']=='unknown' or (r['status']=='proved')==(t['goal'] in reference(t))
                        counts[r['status']]+=1;works.append(len(r['steps']));switch.append(r['scc_switches']);arms[arm]+=1
                        traces.append({'seed':seed,'split':split,'index':j,'method':method,'arm':arm,'budget':budget,'limit':limit,'digest':digest(t),**r})
                    results.append({'seed':seed,'split':split,'budget':budget,'method':method,**{s:counts[s] for s in ('proved','refuted','unknown')},'mean_firings':statistics.mean(works),'mean_scc_switches':statistics.mean(switch),'arms':dict(arms)})
        print('seed',seed,'complete',flush=True)
    (out/'weights.json').write_text(json.dumps(weights));(out/'training.json').write_text(json.dumps(trainlogs));(out/'results.json').write_text(json.dumps({'results':results,'primary_budget':BUDGET},indent=2));(out/'traces.json').write_text(json.dumps(traces));print('traces',len(traces),flush=True)
if __name__=='__main__':main()
