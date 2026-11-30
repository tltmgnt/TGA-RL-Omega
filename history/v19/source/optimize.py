"""Precedence-constrained 0/1 knapsack. Learned branch orders never prune."""
import json, math, random, heapq, time, hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from sklearn.linear_model import LogisticRegression
ROOT=Path(__file__).parent; RUN=ROOT/'run'; P=json.loads((ROOT/'protocol.json').read_text())
SEEDS=P['seeds']; ARMS=['ratio','closure','impact','neural','rl']
def dump(name,x): (RUN/name).write_text(json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n')
def bits(m):
 while m:
  b=m&-m; yield b.bit_length()-1; m-=b
def fingerprint(t): return hashlib.sha256(json.dumps({k:t[k] for k in ['w','v','edges','cap']},sort_keys=True).encode()).hexdigest()
def gen():
 rng=random.Random(1901); out=[]
 for split,family,n,count in [('train','sparse22',22,60),('train','layered24',24,40),('val','sparse28',28,15),('val','layered28',28,15),('test','sparse32',32,40),('test','layered40',40,40),('test','correlated44',44,40)]:
  for _ in range(count):
   w=[rng.randint(2,30) for i in range(n)]; v=[(x+rng.randint(1,8) if family.startswith('correlated') else rng.randint(3,70)) for x in w]; edges=[]
   for j in range(1,n):
    candidates=[i for i in range(j) if not family.startswith('layered') or i//5==j//5-1]
    if candidates and rng.random()<(.72 if family.startswith('layered') else .47):
     edges.extend((i,j) for i in rng.sample(candidates,min(len(candidates),rng.choices([1,2,3],[.70,.25,.05])[0])))
   t=dict(split=split,family=family,w=w,v=v,edges=edges,cap=int(sum(w)*rng.uniform(.25,.43))); t['id']=fingerprint(t); out.append(t)
 assert len({t['id'] for t in out})==len(out); return out
class Task:
 def __init__(self,t):
  self.t=t; self.w=t['w']; self.v=t['v']; self.n=len(self.w); self.cap=t['cap']; self.full=(1<<self.n)-1
  self.pre=[1<<i for i in range(self.n)]; self.post=self.pre.copy()
  for i,j in sorted(t['edges'],key=lambda x:x[1]): self.pre[j]|=self.pre[i]
  for i,j in sorted(t['edges'],reverse=True,key=lambda x:x[1]): self.post[i]|=self.post[j]
  self.ratio=sorted(range(self.n),key=lambda i:(-self.v[i]/self.w[i],i))
  self.cw=[sum(self.w[j] for j in bits(m)) for m in self.pre]; self.cv=[sum(self.v[j] for j in bits(m)) for m in self.pre]
  self.closure=sorted(range(self.n),key=lambda i:(-self.cv[i]/self.cw[i],i)); self.impact=sorted(range(self.n),key=lambda i:(-(self.pre[i].bit_count()+self.post[i].bit_count()),-self.v[i]/self.w[i],i))
  self.x=np.array([[self.w[i]/30,self.v[i]/70,self.v[i]/self.w[i]/20,self.cw[i]/self.cap,self.cv[i]/sum(self.v),self.pre[i].bit_count()/self.n,self.post[i].bit_count()/self.n,i/self.n,self.cap/sum(self.w)] for i in range(self.n)])
 def totals(self,m): return sum(self.w[i] for i in bits(m)),sum(self.v[i] for i in bits(m))
 def feasible(self,m): return 0<=m<=self.full and self.totals(m)[0]<=self.cap and all(not (m>>j&1) or m>>i&1 for i,j in self.t['edges'])
 def ref(self):
  a=np.zeros((len(self.t['edges'])+1,self.n)); a[0]=self.w
  for k,(i,j) in enumerate(self.t['edges'],1): a[k,j]=1;a[k,i]=-1
  r=milp(-np.array(self.v,dtype=float),integrality=np.ones(self.n),bounds=Bounds(0,1),constraints=LinearConstraint(a,-np.inf,[self.cap]+[0]*len(self.t['edges'])),options={'mip_rel_gap':0.0})
  assert r.success and r.mip_gap<1e-8
  m=sum(1<<i for i,x in enumerate(r.x) if x>.5); assert self.feasible(m) and abs(self.totals(m)[1]+r.fun)<1e-5 and abs(r.mip_dual_bound-r.fun)<1e-5
  return {'mask':m,'value':self.totals(m)[1],'dual':float(-r.mip_dual_bound)}
 def ub(self,inc,exc,w,v):
  rem=self.cap-w; b=v; undec=self.full&~(inc|exc)
  for i in self.ratio:
   if not undec>>i&1: continue
   if self.w[i]<=rem: rem-=self.w[i];b+=self.v[i]
   else: b+=rem*self.v[i]//self.w[i];break
  return b
 def greedy(self,order):
  m=0; w=0
  for i in order:
   add=self.pre[i]&~m; dw=sum(self.w[j] for j in bits(add))
   if w+dw<=self.cap: m|=add;w+=dw
  return m

def softmax(x):
 z=np.exp(x-x.max()); return z/z.sum()
def solve(task,arm,budget,model=None,theta=None,rng=None,learn=False):
 t=task; begin=time.perf_counter_ns(); orders=[t.ratio,t.closure,t.impact];
 if model is not None:
  p=1/(1+np.exp(-np.clip(t.x@np.array(model['coef'])+model['intercept'],-50,50)))
  orders.append(sorted(range(t.n),key=lambda i:(-p[i],i)))
 else: orders.append(t.ratio)
 best=max((t.greedy(o) for o in orders[:3]),key=lambda m:t.totals(m)[1]); bv=t.totals(best)[1]; root_value=bv
 heap=[(-t.ub(0,0,0,0),0,0,0,0,0)]; popped=0; serial=0; actions=[0]*4; hist=[]
 while heap and popped<budget and -heap[0][0]>bv:
  neg,_,inc,exc,w,v=heapq.heappop(heap); popped+=1; und=t.full&~(inc|exc)
  if not und: continue
  if arm=='rl':
   x=np.array([1,und.bit_count()/t.n,(t.cap-w)/t.cap,(-neg-bv)/max(1,-neg),min(len(heap)/32,1),popped/budget,t.n/44])
   probs=softmax(theta@x); a=int(rng.choice(4,p=probs)) if learn else int(np.argmax(probs)); hist.append((x,probs,a))
  else: a=['ratio','closure','impact','neural'].index(arm)
  actions[a]+=1; i=next(j for j in orders[a] if und>>j&1)
  for take in [True,False]:
   ni,ne,nw,nv=inc,exc,w,v
   if take:
    ni|=t.pre[i]
    if ni&exc: continue
    dw,dv=t.totals(ni&~inc); nw+=dw;nv+=dv
    if nw>t.cap: continue
   else:
    ne|=t.post[i]
    if ne&inc: continue
   if nv>bv: best,bv=ni,nv
   bound=t.ub(ni,ne,nw,nv)
   if bound>bv:
    serial+=1;heapq.heappush(heap,(-bound,serial,ni,ne,nw,nv))
 upper=max(bv,-heap[0][0] if heap else bv)
 return dict(mask=best,value=bv,upper=upper,pops=popped,root=root_value,actions=actions,latency_ms=(time.perf_counter_ns()-begin)/1e6),hist

def fit(tasks,seed):
 rng=np.random.default_rng(seed); chosen=rng.choice(len(tasks),len(tasks),replace=True); xx=[];yy=[]
 for idx in chosen:
  t=tasks[idx];xx.extend(t.x);yy.extend([t.t['ref']['mask']>>i&1 for i in range(t.n)])
 clf=LogisticRegression(max_iter=300,C=1).fit(xx,yy); model={'coef':clf.coef_[0].tolist(),'intercept':float(clf.intercept_[0])}
 theta=np.zeros((4,7)); avg=0.; logs=[]
 for ep in range(P['rl_episodes_per_seed']):
  t=tasks[int(rng.integers(len(tasks)))]; r,h=solve(t,'rl',P['rl_budget'],model,theta,rng,True); opt=t.t['ref']['value']; reward=r['value']/opt-.1*r['pops']/P['rl_budget']-.15*(r['upper']-r['value'])/opt
  adv=reward-avg; avg=.95*avg+.05*reward; grad=np.zeros_like(theta)
  for x,probs,a in h:
   delta=-probs.copy();delta[a]+=1;grad+=delta[:,None]*x[None,:]
  theta+=.15*adv*grad/max(1,len(h)); logs.append(dict(task=t.t['id'],episode=ep,reward=reward,value=r['value'],upper=r['upper'],pops=r['pops'],actions=r['actions']))
 return model,theta,logs

def summary(rows):
 groups={}
 for r in rows:
  for fam in [r['family'],'all']:
   key=(r['split'],fam,r['arm'],r['budget']);groups.setdefault(key,[]).append(r)
 out=[]
 for (s,f,a,b),rs in sorted(groups.items()):
  out.append(dict(split=s,family=f,arm=a,budget=b,n=len(rs),gap=float(np.mean([(r['opt']-r['value'])/r['opt'] for r in rs])),cert_gap=float(np.mean([(r['upper']-r['value'])/r['opt'] for r in rs])),optimal=float(np.mean([r['value']==r['opt'] for r in rs])),certified=float(np.mean([r['value']==r['upper'] for r in rs])),pops=float(np.mean([r['pops'] for r in rs])),latency_ms=float(np.mean([r['latency_ms'] for r in rs]))))
 return out

def main():
 ts=gen()
 for i,t in enumerate(ts): t['ref']=Task(t).ref()
 dump('tasks.json',ts); train=[Task(t) for t in ts if t['split']=='train']; evals=[t for t in ts if t['split']!='train']; rows=[]; models={}; logs=[]
 for seed in SEEDS:
  model,theta,log=fit(train,seed); models[str(seed)]={'model':model,'theta':theta.tolist()}; logs.extend(dict(seed=seed,**r) for r in log)
  for task in evals:
   t=Task(task)
   for budget in P['budgets']:
    for arm in ARMS:
     r,_=solve(t,arm,budget,model if arm in ['neural','rl'] else None,theta); rows.append(dict(seed=seed,id=task['id'],split=task['split'],family=task['family'],arm=arm,budget=budget,opt=task['ref']['value'],**r))
  print('completed seed',seed,flush=True)
 dump('models.json',models);dump('training.json',logs);dump('traces.json',rows);dump('results.json',summary(rows))
if __name__=='__main__': main()
