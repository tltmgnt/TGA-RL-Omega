from decompose import *
from concurrent.futures import ThreadPoolExecutor

def load(n):return json.loads((RUN/n).read_text())
def component_tasks(t):
    g=graph(t);left=set(g);out=[]
    while left:
        stack=[min(left)];part=set(stack);left-=part
        while stack:
            v=stack.pop()
            for u in g[v]&left:left.remove(u);part.add(u);stack.append(u)
        nodes=sorted(part);idx={v:i for i,v in enumerate(nodes)};out.append((nodes,dict(n=len(nodes),edges=[(idx[a],idx[b]) for a,b in t['edges'] if a in idx and b in idx],values=[t['values'][v] for v in nodes])))
    return out

def compose(t,pool=None):
    start=time.perf_counter_ns();parts=component_tasks(t);results=list(map(eliminate,[p for _,p in parts])) if pool is None else list(pool.map(eliminate,[p for _,p in parts]));assert all(a['status']=='exact' for a in results);x=[0]*t['n'];obj=0
    for (nodes,p),a in zip(parts,results):
        obj+=a['objective']
        for v,val in zip(nodes,a['assignment']):x[v]=val
    assert obj==verify(t,x);return dict(objective=obj,assignment=x,components=len(parts),ms=(time.perf_counter_ns()-start)/1e6)

def main():
    tasks=[t for t in load('tasks.json') if t['split']=='test'];p=load('router.json');cfg=load('routing.json')['thresholds'];r=[]
    def router(t,kind):
        s=time.perf_counter_ns();_,a=order(t,'fill');ok=a['eligible'];pr=1/(1+math.exp(-float(np.dot((np.array(features(t))-p['mean'])/p['scale'],p['coef'])+p['intercept']))) if kind=='learned' else None
        method='fill' if ok and (kind=='cap' or kind=='threshold' and a['cells']<=cfg['threshold'] or kind=='learned' and pr>=cfg['learned']) else 'milp';out=eliminate(t) if method=='fill' else mono(t);return dict(method=method,objective=out['objective'],status=out['status'],assignment=out['assignment'],ms=(time.perf_counter_ns()-s)/1e6)
    for t in tasks:
        methods=['milp','cap','learned','threshold'];random.Random(t['seed']).shuffle(methods);a={}
        for m in methods:
            z=mono(t) if m=='milp' else router(t,m);assert verify(t,z['assignment'])==z['objective'];a[m]=z
        r.append(dict(id=t['id'],family=t['family'],methods=a))
    comp=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for t in tasks:
            if t['family']!='disconnected':continue
            a=compose(t);b=compose(t,pool);assert a['objective']==b['objective']==eliminate(t)['objective'];comp.append(dict(id=t['id'],serial=a,threads=b))
    out=dict(records=r,components=comp,summary={m:dict(mean_ms=float(np.mean([a['methods'][m]['ms'] for a in r])),median_ms=float(np.median([a['methods'][m]['ms'] for a in r])),mean_objective=float(np.mean([a['methods'][m]['objective'] for a in r])),exact_dp=sum(a['methods'][m]['status']=='exact' for a in r),solver_optimal=sum(a['methods'][m]['status']=='solver_optimal' for a in r)) for m in ['milp','cap','learned','threshold']},component_summary={m:dict(mean_ms=float(np.mean([a[m]['ms'] for a in comp])),median_ms=float(np.median([a[m]['ms'] for a in comp]))) for m in ['serial','threads']});dump(RUN/'online.json',out);print(out['summary'],out['component_summary'])
if __name__=='__main__':main()
