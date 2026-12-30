"""Supervised desktop review. Launch via Open.cmd."""
from analysis_v3 import analyse,example,export,np,here
from images import plot as map_plot
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from concurrent.futures import ThreadPoolExecutor
import os

ink='#132e45';teal='#006d65';rust='#ad4d24';paper='#f2f6f8'
def chart(report=None,z=None,fig=None,compact=False):
    if fig is None:fig=Figure(figsize=(7,4.4),dpi=95,layout='constrained')
    fig.clear()
    if report is None:
        fig.text(.5,.57,'No fit yet',ha='center',color=ink,size=16,weight='bold')
        fig.text(.5,.43,'Verify the two sources, then run the checks.\nThe original files stay untouched.',ha='center',color='#486478',size=10,linespacing=1.6)
        return fig
    cfg=report['inputs'];x=(z[:,0]-float(cfg['ep']))/float(cfg['p'])%1
    x=(x+.2)%1-.2
    grid=fig.add_gridspec(1 if compact else 2,2,height_ratios=[1] if compact else [1.65,1])
    ax=fig.add_subplot(grid[0,0]);other=fig.add_subplot(grid[0,1],sharex=ax,sharey=ax)
    err=report.get('depth_error',{})
    held=bool(report['holds'])
    for a,col,color,key,tag,title in [(ax,1,'#47677f','raw_depth','raw_se','Original'),(other,1 if held else 3,teal,'raw_depth' if held else 'preview_depth','raw_se' if held else 'preview_se','Original retained' if held else 'Provisional')]:
        a.spines[['top','right']].set_visible(False)
        a.tick_params(labelsize=8,colors=ink)
        a.grid(axis='y',color='#e2ebee');a.set_axisbelow(True)
        mask=np.ones(len(z),bool)
        if held:
            mask=np.floor(z[:,0])<np.median(np.floor(z[:,0]))
            if a is other:mask=~mask
            title='Early · original' if a is ax else 'Late · original'
            key=None
        a.scatter(x[mask],z[mask,col],s=7,color=color,alpha=.6,rasterized=True)
        a.axvspan(-.03,.03,color='#f4dcaf',alpha=.46)
        align=report.get('alignment',{})
        if align.get('state') in ('Drift','Offset'):
            for v in ([align['early'] if a is ax else align['late']] if held else sorted({align['early'],align['late']})):
                a.axvline(v,color=rust,linestyle='--',linewidth=1.1)
        elif align.get('state')=='Possible':
            a.axvline(align['pooled_phase'],color='#923e15',linestyle=':',linewidth=1.6)
        if key in report:
            title+=f"   {report[key]:.2f}"+(f" ± {err[tag]:.2f}%" if tag in err else '% (error unavailable)')
        a.set_title(title,fontsize=9,color=ink)
        a.set(xlim=(-.2,.8),xlabel='Target phase')
    ax.set_ylabel('Magnitude');ax.invert_yaxis()
    if compact:return fig
    bx=fig.add_subplot(grid[1,:])
    bx.tick_params(labelsize=8,colors=ink)
    bx.axhline(0,color='#c1d0d5',lw=1)
    if held:
        bx.text(.5,.5,'Original retained. No correction approved.',ha='center',va='center',transform=bx.transAxes,backgroundcolor='white')
        bx.set_axis_off()
        return fig
    for mask,c,label in [(z[:,8]==0,teal,'Other dates / masked'),(z[:,8]==1,rust,'Test rows')]:
        bx.scatter(z[mask,0],100*z[mask,5],s=6,color=c,alpha=.7,label=label)
    bx.set(xlabel='Observation day',ylabel='Removed (%)')
    bx.legend(framealpha=.94,ncol=2,fontsize=8,loc='upper right')
    return fig

