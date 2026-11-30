import itertools,json,sqlite3,hashlib,random,heapq
from fractions import Fraction
from pathlib import Path
import numpy as np
from memory import *

def load(name):return json.loads((RUN/name).read_text())
def independent_bound(t,rows,f,y):
    # Independently form legal options and subtract exact rational prices.
    edges={tuple(e) for e in t['edges']};opts={3*v+a-1 for v in range(t['n']) if v not in f for a in (1,2,3) if not any(b==a and tuple(sorted((v,u))) in edges for u,b in f.items())}
    price={v:0 for v in opts};total=sum(t['values'][v][a]*S for v,a in f.items());assert len(y)==len(rows) and all(type(z)==int and z>=0 for z in y)
    for row,z in zip(rows,y):
        active=opts.intersection(row)
        if active:
            total+=z
            for v in active:price[v]+=z
    total+=sum(max(0,t['values'][v//3][v%3+1]*S-price[v]) for v in opts)
    return total//S

def validrows(t,rows):
    edges={tuple(e) for e in t['edges']}
    for row in rows:
        assert len(set(row))==len(row)
        for a,b in itertools.combinations(row,2):assert a//3==b//3 or (a%3==b%3 and tuple(sorted((a//3,b//3))) in edges)

def audit_search(t,r,db):
    p=Problem(t);rows=rows_for(p);validrows(t,rows);mem=get(db,p,rows) if r['method'] in ('adaptive','transfer') else None;L,x=p.completion({});heap=[(-p.simple({}),0,{},None)];serial=0;dual_checks=0;reuse=0
    for rec in r['trace']:
        while heap:
            neg,_,f,parent=heapq.heappop(heap)
            if -neg>L:break
        else:raise AssertionError('missing frontier')
        assert sorted([list(z) for z in f.items()])==rec['fixed'] and -neg==rec['parent_upper'];score,a=p.completion(f)
        if score>L:L,x=score,a
        b=min(-neg,p.simple(f),cover(p,f)[0]);w=None
        if rec['reused'] is not None:
            cand=[]
            if mem:cand.append((independent_bound(t,rows,f,mem['y']),'memory',mem['y']))
            if parent is not None:cand.append((independent_bound(t,rows,f,parent),'parent',parent))
            old,source,w=min(cand);assert old==rec['reused'] and source==rec['source'];b=min(b,old);reuse+=1;dual_checks+=len(cand)
        if rec['dual'] is not None:
            y=rec['dual'];v=independent_bound(t,rows,f,y);assert v==rec['fresh'];dual_checks+=1
            if rec['reused'] is None or v<rec['reused']:w=y
            b=min(b,v)
        assert b==rec['upper'] and L==rec['lower'] and score<=b
        if b>L:
            v=next(v for v in p.branch if v not in f)
            for a in p.allowed(v,f):
                child={**f,v:a};cb=min(b,p.simple(child));serial+=1
                if cb>L:heapq.heappush(heap,(-cb,serial,child,w))
    assert max([L]+[-u for u,*_ in heap])==r['upper'] and L==r['lower']==base.verify(t,r['assignment']) and len(r['trace'])==r['nodes'] and reuse==r['reuse']
    assert sum(z['dual'] is not None for z in r['trace'])==r['lp'];return dual_checks

def main():
    ts=load('tasks.json');by={t['id']:t for t in ts};assert len(by)==len(ts)==72;train={topology(t) for t in ts if t['split']=='train'};assert len(train)==12
    assert all((topology(t) in train)==(t.get('regime')=='related') for t in ts if t['split']!='train')
    db=sqlite3.connect(RUN/'memory.sqlite');assert db.execute('PRAGMA integrity_check').fetchone()==('ok',);count=0
    for t in ts:
        if t['split']=='train':
            p=Problem(t);rows=rows_for(p);validrows(t,rows);m=get(db,p,rows);assert m['source']==t['id'] and independent_bound(t,rows,{},m['y'])==m['upper'];count+=1
    traces=load('traces.json');results=load('results.json');th=results['threshold'];tuning=load('tuning.json');checks=0;nodes=0
    for r in traces:
        checks+=audit_search(by[r['id']],r,db);nodes+=r['nodes']
        actual=search(by[r['id']],r['method'],db,th);assert json.loads(json.dumps({k:v for k,v in actual.items() if k!='ms'}))=={k:v for k,v in r.items() if k not in ('ms','id','method','family','regime')}
    vals=[t for t in ts if t['split']=='validation'];assert th==min(tuning,key=lambda r:r['utility'])['threshold']
    for trial in tuning:
        for t,r in zip(vals,trial['traces']):checks+=audit_search(t,{**r,'method':'adaptive'},db);nodes+=r['nodes']
        assert abs(trial['utility']-np.mean([gap(r)+.002*r['lp'] for r in trial['traces']]))<1e-12
    for s,ms in results['results'].items():
        for m,x in ms.items():assert summary([r for r in traces if r['method']==m and (s=='all' or r['regime']==s)])==x
    # Exhaustive independent oracle: changed weights and non-optimal duals, including fixed states.
    brute=0;assignments=0
    for i in range(12):
        t=base.task(27000+i,6,FAMS[i%3],'audit');p=Problem(t);rows=rows_for(p);validrows(t,rows);c,rr,fix=restricted(p,rows,{});y=solve(c,rr,fix,len(rows));rng=random.Random(i)
        t['values']=[[0]+[rng.randint(1,30) for _ in range(3)] for _ in range(6)];p=Problem(t)
        for f in ({},{0:0},{0:1}):
            best=0
            for a in itertools.product(range(4),repeat=6):
                assignments+=1
                if any(a[v]!=z for v,z in f.items()) or any(a[u] and a[u]==a[v] for u,v in t['edges']):continue
                best=max(best,sum(t['values'][v][z] for v,z in enumerate(a)))
            c,rr,fix=restricted(p,rows,f);assert best<=evaluate(c,rr,fix,y)==independent_bound(t,rows,f,y);brute+=1
    # Tamper and revocation tests in disposable in-memory copy.
    tmp=sqlite3.connect(':memory:');db.backup(tmp);t=next(t for t in ts if t['split']=='train');p=Problem(t);rows=rows_for(p);tmp.execute('UPDATE witnesses SET payload=payload||? WHERE topology=?',(' ',topology(t)))
    try:get(tmp,p,rows);raise AssertionError('tamper accepted')
    except ValueError:pass
    tmp.execute('DELETE FROM witnesses WHERE topology=?',(topology(t),));assert get(tmp,p,rows) is None
    prior=set(load('prior_ids.json'));assert not prior.intersection(by)
    out=dict(prior_task_ids=len(prior),prior_overlap=0,tasks=len(ts),stored_witnesses=count,test_replays=len(traces),validation_frontiers=len(vals)*len(tuning),nodes=nodes,dual_checks=checks,exhaustive_assignments=assignments,exhaustive_bound_checks=brute,aggregate_records=18,tamper_rejected=True,revocation_fallback=True,status='PASS');base.dump(RUN/'audit.json',out);print(out)
if __name__=='__main__':main()
