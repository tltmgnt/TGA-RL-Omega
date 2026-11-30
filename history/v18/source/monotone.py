import json,time,random,collections,statistics
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from reference import generate,adjacency,bfs,greedy,certified,astar,digest,dump
P=Path('run');C=json.loads(Path('design.json').read_text());DEP=C['eval_depths']

def partial(a,g,k):
    # Monotone upper distances (infinity for unreached), bounded wavefront.
    d=[None]*len(a);d[g]=0;front=[g];visits=0
    for i in range(1,k+1):
        nxt=[]
        for u in front:
            visits+=1
            for v in a[u]:
                if d[v] is None:d[v]=i;nxt.append(v)
        front=nxt
        if not front:break
    return [k+1 if x is None else x for x in d],visits

class Bank:
    def __init__(self,ts,depths):
        n=ts[0]['n'];self.ts=ts;self.a=torch.zeros(len(ts),n,n);self.x=torch.zeros(len(ts),n,2);ds=[];self.cap={k:[] for k in range(1,max(depths)+1)}
        for i,t in enumerate(ts):
            a=adjacency(t);g=t['goal'];self.x[i,g,0]=1
            for u,v in t['edges']:self.a[i,u,v]=self.a[i,v,u]=1
            self.x[i,:,1]=self.a[i].sum(-1)/8;ds.append(bfs(a,g))
            # Features computed by bounded propagation, not by full BFS labels.
            d=[None]*n;d[g]=0;front=[g]
            for k in self.cap:
                nxt=[]
                for u in front:
                    for v in a[u]:
                        if d[v] is None:d[v]=k;nxt.append(v)
                front=nxt;self.cap[k].append([k+1 if z is None else z for z in d])
        self.d=torch.tensor(ds,dtype=torch.float32);self.cap={k:torch.tensor(v,dtype=torch.float32) for k,v in self.cap.items()}
class Net(nn.Module):
    def __init__(self,arm):
        super().__init__();self.arm=arm;self.inp=nn.Linear(2,24);self.msg=nn.Linear(51,24);self.norm=nn.LayerNorm(24);self.out=nn.Linear(24,1)
    def forward(self,x,a,cap,depths):
        h=F.gelu(self.inp(x));a=a/a.sum(-1,keepdim=True).clamp_min(1);out={}
        for k in range(1,max(depths)+1):
            c=cap[k] if self.arm=='bellman' else torch.zeros_like(cap[k]);h=self.norm(h+F.gelu(self.msg(torch.cat([h,torch.bmm(a,h),x,c.unsqueeze(-1)/12],-1))))
            if k in depths:
                p=F.softplus(self.out(h).squeeze(-1))*4
                if self.arm=='bellman':p=torch.where(c<=k,c,c+p)
                out[k]=p
        return out

def train(seed,arm,b):
    torch.manual_seed(seed);m=Net(arm);o=torch.optim.AdamW(m.parameters(),lr=.002);r=torch.Generator().manual_seed(seed+1);losses=[]
    for i in range(C['updates']):
        ix=torch.randint(len(b.ts),(C['batch'],),generator=r);x,a,d=b.x[ix],b.a[ix],b.d[ix];k=C['train_depths'][i%3];p=m(x,a,{j:b.cap[j][ix] for j in range(1,k+1)},[k])[k];opt=(a>0)&(d[:,None,:]==d[:,:,None]-1);y=opt.float()/opt.sum(-1,keepdim=True).clamp_min(1);logits=(-p[:,None,:].expand_as(a)).masked_fill(a==0,-1e6);loss=F.smooth_l1_loss(p,d)+.7*(-(y*logits.log_softmax(-1)).sum(-1)[d>0]).mean();o.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),1);o.step();losses.append(float(loss.detach()))
    return m,losses

@torch.no_grad()
def predict(m,ts,depths):
    b=Bank(ts,depths);out={k:[] for k in depths}
    for i in range(0,len(ts),4):
        v=m(b.x[i:i+4],b.a[i:i+4],{k:x[i:i+4] for k,x in b.cap.items()},depths)
        for k in depths:out[k]+=v[k].tolist()
    return out

