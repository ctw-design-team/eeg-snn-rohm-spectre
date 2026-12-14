from guard import *
from sample_stdp import dc_C
from verify_stdp import *
OUT=ROOT/'stdpB_results'/'guard_E';OUT.mkdir(exist_ok=True)
def test_dc(c,s,rv):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 body=[vsrc('vdd',vd),vsrc('vw',lo),vsrc('vl',rv['vlo']),vsrc('vh',rv['vhi']),vsrc('nb',rv['nb'])]
 body+=clipguard('g','vw','vl','vh','vdd','vdd','nb','pvg','ovg')
 d=s.run(c,body,f'.dc Vvw {lo:.12g} {hi:.12g} {(hi-lo)/200:.12g}',
         ['v(vw)','v(pvg)','v(ovg)','v(g_dn)','v(g_up)'],label='guard DC')
 x=d['v(vw)'];p=d['v(pvg)'];o=d['v(ovg)']
 th_dn=crossings(x,p,vd/2,'rise');th_up=crossings(x,o,vd/2,'fall')
 pd.DataFrame(d).to_csv(OUT/f'{c}_guard_dc_wave.csv',index=False)
 row=dict(corner=c,low_raw_V=lo,high_raw_V=hi,low_target_V=rv['vlo'],high_target_V=rv['vhi'],lower_guard_trip_V=th_dn[0] if th_dn else float('nan'),upper_guard_trip_V=th_up[0] if th_up else float('nan'),dn_mid_V=float(np.interp(rv['vinit'],x,p)),up_mid_V=float(np.interp(rv['vinit'],x,o)))
 csvout(OUT/f'{c}_guard_dc.csv',[row]);return row
def guard_stress(c,s,rv):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];span=hi-lo
 body=supplies(c)+tie('learn',vd)+tie('learnb',0)+tie('rstb',vd)+tie('low',0)+tie('high',vd)
 for k in ['vlo','vhi','vgp','vgo','nb']:body+=tie(k,rv[k],100,128)
 ev=[(2e-6+j*.65e-6,2.1e-6+j*.65e-6) for j in range(32)]
 body+=ddrive('VALL','all_e',vd,ev)+inv('ia','all_e','all_eb')
 body+=ddrive('VP','p_e',vd,ev[::2])+inv('ip','p_e','p_eb')
 body+=ddrive('VO','o_e',vd,ev[1::2])+inv('io','o_e','o_eb')
 keys=['time'];recs=[]
 for j,(mode,frac) in enumerate([('LTPnear',.15),('LTDnear',.85),('ALT32',.5)]):
    vw=f'vw{j}';init=f'init{j}';pvg=f'pvg{j}';ovg=f'ovg{j}';body+=tie(init,lo+frac*span)
    if mode=='LTPnear':pe,peb,oe,oeb='low','high','all_e','all_eb'
    elif mode=='LTDnear':pe,peb,oe,oeb='all_e','all_eb','low','high'
    else:pe,peb,oe,oeb='p_e','p_eb','o_e','o_eb'
    body+=clipguard(f'g{j}',vw,'vlo','vhi','high','high','nb',pvg,ovg)
    body+=weight(f'w{j}',pe,peb,oe,oeb,'vgp','vgo',pvg,ovg,'learn','learnb','rstb','vlo','vhi',init,vw)
    body+=[mos(f'wload{j}','0',vw,'0','0','N',2.,.78),f'.ic v({vw})={lo+frac*span:.12g}']
    key=f'v({vw})';keys+=[key,f'v({pvg})',f'v({ovg})'];recs.append((mode,key,pvg,ovg))
 d,rt=run_tran(s,c,body,ev[-1][1]+.55e-6,keys,'guarded 32 writes',step=5e-9)
 t=d['time'];rows=[];steps=[]
 for mode,key,pvg,ovg in recs:
    x=d[key];a=float(np.interp(ev[0][0]-.08e-6,t,x));b=float(np.interp(ev[-1][1]+.4e-6,t,x));m=t>1.8e-6
    for j,(tm,te) in enumerate(ev):
        v0=float(np.interp(tm-.04e-6,t,x));v1=float(np.interp(te+.35e-6,t,x))
        steps.append(dict(corner=c,mode=mode,write_index=j+1,before_V=v0,after_V=v1,delta_mV=(v1-v0)*1e3,allow_dn_V=float(np.interp(tm-.03e-6,t,d[f'v({pvg})'])),allow_up_V=float(np.interp(tm-.03e-6,t,d[f'v({ovg})']))))
    rows.append(dict(corner=c,mode=mode,before_V=a,after_V=b,delta_mV=(b-a)*1e3,
       VW_min_measured_V=float(x[m].min()),VW_max_measured_V=float(x[m].max()),VW_MIN_V=lo,VW_MAX_V=hi,last_step_mV=steps[-1]['delta_mV'],writes=32,solver_retry=rt))
 pd.DataFrame(rows).to_csv(OUT/f'{c}_clamp.csv',index=False);pd.DataFrame(steps).to_csv(OUT/f'{c}_clamp_steps.csv',index=False);pd.DataFrame(d).to_csv(OUT/f'{c}_clamp_wave.csv.gz',index=False,compression='gzip')
 print('guard clamp',c,[(r['mode'],round(r['delta_mV'],3),round(r['last_step_mV'],4),round(r['VW_min_measured_V'],4),round(r['VW_max_measured_V'],4)) for r in rows],flush=True)
 return rows
def task(c):
 s=Spice();rv=dc_C(c)
 try:
    g=test_dc(c,s,rv);print('guard DC',c,round(g['lower_guard_trip_V'],5),round(g['upper_guard_trip_V'],5),flush=True)
    guard_stress(c,s,rv)
 except Exception as e:print('ERROR guard',c,repr(e),flush=True)
if __name__=='__main__':
 with Pool(5,maxtasksperchild=1) as p:
    for r in p.imap_unordered(task,CORNERS):pass
