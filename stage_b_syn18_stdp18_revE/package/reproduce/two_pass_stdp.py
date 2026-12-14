from sequence_stdp_lumped import measured_load
from verify_stdp import *
from syn_gate import syn_budget
OUT=ROOT/'stdpB_results'/'two_pass';OUT.mkdir(exist_ok=True)
DT=[-5.5,-5.,-4.5,-2.,-.5,-.2,0.,.2,.5,2.,4.5,5.,5.5]
def compress(t,v,tol=2e-4):
    # Vertical interpolation-error simplification. Time is strictly increasing.
    it=[0,len(t)-1];stack=[(0,len(t)-1)]
    while stack:
        a,b=stack.pop()
        if b-a<=1:continue
        est=v[a]+(v[b]-v[a])*(t[a+1:b]-t[a])/(t[b]-t[a])
        e=np.abs(v[a+1:b]-est);j=int(np.argmax(e))
        if e[j]>tol:
            k=a+1+j;it.append(k);stack.extend([(a,k),(k,b)])
    it=np.array(sorted(set(it)));return t[it],v[it]
def dc_points(c):
    d=pd.read_csv(ROOT/'ref_final_dc_C.csv')
    r=d[(d.corner==c)&(d.load_A==0)].iloc[0]
    return {k[2:-1]:float(r[k]) for k in ['v(vlo)','v(vhi)','v(vinit)','v(nb)','v(vgp)','v(vgo)','v(ptrp)','v(ptro)']}
def trace_pass(s,c,rv,caps):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
    body=supplies(c)+tie('learn',vd,100,10)+ddrive('Vsp','sp',vd,[(1e-6,1.1e-6)])
    keys=['time'];spec=[]
    for layer,(pf,qf) in LAYERS.items():
      for typ,nloads,vg,ptr in [('PRE',pf,'vgp','ptrp'),('POST',qf,'vgo','ptro')]:
        n=layer.lower()+'_'+typ.lower();tr=n+'_tr';e=n+'_e';eb=n+'_eb';va=n+'_valid';tv=n+'_tv'
        body+=tie(n+'_vg',rv[vg],100,128)+tie(n+'_ptr',rv[ptr],100,64)
        body+=trace(n,'sp','learn',n+'_vg',n+'_ptr','pbias','vref',e,eb,tr,va,ct=CT,ctv=CTV,pump=1)
        # Full N gate-load capacitances (not N-1; no physical writer in pass 1)
        body += [f'C{n}_fan_tr {tr} 0 {caps["analog"]*nloads:.12g}f']
        for q,node in enumerate([e,eb,va]):body += [f'C{n}_fan_{q} {node} 0 {caps["logic"]*nloads:.12g}f']
        ks=[f'v({x})' for x in [tr,e,eb,va,tv]];keys+=ks;spec.append((layer,typ,nloads,ks))
    d,retry=run_tran(s,c,body,7.3e-6,keys,'separate loaded trace transient',step=2e-9)
    t=d['time'];sig={};rows=[]
    for layer,typ,n,ks in spec:
        sig[(layer,typ)]={k:compress(t,d[k],tol=2e-4) for k in ks}
        va=d[ks[3]];f=[x for x in crossings(t,va,vd/2,'fall') if x>1.1e-6]
        rows.append(dict(corner=c,layer=layer,kind=typ,fanout=n,C_analog_per_gate_fF=caps['analog'],C_logic_per_gate_fF=caps['logic'],
          timeout_us=(f[0]-1e-6)*1e6 if f else float('nan'),TR_reset_V=float(np.interp(1.098e-6,t,d[ks[0]])),TR_at_4p5us_V=float(np.interp(5.5e-6,t,d[ks[0]])),
          VALID_high_V=float(va[(t>1.1e-6)&(t<1.5e-6)].max()),VALID_low_V=float(va[t>6.5e-6].mean()),solver_retry=retry))
    pd.DataFrame(rows).to_csv(OUT/f'{c}_trace.csv',index=False)
    pd.DataFrame(d).to_csv(OUT/f'{c}_trace_wave.csv.gz',index=False,compression='gzip')
    return sig,rows
