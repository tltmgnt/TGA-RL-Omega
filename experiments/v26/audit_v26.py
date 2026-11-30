"""Replay saved frontiers, dual arithmetic, and frozen neural predictions."""
from experiment import *
import unittest

def load(name):return json.loads((RUN/name).read_text())
def replay(t,r,net,q):
    p=Problem(t);rows=m.rows_for(p);validrows(t,rows);root=r['root'];method=r['method']
    assert root==(predict(net,p,rows) if method.startswith('neural') else None)
    L,x=p.completion({});heap=[(-p.simple({}),0,{},None)];serial=checks=0
    for z in r['trace']:
        while heap:
            neg,_,f,parent=heapq.heappop(heap)
            if -neg>L:break
        else:raise AssertionError('missing node')
        u=-neg;assert z['fixed']==sorted([list(k) for k in f.items()]) and z['parent_upper']==u
        l,a=p.completion(f)
        if l>L:L,x=l,a
        b=min(u,p.simple(f),m.cover(p,f)[0]);candidates=[]
        for name,y in [('neural',root),('parent',parent)]:
            if y is not None:candidates.append((independent_bound(t,rows,f,y),name,y));checks+=1
        old,source,w=min(candidates) if candidates else (None,None,None)
        assert (old,source)==(z['reused'],z['source'])
        if old is not None:b=min(b,old)
        s=state(b,L,f);assert list(s)==z['state'];action=0
        if b>L:
            if method=='fresh' or (method=='root_lp' and not f) or (method in ('adaptive_cold','neural_adaptive') and (b-L)/max(1,b)>.12):action=1
            if method=='neural_rl':action=int(np.argmax(q.get(s,[0.,0.])))
        assert action==z['action']==int(z['dual'] is not None)
        if action:
            y=z['dual'];v=independent_bound(t,rows,f,y);checks+=1;assert v==z['fresh']
            if old is None or v<old:w=y
            b=min(b,v)
        else:assert z['fresh'] is None
        assert b==z['upper'] and L==z['lower'] and l<=b
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child,w))
    assert L==r['lower']==base.verify(t,r['assignment']) and r['upper']==max([L]+[-z for z,*_ in heap]);assert len(r['trace'])==r['nodes']<=CAP
    assert r['lp']==sum(z['action'] for z in r['trace']);return checks

def main():
    ts=load('tasks.json');assert ts==json.loads(json.dumps(dataset()));by={t['id']:t for t in ts};assert len(by)==len(ts)
    train={m.topology(t) for t in ts if t['split']=='train'};val={m.topology(t) for t in ts if t['split']=='validation'};test={m.topology(t) for t in ts if t['split']=='test'};assert not (train&val or train&test or val&test)
    import minibucket,adaptive
    prior={t['id'] for module in (base,minibucket,adaptive,m) for t in module.dataset()};assert not prior.intersection(by)
    nets={};qs={}
    for seed in SEEDS:
        net=Net();net.load_state_dict(torch.load(RUN/f'{seed}.pt',weights_only=True));nets[seed]=net;qs[seed]={tuple(k):v for k,v in load(f'{seed}_q.json')}
    traces=load('traces.json');validation=load('validation.json');res=load('results.json');checks=0
    for r in traces+validation:checks+=replay(by[r['id']],r,nets[r['seed']],qs[r['seed']])
    for fam,methods in res['results'].items():
        for a,s in methods.items():assert s==summarize([r for r in traces if r['method']==a and (fam=='all' or r['family']==fam)])
    vs={a:summarize([r for r in validation if r['method']==a]) for a in ('adaptive_cold','neural_adaptive','neural_rl')};assert vs==res['validation_metrics'];inc=vs['adaptive_cold'];assert res['promotion']=={a:(v['gap']<=inc['gap'] and v['objective']>=inc['objective'] and v['lp']<inc['lp']) for a,v in vs.items() if a!='adaptive_cold'}
    brute=assignments=0;err=0.
    for seed,net in nets.items():
        for t in ts:
            if t['split']!='test':continue
            p=Problem(t);A,c=graph_data(p,m.rows_for(p));g=torch.Generator().manual_seed(seed+t['seed']);rp=torch.randperm(len(A),generator=g);vp=torch.randperm(len(c),generator=g)
            with torch.no_grad():err=max(err,float((net(A[rp][:,vp],c[vp])-net(A,c)[rp]).abs().max()))
        for i in range(4):
            t=base.task(280000+i,6,('blocks','dense','grid','ladder')[i],'audit');p=Problem(t);rows=m.rows_for(p);validrows(t,rows);y=predict(net,p,rows)
            for f in ({},{0:0},{0:1}):
                best=0
                for a in itertools.product(range(4),repeat=6):
                    assignments+=1
                    if any(a[v]!=z for v,z in f.items()) or any(a[u] and a[u]==a[v] for u,v in t['edges']):continue
                    best=max(best,sum(t['values'][v][z] for v,z in enumerate(a)))
                c,rr,fix=m.restricted(p,rows,f);assert best<=independent_bound(t,rows,f,y)==m.evaluate(c,rr,fix,y);brute+=1
    assert err<1e-4 and abs(err-res['permutation_max'])<1e-6
    out=dict(status='PASS',tasks=len(ts),prior_ids=len(prior),test_replays=len(traces),validation_replays=len(validation),nodes=sum(r['nodes'] for r in traces+validation),dual_checks=checks,exhaustive_assignments=assignments,exhaustive_bounds=brute,permutation_checks=len(test)*len(SEEDS),permutation_max=err,aggregate_records=35,promotion=res['promotion'])
    base.dump(RUN/'audit.json',out);print(out)
if __name__=='__main__':main()
