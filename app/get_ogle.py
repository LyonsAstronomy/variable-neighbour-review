"""Make exact ID + position historical lookup from local OGLE tables."""
from pathlib import Path
import numpy as np,csv
from astropy.coordinates import SkyCoord
def build(cloud,src):
    def records(fn):
        return [r for r in map(str.split,open(fn)) if r and r[0].startswith('OGLE-'+cloud+'-ECL-')]
    old,now=(str(src/(cloud.lower()+'-'+era+'-')) for era in ('III','IV'))
    legacy={r[1]+'.'+r[2]:r[0] for r in records(old+'ident.dat')}
    rows=[r for r in records(now+'ident.dat') if len(r)>5 and r[5] in legacy]
    coordinates=SkyCoord([r[2] for r in rows],[r[3] for r in rows],unit=('hourangle','deg'))
    oldtab={r[0]:r for r in records(old+'ecl.dat') if '-' not in r[3:5]}
    tab={r[0]:r for r in records(now+'ecl.dat') if '-' not in r[3:5]}
    for r,ra,dec in zip(rows,coordinates.ra.deg,coordinates.dec.deg):
        k=r[0];prev=legacy[r[5]]
        if k not in tab or prev not in oldtab:continue
        p,t=oldtab[prev][3:5];q,u=tab[k][3:5]
        if min(float(p),float(q))<=0:continue
        yield [k,prev,round(ra,7),round(dec,7),p,t,q,round(float(u)-2450000,6)]

import hashlib,tempfile,urllib.request
base=Path(__file__).resolve().parent
def download(name,url):
    with urllib.request.urlopen(url,timeout=90) as r:
        return r.read(20000000)
def install(read=download):
    dest=base/'LocalOGLE'
    if dest.exists():raise FileExistsError('LocalOGLE already exists. No changes made.')
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        src=Path(tmp)
        out=src/'LocalOGLE'
        out.mkdir()
        for name,url,digest in csv.reader((base/'archive-links.csv').read_text().splitlines()):
            if Path(name).name!=name or not url.startswith('https://www.astrouw.edu.pl/ogle/'):raise ValueError(name)
            print('Checking',name,flush=True)
            raw=read(name,url)
            if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Archive changed or incomplete. Stopped at '+name)
            (src/name).write_bytes(raw)
        rows=[*build('SMC',src),*build('LMC',src)]
        keys={r[0]:r for r in rows}
        if len(keys)!=len(rows) or len(keys)!=29898:raise ValueError('Unexpected catalogue match count')
        with (out/'elements.csv').open('x',newline='') as h:csv.writer(h).writerows(rows)
        for era in ('III','IV'):
            folder=out/('OGLE-'+era)
            folder.mkdir()
            with folder.with_suffix('.csv').open('x',newline='') as h:
                w=csv.writer(h)
                w.writerow(['id','ra_deg','dec_deg','period','epoch','phase','file'])
                for n in ('04594','04595'):
                    key='OGLE-SMC-ECL-'+n
                    _,_,ra,dec,_,_,p,t=keys[key]
                    a=np.loadtxt(src/(era+n+'.dat'))[:,:3]
                    if np.median(a[:,0])>2e6:a[:,0]-=2450000
                    a=a[(a[:,1]>10)&(a[:,1]<23)&(a[:,2]>0)&(a[:,2]<.15)]
                    np.savetxt(folder/(key+'.dat'),a,fmt='%.17g')
                    w.writerow([key,ra,dec,p,t,.5,folder.name+'/'+key+'.dat'])
        out.rename(dest)
    print('Ready. Open the two OGLE CSVs in',dest)
if __name__=='__main__':
    if input('Download 12 files directly from OGLE for local use? See THIRD_PARTY.md for citations. Type YES to continue: ').strip()=='YES':install()
