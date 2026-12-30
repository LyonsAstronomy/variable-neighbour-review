"""Local text light curves. Split sources and bands before fitting."""
import csv,io,hashlib,math,re
from pathlib import Path
import numpy as np
from collections import defaultdict

def parse(raw):
    lines=raw.decode('utf-8-sig').splitlines()
    header=None
    vizier=any(x.startswith('LC\tEROS\t') for x in lines[:100])
    for i,line in enumerate(lines):
        s=line.strip().lstrip('#').strip()
        if not s:continue
        delim=',' if ',' in s else '\t' if '\t' in s else None
        def split(x):
            return [v.strip() for v in next(csv.reader([x],delimiter=delim))] if delim else x.split()
        names=[x.lower() for x in split(s)]
        if any(x in names for x in ['time','jd','hjd','mjd','btjd','bjd','g_transit_time','approx_hjd_minus2450000','day']):
            if line.lstrip().startswith('#') and not any(x in names for x in ['mag','m','magnitude','flux','ujy']):continue
            header=names;break
        if not line.lstrip().startswith('#') and not vizier:break
    if header is None:
        try:a=np.loadtxt(io.BytesIO(raw),ndmin=2,delimiter=',' if any(',' in x for x in lines[:1]) else None)
        except Exception:raise ValueError('Unrecognised header or invalid numeric table.')
        if a.shape[1] not in (3,7):raise ValueError('Headerless input needs 3 or 7 columns.')
        meta={}
        for line in lines[:2]:
            if line.startswith('# VNR '):
                meta=dict(x.split('=',1) for x in line.split()[2:] if '=' in x)
        return [('Numeric',meta.get('source',''),meta.get('band',''),meta.get('time','unknown'),a,0)]
    keys=set(header)
    def pick(*opts):return next((k for k in opts if k in keys),None)
    t=pick('g_transit_time','approx_hjd_minus2450000','btjd','bjd','hjd','mjd','jd','time','day')
    if 'ujy' in keys and 'dujy' in keys:fmt='ATLAS'
    elif 'rmag' in keys and 'bmag' in keys:fmt='EROS'
    elif 'g_transit_mag' in keys:fmt='Gaia'
    elif pick('pdcsap_flux','sap_flux','flux_e_s'):fmt='TESS'
    elif pick('magpsf','mag') and pick('filtercode','fid'):fmt='ZTF'
    else:fmt='Magnitude'
    if fmt in ('ZTF','Magnitude') and not (pick('mag','magpsf','magnitude') and pick('err','error','magerr','mag_error','sigmapsf','e_mag','dm','mag_err','magnitude_error')):
        raise ValueError('Need a supported magnitude and uncertainty column.')
    groups=defaultdict(list);bad=defaultdict(int);signed=set()
    for line in lines[i+1:]:
        if not line.strip() or line.lstrip().startswith('#'):continue
        d=dict(zip(header,split(line)))
        get=lambda *a:d.get(pick(*a),'')
        source=get('eros','source_id','oid','objectid','object_id','id')
        for band in (['R','B'] if fmt=='EROS' else ['G' if fmt=='Gaia' else 'T' if fmt=='TESS' else get('filtercode','fid','filter','band','f')]):
            key=(fmt,source,band,t)
            try:
                day=float(d[t])
                if fmt=='EROS':
                    k=band.lower()+'mag';m=float(d[k]);e=float(d['e_'+k])
                    if not (10<m<22 and e<.15):raise ValueError()
                elif fmt=='Gaia':
                    if any(d.get(x,'false').lower()!='false' for x in ('variability_flag_g_reject','rejected_by_photometry')):raise ValueError()
                    m=float(d['g_transit_mag']);e=1.085736*float(d['g_transit_flux_error'])/float(d['g_transit_flux'])
                elif fmt in ('TESS','ATLAS'):
                    if float(get('quality','err') or 0)!=0:raise ValueError()
                    k=pick('ujy','pdcsap_flux','sap_flux','flux_e_s')
                    f=float(d[k]);df=float(d[{'ujy':'dujy','flux_e_s':'error'}.get(k,k+'_err')])
                    if f<=0 or k=='flux_e_s':signed.add(key);continue
                    m=-2.5*math.log10(f);e=1.085736*df/f
                else:
                    if fmt=='ZTF' and 'magpsf' in keys and 'mag' not in keys:signed.add(key);continue
                    if fmt=='ZTF' and float(d.get('catflags','0'))!=0:raise ValueError()
                    m=float(get('mag','magpsf','magnitude'));e=float(get('err','error','magerr','mag_error','sigmapsf','e_mag','dm','mag_err','magnitude_error'))
                if e<=0 or not math.isfinite(day+m+e):raise ValueError()
                groups[key].append((day,m,e))
            except (KeyError,ValueError,ZeroDivisionError):bad[key]+=1
    result=[]
    for key in sorted(set(groups)|signed):
        result.append((*key,None if key in signed else np.asarray(sorted(groups[key])),bad[key]))
    if not result:raise ValueError(fmt+' • no usable measurements.')
    return result

