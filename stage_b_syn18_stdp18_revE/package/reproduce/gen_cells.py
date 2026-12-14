from refs import *
from syn_gate import syngate,syn_budget
from guard import clipguard
import csv,collections
D=ROOT/'generated';D.mkdir(exist_ok=True)
# Units are the actual CDF nominal MIM geometry, not arbitrary capacitance.
def splitcap(cell,line):
    a=line.split();n,p,q,val=a[:4]
    f=float(val[:-1]) if val.endswith('f') else float(val[:-1])*1000 if val.endswith('p') else None
    assert f is not None,(cell,line)
    if abs(f-16)<1e-7: w,l,m=4.,4.,1
    elif abs(f-36)<1e-7: w,l,m=6.,6.,1
    elif abs(f/64-round(f/64))<1e-7: w,l,m=8.,8.,int(round(f/64))
    else: raise ValueError((cell,line))
    return n,p,q,w,l,m,[f'{n}_{j+1} {p} {q} {w*l:.8g}f' for j in range(m)]
cells={}
def decl(name,pins,body):
    cells[name]=(pins,body)
V='VDD';G='GND'
decl('syn18_v02','PRE_SPIKE VW VMEM READY NBIAS VSRC VDD GND',
 syngate('S','PRE_SPIKE','VW','VMEM','READY','NBIAS',V,G,vsrc_out='VSRC'))
decl('syn18_current_budget','PBIAS VSRC VDD GND',syn_budget('B','PBIAS','VSRC',V,G,mult=3))
decl('stdp18_ctrl','LEARN_EN READY W_RST LEARN LEARNB RSTB VDD GND',
 ctrl('C','LEARN_EN','READY','W_RST','LEARN','LEARNB','RSTB',V,G))
decl('stdp18_trace','SPIKE LEARN VG0 PTR PBIAS VREF E EB TR VALID VDD GND',
 trace('T','SPIKE','LEARN','VG0','PTR','PBIAS','VREF','E','EB','TR','VALID',V,G,ct=256.,ctv=36.,pump=1,timer=1))
decl('stdp18_v02','PRE_E PRE_EB POST_E POST_EB TR_PRE TR_POST PRE_OK POST_OK LEARN LEARNB RSTB VWRITE_LO VWRITE_HI VINIT VW VDD GND',
 weight('W','PRE_E','PRE_EB','POST_E','POST_EB','TR_PRE','TR_POST','PRE_OK','POST_OK','LEARN','LEARNB','RSTB','VWRITE_LO','VWRITE_HI','VINIT','VW',V,G,cw=448.))
decl('stdp18_clip_guard','VW VWRITE_LO VWRITE_HI PRE_OK POST_OK NBIAS PRE_OK_G POST_OK_G VDD GND',
 clipguard('G','VW','VWRITE_LO','VWRITE_HI','PRE_OK','POST_OK','NBIAS','PRE_OK_G','POST_OK_G',V,G))
decl('stdp18_ref_bank','VW_MIN VW_MAX PBIAS VWRITE_LO VWRITE_HI VINIT NBIAS VDD GND',
 refbank('B','VW_MIN','VW_MAX','PBIAS','UNUSED','VWRITE_LO','VWRITE_HI','VINIT','NBIAS',V,G))
decl('stdp18_trace_ref_pre','VINIT PBIAS VLEAK VG0 PTR VDD GND',
 trace_ref('R','VINIT','PBIAS','VLEAK','VG0','PTR',V,G,mult=12))
decl('stdp18_trace_ref_post','VWRITE_HI PBIAS VLEAK VG0 PTR VDD GND',
 trace_ref('R','VWRITE_HI','PBIAS','VLEAK','VG0','PTR',V,G,mult=10))
mrows=[];crows=[];rrows=[];out=['* CTW ROHM180 SNN Stage B candidate B. PRE-DESIGN (cho sign-off Cadence Spectre).',
 '* Original project circuit-only netlist; licensed ROHM core N/P card required externally.',
 '* GND is exposed explicitly; testbench ties GND to SPICE node 0.',
 '* MOS instance geometry represents first-pass contacted diffusion; paired VMEM drain mandatory.',
 '* Each C is nominal equivalent of explicit vdecRO180PDK/mimcap unit shown in MIM_sizing.csv.',
 '* Each R uses effective lpph value from declared W/L; see LPPH_sizing.csv.',
 '* The original model card / skew must NOT be included in this deliverable.']
