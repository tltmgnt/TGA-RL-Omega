"""Matched-budget supervised correction and validation-only checkpoint promotion."""
import argparse, copy, json, statistics
from pathlib import Path
import torch, numpy as np
import graph_env as e
from experiment import Bank, Net, predict, evaluate, mask
SEEDS=[11,22,33]; ARMS=['baseline','uniform','dagger','adaptive','promoted']; ROUNDS=3; UPDATES=12; MAPS=48; LABELS=8

def dump(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def eval_model(m,b):
 l,d,_=predict(m,b); met,rows=evaluate(b,l.numpy(),d.numpy(),'masked'); lookup={t['id']:i for i,t in enumerate(b.ts)}
 met['spl']=float(np.mean([b.dd[lookup[r['task_id']],b.s[lookup[r['task_id']]]]/len(r['actions']) if r['success'] else 0 for r in rows]));return met,rows

def decide(old,new):
 diffs=[new[s][k]-old[s][k] for s in old for k in ('success_rate','spl')]
 return min(diffs)>=-1e-10 and max(diffs)>1e-10

def collect(m,b,arm,roundno,rng):
 l,d,_=predict(m,b); _,tr=evaluate(b,l.numpy(),d.numpy(),'masked')
 half=len(b.ts)//2; nh=[12,24,36][roundno] if arm=='adaptive' else 24
 ids=[]
 for lo,hi,n in [(0,half,MAPS-nh),(half,len(b.ts),nh)]:
  choices=np.arange(lo,hi); w=np.array([3 if not tr[i]['success'] else 1 for i in choices],float) if arm=='adaptive' else np.ones(len(choices));ids.extend(rng.choice(choices,n,replace=False,p=w/w.sum()).tolist())
 result=[]
 for i in ids:
  if arm=='uniform':states=np.flatnonzero(b.valid[i].numpy())
  else:states=np.unique([p[0]+7*p[1] for p in tr[i]['path'] if b.valid[i,p[0]+7*p[1]]])
  result.extend((i,int(p)) for p in rng.choice(states,LABELS,replace=len(states)<LABELS))
 return result,{'queried_labels':len(result),'selected_maps':len(ids),'hard_maps':nh,'failed_selected':sum(not tr[i]['success'] for i in ids),'unique_labels':len(set(result))}

def update(m,b,pool,rng):
 opt=torch.optim.AdamW(m.parameters(),lr=.0007); losses=[]
 for _ in range(UPDATES):
  batch=[pool[i] for i in rng.integers(len(pool),size=48)]; maps,inv=np.unique([i for i,p in batch],return_inverse=True); pos=[p for i,p in batch]
  l,_,_=m(b.x[maps],b.n[maps]); l=mask(l,b.legal[maps]); scores=l[inv,pos]; y=b.opt[[i for i,p in batch],pos].float();y/=y.sum(-1,keepdim=True)
  loss=-(y*scores.log_softmax(-1)).sum(-1).mean();opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);opt.step();losses.append(float(loss.detach()))
 return float(np.mean(losses))

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output;out.mkdir();torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
 root=Path(__file__).parent;seen=set(json.loads((root/'prior_map_hashes.json').read_text()));splits={k:e.tasks(seed,count,density,seen) for k,seed,count,density in [('train_easy',1001,120,.18),('train_hard',1002,120,.32),('val_easy',1003,60,.18),('val_hard',1004,60,.32),('test_easy',1005,100,.18),('test_hard',1006,100,.32)]};dump(out/'tasks.json',splits);b=Bank(splits['train_easy']+splits['train_hard']); banks={k:Bank(v) for k,v in splits.items() if not k.startswith('train')}; val={k:v for k,v in banks.items() if k.startswith('val')};runs=[];training=[];gates=[]
 with (out/'traces.jsonl').open('w') as f:
  for seed in SEEDS:
   torch.manual_seed(seed);init=Net();init.load_state_dict(torch.load(root/'initial'/f'{seed}_pretrained.pt',weights_only=True)); models={'baseline':init}; incumbent=copy.deepcopy(init); score={k:eval_model(init,v)[0] for k,v in val.items()};inc_name='baseline'
   for arm in ARMS[1:4]:
    m=copy.deepcopy(init);pool=[];rng=np.random.default_rng(seed+400)
    for r in range(ROUNDS):
     rows,log=collect(m,b,arm,r,rng);pool.extend(rows);loss=update(m,b,pool,rng);training.append(dict(log,seed=seed,arm=arm,round=r+1,pool=len(pool),loss=loss));name=f'{arm}_{r+1}';torch.save(m.state_dict(),out/f'{seed}_{name}.pt')
     if arm=='adaptive':
      new={k:eval_model(m,v)[0] for k,v in val.items()};accepted=decide(score,new);gates.append({'seed':seed,'candidate':name,'incumbent':inc_name,'old':score,'new':new,'accepted':accepted});
      if accepted:incumbent=copy.deepcopy(m);score=new;inc_name=name
     print(seed,arm,r+1,round(loss,4),flush=True)
    models[arm]=m
   models['promoted']=incumbent
   for arm,m in models.items():
    torch.save(m.state_dict(),out/f'{seed}_{arm}.pt')
    for k,v in banks.items():
     met,rows=eval_model(m,v);runs.append(dict(met,seed=seed,arm=arm,split=k))
     for row in rows:f.write(json.dumps(dict(row,seed=seed,arm=arm,split=k),separators=(',',':'))+'\n')
   print('seed complete',seed,inc_name,flush=True)
 summary={arm:{k:{m:statistics.mean(r[m] for r in runs if r['arm']==arm and r['split']==k) for m in ('success_rate','spl','collision_rate')} for k in banks} for arm in ARMS};dump(out/'results.json',{'seeds':SEEDS,'arms':ARMS,'rounds':ROUNDS,'updates_per_round':UPDATES,'labels_per_round':MAPS*LABELS,'training':training,'gates':gates,'runs':runs,'summary':summary,'torch':torch.__version__,'numpy':np.__version__})
if __name__=='__main__':main()
