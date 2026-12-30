"""Campaign dashboard, ranked review and read-only previews."""
import queue,threading,tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from batch import read,screen,prepare,signature,original_only
from analysis_v3 import here,analyse
import campaign as cp
import histories as hs
from tools_ui import folder,group,task
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from drop_win import attach
import time

class Catalogue:
    def __init__(self,parent):
        self.parent=parent
        w=self.w=tk.Toplevel(parent.w);w.title('Campaign review   /   Variable Neighbour Review 4.5 RC2')
        w.geometry(f'{min(1260,w.winfo_screenwidth()-32)}x{min(845,w.winfo_screenheight()-70)}')
        w.minsize(910,625)
        self.events=queue.Queue();self.stop=threading.Event()
        self.running=self.working=False;self.page=0;self.ticket=0;self.last_draw=0
        self.jobs={};self.results=[];self.index={};self.marks={};self.visible=[];self.source=''
        self.controls=[];self.path=None;self.pending=None;self.active=None
        top=tk.Frame(w,bg='#132e45');top.pack(fill='x')
        tk.Label(top,text='Campaign review',font=('Segoe UI',15,'bold'),bg='#132e45',fg='white').pack(side='left',padx=14,pady=8)
        self.hint=tk.StringVar(value='Open a catalogue or import a folder')
        tk.Label(top,textvariable=self.hint,bg='#132e45',fg='#b4e6df').pack(side='left',padx=8)
        ttk.Button(top,text='Single pair',command=self.single).pack(side='right',padx=12)
        line=ttk.Frame(w,padding=(10,7));line.pack(fill='x')
        for title,fn in [('Open CSV',self.open),('Import folder…',lambda:folder(self)),('Run catalogue',self.run),('Resume…',lambda:self.run(True)),('Campaign report…',self.export)]:
            b=ttk.Button(line,text=title,command=fn,style='Go.TButton' if title=='Run catalogue' else 'TButton')
            b.pack(side='left',padx=3);self.controls.append(b)
        self.stopbtn=ttk.Button(line,text='Stop after pair',command=self.stop.set,state='disabled')
        self.stopbtn.pack(side='right')
        self.info=tk.StringVar(value='Choose a catalogue or try the example. Screening never edits a light curve.')
        example=ttk.Button(line,text='Try example',command=lambda:self.load([here/'Practice'/'Attribution.csv']))
        example.pack(side='left',padx=3);self.controls.append(example)
        ttk.Label(w,textvariable=self.info,padding=(14,1)).pack(anchor='w')
        self.bar=ttk.Progressbar(w);self.bar.pack(fill='x',padx=12,pady=4)
        self.filter=tk.StringVar(value='All');self.search=tk.StringVar();self.cards={}
        cards=ttk.Frame(w,padding=(10,0));cards.pack(fill='x')
        for i,k in enumerate(['All','Investigate','Candidates','Timing','Coverage','Errors']):
            cards.columnconfigure(i,weight=1,uniform='cards')
            b=tk.Button(cards,command=lambda t=k:self.filter.set(t),font=('Segoe UI',10,'bold'),bd=0,pady=7,cursor='hand2')
            b.grid(row=0,column=i,sticky='ew',padx=3);self.cards[k]=b
        opts=ttk.Frame(w,padding=(12,5));opts.pack(fill='x')
        ttk.Combobox(opts,values=[*self.cards,'Sparse timing','Unseen','Follow up','Seen','Leads','Holds','Retained',*cp.order],textvariable=self.filter,state='readonly',width=17).pack(side='left')
        ttk.Label(opts,text='   Find ID  ').pack(side='left')
        ttk.Entry(opts,textvariable=self.search,width=16).pack(side='left')
        self.count=tk.StringVar();ttk.Label(opts,textvariable=self.count).pack(side='left',padx=7)
        for label,step in [('Next',1),('Previous',-1)]:
            ttk.Button(opts,text=label,command=lambda d=step:self.draw(self.page+d)).pack(side='right')
        split=ttk.Panedwindow(w,orient='vertical');split.pack(fill='both',expand=True,padx=12)
        panel=ttk.Frame(split);split.add(panel,weight=2)
        self.table=ttk.Treeview(panel,columns=('id','status','mark','sky','gain','amp','reason'),show='headings',selectmode='browse',height=8)
        for k,title,width in zip(self.table['columns'],['Pair','Top result','Review','Rows','Gain %','Timing','Why inspect'],[164,132,88,50,62,70,270]):
            self.table.heading(k,text=title);self.table.column(k,width=width,minwidth=50)
        scroll=ttk.Scrollbar(panel,command=self.table.yview);scroll.pack(side='right',fill='y')
        self.table.configure(yscrollcommand=scroll.set);self.table.pack(fill='both',expand=True)
        for event in ('<Double-1>','<Return>'):self.table.bind(event,lambda e:self.select())
        self.table.bind('<<TreeviewSelect>>',self.preview)
        for k,c in [('Review candidate','#006d65'),('Lower-gain review candidate','#006d65'),('Spatial lead','#934a07'),('Research lead','#934a07'),('Input error','#a33728')]:
            self.table.tag_configure(k,foreground=c)
        lower=ttk.Frame(split);split.add(lower,weight=3)
        switch=ttk.Frame(lower);switch.pack(fill='x')
        self.flip=ttk.Button(switch,text='Swap stars',state='disabled',command=lambda:self.switch(0))
        self.epoch=ttk.Button(switch,text='Next observation',state='disabled',command=lambda:self.switch(1))
        self.epoch.pack(side='right',padx=2);self.flip.pack(side='right',padx=2)
        self.timing_button=ttk.Button(switch,text='Compare timing',state='disabled',command=self.compare_timing)
        self.timing_button.pack(side='right',padx=2)
        self.timing_data=None
        self.preview_timer=None
        w.bind('<Destroy>',lambda ev:self.cancel_preview() if ev.widget==w else None,add='+')
        self.table.bind('<Left>',lambda e:self.switch(0))
        self.table.bind('<Right>',lambda e:self.switch(1))
        self.obs=ttk.Combobox(switch,state='readonly')
        self.obs.pack(fill='x',pady=(4,0));self.obs.bind('<<ComboboxSelected>>',lambda _:self.preview(change=True))
        self.focus_group=None;self.members=[];self.cache=None;self.ready=None
        for button,value in [('s','Seen'),('f','Follow up')]:
            self.table.bind('<Key-'+button+'>',lambda e,v=value:self.mark(v))
        self.reason=tk.StringVar(value='Select a pair to preview its phased light curves.')
        ttk.Label(lower,textvariable=self.reason,wraplength=860,padding=(0,4),foreground='#173b4c').pack(anchor='w')
        self.fig=Figure(figsize=(8,2.4),dpi=94,layout='constrained')
        self.canvas=FigureCanvasTkAgg(self.fig,master=lower)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        foot=ttk.Frame(w,padding=(12,7));foot.pack(fill='x')
        for label,value in [('Seen + next (S)','Seen'),('Follow up + next (F)','Follow up'),('Clear mark','')]:
            ttk.Button(foot,text=label,command=lambda v=value:self.mark(v)).pack(side='left',padx=2)
        ttk.Button(foot,text='Open pair for review',style='Go.TButton',command=self.select).pack(side='right')
        self.compare=ttk.Button(foot,text='Compare neighbours',command=lambda:group(self));self.compare.pack(side='right',padx=6)
        self.controls.append(self.compare)
        for v in [self.search,self.filter]:v.trace_add('write',self.refilter)

        ttk.Button(top,text='Quick start',command=lambda:__import__('os').startfile(str(here/'Start.html'))).pack(side='right',padx=4)
        w.protocol('WM_DELETE_WINDOW',self.close)
        parent.w.bind('<Destroy>',lambda e:self.stop.set() if e.widget==parent.w else None,add='+')
        self.draw(0);self.reset_preview()
        if attach(w,self.drop):self.hint.set('Drop catalogue CSVs together or one survey folder')
    def refilter(self,*args):
        self.focus_group=None;self.draw(0)
        if self.search.get().strip() and len(self.visible)==1 and not self.running:
            self.table.selection_set(self.visible[0]['id']);self.table.focus(self.visible[0]['id'])
        if self.table.selection():self.preview()
    def switch(self,action):
        if self.focus_group and self.table.selection()==(self.focus_group,):
            i=hs.alternatives(self.members,self.obs.current())[action]
            if i is not None:
                self.obs.current(i);self.preview(change=True);self.table.focus_set()
        return 'break'
    def single(self):
        self.w.withdraw();self.parent.w.deiconify();self.parent.w.lift()
    def close(self):
        if self.working:return
        if self.running:self.stop.set();self.info.set('Stopping after this pair. Completed rows are saved.');return
        self.single()
    def drop(self,paths):
        if self.running or self.working:return
        if len(paths)>1 and all(Path(p).suffix.lower()=='.csv' for p in paths):return self.load(paths)
        if len(paths)!=1:return self.info.set('Choose catalogue CSVs or one survey folder.')
        p=Path(paths[0])
        if p.is_dir():
            ready=sorted(p.glob('ready_*.csv'))
            if len(ready)==1:self.load(ready[0])
            elif len(ready)>1:self.open(p)
            elif (p/'catalogue.csv').is_file():self.load(p/'catalogue.csv')
            else:folder(self,p)
        elif p.suffix.lower()=='.csv':self.load(p)
        else:self.info.set('Use a catalogue CSV or drop its survey folder.')
    def open(self,folder=None):
        paths=filedialog.askopenfilenames(parent=self.w,initialdir=folder or here,filetypes=[('Catalogue','*.csv')])
        if paths:self.load(paths)
    def load(self,path):
        if self.running or self.working:return
        paths=path if isinstance(path,(list,tuple)) else [path]
        path=paths[0] if len(paths)==1 else f'{len(paths)} catalogues'
        def finish(jobs):
            self.source=str(path);self.jobs=jobs;self.path=None;self.clear()
            self.info.set(f'{Path(path).name}   ·   {len(jobs):,} directed pairs ready. Run catalogue to choose a new screening CSV.')
        task(self,lambda:hs.load(paths),finish)
    def clear(self):
        self.results=[];self.index={};self.marks={};self.cache=None;self.filter.set('All');self.search.set('')
        self.bar.configure(maximum=len(self.jobs),value=0);self.reset_preview()
    def run(self,resume=False):
        if self.running or self.working:return
        if not self.jobs:self.open();return
        old=None
        if resume:
            old=filedialog.askopenfilename(parent=self.w,title='Previous trusted screening CSV',filetypes=[('CSV','*.csv')])
            if not old:return
        path=filedialog.asksaveasfilename(parent=self.w,title='New screening CSV',defaultextension='.csv',confirmoverwrite=False)
        if not path:return
        if Path(path).exists() or cp.sidecar(path).exists():
            messagebox.showwarning('Choose another name','That report or review log already exists.',parent=self.w);return
        self.stop.clear();self.clear();self.running=True;self.path=path;self.failed=False
        for b in self.controls:b.configure(state='disabled')
        self.stopbtn.configure(state='normal')
        def work():
            try:
                marks=cp.restore(old) if old else {}
                def send(row):
                    value=cp.mark(row,marks)
                    if value:cp.save_mark(path,row,value)
                    self.events.put((row,value))
                screen(self.jobs,path,self.stop,send,old)
            except Exception as e:self.events.put(str(e))
            finally:self.events.put(None)
        threading.Thread(target=work,daemon=True).start()
        self.poll()
    def poll(self):
        for _ in range(2500):
            try:event=self.events.get_nowait()
            except queue.Empty:break
            if event is None:
                self.running=False;self.stopbtn.configure(state='disabled')
                for b in self.controls:b.configure(state='normal')
                self.results.sort(key=cp.rank);self.cache=None;break
            if isinstance(event,str):
                self.failed=True;messagebox.showerror('Screening stopped',event,parent=self.w)
            else:
                r,value=event;self.results.append(r);self.index[r['id']]=r
                if value:self.marks[r['id']]=(r['signature'],value)
        self.bar['value']=len(self.results)
        status='Screening' if self.running else 'Partial' if self.failed or len(self.results)<len(self.jobs) else 'Ranked'
        self.info.set(f'{status}   {len(self.results):,} / {len(self.jobs):,} pairs    ·    {Path(self.source).name}    ·    {Path(self.path).name}')
        if not self.running or time.monotonic()-self.last_draw>1:
            self.draw(self.page);self.last_draw=time.monotonic()
        if self.running:self.w.after(130,self.poll)
    def draw(self,page):
        s=self.search.get().strip().casefold();kind=self.filter.get()
        if self.cache is None or self.cache[0]!=len(self.results):
            data=hs.group(self.results)
            self.cache=(len(self.results),data)
            self.by_id={g['id']:g for g in data}
            tally=hs.Counter(tag for g in data for tag in hs.categories(g))
            self.tally=tally
        for k,b in self.cards.items():b.configure(text=f'{k}   {self.tally[k]:,}',bg='#006d65' if kind==k else '#e0eaef',fg='white' if kind==k else '#153549')
        def matches(g):
            if s and s not in g['label'].casefold() and not any(s in r['id'].casefold() or s in r.get('target_id','').casefold() or s in r.get('neighbour_id','').casefold() for r in g['rows']):return False
            return kind=='All' or any(hs.matches(r,kind,self.marks) for r in g['rows'])
        self.visible=rr=[g for g in self.cache[1] if matches(g)]
        self.page=max(0,min(page,(len(rr)-1)//200));start=self.page*200
        self.count.set(f'{len(rr):,} pairs   ·   page {self.page+1} of {max(1,(len(rr)+199)//200)}')
        selected=self.table.selection()
        self.table.delete(*self.table.get_children())
        for g in rr[start:start+200]:
            rows=g['rows'];r=rows[0];marks=[cp.mark(x,self.marks) for x in rows]
            review='Follow up' if 'Follow up' in marks else 'Seen' if all(marks) else 'Partial' if any(marks) else ''
            self.table.insert('','end',iid=g['id'],values=(g['label'],r['status'],review,len(rows),'' if g['best']<-1e8 else f"{g['best']:.2f}",'Check' if any(x.get('alignment') in ('Drift','Offset') for x in rows) else 'Possible' if g['timing'] else 'Sparse' if all(x.get('alignment')=='Sparse' for x in rows) else '',g['why']),tags=(r['status'],))
        if selected and self.table.exists(selected[0]):
            self.table.selection_set(selected[0]);self.table.focus(selected[0])
            if self.focus_group and self.members!=self.by_id[selected[0]]['rows']:self.focus_group=None
        elif self.active:self.reset_preview()
    def compare_timing(self):
        from ephemeris import show
        if self.timing_data:return show(self.w,*self.timing_data)
    def cancel_preview(self):
        if self.preview_timer is not None:
            self.w.after_cancel(self.preview_timer)
            self.preview_timer=None
    def reset_preview(self):
        self.cancel_preview()
        self.timing_data=None
        self.timing_button.configure(state='disabled')
        self.flip.configure(state='disabled');self.epoch.configure(state='disabled')
        self.ticket+=1;self.active=None;self.ready=None;self.focus_group=None
        self.obs.set('');self.obs.configure(values=())
        self.fig.clear()
        self.fig.text(.5,.62,'Review a pair' if self.jobs else 'Start a campaign',ha='center',color='#132e45',fontsize=15,weight='bold')
        self.fig.text(.5,.35,'Choose a row, then switch survey or direction above the curves.' if self.jobs else 'Open one or more catalogue CSVs, then choose Run catalogue.',ha='center',color='#47677f',fontsize=10)
        self.canvas.draw_idle()
        self.reason.set('Investigate includes weak signals. Select Weak signal in the filter for review-only cases.')
    def preview(self,*args,change=False):
        ids=self.table.selection()
        if not ids:return
        gid=ids[0]
        if gid==self.focus_group and not change:return
        rows=self.by_id[gid]['rows']
        i=self.obs.current() if change and self.focus_group==gid else hs.preferred(rows,self.search.get(),self.filter.get(),self.marks)
        if i<0:i=0
        self.reset_preview();self.focus_group=gid;self.members=rows
        self.obs.configure(values=[hs.describe(r)+'   '+cp.mark(r,self.marks) for r in rows]);self.obs.current(i)
        r=rows[i];key=self.active=r['id']
        for button,idx in zip((self.flip,self.epoch),hs.alternatives(rows,i)):
            button.configure(state='disabled' if idx is None else 'normal')
        self.fig.clear();self.canvas.draw_idle()
        query=self.search.get().strip().casefold()
        neighbour=r.get('neighbour_id','')
        role='Searched star is the neighbour in this row.' if query and query in (neighbour.casefold(),hs.short(neighbour).casefold()) else ''
        self.reason.set('  '.join(v for v in (role,r.get('alignment_note'),cp.explain(r)) if v))
        only=r['status']=='Limited coverage' or str(r.get('reason','')).startswith('Unresolved harmonic')
        if r['status']=='Input error' or not r.get('signature'):
            self.ready=key;return
        self.fig.text(.5,.5,'Checking the selected pair…',ha='center',color='#47677f')

        ticket=self.ticket
        def work():
            cfg=prepare(self.jobs[key])
            if signature(cfg)!=r['signature']:raise ValueError('Inputs changed. Resume screening before reviewing this pair.')
            result=original_only(cfg,r['reason']) if only else analyse(cfg,screen=True)
            if self.ticket!=ticket:return
            if signature(cfg)!=r['signature']:raise ValueError('Inputs changed during preview. Resume screening.')
            return result
        def start():
            self.preview_timer=None
            if ticket!=self.ticket:return
            if self.pending:self.pending.cancel()
            self.pending=job=self.parent.pool.submit(work)
            def poll():
                if ticket!=self.ticket:return
                self.preview_timer=None
                if not job.done():self.preview_timer=self.w.after(70,poll);return
                try:
                    from app import chart
                    report,z=job.result()
                    chart(report,z,self.fig,compact=True);self.canvas.draw_idle();self.ready=key
                    if report['alignment'].get('comparison'):
                        self.timing_data=report,z
                        self.timing_button.configure(state='normal')
                except Exception as e:
                    self.fig.clear();self.canvas.draw_idle()
                    self.reason.set(key+'   ·   '+str(e))
            poll()
        self.preview_timer=self.w.after(180,start)
    def mark(self,value):
        ids=self.table.selection()
        if not ids:return
        if ids[0]!=self.focus_group or self.ready!=self.active:return
        key=self.active;r=self.index[key]
        if self.working:return
        try:cp.save_mark(self.path,r,value)
        except Exception as exc:messagebox.showerror('Cannot save mark',str(exc),parent=self.w);return
        self.marks[key]=(r['signature'],value)
        self.obs.configure(values=[hs.describe(x)+'   '+cp.mark(x,self.marks) for x in self.members])
        self.obs.current(self.members.index(r))
        i=self.page*200+self.table.index(ids[0])
        if value and i+1<len(self.visible):i+=1
        nextkey=self.visible[i]['id']
        self.draw(self.page)
        for j,row in enumerate(self.visible):
            if row['id']==nextkey:
                if j//200!=self.page:self.draw(j//200)
                self.table.selection_set(nextkey);self.table.focus(nextkey);self.table.see(nextkey);break
    def export(self):
        if not self.results:return self.info.set('Run the catalogue before creating a campaign report.')
        path=filedialog.asksaveasfilename(parent=self.w,title='Campaign report',defaultextension='.zip',confirmoverwrite=False)
        if path:task(self,lambda:cp.report(path,self.results,self.marks,len(self.jobs),self.source),lambda _:self.info.set('Saved campaign report   ·   '+str(path)))
    def select(self):
        ids=self.table.selection()
        if not ids:return
        key=self.active if ids[0]==self.focus_group else ids[0]
        if self.parent.notes.get() and not messagebox.askyesno('Change pair','Discard unsaved notes?',parent=self.w):return
        try:cfg=prepare(self.jobs[key])
        except ValueError as e:messagebox.showerror('Fix the catalogue row',str(e),parent=self.w);return
        for k,v in cfg.items():self.parent.v[k].set(v)
        number=sum(row['target']==cfg['target'] for row in self.jobs.values())
        self.parent.subtitle.set(key+f'   ·   {number} listed neighbour(s). Check attribution before individual review.')
        if number>1:messagebox.showinfo('Multiple neighbours','Use Compare neighbours before attribution. Individual fits do not account for the other candidates.',parent=self.w)
        self.single()
