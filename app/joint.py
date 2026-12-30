"""Diagnostic only. Fit all neighbour templates against the same target residuals."""
from analysis_v3 import load,np
from engine import H,fit
from scipy.optimize import nnls
from pathlib import Path
import math
def compare(jobs,key):
    cfg=jobs[key]
    target=Path(cfg['target'])
    group=[(k,v) for k,v in jobs.items() if Path(v['target'])==target]
    if len(group)<2:raise ValueError('This target has only one listed neighbour.')
    if len(group)>40:raise ValueError('Check the field manually before fitting over 40 neighbours.')
    a,digest,meta=load(target)
    t,m,e=a[:,:3].T;f=10**(-.4*(m-np.median(m)))
    p,ep,phase=map(float,[cfg['p'],cfg['ep'],cfg['phase']])
    if not (p>0 and 0<phase<1 and np.isfinite(p+ep)):raise ValueError('Invalid target orbit.')
    x=(t-ep)/p
    ok=(abs((x+.5)%1-.5)>.13)&(abs((x-phase+.5)%1-.5)>.13)
    dates,g,N=np.unique(np.floor(t),return_inverse=True,return_counts=True)
    tr=ok&(t<np.quantile(dates,.65));te=ok&~tr
    if min(len(np.unique(g[v])) for v in [tr,te])<25:raise ValueError('Insufficient out-of-eclipse nights.')
    seen={digest};profiles=[];labels=[]
    tags={k:{meta[k]}-{'' ,'unknown'} for k in ('band','time')}
    for k,row in group:
        if [float(row[z]) for z in ('p','ep','phase')]!=[p,ep,phase]:raise ValueError('Conflicting target orbits.')
        n={'EB':16,'RR':8,'Cepheid':5}.get(row['kind'])
        P=float(row['P'])
        if not n or not (math.isfinite(P) and P>0 and .6<=float(row['sep'])<=10):raise ValueError('Need periodic neighbours with valid separation and periods.')
        b,sig,info=load(row['donor'])
        for z in tags:
            if info[z] not in ('','unknown'):tags[z].add(info[z])
            if len(tags[z])>1:raise ValueError('Incompatible '+z+' in group.')
        if sig in seen:raise ValueError('Repeated photometry in group.')
        seen.add(sig)
        u,y,s=b[:,:3].T
        if np.diff(np.sort(np.r_[0,(u/P)%1,1])).max()>.09:raise ValueError('Sparse neighbour coverage for '+k)
        if min(abs(i/p-j/P) for i in range(1,16) for j in range(1,16))*np.ptp(t)<2:
            raise ValueError('Unresolved target harmonic for '+k)
        co=fit(H(u,P,n),10**(-.4*(y-np.median(y))),1/np.hypot(s,.01))
        co[0]=0
        scale=np.linalg.norm(co)/np.sqrt(2)
        if scale<1e-10:raise ValueError('Flat neighbour template.')
        profiles.append(H(t,P,n)@co/scale);labels.append(k)
    W=1/(np.hypot(e,.01)*np.sqrt(N[g]))
    X=H(t,p,3);Z=np.column_stack(profiles)
    def project(y):
        return np.linalg.lstsq(X[tr]*W[tr,None],y[tr]*W[tr,None],rcond=None)[0]
    R=Z-X@project(Z)
    if np.linalg.cond(R[tr]*W[tr,None])>30 or np.min(np.std(R[tr],axis=0))<.3:
        raise ValueError('Templates are poorly separated. Withhold attribution.')
    def assess(idx):
        b=np.zeros(len(group))
        if idx:
            b[idx]=nnls(R[tr][:,idx]*W[tr,None],(f-X@project(f[:,None]).ravel())[tr]*W[tr])[0]
        y=f-Z@b
        err=y-X@project(y[:,None]).ravel()
        return np.sqrt(np.average(err[te]**2,weights=W[te]**2)),b
    ix=list(range(len(group)));base,_=assess([]);rms,b=assess(ix)
    if base<1e-10:raise ValueError('No measurable baseline scatter.')
    return [dict(pair=k,standalone_gain=100*(1-assess([i])[0]/base),joint_gain=100*(1-rms/base),
                 unique_gain=100*(assess([j for j in ix if i!=j])[0]-rms)/base,
                 amplitude_pct=100*b[i],test_nights=len(np.unique(g[te]))) for i,k in enumerate(labels)]
