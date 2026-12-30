import sys,os,io,hashlib,json,subprocess,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(here/'.mpl'))
from engine import run,np
from survey import one
from reference import restrict
from reliability import check
from images import check_images
from eclipse_error import uncertainty

def example():
    folder=here/'Practice'/'Early'
    return dict(target=str(folder/'SIM-04595.dat'),donor=str(folder/'SIM-04594.dat'),
        p='1.6',ep='10000',phase='.5',P='7.7',sep='1.56',kind='EB',
        epoch='10000',second='.5',blue='',other='',reference='',minimum='',image='',positions='',matched=False,quality=False,verified=False)

def load(path):
    raw=Path(path).read_bytes()
    a,meta=one(raw)
    if len(a)<70 or a.shape[1]<3 or not np.isfinite(a).all() or min(a[:,2])<=0:
        raise ValueError('Each file needs 70+ finite rows with time, magnitude and positive error.')
    return a,hashlib.sha256(raw).hexdigest(),meta

def analyse(cfg,*,screen=False):
    cfg=dict(cfg)
    if not screen and not cfg['verified']:raise ValueError('Confirm independent source identity and matching time and filter conventions first.')
    blue=bool(cfg['blue'] or cfg['other'])
    names=['target','donor']+(['blue','other'] if blue else [])
    if cfg.get('reference'):
        names.append('reference')
        if not cfg.get('minimum'):raise ValueError('Supply the lowest justified reference response or withhold the correction.')
    elif cfg.get('minimum'):raise ValueError('Missing reference file.')
    if any(not cfg[x].strip() for x in names):raise ValueError('Select both files for each band.')
    records={x:load(cfg[x]) for x in names}
    meta={k:v[2] for k,v in records.items()}
    for group in (['target','donor','reference'],['blue','other']):
        if len({meta[k]['band'] for k in group if k in meta and meta[k]['band']})>1:
            raise ValueError('Different recognised passbands. Use matching files.')
    if len({v['time'] for v in meta.values() if v['time']!='unknown'})>1:
        raise ValueError('Incompatible time headers. Reconcile time conventions first.')
    hashes={x:v[1] for x,v in records.items()}
    if len(set(hashes.values()))!=len(names):raise ValueError('Duplicate photometry files. Verify the source and filter.')
    a,b=[records[x][0] for x in names[:2]]
    p,ep,phase,P,sep,second=[float(cfg[x]) for x in ('p','ep','phase','P','sep','second')]
    eb=cfg['kind']=='EB'
    epoch=float(cfg['epoch']) if eb and cfg['epoch'] else None
    if eb and (epoch is None or not 0<second<1):raise ValueError('Enter the EB neighbour epoch and secondary phase.')
    if not np.isfinite([p,ep,phase,P,sep,second,epoch or 0]).all():raise ValueError('Enter finite orbital parameters.')
    if cfg['quality'] and a.shape[1]!=7:raise ValueError('Quality mode needs seven target columns.')
    if blue and (not eb or phase!=.5 or second!=.5):raise ValueError('Two-band timing requires two EBs with secondary phases of 0.5.')
    args=(p,ep,phase,P,sep,cfg['kind'])
    def test(metadata):
        return run(a,b,*args,metadata=metadata,other_epoch=epoch,other_secondary=second)
    base,z=test(False)
    report=dict(version='4.5 RC2',inputs=cfg,sha256=hashes,standard=base,screen_only=screen,formats=meta)
    holds=[]
    if not base['candidate']:holds.append(' '.join(base['reasons']) or 'Standard fit failed. Keep the original.')
    if cfg['quality']:
        q,_=test(True);report['quality']=q
        if not q['candidate']:holds.append('Quality fit. '+' '.join(q['reasons']))
    if blue:
        arrays=[records[x][0][:,:3] for x in names[:4]]
        if min(map(len,arrays))<150:raise ValueError('Two-band timing needs 150+ measurements in each file.')
        payload=json.dumps([v.tolist() for v in arrays]+[p,ep,P])
        from timing import evaluate
        timing=evaluate(*arrays,p,ep,P);report['timing']=timing
        if not timing['guard'] or not timing['blue_support']:holds.append(' '.join(t for k,t in [('guard','Timing check failed.'),('blue_support','Blue support failed.')] if not timing[k]))
    lead=False
    lower=False
    if cfg.get('image'):
        report['spatial']=check_images(cfg)
    evidence=report.get('spatial',{}).get('grade')
    support=evidence in ('Single','Repeated')
    if cfg.get('reference'):
        ref=records['reference'][0]
        if any(np.array_equal(ref[:,:2],d[:,:2]) for d in (a,b)):
            raise ValueError('Reference duplicates an input series.')
        if not .1<=float(cfg['minimum'])<=1:raise ValueError('Reference minimum must be 0.1 to 1.')
        try:
            audit=check(cfg,a,b,ref)
        except (ValueError,np.linalg.LinAlgError) as exc:
            audit=dict(flags=[str(exc)],timing=False,consistent=False,passed=False)
        flags=list(audit['flags'])
        if not audit['timing'] or audit['lag_se']>=.006:
            flags.append('Neighbour phase is inconsistent or uncertain.')
        audit['decision']='Hold' if flags else 'Consistent' if audit['passed'] else 'Borderline'
        report['reliability']=audit
        if base['candidate']:
            diagnostic,z=restrict(cfg,z,b,ref)
            report['reference_check']=diagnostic
            if diagnostic['hold']:holds.append(diagnostic['hold'])
            holds.extend(flags)
        elif (not flags or support) and len(holds)==1 and not blue and not cfg['quality']:
            extra,trial=run(a,b,*args,metadata=False,other_epoch=epoch,other_secondary=second,threshold=.05)
            if extra['candidate']:
                lower=bool(eb and not evidence and not flags and audit.get('passed'))
                response=float(cfg['minimum'])
                diagnostic,limited=restrict(cfg if lower else dict(cfg,minimum=min(.25,response)),trial,b,ref)
                if lower and not diagnostic['hold'] and diagnostic['proposed_pct']<=2:
                    report['lower_gain_fit']=extra
                    lead=True
                if not diagnostic['hold'] and diagnostic['proposed_pct']<=1.5:
                    report['secondary']=diagnostic
                    lead=True
    x=(a[:,0]-ep)/p%1
    from alignment import check as check_alignment
    report['alignment']=check_alignment(a[:,0],a[:,1],a[:,2],x)
    from ephemeris import compare
    compare(cfg,a,report['alignment'])
    core=abs(x-.5)>.47;outside=z[:,7].astype(bool)
    def depth(m):
        f=10**(-.4*(m-np.median(a[:,1])))
        return float(100*(f[outside].mean()-f[core].mean()))
    report.update(core=int(sum(core)),outside=int(sum(outside)))
    if core.sum()>=5 and np.all(z[core,6]):
        report.update(raw_depth=depth(z[:,1]),preview_depth=depth(z[:,3]))
        if report['preview_depth']<=0:holds.append('No positive primary eclipse remains.')
    else:holds.append('Need five or more covered primary-core observations and complete core coverage.')
    if lead and len(holds)==1 and 'raw_depth' in report and depth(limited[:,3])>0:
        holds[0]='Research lead only. '+holds[0]+' Independent attribution required.'
        report['lead']=True
        if lower:
            report.update(assisted=True,reference_check=diagnostic,preview_depth=depth(limited[:,3]))
            report.pop('lead')
            z=limited
            holds.clear()
        elif evidence=='Repeated' and not flags:
            report['aperture_rescue']=True
            if cfg.get('matched') is True:
                report['assisted']=True
                report.pop('lead')
                report['reference_check']=diagnostic
                report['preview_depth']=depth(limited[:,3])
                z=limited
                holds.clear()
    if evidence:
        if evidence=='Conflict':
            report.pop('lead',None)
            holds.insert(0,'The pixel map favours the target or a mixture. Withhold correction.')
        elif evidence!='Repeated' and not holds:
            report['lead']=True
            holds.append('Need neighbour support in two separate time intervals. Review only.')
        elif support and base['candidate'] and holds and not blue and not cfg['quality'] and cfg.get('reference') and not diagnostic['hold'] and 'preview_depth' in report and report['preview_depth']>0:
            report['lead']=True
        if report.get('lead') and support:
            holds.insert(0,'Spatial lead only. Resolve any timing or reference disagreement independently.')
    # A timing discrepancy invalidates the static eclipse mask, including assisted previews.
    timing_hold=report['alignment']['state'] in ('Offset','Drift','Possible')
    if timing_hold:
        holds.insert(0,'Check changing eclipse timing before correction. Verify the epoch and both minima.')
        report.pop('assisted',None)
    if eb and (base['candidate'] or report.get('assisted')):
        from phasecheck import measure
        try:
            lag,se=measure(a,b,p,P,outside)
            bound=abs(lag)+1.64*se
            report['phase_check']=dict(lag=lag,se=se,bound=bound)
            if bound>=.008:
                holds.append(f'Neighbour timing uncertain or shifted. |{lag:+.5f}| + 1.64 × {se:.5f} = {bound:.5f} cycles, need below 0.008.')
        except (ValueError,np.linalg.LinAlgError,FloatingPointError) as exc:
            holds.append('Cannot verify neighbour timing. '+str(exc))
        if holds:report.pop('assisted',None)
    if eb and not holds:
        # A small absolute lag can still differ significantly from zero.
        reasons=[]
        if not cfg.get('reference'):
            reasons.append('No resolved target reference')
        else:
            if abs(audit['lag'])>2*audit['lag_se'] or abs(lag)>2*se:
                reasons.append('A fitted lag exceeds twice its formal error')
        cap=.5
        if report.get('lower_gain_fit'):
            cap=.4
            reasons=['Lower gain with an independent reference']
        if reasons:
            d=report.get('reference_check')
            fraction=min(1.,cap*d['standard_pct']/d['proposed_pct']) if d else .5
            if fraction<1:
                raw=10**(-.4*(z[:,1]-np.median(z[:,1])))
                z[:,5]*=fraction
                after=raw-z[:,5]
                if not np.all(after>0):raise ValueError('Nonpositive protected flux.')
                z[:,3]=z[:,1]-2.5*np.log10(after/raw)
                z[:,4]=z[:,2]*raw/after
                report['preview_depth']=depth(z[:,3])
                report['partial']=reasons[0]+f'. Preview removes at most {cap:.0%} of the fitted waveform. Residual leakage is expected.'
                if report['preview_depth']<=0:holds.append('No positive primary eclipse remains.')
                if d:
                    d['proposed_pct']*=fraction
                    d['reserved_pct']=d['standard_pct']-d['proposed_pct']
                    if d['proposed_pct']<=.5:holds.append('At most 0.5% remains after the mixture safeguard.')
    if holds:
        report.pop('assisted',None)
        z[:,3:5]=z[:,1:3];z[:,5]=0
        if 'raw_depth' in report:report['preview_depth']=report['raw_depth']
    if 'raw_depth' in report:
        report['depth_error']=uncertainty(z,core,outside)
    report['holds']=holds
    report['status']='Keep original' if not base['candidate'] else 'Hold for review' if holds else 'Review candidate'
    if report.get('assisted'):report['status']='Lower-gain review candidate'
    if report.get('lead'):report['status']='Research lead'
    if report.get('lead') and support:report['status']='Spatial lead'
    if eb and not base['candidate'] and not report.get('assisted'):
        from weak import check as weak_check
        try:
            w=weak_check(a,b,p,P,outside)
        except (ValueError,np.linalg.LinAlgError,FloatingPointError):
            w=dict(lead=False,note='Weak check unavailable. Check sampling and input scale.')
        report['weak']=w
        if w['lead'] and report['status']=='Keep original' and not timing_hold and not (blue or evidence or cfg.get('reference') or cfg['quality']) and not base['caution'] and len(holds)==1 and report['core']>=5 and report.get('raw_depth',0)>0:
            report['status']='Weak signal'
            holds.insert(0,'Review only. A shared signal can be intrinsic. Never subtract from this flag.')
    report['limits']='Exact matches can erase real variability even with a reference. Formal errors exclude template and coefficient uncertainty. Constant dilution is unresolved.'
    return report,z

