from fan_b import *
OUT=ROOT/'synB_results'
def worker(c):
 s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 rows=[]
 # 32 physically instantiated branches for each exact case; fresh deck for
 # every AC + OP. No altered-model charge cache. One array per weight/state
 # case; independent NB banks. Additional high VMEM characterization.
 for vm in [.01,vr/2,vr,vr+.15,vr+.30,min(vd-.1,1.25)]:
    for geometry,shared in [('paired',True),('individual',False)]:
        if not shared and vm not in [.01,vr+.15]:continue
        bd=[vsrc('vdd',vd),vsrc('pbias',pb),vsrc('logic1',vd),vsrc('logic0',0.)];keys=['frequency'];rr=[]
        # Full matrix on two operational boundary points. For intermediate
        # and high-voltage stress, use all-off/all-on endpoints+midpoint.
        states=[0,1,5,32] if shared and vm in [.01,vr+.15] else [0,32]
        ws=[lo,(lo+hi)/2,hi] if shared else [lo,hi]
        for j,w in enumerate(ws):
          for on in states:
            n=f'a{j}_{on}';node=n+'_mem';wn=n+'_vw';nb=n+'_nb'
            bd += [vsrc(node,vm,1),vsrc(wn,w)]+nb_bank(n,'pbias',nb)
            for k in range(32):
                bd+=syngate(n+'_'+str(k),'logic1' if k<on else 'logic0',wn,node,'logic1',nb,shared=shared)
            key=f'i(v{node})';keys.append(key);rr.append((w,on,key))
        # fresh models separately for both analyses
        a=s.run(c,bd,'.ac dec 1 10k 100meg',keys,label=f'fan fresh {geometry} {vm:g}')
        d=s.run(c,bd,'.op',keys[1:]+['i(vvdd)'],label=f'fan fresh op {geometry} {vm:g}')
        for w,on,key in rr:
          for f,y in zip(a['frequency'].real,a[key]):
            rows.append(dict(corner=c,geometry=geometry,vmem_V=vm,vw_V=w,n_on=on,frequency_Hz=float(f),
                             C32_fF=float(-y.imag/(2*np.pi*f)*1e15),I32_DC_nA=float(d[key][0]*1e9)))
        csvout(OUT/f'{c}_fanin_fresh.csv',rows)
        print(c,geometry,vm,'cap',max(abs(r['C32_fF']) for r in rows if r['vmem_V']==vm and r['geometry']==geometry),flush=True)
 csvout(OUT/f'{c}_fanin_fresh_diagnostics.csv',s.diags)
 return c
if __name__=='__main__':
 args=sys.argv[1:] or list(CORNERS)
 with Pool(min(3,len(args)),maxtasksperchild=1) as p:
    for c in p.imap_unordered(worker,args):print(c,'fresh done',flush=True)
