"""Frozen-policy, density-matched, batch-quota hybrid routing experiment."""
import json,random
from collections import deque
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import brier_score_loss,roc_auc_score
from diagnostics import evaluate,load_model
from unified import A, distances,digest,ROOT
OUT=ROOT/'run'
PLAN={'version':'tga-routing/v1','seeds':[11,22,33],'map_seed':130078,'split_per_group':{'fit':100,'tune':60,'test':120},'obstacles':10,'prefix':8,'fallback_expansions':32,'episode_cap':50,'batch_quota':.25,'primary':'conventional vs confidence at matched quota','methods':['neural','symbolic_only','always_fallback','random_quota','repeat_quota','confidence_quota','conventional_quota','topological_quota','conventional_threshold'],'bootstrap_replicates':1000}
def save(name,x): (OUT/(name+'.json')).write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n')
def generate():
    rng=random.Random(PLAN['map_seed']);seen=set(json.loads((ROOT/'source/prior_masks.json').read_text()));rows=[];cells=[(x,y) for x in range(7) for y in range(7)]
    for split,n in PLAN['split_per_group'].items():
        for shift in (0,1):
            count=0
            while count<n:
                if shift:
                    vertical=rng.choice([True,False]);k=rng.randrange(1,6);gap=rng.randrange(7);wall={(k,i) if vertical else (i,k) for i in range(7) if i!=gap};b=wall|set(rng.sample([c for c in cells if c not in wall],4))
                    left=[c for c in cells if c not in b and c[0 if vertical else 1]<k];right=[c for c in cells if c not in b and c[0 if vertical else 1]>k]
                    if not left or not right:continue
                    s,g=rng.choice(left),rng.choice(right)
                    if rng.random()<.5:s,g=g,s
                else:
                    b=set(rng.sample(cells,10));s,g=rng.sample([c for c in cells if c not in b],2)
                blocked=[list(c) for c in sorted(b)];fp=digest(blocked);t={'start':list(s),'goal':list(g),'blocked':blocked}
                if fp in seen or s not in distances(t):continue
                seen.add(fp);rows.append(dict(task=t,domain='grid',split=split,shift=shift,task_id=digest(t),fingerprint=fp));count+=1
    return rows

def replay(t,actions):
    p=tuple(t['start']);g=tuple(t['goal']);b={tuple(x) for x in t['blocked']};positions=[p]
    if len(actions)>50:raise ValueError('action cap')
    for a in actions:
        if p==g or type(a)!=int or not 0<=a<4:raise ValueError('bad action')
        dx,dy=A[a];p=(p[0]+dx,p[1]+dy)
        if p in b or not all(0<=v<7 for v in p):raise ValueError('collision')
        positions.append(p)
    return positions,p==g

def fallback(t,prefix,cap=32):
    pos,solved=replay(t,prefix);s=pos[-1];g=tuple(t['goal']);b={tuple(x) for x in t['blocked']}
    q=deque([s]);parent={s:None};exp=0
    while q and exp<cap:
        p=q.popleft();exp+=1
        if p==g:
            path=[]
            while parent[p] is not None:p,a=parent[p];path.append(a)
            return prefix+path[::-1][:50-len(prefix)],exp
        for a,(dx,dy) in enumerate(A):
            z=p[0]+dx,p[1]+dy
            if z not in parent and z not in b and all(0<=v<7 for v in z):parent[z]=(p,a);q.append(z)
    return prefix,exp

def collect(tasks):
    data=[]
    for seed in PLAN['seeds']:
        m=load_model(seed)
        for row in tasks:
            r,d=evaluate(row,m);a=r['actions'];pos,ok=replay(row['task'],a);prefix=a[:8];p,_=replay(row['task'],prefix);elig=d is not None
            fb,exp=fallback(row['task'],prefix) if elig else (a,0);sy,sx=fallback(row['task'],[])
            data.append(dict(task_id=row['task_id'],seed=seed,split=row['split'],shift=row['shift'],actions=a,success=int(ok),eligible=elig,diag=d,repeat=1-len(set(p))/len(p),fallback_actions=fb,fallback_exp=exp,fallback_success=int(replay(row['task'],fb)[1]),symbolic_actions=sy,symbolic_exp=sx,symbolic_success=int(replay(row['task'],sy)[1])))
    return data

