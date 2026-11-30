import json, time, random, heapq, collections
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from base import Bank,Net as BaseNet,generate,dump,digest,distances,adj,signature,K
P=Path('run'); CFG=json.loads(Path('protocol.json').read_text()); SEEDS=CFG['seeds']; B=CFG['batch']; H=CFG['horizon']
class Net(BaseNet):
 def forward(self,x,n,depth=6):
  b,v,_=x.shape;h=F.gelu(self.inp(x));mask=(n!=torch.arange(v)[None,:,None]).unsqueeze(-1);bi=torch.arange(b)[:,None,None]
  for _ in range(depth):h=self.norm(h+F.gelu(self.msg(torch.cat((h,(h[bi,n]*mask).flatten(2),x),-1))))
  return self.act(h),F.softplus(self.dist(h).squeeze(-1)),h

def load(seed,name='frozen'):
 m=Net();m.load_state_dict(torch.load(Path('warmstart')/f'{seed}_baseline.pt' if name=='frozen' else P/f'{seed}_{name}.pt',weights_only=True));return m

def supervised(seed,bank,ph,fixed=False):
 m=load(seed);o=torch.optim.AdamW(m.parameters(),lr=.001);gen=torch.Generator().manual_seed(seed+300);logs=[];start=time.perf_counter()
 for step in range(CFG['supervised_updates']):
  ids=torch.randint(len(bank.ts),(B,),generator=gen);depth=6 if fixed or step%2==0 else 12;l,d,h=m(bank.x[ids],bank.n[ids],depth);v=bank.valid[ids];y=bank.opt[ids][v].float();y/=y.sum(-1,keepdim=True);ce=-(y*l[v].log_softmax(-1)).sum(-1).mean();valid=bank.d[ids]<999;loss=ce+.5*F.smooth_l1_loss(d[valid],bank.d[ids][valid].float()/10);top=torch.tensor(0.)
  if ph:
   dm=torch.cdist(h[torch.arange(B)[:,None],bank.sample[ids]]/24**.5,h[torch.arange(B)[:,None],bank.sample[ids]]/24**.5);sg=torch.stack([signature(q) for q in dm]);target=bank.sig[ids];h0=F.mse_loss(sg[:,:K-1],target[:,:K-1]);h1=((sg[:,K-1:]-target[:,K-1:])**2).sum(1).mean();top=h0+h1;loss=loss+.2*top
  o.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step();logs.append({'depth':depth,'loss':float(loss.detach()),'topology':float(top.detach())})
 return m,{'seconds':time.perf_counter()-start,'updates':logs}

def rl(seed,bank,shape):
 m=load(seed,'variable');o=torch.optim.AdamW(m.parameters(),lr=.0003);gen=torch.Generator().manual_seed(seed+400);sample=torch.Generator().manual_seed(seed+500);logs=[];start=time.perf_counter();gamma=.97
 for step in range(CFG['rl_updates']):
  ids=torch.randint(len(bank.ts),(B,),generator=gen);n=bank.n[ids];d=bank.d[ids];legal=bank.legal[ids];l,_,_=m(bank.x[ids],n,12);l=l.masked_fill(~legal,-1e9);p=torch.tensor([bank.ts[i]['start'] for i in ids]);goal=torch.tensor([bank.ts[i]['goal'] for i in ids]);bi=torch.arange(B);alive=torch.ones(B,dtype=torch.bool);lp=[];rewards=[];masks=[];entropy=[];paths=[[int(x)] for x in p];actions=[[] for _ in range(B)]
  for j in range(H):
   prob=l[bi,p].softmax(-1);a=torch.multinomial(prob.detach(),1,generator=sample).squeeze(1);new=n[bi,p,a];success=new==goal;terminal=success|(j==H-1);r=success.float()-.01
   if shape:
    phi=-.06*d[bi,p].float();nextphi=torch.where(terminal,0.,-.06*d[bi,new].float());r=r+gamma*nextphi-phi
   for i in range(B):
    if alive[i]:paths[i].append(int(new[i]));actions[i].append(int(a[i]))
   lp.append(l[bi,p].log_softmax(-1)[bi,a]);entropy.append(-(prob*prob.clamp_min(1e-12).log()).sum(1));rewards.append(r*alive);masks.append(alive.clone());p=torch.where(alive,new,p);alive=alive&~success
   if not alive.any():break
  ret=torch.zeros(B);returns=[]
  for r in reversed(rewards):ret=r+gamma*ret;returns.append(ret)
  returns=torch.stack(returns[::-1]);mask=torch.stack(masks);base=(returns*mask).sum(1,keepdim=True)/mask.sum(1,keepdim=True).clamp_min(1);adv=(returns-base).detach();loss=-(torch.stack(lp)*adv)[mask].mean()-.01*torch.stack(entropy)[mask].mean();o.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step();logs.append({'loss':float(loss.detach()),'episodes':[{'id':bank.ts[i]['id'],'path':path,'actions':a,'success':path[-1]==bank.ts[i]['goal']} for i,path,a in zip(ids.tolist(),paths,actions)],'reward_sum':float(torch.stack(rewards).sum())})
 return m,{'seconds':time.perf_counter()-start,'updates':logs}

