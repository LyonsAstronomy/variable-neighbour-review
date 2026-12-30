"""Supervised localisation of periodic light in local Kepler and TESS pixel time series."""
import io,zipfile,gzip,hashlib
from pathlib import Path
from engine import H,np
LIMIT=160*1024**2
def coords(cfg):
    raw=cfg['positions'].replace(',',' ').split()
    if len(raw)!=4:raise ValueError('Enter target RA Dec and neighbour RA Dec in decimal degrees.')
    sky=np.array(raw,float).reshape(2,2)
    if not ((sky[:,0]>=0)&(sky[:,0]<360)&(abs(sky[:,1])<=90)).all():raise ValueError('Invalid coordinates.')
    ra,dec=np.deg2rad(sky.T)
    sep=7200*np.rad2deg(np.arcsin(np.sqrt(np.sin(np.diff(dec)[0]/2)**2+np.cos(dec).prod()*np.sin(np.diff(ra)[0]/2)**2)))
    if abs(sep-float(cfg['sep']))>max(.25,.05*sep):raise ValueError('Image coordinates disagree with the pair separation.')
    return sky
def read_cube(raw,sky,clock=None):
    from astropy.io import fits
    from astropy.wcs import WCS
    if len(raw)>LIMIT:raise ValueError('Use a smaller pixel cutout.')
    stream=io.BytesIO(raw)
    if raw.startswith(b'PK'):
        with zipfile.ZipFile(stream) as z:
            names=[n for n in z.namelist() if n.lower().endswith(('.fits','.fit'))]
            if len(names)!=1 or z.getinfo(names[0]).file_size>LIMIT:raise ValueError('Use a ZIP with one FITS cutout under 160 MiB.')
            stream=io.BytesIO(z.read(names[0]))
    elif raw.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=stream) as f:raw=f.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError('Image table exceeds 160 MiB.')
        stream=io.BytesIO(raw)
    with fits.open(stream,memmap=False) as hd:
        if clock is not None:
            hdr=hd[1].header
            zero=float(hdr['BJDREFI'])+float(hdr.get('BJDREFF',0))
            if not np.isfinite(zero) or hdr.get('TIMEUNIT','d').lower() not in ('d','day','days'):
                raise ValueError('Need a valid BJD time reference in days.')
            clock.update(zero=zero,mission=hd[0].header.get('TELESCOP','unknown'))
            ph=hd[0].header
            instrument=clock['mission'].upper()
            keys={'KEPLER':['CHANNEL'],'TESS':['CAMERA','CCD']}.get(instrument)
            if keys and all(ph.get(k) is not None for k in keys):
                clock['detector']='-'.join([instrument]+[str(ph[k]) for k in keys])
            if hd[2].name=='APERTURE' and hd[2].data is not None and hd[2].data.dtype.kind in 'iu':
                yy,xx=np.where((hd[2].data&2)!=0)
                clock['mask']=np.c_[xx,yy].tolist()
        if len(hd)<3 or not {'TIME','QUALITY','FLUX'}<=set(hd[1].columns.names):raise ValueError('Need a target-pixel time series with TIME, QUALITY, FLUX and aperture WCS.')
        w=WCS(hd[2].header).celestial
        if w.pixel_n_dim!=2:raise ValueError('Missing celestial aperture WCS.')
        pos=w.all_world2pix(sky,0,ra_dec_order=True)
        r=hd[1].data;t=np.asarray(r['TIME'],float);f=np.asarray(r['FLUX'],float)
        if f.ndim!=3:raise ValueError('Expected image-valued FLUX.')
        good=(r['QUALITY']==0)&np.isfinite(t)
        if good.sum()<200:raise ValueError('Fewer than 200 good image times.')
        reg=np.isfinite(f[good]).mean(0)>.95
        yy,xx=np.indices(reg.shape);xy=np.c_[xx[reg],yy[reg]]
        if not np.isfinite(pos).all() or len(xy)<6 or max(np.linalg.norm(xy-c,axis=1).min() for c in pos)>1:raise ValueError('Both positions need usable pixels in the cutout.')
        mask=np.minimum(*[np.linalg.norm(xy-c,axis=1) for c in pos])<=3.5
        xy=xy[mask];pix=f[:,reg][:,mask]
        good&=np.isfinite(pix).all(1)
        i=np.where(good)[0];i=i[np.argsort(t[i])]
        return t[i],pix[i],xy,pos
