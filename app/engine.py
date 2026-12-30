"""One independently measured neighbour per fit. Input magnitudes in one band."""
import numpy as np
from scipy.spatial import cKDTree
def H(t,p,n):
 a=2*np.pi*(t[:,None]%p)/p*np.arange(1,n+1)
 return np.c_[np.ones(len(t)),np.cos(a),np.sin(a)]
def fit(X,y,w):
 v=w
 for _ in range(6):
  b=np.linalg.lstsq(X*v[:,None],y*v,rcond=1e-7)[0]
  r=y-X@b
  v=w*np.sqrt(np.minimum(1,max(.001,4*np.median(abs(r)))/(abs(r)+1e-10)))
 return b
def run(a,b,p,epoch,secondary,cp,sep,kind='Cepheid',veto=False,metadata=True,other_epoch=None,other_secondary=.5,threshold=.15):
 if not (.6<=sep<=10) or veto:raise ValueError('Identity or separation veto. Preserve raw photometry.')
 if kind not in ['RR','EB','Cepheid','LPV'] or not (p>0 and cp>0 and 0<secondary<1):raise ValueError('Check periods and secondary phase')
 for z in [a,b]:
  if z.ndim!=2 or len(z)<70 or z.shape[1]<3 or not np.isfinite(z).all() or min(z[:,2])<=0:raise ValueError('Need 70+ valid rows with time, magnitude and positive uncertainty')
 t,m,e=a[:,:3].T;u,y,s=b[:,:3].T
 if np.ptp(t)<4*p:raise ValueError('Too little time coverage')
 if kind!='LPV' and min(abs(i/p-j/cp) for i in range(1,16) for j in range(1,16))*np.ptp(t)<2:raise ValueError('Unresolved harmonic overlap. Preserve target.')
 f=10**(-.4*(m-np.median(m)));h=10**(-.4*(y-np.median(y)))
 valid=np.ones(len(t),bool)
 if kind=='LPV':
  dist,k=cKDTree(u[:,None]).query(t[:,None]);valid=dist<=min(2,cp/30)
  z=h[k]-np.median(h)
  if valid.mean()<.8:raise ValueError('LPV needs near-simultaneous measurements on 80% of target rows')
 else:
  n={'RR':8,'EB':16,'Cepheid':5}[kind]
  if np.diff(np.sort(np.r_[0,(u/cp)%1,1])).max()>.09:raise ValueError('Sparse neighbour phase coverage')
  c=fit(H(u,cp,n),h,1/np.hypot(s,.01));c[0]=0
  z=H(t,cp,n)@c
 x=(t-epoch)/p
 ok=valid&(abs((x+.5)%1-.5)>.13)&(abs((x-secondary+.5)%1-.5)>.13)
 days,g,N=np.unique(np.floor(t),return_inverse=True,return_counts=True);g=g.ravel()
 train=ok&(t<np.quantile(days,.65));test=ok&~train
 if min(len(np.unique(g[q])) for q in (train,test))<25:raise ValueError('Need more out-of-eclipse nights')
 w=1/(np.hypot(e,.01)*np.sqrt(N[g]))
 X=H(t,p,3);Z=np.ones((len(t),1))
 if metadata and a.shape[1]>3:
  M=a[:,3:];M=np.clip((M-M[train].mean(0))/np.maximum(M[train].std(0),1e-8),-3,3)
  Z=np.c_[Z,M];X=np.c_[X,M]
 A=np.c_[X,Z*z[:,None]]
 def est(B,q):return fit(B[q],f[q],w[q])
 def rms(r):return np.sqrt(np.average(r[test]**2,weights=w[test]**2))
 base=rms(f-X@est(X,train));c=est(A,train);after=rms(f-A@c)
 gain=Z@c[X.shape[1]:];check=Z@est(A,test)[X.shape[1]:]
 ind=np.std(z[ok]-X[ok]@np.linalg.lstsq(X[ok],z[ok],rcond=None)[0])/max(np.std(z[ok]),1e-10)
 full=Z@est(A,ok)[X.shape[1]:]
 clean=f-np.where(valid,full*z,0)
 accept=bool(base>0 and after<(1-threshold)*base and np.median(gain)>0 and np.mean(full<0)<.05 and np.linalg.norm(check-gain)<.5*np.linalg.norm(gain) and ind>.7 and min(clean)>0)
 caution=''
 if kind=='EB' and accept:
  if other_epoch is None:
   caution='Missing neighbour epoch for reverse test'
  else:
   try:
    rev,_=run(b,a,cp,other_epoch,other_secondary,p,sep,'EB',metadata=False)
    if rev['improvement_pct']>=15:caution='Both directions improve scatter'
   except ValueError:caution='Reverse test unavailable'
  if caution:accept=False
 reasons=[]
 if base<=0:reasons.append('No measurable baseline scatter.')
 elif after>=(1-threshold)*base:reasons.append(f'Scatter improvement {100*(1-after/base):.3f}% must exceed {100*threshold:g}%.')
 if np.median(gain)<=0:reasons.append(f'Median response {np.median(gain):.4g} must be positive.')
 if np.mean(full<0)>=.05:reasons.append(f'Negative response on {100*np.mean(full<0):.2f}% of rows, need below 5%.')
 diff=np.linalg.norm(check-gain);size=np.linalg.norm(gain)
 if diff>=.5*size:reasons.append(f'Response changed by {100*diff/size:.2f}%, need below 50%.' if size else 'Cannot verify stability with zero response.')
 if ind<=.7:reasons.append(f'Independence {ind:.3f} must exceed 0.70.')
 if min(clean)<=0:reasons.append(f'Minimum corrected flux {min(clean):.4g} must be positive.')
 if caution:reasons.append(caution+(f" (reverse {rev['improvement_pct']:.2f}%, limit below 15%)." if 'rev' in locals() else ''))
 if not accept:clean=f
 mag=m-2.5*np.log10(clean/f)
 return dict(reasons=reasons,candidate=accept,caution=caution,improvement_pct=round(float(100*(1-after/max(base,1e-12))),2),test_nights=len(np.unique(g[test])),independence=round(float(ind),3)),np.c_[t,m,e,mag,e*f/clean,f-clean,valid,ok,test]

