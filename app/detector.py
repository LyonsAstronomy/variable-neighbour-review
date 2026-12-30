"""Learn bounded PSF residuals from disjoint target-period maps on the same detector."""
import numpy as np
from copy import deepcopy
def basis(xy,c,w):
    x,y=((xy-c)/w).T
    r=x*x+y*y
    f=(1+r)**-3
    return np.column_stack((f,f*(x*x-y*y)/(1+r),f*2*x*y/(1+r)))
def response(xy,c,w,coef):
    B=basis(xy,c,w)
    return B[:,0]+np.clip(B[:,1:]@coef,-.35*B[:,0],.35*B[:,0])
def fit(r):
    coef=[]
    for cal,y in zip(r['local_fits'],r['_maps']):
        B=basis(np.asarray(r['xy']),np.asarray(r['initial_positions'][0])+cal[:2],cal[2])
        g=B.T@B
        p=np.linalg.solve(g+np.diag([0,.012,.012])*g[0,0],B.T@y)
        if p[0]<=0:return
        coef.append(p[1:]/p[0])
    if np.linalg.norm(coef[0]-coef[1])<.6:return np.mean(coef,axis=0)
def apply(series):
    from aperture import project
    bank=[(s,fit(s)) for s in series if 'offset' in s and not s.get('borrowed') and '_maps' in s]
    for r in series:
        r['circular']=r['state']
        if 'offset' not in r or not r.get('detector') or '_maps' not in r:continue
        peers=[v for s,v in bank if v is not None and r['detector']==s['detector'] and (r['last']<s['first'] or s['last']<r['first'])]
        if not peers:continue
        coef=np.median(peers,axis=0)
        xy=np.asarray(r['xy']);ab=np.asarray(r['initial_positions'])
        fits=np.asarray(r['_cal'])
        errors=[]
        for i,y in enumerate(r['_maps']):
            cal=fits[1-i]
            def err(v):
                f=response(xy,ab[0]+cal[:2],cal[2],v)
                return float(np.linalg.norm(y-f*(f@y)/(f@f))/np.linalg.norm(y))
            errors.append([err(np.zeros(2)),err(coef)])
        a,b=np.mean(errors,axis=0)
        r['psf_test']=dict(baseline=float(a),empirical=float(b),coeff=coef.tolist(),epochs=len(peers))
        if b>=.97*a or any(y>x*1.03 for x,y in errors):continue
        trial=deepcopy(r)
        trial['state']=r['original']
        project(trial,fits,xy,ab,np.asarray(r['aperture']),r['median_flux'],r['drift'],coef)
        r['psf_test']['alternative']=trial['state']
        r['psf_test']['estimate']=trial.get('estimate_pct')
    for r in series:
        r.pop('_maps',None);r.pop('_cal',None)
    return series
