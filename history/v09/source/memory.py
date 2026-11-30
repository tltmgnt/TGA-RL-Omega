"""Bounded proof-macro mining, versioned SQLite memory, and matched evaluation."""
import collections as C
import json, random, sqlite3, statistics, time
from pathlib import Path
from tasks import digest, fingerprint, reference, make, random_task
ROOT=Path(__file__).parent
VERSION='horn-macro-v1'
PATTERNS={'diamond':([[0,1],[0,1],[2,3]],[2,3,4]),'chain':([[0],[1]],[1,2])}

def dataset():
    rng=random.Random(90919); data={}; seen=set()
    for split,count in [('train',160),('standard',60),('deep',60),('cyclic',60),('random_shift',60)]:
        out=[]
        for i in range(count):
            while True:
                family=(i//2)%3 if split=='train' else {'standard':0,'deep':0,'cyclic':1,'random_shift':2}[split]
                t=random_task(rng,rng.choice([28,40] if split=='train' else [70,90]),i%2==0) if family==2 else make(rng,rng.choice([3,4,5,6] if split=='train' else [4,5,6] if split=='standard' else [12,14,16]),i%2==0,bool(family))
                f=fingerprint(t)
                if f not in seen:seen.add(f);out.append(t);break
        data[split]=out
    return data

def cone_dist(t):
    rev=C.defaultdict(set)
    for a,b in t['rules']:rev[b].update(a)
    d={t['goal']:0}; q=C.deque(d)
    while q:
        b=q.popleft()
        for x in sorted(rev[b]):
            if x not in d:d[x]=d[b]+1;q.append(x)
    return d

def match(t,patterns,ids=None):
    """Enumerate exact injective instances of two fixed macro schemas."""
    rules=t['rules']; ids=range(len(rules)) if ids is None else ids
    unary=C.defaultdict(list); pairs=C.defaultdict(list); lookup={}
    for i in ids:
        a,b=rules[i]; a=tuple(sorted(a));lookup[a,b]=i
        if len(a)==1:unary[a[0]].append((b,i))
        elif len(a)==2:pairs[a].append((b,i))
    result=[]
    if 'chain' in patterns:
        for x,edges in unary.items():
            for y,i in edges:
                for z,j in unary.get(y,[]):
                    if len({x,y,z})==3:result.append(('chain',(x,y,z),(i,j)))
    if 'diamond' in patterns:
        for (x,y),edges in pairs.items():
            for k,(a,i) in enumerate(edges):
                for b,j in edges[k+1:]:
                    for z,h in pairs.get(tuple(sorted((a,b))),[]):
                        if len({x,y,a,b,z})==5:result.append(('diamond',(x,y,a,b,z),(i,j,h)))
    return sorted(result)

def valid_instance(t,kind,atoms,steps):
    if kind not in PATTERNS:return False
    premises,heads=PATTERNS[kind]
    if len(atoms)!=max(heads)+1 or len(set(atoms))!=len(atoms) or any(type(a)!=int or not 0<=a<t['n'] for a in atoms):return False
    if len(steps)!=len(heads):return False
    for p,h,i in zip(premises,heads,steps):
        if type(i)!=int or not 0<=i<len(t['rules']):return False
        a,b=t['rules'][i]
        if set(a)!={atoms[x] for x in p} or b!=atoms[h]:return False
    return True

def verify(t,r,budget):
    known=set(t['facts']); steps=r['steps']
    if len(steps)>budget:return False
    flat=[]
    for decision in r['decisions']:
        ids=decision['steps'];kind=decision['kind']
        if kind=='primitive':
            if len(ids)!=1:return False
        elif not valid_instance(t,kind,decision['atoms'],ids):return False
        flat.extend(ids)
    if flat!=steps:return False
    for i in steps:
        if type(i)!=int or not 0<=i<len(t['rules']):return False
        a,b=t['rules'][i]
        if not set(a)<=known or b in known:return False
        known.add(b)
    if r['status']=='proved':return t['goal'] in known and r['certificate']==steps
    if r['status']=='refuted':
        model=set(r['certificate']);return known<=model<=set(range(t['n'])) and t['goal'] not in model and all(b in model or not set(a)<=model for a,b in t['rules'])
    return r['status']=='unknown' and r['certificate'] is None and t['goal'] not in known

def search(t,budget,patterns=(),use_memory=False):
    d=cone_dist(t); known=set(t['facts']); rules=t['rules']; ids=[i for i,(a,b) in enumerate(rules) if b in d]; steps=[]; decisions=[]; checks=0
    pending={};users=C.defaultdict(list);ready=set()
    for i in ids:
        a,b=rules[i]; missing=set(a)-known;pending[i]=len(missing)
        for x in missing:users[x].append(i)
        if not missing and b not in known:ready.add(i)
    macros=match(t,patterns,ids) if use_memory else []
    # Only retrieve macros whose intermediate conclusions and final head are in the query cone.
    def fire(i):
        a,b=rules[i];assert set(a)<=known and b not in known;steps.append(i);known.add(b)
        for j in users[b]:
            pending[j]-=1
            if pending[j]==0 and rules[j][1] not in known:ready.add(j)
        ready.difference_update(j for j in tuple(ready) if rules[j][1] in known)
    while ready and t['goal'] not in known and len(steps)<budget:
        i=min(ready,key=lambda i:(d[rules[i][1]],i)); best=None
        checks+=len(ready)
        for kind,atoms,seq in macros:
            checks+=1
            if len(seq)>budget-len(steps) or seq[0] not in ready:continue
            inputs=atoms[:2] if kind=='diamond' else atoms[:1]; outputs=atoms[len(inputs):]
            if not set(inputs)<=known or set(outputs)&known:continue
            # Never continue a macro after reaching the goal early.
            if t['goal'] in outputs[:-1]:continue
            rank=(d[outputs[-1]],-len(seq),seq)
            if rank[0]<=d[rules[i][1]] and (best is None or rank<best[0]):best=(rank,kind,atoms,seq)
        if best:
            _,kind,atoms,seq=best
            for j in seq:fire(j)
            decisions.append({'kind':kind,'atoms':list(atoms),'steps':list(seq)})
        else:
            fire(i);decisions.append({'kind':'primitive','steps':[i]})
    if t['goal'] in known:status='proved';cert=steps[:]
    elif not ready:status='refuted';cert=sorted(known|(set(range(t['n']))-set(d)))
    else:status='unknown';cert=None
    return dict(status=status,certificate=cert,steps=steps,decisions=decisions,macro_candidates=len(macros),selection_checks=checks)

class Memory:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY, source TEXT NOT NULL, payload TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)))')
    def close(self):self.db.close()
    def add(self,source,kind,atoms,seq,proof):
        assert verify(source,proof,source['n']) and proof['status']=='proved'
        assert valid_instance(source,kind,atoms,seq) and set(seq)<=set(proof['steps'])
        p=dict(version=VERSION,source=digest(source),kind=kind,atoms=list(atoms),steps=list(seq),proof=proof)
        self.db.execute('INSERT OR IGNORE INTO evidence VALUES (?,?,?,1)',(digest(p),p['source'],json.dumps(p,sort_keys=True)));self.db.commit()
    def revoke(self,source_hash):
        self.db.execute('UPDATE evidence SET active=0 WHERE source=?',(source_hash,));self.db.commit()
    def load(self,sources):
        supports=C.defaultdict(set)
        for key,source,raw in self.db.execute('SELECT id,source,payload FROM evidence WHERE active=1 ORDER BY id'):
            p=json.loads(raw);t=sources.get(source)
            if not (digest(p)==key and p['version']==VERSION and p['source']==source and t is not None and digest(t)==source and valid_instance(t,p['kind'],p['atoms'],p['steps']) and verify(t,p['proof'],t['n']) and p['proof']['status']=='proved' and set(p['steps'])<=set(p['proof']['steps'])):raise ValueError('invalid evidence '+key)
            supports[p['kind']].add(source)
        return {k:sorted(v) for k,v in sorted(supports.items())}

