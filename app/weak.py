"""Additional EB review evidence. Never supplies a correction coefficient."""
import numpy as np
from engine import H,fit

def check(a,b,p,P,mask):
    t,m,e=a[:,:3].T
    u,y,s=b[:,:3].T
    ok=mask.astype(bool)
    days,group,count=np.unique(np.floor(t),return_inverse=True,return_counts=True)
    mid=np.median(days)
    parts=[ok&(t<mid),ok&(t>=mid)]
    def skip(reason):
        return dict(lead=False,note=reason)
    if min(len(np.unique(group[i])) for i in parts)<35:
        return skip('Need 35 outside-eclipse nights in each half.')
    if len(np.unique(np.floor(u)))<70:
        return skip('Need 70 neighbour nights.')
    c=fit(H(u,P,10),10**(-.4*(y-np.median(y))),1/np.hypot(s,.01))
    c[0]=0
    z=np.stack([H(t+d*P,P,10)@c for d in [0,-.01,.01]],axis=1)
    if np.std(z[:,0])<.003:return skip('Neighbour template rms below 0.3%.')
    X=H(t,p,3)
    f=10**(-.4*(m-np.median(m)))
    w=1/(np.hypot(e,.01)*np.sqrt(count[group]))
    score=[];offset=[];peaks=[]
    for keep in parts:
        x=X[keep];h=w[keep];v=f[keep];q=z[keep]
        beta=fit(x,v,h)
        r=v-x@beta
        # Bounded residuals, nightly variance, same projection for all trial phases.
        scale=max(.003,1.4826*np.median(abs(r-np.median(r))))
        r=np.clip(r,-5*scale,5*scale)*h
        x=x*h[:,None];q=q*h[:,None]
        q-=x@np.linalg.lstsq(x,q,rcond=None)[0]
        norm=np.linalg.norm(q,axis=0)
        if min(norm)<1e-8:return skip('Neighbour template unresolved.')
        q/=norm
        g=group[keep]
        power=np.bincount(g,q[:,0]**2)
        peaks.append(float(power.max()))
        def sn(z):
            v=np.bincount(g,z*r)
            return float(v.sum()/max(np.linalg.norm(v),1e-10))
        score.append(sn(q[:,0]))
        offset.append([sn(q[:,0]-q[:,k]) for k in (1,2)])
    total=sum(score)/np.sqrt(2)
    phase=min(np.sum(offset,axis=0)/np.sqrt(2))
    peak=max(peaks)
    failures=[]
    if min(score)<2.2:failures.append('both halves need 2.2')
    if total<4.5:failures.append('combined score needs 4.5')
    if phase<0:failures.append('shifted template fits better')
    if peak>.18:failures.append('one night exceeds 18% of template power')
    note=f"Weak check {score[0]:.1f} / {score[1]:.1f}, combined {total:.1f}, shift margin {phase:+.2f}, peak night {100*peak:.1f}%. "
    return dict(lead=not failures,early=score[0],late=score[1],combined=float(total),margin=float(phase),peak=peak,
                note=note+(', '.join(failures)+'.' if failures else 'Repeated signal. Check an independent source before attribution.'))
