from refs import *
from syn_gate import syngate
from syn_gate_revA import syngate as oldsyn
from multiprocessing import Pool
def task(c):
 s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
 rows=[]
 for name,cell in [('A',oldsyn),('B',syngate)]:
    body=[vsrc('vdd',vd),vsrc('pbias',pb),vsrc('ready',vd),vsrc('mem',vr/2)]
    body+=ndrv('bn','pbias','nb',pm=16,nm=8)+['Cnb nb 0 512f']
    ev=[(3e-6+j*1e-6,3.1e-6+j*1e-6) for j in range(12)]
    body += [digital('VPRE','pre_fix',vd,ev,edge=2e-9),'Rpre pre_fix pre 100',
             pwl('VRST','rst_fix','0',[(0,0),(1e-6,0),(1.002e-6,vd)]),'Rrst rst_fix rstb 100']
    keys=['time','v(pre)'];rec=[]
    for k,q in enumerate(np.linspace(lo,hi,5)):
        vw=f'vw{k}';init=f'init{k}';rst=f'rmid{k}';mem=f'mem{k}'
        body+=[vsrc(init,q),f'Cw{k} {vw} 0 448f',vsrc(mem+'_fix',vr/2),f'R{mem} {mem} {mem}_fix 1k',
               mos(f'init{k}a',vw,'rstb',rst,'vdd','P',.44,3.),mos(f'init{k}b',rst,'rstb',init,'vdd','P',.44,3.)]
        body+=cell('s'+str(k),'pre',vw,mem,'ready','nb')
        keys += [f'v({vw})',f'i(v{mem}_fix)',f'v(s{k}_wg)'];rec.append((q,vw,mem,k))
    try:d=s.run(c,body,'.tran 1n 15.2u 0 1n',keys,options=TRAN_OPT,label=f'disturb {name}')
    except RuntimeError:d=s.run(c,body,'.tran .5n 15.2u 0 .5n',keys,options=TRAN_OPT.replace('method=gear','method=trap'),label=f'disturb {name} retry')
    t=d['time']
    for q,vw,mem,k in rec:
        x=d[f'v({vw})'];i=d[f'i(v{mem}_fix)']
        a=float(np.interp(2.9e-6,t,x));b=float(np.interp(14.8e-6,t,x));u=(t>2.99e-6)&(t<3.3e-6)
        maxd=np.max(np.abs(x[t>2.9e-6]-a))*1e3
        rows.append(dict(corner=c,rev=name,vw_ref=q,before_V=a,after_V=b,dvw_12pre_mV=(b-a)*1e3,max_abs_transient_mV=maxd,q_first_fC=trapezoid(i[u],t[u])*1e15))
    print(c,name,[(r['vw_ref'],round(r['dvw_12pre_mV'],4),round(r['max_abs_transient_mV'],3),round(r['q_first_fC'],3)) for r in rows if r['rev']==name],flush=True)
 return rows
if __name__=='__main__':
 with Pool(5,maxtasksperchild=1) as p:
    rows=sum(p.map(task,CORNERS),[])
 csvout(ROOT/'read_disturb.csv',rows)
