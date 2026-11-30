"""Post-primary controls; no influence on prior validation gates."""
from recurrent import *
@torch.no_grad()
def search(t,tie=None,budget=32):
 n=t['n'];g=t['goal'];s=t['start'];blocked=set(t['blocked']);heur=lambda p:abs(p%n-g%n)+abs(p//n-g//n);best={s:0};parent={};queue=[(heur(s),float(tie[s]) if tie is not None else 0,0,s)];expanded=[]
 while queue and len(expanded)<budget:
  _,_,cost,p=heapq.heappop(queue)
  if cost!=best[p]:continue
  expanded.append(p)
  if p==g:
   path=[g];actions=[]
   while path[-1]!=s:
    q,a=parent[path[-1]];path.append(q);actions.append(a)
   return dict(id=t['id'],success=True,path=path[::-1],actions=actions[::-1],expanded=expanded)
  for a,q in enumerate(adj(n,blocked,p)):
   if q!=p and cost+1<best.get(q,9999):best[q]=cost+1;parent[q]=(p,a);heapq.heappush(queue,(cost+1+heur(q),float(tie[q]) if tie is not None else 0,cost+1,q))
 return dict(id=t['id'],success=False,path=[s],actions=[],expanded=expanded)

def main():
 torch.set_num_threads(2);torch.use_deterministic_algorithms(True);ts=json.loads((P/'tasks.json').read_text());train=Bank(ts['train_random']+ts['train_wall'],True);banks={k:Bank(ts[k]) for k in ('standard','barrier','large9','large11')};rows=[];results=[];train_logs={}
 for seed in SEEDS:
  m,log=supervised(seed,train,False,True);torch.save(m.state_dict(),P/f'{seed}_fixed6.pt');train_logs[str(seed)]=log;var=load(seed,'variable')
  for k,b in banks.items():
   for dep in (6,12):
    r,met=eval_model(m,b,dep);rows.extend(dict(x,seed=seed,arm=f'fixed_train{dep}',split=k) for x in r);results.append(dict(met,seed=seed,arm=f'fixed_train{dep}',split=k))
   start=time.perf_counter()
   with torch.no_grad():tie=torch.cat([var(b.x[i:i+16],b.n[i:i+16],12)[1] for i in range(0,len(b.ts),16)])
   neural_seconds=time.perf_counter()-start
   for arm in ('astar','astar_deep','astar_neural_tie'):
    start=time.perf_counter();r=[search(t,tie[i] if arm=='astar_neural_tie' else ([abs(j%t['n']-t['goal']%t['n'])+abs(j//t['n']-t['goal']//t['n']) for j in range(t['n']**2)] if arm=='astar_deep' else None)) for i,t in enumerate(b.ts)];elapsed=time.perf_counter()-start;rows.extend(dict(x,seed=seed,arm=arm,split=k) for x in r);results.append(dict(seed=seed,arm=arm,split=k,success=float(np.mean([x['success'] for x in r])),expansions=float(np.mean([len(x['expanded']) for x in r])),seconds=elapsed+(neural_seconds if arm=='astar_neural_tie' else 0)))
 summary={a:{k:{m:float(np.mean([r[m] for r in results if r['arm']==a and r['split']==k])) for m in (('success','expansions') if a.startswith('astar') else ('success',))} for k in banks} for a in ('fixed_train6','fixed_train12','astar','astar_deep','astar_neural_tie')};dump(P/'exploratory.json',{'summary':summary,'runs':results,'training':train_logs,'budget':32,'post_primary':True});(P/'exploratory_traces.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in rows));print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
