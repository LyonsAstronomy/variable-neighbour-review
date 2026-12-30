"""Offline test of demo data, raw retention, blank evidence and hold protection."""
from pathlib import Path
import tempfile,sys,shutil,threading
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'app'
    shutil.copytree(Path(__file__).resolve().parents[1]/'app',root,ignore=shutil.ignore_patterns('Practice','runtime','.venv','__pycache__','LocalOGLE'))
    sys.path.insert(0,str(root))
    import practice,batch,histories,numpy as np,analysis_v3 as av
    practice.run()
    jobs=histories.load([root/'Practice'/'Attribution.csv'])
    results=[]
    batch.screen(jobs,root/'output.csv',threading.Event(),results.append)
    assert [r['status'] for r in results]==['Review candidate','Hold for review','Keep original']
    for i,key in enumerate(jobs):
        cfg=batch.prepare(jobs[key]);cfg['verified']=True
        r,z=av.analyse(cfg)
        assert r['status']==results[i]['status']
        if i:assert np.all(z[:,5]==0) and np.array_equal(z[:,1],z[:,3])
        for evidence in (['  '] if i==0 else ['Synthetic evidence']):
            try:av.export(root/'blocked.zip',r,z,None,True,'demo',evidence=evidence)
            except ValueError:pass
            else:raise AssertionError('Expected an export block')
        assert not (root/'blocked.zip').exists()
    print('PASS. Three simulated decisions and export safeguards.')
