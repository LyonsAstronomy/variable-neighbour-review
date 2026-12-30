"""Timing consistency for binary neighbours, with uncertainty clustered by night."""
from engine import H,np
from reliability import regress

def measure(a,b,p,P,mask):
    c,V=regress(b,H(b[:,0],P,10))
    c[0]=0
    size=np.linalg.norm(c)/np.sqrt(2)
    if size<1.e-6:raise ValueError('Neighbour amplitude too small.')
    # Phase derivative in cycles. Propagate a common phase shift of the donor.
    dc=np.zeros_like(c)
    freq=2*np.pi*np.arange(1,11)
    dc[1:11]=freq*c[11:];dc[11:]=-freq*c[1:11]
    donor_var=float(dc@V@dc)/(dc@dc)**2
    d=a[mask.astype(bool)]
    t=d[:,0]
    A=H(t,P,10)
    r,S=regress(d,np.c_[H(t,p,3),A@c/size,A@dc/size])
    gain,slope=r[-2:]
    if gain<=1.e-7:raise ValueError('No positive fitted response.')
    lag=slope/gain
    grad=np.array([-lag,1])/gain
    se=np.sqrt(max(0,float(grad@S[-2:,-2:]@grad)+donor_var))
    if not np.isfinite(lag+se):raise ValueError('Unmeasurable phase.')
    return float(lag),float(se)
