from refs import *
from syn_gate import syngate
from multiprocessing import Pool
import pandas as pd, itertools
OUT=ROOT/'stdpB_results';OUT.mkdir(exist_ok=True)
PRE_MULT=12
POST_MULT=10
CT=256.
CTV=36.
PUMP_PRE=1
PUMP_POST=1
LAYERS={'L1_2':(2,9),'L2_3':(16,32),'L3_4':(10,16)}
def tie(n,v,R=100,C=100):
    return [vsrc(n+'_fix',v),f'R{n}_fix {n}_fix {n} {R:.7g}',f'C{n}_fix {n} 0 {C:.7g}f']
def supplies(c):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
    return tie('vdd',vd,.05,100000)+tie('pbias',pb,100,200)+tie('vleak',vl,100,200)+tie('vref',vr,100,1000)+tie('ready',vd,100,10)+tie('vw_min',lo,100,100)+tie('vw_max',hi,100,100)
def bank(c,pre_mult=PRE_MULT,post_mult=POST_MULT):
    z=supplies(c)
    z+=refbank('rb','vw_min','vw_max','pbias','vleak','vlo','vhi','vinit','nb')
    z+=trace_ref('pr','vinit','pbias','vleak','vgp','ptrp',mult=pre_mult)
    z+=trace_ref('po','vhi','pbias','vleak','vgo','ptro',mult=post_mult)
    return z
def ddrive(name,node,vd,events,edge=2e-9,R=100):
    return [digital(name,node+'_fix',vd,events,edge=edge),f'R{node}_drv {node}_fix {node} {R}']
def ctrl_body(vd,le=True,reset_end=1e-6):
    return [pwl('VRST','rst_fix','0',[(0,vd),(reset_end,vd),(reset_end+2e-9,0)]),
            'Rrst_drv rst_fix rst 100',
            pwl('VLE','learn_fix','0',[(0,0),(reset_end+0.2e-6,0),(reset_end+0.202e-6,vd if le else 0)]),
            'Rlearn_drv learn_fix learnraw 100']+ctrl('ctrl','learnraw','ready','rst','learn','learnb','rstb')
def traces_main(ctv=CTV):
    return trace('tp','pre','learn','vgp','ptrp','pbias','vref','pe','peb','trp','pv',ct=CT,ctv=ctv,pump=PUMP_PRE)+trace('to','post','learn','vgo','ptro','pbias','vref','oe','oeb','tro','ov',ct=CT,ctv=ctv,pump=PUMP_POST)
def weights_main(n='w',vw='vw',preset='vinit'):
    return weight(n,'pe','peb','oe','oeb','trp','tro','pv','ov','learn','learnb','rstb','vlo','vhi',preset,vw)
def load_gate_devices(pf,qf):
    return fanloads('pf','trp','pv','oe','peb',1.8,'vinit','vlo',pf)+fanloads('of','tro','ov','pe','oeb',1.8,'vhi','vinit',qf,kind='post')
def run_tran(s,c,body,stop,keys,label,step=2e-9,tight=False):
    opts=TRAN_OPT
    if tight:opts=opts.replace('reltol=5e-4','reltol=1e-4').replace('abstol=1e-12','abstol=1e-13').replace('vntol=1e-6','vntol=1e-7')
    try:return s.run(c,body,f'.tran {step:.13g} {stop:.13g} 0 {step:.13g}',keys,options=opts,label=label),0
    except RuntimeError:
        # Retain analysis and data; numerical recovery only.
        try:return s.run(c,body,f'.tran {step/2:.13g} {stop:.13g} 0 {step/2:.13g}',keys,options=opts.replace('method=gear','method=trap'),label=label+' retry trap'),1
        except RuntimeError:
            return s.run(c,body,f'.tran {step/2:.13g} {stop:.13g} 0 {step/2:.13g}',keys,options=opts+' reltol=1e-3 gmin=1e-11 vntol=2e-6 abstol=2e-12',label=label+' retry 2'),2
def crossings(t,x,thr,edge='fall'):
    idx=np.where((x[:-1]>=thr)&(x[1:]<thr) if edge=='fall' else (x[:-1]<thr)&(x[1:]>=thr))[0]
    return [t[k]+(thr-x[k])*(t[k+1]-t[k])/(x[k+1]-x[k]) for k in idx]
