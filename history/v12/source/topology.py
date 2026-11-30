"""Finite Rips H0/H1 over GF(2), using all triangles."""
import itertools
import numpy as np

def persistence(points):
    x=np.asarray(points,dtype=float)
    if x.ndim!=2 or not 1<=len(x)<=16 or not np.isfinite(x).all():raise ValueError('invalid cloud')
    n=len(x);d=np.linalg.norm(x[:,None,:]-x[None,:,:],axis=2)
    simplices=[(0.,0,(i,)) for i in range(n)]
    for k in (2,3):
        simplices.extend((max(d[i,j] for i,j in itertools.combinations(s,2)),k-1,s) for s in itertools.combinations(range(n),k))
    simplices.sort();ids={s:i for i,(_,_,s) in enumerate(simplices)};pivots={};births=set();bars={0:[],1:[]}
    for i,(death,dim,s) in enumerate(simplices):
        col=0
        if dim:
            for face in itertools.combinations(s,dim):col ^= 1<<ids[face]
        while col:
            low=col.bit_length()-1
            if low not in pivots:break
            col ^= pivots[low]
        if not col:births.add(i);continue
        low=col.bit_length()-1;pivots[low]=col
        birth,bd,_=simplices[low];births.remove(low)
        if bd in bars and death>birth+1e-10:bars[bd].append((float(birth),float(death)))
    assert sum(simplices[i][1]==0 for i in births)==1 and not any(simplices[i][1]==1 for i in births)
    return bars

def features(points):
    b=persistence(points);out=[]
    for k in (0,1):
        lengths=[d-a for a,d in b[k]];out.extend([len(lengths),sum(lengths),max(lengths,default=0.)])
    return out