def localize(t,pix,xy,pos,P,p=None,order=6):
    sep=float(np.linalg.norm(pos[0]-pos[1]))
    report=dict(separation_px=sep,n=len(t),positions=pos.tolist(),xy=xy.tolist(),halves=[])
    def finish(state,reason):return dict(report,state=state,reason=reason)
    if sep<.75:return finish('Unresolved','Pair spans less than 0.75 pixel.')
    if len(t)<200 or np.ptp(t)<(8 if order==6 else 6)*P:return finish('Inconclusive','Need 200 frames and eight neighbour cycles.')
    if p and min(abs(i/P-j/p) for i in range(1,order+1) for j in range(1,order+1))*np.ptp(t)<2:
        return finish('Unresolved','Overlapping temporal harmonics.')
    d2=np.array([np.sum((xy-c)**2,axis=1) for c in pos])
    def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-14)
    profiles=np.exp(-d2[:,None,:]/(2*np.array([.50,.65,.80,1.,1.2])[None,:,None]**2))
    A,B=profiles/profiles.sum(axis=2,keepdims=True)
    templates=norm(np.stack([A,B,B+.25*A,B+.5*A,B+A,B+2*A,B+4*A]))
    region=d2.min(axis=0)<=1.6**2
    halves=[]
    for ix in np.array_split(np.arange(len(t)),2):
        u=t[ix];v=pix[ix]-np.median(pix[ix],axis=0)
        if np.ptp(u)<3*P:return finish('Inconclusive','Short time span in one half.')
        total=v[:,region].sum(1)
        mad=np.median(abs(total-np.median(total)))
        keep=abs(total-np.median(total))<=max(12*1.4826*mad,1e-10)
        u=u[keep];v=v[keep]
        if len(u)<90:return finish('Inconclusive','Insufficient frames after clipping.')
        X=H(u,p,order) if p else np.ones((len(u),1))
        X=np.c_[X,(u-u.mean())/np.ptp(u)]
        Z=H(u,P,order)[:,1:]
        if np.linalg.cond(np.c_[X,Z])>1000:return finish('Unresolved','Poor phase sampling.')
        Q=np.linalg.qr(X)[0]
        v-=Q@(Q.T@v);Z-=Q@(Q.T@Z)
        c=np.linalg.lstsq(Z,v[:,region].sum(1),rcond=None)[0]
        halves.append((u,v,Z,c))
    states=[]
    for i,(u,v,Z,c) in enumerate(halves):
        z=Z@halves[1-i][3];z/=max(np.std(z),1e-12)
        signal=z@v/max(z@z,1e-12)
        flux=v[:,region].sum(1);amp=signal[region].sum()
        terms=z*(flux-amp*z)
        day=np.unique(np.floor(u),return_inverse=True)[1]
        err=np.linalg.norm(np.bincount(day,weights=terms))/max(z@z,1e-12)
        sn=float(amp/max(err,1e-12))
        scores=(templates@norm(signal)).max(axis=1)
        target,donor=map(float,scores[:2]);mix=float(max(scores[2:]))
        peak=int(signal.argmax())
        state='Unclear'
        if sn>=4 and len(np.unique(day))>=6:
            if donor>=.90 and donor>max(target,mix) and d2[1,peak]<d2[0,peak]:state='Neighbour'
            elif target>=.90 and target>max(donor,mix) and d2[0,peak]<d2[1,peak]:state='Target'
            elif mix>=.90 and mix>=max(target,donor):state='Mixed'
        report['halves'].append(dict(snr=sn,target=target,donor=donor,mix=mix,state=state,map=signal.tolist()))
        states.append(state)
    if states==['Neighbour']*2:return finish('Neighbour','Both halves favour the neighbour.')
    if states==['Target']*2:return finish('Target','Both halves favour the target.')
    if 'Mixed' in states:return finish('Mixed','A two-source profile competes with the single-source interpretation.')
    return finish('Inconclusive','Weak or inconsistent localisation.')
