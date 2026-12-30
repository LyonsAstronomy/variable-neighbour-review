"""Advisory only. Never change the epoch or the model."""
import numpy as np
def split_check(t,m,e,phase):
    x=(phase+.5)%1-.5
    days=np.floor(t)
    mid=np.median(days)
    def peak(sub):
        core=sub&(abs(x)<.03)
        if np.unique(days[core]).size<4:return
        def value(mask):
            u,g=np.unique(days[mask],return_inverse=True)
            if len(u)<3:return
            mags=m[mask]
            return float(np.median(mags if len(u)==len(mags) else [np.median(mags[g==i]) for i in range(len(u))]))
        center=value(core)
        bins=[]
        for i in range(-9,10):
            y=value(sub&(x>=(i-1)/100)&(x<(i+1)/100))
            if y is not None:bins.append((y,i/100))
        if len(bins)<11:return
        y,p=max(bins,key=lambda a:a[0])
        return p,y-center
    fits=[peak(sub) for sub in (days<mid,days>=mid)]
    if None in fits:return dict(state='Sparse',note='Insufficient phase coverage to check alignment.')
    (a,da),(b,db)=fits
    threshold=max(.015,1.5*float(np.median(e)))
    flag=abs(a)>.03 and abs(b)>.03 and min(da,db)>threshold
    state='Offset' if flag and a*b>0 else 'Drift' if flag else 'No flag'
    note=f'Check eclipse timing before using the depth. Early and late faintest bins {a:+.2f}, {b:+.2f} cycles.' if flag else ''
    return dict(state=state,note=note,early=a,late=b,contrast=[da,db],threshold=threshold)

def check(t,m,e,phase):
    result=split_check(t,m,e,phase)
    if result['state'] in ('Offset','Drift'):return result
    x=(phase+.5)%1-.5
    days=np.floor(t)
    def level(mask):
        u,g=np.unique(days[mask],return_inverse=True)
        if len(u)<5:return None
        values=m[mask]
        if len(u)!=len(values):
            values=np.array([np.median(v) for v in np.split(values[np.argsort(g)],np.cumsum(np.bincount(g.ravel()))[:-1])])
        return float(np.median(values))
    center=level(abs(x)<.03)
    samples=[]
    if center is not None:
        for loc in (-.08,-.06,-.04,.04,.06,.08):
            y=level(abs(x-loc)<.02)
            if y is not None:samples.append((y-center,loc))
    threshold=max(.04,2*float(np.median(e)))
    if samples and max(samples)[0]>threshold:
        contrast,loc=max(samples)
        result.update(split_state=result['state'],state='Possible',pooled_phase=loc,
                      pooled_contrast=contrast,pooled_threshold=threshold,
                      note=f'Possible timing offset near {loc:+.2f} cycles using all dates. Check the epoch before relying on the depth.')
    elif result['state']=='Sparse':
        result['note']='Too few observing days to verify eclipse alignment. Check the phase plot.'
    return result
