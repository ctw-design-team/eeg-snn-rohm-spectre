from two_pass_stdp import *
from sequence_stdp_lumped import measured_load
OUT=ROOT/'stdpB_results'/'quick_C';OUT.mkdir(exist_ok=True)
def quick_group(c):
 s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];caps=measured_load(s,c)
 body=bank(c)+tie('learn',vd)+ddrive('Vsp','sp',vd,[(1e-6,1.1e-6)])
 keys=['time','v(vgp)','v(vgo)','v(pr_vgraw)','v(po_vgraw)'];spec=[]
 for typ,N,vg,ptr,raw in [('PRE',16,'vgp','ptrp','pr_vgraw'),('POST',32,'vgo','ptro','po_vgraw')]:
  for j in range(4):
    n=typ.lower()+str(j);tr=n+'_tr';e=n+'_e';eb=n+'_eb';va=n+'_valid'
    body+=trace(n,'sp','learn',vg,ptr,'pbias','vref',e,eb,tr,va,ct=CT,ctv=CTV,pump=1)
    body+=[f'C{n}_fantr {tr} 0 {caps["analog"]*N}f']+[f'C{n}_fan{k} {x} 0 {caps["logic"]*N}f' for k,x in enumerate([e,eb,va])]
    keys += [f'v({tr})',f'v({va})'];spec.append((typ,N,j,tr,va,vg,raw))
 d,rt=run_tran(s,c,body,7.2e-6,keys,'four traces actual buffer',step=4e-9)
 t=d['time'];rows=[]
 for typ,N,j,tr,va,vg,raw in spec:
    trv=d[f'v({tr})'];valid=d[f'v({va})'];a=1e-6
    f=[q for q in crossings(t,valid,vd/2,'fall') if q>a+.1e-6]
    raw0=float(np.interp(a-20e-9,t,d[f'v({raw})']));end=float(np.interp(a+98e-9,t,trv))
    x=(t>a-.01e-6)&(t<a+.3e-6)
    rows.append(dict(corner=c,kind=typ,trace_id=j+1,fanout=N,simultaneous_reset=4,VG0_before_V=raw0,TR_end_reset_V=end,
         reset_error_mV=(end-raw0)*1e3,timeout_us=(f[0]-a)*1e6 if f else float('nan'),VG0_pp_mV=float(np.ptp(d[f'v({vg})'][x])*1e3, ),solver_retry=rt))
 pd.DataFrame(rows).to_csv(OUT/f'{c}_group4.csv',index=False)
 print('GROUP',c,'max_reset_err_mV',round(max(abs(r['reset_error_mV']) for r in rows),3),'TO',rows[0]['timeout_us'],rows[-1]['timeout_us'],flush=True)
 return rows
if __name__=='__main__':
 with Pool(3,maxtasksperchild=1) as p:
    for r in p.imap_unordered(quick_group,CORNERS):pass
