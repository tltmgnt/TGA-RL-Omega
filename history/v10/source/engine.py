"""Indexed proof memory, learned bounded schemas, and matched proof experiments."""
import collections as C, itertools, json, random, sqlite3, time, statistics
from pathlib import Path
import memory as old
from tasks import digest, fingerprint, make, random_task, reference
ROOT=Path(__file__).parent
VERSION='horn-schema-v2'

def dataset():
    rng=random.Random(101019); data={}; seen=set()
    for split,n in [('train',160),('validation',60),('standard',60),('deep',60),('cyclic',60),('random_shift',60)]:
        a=[]
        for i in range(n):
            while True:
                family=(i//2)%3 if split in ('train','validation') else {'standard':0,'deep':0,'cyclic':1,'random_shift':2}[split]
                t=random_task(rng,rng.choice([28,40] if split in ('train','validation') else [70,90]),i%2==0) if family==2 else make(rng,rng.choice([3,4,5,6] if split in ('train','validation') else [4,5,6] if split=='standard' else [12,14,16]),i%2==0,bool(family))
                f=fingerprint(t)
                if f not in seen:seen.add(f);a.append(t);break
        data[split]=a
    return data

def schema(t,seq):
    # Derive ordered schema from a contiguous proof window; no newly introduced
    # external premises after the first rule. Canonicalize initial input symmetry.
    rules=t['rules']; p,h=rules[seq[0]]
    if not 1<=len(p)<=2 or h in p:return None
    variants=[]
    for perm in itertools.permutations(p):
        atoms=list(perm); pattern=[]
        for i in seq:
            a,b=rules[i]
            if not set(a)<=set(atoms) or b in atoms:break
            pattern.append(tuple(sorted(atoms.index(x) for x in a)));atoms.append(b)
        else:variants.append((tuple(pattern),tuple(atoms)))
    return min(variants) if variants else None

def verify(t,r,budget):
    k=set(t['facts']); flat=[]
    for d in r['decisions']:
        seq=d['steps'];flat.extend(seq)
        if d['kind']=='primitive':
            if len(seq)!=1:return False
        elif d['kind']=='schema':
            s=schema(t,seq)
            if not s or [list(x) for x in s[0]]!=d['schema'] or list(s[1])!=d['atoms']:return False
        elif not old.valid_instance(t,d['kind'],d['atoms'],seq):return False
        for i in seq:
            if type(i)!=int or not 0<=i<len(t['rules']):return False
            a,b=t['rules'][i]
            if not set(a)<=k or b in k:return False
            k.add(b)
    if flat!=r['steps'] or len(flat)>budget:return False
    if r['status']=='proved':return t['goal'] in k and r['certificate']==flat
    if r['status']=='refuted':
        m=set(r['certificate']);return k<=m<=set(range(t['n'])) and t['goal'] not in m and all(b in m or not set(a)<=m for a,b in t['rules'])
    return r['status']=='unknown' and t['goal'] not in k and r['certificate'] is None

def mine(train,path):
    path.unlink(missing_ok=True); db=sqlite3.connect(path)
    db.executescript('CREATE TABLE evidence(id TEXT PRIMARY KEY, source TEXT, template TEXT, payload TEXT, active INTEGER DEFAULT 1 CHECK(active IN (0,1))); CREATE INDEX by_template ON evidence(template,active); CREATE INDEX by_source ON evidence(source,active);')
    for t in train:
        r=old.search(t,t['n']);assert verify(t,r,t['n'])
        if r['status']!='proved':continue
        for i in range(len(r['steps'])):
            for length in (2,3,4):
                seq=r['steps'][i:i+length]
                if len(seq)!=length:continue
                s=schema(t,seq)
                if not s:continue
                pat=[list(x) for x in s[0]];p=dict(version=VERSION,source=digest(t),schema=pat,steps=seq,proof=r)
                db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,1)',(digest(p),p['source'],json.dumps(pat),json.dumps(p,sort_keys=True)))
    db.commit();db.close()

