from syn_gate import *
from stdp import TRAN_OPT
from multiprocessing import Pool
import pandas as pd
OUT=ROOT/'syn_results';OUT.mkdir(exist_ok=True)
LIF_FILE=P.Path(os.environ.get('LIF_RECON',str(ROOT.parent/'reference/lif18_v02_r5_C7_reconstruction.spice')))
EXPECTED_LIF_SHA="aa6426b6e8924be6ddca6d3d43c47f9de603657d3721bd2bcd5b5a7e49c4b7f1"
assert hashlib.sha256(LIF_FILE.read_bytes()).hexdigest()==EXPECTED_LIF_SHA, "LIF reconstruction hash mismatch"
LIF_SRC=LIF_FILE.read_text().splitlines()
# 32-cell NBIAS bank (ratio unchanged from screening but more current to drive fan-out).
def nb_bank(n,pbias,nb,vdd='vdd',gnd='0'):
    return ndrv(n,pbias,nb,vdd,gnd,pm=16,nm=8)+[f'C{n}_nb {nb} {gnd} 512f']
def tie(name,value,rr=100,cf=100):
    return [vsrc(name+'_fix',value),f'R{name}_fix {name}_fix {name} {rr}',f'C{name}_fix {name} 0 {cf}f']
def supplies(c):
    vd,T,_,_,pb,vl,vr,lo,hi=PVT[c]
    return tie('vdd',vd,.05,100000)+tie('pbias',pb,100,200)+tie('vleak',vl,100,200)+tie('vref',vr,100,1000)+tie('logic0',0.,100,10)+tie('logic1',vd,100,10)
def sv(s,c,body,analysis,keys,label,transient=False,options=""):
    if not transient:return s.run(c,body,analysis,keys,label=label,options=options)
    try:return s.run(c,body,analysis,keys,label=label,options=TRAN_OPT+' '+options)
    except RuntimeError:
        print('retry',c,label,flush=True)
        return s.run(c,body,analysis,keys,label=label+' retry trap',options=TRAN_OPT.replace('method=gear','method=trap')+' '+options)
