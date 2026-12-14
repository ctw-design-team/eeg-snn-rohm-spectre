from stdp import *
def comp(n,a,b,out,nb,vdd='vdd',gnd='0'):
    # noninverting comparator: out high when a>b.
    t=n+'_tail';d=n+'_diode';x=n+'_outa';xb=n+'_second'
    return [mos(n+'_nt',t,nb,gnd,gnd,'N',.66,2.),
            mos(n+'_na',d,a,t,gnd,'N',1.2,.78),
            mos(n+'_nb',x,b,t,gnd,'N',1.2,.78),
            mos(n+'_pa',d,d,vdd,vdd,'P',1.2,.78),
            mos(n+'_pb',x,d,vdd,vdd,'P',1.2,.78),
            # second stage level-translates the high-common-mode N-pair
            # output. Its operating input near PMOS mirror diode voltage
            # compensates the high floor of a 5T N differential output.
            mos(n+'_p2',xb,x,vdd,vdd,'P',1.2,.78),
            mos(n+'_n2',xb,nb,gnd,gnd,'N',.34,2.)]+inv(n+'_1',xb,out,vdd,gnd)
def clipguard(n,vw,vl,vh,pv,ov,nb,pvg,ovg,vdd='vdd',gnd='0'):
    dn=n+'_dn';up=n+'_up';pb=n+'_pb';ob=n+'_ob'
    z=comp(n+'_dn_',vw,vl,dn,nb,vdd,gnd)+comp(n+'_up_',vh,vw,up,nb,vdd,gnd)
    z+=nand(n+'_dp',[dn,pv],pb,vdd,gnd)+inv(n+'_di',pb,pvg,vdd,gnd)
    z+=nand(n+'_up',[up,ov],ob,vdd,gnd)+inv(n+'_ui',ob,ovg,vdd,gnd)
    return z
