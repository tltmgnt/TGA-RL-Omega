"""Hierarchical Horn proof search with supervised ranking and task-local lemma reuse."""
import collections as C, json, random, statistics
from pathlib import Path
import torch
from torch import nn
import prior_proof as old
ROOT=Path(__file__).parent; SEEDS=(11,22,33); BUDGET=32

def make(rng,depth,positive,cycles):
    rules=[]; n=2; facts=[0,1] if positive else [0]; prev=1
    for _ in range(depth):
        a,b,c=n,n+1,n+2;n+=3
        rules.extend([([prev,0],a),([prev,0],b),([a,b],c)])
        if cycles:rules.append(([c],a))
        prev=c
    goal=prev; distract=list(range(n,n+depth*3+6));n+=len(distract)
    facts.extend(distract[:2]); unavailable=distract[-1]
    for j,x in enumerate(distract[2:-1],2):rules.append(([rng.choice(distract[:j])],x))
    for x in rng.sample(distract[2:-1],depth):rules.append(([x,unavailable],goal))
    if cycles:rules.append(([goal],unavailable))
    perm=list(range(n));rng.shuffle(perm)
    rules=sorted({(tuple(sorted(perm[x] for x in a)),perm[b]) for a,b in rules});rng.shuffle(rules)
    return {'n':n,'facts':sorted(perm[x] for x in facts),'rules':[[list(a),b] for a,b in rules],'goal':perm[goal]}

def dataset():
    rng=random.Random(606);ds={};seen=set()
    for split,count,depths,cyc in [('train',160,[2,3,4,5],False),('standard',100,[4,5],False),('deep',100,[8,9,10],False),('cyclic',100,[6,7,8],True)]:
        arr=[]
        for i in range(count):
            while True:
                t=make(rng,rng.choice(depths),i%2==0,cyc);d=old.fingerprint(t)
                if d not in seen:seen.add(d);arr.append(t);break
        ds[split]=arr
    return ds

def features(t):
    f=set(t['facts']);inc=C.Counter(b for a,b in t['rules']);out=C.Counter(x for a,b in t['rules'] for x in a);d=old.distances(t)
    return torch.tensor([[len(a)/3,sum(x in f for x in a)/len(a),sum(inc[x]==0 and x not in f for x in a)/len(a),sum(inc[x] for x in a)/len(a)/10,sum(out[x] for x in a)/len(a)/10,1/(1+d[b]),float(b==t['goal'])] for a,b in t['rules']],dtype=torch.float32)
class Ranker(nn.Module):
    def __init__(self):super().__init__();self.net=nn.Sequential(nn.Linear(7,16),nn.Tanh(),nn.Linear(16,1))
    def forward(self,x):return self.net(x).squeeze(-1)
def train(ds,seed):
    torch.manual_seed(seed);m=Ranker();xs=[];ys=[]
    for t in ds:
        if t['goal'] not in old.closure(t)[0]:continue
        ids=set(old.teacher(t));xs.append(features(t));ys.extend(float(i in ids) for i in range(len(t['rules'])))
    x=torch.cat(xs);y=torch.tensor(ys);opt=torch.optim.Adam(m.parameters(),lr=.008);g=torch.Generator().manual_seed(seed)
    for _ in range(20):
        for idx in torch.randperm(len(y),generator=g).split(128):
            loss=nn.functional.binary_cross_entropy_with_logits(m(x[idx]),y[idx]);opt.zero_grad();loss.backward();opt.step()
    return m,len(y)
