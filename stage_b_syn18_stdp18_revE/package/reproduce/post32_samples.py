from sample_stdp import dc_C
from guard import *
from verify_stdp import *
OUT=ROOT/'stdpB_results'/'guard_E';OUT.mkdir(exist_ok=True)
def task(c):
 s=Spice();vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];rv=dc_C(c)
 tr=pd.read_csv(ROOT/'stdpB_results'/'sample_C'/f'{c}_trace_wave.csv.gz')
 tv=tr['time'].to_numpy();vtr=tr['v(l2_3_post_tr)'].to_numpy()
 tg=float(np.interp(1.5e-6,tv,vtr))
 body=supplies(c)+tie('learn',vd)+tie('learnb',0)+tie('rstb',vd)+tie('low',0)+tie('high',vd)
 for k in ['vlo','vhi','vinit','nb']:body+=tie(k,rv[k],100,1000)
 body+=tie('tro',tg,100,128)+ddrive('VPRE','pe',vd,[(1.5e-6,1.6e-6)],edge=3e-9)+inv('ip','pe','peb')
 keys=['time'];rr=[]
 for j in range(32):
    w=f'vw{j}';pvg=f'pvg{j}';ovg=f'ovg{j}'
    body+=clipguard(f'c{j}',w,'vlo','vhi','low','high','nb',pvg,ovg)
    body+=weight(f'w{j}','pe','peb','low','high','high','tro',pvg,ovg,'learn','learnb','rstb','vlo','vhi','vinit',w)
    body+=[mos(f'load{j}','0',w,'0','0','N',2.,.78),f'.ic v({w})={rv["vinit"]:.12g}']
    key='v('+w+')';keys.append(key);rr.append((j,key))
 d,rt=run_tran(s,c,body,2.4e-6,keys,'32 actual writers sampled POST trace',step=2e-9)
 t=d['time'];rs=[]
 for j,k in rr:
    w=d[k];v0=float(np.interp(1.4e-6,t,w));v1=float(np.interp(2.3e-6,t,w));m=t>=1.4e-6
    rs.append(dict(corner=c,n_writers=32,dt_us=-.5,writer=j+1,before_V=v0,after_V=v1,dvw_mV=(v1-v0)*1e3,
      min_VW_V=float(w[m].min()),max_VW_V=float(w[m].max()),TR_POST_sample_V=tg,method='sampled_loaded_trace_actual_32_writers',solver_retry=rt))
 pd.DataFrame(rs).to_csv(OUT/f'{c}_full_n32_sampled_dt-0.5.csv',index=False)
 print(c,'32 sampled writers',min(r['dvw_mV'] for r in rs),max(r['dvw_mV'] for r in rs),flush=True)
if __name__=='__main__':
 with Pool(2,maxtasksperchild=1) as p:
    for q in p.imap_unordered(task,['SS','FF']):pass
