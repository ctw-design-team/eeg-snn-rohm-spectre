from stdp import *
from syn_gate import ndrv, follower
# Effective resistance fixtures at selected lpph W/L, from LPPH_sizing.csv.
def lpph(R,w=3.0):
    assert w==3.0
    return {6000:(16.2,5993.07916107),24000:(66.24,23999.2477697)}[R]
R6L,R6=lpph(6000);R24L,R24=lpph(24000)
def nfollower2(n,ref,out,nb,vdd='vdd',gnd='0'):
    a=n+'_a';x=n+'_x';t=n+'_t'
    # Swapped diff-pair inputs because the 2nd stage inverts.
    return [mos(n+'_tail',t,nb,gnd,gnd,'N',4.,1.),
       mos(n+'_in1',a,out,t,gnd,'N',4.,.78),
       mos(n+'_in2',x,ref,t,gnd,'N',4.,.78),
       mos(n+'_p1',a,a,vdd,vdd,'P',4.,.78),
       mos(n+'_p2',x,a,vdd,vdd,'P',4.,.78),
       mos(n+'_outp',out,x,vdd,vdd,'P',12.,.78),
       mos(n+'_outn',out,nb,gnd,gnd,'N',6.,.78,m=2),
       f'C{n}_comp {x} {out} 128f']
def pfollower(n,ref,out,pbias,vdd='vdd',gnd='0',tailm=8):
    t=n+'_t';a=n+'_a';x=n+'_x'
    return [mos(n+'_tail',t,pbias,vdd,vdd,'P',4.,1.,m=tailm),
            mos(n+'_p1',a,out,t,vdd,'P',8.,.78,m=2),
            mos(n+'_p2',x,ref,t,vdd,'P',8.,.78,m=2),
            mos(n+'_n1',a,a,gnd,gnd,'N',8.,.78),
            mos(n+'_n2',x,a,gnd,gnd,'N',8.,.78),
            mos(n+'_outn',out,x,gnd,gnd,'N',12.,.38,m=2),
            mos(n+'_outp',out,pbias,vdd,vdd,'P',8.,.78,m=16),
            f'C{n}_comp {x} {out} 128f']
def refbank(n,vmin,vmax,pbias,vleak,vl,vh,vi,nb,vdd='vdd',gnd='0',decouple=True):
    bmin=n+'_bmin';bmax=n+'_bmax';tap=n+'_tapmid'
    z=ndrv(n+'_nb',pbias,nb,vdd,gnd,pm=16,nm=8)
    for x,raw,out in [('lo',vmin,bmin),('hi',vmax,bmax),('mid',tap,vi)]:
        z+=nfollower2(n+'_'+x,raw,out,nb,vdd,gnd)
    z += [f'R{n}_lo {bmin} {vl} {R6:.12g}',f'R{n}_midlo {vl} {tap} {R24:.12g}',
          f'R{n}_midhi {tap} {vh} {R24:.12g}',f'R{n}_hi {vh} {bmax} {R6:.12g}']
    if decouple:
        z+= [f'C{n}_nb {nb} {gnd} 512f', f'C{n}_lo {bmin} {gnd} 256f',f'C{n}_hi {bmax} {gnd} 256f',f'C{n}_init {vi} {gnd} 256f',
             f'C{n}_wl {vl} {gnd} 128f',f'C{n}_wh {vh} {gnd} 128f']
    return z
def trace_ref(n,source,pbias,vleak,vg,ptr,vdd='vdd',gnd='0',mult=12,decouple=True):
    raw=n+'_vgraw'
    z=vg0_rep(n+'_vg',source,raw,vleak,vdd,gnd,mult=mult)
    z+=pfollower(n+'_vgdrive',raw,vg,pbias,vdd,gnd)
    z+=[mos(n+'_ptr_n',ptr,vleak,gnd,gnd,'N',1.02,4.,m=4),mos(n+'_ptr_p',ptr,ptr,vdd,vdd,'P',.66,3.,m=4)]
    if decouple:z+=[f'C{n}_vg {vg} {gnd} 128f',f'C{n}_ptr {ptr} {gnd} 128f']
    return z

def test():
 s=Spice();rows=[]
 for c in CORNERS:
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
    body=[vsrc('vdd',vd),vsrc('pbias',pb),vsrc('vleak',vl),vsrc('vmin',lo),vsrc('vmax',hi)]
    body+=refbank('rb','vmin','vmax','pbias','vleak','vlo','vhi','vinit','nb')
    body+=trace_ref('pr','vinit','pbias','vleak','vgp','ptrp',mult=12)
    body+=trace_ref('po','vhi','pbias','vleak','vgo','ptro',mult=10)
    keys=['v(vlo)','v(vhi)','v(vinit)','v(nb)','v(vgp)','v(vgo)','v(pr_vgraw)','v(po_vgraw)','v(rb_bmin)','v(rb_bmax)','v(ptrp)','v(ptro)','i(vvdd)']
    for m in [0,1.6e-6,-1.6e-6]:
      bd=body+[f'Iloadl vlo 0 DC {-m}',f'Iloadh vhi 0 DC {m}']
      x=s.run(c,bd,'.op',keys,label='refbank dc')
      print(c,m,{k:round(float(x[k][0]),6) for k in keys},flush=True)
      rows.append(dict(corner=c,load_A=m,**{k:float(x[k][0]) for k in keys}))
 csvout(ROOT/'ref_final_dc_C.csv',rows)
if __name__=='__main__':test()
