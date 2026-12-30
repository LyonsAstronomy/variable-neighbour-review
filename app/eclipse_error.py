"""Conditional depth repeatability with a common, fixed raw flux scale."""
import numpy as np
def uncertainty(z,core,outside):
    keep=core|outside
    day,g=np.unique(np.floor(z[keep,0]),return_inverse=True)
    g=g.ravel()
    c,o=core[keep],outside[keep]
    counts=[np.bincount(g[mask],minlength=len(day)) for mask in (c,o)]
    info=dict(core_days=int(np.count_nonzero(counts[0])),outside_days=int(np.count_nonzero(counts[1])))
    if info['core_days']<5 or info['outside_days']<10:
        return dict(info,warning='Too few distinct days for a depth error.')
    f=100*10**(-.4*(z[keep][:,[1,3]]-np.median(z[:,1])))
    def omit(mask,n):
        values=f[mask]
        sums=np.stack([np.bincount(g[mask],weights=y,minlength=len(day)) for y in values.T],axis=1)
        return (values.sum(0)-sums)/(len(values)-n[:,None])
    leave=omit(o,counts[1])-omit(c,counts[0])
    def se(x):return np.sqrt(len(day)-1)*np.std(x,axis=0)
    weights=o/o.sum()-c/c.sum()
    floor=np.linalg.norm(weights[:,None]*f*z[keep][:,[2,4]]*(np.log(10)*.4),axis=0)
    raw,preview=np.maximum(se(leave),floor)
    info.update(raw_se=float(raw),preview_se=float(preview),change_se=float(se(leave[:,1]-leave[:,0])))
    if min(info['core_days'],info['outside_days'])<10 or any(n.max()>.25*n.sum() for n in counts):
        info['warning']='Sparse or uneven eclipse sampling.'
    return info
def display(d):
    if 'raw_se' not in d:return d['warning']
    return f"Sampling error ±{d['raw_se']:.3f} → ±{d['preview_se']:.3f} pp. Fixed fit. "+d.get('warning','')
