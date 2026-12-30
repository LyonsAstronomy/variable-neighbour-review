from numeric import channel,safe,choose,np
def evaluate(a,b,c,d,p,ep,P):
    cut=np.quantile(np.unique(np.floor(a[:,0])),.8)
    r=channel(a,p,ep,b,P,cut,0,'control',0)
    u=channel(c,p,ep,d,P,cut,0,'control',0,scale=.35)
    if r is None or u is None:raise ValueError('Insufficient coverage for the two-band timing check')
    flags=dict(verified=True,ambiguous=False)
    v,reason=safe(r,u,**flags)
    return dict(red=bool(r['previous']),combined=bool(choose(r,u,**flags)),guard=bool(v),reason=reason,
        red_lag=r['dt'] if r['amp']>0 else None,blue_lag=u['dt'] if u['amp']>0 else None,blue_support=bool(u['strong'] and u['eligible']))
