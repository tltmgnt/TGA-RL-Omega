"""Bounded-width max-sum mini-bucket elimination and certified anytime search."""
import json, hashlib, heapq, itertools, time, random, math
from pathlib import Path
import numpy as np
from sklearn.tree import DecisionTreeClassifier
import legacy as base
RUN=Path(__file__).parent/'run'; D=4; PEN=-1000000
WIDTHS=(2,3,4,5); NODE_CAP=25; CELL_CAP=250000
FAMILIES=('dense','grid','blocks','bipartite')

def dataset():
    out=[];seed=23000
    for split,count in [('train',6),('validation',3),('test',12)]:
        for f in FAMILIES:
            for i in range(count):
                n=([12,16,20][i%3] if split!='test' else [24,32,40][i%3]);t=base.task(seed,n,f,split)
                if f=='bipartite':
                    r=random.Random(seed); perm=list(range(n));r.shuffle(perm)
                    t['edges']=sorted(tuple(sorted((perm[a],perm[b]))) for a in range(n//2) for b in range(n//2,n) if r.random()<.28)
                    t['id']=base.digest([n,t['edges'],t['values']])
                out.append(t);seed+=1
    return out

class Problem:
    def __init__(self,t):
        self.t=t;self.n=t['n'];self.g=base.graph(t); self.seq,self.stats=base.order(t,'fill');self.branch=sorted(self.g,key=lambda v:(-len(self.g[v]),-max(t['values'][v]),v));self.values=t['values']
    def allowed(self,v,fixed):
        return [a for a in range(D) if not a or all(fixed.get(u)!=a for u in self.g[v])]
    def completion(self,fixed):
        x=dict(fixed)
        for v in self.branch:
            if v not in x:x[v]=max(self.allowed(v,x),key=lambda a:(self.values[v][a],-a))
        for _ in range(2):
            for v in self.branch:
                if v not in fixed:x[v]=max(self.allowed(v,x),key=lambda a:(self.values[v][a],-a))
        a=[x[v] for v in range(self.n)];return base.verify(self.t,a),a
    def simple(self,fixed):
        return sum(self.values[v][fixed[v]] if v in fixed else max(self.values[v][a] for a in self.allowed(v,fixed)) for v in range(self.n))

class Cap(Exception):pass

def bound(p,fixed,width,budget=CELL_CAP):
    """Max-sum upper bound. Width counts all variables in a mini-bucket."""
    simple=p.simple(fixed)
    if width==0:return simple,0,'simple'
    factors=[];constant=sum(p.values[v][a] for v,a in fixed.items()); cells=0
    conflict=np.zeros((D,D),dtype=np.int64)
    for a in range(1,D):conflict[a,a]=PEN
    for v in range(p.n):
        if v not in fixed:
            allow=set(p.allowed(v,fixed));factors.append(((v,),np.array([p.values[v][a] if a in allow else PEN for a in range(D)],dtype=np.int64)))
    factors.extend(((a,b),conflict) for a,b in p.t['edges'] if a not in fixed and b not in fixed)
    h=hashlib.sha256()
    for v in p.seq:
        if v in fixed:continue
        use=[(s,f) for s,f in factors if v in s];factors=[(s,f) for s,f in factors if v not in s]
        groups=[]
        for s,f in sorted(use,key=lambda q:(-len(q[0]),q[0])):
            scope=set(s);choices=[(len(g[0]|scope),i) for i,g in enumerate(groups) if len(g[0]|scope)<=width]
            if choices:
                _,i=min(choices);groups[i][0].update(scope);groups[i][1].append((s,f))
            else:groups.append([scope,[(s,f)]])
        for scope,fs in groups:
            scope=tuple(sorted(scope));k=D**len(scope)
            if cells+k>budget:raise Cap(cells)
            cells+=k;val=np.zeros((D,)*len(scope),dtype=np.int64)
            for s,f in fs:val+=f.reshape(tuple(D if a in s else 1 for a in scope))
            rem=tuple(a for a in scope if a!=v);best=val.max(axis=scope.index(v));h.update(str((v,scope,[s for s,_ in fs])).encode());h.update(best.astype('<i8').tobytes())
            if rem:factors.append((rem,best))
            else:constant+=int(best)
    assert not factors
    return min(simple,constant),cells,h.hexdigest()

def search(p,width,node_cap=NODE_CAP,cell_cap=CELL_CAP):
    start=time.perf_counter_ns();L,x=p.completion({});U,c,d=bound(p,{},width,cell_cap);assert L<=U
    records=[dict(fixed=[],raw_upper=U,upper=U,cells=c,digest=d)];root=U;work=c; calls=1;serial=0;queue=[(-U,serial,{})] if U>L else [];reason='closed'
    while queue:
        neg,_,fixed=heapq.heappop(queue);upper=-neg
        if upper<=L:continue
        v=next((v for v in p.branch if v not in fixed),None);assert v is not None
        options=p.allowed(v,fixed)
        if calls+len(options)>node_cap:
            serial+=1;heapq.heappush(queue,(-upper,serial,fixed));reason='node_cap';break
        children=[];failed=False
        for a in options:
            child={**fixed,v:a};score,ass=p.completion(child)
            if score>L:L,x=score,ass
            try:b,c,d=bound(p,child,width,cell_cap-work)
            except Cap as e:
                work+=e.args[0];failed=True;break
            work+=c;calls+=1;b2=min(upper,b);assert score<=b2
            records.append(dict(fixed=sorted(child.items()),raw_upper=b,upper=b2,cells=c,digest=d));children.append((b2,child))
        if failed:
            serial+=1;heapq.heappush(queue,(-upper,serial,fixed));reason='cell_cap';break
        for b,child in children:
            if b>L:serial+=1;heapq.heappush(queue,(-b,serial,child))
    U=max([L]+[-a for a,_,_ in queue]); assert base.verify(p.t,x)==L and L<=U
    return dict(lower=L,upper=U,root_upper=root,assignment=x,cells=work,calls=calls,reason=reason if U>L else 'closed',records=records,ms=(time.perf_counter_ns()-start)/1e6)

def feat(p):return base.features(p.t)+[p.stats['width']]
def utility(r):return (r['upper']-r['lower'])/max(1,r['upper']) + .02*r['cells']/CELL_CAP

def summary(rows):
    return {str(k):dict(n=len(a),gap=float(np.mean([(r['upper']-r['lower'])/max(1,r['upper']) for r in a])),root_gap=float(np.mean([(r['root_upper']-r['lower'])/max(1,r['root_upper']) for r in a])),lower=float(np.mean([r['lower'] for r in a])),upper=float(np.mean([r['upper'] for r in a])),exact=sum(r['lower']==r['upper'] for r in a),cells=float(np.mean([r['cells'] for r in a])),calls=float(np.mean([r['calls'] for r in a])),median_ms=float(np.median([r['ms'] for r in a])),mean_ms=float(np.mean([r['ms'] for r in a])),utility=float(np.mean([utility(r) for r in a]))) for k,a in rows.items()}

def main():
    tasks=dataset();base.dump(RUN/'tasks.json',tasks);rows=[]
    for i,t in enumerate(tasks):
        p=Problem(t);s=time.perf_counter_ns();rr={str(w):search(p,w) for w in (0,)+WIDTHS}; root={str(w):dict(zip(('upper','cells','digest'),bound(p,{},w))) for w in (0,)+WIDTHS};ref=base.mono(t)
        rows.append(dict(id=t['id'],split=t['split'],family=t['family'],features=feat(p),search=rr,root=root,milp=ref));
        if i%12==0:print(i,flush=True)
    train=[r for r in rows if r['split']=='train'];val=[r for r in rows if r['split']=='validation'];test=[r for r in rows if r['split']=='test']
    label=lambda r:min(WIDTHS,key=lambda w:utility(r['search'][str(w)]))
    model=DecisionTreeClassifier(max_depth=2,random_state=23,min_samples_leaf=3).fit([r['features'] for r in train],[label(r) for r in train]); tr=model.tree_;model_data=dict(classes=model.classes_.tolist(),left=tr.children_left.tolist(),right=tr.children_right.tolist(),feature=tr.feature.tolist(),threshold=tr.threshold.tolist(),value=tr.value.tolist(),labels=[label(r) for r in train]);base.dump(RUN/'router.json',model_data)
    incumbent=min(WIDTHS,key=lambda w:np.mean([utility(r['search'][str(w)]) for r in val]));
    for r in rows:r['learned_width']=int(model.predict([r['features']])[0]);r['selected_width']=incumbent
    def summarize(items):
        m={str(w):[r['search'][str(w)] for r in items] for w in (0,)+WIDTHS};m['learned']=[r['search'][str(r['learned_width'])] for r in items];m['fixed_selected']=[r['search'][str(incumbent)] for r in items];return summary(m)
    v=summarize(val);gate=v['learned']['gap']<=v['fixed_selected']['gap'] and v['learned']['cells']<=v['fixed_selected']['cells'] and v['learned']['utility']<v['fixed_selected']['utility'];
    res=dict(overall=summarize(test),validation=v,families={f:summarize([r for r in test if r['family']==f]) for f in FAMILIES},selected_width=incumbent,promotion=bool(gate),root={str(w):dict(mean_upper=float(np.mean([r['root'][str(w)]['upper'] for r in test])),mean_cells=float(np.mean([r['root'][str(w)]['cells'] for r in test])),mean_gap=float(np.mean([(r['root'][str(w)]['upper']-Problem(t).completion({})[0])/max(1,r['root'][str(w)]['upper']) for t,r in zip([t for t in tasks if t['split']=='test'],test)]))) for w in (0,)+WIDTHS},milp=dict(optimal=sum(r['milp']['status']=='solver_optimal' for r in test),mean_ms=float(np.mean([r['milp']['ms'] for r in test]))),test_count=len(test),node_cap=NODE_CAP,cell_cap=CELL_CAP)
    base.dump(RUN/'traces.json',rows);base.dump(RUN/'results.json',res);print(json.dumps({k:res[k] for k in ['overall','root','selected_width','promotion','milp']},indent=2))
if __name__=='__main__':main()
