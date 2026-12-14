from two_pass_stdp import trace_pass
from sequence_stdp_lumped import measured_load
from verify_stdp import *
OUT=ROOT/'stdpB_results'/'sample_C';OUT.mkdir(exist_ok=True)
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
def task(c):
 s=Spice();rv=dc_C(c);caps=measured_load(s,c)
 import two_pass_stdp as ts
 ts.OUT=OUT
 trace_pass(s,c,rv,caps)
 return c
if __name__=='__main__':
 with Pool(5,maxtasksperchild=1) as p:
    for c in p.imap_unordered(task,CORNERS):print('done trace',c,flush=True)