def fit(data):
    models={};metrics={}
    for kind in ['confidence','conventional','topological']:
        rows=[r for r in data if r['eligible'] and r['split']=='fit'];sc=StandardScaler();x=sc.fit_transform([r['diag'][kind] for r in rows]);m=LogisticRegression(C=1,max_iter=1000,random_state=0).fit(x,[r['success'] for r in rows]);models[kind]={'mean':sc.mean_.tolist(),'scale':sc.scale_.tolist(),'coef':m.coef_[0].tolist(),'intercept':float(m.intercept_[0])}
        for r in data:
            if r['eligible']:r.setdefault('p',{})[kind]=float(m.predict_proba(sc.transform([r['diag'][kind]]))[0,1])
        test=[r for r in data if r['eligible'] and r['split']=='test'];y=[r['success'] for r in test];p=[r['p'][kind] for r in test];metrics[kind]={'n':len(y),'brier':float(brier_score_loss(y,p)),'auc':float(roc_auc_score(y,p))}
    tune=[r['p']['conventional'] for r in data if r['eligible'] and r['split']=='tune'];return models,metrics,float(np.quantile(tune,.25))

def route(data,threshold):
    traces=[]
    for split in ('tune','test'):
        for seed in PLAN['seeds']:
            rows=[r for r in data if r['seed']==seed and r['split']==split];eligible=[r for r in rows if r['eligible']];n=int(len(eligible)*.25);keys=lambda a:{r['task_id'] for r in a};chosen={}
            chosen['always_fallback']=keys(eligible);chosen['random_quota']=keys(sorted(eligible,key=lambda r:digest([seed,r['task_id'],'quota']))[:n]);chosen['repeat_quota']=keys(sorted(eligible,key=lambda r:(-r['repeat'],r['task_id']))[:n])
            for kind in ['confidence','conventional','topological']:chosen[kind+'_quota']=keys(sorted(eligible,key=lambda r:(r['p'][kind],r['task_id']))[:n])
            chosen['conventional_threshold']=keys([r for r in eligible if r['p']['conventional']<=threshold]);chosen['neural']=set()
            for r in rows:
                for method in PLAN['methods']:
                    if method=='symbolic_only':actions=r['symbolic_actions'];success=r['symbolic_success'];exp=r['symbolic_exp'];neural=0;escalated=False
                    else:
                        escalated=r['task_id'] in chosen[method];actions=r['fallback_actions'] if escalated else r['actions'];success=r['fallback_success'] if escalated else r['success'];exp=r['fallback_exp'] if escalated else 0;neural=8 if escalated else len(actions)
                    traces.append(dict(task_id=r['task_id'],seed=seed,split=split,shift=r['shift'],eligible=r['eligible'],method=method,actions=actions,success=success,expansions=exp,neural_calls=neural,escalated=escalated))
    return traces

def summarize(traces):
    res=[]
    for split in ('tune','test'):
        for method in PLAN['methods']:
            for group in ('all',0,1):
                a=[r for r in traces if r['split']==split and r['method']==method and (group=='all' or r['shift']==group)];n=len(a);eligible=sum(r['eligible'] for r in a);es=sum(r['escalated'] for r in a)
                res.append(dict(split=split,method=method,group=group,n=n,success=sum(r['success'] for r in a)/n,mean_actions=sum(len(r['actions']) for r in a)/n,mean_expansions=sum(r['expansions'] for r in a)/n,mean_neural_calls=sum(r['neural_calls'] for r in a)/n,escalation_fraction=es/n,eligible_escalation_fraction=es/eligible if eligible else 0))
    return res

def bootstrap(traces):
    test=[r for r in traces if r['split']=='test'];lookup={(r['task_id'],r['seed'],r['method']):r['success'] for r in test};maps=sorted({r['task_id'] for r in test});rng=np.random.default_rng(130);idx=rng.integers(0,len(maps),(1000,len(maps)));out=[]
    for a,b in [('conventional_quota','confidence_quota'),('conventional_quota','random_quota'),('topological_quota','conventional_quota'),('conventional_quota','neural')]:
        delta=np.array([np.mean([lookup[t,s,a]-lookup[t,s,b] for s in PLAN['seeds']]) for t in maps]);out.append(dict(candidate=a,baseline=b,difference=float(delta.mean()),ci95=np.quantile(delta[idx].mean(1),[.025,.975]).tolist()))
    return out

def main():
    save('plan',PLAN);tasks=generate();save('tasks',tasks);data=collect(tasks);models,metrics,threshold=fit(data);save('models',models);save('observations',data);traces=route(data,threshold);save('traces',traces);save('results',dict(metrics=metrics,threshold=threshold,results=summarize(traces),bootstrap=bootstrap(traces),tasks=len(tasks),observations=len(data),traces=len(traces)));print('done',len(tasks),len(data),len(traces))
if __name__=='__main__':main()