def landmarks(a):
    ds=[bfs(a,0)]
    for _ in range(3):ds.append(bfs(a,max(range(len(a)),key=lambda i:min(d[i] for d in ds))))
    return ds

def lower(ds,g):return [max(abs(d[i]-d[g]) for d in ds) for i in range(len(ds[0]))]
def exact_path(t,a,d):
    p=[t['start']]
    while p[-1]!=t['goal']:p.append(min(v for v in a[p[-1]] if d[v]==d[p[-1]]-1))
    return p

def tasks():
    seen=set(json.loads(Path('previous_graphs.json').read_text()));spec=[('train_random',1801,60,32,'random'),('train_modular',1802,60,32,'modular'),('val',1803,24,32,'modular'),('random128',1804,24,128,'random'),('modular128',1805,24,128,'modular'),('chain256',1806,24,256,'chain'),('chain512',1807,24,512,'chain')];return {s:generate(z,c,n,f,seen) for s,z,c,n,f in spec}

def evaluate(m,seed,arm,ts,split):
    pred=predict(m,ts,DEP);rows=[]
    for i,t in enumerate(ts):
        a=adjacency(t);d=bfs(a,t['goal']);g=t['goal'];base=dict(id=t['id'],seed=seed,model=arm,split=split)
        def add(method,path,depth=0,expanded=None,mae=None):rows.append(dict(base,method=method,path=path,success=bool(path and path[-1]==g),depth=depth,expanded=expanded or [],mae=mae))
        for k in DEP:
            p=pred[k][i];cap,_=partial(a,g,k);add('neural'+str(k),greedy(t,a,p),k,mae=float(np.mean(np.abs(np.asarray(p)-d))));add('bellman'+str(k),greedy(t,a,cap),k,mae=float(np.mean(np.abs(np.asarray(cap)-d))))
        k=C['search_depth'];cap,_=partial(a,g,k);h=certified(t,a,pred[k][i]);lh=lower(landmarks(a),g);mix=[max(x,y,z) for x,y,z in zip(h,lh,cap)]
        for name,heur in [('zero',[0]*len(a)),('cap',cap),('landmark4',lh),('landmark_cap',[max(x,y) for x,y in zip(lh,cap)]),('learned_cap',[max(x,y) for x,y in zip(h,cap)]),('combined',mix)]:
            assert all(0<=x<=y+1e-8 for x,y in zip(heur,d)) and all(abs(heur[u]-heur[v])<=1+1e-8 for u,v in t['edges']);p,ex=astar(t,a,heur,C['search_budget']);add(name,p,k if name in ('cap','landmark_cap','learned_cap','combined') else 0,ex)
        add('exact',exact_path(t,a,d))
    return rows

def main():
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True);ts=tasks();dump(P/'tasks.json',ts);b=Bank(ts['train_random']+ts['train_modular'],C['train_depths']);rows=[];logs={}
    for seed in C['seeds']:
        for arm in C['arms']:
            m,loss=train(seed,arm,b);key=f'{seed}_{arm}';torch.save(m.state_dict(),P/f'{key}.pt');logs[key]=loss
            for split,l in ts.items():
                if not split.startswith('train'):rows+=evaluate(m,seed,arm,l,split)
            print(key,'loss',loss[-1],flush=True)
    with (P/'traces.jsonl').open('w') as f:
        for r in rows:f.write(json.dumps(r,separators=(',',':'))+'\n')
    summary={}
    for arm in C['arms']:
        summary[arm]={}
        for method in sorted({r['method'] for r in rows}):
            summary[arm][method]={}
            for split in [s for s in ts if not s.startswith('train')]+['test_all']:
                q=[r for r in rows if r['model']==arm and r['method']==method and (r['split']==split or split=='test_all' and r['split']!='val')];summary[arm][method][split]={'success':float(np.mean([r['success'] for r in q])),'expansions':float(np.mean([len(r['expanded']) for r in q])),'mae':float(np.mean([r['mae'] for r in q])) if q[0]['mae'] is not None else None}
    dump(P/'results.json',dict(summary=summary,training=logs,rows=len(rows),params=sum(p.numel() for p in m.parameters()),torch=torch.__version__,numpy=np.__version__))
if __name__=='__main__':main()
