import numpy as np
grid=np.arange(-40,41)*.005
centres=np.arange(-26,27)*.005
profiles=np.array([np.exp(-.5*((grid-c)/w)**2) for w in (.01,.02,.035,.055,.08) for c in centres])
def fit(t,m,e,x):
    mask=abs(x)<.2025
    x=x[mask];m=m[mask];day=np.floor(t[mask])
    if len(np.unique(day))<25:return None
    idx=np.round(x/.005).astype(int)+40
    key=day*100+idx
    if len(np.unique(key))<len(key):
        keys,g=np.unique(key,return_inverse=True)
        m=np.array([np.median(m[g==j]) for j in range(len(keys))])
        idx=(keys%100).astype(int)
    n=np.bincount(idx,minlength=81)
    if sum(n>0)<18:return None
    y=np.bincount(idx,weights=np.clip(m-np.median(m),-0.8,0.8),minlength=81)
    y-=n*y.sum()/n.sum()
    norm=(profiles**2@n)-(profiles@n)**2/n.sum()
    gain=(profiles@y)/np.sqrt(np.maximum(norm,1e-10))
    j=gain.argmax()
    p=centres[j%len(centres)]
    if gain[j]<5*np.median(e) or sum(n[abs(grid-p)<.025])<4:return None
    return p
def change(t,m,e,x,state):
    if state in ('Offset','Drift'):return 0,''
    possible=state=='Possible'
    if not possible:
        def median(q):
            a,g=np.unique(np.floor(t[q]),return_inverse=True)
            if len(a)<5:return None
            b=m[q]
            return np.median(b if len(a)==len(b) else [np.median(b[g==j]) for j in range(len(a))])
        c=median(abs(x)<.03)
        if c is None:return 0,''
        if not any((y:=median(abs(x-p)<.02)) is not None and y-c>max(.025,1.35*np.median(e)) for p in [-.08,-.06,-.04,.04,.06,.08]):return 0,''
    full=fit(t,m,e,x)
    if full is None:return 0,''
    a=np.floor(t)<np.median(np.floor(t))
    halves=[fit(t[q],m[q],e[q],x[q]) for q in (a,~a)]
    if None in halves:return 0,full
    if possible:return -int(abs(full)<=.015 and max(abs(np.array(halves)))<=.025),full
    return int(abs(full)>=.04 and min(np.sign(full)*np.array(halves))>=.025 and max(abs(np.array(halves)-full))<=.04),full
def hint(t,m,e,phase):
    ok,p=change(t,m,e,(phase+.5)%1-.5,'Sparse')
    return float(p) if ok and abs(p)>.05 else None
