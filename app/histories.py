"""One view per source pair. The scientific record stays directional."""
import csv,math,re,json,hashlib
from pathlib import Path
from collections import defaultdict,Counter
from batch import read
import campaign as cp
def clean(key):
    m=re.fullmatch(r'\d+_(OGLE-[A-Za-z0-9-]+)_[A-Za-z0-9.-]+',key)
    return m[1] if m else key
def short(key):
    return key.removeprefix('OGLE-SMC-ECL-').removeprefix('OGLE-LMC-ECL-').removeprefix('SIM-')
def load(paths):
    paths=sorted({Path(p).resolve() for p in paths},key=str)
    jobs={};coords={};labels=set()
    for path in paths:
        name=path.stem
        if sum(p.stem==name for p in paths)>1:name=path.parent.name+' / '+name
        if name in labels:raise ValueError('Choose distinct catalogue or folder names.')
        labels.add(name)
        with path.open(encoding='utf-8-sig') as f:stars='ra_deg' in next(csv.reader(f),[])
        for key,cfg in read(path).items():
            uid=f'[{name}] {key}' if len(paths)>1 else key
            if uid in jobs:raise ValueError('Duplicate row identifier.')
            if stars:
                a,b=map(clean,key.split(' → '))
                ra,dec,rb,db=map(float,cfg['positions'].split())
                for k,pos in ((a,(ra,dec)),(b,(rb,db))):
                    ra0,d0=coords.setdefault(k,pos)
                    if math.hypot((pos[0]-ra0)*math.cos(math.radians(d0)),pos[1]-d0)*3600>.3:
                        raise ValueError(f'Positions for {k} differ by more than 0.3 arcsec. Verify IDs or open separately.')
                if a==b:raise ValueError('Ambiguous source IDs after shortening. Check the star catalogue.')
                identity=['stars',*sorted([a,b])]
            else:
                a,b=[Path(cfg[x]).stem for x in ('target','donor')]
                identity=['paths',hashlib.sha256(json.dumps(sorted([cfg['target'],cfg['donor']])).encode()).hexdigest()]
            cfg['_history']=dict(catalogue=name,target_id=a,neighbour_id=b,
                pair_key=json.dumps(identity,ensure_ascii=False))
            jobs[uid]=cfg
    return jobs

def gain(r):
    value=r.get('improvement_pct')
    return -1e9 if value in ('',None) else float(value)
def offset(r):return r.get('alignment') in ('Offset','Drift','Possible')
def interesting(r):return gain(r)>=5 or r['status'] in ('Review candidate','Lower-gain review candidate','Weak signal','Research lead','Spatial lead')
def choice(r):
    return (r['status'] not in ('Review candidate','Lower-gain review candidate'),not interesting(r),not offset(r),-gain(r),cp.rank(r))
def group(rows):
    buckets=defaultdict(list)
    for r in rows:buckets[r.get('pair_key') or r['id']].append(r)
    result=[]
    for rr in buckets.values():
        rr.sort(key=choice)
        r=rr[0]
        if len(rr)==1 and (not r.get('pair_key') or r['pair_key'].startswith('["paths"')):label=r['id']
        else:label=' ↔ '.join(sorted([short(r['target_id']),short(r['neighbour_id'])]))
        flags=[]
        best=max(map(gain,rr))
        if any(s['status'] in ('Review candidate','Lower-gain review candidate') for s in rr):flags.append('Candidate')
        if len({s.get('target_id') for s in rr if gain(s)>=5})>1:flags.append('Both directions')
        if any(s['status']=='Weak signal' for s in rr):flags.append('Weak signal · review only')
        if best>=5:flags.append(f'Gain up to {best:.1f}%')
        if any(offset(s) for s in rr):flags.append('Check timing' if any(s.get('alignment') in ('Drift','Offset') for s in rr) else 'Possible offset')
        if any(s['status']=='Limited coverage' for s in rr):flags.append('Limited coverage')
        if any(s['status']=='Input error' for s in rr):flags.append('Input error')
        result.append(dict(id=r['id'],label=label,rows=rr,best=best,why=' · '.join(flags) or cp.explain(r),
                           investigate=any(interesting(s) for s in rr),timing=any(offset(s) for s in rr)))
    result.sort(key=lambda g:(not g['investigate'],g['rows'][0]['status'] not in ('Review candidate','Lower-gain review candidate'),not g['timing'] if not g['investigate'] else False,-g['best'],g['label']))
    return result
def categories(g):
    tags={'All'}
    if g['investigate']:tags.add('Investigate')
    if g['timing']:tags.add('Timing')
    for r in g['rows']:
        tags.add(r['status']);tags.add(cp.groups[r['status']])
    return tags
def matches(r,kind,marks):
    if kind=='Sparse timing':return r.get('alignment')=='Sparse'
    if kind=='Investigate':return interesting(r)
    if kind=='Timing':return offset(r)
    return kind in ('All',r['status'],cp.groups[r['status']],cp.mark(r,marks) or 'Unseen')
def direction(r):
    if not r.get('target_id'):return r['id']
    return short(r['target_id'])+' → '+short(r['neighbour_id'])
def describe(r):
    name=r['id'] if r.get('pair_key','').startswith('["paths"') else direction(r)
    gain_label=str(r['improvement_pct'])+'%' if r.get('improvement_pct')!='' else 'Unavailable'
    return f"{r.get('catalogue','')}   {name}   /   {r['status']}   /   {gain_label}"

def preferred(rows,query,kind,marks):
    valid=[i for i,r in enumerate(rows) if matches(r,kind,marks)]
    query=query.strip().casefold()
    if query:
        for i in valid:
            target=rows[i].get('target_id','')
            if query in (target.casefold(),short(target).casefold()):return i
    return valid[0] if valid else 0

def alternatives(rows,i):
    if not 0<=i<len(rows):return None,None
    src=rows[i]
    target=src.get('target_id')
    if not target:return None,None
    reverse=next((j for j,r in enumerate(rows) if j!=i and r.get('catalogue')==src['catalogue'] and r['target_id']==src['neighbour_id'] and r['neighbour_id']==target and target!=src['neighbour_id']),None)
    epochs=[j for j,r in enumerate(rows) if r.get('target_id')==target and r.get('neighbour_id')==src['neighbour_id']]
    return reverse,epochs[(epochs.index(i)+1)%len(epochs)] if len(epochs)>1 else None