def mine(train,path):
    memory=Memory(path);counts=C.Counter()
    for t in train:
        r=search(t,t['n']);assert verify(t,r,t['n'])
        if r['status']=='proved':
            for kind,atoms,seq in match(t,PATTERNS,r['steps']):
                memory.add(t,kind,atoms,seq,r);counts[kind]+=1
    memory.close();return dict(counts)

def main():
    out=ROOT/'run';out.mkdir(exist_ok=True);data=dataset();(out/'dataset.json').write_text(json.dumps(data));db=out/'memory.sqlite';db.unlink(missing_ok=True);mined=mine(data['train'],db)
    sources={digest(t):t for t in data['train']};memory=Memory(db);support=memory.load(sources);memory.close();patterns=tuple(support);assert patterns
    traces=[];rng=random.Random(42)
    for split in ('standard','deep','cyclic','random_shift'):
        for j,t in enumerate(data[split]):
            for budget in (32,64,96):
                methods=['primitive','verified_memory','diamond_only','chain_only'];rng.shuffle(methods)
                for m in methods:
                    pats=patterns if m=='verified_memory' else tuple(k for k in patterns if k==m.removesuffix('_only')) if m!='primitive' else ()
                    start=time.perf_counter_ns();r=search(t,budget,pats,m!='primitive');elapsed=time.perf_counter_ns()-start
                    assert verify(t,r,budget);assert r['status']=='unknown' or (r['status']=='proved')==(t['goal'] in reference(t))
                    traces.append(dict(split=split,index=j,method=m,budget=budget,task=digest(t),latency_ns=elapsed,**r))
    results=summarize(traces);(out/'traces.json').write_text(json.dumps(traces));(out/'results.json').write_text(json.dumps(dict(mined=mined,support_counts={k:len(v) for k,v in support.items()},results=results),indent=2));print('evaluations',len(traces),'mined',mined,'support',{k:len(v) for k,v in support.items()})

def summarize(traces):
    groups=C.defaultdict(list)
    for r in traces:groups[r['split'],r['method'],r['budget']].append(r)
    result=[]
    for (split,method,budget),rows in sorted(groups.items()):
        n=len(rows);c=C.Counter(r['status'] for r in rows)
        result.append(dict(split=split,method=method,budget=budget,n=n,resolved=c['proved']+c['refuted'],proved=c['proved'],refuted=c['refuted'],unknown=c['unknown'],mean_firings=statistics.mean(len(r['steps']) for r in rows),mean_decisions=statistics.mean(len(r['decisions']) for r in rows),macro_uses=sum(d['kind']!='primitive' for r in rows for d in r['decisions']),mean_selection_checks=statistics.mean(r['selection_checks'] for r in rows),median_latency_ms=statistics.median(r['latency_ns'] for r in rows)/1e6))
    return result
if __name__=='__main__':main()
