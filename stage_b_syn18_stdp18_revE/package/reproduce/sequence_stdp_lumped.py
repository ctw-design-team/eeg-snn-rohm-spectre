from verify_stdp import *
import time
OUT=ROOT/'stdpB_results'/'lumped';OUT.mkdir(exist_ok=True)
DT_GRID=[-5.5,-5.,-4.5,-3.,-1.5,-.5,-.2,0.,.2,.5,1.5,3.,4.5,5.,5.5]
def bank_fixture(s,c):
    # DC operating voltages come from the complete MOS ref bank at the same
    # PVT and measured Stage A bias pins. These fixtures isolate pair
    # transfer/timing from shared driver loading, not a PDK substitute.
    keys=['v(vlo)','v(vhi)','v(vinit)','v(nb)','v(vgp)','v(vgo)','v(ptrp)','v(ptro)']
    op=s.run(c,bank(c),'.op',keys,label='DC ref extraction')
    body=supplies(c)
    for k in keys:body+=tie(k[2:-1],float(op[k][0]),100,128 if k in ['v(vgp)','v(vgo)'] else 100)
    return body
def measured_load(s,c):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
    # Worst small-signal capacitance of the actual MOS input, calculated
    # from the original BSIM model, not from a guessed Cox.
    body=[vsrc('vdd',vd),vsrc('vlo',lo),vsrc('vhi',hi),vsrc('vmid',(lo+hi)/2.)]
    rec=[];keys=[]
    for j,g in enumerate([0.,vd*.5,vd]):
        n='digital'+str(j)
        body += [vsrc(n,g,1),mos(n+'_n','0',n,'0','0','N',.66,.18),mos(n+'_p','vdd',n,'vdd','vdd','P',.66,.18)]
        k=f'i(v{n})';keys.append(k);rec.append(('logic',k))
    for j,g in enumerate(np.linspace(max(0.,lo-.75),vd,15)):
        for a,b in [('vlo','vmid'),('vmid','vmid'),('vmid','vhi'),('vhi','vhi')]:
            n='an'+str(len(rec));body+=[vsrc(n,g,1),mos(n,a,n,b,'vdd','P',WRITE_W,WRITE_L)]
            k=f'i(v{n})';keys.append(k);rec.append(('analog',k))
    d=s.run(c,body,'.ac lin 1 1meg 1meg',keys,label='measured fanout gate C')
    caps={k:max(abs(d[v][0].imag/(2*np.pi*1e6)*1e15) for mode,v in rec if mode==k) for k in ['logic','analog']}
    csvout(OUT/f'{c}_gatecap.csv',[dict(corner=c,logic_input_fF=caps['logic'],analog_input_fF=caps['analog'])])
    return caps
