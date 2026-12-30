"""One row per directed target/neighbour hypothesis. No batch approvals."""
import csv,hashlib,io,json,sys
from pathlib import Path
from analysis_v3 import analyse,example
columns='id target donor p ep phase kind P sep epoch second reference minimum blue other quality image positions'.split()
files='target donor reference blue other'.split()
fields='id catalogue target_id neighbour_id pair_key alignment phase_early phase_late pooled_phase split_state alignment_note status improvement_pct raw_depth preview_depth raw_se_pp preview_se_pp depth_warning proposed_pct reliability spatial image_count calibrated_count multi_epoch_count aperture_rms_pct lower_gain_available shape_cosine response overlap lag lag_se reason signature'.split()
fields.extend('phase_lag phase_se phase_bound weak_early weak_late weak_score weak_margin weak_peak weak_note'.split())
fields.extend('timing_id historical_period historical_epoch historical_shift historical_depth current_depth shape_phase'.split())
def image_list(folder,text):
    return '|'.join(str((folder/v.strip()).resolve()) for v in text.split('|') if v.strip())
def neighbours(table,folder):
    import numpy as np
    from scipy.spatial import cKDTree
    needed={'id','ra_deg','dec_deg','period','epoch','phase'}
    if not needed<=set(table.fieldnames) or set(table.fieldnames)-needed-{'file','reference','minimum','image'}:
        raise ValueError('Use the star list headers shown in stars.csv.')
    stars=[];seen=set()
    for i,r in enumerate(table,2):
        if None in r:raise ValueError(f'Extra columns on row {i}.')
        row={k:(v or '').strip() for k,v in r.items()}
        key=row['id']
        if not key or key in seen or key.startswith(('=','-','+','@')) or any(x in key for x in ('/','\\',':',' → ')):
            raise ValueError(f'Check star ID on row {i}.')
        seen.add(key)
        ra,dec=float(row['ra_deg']),float(row['dec_deg'])
        if not (0<=ra<360 and -90<=dec<=90):raise ValueError(f'Check coordinates on row {i}.')
        row['file']=str((folder/(row.get('file') or key+'.dat')).resolve())
        pixel=folder/'pixels'/key
        if row.get('image'):row['image']=image_list(folder,row['image'])
        elif pixel.is_dir() and key not in ('.','..'):
            row['image']='|'.join(str(p) for p in sorted(pixel.iterdir()) if p.is_file() and p.name.lower().endswith(('.fits','.fit','.fits.gz','.gz','.zip')))
        if row.get('reference'):row['reference']=str((folder/row['reference']).resolve())
        stars.append(row)
    if len(stars)<2:raise ValueError('Need at least two stars.')
    ra,dec=np.deg2rad([[float(r[k]) for r in stars] for k in ('ra_deg','dec_deg')])
    xyz=np.c_[np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)]
    tree=cKDTree(xyz);jobs={}
    for i,row in enumerate(stars):
        for j in sorted(tree.query_ball_point(xyz[i],np.deg2rad(10/3600))):
            if i==j:continue
            sep=np.rad2deg(2*np.arcsin(np.linalg.norm(xyz[i]-xyz[j])/2))*3600
            if not .6<=sep<=10:continue
            other=stars[j]
            jobs[row['id']+' → '+other['id']]=dict(target=row['file'],donor=other['file'],p=row['period'],
                ep=row['epoch'],phase=row['phase'],kind='EB',P=other['period'],sep=str(sep),epoch=other['epoch'],
                second=other['phase'],reference=row.get('reference',''),minimum=row.get('minimum',''),
                blue='',other='',quality='',verified=False,image=row.get('image',''),
                positions=' '.join(v[z] for v in [row,other] for z in ('ra_deg','dec_deg')))
    if not jobs:raise ValueError('No pairs within 0.6 to 10 arcsec.')
    return jobs
def read(path):
    path=Path(path).resolve()
    table=csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig')))
    if table.fieldnames and 'ra_deg' in table.fieldnames and len(set(table.fieldnames))==len(table.fieldnames):
        return neighbours(table,path.parent)
    if not table.fieldnames or len(set(table.fieldnames))!=len(table.fieldnames) or not set(columns[:9])<=set(table.fieldnames):
        raise ValueError('Check headers against catalogue.csv. Keep p and P distinct.')
    if set(table.fieldnames)-set(columns):raise ValueError('Unknown columns. Use the supplied catalogue headers.')
    jobs={}
    for i,r in enumerate(table,2):
        if None in r:raise ValueError(f'Extra columns on row {i}.')
        row={k:(v or '').strip() for k,v in r.items()}
        key=row.pop('id')
        if not key or key in jobs or key.startswith(('=','+','-','@')):raise ValueError(f'Use a unique, safe ID on row {i}.')
        cfg={k:row.get(k,'') for k in columns[1:]}
        cfg.update(verified=False,second=cfg['second'] or '.5')
        cfg['image']=image_list(path.parent,cfg['image'])
        for k in files:
            if cfg[k]:cfg[k]=str((path.parent/cfg[k]).resolve())
        jobs[key]=cfg
    if not jobs:raise ValueError('Empty catalogue.')
    return jobs

def prepare(cfg):
    value=cfg['quality'].lower()
    if value not in ('','0','1','true','false'):raise ValueError('Quality must be 0 or 1.')
    return dict({k:v for k,v in cfg.items() if k!='_history'},quality=value in ('1','true'))

