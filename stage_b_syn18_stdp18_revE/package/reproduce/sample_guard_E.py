from two_pass_stdp import trace_pass
from sequence_stdp_lumped import measured_load
from verify_stdp import *
from guard import clipguard
OUT=ROOT/'stdpB_results'/'sample_E';OUT.mkdir(exist_ok=True)
TRACE_OUT=ROOT/'stdpB_results'/'sample_C'
DT=[-5.5,-5.,-4.5,-3.,-1.5,-.5,-.2,0.,.2,.5,1.5,3.,4.5,5.,5.5]
def dc_C(c):
    d=pd.read_csv(ROOT/'ref_final_dc_C.csv')
    r=d[(d.corner==c)&(d.load_A==0)].iloc[0]
    return {k[2:-1]:float(r[k]) for k in ['v(vlo)','v(vhi)','v(vinit)','v(nb)','v(vgp)','v(vgo)','v(ptrp)','v(ptro)']}
def interp_pwl(name,node,t,v,age,start=1.5e-6):
    # Use the actual loaded trace time series at the age of the second event.
    # Include the whole 100 ns write overlap, not a guessed exponential.
    xs=np.linspace(0,100e-9,11)
    ys=np.interp(1e-6+age+xs,t,v)
    z=[(0.,float(ys[0])),(start-4e-9,float(ys[0]))]+[(start+float(x),float(y)) for x,y in zip(xs,ys)]
    z+=[(start+150e-9,float(ys[-1]))]
    return [pwl(name,node+'_fix','0',z),f'R{node}_fix {node}_fix {node} 1k']
def sample_writer(s,c,layer,rv,sig,rows):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c];pf,qf=LAYERS[layer]
    body=supplies(c)+tie('learn',vd,1000,100)+tie('learnb',0.,1000,100)+tie('rstb',vd,1000,100)+tie('low',0,1000,100)+tie('high',vd,1000,100)
    for x in ['vlo','vhi','vinit','nb']:body+=tie(x,rv[x],100,1000)
    keys=['time'];recs=[];a=1.5e-6;b=1.6e-6
    for j,dt in enumerate(DT):
        name='w'+str(j);vw=name+'_vw';e=name+'_e';eb=name+'_eb';tr=name+'_tr';valid=name+'_va';age=abs(dt)*1e-6
        mode='PRE' if dt>0 else 'POST'
        nodes=sig[(layer,mode)]
        vals=list(nodes.values());tx,vx=vals[0];tv,vv=vals[3]
        # writer E/EB drives actual NAND3, VALID comes from measured trace.
        body+=ddrive('V'+name,e,vd,[(a,b)] if dt!=0 else [],edge=3e-9,R=500)+inv(name+'_ei',e,eb)
        body+=interp_pwl('V'+tr,tr,tx,vx,age,start=a)+interp_pwl('V'+valid,valid,tv,vv,age,start=a)
        if dt>0:
            pe,peb,oe,oeb='low','high',e,eb;tp,to=tr,'high';pv,ov=valid,'low'
        elif dt<0:
            pe,peb,oe,oeb=e,eb,'low','high';tp,to='high',tr;pv,ov='low',valid
        else:
            pe,peb,oe,oeb='low','high','low','high';tp,to='high','high';pv,ov='low','low'
        pvg=name+'_pvg';ovg=name+'_ovg'
        body+=clipguard(name+'_clip',vw,'vlo','vhi',pv,ov,'nb',pvg,ovg)
        body+=weight(name,pe,peb,oe,oeb,tp,to,pvg,ovg,'learn','learnb','rstb','vlo','vhi','vinit',vw)
        # Gate-only syn read input (no DC loading, conservative inversion C).
        body += [mos(name+'_readload','0',vw,'0','0','N',2.,.78),f'.ic v({vw})={rv["vinit"]:.12g}',f'.nodeset v({name}_wrk)={rv["vinit"]:.12g} v({name}_iso)={rv["vinit"]:.12g}']
        key=f'v({vw})';keys.append(key);recs.append((dt,key,float(np.interp(1e-6+age,tx,vx)),float(np.interp(1e-6+age,tv,vv))))
    d,rt=run_tran(s,c,body,2.4e-6,keys,f'sampled trace actual CW writer {layer}',step=2e-9)
    t=d['time'];rs=[]
    trp=next(r for r in rows if r['layer']==layer and r['kind']=='PRE')
    tro=next(r for r in rows if r['layer']==layer and r['kind']=='POST')
    for dt,key,trv,vav in recs:
        w=d[key];v0=float(np.interp(a-.08e-6,t,w));v1=float(np.interp(b+.65e-6,t,w));m=(t>=a-.08e-6)&(t<=b+.65e-6)
        rs.append(dict(corner=c,layer=layer,test='sampled_trace_actual_writer',dt_us=dt,fan_pre=pf,fan_post=qf,n_writers=1,
            VW_before_V=v0,VW_after_V=v1,delta_mV=(v1-v0)*1e3,TR_at_event_V=trv,VALID_at_event_V=vav,
            VW_min_measured_V=float(w[m].min()),VW_max_measured_V=float(w[m].max()),VW_min_spec_V=lo,VW_max_spec_V=hi,
            PRE_timeout_us=trp['timeout_us'],POST_timeout_us=tro['timeout_us'],VLO_DC_V=rv['vlo'],VHI_DC_V=rv['vhi'],solver_retry=rt))
    pd.DataFrame(rs).to_csv(OUT/f'{c}_{layer}_curve.csv',index=False)
    print(c,layer,'sampled actual writer',len(t),'min/max',round(min(r['delta_mV'] for r in rs),3),round(max(r['delta_mV'] for r in rs),3),flush=True)
    return rs
def task(c):
 s=Spice();rv=dc_C(c)
 raw=pd.read_csv(TRACE_OUT/f'{c}_trace_wave.csv.gz');t=raw['time'].to_numpy()
 rows=pd.read_csv(TRACE_OUT/f'{c}_trace.csv').to_dict('records')
 sig={}
 for layer in LAYERS:
    for typ in ['PRE','POST']:
        n=layer.lower()+'_'+typ.lower()
        sig[(layer,typ)]={f'v({n}_{x})':(t,raw[f'v({n}_{x})'].to_numpy()) for x in ['tr','e','eb','valid','tv']}
 for layer in LAYERS:
    try:sample_writer(s,c,layer,rv,sig,rows)
    except Exception as e:print('ERROR sampled D',c,layer,repr(e),flush=True)
 return c
if __name__=='__main__':
 with Pool(5,maxtasksperchild=1) as p:
    for c in p.imap_unordered(task,CORNERS):print('done sampled',c,flush=True)
