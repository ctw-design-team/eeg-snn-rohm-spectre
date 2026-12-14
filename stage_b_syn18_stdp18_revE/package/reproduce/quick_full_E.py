from two_pass_stdp import *
from sequence_stdp_lumped import measured_load
OUT=ROOT/'stdpB_results'/'guard_E';OUT.mkdir(exist_ok=True)
def quick_full(c,n,dt):
 s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];from sample_stdp import dc_C;rv=dc_C(c)
 body=supplies(c)+tie('learn',vd)+tie('learnb',0)+tie('rstb',vd)
 for k in ['vlo','vhi','vinit','nb','vgp','vgo','ptrp','ptro']:body+=tie(k,rv[k],100,128)
 a=2.5e-6+max(0.,-dt*1e-6);b=2.5e-6+max(0.,dt*1e-6)
 body+=ddrive('VP','pre',vd,[(a,a+100e-9)])+ddrive('VO','post',vd,[(b,b+100e-9)])+traces_main()
 keys=['time','v(trp)','v(tro)','v(pv)','v(ov)','v(pe)','v(oe)'];ww=[]
 for j in range(n):
    vw=f'vw{j}';pvg=f'pvg{j}';ovg=f'ovg{j}'
    from guard import clipguard
    body+=clipguard(f'g{j}',vw,'vlo','vhi','pv','ov','nb',pvg,ovg)+weight(f'w{j}','pe','peb','oe','oeb','trp','tro',pvg,ovg,'learn','learnb','rstb','vlo','vhi','vinit',vw)
    body+=[mos(f'wload{j}','0',vw,'0','0','N',2.,.78),f'.ic v({vw})={rv["vinit"]:.12g}']
    key=f'v({vw})';keys.append(key);ww.append(key)
 d,rt=run_tran(s,c,body,max(a,b)+.8e-6,keys,f'full {n} writers {dt}',step=4e-9)
 t=d['time'];rows=[]
 for j,k in enumerate(ww):
    x=d[k];v0=float(np.interp(min(a,b)-.1e-6,t,x));v1=float(np.interp(max(a,b)+.7e-6,t,x))
    rows.append(dict(corner=c,n_writers=n,dt_us=dt,writer=j+1,before_V=v0,after_V=v1,dvw_mV=(v1-v0)*1e3,
       min_VW_V=float(x[t>2e-6].min()),max_VW_V=float(x[t>2e-6].max()),solver_retry=rt))
 pd.DataFrame(rows).to_csv(OUT/f'{c}_full_n{n}_dt{dt:+g}.csv',index=False)
 print('FULL',c,n,dt,min(r['dvw_mV'] for r in rows),max(r['dvw_mV'] for r in rows),flush=True)
 return rows
def task(t):
 c,n,dt=t
 return quick_full(c,n,dt)
if __name__=='__main__':
 jobs=[(c,16,.5) for c in CORNERS]+[(c,32,-.5) for c in ['TT','SF','FS']]
 with Pool(3,maxtasksperchild=1) as p:
    for r in p.imap_unordered(task,jobs):pass
