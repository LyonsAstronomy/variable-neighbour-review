"""Observed consistency checks. Never infer that a missing mode is absent on the target."""
from engine import H,fit,np

def regress(d,A):
    t,m,e=d[:,:3].T
    _,g,N=np.unique(np.floor(t),return_inverse=True,return_counts=True)
    if len(N)<40 or len(t)<3*A.shape[1] or np.linalg.cond(A)>1e5:
        raise ValueError('Insufficient independent coverage for the reliability fit.')
    w=1/(np.hypot(e,.01)*np.sqrt(N[g]))
    y=10**(-.4*(m-np.median(m)))
    b=fit(A,y,w)
    r=y-A@b
    wt=w**2*np.minimum(1,max(.001,4*np.median(abs(r)))/(abs(r)+1e-10))
    inv=np.linalg.pinv(A.T@(wt[:,None]*A))
    scores=np.zeros((len(N),len(b)))
    np.add.at(scores,g,(wt*r)[:,None]*A)
    v=scores@inv
    return b,v.T@v

def check(cfg,a,b,ref):
    p,P=float(cfg['p']),float(cfg['P'])
    n={'EB':10,'RR':8,'Cepheid':5}.get(cfg['kind'])
    if not n:raise ValueError('Periodic donor required.')
    U=H(b[:,0],P,n)
    donor,_=regress(b,U)
    donor[0]=0
    size=np.linalg.norm(donor)/np.sqrt(2)
    if size<1e-8:raise ValueError('Unmeasurable donor waveform.')
    donor/=size
    def measure(d):
        t=d[:,0]
        wave=H(t,P,n)@donor
        slope=((H(t+.001*P,P,n)-H(t-.001*P,P,n))@donor)/.002
        return regress(d,np.c_[H(t,p,12),wave,slope])
    c,S=measure(a);v,T=measure(ref)
    x,y=c[1:-2],v[1:-2]
    strength=np.linalg.norm(x)
    if min(strength,np.linalg.norm(y))<1e-7:raise ValueError('No common target variability to compare.')
    cosine=float(x@y/(strength*np.linalg.norm(y)))
    ratio=float(x@y/strength**2)
    tr,ta=ref[:,0],a[:,0]
    overlap=float(max(0,min(max(tr),max(ta))-max(min(tr),min(ta)))/max(np.ptp(ta),1e-10))
    # Fit the same target waveform independently in each half of the reference.
    gains=[]
    for part in np.array_split(ref[np.argsort(tr)],2):
        t=part[:,0]
        design=np.c_[np.ones(len(t)),H(t,p,12)[:,1:]@x,H(t,P,n)@donor]
        gains.append(float(regress(part,design)[0][1]))
    flags=[]
    if overlap<.5:flags.append('Less than half the target time span overlaps.')
    if cosine<.9:flags.append('Target shapes disagree.')
    if min(gains)<float(cfg['minimum']) or max(gains)>2*min(gains):flags.append('Target response is weak or unstable.')
    if np.sqrt(T[-2,-2])>.0025:flags.append('Reference projection is imprecise.')
    lag=error=None
    if c[-2]>3*np.sqrt(S[-2,-2]) and c[-2]>0:
        lag=float(c[-1]/c[-2])
        jac=np.array([-lag,1])/c[-2]
        error=float(np.sqrt(max(0,jac@S[-2:,-2:]@jac)))
    timing=lag is not None and abs(lag)<.006
    strict=timing and abs(lag)+1.645*error<.006
    return dict(shape_cosine=cosine,response=ratio,half_response=gains,overlap=overlap,
                control_pct=float(100*v[-2]),control_se_pct=float(100*np.sqrt(T[-2,-2])),
                lag=lag,lag_se=error,consistent=not flags,flags=flags,
                timing=timing,strict=strict,passed=bool(not flags and strict))
