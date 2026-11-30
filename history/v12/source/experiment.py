"""Fresh map study; fit on fit, tune thresholds on tune only."""
import json, random
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
from unified import Env, verify, distances, digest, ROOT
from train import Policy,softmax
from topology import features
OUT=ROOT/'run';SEEDS=(11,22,33)
PLAN=dict(version='tga-v12-plan/v1',seeds=SEEDS,fit_per_group=100,tune_per_group=50,test_per_group=150,standard_density=.16,proxy_shift_density=.30,test_shift_density=.42,prefix=8,cloud_cap=16,bootstrap=500,models=['confidence','conventional','topological'],regularization=1.0,policy='frozen v1.1 shared BC')
def save(path,obj):path.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')
def generate():
    rng=random.Random(120034);seen=set(json.loads((ROOT/'source/prior_masks.json').read_text()));out=[]
    for split,n in [('fit',100),('tune',50),('test',150)]:
        for shift in (0,1):
            density=.16 if not shift else (.42 if split=='test' else .30);count=0
            while count<n:
                start,goal=rng.sample([(x,y) for x in range(7) for y in range(7)],2)
                blocked=sorted([list((x,y)) for x in range(7) for y in range(7) if (x,y) not in (start,goal) and rng.random()<density]);fp=digest(blocked);t=dict(start=list(start),goal=list(goal),blocked=blocked)
                if fp in seen or start not in distances(t):continue
                seen.add(fp);out.append(dict(task=t,domain='grid',split=split,shift=shift,task_id=digest(t),fingerprint=fp));count+=1
    return out

def load_model(seed):
    m=Policy(seed)
    with np.load(ROOT/'source'/f'bc_{seed}.npz',allow_pickle=False) as z:m.w=z['w'];m.b=z['b'];m.v=z['v']
    return m

def evaluate(row,m):
    env=Env(row);cloud=[];confidence=[];positions=[env.pos];diag=None
    while not env.done:
        ids,x=env.candidates();_,h,logits=m.forward(x);p=softmax(logits);j=int(np.argmax(p))
        if len(env.actions)<8:
            cloud.extend(h.tolist());q=sorted(p,reverse=True);confidence.append([float(q[0]),float(q[0]-(q[1] if len(q)>1 else 0)),float(-sum(v*np.log(v) for v in p))])
        env.step(ids[j]);positions.append(env.pos)
        if len(env.actions)==8 and not env.done:
            a=np.asarray(confidence);raw=np.asarray(cloud);sample=raw[np.linspace(0,len(raw)-1,min(16,len(raw)),dtype=int)];xy=env.pos;g=env.goal;pair=np.linalg.norm(sample[:,None,:]-sample[None,:,:],axis=2)
            c=np.r_[a.mean(0),a.std(0),a[-1]].tolist();conv=c+[len(env.block)/49,(abs(xy[0]-g[0])+abs(xy[1]-g[1]))/12,len(set(positions))/9,len(ids)/4,float(pair.mean()),float(pair.max()),float(sample.std(0).mean())];diag=dict(confidence=c,conventional=conv,topological=conv+features(sample),cloud_size=len(sample))
    r=env.result();verify(row,r);return r,diag

def metric(y,p):
    y=np.asarray(y);p=np.asarray(p);bins=np.minimum((p*10).astype(int),9);ece=sum(np.mean(bins==i)*abs(p[bins==i].mean()-y[bins==i].mean()) for i in set(bins))
    return dict(n=len(y),positive=int(y.sum()),brier=float(brier_score_loss(y,p)),log_loss=float(log_loss(y,p,labels=[0,1])),auc=float(roc_auc_score(y,p)) if len(set(y))==2 else None,ece=float(ece))

def fit_diagnostics(rows):
    out=[];preds=[];models=[]
    for target in ('success','shift'):
        for kind in PLAN['models']:
            fit=[r for r in rows if r['split']=='fit'];tune=[r for r in rows if r['split']=='tune'];test=[r for r in rows if r['split']=='test'];sc=StandardScaler();x=sc.fit_transform([r[kind] for r in fit]);m=LogisticRegression(C=1.,max_iter=1000,random_state=0).fit(x,[r[target] for r in fit]);models.append(dict(target=target,kind=kind,mean=sc.mean_.tolist(),scale=sc.scale_.tolist(),coef=m.coef_[0].tolist(),intercept=float(m.intercept_[0])))
            tune_p=m.predict_proba(sc.transform([r[kind] for r in tune]))[:,1];threshold=float(np.quantile(tune_p,.2 if target=='success' else .8));p=m.predict_proba(sc.transform([r[kind] for r in test]))[:,1]
            for r,v in zip(test,p):preds.append(dict(target=target,kind=kind,task_id=r['task_id'],seed=r['seed'],shift=r['shift'],label=r[target],p=float(v)))
            for group in ('all',0,1):
                if target=='shift' and group!='all':continue
                idx=[i for i,r in enumerate(test) if group=='all' or r['shift']==group];y=np.array([test[i][target] for i in idx]);q=p[idx];accepted=q>=threshold;a=metric(y,q);a.update(target=target,kind=kind,group=group,threshold=threshold,selected_fraction=float(accepted.mean()),selected_positive_rate=float(y[accepted].mean()) if accepted.any() else None);out.append(a)
    bootstrap=[];rng=np.random.default_rng(120)
    for target in ('success','shift'):
        for group in ('all',0,1) if target=='success' else ('all',):
            pairs={}
            for r in preds:
                if r['target']==target and r['kind']!='confidence' and (group=='all' or r['shift']==group):pairs.setdefault((r['task_id'],r['seed']),{})[r['kind']]=(r['p']-r['label'])**2
            bymap={}
            for (tid,seed),p in pairs.items():bymap.setdefault(tid,[]).append(p['topological']-p['conventional'])
            sums=np.array([sum(v) for v in bymap.values()]);counts=np.array([len(v) for v in bymap.values()]);indices=rng.integers(0,len(sums),(500,len(sums)));delta=sums[indices].sum(1)/counts[indices].sum(1);bootstrap.append(dict(target=target,group=group,maps=len(sums),difference=float(sums.sum()/counts.sum()),ci95=np.quantile(delta,[.025,.975]).tolist()))
    return out,preds,models,bootstrap

def main():
    save(OUT/'plan.json',PLAN);tasks=generate();save(OUT/'tasks.json',tasks);traces=[];diagnostics=[]
    for seed in SEEDS:
        m=load_model(seed)
        for row in tasks:
            r,d=evaluate(row,m);traces.append(dict(task_id=row['task_id'],seed=seed,**r))
            if d is not None:diagnostics.append(dict(task_id=row['task_id'],seed=seed,split=row['split'],shift=row['shift'],success=int(r['status']=='solved'),**d))
        print(seed,'done',flush=True)
    metrics,preds,models,bootstrap=fit_diagnostics(diagnostics);lookup={r['task_id']:r for r in tasks};nav=[]
    for group in (0,1):
        a=[r for r in traces if lookup[r['task_id']]['split']=='test' and lookup[r['task_id']]['shift']==group];nav.append(dict(shift=group,n=len(a),success=sum(r['status']=='solved' for r in a)/len(a)))
    for fname,data in [('traces',traces),('diagnostics',diagnostics),('predictions',preds),('diagnostic_models',models),('results',dict(nav=nav,diagnostics=metrics,bootstrap=bootstrap,eligible=len(diagnostics),tasks=len(tasks),traces=len(traces)))]:save(OUT/(fname+'.json'),data)
if __name__=='__main__':main()