class Review:
    def __init__(self,w):
        self.w=w;self.pool=ThreadPoolExecutor(1);self.serial=0;self.result=None
        w.title('Variable neighbour review   /   4.5 RC2')
        w.geometry(f'{min(1190,w.winfo_screenwidth()-45)}x{min(800,w.winfo_screenheight()-90)}')
        w.minsize(910,600);w.configure(bg=paper)
        style=ttk.Style();style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10),foreground=ink,background=paper)
        style.configure('TButton',padding=(9,5),background='#e2ebef')
        style.configure('Go.TButton',background=teal,foreground='white',font=('Segoe UI',10,'bold'))
        style.map('Go.TButton',background=[('disabled','#a1b6bb'),('active','#075852')])
        style.configure('TNotebook.Tab',padding=(9,5))
        style.configure('TEntry',fieldbackground='white',padding=4)
        head=tk.Frame(w,bg=ink);head.pack(fill='x')
        tk.Label(head,text='Variable neighbour review',font=('Segoe UI',16,'bold'),bg=ink,fg='white').pack(side='left',padx=18,pady=10)
        ttk.Button(head,text='Catalogue queue…',command=self.catalogue).pack(side='right',padx=16)
        tk.Label(head,text='V4.5 RC2    /    SUPERVISED PHOTOMETRY',font=('Segoe UI',9,'bold'),bg=ink,fg='#92e1d6').pack(side='right',padx=8)
        body=ttk.Frame(w,padding=12);body.pack(fill='both',expand=True)
        left=ttk.Frame(body);left.pack(side='left',fill='y',padx=(0,14))
        self.v={k:(tk.BooleanVar if isinstance(v,bool) else tk.StringVar)(value=v) for k,v in example().items()}
        tabs=ttk.Notebook(left,width=350);tabs.pack(fill='both',expand=True)
        def page(label):
            f=ttk.Frame(tabs,padding=9);tabs.add(f,text=label);f.columnconfigure(1,weight=1);return f
        main=page('Files');settings=page('Orbit');opt=page('Evidence');ref=page('Reference')
        sky=page('Sky')
        def note(f,i,t):
            ttk.Label(f,text=t,wraplength=310,justify='left',foreground='#425d71').grid(row=i,columnspan=3,sticky='w',pady=6)
        def file(f,i,k,title):
            ttk.Label(f,text=title,font=('Segoe UI',10,'bold')).grid(row=i,columnspan=3,sticky='w',pady=(6,2))
            e=ttk.Entry(f,textvariable=self.v[k],width=23);e.grid(row=i+1,columnspan=2,sticky='ew',padx=(0,4))
            e.xview_moveto(1)
            def browse():
                path=filedialog.askopenfilename(parent=w)
                if path:self.v[k].set(path);e.xview_moveto(1)
            ttk.Button(f,text='Browse',command=browse).grid(row=i+1,column=2)
        file(main,0,'target','Target light curve');file(main,2,'donor','Neighbour light curve')
        note(sky,0,'Select Kepler quarters or TESS sectors together. Multi-epoch calibration runs automatically on compatible detectors.')
        def browse_images():
            paths=filedialog.askopenfilenames(parent=w,title='Select local survey cutouts',filetypes=[('Pixel series','*.fits *.fit *.gz *.zip')])
            if paths:self.v['image'].set('|'.join(paths))
        ttk.Entry(sky,textvariable=self.v['image'],width=24).grid(row=1,column=0,columnspan=2,sticky='ew')
        ttk.Button(sky,text='Select…',command=browse_images).grid(row=1,column=2)
        note(sky,2,'Decimal degrees in this order\nTarget RA, Dec, neighbour RA, Dec')
        ttk.Entry(sky,textvariable=self.v['positions']).grid(row=3,columnspan=3,sticky='ew')
        note(sky,4,'Uses the FITS aperture or an adjacent .aperture.csv mask. Check the mask, coordinates and epoch before review.')
        ttk.Button(sky,text='Clear pixel files',command=lambda:self.v['image'].set('')).grid(row=5,columnspan=3,sticky='ew')
        ttk.Checkbutton(sky,text='I verified these extraction apertures,\npassband and epochs match the target.\nTest the optional lower-gain fit.',variable=self.v['matched']).grid(row=6,columnspan=3,sticky='w',pady=6)
        file(ref,0,'reference','Resolved target  ·  optional')
        note(ref,2,'Use a separate measurement of the target in a matching band. Check its time origin and verify that its variability is stable.')
        ttk.Label(ref,text='Minimum response').grid(row=3,column=0,sticky='w')
        ttk.Entry(ref,textvariable=self.v['minimum'],width=9).grid(row=3,column=1,sticky='ew')
        note(ref,4,'Enter 0.50 only if the reference retains at least half the intrinsic amplitude. Lower bounds protect more signal. If unknown, withhold approval.')
        ttk.Button(ref,text='Clear reference',command=lambda:[self.v[k].set('') for k in ('reference','minimum')]).grid(row=5,columnspan=3,sticky='ew')
        note(main,4,'Use single-band text curves with a common time origin. For mixed survey files choose Catalogue queue → Import folder.')
        note(main,5,'Check Orbit for periods and epochs. Evidence adds optional quality and blue measurements.')
        ttk.Button(main,text='Reset to example  SIM-04595',command=self.reset).grid(row=6,columnspan=3,sticky='ew')
        ttk.Button(main,text='Open local guide',command=lambda:os.startfile(str(here/'Guide.txt'))).grid(row=7,columnspan=3,sticky='ew',pady=5)
        for i,(k,title) in enumerate([('p','Target period (d)'),('ep','Primary epoch (d)'),('phase','Secondary phase'),('kind','Neighbour type'),('P','Period / LPV scale (d)'),('sep','Separation (arcsec)'),('epoch','EB neighbour epoch'),('second','EB secondary phase')]):
            ttk.Label(settings,text=title).grid(row=i,column=0,sticky='w',pady=5)
            cls=ttk.Combobox if k=='kind' else ttk.Entry
            box=cls(settings,textvariable=self.v[k],width=12)
            if k=='kind':box.configure(values=['Cepheid','EB','RR','LPV'],state='readonly')
            box.grid(row=i,column=1,sticky='ew',padx=(7,0))
        note(settings,8,'Last two fields apply to an eclipsing neighbour only. Epochs must use the same origin as the files.')
        ttk.Checkbutton(opt,text='Compare image-quality fit',variable=self.v['quality']).grid(row=0,columnspan=3,sticky='w')
        note(opt,1,'Append seeing, quality, detector x and y to each target row. This check can block export.')
        file(opt,2,'blue','Blue target  ·  optional EB pair')
        file(opt,4,'other','Blue neighbour')
        note(opt,6,'For two eclipsing binaries with secondary phases of 0.5 only. Use red on the first tab. Leave both blue files empty for one band.')
        ttk.Button(opt,text='Clear blue files',command=lambda:[self.v[k].set('') for k in ['blue','other']]).grid(row=7,columnspan=3,sticky='ew')
        ttk.Checkbutton(left,text='I verified distinct, unrelated sources,\nfilters, time origins and orbital inputs.',variable=self.v['verified']).pack(anchor='w',pady=10)
        self.go=ttk.Button(left,text='Run checks',style='Go.TButton',command=self.start);self.go.pack(fill='x')
        right=ttk.Frame(body);right.pack(fill='both',expand=True)
        self.title=tk.StringVar(value='Awaiting verification')
        self.subtitle=tk.StringVar(value='Example loaded. Inspect the inputs before running.')
        ttk.Label(right,textvariable=self.title,font=('Segoe UI',16,'bold'),foreground=teal).pack(anchor='w')
        ttk.Label(right,textvariable=self.subtitle,wraplength=525).pack(anchor='w',pady=(2,7))
        self.pages=ttk.Notebook(right);self.pages.pack(fill='both',expand=True)
        self.fig=chart();self.canvas=FigureCanvasTkAgg(self.fig,master=self.pages)
        self.pages.add(self.canvas.get_tk_widget(),text='Correction preview')
        panel=ttk.Frame(self.pages)
        scroll=ttk.Scrollbar(panel);scroll.pack(side='right',fill='y')
        self.log=tk.Text(panel,width=40,height=8,font=('Segoe UI',10),wrap='word',padx=16,pady=12,fg=ink,state='disabled',yscrollcommand=scroll.set)
        self.log.pack(fill='both',expand=True);scroll.configure(command=self.log.yview)
        self.pages.add(panel,text='Checks and evidence')
        maps=ttk.Frame(self.pages)
        self.which=ttk.Combobox(maps,state='readonly')
        self.which.pack(fill='x')
        self.mapfig=map_plot(None)
        self.maps=FigureCanvasTkAgg(self.mapfig,master=maps)
        self.maps.get_tk_widget().pack(fill='both',expand=True)
        self.pages.add(maps,text='Pixel maps')
        self.which.bind('<<ComboboxSelected>>',lambda e:self.draw_map())
        ttk.Label(right,text='Review notes   ·   record depth checks and uncertainties').pack(anchor='w',pady=(7,2))
        self.notes=tk.StringVar();ttk.Entry(right,textvariable=self.notes).pack(fill='x')
        row=ttk.Frame(right);row.pack(fill='x',pady=(7,0))
        self.save=ttk.Button(row,text='Save assessment',command=lambda:self.write(False),state='disabled');self.save.pack(side='left')
        self.timing_button=ttk.Button(row,text='Compare timing',state='disabled',command=self.compare_timing)
        self.timing_button.pack(side='left',padx=4)
        self.copy=ttk.Button(row,text='Approve provisional copy…',command=lambda:self.write(True),state='disabled');self.copy.pack(side='right')
        for k,var in self.v.items():var.trace_add('write',lambda *args,k=k:self.invalidate(k))
    def compare_timing(self):
        from ephemeris import show
        if self.result and self.result[0]['alignment'].get('comparison'):return show(self.w,*self.result)
    def catalogue(self):
        from catalogue_ui import Catalogue
        if not hasattr(self,'queue') or not self.queue.w.winfo_exists():self.queue=Catalogue(self)
        self.queue.w.deiconify();self.queue.w.lift()
    def draw_map(self):
        i=self.which.current()
        series=self.result[0].get('spatial',{}).get('series',[]) if self.result else []
        map_plot(dict(series=[series[i]]) if 0<=i<len(series) else None,self.mapfig)
        self.maps.draw_idle()
    def reset(self):
        for k,v in example().items():self.v[k].set(v)
        self.subtitle.set('Example loaded. Inspect the inputs before running.')
    def config(self):return {k:v.get() for k,v in self.v.items()}
    def details(self,msg):
        self.log.configure(state='normal');self.log.delete('1.0','end');self.log.insert('end',msg);self.log.configure(state='disabled')
    def invalidate(self,k):
        self.serial+=1
        if k not in ('matched','verified') and self.v['matched'].get():self.v['matched'].set(False)
        if k!='verified' and self.v['verified'].get():self.v['verified'].set(False)
        if self.result:
            self.result=None;chart(fig=self.fig);self.canvas.draw_idle()
            self.which.set('');self.which.configure(values=());self.draw_map()
        self.notes.set('');self.details('')
        self.save.configure(state='disabled');self.copy.configure(state='disabled')
        self.timing_button.configure(state='disabled')
        self.title.set('Ready to check' if self.v['verified'].get() else 'Awaiting verification')
        self.subtitle.set('Run the checks to refresh this assessment.')
    def start(self):
        self.invalidate('verified');ticket=self.serial
        self.go.configure(state='disabled');self.title.set('Checking light curves…')
        task=self.pool.submit(analyse,self.config())
        def poll():
            if not task.done():self.w.after(60,poll);return
            self.go.configure(state='normal')
            if ticket!=self.serial:return
            try:self.show(*task.result())
            except Exception as exc:
                self.title.set('Cannot assess');self.subtitle.set(str(exc)[:230]);self.details(str(exc))
        poll()
    def show(self,r,z):
        self.result=r,z;self.title.set(r['status']);s=r['standard']
        self.subtitle.set(f"Test RMS reduction {s['improvement_pct']:.2f}%   /   {s['test_nights']} nights   /   Independence {s['independence']:.3f}")
        msg=[r['status'],*r['holds'],'',self.subtitle.get(),f"Primary core   {r['core']} points     Outside eclipses   {r['outside']}"]
        if 'raw_depth' in r:
            from eclipse_error import display
            msg.append(f"Primary depth   {r['raw_depth']:.3f}% → {r['preview_depth']:.3f}% of median flux")
            msg.append(display(r['depth_error']))
        if r['status']=='Weak signal':self.subtitle.set('Repeated weak signal   /   Review only   /   Original retained')
        if not r['holds']:msg.insert(1,'Mixed signals can pass. Verify the source independently before approving a copy.')
        if r.get('partial'):msg.insert(1,r['partial'])
        if r.get('lower_gain_fit') and not r['holds']:msg.insert(1,'Lower gain accepted for review with a consistent reference. Verify every genuine mode independently.')
        if 'phase_check' in r:
            msg.append(f"Neighbour phase bound {r['phase_check']['bound']:.5f} cycles. Need below 0.008.")
        if s.get('reasons') and r.get('assisted'):msg.extend(s['reasons'])
        if 'weak' in r:msg.append(r['weak']['note'])
        if r.get('alignment',{}).get('note'):msg.insert(1,r['alignment']['note'])
        from ephemeris import summary
        d=r['alignment'].get('comparison')
        self.timing_button.configure(state='normal' if d else 'disabled')
        if d:msg.insert(1,summary(d))
        if 'spatial' in r:
            sky=r['spatial']
            names=[f"{i+1}   {os.path.basename(d['file'])}   /   {d['state']}" for i,d in enumerate(sky['series'])]
            self.which.configure(values=names);self.which.current(0);self.draw_map()
            msg+=['','Spatial evidence   ·   '+sky['grade']]
            for name,d in zip(names,sky['series']):
                msg+=[name,f"{d['n']} frames   /   {d['separation_px']:.2f} pixels   ·   {d['reason']}"]
                msg.append(f"Aperture   {d['mask_info']['source']}   /   {sum(v>0 for v in d['aperture'])} pixels")
                if 'offset' in d:
                    if d.get('borrowed'):
                        msg.append(f"Multi-epoch   {d['detector']}   /   {len(d['borrowed'])} supporting intervals   /   {d['order']} harmonics. Independent result was {d['single_state']}.")
                    dx,dy=d['offset']
                    msg.append(f"Recalibration   Δx {dx:+.3f}   Δy {dy:+.3f}   /   half difference {d['drift']:.3f} pixels")
                if 'estimate_pct' in d:
                    msg.append(f"Estimated neighbour RMS within mask   {d['estimate_pct']:.3f}%")
                if 'alternative' in d.get('psf_test',{}):
                    msg.append(f"Detector PSF cross-check   {d['psf_test']['alternative']}   /   circular model   {d['circular']}")
            msg+=['Estimates apply only to the plotted aperture. Verify compatibility with the actual light curve.']
            if r.get('assisted'):msg+=['Lower-gain preview active. Review the conservative reference reserve before approval.']
            elif r.get('aperture_rescue'):msg+=['Lower-gain fit available for individual review after aperture verification on Sky.']
        if 'reliability' in r:
            a=r['reliability']
            msg+=['','Reference consistency   ·   '+a['decision'],*a['flags']]
            if 'response' in a:
                msg+=[f"Target shape cosine {a['shape_cosine']:.3f}   /   Time overlap {100*a['overlap']:.1f}%",
                    "Target response in successive halves   "+" and ".join(f"{x:.3f}" for x in a['half_response']),
                    f"Neighbour lag {a['lag']:+.5f} ± {a['lag_se']:.5f} cycles" if a['lag'] is not None else 'No precise neighbour timing estimate.']
            msg+=['The main eclipse may agree even if another genuine signal is missing. Confirm independent evidence for the source before approval.']
        if 'reference_check' in r:
            d=r['reference_check']
            msg+=['','Resolved target check',f"{d['nights']} nights   ·   minimum response {d['minimum']:.2f}",
                  f"Control {d['control_pct']:.3f}% ± {d['error_pct']:.3f}%   ·   reserve {d['reserved_pct']:.3f}%",
                  f"Standard {d['standard_pct']:.3f}% → proposed {d['proposed_pct']:.3f}% RMS",
                  'The reported test gain is for the standard fit before limiting. Review the revised depth.']
            self.subtitle.set(f"Reference {a['decision']}   /   Standard gain {s['improvement_pct']:.2f}%   /   "+('Original retained' if r['holds'] else f"Proposal {d['proposed_pct']:.3f}% RMS"))
        if r.get('assisted'):
            msg.append('A weak genuine signal can still be removed.')
        if r.get('lead'):
            msg+=['This case needs independent follow-up. The original measurements are retained and correction export is blocked.']
        msg+=['','Recognised inputs']+[f"{k}   {v['format']}  {v['band']}   {v['time']}   skipped {v['rejected']}" for k,v in r['formats'].items()]
        if 'quality' in r:
            q=r['quality'];msg.append(f"Quality model   {q['improvement_pct']:.2f}% RMS reduction   /   {'passed' if q['candidate'] else 'failed'}")
        if 'timing' in r:
            msg+=['','Two-band timing']+[f"{k.replace('_',' ')}   {v}" for k,v in r['timing'].items()]
        msg+=['','Verify positions, actual aperture contamination and primary depth before approval.',r['limits'],'','Input files']+[r['inputs'][k] for k in r['sha256']]
        self.details('\n'.join(msg));chart(r,z,self.fig);self.canvas.draw_idle()
        self.pages.select(1 if r['holds'] or 'reference_check' in r or 'spatial' in r else 0)
        self.save.configure(state='normal');self.copy.configure(state='disabled' if r['holds'] else 'normal')
    def write(self,approve):
        if not self.result:return
        r,z=self.result
        evidence=''
        if approve:
            if not self.notes.get().strip():messagebox.showwarning('Review required','Record your source and depth checks first.');return
            from eclipse_error import display
            from tkinter.simpledialog import askstring
            caution='Lower gain. Check the reference response and aperture.\n' if r.get('assisted') else ''
            evidence=askstring('Independent evidence required',
                f"Primary depth {r['raw_depth']:.3f}% → {r['preview_depth']:.3f}%\n{display(r['depth_error'])}\n"
                +caution+r.get('partial','')+'\n\n'
                'An exact match can be genuine even if the reference misses it.\n'
                'Which independent observation rules out a target contribution?\n'
                'Record the source, epoch and aperture. If unsure, cancel and save\n'
                'the assessment only. Continuing creates a provisional copy.',parent=self.w)
            if not evidence or not evidence.strip():return
        path=filedialog.asksaveasfilename(defaultextension='.zip',filetypes=[('Review bundle','*.zip')],confirmoverwrite=False)
        if not path:return
        try:export(path,r,z,self.fig,approve,self.notes.get(),evidence=evidence)
        except FileExistsError:messagebox.showwarning('File exists','Choose a new file. Nothing was overwritten.')
        except Exception as e:messagebox.showerror('Cannot save',str(e))
        else:messagebox.showinfo('Saved',path)
if __name__=='__main__':
    window=tk.Tk();ui=Review(window);ui.catalogue();window.mainloop()