def export(path,report,z,figure,approved=False,notes='',*,evidence=''):
    if report.get('screen_only'):raise ValueError('Recheck the individual pair before exporting.')
    if approved and report['inputs'].get('kind')=='EB' and not report.get('phase_check',{}).get('bound',1)<.008:
        raise ValueError('A passing binary phase check is required.')
    if approved and (report.get('status')=='Weak signal' or report.get('alignment',{}).get('state') in ('Drift','Offset','Possible') or report['holds'] or not (report['standard']['candidate'] or report.get('assisted')) or not notes.strip()):
        raise ValueError('Correction requires a passing candidate and written review.')
    if approved and (not isinstance(evidence,str) or not evidence.strip()):
        raise ValueError('Document independent attribution before exporting a provisional correction.')
    for key,digest in report['sha256'].items():
        if hashlib.sha256(Path(report['inputs'][key]).read_bytes()).hexdigest()!=digest:
            raise ValueError('An input changed. Analyse again.')
    for r in report.get('spatial',{}).get('series',[]):
        from aperture import companion
        side=companion(r['file'])
        if (hashlib.sha256(side.read_bytes()).hexdigest() if side.exists() else None)!=r['mask_info'].get('sha256'):
            raise ValueError('Aperture changed. Run checks again.')
        if hashlib.sha256(Path(r['file']).read_bytes()).hexdigest()!=r['sha256']:
            raise ValueError('An image changed. Run checks again.')
    record=dict(report,review_notes=notes,approved_copy=approved,attribution_evidence=evidence.strip() if approved else '',
                attribution_warning='An exact phase match cannot establish the source. Evidence is supplied by the observer.')
    buf=io.BytesIO()
    figure.savefig(buf,format='png',dpi=155,bbox_inches='tight')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as out:
        out.writestr('assessment.json',json.dumps(record,indent=2,allow_nan=False))
        out.writestr('preview.png',buf.getvalue())
        if 'spatial' in report:
            from images import plot
            for i,r in enumerate(report['spatial']['series'],1):
                image=io.BytesIO()
                plot(dict(series=[r])).savefig(image,format='png',dpi=140)
                out.writestr(f'pixels-{i}.png',image.getvalue())
        if approved:
            table=io.StringIO()
            np.savetxt(table,z,delimiter=',',header='day,raw_mag,error,review_mag,formal_error,removed_relative_flux,covered,outside,test',comments='')
            out.writestr('provisional.csv',table.getvalue())


