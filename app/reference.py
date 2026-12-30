"""One-sided reserve for a separately resolved, phase-stable target."""
import numpy as np
from engine import H,fit

def limit(base,control,error,minimum):
    if not np.isfinite([base,control,error,minimum]).all() or error<0 or not .1<=minimum<=1:
        raise ValueError('Check the reference response bound (0.10 to 1.00).')
    reserve=max(0.,control+1.645*error)/minimum
    left=base-reserve
    if error>.0025:return 0.,reserve,'Control uncertainty exceeds 0.25 percentage point.'
    if left<=.005:return 0.,reserve,'At most 0.5% RMS remains after protecting the target.'
    return left,reserve,''

def restrict(cfg,z,b,ref):
    if cfg['kind']=='LPV':raise ValueError('Reference assistance requires a periodic neighbour.')
    if len(ref)<150:raise ValueError('Need 150 or more reference observations.')
    p,P=float(cfg['p']),float(cfg['P'])
    t,m,e=ref[:,:3].T
    if np.ptp(t)<4*max(p,P) or len(np.unique(np.floor(t)))<50:
        raise ValueError('Reference needs 50 nights and four cycles of both periods.')
    if any(np.diff(np.sort(np.r_[0,(t/u)%1,1])).max()>.09 for u in (p,P)):
        raise ValueError('Insufficient reference phase coverage.')
    n={'RR':8,'EB':16,'Cepheid':5}[cfg['kind']]
    u,y,s=b[:,:3].T
    c=fit(H(u,P,n),10**(-.4*(y-np.median(y))),1/np.hypot(s,.01))
    c[0]=0
    norm=np.linalg.norm(c)/np.sqrt(2)
    if norm<1e-10:raise ValueError('Flat neighbour template.')
    c/=norm
    A=np.c_[H(t,p,12),H(t,P,n)@c]
    if np.linalg.cond(A)>1e4:raise ValueError('Reference fit is poorly constrained.')
    f=10**(-.4*(m-np.median(m)))
    days,g,N=np.unique(np.floor(t),return_inverse=True,return_counts=True)
    w=1/(np.hypot(e,.01)*np.sqrt(N[g]))
    coef=fit(A,f,w);r=f-A@coef
    wt=w*w*np.minimum(1,max(.001,4*np.median(abs(r)))/(abs(r)+1e-10))
    influence=A@np.linalg.pinv(A.T@(wt[:,None]*A))[:,-1]
    err=float(np.linalg.norm(np.bincount(g,weights=influence*r*wt)))
    template=H(z[:,0],P,n)@c
    base=float(template@z[:,5]/(template@template))
    minimum=float(cfg['minimum'])
    left,reserve,why=limit(base,float(coef[-1]),err,minimum)
    out=z.copy()
    raw=10**(-.4*(z[:,1]-np.median(z[:,1])))
    removed=left*template
    corrected=raw-removed
    if min(corrected)<=0:raise ValueError('Nonpositive preview flux.')
    out[:,3]=z[:,1]-2.5*np.log10(corrected/raw)
    out[:,4]=z[:,2]*raw/corrected
    out[:,5]=removed
    return dict(nights=len(days),minimum=minimum,standard_pct=100*base,control_pct=100*float(coef[-1]),
                error_pct=100*err,reserved_pct=100*reserve,proposed_pct=100*left,hold=why),out
