import argparse, collections, hashlib, itertools, json, random, time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
A=((0,-1),(1,0),(0,1),(-1,0)); SEEDS=(11,22,33); ARMS={'baseline':(0,0),'ph':(.2,0),'metric':(0,.2),'combined':(.2,.2)}; STEPS=100; BATCH=8; K=8

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def adj(n,b,p):
 x,y=p%n,p//n
 return [((y+dy)*n+x+dx) if 0<=x+dx<n and 0<=y+dy<n and (y+dy)*n+x+dx not in b else p for dx,dy in A]
def distances(n,b,g):
 d={g:0};q=collections.deque([g])
 while q:
  p=q.popleft()
  for z in adj(n,b,p):
   if z not in d:d[z]=d[p]+1;q.append(z)
 return d

def generate(seed,count,n,wall,seen):
 rng=random.Random(seed);out=[]
 while len(out)<count:
  total=round(n*n*10/49);b=set();cut=None
  if wall:
   cut=rng.randrange(2,n-2);gap=rng.randrange(n);b={y*n+cut for y in range(n) if y!=gap}
  b.update(rng.sample(sorted(set(range(n*n))-b),total-len(b)))
  free=sorted(set(range(n*n))-b);s,g=rng.sample(free,2)
  if wall and not min(s%n,g%n)<cut<max(s%n,g%n):continue
  d=distances(n,b,g)
  if not 4<=d.get(s,0)<=n*n:continue
  key=digest([n,sorted(b)])
  if key in seen:continue
  seen.add(key);t={'n':n,'blocked':sorted(b),'start':s,'goal':g,'optimal':d[s]};out.append(dict(t,id=digest(t),mask=key))
 return out

def old_masks(root):
 seen=set()
 def walk(x):
  if isinstance(x,dict):
   if 'blocked' in x and isinstance(x['blocked'],list) and all(isinstance(p,list) and len(p)==2 and all(type(z)==int and 0<=z<7 for z in p) for p in x['blocked']):seen.add(digest([7,sorted(p[0]+7*p[1] for p in x['blocked'])]))
   for v in x.values():walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
 for p in root.glob('tga_rl_omega*/run/tasks.json'):
  if p.parent.parent.name!='tga_rl_omega_v14':walk(json.loads(p.read_text()))
 for p in root.glob('tga_rl_omega_pilot/**/tasks.json'):walk(json.loads(p.read_text()))
 return seen

# Rips persistence through triangles. Pairing indices selected on detached distances.
# Return positive intervals as (birth edge or None, death edge).
def pairs(d):
 n=len(d);simp=[(0.,0,(i,),None) for i in range(n)]
 for k in (2,3):
  for s in itertools.combinations(range(n),k):
   e=max(itertools.combinations(s,2),key=lambda e:(d[e],e));simp.append((float(d[e]),k-1,s,e))
 simp.sort(key=lambda v:(v[0],v[1],v[2]));ids={s:i for i,(_,_,s,_) in enumerate(simp)};piv={};out=[[],[]]
 for i,(death,dim,s,e) in enumerate(simp):
  col=0
  if dim:
   for face in itertools.combinations(s,dim):col^=1<<ids[face]
  while col and col.bit_length()-1 in piv:col^=piv[col.bit_length()-1]
  if col:
   low=col.bit_length()-1;piv[low]=col;birth,bd,_,be=simp[low]
   if bd<2 and death>birth+1e-8:out[bd].append((be,e))
 return out

