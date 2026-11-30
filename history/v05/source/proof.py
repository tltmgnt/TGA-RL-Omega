"""Bounded propositional definite-Horn proof learning; no external dependencies except PyTorch."""
import hashlib,json,random,collections,math,copy,argparse
from pathlib import Path
import torch
from torch import nn

torch.set_num_threads(1)
ROOT=Path(__file__).parent

def closure(t):
    known=set(t['facts']); parent={}
    while True:
        changed=False
        for i,(a,b) in enumerate(t['rules']):
            if b not in known and set(a)<=known:
                known.add(b);parent[b]=i;changed=True
        if not changed:return known,parent

def make(rng,n,positive):
    while True:
        facts=sorted(rng.sample(range(n),max(2,n//8)))
        rules=set()
        for _ in range(n*3):
            b=rng.randrange(n); a=tuple(sorted(rng.sample([i for i in range(n) if i!=b],rng.choice([1,2,2,3]))));rules.add((a,b))
        rules=sorted(rules);rng.shuffle(rules)
        t={'n':n,'facts':facts,'rules':[[list(a),b] for a,b in rules]}
        k,_=closure(t); choices=sorted((k if positive else set(range(n))-k)-set(facts))
        if choices:
            t['goal']=rng.choice(choices);return t

def digest(t):return hashlib.sha256(json.dumps(t,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def fingerprint(t):return digest({'n':t['n'],'facts':t['facts'],'rules':sorted(t['rules'])})
def dataset():
    rng=random.Random(505);seen=set();out={}
    for split,n,count in [('train',20,180),('validation',20,60),('test',20,100),('shift',40,100)]:
        a=[]
        for i in range(count):
            while True:
                t=make(rng,n,i%2==0);f=fingerprint(t)
                if f not in seen:seen.add(f);a.append(t);break
        out[split]=a
    return out

def distances(t):
    # Relax conjunctions to arcs, purely structural (not a proof oracle).
    d=[t['n']+1]*t['n'];d[t['goal']]=0
    q=collections.deque([t['goal']]);rev=collections.defaultdict(set)
    for a,b in t['rules']:rev[b].update(a)
    while q:
        b=q.popleft()
        for a in sorted(rev[b]):
            if d[a]>d[b]+1:d[a]=d[b]+1;q.append(a)
    return d

def candidates(t,k):return [i for i,(a,b) in enumerate(t['rules']) if b not in k and all(x in k for x in a)]
def features(t,k,ids,d):
    return torch.tensor([[float(b==t['goal']),1/(1+d[b]),len(a)/3, sum(1/(1+d[x]) for x in a)/len(a),sum(b in aa for aa,_ in t['rules'])/len(t['rules']),len(k)/t['n']] for i in ids for a,b in [t['rules'][i]]],dtype=torch.float32)

def teacher(t):
    k,p=closure(t)
    if t['goal'] not in k:return []
    out=[];seen=set(t['facts'])
    def visit(b):
        if b in seen:return
        i=p[b];a,_=t['rules'][i]
        for x in a:visit(x)
        out.append(i);seen.add(b)
    visit(t['goal']);return out

class Policy(nn.Module):
    def __init__(self):super().__init__();self.net=nn.Sequential(nn.Linear(6,32),nn.Tanh(),nn.Linear(32,1))
    def forward(self,x):return self.net(x).squeeze(-1)

def supervised(model,train):
    examples=[]
    for t in train:
        k=set(t['facts']);d=distances(t)
        for a in teacher(t):
            ids=candidates(t,k);examples.append((features(t,k,ids,d),ids.index(a)));k.add(t['rules'][a][1])
    opt=torch.optim.Adam(model.parameters(),lr=.01)
    for epoch in range(12):
        random.Random(epoch).shuffle(examples)
        for start in range(0,len(examples),16):
            loss=torch.stack([nn.functional.cross_entropy(model(x)[None],torch.tensor([y])) for x,y in examples[start:start+16]]).mean();opt.zero_grad();loss.backward();opt.step()
    return len(examples)

def run(t,method,model=None,budget=8,sample=False):
    k=set(t['facts']);steps=[];logs=[];d=distances(t)
    for _ in range(budget):
        if t['goal'] in k:break
        ids=candidates(t,k)
        if not ids:break
        if method=='fixed':j=0
        elif method=='structural':j=min(range(len(ids)),key=lambda j:(d[t['rules'][ids[j]][1]],ids[j]))
        else:
            logits=model(features(t,k,ids,d));dist=torch.distributions.Categorical(logits=logits)
            if sample: a=dist.sample();logs.append(dist.log_prob(a));j=int(a)
            else:j=int(logits.argmax())
        i=ids[j];steps.append(i);k.add(t['rules'][i][1])
    if t['goal'] in k: status='proved';cert=steps
    elif not candidates(t,k):status='refuted';cert=sorted(k)
    else:status='unknown';cert=None
    return {'status':status,'certificate':cert,'steps':steps},logs

def verify(t,r):
    # Separate certificate checker; does not call closure, teacher, policy or search.
    s,c=r['status'],r['certificate'];truth=set(t['facts'])
    if s=='proved':
        if not isinstance(c,list):return False
        for idx in c:
            if type(idx)!=int or not 0<=idx<len(t['rules']):return False
            a,b=t['rules'][idx]
            if any(x not in truth for x in a):return False
            truth.add(b)
        return t['goal'] in truth
    if s=='refuted':
        if not isinstance(c,list) or any(type(x)!=int or not 0<=x<t['n'] for x in c):return False
        assignment=set(c)
        return truth<=assignment and t['goal'] not in assignment and all(b in assignment or any(x not in assignment for x in a) for a,b in t['rules'])
    return s=='unknown' and c is None

def reinforce(model,train,seed):
    opt=torch.optim.Adam(model.parameters(),lr=.001);rng=random.Random(seed);base=0;success=0
    for _ in range(240):
        t=rng.choice(train);r,logs=run(t,'neural',model,sample=True);reward=float(r['status']!='unknown' and verify(t,r));success+=int(reward)
        if logs:
            loss=-(reward-base)*torch.stack(logs).mean();opt.zero_grad();loss.backward();opt.step()
        base=.95*base+.05*reward
    return success

def lean(t,r,name):
    # Human-readable Lean 4 export, only for positive certificates. Not kernel checked here.
    lines=[f'theorem {name}', '    '+ ' '.join(f'(p{i} : Prop)' for i in range(t['n']))]
    lines+=['    '+f'(f{x} : p{x})' for x in t['facts']]
    lines+=['    '+f'(r{i} : '+ ' → '.join([f'p{x}' for x in a]+[f'p{b}'])+')' for i,(a,b) in enumerate(t['rules'])]
    lines+=[f'    : p{t["goal"]} := by'];known={x:f'f{x}' for x in t['facts']}
    for j,i in enumerate(r['certificate']):
        a,b=t['rules'][i];v=f'h{j}';lines.append(f'  have {v} : p{b} := r{i} '+ ' '.join(known[x] for x in a));known[b]=v
    lines.append('  exact '+known[t['goal']]);return '\n'.join(lines)+'\n'

def main():
    out=ROOT/'run';out.mkdir(exist_ok=True);ds=dataset();(out/'dataset.json').write_text(json.dumps(ds));results=[];traces=[];exports=[]
    for seed in [11,22,33]:
        torch.manual_seed(seed);model=Policy();untrained=copy.deepcopy(model);n=supervised(model,ds['train']);rl=copy.deepcopy(model);rs=reinforce(rl,ds['train'],seed)
        torch.save(model.state_dict(),out/f'pretrained_{seed}.pt');torch.save(rl.state_dict(),out/f'rl_{seed}.pt')
        # Select using validation only: no reduction in resolved positive or negative cases.
        def score(m):
            with torch.no_grad():
                rr=[run(t,'neural',m)[0] for t in ds['validation']];return [sum(r['status']==s for r in rr) for s in ['proved','refuted']]
        b,c=score(model),score(rl);promote=all(y>=x for x,y in zip(b,c)) and any(y>x for x,y in zip(b,c));gated=rl if promote else model
        print(seed,n,rs,b,c,promote,flush=True)
        for method,m in [('fixed',None),('structural',None),('untrained',untrained),('supervised',model),('rl',rl),('gated',gated),('exhaustive',None)]:
            for split in ['test','shift']:
                counts=collections.Counter();cost=0;positive=sum(t['goal'] in closure(t)[0] for t in ds[split]);negative=len(ds[split])-positive
                with torch.no_grad():
                    for i,t in enumerate(ds[split]):
                        r,_=run(t,'fixed' if method=='exhaustive' else method if m is None else 'neural',m,budget=t['n'] if method=='exhaustive' else 8)
                        assert verify(t,r);counts[r['status']]+=1;cost+=len(r['steps']);traces.append({'seed':seed,'method':method,'split':split,'index':i,'task_digest':digest(t),**r})
                        if seed==11 and method=='supervised' and split=='test' and r['status']=='proved' and len(exports)<5:exports.append(lean(t,r,f'example_{i}'))
                results.append({'seed':seed,'method':method,'split':split,'proved':counts['proved'],'refuted':counts['refuted'],'unknown':counts['unknown'],'positive':positive,'negative':negative,'mean_steps':cost/len(ds[split]),'validation_baseline':b,'validation_rl':c,'promoted':promote,'teacher_examples':n,'rl_training_resolved':rs})
    (out/'results.json').write_text(json.dumps(results,indent=2));(out/'traces.json').write_text(json.dumps(traces));(out/'examples.lean').write_text('\n'.join(exports));print('DONE',len(traces),flush=True)
if __name__=='__main__':main()
