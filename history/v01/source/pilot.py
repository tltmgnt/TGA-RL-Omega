#!/usr/bin/env python3
"""Synthetic graph-navigation experiment; standard library only."""
import argparse, collections, hashlib, json, random, statistics
from pathlib import Path
N=7; A=((0,-1),(1,0),(0,1),(-1,0)); GAMMA=.97; H=50

def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def distances(goal,b):
    d={goal:0}; q=collections.deque([goal])
    while q:
        x,y=q.popleft()
        for dx,dy in A:
            p=(x+dx,y+dy)
            if 0<=p[0]<N and 0<=p[1]<N and p not in b and p not in d:
                d[p]=d[x,y]+1; q.append(p)
    return d

def tasks(seed,count,density,seen):
    rng=random.Random(seed); out=[]
    while len(out)<count:
        b={(x,y) for x in range(N) for y in range(N) if rng.random()<density}
        free=sorted(set((x,y) for x in range(N) for y in range(N))-b)
        if len(free)<2: continue
        s,g=rng.sample(free,2); d=distances(g,b)
        if not 4<=d.get(s,0)<=25: continue
        key=digest(sorted(b))
        if key in seen: continue
        seen.add(key); r={'blocked':sorted(b),'start':s,'goal':g}; out.append(dict(r,id=digest(r)))
    return out

def runtime(t):
    b={tuple(x) for x in t['blocked']}; s=tuple(t['start']); g=tuple(t['goal'])
    return s,g,b,distances(g,b)
def move(p,a,b):
    dx,dy=A[a]; n=(p[0]+dx,p[1]+dy)
    return n if 0<=n[0]<N and 0<=n[1]<N and n not in b else p

def feature(p,g,b):
    bucket=lambda x:max(-2,min(2,x))
    return bucket(g[0]-p[0]),bucket(g[1]-p[1]),sum((move(p,a,b)!=p)<<a for a in range(4))

def demonstrations(train):
    for t in train:
        p,g,b,d=runtime(t); rows=[]
        while p!=g:
            a=next(a for a in range(4) if d.get(move(p,a,b),999)==d[p]-1)
            rows.append({'state':feature(p,g,b),'action':a}); p=move(p,a,b)
        yield {'task_id':t['id'],'steps':rows}

def initial_q(demos):
    counts=collections.defaultdict(lambda:[0]*4)
    for demo in demos:
        for step in demo['steps']: counts[tuple(step['state'])][step['action']]+=1
    return {k:[.15*c/sum(v) for c in v] for k,v in counts.items()}
def pick(q,f,rng,eps):
    if rng.random()<eps:return rng.randrange(4)
    v=q.get(f,[0.]*4); m=max(v)
    return rng.choice([i for i,x in enumerate(v) if x==m])
def phi(p,d): return -.06*d.get(p,N*N)
def train_policy(train,demos,seed,episodes,warm,shaped):
    rng=random.Random(seed); q=initial_q(demos) if warm else {}; steps=0; successes=0
    cached=[runtime(t) for t in train]
    for ep in range(episodes):
        p,g,b,d=rng.choice(cached); eps=max(.08,.65*(1-ep/episodes))
        for step in range(H):
            f=feature(p,g,b); a=pick(q,f,rng,eps); n=move(p,a,b)
            goal=n==g; terminal=goal or step==H-1
            base=1. if goal else -.10 if n==p else -.02
            reward=base+(GAMMA*(0. if terminal else phi(n,d))-phi(p,d) if shaped else 0.)
            target=reward+(0. if terminal else GAMMA*max(q.get(feature(n,g,b),[0.]*4)))
            v=q.setdefault(f,[0.]*4); v[a]+=.15*(target-v[a]); steps+=1; p=n
            if terminal:successes+=int(goal);break
    return q,{'episodes':episodes,'transitions':steps,'training_successes':successes}

