from fan_b import *
from syn_gate import syn_budget
OUT=ROOT/'budget_results';OUT.mkdir(exist_ok=True)
def lif_budget(c,s,case,n_on,weight,integrated=False,budget_m=3):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 body=supplies(c)
 if integrated:
    body=[x for x in body if not any(re.match(p,x,re.I) for p in (r'Vpbias_',r'Rpbias_',r'Cpbias_',r'Vvleak_',r'Rvleak_',r'Cvleak_',r'Vvref_',r'Rvref_',r'Cvref_'))]
    body+=LIF_SRC+['XB vdd 0 pbias vleak vref bmin bmax BIAS18']
    body=[x for x in body if not x.startswith('Vvdd_fix ')]
    body += [pwl('Vvdd_fix','vdd_fix','0',[(0,0),(1e-6,vd)])];release=40e-6
 else:body+=LIF_SRC;release=1.5e-6
 body+=nb_bank('bl','pbias','nb')+syn_budget('lim','pbias','vs_raw',mult=budget_m)+['Vbudget vs_raw vs 0']
 body += [pwl('VRST','rst_fix','0',[(0,vd if not integrated else 0),(1e-6,vd),(release,vd),(release+2e-9,0)]),'Rrst rst_fix rst 100',
         'XL vdd 0 pbias vleak vref rst vmem spike_out LIF18','VSUM sum vmem 0']
 if case=='ready0':body+=tie('ready',0)
 else:body+=[pwl('Vready','ready_fix','0',[(0,0),(release+10e-9,0),(release+12e-9,vd)]),'Rready ready_fix ready 100']
 period=1e-6 if n_on==32 else .5e-6
 nsp=4 if case=='ready0' else (6 if n_on==32 else (20 if n_on<=4 else 24))
 starts=[release+.25e-6+j*period for j in range(nsp)];ev=[(a,a+100e-9) for a in starts]
 body += [digital('Vpre','pre_fix',vd,ev,edge=2e-9),'Rpre pre_fix pre 50']
 if integrated:wg='bmin'
 else:
    body+=tie('vwfix',lo+weight*(hi-lo),100,1000);wg='logic0' if case=='ready0' else 'vwfix'
 for k in range(32):body+=syngate(f'z{k}','pre' if k<n_on else 'logic0',wg,'sum','ready','nb',vsrc_out='vs')
 stop=starts[-1]+1.5e-6
 keys=['time','v(vmem)','v(spike_out)','v(pre)','v(ready)','v(nb)','v(pbias)','v(vleak)','v(vref)','i(vsum)','v(rst)','v(vdd)','i(vvdd_fix)','v(vs)','i(vbudget)']
 d=sv(s,c,body,f'.tran 2n {stop:.13g} 0 2n',keys,'limited LIF '+case,True)
 t=d['time'];sp=d['v(spike_out)'];vm=d['v(vmem)'];thr=vd*.5
 def cx(edge):
    a=np.where((sp[:-1]<thr)&(sp[1:]>=thr) if edge=='r' else (sp[:-1]>=thr)&(sp[1:]<thr))[0]
    return [t[k]+(t[k+1]-t[k])*(thr-sp[k])/(sp[k+1]-sp[k]) for k in a]
 ris=cx('r');fas=cx('f');post=[r for r in ris if r>release]
 widths=[(f-r)*1e9 for r in post for f in [next((f for f in fas if f>r),float('nan'))] if math.isfinite(f)]
 work=t>=release
 row=dict(corner=c,case=case,budget_m=budget_m,integrated_bias=integrated,active_synapses=n_on,vw_frac=weight,pre_count=nsp,
     spikes_before_release=sum(r<=release for r in ris),spikes_after_release=len(post),quiet_spikes=sum(r>starts[-1]+.4e-6 for r in ris),
     width_min_ns=min(widths,default=float('nan')),width_max_ns=max(widths,default=float('nan')),
     VMEM_max_V=float(vm[work].max()),VMEM_min_V=float(vm[work].min()),VMEM_final_V=float(vm[-1]),I_peak_nA=float(d['i(vsum)'][work].max()*1e9),I_min_nA=float(d['i(vsum)'][work].min()*1e9),
     PBIAS_mean_V=float(np.median(d['v(pbias)'][work])),VLEAK_mean_V=float(np.median(d['v(vleak)'][work])),VREF_mean_V=float(np.median(d['v(vref)'][work])),
     V_SRC_min_V=float(d['v(vs)'][work].min()),lim_current_peak_nA=float(d['i(vbudget)'][work].max()*1e9),NBIAS_pp_mV=float(np.ptp(d['v(nb)'][work])*1e3),IDD_avg_uA=float(-trapezoid(d['i(vvdd_fix)'][work],t[work])/(t[work][-1]-t[work][0])*1e6))
 ix=np.where(t>=max(0.,release-.25e-6))[0]
 pd.DataFrame({k:d[k][ix] for k in keys}).to_csv(OUT/f'{c}_lim_m{budget_m}_{case}_wave.csv.gz',index=False,compression='gzip')
 print(c,'lim LIF m',budget_m,case,'spikes',row['spikes_after_release'],'VMEM max',round(row['VMEM_max_V'],3),flush=True)
 return row
def task(job):
 c,case,n,w,integ,m=job
 s=Spice()
 try:
    r=lif_budget(c,s,case,n,w,integ,m)
    csvout(OUT/f'{c}_m{m}_{case}.csv',[r])
    return r
 except Exception as e:print('ERROR',job,repr(e),flush=True); return dict(corner=c,case=case,budget_m=m,status='ERROR')
if __name__=='__main__':
 args=sys.argv[1:]
 if args==['stress']:
    jobs=[(c,'min32',32,0.,False,3) for c in CORNERS]
 elif args==['full']:
    jobs=[(c,case,n,w,integ,3) for c in CORNERS for case,n,w,integ in [('mid4',4,.5,False),('max16',16,1.,False),('ready0',32,0.,False)]]
 elif args==['bias']:
    jobs=[(c,'bias_min32',32,0.,True,3) for c in CORNERS]
 else:jobs=[(c,'min32',32,0.,False,int(args[0])) for c in CORNERS]
 with Pool(min(4,len(jobs)),maxtasksperchild=1) as p: 
    rows=[]
    for r in p.imap_unordered(task,jobs,chunksize=1):
        rows.append(r);pd.DataFrame(rows).to_csv(OUT/f'lim_{"_".join(args)}_summary.csv',index=False)