@torch.no_grad()
def eval_model(m,bank,depth):
 start=time.perf_counter();logits=torch.cat([m(bank.x[i:i+16],bank.n[i:i+16],depth)[0] for i in range(0,len(bank.ts),16)]);choice=logits.masked_fill(~bank.legal,-1e9).argmax(-1);rows=[]
 for i,t in enumerate(bank.ts):
  p=t['start'];path=[p];acts=[]
  for _ in range(2*t['n']**2):
   if p==t['goal']:break
   a=int(choice[i,p]);p=int(bank.n[i,p,a]);acts.append(a);path.append(p)
   if p in path[:-1]:break
  rows.append({'id':t['id'],'path':path,'actions':acts,'success':p==t['goal']})
 return rows,{'success':float(np.mean([r['success'] for r in rows])),'accuracy':float(bank.opt[bank.valid].gather(1,choice[bank.valid][:,None]).float().mean()),'seconds':time.perf_counter()-start}

def exact(t):
 n=t['n'];g=t['goal'];p=t['start'];d=distances(n,set(t['blocked']),g);path=[p];actions=[]
 while p!=g:
  a,q=next((a,q) for a,q in enumerate(adj(n,set(t['blocked']),p)) if d.get(q,999)==d[p]-1);actions.append(a);path.append(q);p=q
 return {'id':t['id'],'path':path,'actions':actions,'success':True}

def main():
 torch.set_num_threads(2);torch.use_deterministic_algorithms(True);seen=set(json.loads((P/'excluded_masks.json').read_text()));spec=[('train_random',1501,96,7,False),('train_wall',1502,64,7,True),('val_random',1503,40,7,False),('val_wall',1504,40,7,True),('standard',1505,60,7,False),('barrier',1506,60,7,True),('large9',1507,60,9,True),('large11',1508,60,11,True)];tasks={k:generate(s,c,n,w,seen) for k,s,c,n,w in spec};dump(P/'tasks.json',tasks);train=Bank(tasks['train_random']+tasks['train_wall'],True);banks={k:Bank(v) for k,v in tasks.items() if not k.startswith('train')};training={};runs=[];gates={};arms={'frozen6':('frozen',6),'frozen12':('frozen',12),'frozen18':('frozen',18),'variable6':('variable',6),'variable12':('variable',12),'variable18':('variable',18),'balanced12':('balanced',12),'sparse12':('sparse',12),'shaped12':('shaped',12)}
 with (P/'traces.jsonl').open('w') as f:
  def evaluate(seed,arm,model,depth,split):
   rows,met=eval_model(model,banks[split],depth);runs.append(dict(met,seed=seed,arm=arm,split=split));f.writelines(json.dumps(dict(r,seed=seed,arm=arm,split=split),separators=(',',':'))+'\n' for r in rows);return met['success']
  for seed in SEEDS:
   training[str(seed)]={}
   for name in ['variable','balanced','sparse','shaped']:
    m,log=supervised(seed,train,name=='balanced') if name in ('variable','balanced') else rl(seed,train,name=='shaped');torch.save(m.state_dict(),P/f'{seed}_{name}.pt');training[str(seed)][name]=log;print(seed,name,round(log['seconds'],2),flush=True)
   val={}
   for arm,(name,dep) in arms.items():
    m=load(seed,name);val[arm]=[evaluate(seed,arm,m,dep,k) for k in ('val_random','val_wall')]
   inc=val['variable12'];eligible=[a for a in ('balanced12','sparse12','shaped12') if all(x>=y for x,y in zip(val[a],inc)) and any(x>y for x,y in zip(val[a],inc))];selected=max(eligible,key=lambda a:sum(val[a])) if eligible else 'variable12';gates[str(seed)]={'validation':val,'eligible':eligible,'selected':selected};print('gate',seed,selected,flush=True)
   for arm,(name,dep) in {**arms,'promoted':arms[selected]}.items():
    m=load(seed,name)
    for k in banks:
     if not k.startswith('val'):evaluate(seed,arm,m,dep,k)
  for k,bank in banks.items():
   rows=[exact(t) for t in bank.ts];f.writelines(json.dumps(dict(r,seed=0,arm='exact',split=k),separators=(',',':'))+'\n' for r in rows)
 summary={a:{k:float(np.mean([r['success'] for r in runs if r['arm']==a and r['split']==k])) for k in banks if any(r['arm']==a and r['split']==k for r in runs)} for a in [*arms,'promoted']};dump(P/'results.json',{'summary':summary,'runs':runs,'gates':gates,'protocol':CFG,'parameters':sum(p.numel() for p in m.parameters()),'h1_nonzero':int((train.sig[:,K-1:]>0).any(1).sum()),'torch':torch.__version__});dump(P/'training.json',training);print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
