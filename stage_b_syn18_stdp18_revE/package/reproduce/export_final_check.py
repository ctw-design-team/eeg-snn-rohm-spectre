from sample_stdp import dc_C
from verify_stdp import *
out=ROOT/'export_check';out.mkdir(exist_ok=True)
net=(ROOT.parent/'ROHM180_syn18_stdp18_v02.spice').read_text().splitlines()
s=Spice();c='TT';vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];rv=dc_C(c)
# Pair wrapper DC preset: actual bias outputs are exact fixture levels.
body=net+supplies(c)+tie('pre',0)+tie('post',0)+tie('learnraw',0)+tie('rst',vd)+tie('memfix',vr/2)+['Rmem memfix vmem 1000','XPAIR pre post learnraw rst ready pbias vleak vref vw_min vw_max vw vmem vdd 0 pair18_v02']
d=s.run(c,body,'.op',['v(vw)','v(vmem)','i(vmemfix_fix)'],label='final exported pair preset op')
print('Export OP preset',d['v(vw)'][0],flush=True)
# Actual exported budget and synapse, 2 pulses; no embedded original model.
body=net+supplies(c)+tie('nb',rv['nb'],100,512)+tie('vw',(lo+hi)/2,100,448)+[vsrc('memfix',vr/2),'Rmem memfix vmem 1000']+ddrive('VPRE','pre',vd,[(1e-6,1.1e-6),(1.6e-6,1.7e-6)])+['XLI pbias vs vdd 0 syn18_current_budget','XSYN pre vw vmem ready nb vs vdd 0 syn18_v02']
d,retry=run_tran(s,c,body,2e-6,['time','v(vmem)','i(vmemfix)','v(pre)'],'exported syn+budget',step=1e-9)
t=d['time'];ix=(t>=.98e-6)&(t<=1.35e-6)
q=trapezoid(d['i(vmemfix)'][ix],t[ix])*1e15
print('Export syn pulse Q_fC',q,flush=True)
# Exported guarded writer, one LTP pulse. This verifies interface connectivity
# and explicit segmented mimcap equivalents.
body=net+supplies(c)+tie('nb',rv['nb'])+tie('vlo',rv['vlo'])+tie('vhi',rv['vhi'])+tie('vi',rv['vinit'])+tie('tp',rv['vgp'])+tie('low',0)+tie('high',vd)+ddrive('VOE','oe',vd,[(1e-6,1.1e-6)])+inv('oe','oe','oeb')
body+=['XGUARD vw vlo vhi high low nb pvg ovg vdd 0 stdp18_clip_guard','XW low high oe oeb tp high pvg ovg high low high vlo vhi vi vw vdd 0 stdp18_v02',f'.ic v(vw)={rv["vinit"]:.12g}']
d,retry=run_tran(s,c,body,1.8e-6,['time','v(vw)'],'exported guarded writer',step=2e-9)
w=d['v(vw)'];t=d['time'];dv=(np.interp(1.75e-6,t,w)-np.interp(.95e-6,t,w))*1e3
print('Export guarded writer dVW_mV',dv,flush=True)
(out/'export_smoke.txt').write_text(f'Final generated pair18_v02 DC preset OP success.\nExported syn18_v02+syn18_current_budget Q first pulse {q:.6f} fC.\nExported stdp18_clip_guard+stdp18_v02 dVW {dv:.6f} mV.\n')
