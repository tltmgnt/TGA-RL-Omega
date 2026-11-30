import copy,heapq,json,hashlib,statistics,argparse
from pathlib import Path
import torch,numpy as np
from torch import nn
from torch.nn import functional as F
import graph_env as e
N=49; H=50; G=.97
idx=lambda p:p[0]+7*p[1]
xy=lambda i:(int(i)%7,int(i)//7)
class Bank:
 def __init__(self,ts):
  self.ts=ts;x=[];n=[];d=[];s=[];g=[]
  for t in ts:
   p,q,b,ds=e.runtime(t);s.append(idx(p));g.append(idx(q));x.append([[float(xy(i) not in b),float(i==idx(q)),(xy(i)[0]-q[0])/6,(xy(i)[1]-q[1])/6] for i in range(N)]);n.append([[idx(e.move(xy(i),a,b)) if xy(i) not in b else i for a in range(4)] for i in range(N)]);d.append([ds.get(xy(i),99) for i in range(N)])
  self.x=torch.tensor(x);self.n=torch.tensor(n);self.d=torch.tensor(d);self.s=np.array(s);self.g=np.array(g);self.legal=self.n!=torch.arange(N)[None,:,None];self.opt=(self.d.gather(1,self.n.flatten(1)).reshape_as(self.n)==self.d[:,:,None]-1)&self.legal;self.valid=(self.d<99)&(self.d>0);self.nn=self.n.numpy();self.dd=self.d.numpy()
class Net(nn.Module):
 def __init__(self,w=24,rounds=6):
  super().__init__();self.rounds=rounds;self.inp=nn.Linear(4,w);self.msg=nn.Linear(w*5+4,w);self.norm=nn.LayerNorm(w);self.act=nn.Linear(w,4);self.dist=nn.Linear(w,1);self.val=nn.Linear(w,1)
 def forward(self,x,n):
  b,v,_=x.shape;h=F.gelu(self.inp(x));mask=(n!=torch.arange(v)[None,:,None]).unsqueeze(-1);bi=torch.arange(b)[:,None,None]
  for _ in range(self.rounds):h=self.norm(h+F.gelu(self.msg(torch.cat((h,(h[bi,n]*mask).flatten(2),x),-1))))
  return self.act(h),F.softplus(self.dist(h).squeeze(-1)),self.val(h).squeeze(-1)
def mask(l,a):return l.masked_fill(~a,-1e9)
def pretrain(m,b,seed,steps):
 gen=torch.Generator().manual_seed(seed+100);o=torch.optim.AdamW(m.parameters(),lr=.002);curve=[]
 for i in range(steps):
  ids=torch.randint(len(b.ts),(12,),generator=gen);l,d,_=m(b.x[ids],b.n[ids]);v=b.valid[ids];y=b.opt[ids][v].float();y/=y.sum(-1,keepdim=True);a=-(y*l[v].log_softmax(-1)).sum(-1).mean();valid=b.d[ids]<99;z=a+.5*F.smooth_l1_loss(d[valid],b.d[ids][valid].float()/10);o.zero_grad();z.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step()
  if i==0 or (i+1)%50==0 or i==steps-1:curve.append([i+1,float(z.detach())])
 return curve
@torch.no_grad()
def predict(m,b):
 r=[m(b.x[i:i+32],b.n[i:i+32]) for i in range(0,len(b.ts),32)];return [torch.cat([x[j] for x in r]) for j in range(3)]
def rl(m,ref,b,seed,updates,shape,retain):
 rng=np.random.default_rng(seed+200);gen=torch.Generator().manual_seed(seed+300);o=torch.optim.AdamW(m.parameters(),lr=.0005);B=16;R=16;wins=0
 for u in range(updates):
  t=rng.integers(len(b.ts),size=B);p=b.s[t].copy();x=b.x[t];n=b.n[t];legal=b.legal[t];j=np.arange(B);ps=[];aa=[];rs=[];ds=[];vs=[]
  with torch.no_grad():
   l,_,v=m(x,n);lp=mask(l,legal)
   for _ in range(R):
    a=torch.multinomial(lp[j,p].softmax(-1),1,generator=gen).squeeze(-1);q=b.nn[t,p,a.numpy()];win=q==b.g[t];r=np.where(win,1.,-.02).astype(np.float32)
    if shape:r+=.06*(b.dd[t,p]-G*np.where(win,0,b.dd[t,q]))
    ps.append(p.copy());aa.append(a);rs.append(torch.from_numpy(r));ds.append(torch.from_numpy(win));vs.append(v[j,p]);wins+=int(win.sum());p=q.copy();p[win]=b.s[t[win]]
   ret=v[j,p];rr=[]
   for r,done in reversed(list(zip(rs,ds))):ret=r+G*ret*(~done);rr.append(ret)
   target=torch.stack(rr[::-1]);adv=target-torch.stack(vs);adv=(adv-adv.mean())/(adv.std()+1e-6)
  l,_,v=m(x,n);pos=torch.from_numpy(np.stack(ps));js=torch.arange(B)[None,:].expand(R,B);lp=mask(l,legal)[js,pos].log_softmax(-1);a=torch.stack(aa);z=-(lp.gather(-1,a.unsqueeze(-1)).squeeze(-1)*adv).mean()+.5*F.mse_loss(v[js,pos],target)+.01*(lp.exp()*lp).sum(-1).mean()
  if retain:
   valid=b.valid[t];cur=mask(l,legal)[valid]
   with torch.no_grad():old=mask(ref(x,n)[0],legal)[valid]
   z+=2*F.kl_div(cur.log_softmax(-1),old.softmax(-1),reduction='batchmean')
  o.zero_grad();z.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step()
 return {'transitions':updates*B*R,'goal_hits':wins,'note':'Rollouts restart at starts every 16 transitions; unfinished fragments bootstrap.'}
def plan(b,i,h,limit):
 s=int(b.s[i]);g=int(b.g[i]);pq=[(float(h[s]),0,s)];best={s:0};parent={};exp=0;found=False;end=s
 while pq and exp<limit:
  _,cost,p=heapq.heappop(pq)
  if cost!=best[p]:continue
  exp+=1;end=p
  if p==g:found=True;break
  for a,q in enumerate(b.nn[i,p]):
   q=int(q)
   if q==p or cost+1>=best.get(q,999):continue
   best[q]=cost+1;parent[q]=(p,a);heapq.heappush(pq,(cost+1+float(h[q]),cost+1,q))
 if not found and pq:
  c=[(score,cost,p) for score,cost,p in pq if cost==best[p]]
  if c:end=min(c)[2]
 acts=[]
 while end!=s:p,a=parent[end];acts.append(a);end=p
 return acts[::-1],exp,found

def evaluate(b,l,d,mode,budget=16):
 rows=[]
 for i,t in enumerate(b.ts):
  p=int(b.s[i]);g=int(b.g[i]);path=[p];aa=[];exp=0;found=False;planned=[]
  if mode in ('learned_search','manhattan_search','bfs'):
   h=d[i]*10 if mode=='learned_search' else np.array([abs(xy(j)[0]-xy(g)[0])+abs(xy(j)[1]-xy(g)[1]) for j in range(N)]) if mode=='manhattan_search' else np.zeros(N);planned,exp,found=plan(b,i,h,49 if mode=='bfs' else budget)
  while p!=g and len(aa)<H:
   if planned:a=planned.pop(0)
   elif mode=='bfs':break
   else:
    scores=l[i,p].copy();legal=b.nn[i,p]!=p
    if mode!='raw':scores[~legal]=-np.inf
    if mode in ('memory','learned_search','manhattan_search'):
     fresh=legal&~np.isin(b.nn[i,p],path)
     if fresh.any():scores[~fresh]=-np.inf
    a=int(np.argmax(scores))
   p=int(b.nn[i,p,a]);aa.append(a);path.append(p)
  path=list(map(xy,path));ok,win,c=e.verify(t,aa,path);assert ok;rows.append({'task_id':t['id'],'actions':aa,'path':path,'success':win,'expanded':exp,'search_found':found})
 wins=[r for r in rows if r['success']];steps=sum(len(r['actions']) for r in rows);coll=sum(sum(a==b for a,b in zip(r['path'],r['path'][1:])) for r in rows);lookup={t['id']:i for i,t in enumerate(b.ts)}
 return {'tasks':len(rows),'successes':len(wins),'success_rate':len(wins)/len(rows),'collision_rate':coll/steps,'mean_expanded':statistics.mean(r['expanded'] for r in rows),'search_found_rate':statistics.mean(r['search_found'] for r in rows),'mean_success_efficiency':statistics.mean(b.dd[lookup[r['task_id']],b.s[lookup[r['task_id']]]]/len(r['actions']) for r in wins) if wins else None},rows
ARMS=[('random_masked','random','masked'),('pretrained_raw','pretrained','raw'),('pretrained_masked','pretrained','masked'),('pretrained_memory','pretrained','memory'),('learned_search','pretrained','learned_search'),('manhattan_search','pretrained','manhattan_search'),('rl_masked','rl','masked'),('shaped_rl_masked','shaped_rl','masked'),('shaped_retention_masked','shaped_retention','masked'),('bfs','pretrained','bfs')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--steps',type=int,default=160);p.add_argument('--updates',type=int,default=25);p.add_argument('--seeds',type=int,nargs='+',default=[11,22,33]);a=p.parse_args();torch.set_num_threads(2);torch.use_deterministic_algorithms(True);out=a.output;out.mkdir(parents=True)
 base=Path(__file__).parent;old=json.loads((base/'v02_tasks.json').read_text());older=json.loads((base/'v01_tasks.json').read_text())['splits'];seen={e.digest(sorted(map(tuple,t['blocked']))) for v in [old,older] for ts in v.values() for t in ts};splits={'train':old['train'],'validation':e.tasks(730,60,.18,seen),'test':e.tasks(740,100,.18,seen),'ood':e.tasks(750,100,.32,seen)};(out/'tasks.json').write_text(json.dumps(splits,indent=2));banks={k:Bank(v) for k,v in splits.items()};runs=[];training=[]
 with (out/'traces.jsonl').open('w') as f:
  for seed in a.seeds:
   torch.manual_seed(seed);init=Net();pre=copy.deepcopy(init);curve=pretrain(pre,banks['train'],seed,a.steps);models={'random':init,'pretrained':pre};training.append({'seed':seed,'curve':curve});print('pretrained',seed,curve,flush=True)
   for name,shape,ret in [('rl',False,False),('shaped_rl',True,False),('shaped_retention',True,True)]:
    m=copy.deepcopy(pre);tr=rl(m,pre,banks['train'],seed,a.updates,shape,ret);models[name]=m;training.append(dict(tr,seed=seed,model=name))
   for name,m in models.items():torch.save(m.state_dict(),out/f'{seed}_{name}.pt')
   for split in ['validation','test','ood']:
    b=banks[split];pred={k:predict(m,b) for k,m in models.items()}
    for arm,model,mode in ARMS:
     l,d,_=pred[model];met,rows=evaluate(b,l.numpy(),d.numpy(),mode);chosen=mask(l,b.legal)[b.valid].argmax(-1);met['optimal_action_accuracy']=float(b.opt[b.valid].gather(1,chosen[:,None]).float().mean());met['distance_mae']=float((d[b.valid]*10-b.d[b.valid]).abs().mean());runs.append(dict(met,seed=seed,arm=arm,split=split))
     for r in rows:f.write(json.dumps(dict(r,seed=seed,arm=arm,split=split),separators=(',',':'))+'\n')
    print(seed,split,[(r['arm'],round(r['success_rate'],3)) for r in runs if r['seed']==seed and r['split']==split],flush=True)
 summary={arm:{s:{k:statistics.mean(v) if (v:=[r[k] for r in runs if r['arm']==arm and r['split']==s and r[k] is not None]) else None for k in ['success_rate','collision_rate','mean_expanded','search_found_rate','mean_success_efficiency','optimal_action_accuracy','distance_mae']} for s in ['validation','test','ood']} for arm,_,_ in ARMS}
 (out/'results.json').write_text(json.dumps({'parameters':sum(x.numel() for x in init.parameters()),'seeds':a.seeds,'pretrain_steps':a.steps,'rl_updates':a.updates,'task_sha256':hashlib.sha256((out/'tasks.json').read_bytes()).hexdigest(),'torch':torch.__version__,'numpy':np.__version__,'summary':summary,'runs':runs,'training':training},indent=2))
if __name__=='__main__':main()
