"""Original artificial data for practising the workflow. No survey measurements."""
from pathlib import Path
import csv,random,math
base=Path(__file__).resolve().parent
def run():
    attribution_demo()
    rng=random.Random(43777)
    for label,lo,hi,period,epoch in [('Early',2400,4600,1.59998,5000.0),('Late',6500,10200,1.6,10000.0)]:
        folder=base/'Practice'/label
        folder.mkdir(parents=True,exist_ok=True)
        a=[];b=[]
        for t in sorted(rng.uniform(lo,hi) for _ in range(1250)):
            def dip(p,z,w):
                return math.exp(-.5*((((t-z)/p+.5)%1-.5)/w)**2)
            signal=.19*dip(7.7,10000,.019)+.09*dip(7.7,10003.85,.022)
            y=17+.55*dip(period,epoch,.021)+.3*dip(period,epoch+.48*period,.027)+.55*signal
            a.append((t,y+rng.gauss(0,.011),.011))
            b.append((t,15+signal+rng.gauss(0,.007),.007))
        for key,data in [('SIM-04595',a),('SIM-04594',b)]:
            p=folder/(key+'.dat')
            if not p.exists():p.write_text(''.join(f'{t:.7f} {m:.6f} {e:.3f}\n' for t,m,e in data),encoding='ascii')
        f=base/'Practice'/(label+'.csv')
        if not f.exists():
            with f.open('x',newline='') as h:
                csv.writer(h).writerows([['id','ra_deg','dec_deg','period','epoch','phase','file'],
                  ['SIM-04595',50,-30,1.6,10000,.5,label+'/SIM-04595.dat'],
                  ['SIM-04594',50.0005,-30,7.7,10000,.5,label+'/SIM-04594.dat']])

def attribution_demo():
    """Three simulated cases for the quick start. No downloads or overwrites."""
    root=base/'Practice'
    root.mkdir(exist_ok=True)
    rng=random.Random(45029)
    def dip(x):return math.exp(-.5*((x+.5)%1-.5)**2/.025**2)
    def target(t):return 1-.32*dip((t-10000)/1.6)-.16*dip((t-10000)/1.6-.5)
    def donor(t):return -.26*dip((t-10000)/7.7)-.16*dip((t-10000)/7.7-.5)
    ts=sorted(rng.uniform(10000,11800) for _ in range(2400))
    u=sorted(rng.uniform(10000,11800) for _ in range(2200))
    v=sorted(rng.uniform(10000,11800) for _ in range(2300))
    z=[donor(t) for t in ts]
    mu=sum(z)/len(z)
    sd=math.sqrt(sum((x-mu)**2 for x in z)/len(z))
    def signal(t):return .015*(donor(t)-mu)/sd
    def write(name,times,fun):
        path=root/(name+'.dat')
        noise=[rng.gauss(0,.003) for t in times]
        if not path.exists():
            with path.open('x') as out:
                for t,n in zip(times,noise):
                    out.write(f'{t:.8f} {15-2.5*math.log10(fun(t))+n:.8f} 0.003\n')
    write('A-target',ts,lambda t:target(t)+signal(t))
    write('B-target',ts,lambda t:target(t)+signal(t))
    write('C-target',ts,target)
    write('shared-star',v,lambda t:1+donor(t))
    write('outside',u,target)
    write('complete',u,lambda t:target(t)+signal(t))
    path=root/'Attribution.csv'
    if not path.exists():
        with path.open('x',newline='') as h:
            w=csv.writer(h);w.writerow('id target donor p ep phase kind P sep epoch second reference minimum'.split())
            for key,ref in [('A','outside'),('B','complete'),('C','outside')]:
                w.writerow(['Example '+key,key+'-target.dat','shared-star.dat',1.6,10000,.5,'EB',7.7,5,10000,.5,ref+'.dat',.5])

if __name__=='__main__':run()