def one(raw):
    groups=parse(raw)
    if len(groups)!=1:raise ValueError('Multiple sources or filters. Use Import folder to split them.')
    fmt,source,band,time,a,bad=groups[0]
    if a is None:raise ValueError(fmt+' • signed or differential flux requires calibrated total flux.')
    return a,dict(format=fmt,source=source,band=band,time=time,rejected=bad)

def bulk(folder,dest,notify=lambda n:None):
    folder=Path(folder).resolve();dest=Path(dest).resolve()
    catalog=folder/'stars.csv'
    metadata={}
    if catalog.exists():
        with catalog.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                sid=row['id'].strip()
                if sid in metadata:raise ValueError('Duplicate ID in stars.csv')
                metadata[sid]=row
    paths=sorted(p for p in folder.rglob('*') if p!=catalog and p.is_file() and p.suffix.lower() in ('.csv','.tsv','.txt','.dat') and not p.is_symlink())
    if not paths:raise ValueError('No supported text files found.')
    dest.mkdir(exist_ok=False)
    with (dest/'inventory.csv').open('x',encoding='utf-8-sig',newline='') as log,(dest/'stars.csv').open('x',encoding='utf-8-sig',newline='') as tab:
        writer=csv.writer(log);stars=csv.writer(tab)
        writer.writerow(['input','sha256','format','source','band','time','rows','rejected','file','status'])
        stars.writerow('id ra_deg dec_deg period epoch phase file reference minimum'.split())
        good=0;by_band=defaultdict(list)
        for n,path in enumerate(paths,1):
            name=str(path.relative_to(folder));digest=''
            if name.startswith(('=','+','-','@')):name="'"+name
            try:
                raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
                for fmt,src,band,t,a,bad in parse(raw):
                    src,band=[re.sub('[^a-zA-Z0-9_.-]','_',x).lstrip('-.')[:70] for x in (src,band)]
                    output='';status='Ready'
                    if a is None:status='Hold • signed or differential flux'
                    elif len(a)<70 or not np.isfinite(a).all() or min(a[:,2])<=0:status='Hold • insufficient or invalid photometry'
                    else:
                        good+=1
                        stem=re.sub('[^a-zA-Z0-9_.-]','_',path.stem).lstrip('-.')[:60]
                        label=f'{good:05d}_{src or stem}_{band or "single"}'
                        output=label+'.dat'
                        np.savetxt(dest/output,a,fmt='%.17g',header=f'VNR source={src} band={band} time={t}')
                        m=metadata.get(src or path.stem,{})
                        vals=[m.get(k,'') for k in ('ra_deg','dec_deg','period','epoch','phase')]
                        if all(vals):
                            try:vals=[float(x) for x in vals]
                            except ValueError:vals=['']*5
                        else:vals=['']*5
                        result=[label,*vals,output,'','']
                        stars.writerow(result)
                        if vals[0]!='':by_band[fmt+'_'+(band or 'single')+'_'+t].append(result)
                    writer.writerow([name,digest,fmt,src,band,t,len(a) if a is not None else '',bad,output,status])
            except (OSError,ValueError,IndexError,csv.Error) as exc:writer.writerow([name,digest,'','','','','','','','Check input • '+str(exc)[:180]])
            notify(n)
    for label,rows in by_band.items():
        with (dest/('ready_'+label+'.csv')).open('x',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f);writer.writerow('id ra_deg dec_deg period epoch phase file reference minimum'.split())
            writer.writerows(rows)
    return len(paths),good
