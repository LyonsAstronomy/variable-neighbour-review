"""Queue presentation and reporting. No changes to scientific decisions."""
import csv,html,io,json,zipfile
from pathlib import Path
from collections import Counter
from datetime import datetime
from batch import fields

groups={'Review candidate':'Candidates','Lower-gain review candidate':'Candidates','Weak signal':'Leads','Spatial lead':'Leads','Research lead':'Leads',
        'Hold for review':'Holds','Keep original':'Retained','Limited coverage':'Coverage','Input error':'Errors'}
order=list(groups)
def rank(r):
    return (order.index(r['status']),r.get('spatial')!='Repeated',-float(r.get('improvement_pct') or 0),r['id'].casefold())
def explain(r):
    status=r['status']
    reason=str(r.get('reason') or '').strip()
    if status=='Weak signal':return str(r.get('weak_note',''))+' '+reason
    if status=='Limited coverage':return 'Limited coverage. '+reason
    if status=='Input error':return reason or 'Check the file and catalogue entry.'
    if r.get('spatial')=='Conflict':return reason or 'Pixels suggest target variability or a mixture. Keep the original.'
    if status=='Lower-gain review candidate':return 'Lower gain with reference support. Check for missing genuine signals. '+reason
    if status=='Review candidate' and reason:return reason
    if status=='Review candidate':
        return 'The fit passed screening. Verify the source and eclipse depth before considering a copy.'
    if status=='Spatial lead':return reason or 'The images suggest a neighbour. Other checks still block correction.'
    if status=='Research lead':return reason or 'A weaker fit needs independent evidence. Keep the original.'
    if status=='Hold for review':return reason or 'Evidence is incomplete. Keep the original.'
    return reason or 'The fit did not establish a safe correction. Contamination is still possible.'
def sidecar(path):
    return Path(str(path)+'.reviews.jsonl')
def save_mark(path,r,value):
    if not r['signature']:raise ValueError('Fix the input error before marking it.')
    with sidecar(path).open('a',encoding='utf8') as f:
        f.write(json.dumps([r['id'],r['signature'],value])+'\n')
def restore(path):
    s=sidecar(path);out={}
    if s.exists():
        with s.open(encoding='utf8') as f:
            for line in f:
                k,sig,value=json.loads(line)
                if value in ('Seen','Follow up',''):out[k]=(sig,value)
    return out
def mark(r,marks):
    sig,val=marks.get(r['id'],(None,''))
    return val if sig and sig==r.get('signature') else ''
def counts(rows):
    return Counter(groups[r['status']] for r in rows)
def label(value):
    return '—' if value in ('',None) else f'{float(value):.3f}'
def report(path,rows,marks,total,source):
    if not rows:raise ValueError('Run a screening first.')
    rows=sorted(rows,key=rank)
    tally=counts(rows);esc=lambda x:html.escape(str(x),quote=True)
    stats=''.join(f'<div><b>{tally[k]:,}</b>{k}</div>' for k in dict.fromkeys(groups.values()))
    status='Complete' if total==len(rows) else 'Partial'
    checked=Counter(mark(r,marks) for r in rows)
    import histories as hs
    histories=hs.group(rows)
    top=sorted(histories,key=lambda g:not any(mark(r,marks)=='Follow up' for r in g['rows']))[:50]
    parts=[]
    for g in top:
        body=''.join('<tr>'+''.join('<td>'+esc(s)+'</td>' for s in (r['catalogue'],hs.direction(r),r['status'],mark(r,marks),label(r['improvement_pct']),label(r['raw_depth']),label(r['preview_depth']),r['alignment_note'] or explain(r)))+'</tr>' for r in g['rows'])
        parts.append(f'<details {"open" if g["investigate"] or g["timing"] else ""}><summary>{esc(g["label"])} · {esc(g["why"])}</summary><table><tr><th>Catalogue</th><th>Direction</th><th>Screen</th><th>Mark</th><th>Gain %</th><th>Raw %</th><th>Preview %</th><th>Checks</th></tr>{body}</table></details>')
    doc=f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Campaign review</title>
<style>body{{font:16px/1.5 Segoe UI,sans-serif;color:#142f46;max-width:1180px;margin:4% auto;padding:0 2%}}
header{{color:#006d65;font-weight:600}}section{{display:flex;flex-wrap:wrap;gap:12px}}div{{background:#edf5f5;padding:12px 24px;flex:1}}b{{display:block;font-size:26px}}
table{{border-collapse:collapse;font-size:14px;width:100%}}td,th{{text-align:left;padding:9px;vertical-align:top;border-bottom:1px solid #d5e0e5;overflow-wrap:anywhere}}th{{background:#16334b;color:white}}tr{{break-inside:avoid}}</style>
<header>VARIABLE NEIGHBOUR REVIEW &nbsp; / &nbsp; 4.5 RC2 &nbsp; / &nbsp; {datetime.now():%Y-%m-%d %H:%M}</header>
<h1>{esc(Path(source).name)}</h1><p>{status} screening · {len(rows):,} of {total:,} directed pairs · {checked['Seen']:,} seen · {checked['Follow up']:,} marked for follow-up</p>
<section>{stats}</section><p>Counts above are directional. Screening made no corrections.</p>
<h2>{len(histories)} pair histories · {sum(g['investigate'] for g in histories)} to investigate · {sum(g['timing'] for g in histories)} timing alerts</h2>
<p>Follow-up marks first. Expand any of the first {len(top)} histories below. See histories.csv for all groups and pairs.csv for individual results. Investigation is not approval.</p>
<style>summary{{cursor:pointer;padding:12px;background:#edf5f5;margin:6px 0;font-weight:600}}details{{break-inside:avoid}}</style>
{''.join(parts)}
<p>Gain is the test RMS reduction before reference limiting. Depth is a percentage of median flux. Errors in the CSV are sampling errors in percentage points at fixed correction. Multiple neighbours can compete for the same signal.</p></html>"""
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        z.writestr('Campaign.html',doc)
        with z.open('histories.csv','w') as stream,io.TextIOWrapper(stream,encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['pair','rows','investigate','timing','why','pair_key'])
            for g in histories:
                w.writerow([g['label'] if not g['label'].startswith(('=','-','+','@')) else "'"+g['label'],len(g['rows']),g['investigate'],g['timing'],g['why'],g['rows'][0]['pair_key']])
        with z.open('pairs.csv','w') as stream,io.TextIOWrapper(stream,encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['rank','review','explanation',*fields])
            for i,r in enumerate(rows,1):
                vals=[i,mark(r,marks),explain(r),*(r[k] for k in fields)]
                w.writerow(["'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','@','-')) and not v.replace('-','',1).replace('.','',1).isdigit() else v for v in vals])
