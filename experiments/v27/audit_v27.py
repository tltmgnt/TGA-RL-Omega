"""Check certificates independently of the numerical LP optimizer."""
from refine import *
from audit import independent_bound,validrows
import sqlite3

def load(name):return json.loads((RUN/name).read_text())
def replay(t,r,net,db):
    p=Problem(t);rows=m.rows_for(p);validrows(t,rows);root=r['root'];method=r['method'];checks=0
    if method not in ('cheap','fresh','root_lp'):
        _,_,c,rr,f,prices,hit=setup(t,net,db);name=method.rstrip('0123456789');s=int(method[len(name):]);y,h=refine(c,rr,f,prices[name],s)
        assert root==y and h==r['history'];assert r['hit']==(hit and name in ('memory','fusion'))
    if method=='root_lp':assert root is not None
    if method in ('cheap','fresh'):assert root is None
    L,x=p.completion({});heap=[(-p.simple({}),0,{})];serial=0
    for z in r['trace']:
        while heap:
            neg,_,f=heapq.heappop(heap)
            if -neg>L:break
        else:raise AssertionError('missing frontier')
        u=-neg;assert z['fixed']==sorted([list(k) for k in f.items()]) and z['parent']==u
        l,a=p.completion(f)
        if l>L:L,x=l,a
        b=min(u,p.simple(f),m.cover(p,f)[0]);y=z['dual'] if method=='fresh' else root
        if method=='fresh':assert (y is not None)==(b>L)
        else:assert z['dual'] is None
        if y is not None:b=min(b,independent_bound(t,rows,f,y));checks+=1
        assert b==z['upper'] and L==z['lower'] and l<=b
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child))
    assert L==r['lower']==base.verify(t,r['assignment']) and r['upper']==max([L]+[-z for z,*_ in heap]);assert len(r['trace'])==r['nodes']<=CAP
    assert r['lp']==(1 if method=='root_lp' else sum(z['dual'] is not None for z in r['trace']));return checks

def independent_refine(c,rr,f,y,sweeps):
    """Slow reference: compute objective at every coordinate breakpoint, no incremental residuals."""
    y=y.copy();checks=0;hist=[objective(c,rr,f,y)];order=sorted(rr,key=lambda x:(-len(x[1]),x[0]))
    for s in range(sweeps):
        for i,row in (order if s%2==0 else reversed(order)):
            old=y[i];y[i]=0;points={0,old}
            for j in row:points.add(max(0,c[j]*m.S-sum(y[k] for k,r in rr if j in r)))
            def key(z):
                y[i]=z;return (objective(c,rr,f,y),abs(z-old),z)
            best=min(points,key=key);y[i]=best;checks+=1
        hist.append(objective(c,rr,f,y))
    return y,hist,checks

def main():
    ts=load('tasks.json');assert ts==json.loads(json.dumps(dataset()));by={t['id']:t for t in ts};assert len(by)==len(ts)
    train_top={m.topology(t) for t in ts if t['split']=='train'};assert len(train_top)==18
    assert all((m.topology(t) in train_top)==(t['regime']=='related') for t in ts if t['split']!='train')
    import minibucket,adaptive,experiment
    prior={t['id'] for module in (base,minibucket,adaptive,m,experiment) for t in module.dataset()};assert not prior.intersection(by)
    db=sqlite3.connect(RUN/'memory.sqlite');assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    nets={}
    for seed in SEEDS:
        net=Net();net.load_state_dict(torch.load(RUN/f'{seed}.pt',weights_only=True));nets[seed]=net
    traces=load('traces.json');roots=load('roots.json');res=load('results.json');checks=0;steps=0;refine_checks=0
    for r in traces:checks+=replay(by[r['id']],r,nets[r['seed']],db)
    for r in roots:
        t=by[r['id']];p,rows,c,rr,f,prices,hit=setup(t,nets[r['seed']],db);validrows(t,rows);y,h=refine(c,rr,f,prices[r['method']],16)
        assert y==r['final'] and h==r['history'] and hit==r['hit'];assert objective(c,rr,f,r['reference'])==r['lp'];assert independent_bound(t,rows,{},y)==h[-1]//m.S;assert independent_bound(t,rows,{},r['reference'])==r['lp']//m.S
        checks+=2;steps+=16;refine_checks+=1
    for k,v in aggregate(ts,traces,roots).items():assert v==res[k]
    brute=assignments=coordinates=0
    for seed,net in nets.items():
        for i in range(4):
            t=base.task(290000+i,6,('blocks','dense','grid','ladder')[i],'audit');p=Problem(t);rows=m.rows_for(p);validrows(t,rows);y=predict(net,p,rows)
            for f in ({},{0:0},{0:1}):
                c,rr,fix=m.restricted(p,rows,f);z,h=refine(c,rr,fix,y,4);q,g,k=independent_refine(c,rr,fix,y,4);assert (z,h)==(q,g);coordinates+=k;best=0
                for a in itertools.product(range(4),repeat=6):
                    assignments+=1
                    if any(a[v]!=j for v,j in f.items()) or any(a[u] and a[u]==a[v] for u,v in t['edges']):continue
                    best=max(best,sum(t['values'][v][j] for v,j in enumerate(a)))
                assert best<=independent_bound(t,rows,f,z)==m.evaluate(c,rr,fix,z);brute+=1
    db.close();out=dict(status='PASS',tasks=len(ts),prior_ids=len(prior),test_replays=sum(r['split']=='test' for r in traces),validation_replays=sum(r['split']=='validation' for r in traces),nodes=sum(r['nodes'] for r in traces),dual_checks=checks,root_refinement_replays=refine_checks,monotone_sweeps=steps,independent_coordinate_checks=coordinates,exhaustive_assignments=assignments,exhaustive_bounds=brute,promotion=res['promotion']);base.dump(RUN/'audit.json',out);print(out)
if __name__=='__main__':main()