def verify(task,actions,path):
    """Separate replay logic; no calls to move, feature or reward."""
    forbidden={tuple(x) for x in task['blocked']}; x,y=task['start']; positions=[(x,y)]; collisions=0
    if len(actions)>H or len(path)!=len(actions)+1:return False,False,0
    for i,a in enumerate(actions):
        if type(a) is not int or a not in (0,1,2,3):return False,False,0
        if a==0:nx,ny=x,y-1
        elif a==1:nx,ny=x+1,y
        elif a==2:nx,ny=x,y+1
        else:nx,ny=x-1,y
        if nx in range(N) and ny in range(N) and (nx,ny) not in forbidden:x,y=nx,ny
        else:collisions+=1
        positions.append((x,y))
        if (x,y)==tuple(task['goal']) and i!=len(actions)-1:return False,False,0
    valid=positions==[tuple(p) for p in path]
    return valid,valid and (x,y)==tuple(task['goal']),collisions

def evaluate(q,heldout,seed):
    rng=random.Random(seed); success=0; lengths=[]; ratios=[]; collisions=0; transitions=0; traces=[]
    for t in heldout:
        p,g,b,d=runtime(t); actions=[]; path=[p]
        for _ in range(H):
            a=pick(q,feature(p,g,b),rng,0.); p=move(p,a,b); actions.append(a); path.append(p)
            if p==g:break
        valid,won,c=verify(t,actions,path)
        if not valid:raise RuntimeError('replay mismatch')
        success+=int(won); collisions+=c; transitions+=len(actions)
        if won:lengths.append(len(actions));ratios.append(d[tuple(t['start'])]/len(actions))
        traces.append({'task_id':t['id'],'actions':actions,'path':path,'success':won})
    return {'tasks':len(heldout),'replayed':len(traces),'successes':success,'success_rate':success/len(heldout),'mean_success_steps':statistics.mean(lengths) if lengths else None,'mean_path_efficiency_successes':statistics.mean(ratios) if ratios else None,'collision_rate':collisions/transitions,'evaluation_transitions':transitions},traces

def run(output,episodes,seeds):
    output.mkdir(parents=True,exist_ok=False); seen=set()
    train=tasks(110,180,.18,seen); test=tasks(220,100,.18,seen); ood=tasks(330,100,.32,seen)
    corpus={'schema_version':1,'grid_size':N,'splits':{'train':train,'test':test,'ood':ood}}
    (output/'tasks.json').write_text(json.dumps(corpus,indent=2)+'\n')
    demos=list(demonstrations(train)); (output/'demonstrations.jsonl').write_text(''.join(canonical(d)+'\n' for d in demos))
    arms={'untrained':(False,False,False),'demonstration_only':(True,False,False),'rl':(False,False,True),'shaped_rl':(False,True,True),'demo_rl':(True,False,True),'demo_shaped_rl':(True,True,True)}
    records=[]
    with (output/'traces.jsonl').open('w') as f:
        for seed in seeds:
            for arm,(warm,shaped,learn) in arms.items():
                if learn:q,training=train_policy(train,demos,seed,episodes,warm,shaped)
                else:q=initial_q(demos) if warm else {};training={'episodes':0,'transitions':0,'training_successes':0}
                row={'arm':arm,'seed':seed,'training':training}
                for split,data in [('test',test),('ood',ood)]:
                    row[split],traces=evaluate(q,data,seed+9000)
                    for trace in traces:f.write(canonical(dict(trace,arm=arm,seed=seed,split=split))+'\n')
                records.append(row)
    summary={}
    for arm in arms:
        rows=[r for r in records if r['arm']==arm]; summary[arm]={}
        for split in ('test','ood'):
            v=[r[split]['success_rate'] for r in rows]; summary[arm][split]={'mean_success_rate':statistics.mean(v),'seed_sd':statistics.stdev(v) if len(v)>1 else None,'seed_rates':v}
        summary[arm]['mean_training_transitions']=statistics.mean(r['training']['transitions'] for r in rows)
    result={'schema_version':1,'corpus_sha256':digest(corpus),'episodes_per_rl_arm':episodes,'seeds':seeds,'horizon':H,'gamma':GAMMA,'demonstration_tasks':len(demos),'demonstration_actions':sum(len(x['steps']) for x in demos),'summary':summary,'runs':records}
    (output/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(summary,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--episodes',type=int,default=4000);p.add_argument('--seeds',type=int,nargs='+',default=[11,22,33]);a=p.parse_args()
    if a.episodes<=0:p.error('episodes must be positive')
    run(a.output,a.episodes,a.seeds)