for cell,(pins,body) in cells.items():
    out+=['',f'.subckt {cell} {pins}']
    for line in body:
        p=line.split();name=p[0]
        if name[0]=='M':
            _,d,g,s,b,model,*par=p
            params=dict(x.split('=',1) for x in par)
            w=float(params['w'][:-1]);l=float(params['l'][:-1]);m=int(params['m'])
            bins=check_size(model,w,l)
            mrows.append(dict(cell=cell,instance=name,device=('nmos18' if model=='N' else 'pmos18'),bin=' / '.join(bins),W_um=w,L_um=l,m=m,
                              D=d,G=g,S=s,B=b,AD_um2=float(params['ad'][:-1]),AS_um2=float(params['as'][:-1]),
                              PD_um=float(params['pd'][:-1]),PS_um=float(params['ps'][:-1]),
                              geometry='paired shared VMEM drain' if cell=='syn18_v02' and name.lower()=='ms_w' else ('dogbone / contact audit' if w<.44 else 'contacted diffusion')))
            out.append(line)
        elif name[0]=='C':
            nm,a,b,w,l,m,lines=splitcap(cell,line)
            crows.append(dict(cell=cell,bank=nm,PLUS=a,MINUS=b,W_um=w,L_um=l,unit_C_fF=w*l,units=m,total_C_fF=w*l*m,CTM_um2=w*l*m,
                              via4_min_per_unit=math.ceil(w*l*.01/(.36*.36)),via4_plan_per_unit=2*math.floor((w-.48+2)/2.36),density_percent=100*(2*math.floor((w-.48+2)/2.36))*.36*.36/(w*l)))
            out.extend(lines)
        elif name[0]=='R':
            nm,a,b,val=p
            size=R6L if abs(float(val)-R6)<.1 else R24L
            rrows.append(dict(cell=cell,instance=nm,device='lpph',PLUS=a,MINUS=b,W_um=3.,L_um=size,m=1,R_eff_ohm=float(val),R_input_ohm=6000 if size==R6L else 24000))
            out.append(line)
        else:raise ValueError(line)
    out.append('.ends '+cell)
out+=['''

* Crosspoint: row/column traces and shared control/ref bank are external.
.subckt crosspoint18_v02 PRE_SPIKE PRE_E PRE_EB POST_E POST_EB TR_PRE TR_POST PRE_OK POST_OK LEARN LEARNB RSTB VWRITE_LO VWRITE_HI VINIT VW VMEM READY NBIAS VSRC VDD GND
XGUARD VW VWRITE_LO VWRITE_HI PRE_OK POST_OK NBIAS PRE_OK_G POST_OK_G VDD GND stdp18_clip_guard
XSTORE PRE_E PRE_EB POST_E POST_EB TR_PRE TR_POST PRE_OK_G POST_OK_G LEARN LEARNB RSTB VWRITE_LO VWRITE_HI VINIT VW VDD GND stdp18_v02
XSYN PRE_SPIKE VW VMEM READY NBIAS VSRC VDD GND syn18_v02
.ends crosspoint18_v02

* Single-pair bench wrapper: production shares the ref bank (32 CW),
* trace-ref groups (up to four simultaneous trace resets) and row/column trace.
.subckt pair18_v02 PRE_SPIKE POST_SPIKE LEARN_EN W_RST READY PBIAS VLEAK VREF VW_MIN VW_MAX VW VMEM VDD GND
XCTRL LEARN_EN READY W_RST LEARN LEARNB RSTB VDD GND stdp18_ctrl
XREF VW_MIN VW_MAX PBIAS WLO WHI WI NB VDD GND stdp18_ref_bank
XBUDGET PBIAS VSRC VDD GND syn18_current_budget
XRPRE WI PBIAS VLEAK VGP PTRP VDD GND stdp18_trace_ref_pre
XRPOST WHI PBIAS VLEAK VGO PTRO VDD GND stdp18_trace_ref_post
XTP PRE_SPIKE LEARN VGP PTRP PBIAS VREF PE PEB TP VP VDD GND stdp18_trace
XTO POST_SPIKE LEARN VGO PTRO PBIAS VREF OE OEB TO VO VDD GND stdp18_trace
XX PRE_SPIKE PE PEB OE OEB TP TO VP VO LEARN LEARNB RSTB WLO WHI WI VW VMEM READY NB VSRC VDD GND crosspoint18_v02
.ends pair18_v02
''']
(D/'ROHM180_syn18_stdp18_v02.spice').write_text('\n'.join(out)+'\n')
csvout(D/'MOS_sizing.csv',mrows);csvout(D/'MIM_sizing.csv',crows);csvout(D/'LPPH_sizing.csv',rrows)
# CTM units grouped by functional bank; use the source Stage A actual unit plan.
area=[]
def cap(group,cap,w,l,units,repeats,src):
    unit=w*l;ctm=unit*units*repeats;cuts=2*math.floor((w-.48+2)/2.36)
    area.append(dict(group=group,cap=cap,W_um=w,L_um=l,C_unit_fF=unit,units_per_bank=units,bank_count=repeats,physical_caps=units*repeats,total_C_fF=ctm,total_CTM_um2=ctm,
                    via_min_per_unit=math.ceil(unit*.01/(.36*.36)),via_plan_per_unit=cuts,via_area_um2=cuts*.36*.36,via_percent=100*cuts*.36*.36/unit,source=src))
