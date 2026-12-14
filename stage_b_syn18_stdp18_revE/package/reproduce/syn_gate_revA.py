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
def syngate(n,pre,vw,vmem,ready,nb,vdd='vdd',gnd='0',outw=.44,outl=5.,shared=True,
            nstack=0,swl=2.,sww=.44,tailw=4.,taill=1.,pairw=4.,pairl=.78,loadw=4.,loadl=.78):
    enb=n+'_eb';en=n+'_e';wg=n+'_wg'
    z=nand(n+'_ctl',[pre,ready],enb,vdd,gnd)+inv(n+'_enable',enb,en,vdd,gnd)
    z+=follower(n+'_buf',vw,wg,nb,vdd,gnd,enable=en,tailw=tailw,taill=taill,pairw=pairw,pairl=pairl,loadw=loadw,loadl=loadl)
    z += [mos(n+'_clamp',wg,en,vdd,vdd,'P',.66,.38)]
    src=vdd
    for i in range(nstack):
        d=n+'_ss'+str(i)
        z+=[mos(n+'_s'+str(i),d,enb,src,vdd,'P',sww,swl)];src=d
    z+=[mos(n+'_w',vmem,wg,src,vdd,'P',outw,outl,dd='share' if shared else None)]
    return z

