"""Read-only comparison of OGLE orbital elements. Never changes the fit."""
import csv,math,re,hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from shape import hint
file=Path(__file__).parent/'LocalOGLE'/'elements.csv'
@lru_cache(maxsize=1)
def registry():
    entries={}
    if file.exists():
        with file.open(encoding='utf8',newline='') as h:
            entries={r[0]:r[1:] for r in csv.reader(h)}
    entries['SIM-04595']=['SIM-Early','50','-30','1.59998','5000','1.6','10000']
    return entries
@lru_cache(maxsize=1)
def checksum():return hashlib.sha256((file.read_bytes() if file.exists() else b'practice')+b'public43-1').digest()
def identify(cfg):
    name=Path(cfg['target']).stem.upper()
    ids=set(re.findall(r'(?<![A-Z0-9])OGLE-(?:LMC|SMC)-ECL-\d{5}(?![A-Z0-9])',name))
    if name=='SIM-04595' and Path(cfg['target']).resolve().parent in [Path(__file__).parent/'Practice'/k for k in ('Early','Late')]:return name
    coords=cfg.get('positions','').split()
    if not ids and len(coords)>=2 and re.fullmatch(r'\d{5}',name):
        ids={'OGLE-'+c+'-ECL-'+name for c in ('SMC','LMC')}
    matches=[]
    for k in ids:
        r=registry().get(k)
        if r is None:continue
        if coords:
            try:ra,dec=map(float,coords[:2])
            except ValueError:continue
            if not math.hypot((ra-float(r[1]))*math.cos(math.radians(float(r[2]))),dec-float(r[2]))<.6/3600:continue
        matches.append(k)
    return matches[0] if len(matches)==1 and (len(ids)==1 or name.isdigit()) else None
def profile(t,m,p,epoch,second):
    x=((t-epoch)/p+.5)%1-.5
    core=abs(x)<.03
    outside=(abs(x)>.13)&(abs((x-second+.5)%1-.5)>.13)
    f=10**(-.4*(m-np.median(m)))
    depth=None
    if len(np.unique(np.floor(t[core])))>=5 and len(np.unique(np.floor(t[outside])))>=10:
        depth=float(100*(f[outside].mean()-f[core].mean()))
    return dict(period=p,epoch=epoch,depth=depth,n=int(sum(core)))
def compare(cfg,a,align):
    k=identify(cfg)
    if not k:return
    t,m,e=a[:,:3].T
    p,ep,second=map(float,(cfg['p'],cfg['ep'],cfg['phase']))
    old,ra,dec,*elements=registry()[k]
    P,T,Q,U=map(float,elements)
    if min(abs(p/P-1),abs(p/Q-1))>.001:return
    mid=np.median(t)
    offset=2450000 if 2450000<=mid<2470000 else 0 if 0<=mid<20000 else None
    if offset is None or abs(mid-ep)>20000:return
    T+=offset;U+=offset
    incoming=profile(t,m,p,ep,second)
    past=profile(t,m,P,T,second)
    recent=profile(t,m,Q,U,second)
    shift=float(((T+round((mid-T)/P)*P-ep)/p+.5)%1-.5)
    result=dict(star=k,old_id=old,entered=incoming,historical=past,current=recent,shift=shift,shape=None)
    if align['state'] in ('No flag','Sparse') and abs(shift)>=.03 and abs(P/p-1)<.001:
        peak=hint(t,m,e,(t-ep)/p)
        if peak is not None and abs(peak-shift)<=.025:
            result['shape']=peak
            align.update(state='Possible',split_state=align['state'],pooled_phase=peak,
                         note=f'Possible offset {peak:+.3f} cycles. Eclipse shape agrees with the OGLE-III prediction ({shift:+.3f}). Compare timing.')
    if k=='SIM-04595':align['note']='Simulation only. '+align.get('note','').replace('OGLE-III','earlier')
    align['comparison']=result
def label(x):return 'insufficient dates' if x is None else f'{x:.2f}%'
def summary(d):
    if d['star']=='SIM-04595':return 'Simulation   ·   entered '+label(d['entered']['depth'])+'   /   earlier '+label(d['historical']['depth'])+'   /   later '+label(d['current']['depth'])
    return 'Raw depth   ·   entered '+label(d['entered']['depth'])+'   /   OGLE-III '+label(d['historical']['depth'])+'   /   current '+label(d['current']['depth'])
def show(parent,r,z):
    import tkinter as tk
    from tkinter import ttk
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    d=r['alignment']['comparison']
    win=tk.Toplevel(parent);win.title('Compare timing   /   '+d['star'])
    win.geometry('960x490');win.minsize(800,410)
    ttk.Label(win,text=d['star']+'    /    Raw eclipse depth',font=('Segoe UI',14,'bold')).pack(anchor='w',padx=18,pady=8)
    ttk.Label(win,text='Same observations in each panel. Shading marks the primary core. No subtraction or changes to your inputs.').pack(anchor='w',padx=18)
    fig=Figure(figsize=(9,3.8));fig.subplots_adjust(left=.085,right=.98,bottom=.18,top=.75,wspace=.10)
    t,m=z[:,:2].T
    axes=fig.subplots(1,3,sharey=True)
    for ax,key,title,col in zip(axes,['entered','historical','current'],(['Entered','Earlier simulation','Later simulation'] if d['star']=='SIM-04595' else ['Entered','OGLE-III','Current OGLE']),['#355876','#a3451b','#007668']):
        v=d[key];x=((t-v['epoch'])/v['period']+.5)%1-.5
        ax.scatter(x,m,s=7,color=col,alpha=.5);ax.axvspan(-.03,.03,color='#f4dcaf',alpha=.38)
        ax.set(xlim=(-.16,.16),xlabel='Phase (cycles)')
        ax.set_title(f"{title}   {label(v['depth'])}\nP {v['period']:.8f} d\nEpoch {v['epoch']:.5f}  ·  {v['n']} points in core",fontsize=9,color=col)
    axes[0].invert_yaxis();axes[0].set_ylabel('Magnitude')
    ttk.Label(win,text=f"Historical ID {d['old_id']}   •   Verify HJD or HJD − 2450000 and the observation era before interpreting depth.").pack(side='bottom',pady=8)
    win.canvas=FigureCanvasTkAgg(fig,master=win);win.canvas.get_tk_widget().pack(fill='both',expand=True);win.canvas.draw()
    return win
