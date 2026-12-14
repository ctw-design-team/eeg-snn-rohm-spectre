from syn import *
# First-pass write/trace cells. All internal MOS include explicit contacted
# junction areas; MIMs use CDF nominal C = W*L fF (no leakage/fringe model).
CW_FF=448.
CT_FF=256.
CTV_FF=36.
WRITE_W=.44
WRITE_L=2.
TRAN_OPT="abstol=1e-12 vntol=1e-6 gmin=1e-12 reltol=5e-4 chgtol=1e-13 trtol=10 method=gear"
def ctrl(n,learn,ready,rst,e,eb,rstb,vdd='vdd',gnd='0'):
    return inv(n+'_rb',rst,rstb,vdd,gnd)+nand(n+'_en',[learn,ready,rstb],eb,vdd,gnd)+inv(n+'_eb',eb,e,vdd,gnd)

def nbias(n,vleak,vptr,vdd='vdd',gnd='0',nmult=1):
    return [mos(n+'_n',vptr,vleak,gnd,gnd,'N',1.02,4.,m=nmult),
            mos(n+'_p',vptr,vptr,vdd,vdd,'P',.66,3.)]

def vg0_rep(n,source,out,vleak,vdd='vdd',gnd='0',mult=8,w=WRITE_W,l=WRITE_L):
    return [mos(n+'_p',out,out,source,vdd,'P',w,l),
            mos(n+'_n',out,vleak,gnd,gnd,'N',1.02,4.,m=mult)]

def trace(n,spike,learn,vg0,ptr,pbias,vref,e,eb,tr,valid,vdd='vdd',gnd='0',
          ct=CT_FF,ctv=CTV_FF,pump=2,timer=1,cap_model=True,tw=2.0,cmp_tail=1.02):
    tv=n+'_tv'; a=n+'_cma'; b=n+'_cmb'; tail=n+'_cmtail'
    z=nand(n+'_event',[spike,learn],eb,vdd,gnd)+inv(n+'_e',eb,e,vdd,gnd)
    # Dedicated reset switch from source VG0; TV is hard reset to GND.
    z += [mos(n+'_rn',tr,e,vg0,gnd,'N',1.2,.18),
          mos(n+'_rp',tr,eb,vg0,vdd,'P',tw,.18),
          mos(n+'_pump',tr,ptr,vdd,vdd,'P',.66,3.,m=pump),
          mos(n+'_park',tr,learn,vdd,vdd,'P',.66,.38),
          mos(n+'_tvreset',tv,e,gnd,gnd,'N',.66,.18),
          mos(n+'_tvpump',tv,ptr,vdd,vdd,'P',.66,3.,m=timer),
          mos(n+'_tvpark',tv,learn,vdd,vdd,'P',.66,.38),
          # P-input differential pair vs VREF, followed by inverter.
          mos(n+'_cmptail',tail,pbias,vdd,vdd,'P',cmp_tail,2.),
          mos(n+'_cmp_p1',a,tv,tail,vdd,'P',1.2,1.),
          mos(n+'_cmp_p2',b,vref,tail,vdd,'P',1.2,1.),
          mos(n+'_cmp_n1',a,a,gnd,gnd,'N',.66,1.2),
          mos(n+'_cmp_n2',b,a,gnd,gnd,'N',.66,1.2)]
    z+=inv(n+'_val',b,valid,vdd,gnd)
    if cap_model:
        z += [f'C{n}_tr {tr} {gnd} {ct:.9g}f',f'C{n}_tv {tv} {gnd} {ctv:.9g}f']
    return z

def weight(n,pe,peb,oe,oeb,tp,to,pv,ov,learn,learnb,rstb,vl,vh,vi,vw,vdd='vdd',gnd='0',cw=CW_FF,
           write_w=WRITE_W,write_l=WRITE_L,iso_l=3.,sel_l=.78,dummy=True,cap_model=True):
    dn=n+'_dnb';up=n+'_upb';work=n+'_wrk';d=n+'_dstep';u=n+'_ustep';iso=n+'_iso';rst=n+'_rst';rwrk=n+'_rwrk'
    dnhi=n+'_dn';uphi=n+'_up'
    z=nand(n+'_ltp',[oe,peb,pv],dn,vdd,gnd)+nand(n+'_ltd',[pe,oeb,ov],up,vdd,gnd)
    z+=inv(n+'_dinv',dn,dnhi,vdd,gnd)+inv(n+'_uinv',up,uphi,vdd,gnd)
    z += [mos(n+'_dsel',work,dn,d,vdd,'P',.44,sel_l),
          mos(n+'_dtr',vl,tp,d,vdd,'P',write_w,write_l),
          mos(n+'_dpark',d,dnhi,vl,vdd,'P',.44,.38),
          mos(n+'_usel',work,up,u,vdd,'P',.44,sel_l),
          mos(n+'_utr',u,to,vh,vdd,'P',write_w,write_l),
          mos(n+'_upark',u,uphi,vh,vdd,'P',.44,.38),
          # Inference isolation and two independent reset paths.
          mos(n+'_iso1',vw,learnb,iso,vdd,'P',.44,iso_l),
          mos(n+'_iso2',iso,learnb,work,vdd,'P',.44,iso_l),
          mos(n+'_rst1',vw,rstb,rst,vdd,'P',.44,iso_l),
          mos(n+'_rst2',rst,rstb,vi,vdd,'P',.44,iso_l),
          mos(n+'_rwrk1',work,rstb,rwrk,vdd,'P',.44,iso_l),
          mos(n+'_rwrk2',rwrk,rstb,vi,vdd,'P',.44,iso_l)]
    if dummy:
        z += [mos(n+'_ddum',work,dnhi,work,vdd,'P',.22,.18),
              mos(n+'_udum',work,uphi,work,vdd,'P',.22,.18),
              mos(n+'_isodum',vw,learn,vw,vdd,'P',.22,.38)]
    if cap_model:z+=[f'C{n}_cw {vw} {gnd} {cw:.9g}f']
    return z

def biases(c,margin=.10,pre_mult=8,post_mult=8):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];span=hi-lo
    return [vsrc('vdd',vd),vsrc('pbias',pb),vsrc('vleak',vl),vsrc('vref',vr),vsrc('vlo',lo+margin*span),vsrc('vhi',hi-margin*span),vsrc('vinit',(lo+hi)/2)] + nbias('ptrb','vleak','ptr')+vg0_rep('gpre','vinit','vg0pre','vleak',mult=pre_mult)+vg0_rep('gpost','vhi','vg0post','vleak',mult=post_mult)
def get_vg(s,c,margin=.10,pre_mult=8,post_mult=8):
    body=biases(c,margin,pre_mult,post_mult)
    x=s.run(c,body,'.op',['v(ptr)','v(vg0pre)','v(vg0post)'],label='replica bias')
    return tuple(float(x[k][0]) for k in ['v(ptr)','v(vg0pre)','v(vg0post)'])

def fanloads(n,tr,valid,pre,peb,vdd,vs,vd,N,kind='pre'):
    # For optimization only: actual MOS gate loading, not full writers.
    # Hold opposite writer's source/drain in midrange; duplicate NAND input
    # and PMOS trace transistor gates. Final stress uses complete writers.
    z=[]
    for j in range(N-1):
        x=f'{n}f{j}'
        z+=mos(x+'_tr','vinit',tr,vs,'vdd','P',WRITE_W,WRITE_L),
        z+=nand(x+'_n',[pre,peb,valid],x+'_out')
    return z

