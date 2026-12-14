from syn import *
def ndrv(n,pbias,nb,vdd='vdd',gnd='0',pm=2,nm=1):
    # Gate bias for local N-input amplifiers. Shared at bank level.
    return [mos(n+'_p',nb,pbias,vdd,vdd,'P',4.,2.,m=pm),
            mos(n+'_n',nb,nb,gnd,gnd,'N',2.0,2.,m=nm)]
def follower(n,ref,out,nb,vdd='vdd',gnd='0',enable=None,tailm=1,tailw=2.,taill=2.,pairw=2.0,pairl=.78,loadw=1.2,loadl=.78):
    # N-input 5-MOS OTA, polarity: REF -> N branch at output; feedback -> diode branch?
    # To get noninverting unity follower, REF high drives diode N -> PMOS mirror sources output,
    # raising out; feedback high pulls output down.
    a=n+'_a';t=n+'_t';src=gnd if enable is None else n+'_ts'
    z=[mos(n+'_tail',t,nb,src,gnd,'N',tailw,taill,m=tailm),
       mos(n+'_in',a,ref,t,gnd,'N',pairw,pairl),
       mos(n+'_fb',out,out,t,gnd,'N',pairw,pairl),
       mos(n+'_pa',a,a,vdd,vdd,'P',loadw,loadl),
       mos(n+'_pb',out,a,vdd,vdd,'P',loadw,loadl)]
    if enable is not None:
        z += [mos(n+'_gate',src,enable,gnd,gnd,'N',2.4,.28)]
    return z
def nor2(n,a,b,y,vdd='vdd',gnd='0'):
    q=n+'_s'
    return [mos(n+'_p1',q,a,vdd,vdd,'P',.88,.18),
            mos(n+'_p2',y,b,q,vdd,'P',.88,.18),
            mos(n+'_n1',y,a,gnd,gnd,'N',.44,.18),
            mos(n+'_n2',y,b,gnd,gnd,'N',.44,.18)]
def syngate(n,pre,vw,vmem,ready,nb,vdd='vdd',gnd='0',outw=.44,outl=5.,shared=True,
            nstack=0,swl=2.,sww=.44,tailw=2.,taill=1.2,pairw=2.,pairl=.78,loadw=2.4,loadl=.78,localcap=16.,vsrc_out=None):
    enb=n+'_eb';en=n+'_e';e1=n+'_e1';ed=n+'_ed';selb=n+'_selb';nor=n+'_nor';cl=n+'_cl';wb=n+'_wb';wg=n+'_wg'
    z=nand(n+'_ctl',[pre,ready],enb,vdd,gnd)+inv(n+'_enable',enb,en,vdd,gnd)
    # Non-overlap: pass is ON only after EN and delayed EN are both high.
    # VW follower itself runs continuously, so CW is not repeatedly sampled.
    z+=inv(n+'_del1',en,e1,vdd,gnd)+inv(n+'_del2',e1,ed,vdd,gnd)
    z+=nand(n+'_select',[en,ed],selb,vdd,gnd)
    z+=nor2(n+'_off',en,ed,nor,vdd,gnd)+inv(n+'_clctl',nor,cl,vdd,gnd)
    z+=follower(n+'_buf',vw,wb,nb,vdd,gnd,enable=None,tailw=tailw,taill=taill,pairw=pairw,pairl=pairl,loadw=loadw,loadl=loadl)
    if localcap:z+=[f'C{n}_wb {wb} {gnd} {localcap:.12g}f']
    z += [mos(n+'_pass',wg,selb,wb,vdd,'P',1.2,.28),
          mos(n+'_clamp',wg,cl,vdd,vdd,'P',1.2,.28),
          mos(n+'_w',vmem,wg,vsrc_out or vdd,vdd,'P',outw,outl,dd='share' if shared else None)]
    return z

def syn_budget(n,pbias,vs,vdd='vdd',gnd='0',mult=3):
    return [mos(n+'_budget',vs,pbias,vdd,vdd,'P',4.,2.,m=mult)]

