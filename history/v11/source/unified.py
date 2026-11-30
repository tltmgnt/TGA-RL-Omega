"""Versioned common interface for finite grid and Horn-logic tasks."""
import collections as C, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'legacy'))
import engine
A=((0,-1),(1,0),(0,1),(-1,0))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def load():
    data=[]
    for domain in ('grid','horn'):
        for split,tasks in json.loads((ROOT/'source'/f'{domain}.json').read_text()).items():
            for t in tasks:
                f=digest(sorted(t['blocked'])) if domain=='grid' else digest({'n':t['n'],'facts':t['facts'],'rules':sorted(t['rules'])})
                data.append(dict(version='tga-task/v1',domain=domain,split=split,task_id=digest([domain,t]),fingerprint=f,task=t))
    if len({(r['domain'],r['fingerprint']) for r in data})!=len(data):raise ValueError('duplicate fingerprint')
    return data
class Env:
    def __init__(self,row):
        self.t=row['task'];self.domain=row['domain'];self.actions=[];self.status='unknown';self.done=False
        if self.domain=='grid':
            self.pos=tuple(self.t['start']);self.goal=tuple(self.t['goal']);self.block={tuple(x) for x in self.t['blocked']};self.visited={self.pos};self.cap=50
        else:
            self.known=set(self.t['facts']);self.dist=engine.old.cone_dist(self.t);self.cap=min(96,self.t['n']);self.rules=self.t['rules'];self.ids=[i for i,(p,h) in enumerate(self.rules) if h in self.dist];self.pending={};self.users=C.defaultdict(list);self.ready=set()
            for i in self.ids:
                p,h=self.rules[i];missing=set(p)-self.known;self.pending[i]=len(missing)
                for x in missing:self.users[x].append(i)
                if not missing and h not in self.known:self.ready.add(i)
        self.finish()
    def move(self,a):
        dx,dy=A[a];return self.pos[0]+dx,self.pos[1]+dy
    def legal(self):
        if self.done:return []
        if self.domain=='grid':return [i for i in range(4) if all(0<=x<7 for x in self.move(i)) and self.move(i) not in self.block]
        return sorted(self.ready)
    def finish(self):
        if self.domain=='grid':
            if self.pos==self.goal:self.status='solved';self.done=True
        else:
            if self.t['goal'] in self.known:self.status='proved';self.done=True
            elif not self.ready:self.status='refuted';self.done=True
        if len(self.actions)>=self.cap:self.done=True
    def step(self,a):
        if type(a)!=int or a not in self.legal():raise ValueError('illegal action')
        self.actions.append(a)
        if self.domain=='grid':self.pos=self.move(a);self.visited.add(self.pos)
        else:
            p,h=self.rules[a];self.known.add(h)
            for j in self.users[h]:
                self.pending[j]-=1
                if self.pending[j]==0 and self.rules[j][1] not in self.known:self.ready.add(j)
            self.ready={j for j in self.ready if self.rules[j][1] not in self.known}
        self.finish();return -.01+float(self.done and self.status!='unknown')
    def candidates(self):
        ids=self.legal();features=[]
        for i in ids:
            if self.domain=='grid':
                x,y=self.move(i);gx,gy=self.goal;d=abs(gx-x)+abs(gy-y);old=abs(gx-self.pos[0])+abs(gy-self.pos[1]);features.append([1,0,1/(1+d),float(d<old),float((x,y)==self.goal),float((x,y) not in self.visited),len(ids)/4,(gx-x)/6,(gy-y)/6,len(self.actions)/self.cap])
            else:
                p,h=self.rules[i];features.append([0,1,1/(1+self.dist[h]),0,float(h==self.t['goal']),1,len(ids)/max(1,len(self.rules)),len(p)/3,len(self.known)/self.t['n'],len(self.actions)/self.cap])
        return ids,features
    def result(self):
        cert=self.actions[:] if self.status in ('solved','proved') else sorted(self.known|(set(range(self.t['n']))-set(self.dist))) if self.status=='refuted' else None
        return dict(status=self.status,actions=self.actions[:],certificate=cert)
def distances(t):
    goal=tuple(t['goal']);b={tuple(x) for x in t['blocked']};d={goal:0};q=C.deque([goal])
    while q:
        x,y=q.popleft()
        for dx,dy in A:
            z=(x+dx,y+dy)
            if all(0<=v<7 for v in z) and z not in b and z not in d:d[z]=d[x,y]+1;q.append(z)
    return d
def teacher(row):
    e=Env(row);examples=[]
    if e.domain=='grid':d=distances(e.t)
    else:seq=iter(engine.search(e.t,e.cap,'indexed')['steps'])
    while not e.done:
        ids,x=e.candidates();a=min(ids,key=lambda a:(d[e.move(a)],a)) if e.domain=='grid' else next(seq)
        examples.append(dict(actions=ids,features=x,target=ids.index(a)));e.step(a)
    r=e.result();verify(row,r);return examples,r
def verify(row,r):
    """Separate certificate replay, no call to environment or indexed search."""
    t=row['task'];actions=r['actions'];status=r['status'];cert=r['certificate']
    def require(c):
        if not c:raise ValueError('invalid trajectory or certificate')
    if row['domain']=='grid':
        x,y=t['start'];goal=tuple(t['goal']);blocked={tuple(b) for b in t['blocked']};require(len(actions)<=50)
        for a in actions:
            require((x,y)!=goal and type(a)==int and 0<=a<4)
            if a==0:y-=1
            elif a==1:x+=1
            elif a==2:y+=1
            else:x-=1
            require(0<=x<7 and 0<=y<7 and (x,y) not in blocked)
        solved=(x,y)==goal;require(status==('solved' if solved else 'unknown') and (cert==actions if solved else cert is None and len(actions)==50))
    else:
        known=set(t['facts']);require(len(actions)<=min(96,t['n']))
        for a in actions:
            require(t['goal'] not in known and type(a)==int and 0<=a<len(t['rules']));p,h=t['rules'][a];require(all(x in known for x in p) and h not in known);known.add(h)
        if status=='proved':require(t['goal'] in known and cert==actions)
        elif status=='refuted':
            require(isinstance(cert,list) and all(type(x)==int for x in cert));m=set(cert);require(known<=m<=set(range(t['n'])) and t['goal'] not in m and all(h in m or any(x not in m for x in p) for p,h in t['rules']))
        else:require(status=='unknown' and cert is None and t['goal'] not in known and len(actions)==min(96,t['n']))
        closure=set(t['facts'])
        while True:
            nxt=closure|{h for p,h in t['rules'] if set(p)<=closure}
            if nxt==closure:break
            closure=nxt
        if status!='unknown':require((status=='proved')==(t['goal'] in closure))
    return True
def corpus(rows):
    out=[]
    for row in rows:
        if row['split']!='train':continue
        ex,r=teacher(row);out.append(dict(version='tga-demonstration/v1',task_id=row['task_id'],domain=row['domain'],source_digest=digest(row['task']),observations=ex,result=r))
    return out