def signature(cfg):
    h=hashlib.sha256(b'4.5 RC2'+json.dumps(cfg,sort_keys=True).encode())
    from ephemeris import checksum
    h.update(checksum())
    for k in files:
        if cfg[k]:h.update(hashlib.sha256(Path(cfg[k]).read_bytes()).digest())
    from images import paths
    from aperture import companion
    for path in paths(cfg.get('image','')):
        h.update(hashlib.sha256(path.read_bytes()).digest())
        mask=companion(path)
        h.update(hashlib.sha256(mask.read_bytes()).digest() if mask.exists() else b'FITS')
    return h.hexdigest()
def original_only(cfg,reason):
    from analysis_v3 import load,np
    from alignment import check
    a,_,_=load(cfg['target'])
    p=float(cfg['p']);ep=float(cfg['ep'])
    if not np.isfinite([p,ep]).all() or p<=0:raise ValueError('Check target period and epoch.')
    align=check(*a[:,:3].T,(a[:,0]-ep)/p)
    from ephemeris import compare
    compare(cfg,a,align)
    return dict(screen_only=True,holds=[reason],alignment=align,inputs=cfg),a

def store_alignment(record,align):
    if d:=align.get('comparison'):
        record.update(timing_id=d['star'],historical_period=d['historical']['period'],
                      historical_epoch=d['historical']['epoch'],historical_shift=d['shift'],
                      historical_depth=d['historical']['depth'],current_depth=d['current']['depth'],shape_phase=d['shape'])
    record.update(pooled_phase=align.get('pooled_phase',''),split_state=align.get('split_state',align['state']),
                  alignment=align['state'],phase_early=align.get('early',''),phase_late=align.get('late',''),alignment_note=align['note'])

def screen(jobs,path,stop,notify,previous=None):
    old={}
    if previous:
        with open(previous,encoding='utf-8-sig',newline='') as f:
            rd=csv.DictReader(f)
            if rd.fieldnames!=fields:raise ValueError('Select a Version 4.5 screening CSV to resume.')
            old={x['id']:x for x in rd}
    with open(path,'x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        for key,row in jobs.items():
            if stop.is_set():break
            record=dict.fromkeys(fields,'');record['id']=key
            record.update(row.get('_history',{}))
            try:
                cfg=prepare(row)
                sig=signature(cfg)
                if old.get(key,{}).get('signature')==sig and old[key]['status'] in ['Weak signal','Limited coverage','Keep original','Hold for review','Research lead','Spatial lead','Review candidate','Lower-gain review candidate']:
                    record=old[key]
                else:
                    r,_=analyse(cfg,screen=True)
                    if signature(cfg)!=sig:raise ValueError('File changed during screening.')
                    audit=r.get('reliability',{})
                    sky=r.get('spatial',{})
                    series=sky.get('series',[])
                    record['multi_epoch_count']=sum('borrowed' in d for d in series)
                    err=r.get('depth_error',{})
                    store_alignment(record,r['alignment'])
                    for k,v in r.get('phase_check',{}).items():record['phase_'+k]=v
                    weak=r.get('weak',{})
                    for k,v in zip(('early','late','combined','margin','peak','note'),('early','late','score','margin','peak','note')):
                        record['weak_'+v]=weak.get(k,'')
                    record.update(raw_se_pp=err.get('raw_se',''),preview_se_pp=err.get('preview_se',''),depth_warning=err.get('warning',''))
                    record.update(calibrated_count=sum('offset' in d for d in series),aperture_rms_pct='|'.join(str(round(d['estimate_pct'],5)) if 'estimate_pct' in d else 'NA' for d in series),lower_gain_available=int(bool(r.get('aperture_rescue') or r.get('lower_gain_fit') and not r['holds'])))
                    record.update(spatial=sky.get('grade',''),image_count=len(sky.get('series',[])))
                    record.update({x:audit.get(x,'') for x in ('shape_cosine','response','overlap','lag','lag_se')})
                    record.update(status=r['status'],signature=sig,improvement_pct=r['standard']['improvement_pct'],reliability=audit.get('decision',''),
                                  raw_depth=r.get('raw_depth',''),preview_depth=r.get('preview_depth',''),
                                  proposed_pct=0 if audit and r['holds'] else r.get('reference_check',{}).get('proposed_pct',''),
                                  reason=' | '.join(r['holds']) or r.get('partial',''))
            except Exception as exc:
                if str(exc).startswith(('Need more out-of-eclipse nights','Sparse neighbour phase coverage','Too little time coverage','Need 70+ finite rows','Insufficient reference phase coverage','Unresolved harmonic overlap')):
                    try:
                        raw,_=original_only(cfg,str(exc))
                        if signature(cfg)!=sig:raise ValueError('Input changed during screening.')
                        store_alignment(record,raw['alignment'])
                        record.update(status='Keep original' if str(exc).startswith('Unresolved') else 'Limited coverage',reason=str(exc),signature=sig)
                    except Exception as err:
                        record.update(status='Input error',reason='Check target — '+str(err)[:250])
                else:record.update(status='Input error',reason='Check input — '+str(exc)[:300])
            writer.writerow(record);f.flush();notify(record)
if __name__=='__main__':
    import argparse,threading
    p=argparse.ArgumentParser()
    p.add_argument('catalogue');p.add_argument('output');p.add_argument('--resume')
    args=p.parse_args()
    from collections import Counter
    counts=Counter()
    screen(read(args.catalogue),args.output,threading.Event(),lambda r:counts.update([r['status']]),args.resume)
    print(counts)



