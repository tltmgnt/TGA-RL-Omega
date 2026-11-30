"""Two-resource precedence-constrained selection; integer dual upper bounds."""
import json, hashlib, time, heapq, random, math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
from sklearn.linear_model import LogisticRegression
ROOT=Path(__file__).parent; RUN=ROOT/'run'; P=json.loads((ROOT/'protocol.json').read_text()); SCALE=10000

def dump(name,x): (RUN/name).write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n')
def bits(m):
 while m:
  b=m&-m;yield b.bit_length()-1;m-=b

def fingerprint(t): return hashlib.sha256(json.dumps({k:t[k] for k in ('w','v','edges','cap')},sort_keys=True,separators=(',',':')).encode()).hexdigest()
def generate():
 r=random.Random(P['seed']);ts=[]
 for split,f,n,num in [('train','sparse',18,15),('train','layered',22,15),('val','sparse',26,6),('val','layered',28,6),('test','sparse',32,12),('test','layered',40,12),('test','correlated',48,12)]:
  for _ in range(num):
   w=[[r.randint(2,30) for i in range(n)] for k in range(2)];v=[r.randint(3,70) if f!='correlated' else sum(z[i] for z in w)+r.randint(0,8) for i in range(n)];e=[]
   for j in range(1,n):
    c=[i for i in range(j) if f!='layered' or i//5==j//5-1]
    if c and r.random() < (.8 if f=='layered' else .48):e.extend([i,j] for i in r.sample(c,min(len(c),r.choice([1,1,2,3]))))
   t=dict(split=split,family=f,n=n,w=w,v=v,edges=e,cap=[int(sum(z)*r.uniform(.27,.43)) for z in w]);t['id']=fingerprint(t);ts.append(t)
 assert len({t['id'] for t in ts})==len(ts);return ts

class Task:
 def __init__(self,t):
  self.t=t;self.n=n=t['n'];self.w=t['w'];self.v=t['v'];self.cap=t['cap'];self.full=(1<<n)-1
  self.pre=[1<<i for i in range(n)];self.post=self.pre.copy()
  for i,j in sorted(t['edges'],key=lambda x:x[1]):self.pre[j]|=self.pre[i]
  for i,j in sorted(t['edges'],key=lambda x:-x[1]):self.post[i]|=self.post[j]
  self.A=np.zeros((2+len(t['edges']),n),dtype=np.int64);self.A[:2]=self.w
  for k,(i,j) in enumerate(t['edges'],2):self.A[k,j]=1;self.A[k,i]=-1
  self.b=np.array(self.cap+[0]*len(t['edges']),dtype=np.int64);self.c=np.array(self.v,dtype=np.int64)
  self.ratios=[sorted(range(n),key=lambda i:(-self.v[i]/z[i],i)) for z in self.w]
  self.order=sorted(range(n),key=lambda i:(-self.v[i]/sum(self.w[k][i]/self.cap[k] for k in range(2)),i))
  self.closure=sorted(range(n),key=lambda i:(-self.total(self.pre[i])[2]/sum(self.total(self.pre[i])[k]/self.cap[k] for k in range(2)),i))
  self.impact=sorted(range(n),key=lambda i:(-self.pre[i].bit_count()-self.post[i].bit_count(),self.order.index(i)))
  self.X=np.array([[self.v[i]/80,self.w[0][i]/30,self.w[1][i]/30,self.v[i]/sum(self.w[k][i]/self.cap[k] for k in range(2))/1000,self.pre[i].bit_count()/n,self.post[i].bit_count()/n,*[self.total(self.pre[i])[k]/self.cap[k] for k in range(2)],self.total(self.pre[i])[2]/sum(self.v)] for i in range(n)])
 def total(self,m):return tuple(sum(z[i] for i in bits(m)) for z in [*self.w,self.v])
 def feasible(self,m):return 0<=m<=self.full and all(self.total(m)[k]<=self.cap[k] for k in range(2)) and all(not(m>>j&1) or m>>i&1 for i,j in self.t['edges'])
 def greedy(self,order):
  m=0
  for i in order:
   cand=m|self.pre[i]
   if self.feasible(cand):m=cand
  return m
 def reference(self,limit=None):
  opts={'mip_rel_gap':0.0}
  if limit is not None:opts['time_limit']=limit
  r=milp(-self.c.astype(float),integrality=np.ones(self.n),bounds=Bounds(0,1),constraints=LinearConstraint(self.A,-np.inf,self.b),options=opts)
  m=sum(1<<i for i,x in enumerate(r.x) if x>.5) if r.x is not None else 0
  assert self.feasible(m);v=self.total(m)[2]
  if limit is None:assert r.success and r.mip_gap<1e-8 and abs(r.fun+v)<1e-6 and abs(r.mip_dual_bound-r.fun)<1e-6
  return dict(mask=m,value=v,status=int(r.status),solver_dual=float(-r.mip_dual_bound) if getattr(r,'mip_dual_bound',None) is not None and np.isfinite(r.mip_dual_bound) else None)
 def cheap(self,inc,exc):
  w0,w1,v=self.total(inc);und=self.full&~(inc|exc);bounds=[]
  for k,order in enumerate(self.ratios):
   rem=self.cap[k]-[w0,w1][k];u=v
   for i in order:
    if not und>>i&1:continue
    w=self.w[k][i]
    if w<=rem:rem-=w;u+=self.v[i]
    else:u+=rem*self.v[i]//w;break
   bounds.append(u)
  return min(bounds)
 def dual_bound(self,inc,exc,y):
  # Any nonnegative integer multiplier y yields exact rational upper bound.
  assert len(y)==len(self.b) and all(type(z)==int and z>=0 for z in y)
  a=[SCALE*int(self.c[i])-sum(y[k]*int(self.A[k,i]) for k in range(len(y))) for i in range(self.n)]
  num=sum(y[k]*int(self.b[k]) for k in range(len(y)))+sum(a[i] for i in bits(inc))+sum(max(0,a[i]) for i in bits(self.full&~(inc|exc)))
  return num//SCALE
 def lp(self,inc,exc):
  bounds=[(1,1) if inc>>i&1 else (0,0) if exc>>i&1 else (0,1) for i in range(self.n)]
  r=linprog(-self.c.astype(float),A_ub=self.A,b_ub=self.b,bounds=bounds,method='highs')
  if not r.success:return self.cheap(inc,exc),None,None
  y=[max(0,round(-float(a)*SCALE)) for a in r.ineqlin.marginals];assert max(y,default=0)<10**8
  # integer arithmetic, vectorized within conservative int64 range
  yy=np.asarray(y,dtype=np.int64);a=SCALE*self.c-yy@self.A
  num=int(yy@self.b)+sum(int(a[i]) for i in bits(inc))+sum(max(0,int(a[i])) for i in bits(self.full&~(inc|exc)))
  return min(self.cheap(inc,exc),num//SCALE),r.x,y

def softmax(a):z=np.exp(a-a.max());return z/z.sum()
def solve(t,arm,budget,model=None,theta=None,rng=None,deadline=None):
 best=max((t.greedy(o) for o in (t.order,t.closure,t.impact)),key=lambda m:t.total(m)[2]);bv=t.total(best)[2];root=bv
 scores=t.X@np.array(model['coef'])+model['bias'] if model else np.zeros(t.n)
 learned=sorted(range(t.n),key=lambda i:(abs(scores[i]),i))
 heap=[];serial=0;pops=0;hist=[];cert=[];lp_calls=0;actions=[0]*3
 def push(inc,exc):
  nonlocal serial,lp_calls
  b=t.cheap(inc,exc);x=None;y=None
  if b>bv and arm!='cheap_ratio' and (deadline is None or time.perf_counter()<deadline):
   b,x,y=t.lp(inc,exc);lp_calls+=1
  if arm!='cheap_ratio' and (x is not None or y is not None):cert.append([inc,exc,b,y,x.tolist()])
  if b>bv:serial+=1;heapq.heappush(heap,(-b,serial,inc,exc,x))
 push(0,0)
 while heap and pops<budget and -heap[0][0]>bv and (deadline is None or time.perf_counter()<deadline):
  neg,_,inc,exc,x=heapq.heappop(heap);pops+=1;und=t.full&~(inc|exc)
  if not und:continue
  fractional=sorted(bits(und),key=lambda i:(abs(float(x[i])-.5),t.order.index(i))) if x is not None else t.order
  if arm=='rl':
   feat=np.array([1,und.bit_count()/t.n,(-neg-bv)/max(1,-neg),min(len(heap)/20,1),pops/budget,t.n/48]);probs=softmax(theta@feat);a=int(rng.choice(3,p=probs)) if rng is not None else int(np.argmax(probs));hist.append((feat,probs,a))
  else:a={'cheap_ratio':1,'lp_fractional':0,'lp_ratio':1,'lp_learned':2}[arm]
  actions[a]+=1;i=next(j for j in [fractional,t.order,learned][a] if und>>j&1)
  for take in [True,False]:
   ni,ne=(inc|t.pre[i],exc) if take else (inc,exc|t.post[i])
   if ni&ne:continue
   totals=t.total(ni)
   if any(totals[k]>t.cap[k] for k in range(2)):continue
   if totals[2]>bv:best,bv=ni,totals[2]
   push(ni,ne)
 return dict(mask=best,value=bv,upper=max(bv,-heap[0][0] if heap else bv),pops=pops,lp_calls=lp_calls,actions=actions,root=root),hist,cert

def fit(train,seed):
 rng=np.random.default_rng(seed);sample=[train[i] for i in rng.choice(len(train),len(train),replace=True)];X=np.concatenate([t.X for t in sample]);y=np.array([t.t['ref']['mask']>>i&1 for t in sample for i in range(t.n)]);m=LogisticRegression(max_iter=300).fit(X,y);model=dict(coef=m.coef_[0].tolist(),bias=float(m.intercept_[0]));theta=np.zeros((3,6));logs=[];avg=0.
 for ep in range(P['rl_episodes_per_seed']):
  t=train[int(rng.integers(len(train)))];r,h,_=solve(t,'rl',P['rl_budget'],model,theta,rng);opt=t.t['ref']['value'];reward=r['value']/opt-.25*(r['upper']-r['value'])/opt-.03*r['pops']/P['rl_budget'];adv=reward-avg;avg=.9*avg+.1*reward;grad=np.zeros_like(theta)
  for f,p,a in h:
   d=-p.copy();d[a]+=1;grad+=d[:,None]*f
  theta+=.2*adv*grad/max(1,len(h));logs.append(dict(id=t.t['id'],episode=ep,reward=reward,**r))
 return model,theta,logs

def summarize(rows):
 out=[]
 for split in ['val','test']:
  for fam in ['all','sparse','layered','correlated']:
   for arm in sorted({r['arm'] for r in rows}):
    rs=[r for r in rows if r['split']==split and r['arm']==arm and (fam=='all' or r['family']==fam)]
    if not rs:continue
    mean=lambda a:float(np.mean(a));out.append(dict(split=split,family=fam,arm=arm,n=len(rs),regret=mean([(r['opt']-r['value'])/r['opt'] for r in rs]),cert_gap=mean([(r['upper']-r['value'])/max(1,r['upper']) for r in rs]),optimal=mean([r['value']==r['opt'] for r in rs]),certified=mean([r['value']==r['upper'] for r in rs]),pops=mean([r['pops'] for r in rs]),lp_calls=mean([r['lp_calls'] for r in rs]),median_ms=float(np.median([r['ms'] for r in rs]))))
 return out

def main():
 tasks=generate()
 for t in tasks:t['ref']=Task(t).reference()
 dump('tasks.json',tasks);train=[Task(t) for t in tasks if t['split']=='train'];models={};logs=[];rows=[]
 for seed in P['model_seeds']:
  model,theta,log=fit(train,seed);models[str(seed)]=dict(model=model,theta=theta.tolist());logs.extend(dict(seed=seed,**r) for r in log)
  # Classical methods deterministic, evaluated once. Learned methods across seeds.
  for t in tasks:
   if t['split']=='train':continue
   for arm in (['cheap_ratio','lp_ratio','lp_fractional'] if seed==11 else [])+['lp_learned','rl']:
    begin=time.perf_counter();obj=Task(t);r,_,cert=solve(obj,arm,P['node_budget'],model,theta);ms=(time.perf_counter()-begin)*1000
    rows.append(dict(id=t['id'],seed=seed,split=t['split'],family=t['family'],arm=arm,opt=t['ref']['value'],ms=ms,cert=cert,**r))
  dump('partial.json',dict(models=models,logs=logs,rows=rows));print('seed',seed,'complete',flush=True)
 dump('models.json',models);dump('training.json',logs);dump('traces.json',rows);summary=summarize(rows);dump('results.json',summary)
 gates=[]
 for f in ['sparse','layered']:
  b=next(r for r in summary if r['split']=='val' and r['family']==f and r['arm']=='lp_fractional');a=next(r for r in summary if r['split']=='val' and r['family']==f and r['arm']=='rl');gates.append(dict(family=f,regret=a['regret']<=b['regret'],cert_gap=a['cert_gap']<=b['cert_gap'],cert_rate=a['certified']>=b['certified'],latency=a['median_ms']<=b['median_ms'],strict=a['regret']<b['regret'] or a['certified']>b['certified']))
 dump('promotion.json',dict(gates=gates,accepted=all(all(g[k] for k in ['regret','cert_gap','cert_rate','latency']) for g in gates) and any(g['strict'] for g in gates)))
if __name__=='__main__':main()