def load(path,sources):
    supports=C.defaultdict(set);db=sqlite3.connect(path)
    try:
        for key,src,template,raw in db.execute('SELECT id,source,template,payload FROM evidence WHERE active=1 ORDER BY id'):
            p=json.loads(raw);t=sources.get(src)
            if not t or digest(t)!=src or digest(p)!=key or p['source']!=src or p['version']!=VERSION or json.loads(template)!=p['schema'] or not verify(t,p['proof'],t['n']) or p['proof']['status']!='proved':raise ValueError('bad evidence')
            seq=p['steps'];ss=p['proof']['steps'];s=schema(t,seq)
            if not s or [list(x) for x in s[0]]!=p['schema'] or not any(ss[i:i+len(seq)]==seq for i in range(len(ss))):raise ValueError('bad witness')
            supports[tuple(map(tuple,p['schema']))].add(src)
        return {k:sorted(v) for k,v in supports.items()}
    finally:db.close()

def discover_matches(t,ids,patterns):
    # Precompute exact grounded instances using premise index; candidate work tracked separately.
    rules=t['rules']; index=C.defaultdict(list); arity=C.defaultdict(list); checks=0
    for i in ids:
        a,b=rules[i];index[tuple(sorted(a))].append(i);arity[len(a)].append(i)
    found={}
    for pat in patterns:
        for i in arity[len(pat[0])]:
            a,b=rules[i]
            for perm in itertools.permutations(a):
                if b in perm:continue
                def extend(atoms,seq):
                    nonlocal checks
                    if len(seq)==len(pat):
                        s=schema(t,seq)
                        if s and s[0]==pat:found[tuple(seq)]=('schema',s[1],tuple(seq),pat)
                        return
                    key=tuple(sorted(atoms[j] for j in pat[len(seq)])); checks+=1
                    for j in index.get(key,[]):
                        h=rules[j][1];checks+=1
                        if h not in atoms:extend(atoms+(h,),seq+(j,))
                extend(tuple(perm)+(b,),(i,))
    return sorted(found.values()),checks

def search(t,budget,method,patterns=()):
    d=old.cone_dist(t);known=set(t['facts']);rules=t['rules'];ids=[i for i,(a,b) in enumerate(rules) if b in d];steps=[];decisions=[];checks=0
    pending={};users=C.defaultdict(list);ready=set()
    for i in ids:
        a,b=rules[i];missing=set(a)-known;pending[i]=len(missing)
        for x in missing:users[x].append(i)
        if not missing and b not in known:ready.add(i)
    if method=='discovered':macros,prep=discover_matches(t,ids,patterns)
    else:macros=[(k,a,s,None) for k,a,s in old.match(t,old.PATTERNS,ids)] if method!='primitive' else [];prep=0
    by_first=C.defaultdict(list)
    for m in macros:by_first[m[2][0]].append(m)
    def fire(i):
        a,b=rules[i];assert set(a)<=known and b not in known;steps.append(i);known.add(b)
        for j in users[b]:
            pending[j]-=1
            if pending[j]==0 and rules[j][1] not in known:ready.add(j)
        ready.difference_update(j for j in tuple(ready) if rules[j][1] in known)
    while ready and t['goal'] not in known and len(steps)<budget:
        i=min(ready,key=lambda j:(d[rules[j][1]],j));checks+=len(ready);best=None
        options=macros if method=='v09_scan' else (m for j in sorted(ready) for m in by_first.get(j,()))
        for kind,atoms,seq,pat in options:
            checks+=1
            if len(seq)>budget-len(steps) or seq[0] not in ready:continue
            inputs=atoms[:len(pat[0]) if pat else 2 if kind=='diamond' else 1];outputs=atoms[len(inputs):]
            if not set(inputs)<=known or set(outputs)&known or t['goal'] in outputs[:-1]:continue
            rank=(d[outputs[-1]],-len(seq),seq)
            if rank[0]<=d[rules[i][1]] and (best is None or rank<best[0]):best=(rank,kind,atoms,seq,pat)
        if best:
            _,kind,atoms,seq,pat=best
            for j in seq:fire(j)
            record=dict(kind=kind,atoms=list(atoms),steps=list(seq))
            if pat:record['schema']=[list(x) for x in pat]
            decisions.append(record)
        else:fire(i);decisions.append(dict(kind='primitive',steps=[i]))
    if t['goal'] in known:status='proved';cert=steps[:]
    elif not ready:status='refuted';cert=sorted(known|(set(range(t['n']))-set(d)))
    else:status='unknown';cert=None
    return dict(status=status,certificate=cert,steps=steps,decisions=decisions,selection_checks=checks,preprocess_lookups=prep,macro_candidates=len(macros))

