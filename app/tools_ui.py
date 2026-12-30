from tkinter import ttk,messagebox,filedialog
import tkinter as tk
from pathlib import Path
from survey import bulk
from joint import compare
import os,csv
def task(ui,fn,finish):
    w=ui.w
    if getattr(ui,'working',False) or ui.running:return
    ui.working=True
    for b in ui.controls:b.configure(state='disabled')
    ui.info.set('Processing…')
    job=ui.parent.pool.submit(fn)
    def poll():
        if not job.done():w.after(120,poll);return
        ui.working=False
        for b in ui.controls:b.configure(state='normal')
        ui.info.set('Finished')
        try:finish(job.result())
        except Exception as e:messagebox.showerror('Review needed',str(e),parent=w)
    poll()
def folder(ui,src=None):
    src=src or filedialog.askdirectory(parent=ui.w,title='Source folder including subfolders')
    if not src:return
    root=filedialog.askdirectory(parent=ui.w,title='Parent folder for a new import directory')
    if not root:return
    from datetime import datetime
    dest=Path(root)/datetime.now().strftime('Review_import_%Y%m%d_%H%M%S')
    def finish(result):
        n,good=result
        ready=sorted(dest.glob('ready_*.csv'))
        if len(ready)==1 and messagebox.askyesno('Import complete',f'{good} series from {n} files. Check inventory.csv for skipped data.\n\nLoad {ready[0].name} now?',parent=ui.w):
            ui.load(ready[0]);return
        ui.info.set(f'{good} usable series from {n} files. Check inventory.csv and any ready catalogues.')
        if messagebox.askyesno('Import complete',f'{good} series from {n} files.\n\nCheck inventory.csv for skipped data. Use a matched ready catalogue or complete stars.csv for one band, then use Open CSV.\n\nOpen {dest}?',parent=ui.w):os.startfile(dest)
    task(ui,lambda:bulk(src,dest),finish)
def group(ui):
    selected=ui.table.selection()
    if not selected:messagebox.showinfo('Neighbours','Select a screened pair first.',parent=ui.w);return
    def show(rows):
        w=tk.Toplevel(ui.w);w.title('Simultaneous neighbour review')
        ttk.Label(w,text=f"Combined test RMS reduction   {rows[0]['joint_gain']:.2f}%     •     {rows[0]['test_nights']} test nights",padding=14).pack(anchor='w')
        tab=ttk.Treeview(w,columns=('pair','single','unique','amp'),show='headings',height=min(12,len(rows)))
        for k,title,width in zip(tab['columns'],['Pair','Alone %','Added gain (pp)','Joint RMS %'],[320,110,140,110]):
            tab.heading(k,text=title);tab.column(k,width=width)
        for r in sorted(rows,key=lambda x:-x['unique_gain']):
            tab.insert('','end',values=(r['pair'],*[f"{r[x]:.3f}" for x in ('standalone_gain','unique_gain','amplitude_pct')]))
        tab.pack(fill='both',expand=True,padx=12)
        ttk.Label(w,wraplength=665,padding=12,text='Added gain measures what is lost when that neighbour is omitted and the others are refitted. Small or negative values weaken attribution. Diagnostic only. No reference, quality or blue checks here. Never combine pairwise corrections.').pack()
        def save():
            path=filedialog.asksaveasfilename(parent=w,defaultextension='.csv',confirmoverwrite=False)
            if path:
                try:
                    with open(path,'x',encoding='utf-8-sig',newline='') as f:
                        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)
                except OSError as e:messagebox.showerror('Cannot save',str(e),parent=w)
        ttk.Button(w,text='Save comparison',command=save).pack(pady=8)
    key=ui.active if ui.focus_group==selected[0] else selected[0]
    task(ui,lambda:compare(ui.jobs,key),show)
