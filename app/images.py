"""Input handling, aggregation and review plots for local pixel series."""
from pathlib import Path
import hashlib
from spatial import coords,read_cube,localize,LIMIT,np
from aperture import mask_for,analyse_pixels,calibrate
def paths(text):
    if not text.strip():return []
    names=[Path(x.strip()) for x in text.split('|') if x.strip()]
    if not 1<=len(names)<=12:raise ValueError('Select one to twelve local pixel series.')
    if any(not p.is_file() or p.stat().st_size>LIMIT for p in names):raise ValueError('Missing or oversized image file. Use cutouts below 160 MiB.')
    return names
def guard_psf(r):
    alt=r.get('psf_test',{}).get('alternative')
    if alt in ('Mixed','Target') and r['state'] not in ('Mixed','Target'):
        r.update(state=alt,reason='Detector PSF suggests target variability. Keep original.')

def check_images(cfg):
    sky=coords(cfg)
    if cfg['kind']=='LPV':raise ValueError('Spatial checks require a periodic neighbour.')
    series=[];digests=[];windows=[]
    for path in paths(cfg['image']):
        raw=path.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if digest in digests:raise ValueError('Duplicate pixel series.')
        digests.append(digest)
        clock={}
        t,F,xy,ab=read_cube(raw,sky,clock)
        mask,info=mask_for(path,clock,xy)
        res=analyse_pixels(t,F,xy,ab,float(cfg['P']),float(cfg['p']),mask)
        res['mask_info']=info
        res.update(file=str(path),sha256=digest,mission=clock['mission'])
        if len(t):res.update(first=float(t.min()+clock['zero']),last=float(t.max()+clock['zero']))
        res['detector']=clock.get('detector')
        series.append(res)
    calibrate(series)
    for r in series:guard_psf(r)
    windows=[(s['first'],s['last']) for s in series if s['state']=='Neighbour']
    # Pixel time columns use different zero points across missions. Require the same clock.
    if not series:raise ValueError('Missing image series.')
    if any(r['state'] in ('Mixed','Target') for r in series):grade='Conflict'
    elif windows:
        grade='Repeated' if min(b for a,b in windows)<max(a for a,b in windows) else 'Single'
    else:grade='Unresolved' if all(r['state']=='Unresolved' for r in series) else 'Inconclusive'
    return dict(grade=grade,series=series)
def plot(report,fig=None):
    from matplotlib.figure import Figure
    if fig is None:fig=Figure(figsize=(8,4.4),layout='constrained')
    fig.clear()
    if not report:
        fig.text(.5,.52,'Attach local Kepler or TESS pixel series on the Sky tab.',ha='center',color='#345067')
        return fig
    r=report['series'][0]
    axes=fig.subplots(1,2)
    xy=np.array(r['xy']);stars=np.array(r['positions'])
    for j,ax in enumerate(axes):
        hm=r['halves'][j] if j<len(r['halves']) else None
        grid=np.full((xy[:,1].max()+1,xy[:,0].max()+1),np.nan)
        grid[xy[:,1],xy[:,0]]=hm['map'] if hm else 0
        ax.imshow(grid,cmap='viridis',origin='lower',interpolation='nearest')
        from matplotlib.patches import Rectangle
        for (x,y),weight in zip(xy,r.get('aperture',[])):
            if weight>0:ax.add_patch(Rectangle((x-.5,y-.5),1,1,fill=False,edgecolor='#5ef5db',linewidth=1.2))
        if 'offset' in r:
            x,y=np.array(r['initial_positions']).T
            ax.scatter(x,y,marker='+',s=55,color='white')
        for (x,y),c,marker,label in zip(stars,['#ffffff','#ffab54'],['o','s'],['Target','Neighbour']):
            ax.scatter(x,y,s=110,marker=marker,edgecolor=c,facecolor='none',linewidth=2,label=label)
        ax.set_title(('First' if j==0 else 'Second')+' half · '+(hm['state'] if hm else 'No map'),fontsize=10)
        ax.set_xlabel('Pixel column');ax.set_ylabel('Pixel row')
        ax.legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=2,fontsize=8,facecolor='#233b4a',labelcolor='white',framealpha=1)
    fig.suptitle(Path(r['file']).name+'   /   '+r['state'],fontsize=10)
    return fig
