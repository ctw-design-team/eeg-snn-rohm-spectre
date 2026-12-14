from verify_budget import *
OUT=ROOT/'budget_results'
def dc_budget(c,s):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 body=[vsrc('vdd',vd),vsrc('pbias',pb),vsrc('logic0',0),vsrc('logic1',vd),vsrc('vforce',0)]
 body+=nb_bank('bn','pbias','nb')
 keys=['v(vforce)'];rr=[]
 for j,w in enumerate(np.linspace(lo,hi,11)):
    for mode,pre,ready in [('on','logic1','logic1'),('off','logic0','logic1'),('notready','logic1','logic0')]:
        n=f'd{j}_{mode}';mem=n+'_mem';vw=n+'_vw';vs=n+'_vs'
        body+=[vsrc(vw,w),f'Vsen{n} {mem} vforce 0']+syn_budget(n,'pbias',vs)+syngate(n,pre,vw,mem,ready,'nb',vsrc_out=vs)
        key=f'i(vsen{n})';keys.append(key);rr.append((j,w,mode,key))
 for pre in ['logic0','logic1']:
    n='init_'+pre; mem=n+'_mem';vs=n+'_vs'
    body+=[f'Vsen{n} {mem} vforce 0']+syn_budget(n,'pbias',vs)+syngate(n,pre,'logic0',mem,'logic0','nb',vsrc_out=vs)
    key=f'i(vsen{n})';keys.append(key);rr.append((-1,0,'startup_'+pre,key))
 d=s.run(c,body,f'.dc Vvforce 0 {vd} {vd/40:.12g}',keys,label='limited DC reverse')
 rows=[]
 for j,w,mode,key in rr:
    for vm,i in zip(d['v(vforce)'],d[key]):rows.append(dict(corner=c,vw_rank=j,vw_V=w,state=mode,vmem_V=vm,I_into_VMEM_nA=i*1e9))
 csvout(OUT/f'{c}_lim_dc.csv',rows);print(c,'lim dc done',flush=True)
def fan_budget(c,s):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 rows=[]
 for vm in [.01,vr,vr+.15,1.15]:
    bd=[vsrc('vdd',vd),vsrc('pbias',pb),vsrc('logic1',vd),vsrc('logic0',0.)];keys=['frequency'];rr=[]
    # actual bank 32, not extrapolated; include all four active counts at
    # low and high end, and midrange at endpoints of operation
    vals=[lo,(lo+hi)/2,hi] if vm in [.01,1.15] else [lo,hi]
    states=[0,1,5,32] if vm in [.01,1.15] else [0,32]
    for j,w in enumerate(vals):
      for on in states:
        n=f'a{j}_{on}';node=n+'_mem';wn=n+'_vw';nb=n+'_nb';vs=n+'_vs'
        bd += [vsrc(node,vm,1),vsrc(wn,w)]+nb_bank(n,'pbias',nb)+syn_budget(n,'pbias',vs)
        for k in range(32):bd+=syngate(n+'_'+str(k),'logic1' if k<on else 'logic0',wn,node,'logic1',nb,vsrc_out=vs)
        key=f'i(v{node})';keys.append(key);rr.append((w,on,key,'v('+vs+')'))
    a=s.run(c,bd,'.ac dec 1 10k 100meg',keys,label=f'limited AC32 {vm:g}')
    d=s.run(c,bd,'.op',keys[1:]+[r[3] for r in rr],label=f'limited OP32 {vm:g}')
    for w,on,key,vs in rr:
      for f,y in zip(a['frequency'].real,a[key]):
        rows.append(dict(corner=c,geometry='paired+budget',vmem_V=vm,vw_V=w,n_on=on,frequency_Hz=float(f),C32_fF=float(-y.imag/(2*np.pi*f)*1e15),I32_DC_nA=float(d[key][0]*1e9),V_SRC_V=float(d[vs][0])))
    csvout(OUT/f'{c}_lim_fanin.csv',rows)
    print(c,'lim fan',vm,max(abs(r['C32_fF']) for r in rows if r['vmem_V']==vm),flush=True)
def q_budget(c,s):
 vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 bd=supplies(c)+nb_bank('bn','pbias','nb')
 events=[(2e-6,2.1e-6),(3e-6,3.1e-6)]
 bd += [digital('Vpre','pre_fix',vd,events,edge=2e-9),'Rpre pre_fix pre 100']
 keys=['time','v(pre)'];rr=[]
 for j,w in enumerate(np.linspace(lo,hi,21)):
    n=f'q{j}';vm=n+'_mem';src=vm+'_fix';wn=n+'_vw';vs=n+'_vs'
    bd += [vsrc(src,vr/2),f'R{vm} {vm} {src} 1k',vsrc(wn+'_fix',w),f'R{wn} {wn}_fix {wn} 100']+syn_budget(n,'pbias',vs)
    bd+=syngate(n,'pre',wn,vm,'logic1','nb',vsrc_out=vs)
    key=f'i(v{src})';keys += [key,f'v({n}_wg)',f'v({vm})',f'v({vs})'];rr.append((j,w,key,n,vs))
 d=sv(s,c,bd,'.tran .5n 3.5u 0 .5n',keys,'limited Q pulse',True)
 t=d['time'];qs=[]
 for j,w,key,n,vs in rr:
    for p,(a,b) in enumerate(events):
        ix=(a-30e-9<=t)&(t<=b+250e-9);on=(a+20e-9<t)&(t<b-20e-9);tail=(b+40e-9<t)&(t<b+250e-9)
        i=d[key];base=np.mean(i[(a-100e-9<t)&(t<a-30e-9)]);cur=i[ix]-base
        qs.append(dict(corner=c,rank=j,vw_V=w,vmem_target_V=vr/2,pulse=p+1,I_plateau_nA=np.mean(i[on])*1e9,Q_net_fC=trapezoid(cur,t[ix])*1e15,Q_neg_fC=trapezoid(np.minimum(cur,0),t[ix])*1e15,Q_tail_fC=trapezoid(i[tail]-base,t[tail])*1e15,I_off_nA=base*1e9,WG_plateau_V=np.mean(d[f'v({n}_wg)'][on]),V_SRC_plateau_V=np.mean(d[f'v({vs})'][on])))
 csvout(OUT/f'{c}_lim_q.csv',qs)
 ix=(t>=2.96e-6)&(t<=3.35e-6);wv={'time_s':t[ix],'PRE_V':d['v(pre)'][ix]}
 for j,w,key,n,vs in rr:
    if j in [0,10,20]:wv[f'I_{j}_A']=d[key][ix];wv[f'WG_{j}_V']=d[f'v({n}_wg)'][ix];wv[f'VSRC_{j}_V']=d[f'v({vs})'][ix]
 pd.DataFrame(wv).to_csv(OUT/f'{c}_lim_q_wave.csv',index=False)
 print(c,'lim Q done',flush=True)
def job(c):
 s=Spice()
 for f in [dc_budget,q_budget,fan_budget]:
    try:f(c,s)
    except Exception as e:print('ERROR',c,f.__name__,repr(e),flush=True)
 csvout(OUT/f'{c}_lim_diagnostics.csv',s.diags)
 print('done lim curves',c,flush=True)
 return c
if __name__=='__main__':
 with Pool(3,maxtasksperchild=1) as p:
    for c in p.imap_unordered(job,CORNERS):pass