def signature(d):
 # sorted, zero-padded lifetime vectors; H1 may have up to K choose 2 bars
 out=[]
 for k,ps in enumerate(pairs(d.detach().cpu().numpy())):
  v=[d[e]-(d[be] if be is not None else 0.) for be,e in ps];a=torch.stack(v).sort(descending=True).values if v else d.flatten()[:0];out.append(F.pad(a,(0,(K-1 if k==0 else K*(K-1)//2)-len(a))))
 return torch.cat(out)

class Bank:
 def __init__(self,ts,topo=False):
  self.ts=ts;x=[];nnn=[];dd=[];samples=[];metrics=[];sig=[]
  for t in ts:
   n=t['n'];b=set(t['blocked']);g=t['goal'];d=distances(n,b,g);x.append([[float(i not in b),float(i==g),(i%n-g%n)/6,(i//n-g//n)/6] for i in range(n*n)]);nnn.append([adj(n,b,i) if i not in b else [i]*4 for i in range(n*n)]);dd.append([d.get(i,999) for i in range(n*n)])
   if topo:
    rng=random.Random(int(t['id'][:12],16));p=rng.sample(sorted(d),K) if len(d)>=K else sorted(d)+[g]*(K-len(d));samples.append(p);m=torch.tensor([[distances(n,b,i)[j]/6 for j in p] for i in p]);metrics.append(m);sig.append(signature(m))
  self.x=torch.tensor(x);self.n=torch.tensor(nnn);self.d=torch.tensor(dd);self.legal=self.n!=torch.arange(self.n.shape[1])[None,:,None];self.opt=(self.d.gather(1,self.n.flatten(1)).reshape_as(self.n)==self.d[:,:,None]-1)&self.legal;self.valid=(self.d<999)&(self.d>0)
  if topo:self.sample=torch.tensor(samples);self.metric=torch.stack(metrics);self.sig=torch.stack(sig)
class Net(nn.Module):
 def __init__(self):
  super().__init__();w=24;self.inp=nn.Linear(4,w);self.msg=nn.Linear(w*5+4,w);self.norm=nn.LayerNorm(w);self.act=nn.Linear(w,4);self.dist=nn.Linear(w,1)
 def forward(self,x,n):
  b,v,_=x.shape;h=F.gelu(self.inp(x));mask=(n!=torch.arange(v)[None,:,None]).unsqueeze(-1);bi=torch.arange(b)[:,None,None]
  for _ in range(6):h=self.norm(h+F.gelu(self.msg(torch.cat((h,(h[bi,n]*mask).flatten(2),x),-1))))
  return self.act(h),F.softplus(self.dist(h).squeeze(-1)),h

def train(bank,seed,arm):
 torch.manual_seed(seed);m=Net();gen=torch.Generator().manual_seed(seed+100);o=torch.optim.AdamW(m.parameters(),lr=.002);wp,wm=ARMS[arm];curve=[];start=time.perf_counter()
 for step in range(STEPS):
  ids=torch.randint(len(bank.ts),(BATCH,),generator=gen);l,d,h=m(bank.x[ids],bank.n[ids]);v=bank.valid[ids];y=bank.opt[ids][v].float();y/=y.sum(-1,keepdim=True);ce=-(y*l[v].log_softmax(-1)).sum(-1).mean();valid=bank.d[ids]<999;base=ce+.5*F.smooth_l1_loss(d[valid],bank.d[ids][valid].float()/10);p=met=torch.tensor(0.)
  if wp or wm:
   z=h[torch.arange(BATCH)[:,None],bank.sample[ids]]/24**.5;dm=torch.cdist(z,z)
   if wp:p=F.mse_loss(torch.stack([signature(q) for q in dm]),bank.sig[ids])
   if wm:met=F.mse_loss(dm,bank.metric[ids])
  loss=base+wp*p+wm*met;o.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step()
  if step in (0,24,49,74,99):curve.append({'step':step+1,'base':float(base.detach()),'ph':float(p.detach()),'metric':float(met.detach())})
 return m,{'seconds':time.perf_counter()-start,'curve':curve}
@torch.no_grad()
def evaluate(m,b):
 logits=torch.cat([m(b.x[i:i+16],b.n[i:i+16])[0] for i in range(0,len(b.ts),16)]);choice=logits.masked_fill(~b.legal,-1e9).argmax(-1);acc=float(b.opt[b.valid].gather(1,choice[b.valid][:,None]).float().mean());rows=[]
 for i,t in enumerate(b.ts):
  p=t['start'];path=[p];acts=[]
  for _ in range(2*t['n']**2):
   if p==t['goal']:break
   a=int(choice[i,p]);p=int(b.n[i,p,a]);acts.append(a);path.append(p)
   if p in path[:-1]:break # deterministic policy would repeat forever
  rows.append({'id':t['id'],'path':path,'actions':acts,'success':p==t['goal']})
 return {'success':float(np.mean([r['success'] for r in rows])),'action_accuracy':acc,'mean_success_efficiency':float(np.mean([t['optimal']/len(r['actions']) for t,r in zip(b.ts,rows) if r['success']])) if any(r['success'] for r in rows) else None},rows

def main():
 torch.set_num_threads(2);torch.use_deterministic_algorithms(True);out=Path('run');out.mkdir(exist_ok=True);seen=set(json.loads((out/'excluded_masks.json').read_text())) if (out/'excluded_masks.json').exists() else old_masks(Path('/mnt/data'));dump(out/'excluded_masks.json',sorted(seen));splits={k:generate(seed,c,n,w,seen) for k,seed,c,n,w in [('train',1401,160,7,False),('validation',1402,40,7,False),('standard',1403,80,7,False),('barrier',1404,80,7,True),('large9',1405,80,9,True),('large11',1406,80,11,True)]};dump(out/'tasks.json',splits);banks={k:Bank(v,k=='train') for k,v in splits.items()};runs=[];training=[]
 with (out/'traces.jsonl').open('w') as f:
  for seed in SEEDS:
   for arm in ARMS:
    m,tr=train(banks['train'],seed,arm);torch.save(m.state_dict(),out/f'{seed}_{arm}.pt');training.append(dict(tr,seed=seed,arm=arm))
    for k in splits:
     if k=='train':continue
     met,rows=evaluate(m,banks[k]);runs.append(dict(met,seed=seed,arm=arm,split=k));f.writelines(json.dumps(dict(r,seed=seed,arm=arm,split=k),separators=(',',':'))+'\n' for r in rows)
    print(seed,arm,[(r['split'],round(r['success'],3)) for r in runs[-5:]],flush=True)
 summary={a:{k:{m:float(np.mean([r[m] for r in runs if r['arm']==a and r['split']==k])) for m in ('success','action_accuracy')} for k in splits if k!='train'} for a in ARMS};dump(out/'results.json',{'summary':summary,'runs':runs,'training':training,'seeds':SEEDS,'arms':ARMS,'steps':STEPS,'batch':BATCH,'parameters':sum(p.numel() for p in m.parameters()),'train_h1_nonzero':int((banks['train'].sig[:,K-1:]>0).any(1).sum()),'torch':torch.__version__,'numpy':np.__version__})
if __name__=='__main__':main()
