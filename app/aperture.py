"""Calibrate translation on the other period. Estimate variable light in a specified aperture."""
from spatial import np,localize
from scipy.optimize import least_squares,nnls
import hashlib,io,csv
from pathlib import Path

def companion(file):
    return Path(str(file)+'.aperture.csv')

def mask_for(path,clock,xy):
    side=companion(path)
    if side.exists():
        raw=side.read_bytes()
        rows=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
        if rows.fieldnames!=['x','y','weight']:raise ValueError('Aperture CSV requires x,y,weight.')
        points={}
        for row in rows:
            key=int(row['x']),int(row['y'])
            val=float(row['weight'])
            if key in points or not 0<val<=1:raise ValueError('Need unique aperture pixels and weights in (0,1].')
            points[key]=val
        meta=dict(source='Custom',path=str(side),sha256=hashlib.sha256(raw).hexdigest())
    else:
        points={tuple(v):1. for v in clock.get('mask',[])}
        meta=dict(source='FITS' if points else 'Missing')
    if not points or not points.keys()<=set(map(tuple,xy)):
        return None,dict(meta,problem='Missing or incomplete aperture on usable pixels.')
    return np.array([points.get(tuple(k),0.) for k in xy]),meta

def psf(xy,c,w):
    r=np.sum((xy-c)**2,axis=1)
    return (1+r/w**2)**-3

def anchor(xy,pos,half,weak=False):
    y=np.array(half['map'])
    if half['snr']<(3 if weak else 5) or y.max()<=0:return None
    y=y/y.max()
    def model(v):return v[3]*psf(xy,pos+v[:2],v[2])
    fit=least_squares(lambda v:model(v)-y,[0,0,1.35,1.1],
                      bounds=([-.95,-.95,.72,.05],[.95,.95,2.4,4]),max_nfev=25)
    if not fit.success or np.linalg.norm(fit.fun)>(.40 if weak else .25)*np.linalg.norm(y) or np.linalg.norm(fit.x[:2])>.9:return None
    return fit.x[:3]

def analyse_pixels(t,F,xy,ab,P,p,mask):
    base=measure(t,F,xy,ab,P,p,mask,6)
    if mask is not None and p and 'local_fits' not in base and base['state'] not in ('Target','Mixed') and base['separation_px']>=.75:
        trial=measure(t,F,xy,ab,P,p,mask,3)
        if 'local_fits' in trial:
            base['_fallback']=trial
    return base

def measure(t,F,xy,ab,P,p,mask,order):
    old=localize(t,F,xy,ab,P,p,order)
    old['original']=old['state']
    old['initial_positions']=ab.tolist()
    old['aperture']=[] if mask is None else mask.tolist()
    def stop(reason):
        if old['state']=='Neighbour':old['state']='Inconclusive'
        old['reason']=reason
        return old
    if mask is None:return stop('No complete extraction mask. Localisation only.')
    if not p or len(old['halves'])!=2:return stop('No independent target-period calibration available.')
    proj=localize(t,F,xy,ab[::-1],p,P,order)
    fits=[anchor(xy,ab[0],h) for h in proj['halves']]
    soft=[v if v is not None else anchor(xy,ab[0],h,True) for v,h in zip(fits,proj['halves'])]
    if len(soft)==2 and all(v is not None for v in soft):
        old['_maps']=[np.asarray(h['map']) for h in proj['halves']]
        old['local_fits']=np.array(soft).tolist()
        old['median_flux']=float(np.median(F@mask))
    if len(fits)!=2 or any(x is None for x in fits):
        return stop('Target-period image is too weak or poorly fitted.')
    spread=float(np.linalg.norm(fits[0][:2]-fits[1][:2]))
    if spread>.20 or abs(fits[0][2]-fits[1][2])>.35:return stop('Pointing or profile changed between halves.')
    return project(old,fits,xy,ab,mask,old['median_flux'],spread)

def project(old,fits,xy,ab,mask,median,spread,coef=None):
    old['_cal']=fits
    def stop(reason):
        if old['state']=='Neighbour':old['state']='Inconclusive'
        old['reason']=reason
        return old
    delta=np.mean(fits,axis=0)
    old.update(offset=delta[:2].tolist(),drift=spread,width=float(delta[2]),positions=(ab+delta[:2]).tolist())
    if not np.isfinite(median) or median<=0:return stop('Need positive median aperture flux.')
    states=[];values=[]
    for i,half in enumerate(old['halves']):
        cal=fits[1-i]
        centers=ab+cal[:2]
        M=np.column_stack([psf(xy,s,cal[2]) for s in centers])
        if coef is not None:
            from detector import response
            M=np.column_stack([response(xy,s,cal[2],coef) for s in centers])
        throughput=mask@M/M.sum(0)
        if min(throughput)<.025 or np.linalg.cond(M)>6:return stop('Insufficient model light in aperture or ill-conditioned profiles.')
        y=np.asarray(half['map'])
        coeff=nnls(M,y)[0]
        signal=(mask@M)*coeff/median
        total=signal.sum()
        share=float(signal[0]/total) if total>0 else 1.
        residual=float(np.linalg.norm(y-M@coeff)/max(np.linalg.norm(y),1e-12))
        closure=float(abs(mask@y/median-total)/max(total,1e-12))
        state='Unclear'
        if half['snr']>=4 and residual<.30 and total>.0005 and closure<.30:
            state='Neighbour' if share<.15 else 'Target' if share>.85 else 'Mixed'
        half.update(throughput=throughput.tolist(),target_share=share,neighbour_pct=float(100*signal[1]),
                    residual=residual,closure=closure,aperture_state=state)
        states.append(state);values.append(float(signal[1]))
    old['estimate_pct']=50*sum(values)
    if 'Mixed' in states or 'Target' in states:
        old.update(state='Target' if states==['Target']*2 else 'Mixed',reason='Target contribution to aperture signal.')
    elif states==['Neighbour']*2 and min(values)>.5*max(values):
        old.update(state='Neighbour',reason='Calibrated neighbour dominates both aperture projections.')
    else:return stop('Aperture signal is weak, variable or poorly fitted.')
    return old

def calibrate(series):
    """Borrow only from disjoint strong epochs. Never chain borrowed solutions."""
    import copy
    strong=[r for r in series if 'offset' in r and 'borrowed' not in r]
    for r in series:
        weak=r.pop('_fallback',None)
        src=weak or r
        if 'offset' in r or 'local_fits' not in src or r['state'] in ('Target','Mixed'):continue
        fits=np.array(src['local_fits'])
        drift=np.linalg.norm(fits[0,:2]-fits[1,:2])
        if drift>.30 or abs(fits[0,2]-fits[1,2])>.45:continue
        peers=[s for s in strong if r.get('detector') and r['detector']==s.get('detector')
               and (s['last']<r['first'] or r['last']<s['first'])]
        if not peers:continue
        prior=np.array([[*s['offset'],s['width']] for s in peers])
        mid=np.median(prior,axis=0)
        if max(np.linalg.norm(prior[:,:2]-mid[:2],axis=1))>.25:continue
        if max(np.linalg.norm(fits[:,:2]-mid[:2],axis=1))>.35 or max(abs(fits[:,2]-mid[2]))>.45:continue
        trial=project(copy.deepcopy(src),.75*fits+.25*mid,np.array(r['xy']),np.array(r['initial_positions']),
                      np.array(r['aperture']),src['median_flux'],float(drift))
        trial['order']=3 if weak else 6
        trial['single_state']=r['state']
        trial['borrowed']=[s['first'] for s in peers]
        r.update(trial)
    from detector import apply
    return apply(series)
