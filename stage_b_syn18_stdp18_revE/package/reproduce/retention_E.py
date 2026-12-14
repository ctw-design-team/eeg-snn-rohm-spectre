from guard import *
from sample_stdp import dc_C
from verify_stdp import *
from syn_gate import syn_budget
OUT=ROOT/'stdpB_results'/'guard_E';OUT.mkdir(exist_ok=True)
def work(burst=False,gmin=1e-15):
 c='FF';s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];rv=dc_C(c);span=hi-lo
 body=supplies(c)+tie('learn',0.,100,100)+tie('learnb',vd,100,100)+tie('rstb',vd,100,100)+tie('low',0,100,100)+tie('high',vd,100,100)+tie('mem',vr/2,1000,100)
 for k in ['vlo','vhi','vinit','nb']:body+=tie(k,rv[k],100,128)
 if burst:body+=ddrive('VPRE','pre',vd,[(3e-6+j*1e-6,3.1e-6+j*1e-6) for j in range(12)],edge=3e-9)
 else:body+=tie('pre',0.,100,100)
 keys=['time','v(pre)'];rr=[]
 for j,frac in enumerate([.1,.5,.9]):
    n=f'w{j}';vw=f'vw{j}';vs=f'vs{j}';pvg=n+'_pvg';ovg=n+'_ovg'
    body+=clipguard(n+'_g',vw,'vlo','vhi','low','low','nb',pvg,ovg)
    body+=weight(n,'low','high','low','high','high','high',pvg,ovg,'learn','learnb','rstb','vlo','vhi','vinit',vw)
    body+=syn_budget(n,'pbias',vs)+syngate('s'+str(j),'pre',vw,'mem','ready','nb',vsrc_out=vs)
    body+=[f'.ic v({vw})={lo+frac*span:.12g}']
    key=f'v({vw})';keys.append(key);rr.append((frac,key))
 stop=15.5e-6 if burst else 1.015e-3;h=2e-9 if burst else .5e-6
 opt=TRAN_OPT+f' gmin={gmin:g}' if burst else f'reltol=1e-4 abstol=1e-15 vntol=1e-7 gmin={gmin:.4g} chgtol=1e-15 trtol=7 method=gear'
 d=s.run(c,body,f'.tran {h:.12g} {stop:.12g} 0 {h:.12g}',keys,options=opt,label=f'guard E hold {burst}')
 t=d['time'];a=2.8e-6 if burst else 10e-6;b=14.8e-6 if burst else 1.01e-3;m=(t>=a)&(t<=b);rows=[]
 for frac,key in rr:
    w=d[key];v0=float(np.interp(a,t,w));v1=float(np.interp(b,t,w));maxd=float(np.abs(w[m]-v0).max());cross=np.where(m&(np.abs(w-v0)>=.1*span))[0]
    rows.append(dict(corner=c,mode='12PRE' if burst else 'quiet',gmin_S=gmin,preset_frac=frac,before_V=v0,after_V=v1,hold_ms=(b-a)*1e3,drift_mV=(v1-v0)*1e3,max_abs_mV=maxd*1e3,
       t_10pct_ms=(t[cross[0]]-a)*1000 if len(cross) else float('nan'),net_equiv_hold_fA=(v1-v0)*CW_FF/(b-a),min_VW_V=float(w[m].min()),max_VW_V=float(w[m].max()),VW_MIN_V=lo,VW_MAX_V=hi))
 csvout(OUT/f'FF_retention_{"burst" if burst else "quiet"}_g{gmin:.0e}.csv',rows);pd.DataFrame(d).to_csv(OUT/f'FF_retention_{"burst" if burst else "quiet"}_g{gmin:.0e}_wave.csv.gz',index=False,compression='gzip')
 print('final E hold',burst,gmin,[(r['preset_frac'],round(r['drift_mV'],4)) for r in rows],flush=True)
if __name__=='__main__':
 import multiprocessing as mp
 def run(t):
    try:work(*t)
    except Exception as e:print('ERROR E hold',t,repr(e),flush=True)
 with mp.Pool(3,maxtasksperchild=1) as p:p.map(run,[(False,1e-15),(False,1e-16),(False,1e-13),(True,1e-15)])