# exact topology 960=288+512+160, 250=192 PRE+58 POST
for layer,cw,pre,post in [('L1_2',288,144,32),('L2_3',512,32,16),('L3_4',160,16,10)]:
    cap(layer,'CW',8,8,7,cw,'new weight')
    cap(layer,'C_WB',4,4,1,cw,'new synapse follower')
    cap(layer,'PRE TR',8,8,4,pre,'new trace')
    cap(layer,'PRE TV',6,6,1,pre,'new trace timer')
    cap(layer,'POST TR',8,8,4,post,'new trace')
    cap(layer,'POST TV',6,6,1,post,'new trace timer')
cap('LIF18 r5-C7','C_MEM',10,10,1,58,'Stage A schematic')
cap('LIF18 r5-C7','C_TIMER',5,5,2,58,'Stage A schematic')
for name,w,l,n in [('C_COMP',5,5,6),('C_VREF_RAW',10,10,10),('C_VREF_BUF',10,10,70),('C_VLEAK',10,10,2),('C_PBIAS',10,10,2)]:
    cap('bias18_v02',name,w,l,n,1,'Stage A C7')
for r in crows:
    if r['cell']=='stdp18_ref_bank':
        cap('Shared ref banks',r['bank'],r['W_um'],r['L_um'],r['units'],30,'30 banks (32 crosspoints/bank)')
    elif r['cell']=='stdp18_trace_ref_pre':
        cap('PRE trace refs',r['bank'],r['W_um'],r['L_um'],r['units'],48,'groups of <=4 PRE traces')
    elif r['cell']=='stdp18_trace_ref_post':
        cap('POST trace refs',r['bank'],r['W_um'],r['L_um'],r['units'],15,'groups of <=4 POST traces')
csvout(D/'CTM_budget.csv',area)
total=sum(r['total_CTM_um2'] for r in area);print('CTM total',total,'pct',100*total/6350400,'headroom',635040-total)
print('MOS',len(mrows),'bins',collections.Counter(r['device'] for r in mrows),'all legal',all(r['bin'] for r in mrows))
print('MOS by cell',collections.Counter(r['cell'] for r in mrows),'MIM by cell',collections.Counter(r['cell'] for r in crows))
print('MIM cuts',[(r['W_um'],r['L_um'],r['via_min_per_unit'],r['via_plan_per_unit'],round(r['via_percent'],3)) for r in area[:6]])
assert total<=635040
assert all(r['via_plan_per_unit']>=r['via_min_per_unit'] for r in area)
# Reproduction provides original project circuit, source hashes, script
# generated configuration; no model text in any output files.
PVT_rows=[dict(corner=c,VDD_V=x[0],T_C=x[1],N_section=x[2],P_section=x[3],PBIAS_V=x[4],VLEAK_V=x[5],VREF_V=x[6],VW_MIN_V=x[7],VW_MAX_V=x[8]) for c,x in PVT.items()]
csvout(D/'PVT_bias_inputs.csv',PVT_rows)
(D/'model_fingerprint.json').write_text(json.dumps({'source_sha256':SHA,'model': 'BSIM3v3 / ngspice LEVEL49 equivalent of original HSPICE LEVEL53, conversion in memory only','ngspice':'44.2 shared','LIF_reconstruction_sha256':hashlib.sha256(P.Path(os.environ.get('LIF_RECON',str(ROOT.parent/'reference/lif18_v02_r5_C7_reconstruction.spice'))).read_bytes()).hexdigest()},indent=2)+'\n')