def summarize(rows):
    g=C.defaultdict(list)
    for r in rows:g[r['split'],r['method'],r['budget']].append(r)
    return [dict(split=s,method=m,budget=b,n=len(a),resolved=sum(r['status']!='unknown' for r in a),mean_firings=statistics.mean(len(r['steps']) for r in a),mean_decisions=statistics.mean(len(r['decisions']) for r in a),mean_checks=statistics.mean(r['selection_checks'] for r in a),mean_preprocess_lookups=statistics.mean(r['preprocess_lookups'] for r in a),mean_latency_ms=statistics.mean(r['latency_ns'] for r in a)/1e6,median_latency_ms=statistics.median(r['latency_ns'] for r in a)/1e6) for (s,m,b),a in sorted(g.items())]

METHODS=('primitive','v09_scan','indexed','discovered')
def acceptance(stats):
    # Only validation observations are eligible. This is local policy, not TECT runtime.
    def get(m,b):return next(r for r in stats if r['split']=='validation' and r['method']==m and r['budget']==b)
    gates={}
    for m in ('indexed','discovered'):
        checks=[]
        for b in (32,64,96):
            a,z=get(m,b),get('v09_scan',b)
            checks.append(dict(budget=b,resolution=a['resolved']>=z['resolved'],primitive_work=a['mean_firings']<=z['mean_firings']+1e-12,selection=(a['mean_checks']+a['mean_preprocess_lookups']<z['mean_checks'] or a['mean_decisions']<z['mean_decisions'])))
        gates[m]=dict(checks=checks,accepted=all(all(c[k] for k in ('resolution','primitive_work','selection')) for c in checks))
    return gates

def main():
    out=ROOT/'run';out.mkdir(exist_ok=True);ds=dataset();(out/'dataset.json').write_text(json.dumps(ds));path=out/'memory.sqlite';mine(ds['train'],path);sources={digest(t):t for t in ds['train']};support=load(path,sources)
    # Freeze selection on training support alone, before validation/test.
    patterns=tuple(sorted((p for p in support if len(support[p])>=3),key=lambda p:(-len(support[p]),-len(p),p))[:8]);assert patterns
    records=[];rng=random.Random(42)
    def evaluate(split):
        for j,t in enumerate(ds[split]):
            for budget in (32,64,96):
                methods=list(METHODS);rng.shuffle(methods)
                for m in methods:
                    start=time.perf_counter_ns();r=search(t,budget,m,patterns);elapsed=time.perf_counter_ns()-start
                    assert verify(t,r,budget);assert r['status']=='unknown' or (r['status']=='proved')==(t['goal'] in reference(t))
                    records.append(dict(split=split,index=j,method=m,budget=budget,task=digest(t),latency_ns=elapsed,**r))
    evaluate('validation');gates=acceptance(summarize(records))
    (out/'promotion.json').write_text(json.dumps(dict(schema_version=1,scope='local synthetic Horn validation',validation_digest=digest(ds['validation']),training_digest=digest(ds['train']),patterns=patterns,decisions=gates,promoted='indexed' if gates['indexed']['accepted'] else 'v09_scan',external_assurance='UNVERIFIED'),indent=2))
    for split in ds:
        if split not in ('train','validation'):evaluate(split)
    (out/'traces.json').write_text(json.dumps(records));stats=summarize(records)
    payload=dict(patterns=[dict(schema=p,sources=len(support[p])) for p in patterns],total_patterns=len(support),gates=gates,results=stats)
    (out/'results.json').write_text(json.dumps(payload,indent=2));print(json.dumps({k:payload[k] for k in ('patterns','total_patterns','gates')},indent=2));print('evaluations',len(records))
if __name__=='__main__':main()
