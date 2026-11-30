import json,random,hashlib,heapq,time,collections
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
P=Path('run'); CFG=json.loads(Path('protocol.json').read_text()); D=CFG['depths']
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def adjacency(t):
 a=[[] for _ in range(t['n'])]
 for u,v in t['edges']:a[u].append(v);a[v].append(u)
 return [sorted(x) for x in a]
def bfs(a,g):
 d=[-1]*len(a);d[g]=0;q=collections.deque([g])
 while q:
  u=q.popleft()
  for v in a[u]:
   if d[v]<0:d[v]=d[u]+1;q.append(v)
 return d

def generate(seed,count,n,family,seen):
 r=random.Random(seed);out=[]
 while len(out)<count:
  e=set()
  def add(u,v):
   if u!=v:e.add(tuple(sorted((u,v))))
  if family=='random':
   for i in range(1,n):add(i,r.randrange(i))
   while len(e)<int(1.65*n):add(*r.sample(range(n),2))
  else:
   size=8;groups=[list(range(i,min(i+size,n))) for i in range(0,n,size)]
   for group in groups:
    for i in range(1,len(group)):add(group[i],group[r.randrange(i)])
    for _ in range(len(group)):add(*r.sample(group,2))
   for x,y in zip(groups,groups[1:]):add(r.choice(x),r.choice(y))
   if family=='modular':
    for _ in range(len(groups)//3):
     x,y=r.sample(groups,2);add(r.choice(x),r.choice(y))
  perm=r.sample(range(n),n);edges=sorted(tuple(sorted((perm[u],perm[v]))) for u,v in e);key=digest([n,edges]);s,g=r.sample(range(n),2);t={'n':n,'edges':edges,'start':s,'goal':g,'family':family,'graph':key};d=bfs(adjacency(t),g)
  if d[s]<3 or key in seen:continue
  seen.add(key);out.append(dict(t,id=digest(t),optimal=d[s]))
 return out
class Bank:
 def __init__(self,ts):
  self.ts=ts;n=ts[0]['n'];a=torch.zeros(len(ts),n,n);x=torch.zeros(len(ts),n,2);ds=[]
  for i,t in enumerate(ts):
   for u,v in t['edges']:a[i,u,v]=a[i,v,u]=1
   x[i,t['goal'],0]=1;x[i,:,1]=a[i].sum(-1)/8;ds.append(bfs(adjacency(t),t['goal']))
  self.a=a;self.x=x;self.d=torch.tensor(ds,dtype=torch.float32)
class Net(nn.Module):
 def __init__(self):
  super().__init__();self.inp=nn.Linear(2,24);self.msg=nn.Linear(50,24);self.norm=nn.LayerNorm(24);self.out=nn.Linear(24,1)
 def forward(self,x,a,depths):
  h=F.gelu(self.inp(x));den=a.sum(-1,keepdim=True).clamp_min(1);out={}
  for k in range(1,max(depths)+1):
   h=self.norm(h+F.gelu(self.msg(torch.cat([h,torch.bmm(a,h)/den,x],-1))))
   if k in depths:out[k]=(F.softplus(self.out(h).squeeze(-1))*4,h)
  return out

def train(seed,b):
 torch.manual_seed(seed);m=Net();o=torch.optim.AdamW(m.parameters(),lr=.002);r=torch.Generator().manual_seed(seed+1);losses=[]
 for step in range(CFG['updates']):
  idx=torch.randint(len(b.ts),(CFG['batch'],),generator=r);a,x,d=b.a[idx],b.x[idx],b.d[idx];dep=D[step%3];pred,_=m(x,a,[dep])[dep];logits=-pred[:,None,:].expand_as(a);logits=logits.masked_fill(a==0,-1e6);opt=(a>0)&(d[:,None,:]==d[:,:,None]-1);valid=d>0;y=opt.float()/opt.sum(-1,keepdim=True).clamp_min(1);loss=F.smooth_l1_loss(pred,d)+.7*(-(y*logits.log_softmax(-1)).sum(-1)[valid]).mean();o.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step();losses.append(float(loss.detach()))
 return m,losses

def greedy(t,a,p):
 u=t['start'];path=[u]
 while u!=t['goal']:
  u=min(a[u],key=lambda v:(p[v],v));path.append(u)
  if u in path[:-1]:break
 return path

def features(t,a,p,prev,dep):
 s=t['start'];g=t['goal'];vals=sorted(p[v] for v in a[s]);return [dep/16,p[s]/10,p[g]/10,float(np.mean(p))/10,float(np.std(p))/10,(vals[1]-vals[0]) if len(vals)>1 else 0,float(np.mean(np.abs(np.asarray(p)-np.asarray(prev))))/10 if prev is not None else 0, len(a[s])/8]
@torch.no_grad()
def predict(m,ts):
 b=Bank(ts);out={k:[] for k in D};start=time.perf_counter()
 for i in range(0,len(ts),16):
  v=m(b.x[i:i+16],b.a[i:i+16],D)
  for k in D:out[k].extend(v[k][0].numpy().tolist())
 return out,time.perf_counter()-start

def fit_halt(m,ts):
 pred,_=predict(m,ts);X=[];Y=[]
 for i,t in enumerate(ts):
  a=adjacency(t);prev=None
  for dep in D[:-1]:
   p=pred[dep][i];X.append(features(t,a,p,prev,dep));Y.append(greedy(t,a,p)[-1]==t['goal']);prev=p
 torch.manual_seed(123);h=nn.Linear(8,1);o=torch.optim.Adam(h.parameters(),lr=.03);x=torch.tensor(X,dtype=torch.float32);y=torch.tensor(Y,dtype=torch.float32)
 for _ in range(160):
  loss=F.binary_cross_entropy_with_logits(h(x).squeeze(-1),y);o.zero_grad();loss.backward();o.step()
 return h,len(Y)
@torch.no_grad()
def choose(t,a,ps,h,threshold):
 prev=None
 for k in D[:-1]:
  p=ps[k];score=float(h(torch.tensor(features(t,a,p,prev,k),dtype=torch.float32)).sigmoid());prev=p
  if score>=threshold:return k
 return D[-1]

def certified(t,a,p):
 # Scale by maximum edge difference, anchor goal to zero. Triangle inequality gives consistency.
 L=max(1.,max(abs(p[u]-p[v]) for u,v in t['edges']));g=t['goal'];return [max(0.,(x-p[g])/L) for x in p]
def astar(t,a,h,budget):
 s,g=t['start'],t['goal'];q=[(h[s],h[s],s,0)];best={s:0};parent={};expanded=[]
 while q and len(expanded)<budget:
  _,_,u,c=heapq.heappop(q)
  if c!=best[u]:continue
  expanded.append(u)
  if u==g:
   path=[g]
   while path[-1]!=s:path.append(parent[path[-1]])
   return path[::-1],expanded
  for v in a[u]:
   if c+1<best.get(v,10**9):best[v]=c+1;parent[v]=u;heapq.heappush(q,(c+1+h[v],h[v],v,c+1))
 return [],expanded

def row(t,arm,seed,split,path,depth=0,expanded=None,prep=0):
 return dict(id=t['id'],arm=arm,seed=seed,split=split,path=path,success=bool(path and path[-1]==t['goal']),depth=depth,node_rounds=t['n']*depth,expanded=expanded or [],prep=prep)

def main():
 torch.set_num_threads(2);torch.use_deterministic_algorithms(True);seen=set();spec=[('train_random',1601,80,32,'random'),('train_modular',1602,80,32,'modular'),('val_random',1603,40,32,'random'),('val_modular',1604,40,32,'modular'),('random32',1605,80,32,'random'),('random64',1606,80,64,'random'),('modular64',1607,80,64,'modular'),('chain96',1608,80,96,'chain')];tasks={k:generate(s,c,n,f,seen) for k,s,c,n,f in spec};dump(P/'tasks.json',tasks);train=tasks['train_random']+tasks['train_modular'];b=Bank(train);rows=[];gates={};logs={};timing=[];checks=0
 for seed in CFG['seeds']:
  m,loss=train_model(seed,b);torch.save(m.state_dict(),P/f'{seed}_net.pt');halt,n=fit_halt(m,train);torch.save(halt.state_dict(),P/f'{seed}_halt.pt');logs[str(seed)]={'loss':loss,'halting_examples':n};preds={}
  for split,ts in tasks.items():
   if not split.startswith('train'):
    p,secs=predict(m,ts);preds[split]=p;timing.append(dict(seed=seed,split=split,batched_all_depth_seconds=secs))
  vals=[]
  for th in [.3,.5,.7,.9,1.1]:
   rr=[];base=[]
   for split in ('val_random','val_modular'):
    for i,t in enumerate(tasks[split]):
     a=adjacency(t);ps={d:preds[split][d][i] for d in D};k=choose(t,a,ps,halt,th);rr.append((greedy(t,a,ps[k])[-1]==t['goal'],k));base.append(greedy(t,a,ps[16])[-1]==t['goal'])
   vals.append(dict(threshold=th,success=float(np.mean([x[0] for x in rr])),depth=float(np.mean([x[1] for x in rr])),baseline=float(np.mean(base))))
  selected=min([v for v in vals if v['success']>=v['baseline']-.02],key=lambda v:(v['depth'],-v['success']));gates[str(seed)]={'candidates':vals,'selected':selected}
  for split,pred in preds.items():
   for i,t in enumerate(tasks[split]):
    a=adjacency(t);ps={d:pred[d][i] for d in D};k=choose(t,a,ps,halt,selected['threshold']);
    for dep in D:rows.append(row(t,f'fixed{dep}',seed,split,greedy(t,a,ps[dep]),dep))
    rows.append(row(t,'adaptive',seed,split,greedy(t,a,ps[k]),k));h=certified(t,a,ps[16]);d=bfs(a,t['goal']);assert all(-1e-9<=x<=y+1e-9 for x,y in zip(h,d));assert all(abs(h[u]-h[v])<=1+1e-9 for u,v in t['edges']);checks+=1
    landmark=bfs(a,0);lh=[abs(x-landmark[t['goal']]) for x in landmark]
    for arm,heur,dep,prep,budget in [('zero',[0]*t['n'],0,0,32),('landmark',lh,0,t['n'],32),('certified',h,16,0,32),('combined',[max(x,y) for x,y in zip(h,lh)],16,t['n'],32),('exact',[0]*t['n'],0,0,t['n'])]:
     path,exp=astar(t,a,heur,budget);rows.append(row(t,arm,seed,split,path,dep,exp,prep))
  print(seed,selected,flush=True)
 with (P/'traces.jsonl').open('w') as f:
  for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
 summary={}
 for arm in sorted(set(r['arm'] for r in rows)):
  summary[arm]={}
  for split in preds:
   q=[r for r in rows if r['arm']==arm and r['split']==split];summary[arm][split]={k:float(np.mean([fn(r) for r in q])) for k,fn in [('success',lambda r:r['success']),('depth',lambda r:r['depth']),('node_rounds',lambda r:r['node_rounds']),('expansions',lambda r:len(r['expanded'])),('landmark_preprocessing_nodes',lambda r:r['prep'])]}
 dump(P/'results.json',dict(summary=summary,gates=gates,training=logs,timing=timing,certified_graph_checks=checks,parameters=sum(p.numel() for p in m.parameters()),torch=torch.__version__,numpy=np.__version__));print('rows',len(rows),flush=True)
train_model=train
if __name__=='__main__':main()
