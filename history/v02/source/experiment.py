"""Causal sequence pretraining, actor-critic and retention on synthetic grids."""
import argparse,copy,json,statistics,hashlib
from pathlib import Path
import numpy as np
import torch
from torch import nn
import torch.nn.functional as F
import graph_env as e
A=178; H=50; G=.97

def pos(p):return p[0]+7*p[1]
def xy(p):return (int(p)%7,int(p)//7)
def prefix(t,p):
 b=set(map(tuple,t['blocked']));return [0]+[1+sum(1<<x for x in range(7) if (x,y) in b) for y in range(7)]+[129+pos(t['goal']),129+pos(p)]
def corpus(ts):
 rows=[]
 for t in ts:
  p,g,b,d=e.runtime(t)
  while p!=g:
   a=next(a for a in range(4) if d.get(e.move(p,a,b),999)==d[p]-1);q=e.move(p,a,b);rows.append(prefix(t,p)+[A+a,129+pos(q)]);p=q
 return torch.tensor(rows)
class Model(nn.Module):
 def __init__(self):
  super().__init__();self.emb=nn.Embedding(182,32);self.pe=nn.Embedding(12,32);self.block=nn.TransformerEncoderLayer(32,4,64,dropout=0,batch_first=True,norm_first=True);self.norm=nn.LayerNorm(32);self.lm=nn.Linear(32,182);self.value=nn.Linear(32,1)
 def forward(self,x):
  n=x.shape[1];h=self.emb(x)+self.pe(torch.arange(n));h=self.norm(self.block(h,src_mask=torch.ones(n,n,dtype=torch.bool).triu(1)));return self.lm(h),self.value(h[:,-1]).squeeze(-1)
 def policy(self,x):
  l,v=self(x);return l[:,-1,A:A+4],v

def loss(m,x):
 l,_=m(x[:,:-1]);ce=F.cross_entropy(l.flatten(0,1),x[:,1:].reshape(-1),reduction='none').view(len(x),-1);w=torch.tensor([.15]*9+[4.,1.]);return (ce*w).sum(1).mean()/w.sum()
@torch.no_grad()
def metrics(m,x):return {'action_accuracy':float((m.policy(x[:,:10])[0].argmax(1)==x[:,10]-A).float().mean()),'weighted_token_nll':float(loss(m,x))}
def pretrain(m,d,seed,steps):
 r=torch.Generator().manual_seed(seed+100);o=torch.optim.AdamW(m.parameters(),lr=.003);curve=[]
 for i in range(steps):
  z=loss(m,d[torch.randint(len(d),(64,),generator=r)]);o.zero_grad();z.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step()
  if i==0 or (i+1)%50==0 or i==steps-1:curve.append([i+1,float(z.detach())])
 return curve
class Bank:
 def __init__(self,ts):
  self.ts=ts;k=len(ts);self.tokens=np.zeros((k,49,10),dtype=np.int64);self.nxt=np.zeros((k,49,4),dtype=np.int64);self.dist=np.zeros((k,49),dtype=np.float32);self.start=np.zeros(k,dtype=np.int64);self.goal=self.start.copy()
  for i,t in enumerate(ts):
   s,g,b,d=e.runtime(t);self.start[i]=pos(s);self.goal[i]=pos(g)
   for j in range(49):
    p=xy(j);self.tokens[i,j]=prefix(t,p);self.dist[i,j]=d.get(p,49)
    for a in range(4):self.nxt[i,j,a]=pos(e.move(p,a,b))
 def obs(self,t,p):return torch.from_numpy(self.tokens[t,p])
def rl(m,ref,b,d,seed,updates,shape,retain):
 rng=np.random.default_rng(seed+200);gen=torch.Generator().manual_seed(seed+300);rg=torch.Generator().manual_seed(seed+400);o=torch.optim.AdamW(m.parameters(),lr=.0005);B=24;R=16;t=rng.integers(len(b.ts),size=B);p=b.start[t].copy();age=np.zeros(B,int);wins=episodes=0;curve=[]
 for u in range(updates):
  xs=[];aa=[];rs=[];ds=[];vs=[]
  with torch.no_grad():
   for _ in range(R):
    x=b.obs(t,p);l,v=m.policy(x);a=torch.multinomial(l.softmax(1),1,generator=gen).squeeze(1);q=b.nxt[t,p,a.numpy()];age+=1;win=q==b.goal[t];done=win|(age>=H);r=np.where(win,1.,np.where(q==p,-.1,-.02)).astype(np.float32)
    if shape:r+=.06*(b.dist[t,p]-G*np.where(done,0,b.dist[t,q]))
    xs.append(x);aa.append(a);rs.append(torch.from_numpy(r));ds.append(torch.from_numpy(done));vs.append(v);wins+=int(win.sum());episodes+=int(done.sum());p=q.copy();t[done]=rng.integers(len(b.ts),size=int(done.sum()));p[done]=b.start[t[done]];age[done]=0
   _,ret=m.policy(b.obs(t,p));returns=[]
   for r,done in reversed(list(zip(rs,ds))):ret=r+G*ret*(~done);returns.append(ret)
   target=torch.cat(returns[::-1]);adv=target-torch.cat(vs);adv=(adv-adv.mean())/(adv.std()+1e-6)
  l,v=m.policy(torch.cat(xs));lp=l.log_softmax(1);a=torch.cat(aa);z=-(lp.gather(1,a[:,None]).squeeze(1)*adv).mean()+.5*F.mse_loss(v,target)+.01*(lp.exp()*lp).sum(1).mean();kl=torch.tensor(0.)
  if retain:
   x=d[torch.randint(len(d),(128,),generator=rg),:10];cur,_=m.policy(x)
   with torch.no_grad():old,_=ref.policy(x)
   kl=F.kl_div(cur.log_softmax(1),old.softmax(1),reduction='batchmean');z=z+2*kl
  o.zero_grad();z.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step()
  if u==0 or (u+1)%10==0 or u==updates-1:curve.append({'update':u+1,'successes':wins,'episodes':episodes,'kl':float(kl.detach())})
 return {'transitions':updates*B*R,'episodes':episodes,'successes':wins,'curve':curve}
@torch.no_grad()
def evaluate(m,b):
 k=len(b.ts);t=np.arange(k);p=b.start.copy();done=np.zeros(k,bool);tr=[{'task_id':q['id'],'actions':[],'path':[xy(s)]} for q,s in zip(b.ts,p)]
 for _ in range(H):
  ix=np.flatnonzero(~done)
  if not len(ix):break
  a=m.policy(b.obs(t[ix],p[ix]))[0].argmax(1).numpy();q=b.nxt[t[ix],p[ix],a]
  for i,j in enumerate(ix):tr[j]['actions'].append(int(a[i]));tr[j]['path'].append(xy(q[i]))
  p[ix]=q;done[ix]=q==b.goal[ix]
 wins=coll=steps=0
 for i,r in enumerate(tr):
  valid,win,c=e.verify(b.ts[i],r['actions'],r['path']);assert valid;r['success']=win;wins+=win;coll+=c;steps+=len(r['actions'])
 return {'success_rate':wins/k,'successes':wins,'tasks':k,'collision_rate':coll/steps},tr

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--seeds',type=int,nargs='+',default=[11,22,33]);p.add_argument('--pretrain-steps',type=int,default=200);p.add_argument('--updates',type=int,default=30);a=p.parse_args();torch.set_num_threads(2);torch.use_deterministic_algorithms(True);out=a.output;out.mkdir(parents=True,exist_ok=False)
 old=json.loads((Path(__file__).parent/'v01_tasks.json').read_text())['splits'];seen={e.digest(sorted(map(tuple,t['blocked']))) for ts in old.values() for t in ts};splits={'train':old['train'],'validation':e.tasks(440,60,.18,seen),'test':e.tasks(550,100,.18,seen),'ood':e.tasks(660,100,.32,seen)};(out/'tasks.json').write_text(json.dumps(splits,indent=2));d=corpus(splits['train']);val=corpus(splits['validation']);banks={k:Bank(v) for k,v in splits.items()};arms=['random','sequence_pretraining','pretrained_rl','pretrained_shaped_rl','pretrained_shaped_retention'];records=[]
 with (out/'traces.jsonl').open('w') as f:
  for seed in a.seeds:
   torch.manual_seed(seed);init=Model();pre=copy.deepcopy(init);curve=pretrain(pre,d,seed,a.pretrain_steps)
   for arm in arms:
    m=copy.deepcopy(init if arm=='random' else pre);training=rl(m,pre,banks['train'],d,seed,a.updates,arm!='pretrained_rl',arm.endswith('retention')) if arm in arms[2:] else None;row={'seed':seed,'arm':arm,'rl':training,'pretrain_curve':curve if arm!='random' else None,'validation':metrics(m,val)}
    for split in ['test','ood']:
     row[split],tr=evaluate(m,banks[split])
     for r in tr:f.write(json.dumps(dict(r,seed=seed,arm=arm,split=split),separators=(',',':'))+'\n')
    torch.save(m.state_dict(),out/f'{seed}_{arm}.pt');records.append(row);print(seed,arm,row['test']['success_rate'],row['ood']['success_rate'],row['validation'],flush=True)
 summary={}
 for arm in arms:
  rr=[r for r in records if r['arm']==arm];summary[arm]={k:{'mean':statistics.mean(v),'seed_values':v,'seed_sd':statistics.stdev(v) if len(v)>1 else None} for k,v in [('test',[r['test']['success_rate'] for r in rr]),('ood',[r['ood']['success_rate'] for r in rr]),('validation_action',[r['validation']['action_accuracy'] for r in rr]),('validation_nll',[r['validation']['weighted_token_nll'] for r in rr])]}
 (out/'results.json').write_text(json.dumps({'parameters':sum(p.numel() for p in init.parameters()),'seeds':a.seeds,'pretrain_steps':a.pretrain_steps,'training_sequences':len(d),'rl_transitions_per_arm':a.updates*24*16,'torch':torch.__version__,'numpy':np.__version__,'task_sha256':hashlib.sha256((out/'tasks.json').read_bytes()).hexdigest(),'summary':summary,'runs':records},indent=2))
if __name__=='__main__':main()