def search(t,method,budget,ranker=None,prior=None):
    facts=set(t['facts']);known=set(facts);proof=[];work=[];hits=0;cuts=0
    heads=C.defaultdict(list)
    for i,(a,b) in enumerate(t['rules']):heads[b].append(i)
    d=old.distances(t)
    with torch.no_grad():scores=ranker(features(t)).tolist() if ranker is not None else None
    def charge(i,kind):
        if len(work)>=budget:return False
        work.append([kind,i]);return True
    def certify(ids):
        for i in ids:
            a,b=t['rules'][i];assert set(a)<=known
            if b not in known:known.add(b);proof.append(i)
    memo=method!='tree'
    def back(goal,active,limit):
        nonlocal hits,cuts
        if goal in facts:return []
        if memo and goal in known:hits+=1;return []
        if goal in active:cuts+=1;return None
        ids=heads[goal]
        if scores is not None:ids=sorted(ids,key=lambda i:(-scores[i],i))
        elif method in ('hybrid_structural','memo_structural'):ids=sorted(ids,key=lambda i:(sum(x not in facts and not heads[x] for x in t['rules'][i][0]),sum(x not in facts for x in t['rules'][i][0]),i))
        for i in ids:
            if len(work)>=limit or not charge(i,'backward'):return None
            a,b=t['rules'][i];seq=[]
            for x in a:
                sub=back(x,active|{goal},limit)
                if sub is None:break
                seq+=sub
            else:
                seq.append(i)
                if memo:certify(seq)
                return seq
        return None
    if method in ('tree','memo','memo_structural','memo_neural','hybrid_structural','hybrid_neural'):
        seq=back(t['goal'],set(),budget if method in ('tree','memo','memo_structural','memo_neural') else budget//2)
        if seq is not None:certify(seq)
    if method in ('fixed','structural','prior_neural','exhaustive','hybrid_structural','hybrid_neural'):
        while t['goal'] not in known and len(work)<budget:
            ids=old.candidates(t,known)
            if not ids:break
            if method in ('fixed','exhaustive'):i=ids[0]
            elif method=='prior_neural':
                with torch.no_grad():i=ids[int(prior(old.features(t,known,ids,d)).argmax())]
            else:i=min(ids,key=lambda i:(d[t['rules'][i][1]],i))
            charge(i,'forward');certify([i])
    if t['goal'] in known:s='proved';cert=proof
    elif not old.candidates(t,known):s='refuted';cert=sorted(known)
    else:s='unknown';cert=None
    return {'status':s,'certificate':cert,'steps':proof,'work':work,'cache_hits':hits,'cycle_cuts':cuts}
def reference(t):
    k=set(t['facts'])
    while True:
        new=k|{b for a,b in t['rules'] if set(a)<=k}
        if new==k:return t['goal'] in k
        k=new
def verify(t,r,budget):
    if len(r['work'])>budget:return False
    if any(kind not in ('forward','backward') or type(i)!=int or not 0<=i<len(t['rules']) for kind,i in r['work']):return False
    if not old.verify(t,r):return False
    return r['status']=='unknown' or (r['status']=='proved')==reference(t)
METHODS=['fixed','structural','prior_neural','tree','memo','memo_structural','memo_neural','hybrid_structural','hybrid_neural','exhaustive']
def main():
    out=ROOT/'run';ds=dataset();(out/'dataset.json').write_text(json.dumps(ds));traces=[];results=[];training=[];exports=[]
    prev=ROOT/'prior_checkpoints'
    for seed in SEEDS:
        m,n=train(ds['train'],seed);torch.save(m.state_dict(),out/f'ranker_{seed}.pt');p=old.Policy();p.load_state_dict(torch.load(prev/f'pretrained_{seed}.pt',weights_only=True));torch.save(p.state_dict(),out/f'prior_{seed}.pt');training.append({'seed':seed,'labeled_rules':n})
        for split in ['standard','deep','cyclic']:
            for method in METHODS:
                c=C.Counter();works=[];hits=cuts=0
                for i,t in enumerate(ds[split]):
                    b=t['n'] if method=='exhaustive' else BUDGET
                    r=search(t,method,b,m if method in ('hybrid_neural','memo_neural') else None,p if method=='prior_neural' else None);assert verify(t,r,b)
                    c[r['status']]+=1;works.append(len(r['work']));hits+=r['cache_hits'];cuts+=r['cycle_cuts'];traces.append({'seed':seed,'split':split,'index':i,'method':method,'budget':b,'digest':old.digest(t),**r})
                    if seed==11 and method=='memo_neural' and split=='deep' and r['status']=='proved' and len(exports)<5:exports.append(old.lean(t,r,f'deep_{i}'))
                results.append(dict(seed=seed,split=split,method=method,proved=c['proved'],refuted=c['refuted'],unknown=c['unknown'],mean_rule_work=statistics.mean(works),cache_hits=hits,cycle_cuts=cuts))
        print('seed',seed,'done',flush=True)
    (out/'results.json').write_text(json.dumps({'budget':BUDGET,'training':training,'results':results},indent=2));(out/'traces.json').write_text(json.dumps(traces));(out/'examples.lean').write_text('\n'.join(exports))
    print('traces',len(traces),flush=True)
if __name__=='__main__':main()
