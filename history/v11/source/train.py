"""Shared ranker: demonstration training and policy gradient using one API."""
import random,statistics as S
from collections import defaultdict
import numpy as np
from unified import *
OUT=ROOT/'run'
def softmax(s):
    p=np.exp(s-np.max(s));return p/p.sum()
class Policy:
    def __init__(self,seed):
        self.rng=np.random.default_rng(seed);self.w=self.rng.normal(0,.15,(10,24));self.b=np.zeros(24);self.v=self.rng.normal(0,.15,24)
    def forward(self,x):
        x=np.asarray(x);h=np.tanh(x@self.w+self.b);return x,h,h@self.v
    def grad(self,cache,g):
        x,h,_=cache;z=g[:,None]*self.v*(1-h*h);return x.T@z,z.sum(0),h.T@g
    def update(self,gr,lr):
        norm=max(1.,np.sqrt(sum(np.sum(g*g) for g in gr)))
        for a,g in zip((self.w,self.b,self.v),gr):a-=lr*g/norm
    def save(self,p):np.savez(p,w=self.w,b=self.b,v=self.v)
def rollout(row,model=None,rng=None,stochastic=False):
    e=Env(row);gr=[];rewards=[]
    while not e.done:
        ids,x=e.candidates()
        if model is None:j=rng.randrange(len(ids))
        else:
            cache=model.forward(x);p=softmax(cache[-1]);j=int(model.rng.choice(len(ids),p=p)) if stochastic else int(np.argmax(p))
            if stochastic:
                g=p.copy();g[j]-=1;gr.append(model.grad(cache,g))
        rewards.append(e.step(ids[j]))
    r=e.result();verify(row,r);return r,gr,rewards
def bc(model,demos,seed):
    data=[x for d in demos for x in d['observations']];rng=random.Random(seed);loss=[]
    for ep in range(6):
        rng.shuffle(data);l=[]
        for item in data:
            c=model.forward(item['features']);p=softmax(c[-1]);y=item['target'];l.append(-np.log(p[y]));p[y]-=1;model.update(model.grad(c,p),.02)
        loss.append(float(S.mean(l)))
    return loss
def rl(model,rows,seed):
    rng=random.Random(seed);logs=[];domains={d:[r for r in rows if r['domain']==d] for d in ('grid','horn')}
    for ep in range(120):
        row=rng.choice(domains['grid' if ep%2==0 else 'horn']);r,gr,rewards=rollout(row,model,stochastic=True);g=0;tot=[np.zeros_like(x) for x in (model.w,model.b,model.v)]
        for step,rew in zip(reversed(gr),reversed(rewards)):
            g=rew+.97*g
            for a,b in zip(tot,step):a+=g*b/max(1,len(gr))
        model.update(tot,.015);logs.append(dict(task_id=row['task_id'],episode=ep,**r,return_sum=sum(rewards)))
    return logs
def metrics(traces):
    groups=defaultdict(list)
    for r in traces:groups[r['domain'],r['split'],r['method']].append(r)
    return [dict(domain=d,split=s,method=m,n=len(a),resolved=sum(r['status']!='unknown' for r in a),rate=sum(r['status']!='unknown' for r in a)/len(a),mean_actions=S.mean(len(r['actions']) for r in a)) for (d,s,m),a in sorted(groups.items())]
def main():
    rows=load();training=[r for r in rows if r['split']=='train'];ev=[r for r in rows if r['split']!='train'];demos=corpus(rows)
    (OUT/'corpus.jsonl').write_text(''.join(canonical(d)+'\n' for d in demos));(OUT/'catalog.json').write_text(json.dumps([{k:v for k,v in r.items() if k!='task'} for r in rows],indent=2))
    traces=[];logs=[];losses={}
    for seed in (11,22,33):
        model=Policy(seed);rng=random.Random(seed)
        def evaluate(method,model=None):
            for row in ev:
                r=teacher(row)[1] if method=='symbolic' else rollout(row,model,rng)[0]
                traces.append(dict(domain=row['domain'],split=row['split'],task_id=row['task_id'],seed=seed,method=method,**r))
        evaluate('random');evaluate('symbolic');losses[str(seed)]=bc(model,demos,seed);model.save(OUT/f'bc_{seed}.npz');evaluate('shared_bc',model)
        logs.extend(dict(seed=seed,**r) for r in rl(model,training,seed));model.save(OUT/f'bc_rl_{seed}.npz');evaluate('shared_bc_rl',model);print('seed',seed,'done',flush=True)
    (OUT/'traces.json').write_text(canonical(traces));(OUT/'rl_training.json').write_text(canonical(logs));(OUT/'results.json').write_text(json.dumps(dict(parameters=288,training_tasks=len(training),corpus_actions=sum(len(d['observations']) for d in demos),losses=losses,results=metrics(traces)),indent=2));print('evaluations',len(traces),'RL episodes',len(logs),flush=True)
if __name__=='__main__':main()
