import time,random,json
import numpy as np
import torch
from monotone import *

def run():
    torch.set_num_threads(1);ts=json.loads((P/'tasks.json').read_text());m=Net('bellman');m.load_state_dict(torch.load(P/'11_bellman.pt',weights_only=True));rows=[]
    for split,l in ts.items():
        if split.startswith('train') or split=='val':continue
        for t in l:
            a=adjacency(t);g=t['goal'];d=bfs(a,g);starts=random.Random(t['id']).sample([u for u in range(len(a)) if u!=g],C['queries']);queries=[dict(t,start=s) for s in starts]
            # Time graph-goal preparation and every query; adjacency construction and model loading excluded.
            for method in ['fresh_bfs','cached_bfs','cached_landmark_cap','cached_neural_combined']:
                st=time.perf_counter();paths=[];ex=[];prep=0
                if method=='cached_bfs':dd=bfs(a,g)
                if method in ['cached_landmark_cap','cached_neural_combined']:
                    cap,_=partial(a,g,C['search_depth']);lh=lower(landmarks(a),g);h=[max(x,y) for x,y in zip(cap,lh)]
                    if method=='cached_neural_combined':
                        # Build inference tensors without computing any full-BFS training label.
                        n=len(a);aa=torch.zeros(1,n,n);x=torch.zeros(1,n,2);x[0,g,0]=1
                        for u,v in t['edges']:aa[0,u,v]=aa[0,v,u]=1
                        x[0,:,1]=aa[0].sum(-1)/8;caps={k:torch.tensor([partial(a,g,k)[0]],dtype=torch.float32) for k in range(1,C['search_depth']+1)}
                        with torch.no_grad():p=m(x,aa,caps,[C['search_depth']])[C['search_depth']][0].tolist()
                        h=[max(x,y) for x,y in zip(h,certified(t,a,p))]
                prep=time.perf_counter()-st
                for q in queries:
                    if method=='fresh_bfs':p=exact_path(q,a,bfs(a,g));e=[]
                    elif method=='cached_bfs':p=exact_path(q,a,dd);e=[]
                    else:p,e=astar(q,a,h,C['search_budget'])
                    paths.append(p);ex.append(e)
                elapsed=time.perf_counter()-st
                for s,p in zip(starts,paths):
                    if p:assert p[0]==s and p[-1]==g and len(p)-1==d[s] and all(v in a[u] for u,v in zip(p,p[1:]))
                rows.append(dict(id=t['id'],split=split,method=method,starts=starts,paths=paths,expanded=ex,prep_seconds=prep,seconds=elapsed))
    summary={}
    for method in sorted({r['method'] for r in rows}):
        q=[r for r in rows if r['method']==method];summary[method]={'success':sum(bool(p) for r in q for p in r['paths'])/(len(q)*C['queries']),'mean_batch_ms':float(np.mean([r['seconds']*1000 for r in q])),'mean_prep_ms':float(np.mean([r['prep_seconds']*1000 for r in q])),'mean_expansions':sum(len(e) for r in q for e in r['expanded'])/(len(q)*C['queries'])}
    dump(P/'multiquery.json',dict(summary=summary,rows=rows));print(summary)
if __name__=='__main__':run()
