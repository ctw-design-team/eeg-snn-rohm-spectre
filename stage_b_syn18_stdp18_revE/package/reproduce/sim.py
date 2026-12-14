"""Private pre-design ngspice runner; uses only the two licensed core card sources.
Never prints or writes model card contents. Model translations are in memory."""
import ctypes as C, pathlib as P, re, zipfile, hashlib, os, sys, json, math, time
import numpy as np
from scipy.integrate import trapezoid
ROOT=P.Path(__file__).resolve().parent
ARCHIVE=P.Path(os.environ.get("ROHM_ARCHIVE",str(ROOT.parent/"licensed_rohm018_cadence.zip"))).resolve()
with zipfile.ZipFile(ARCHIVE) as z:
    mdb=z.read("rohm_model/bu40n1.mdl")
    skb=z.read("rohm_model/bu40n1.skw")
SHA={"archive":hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),"bu40n1.mdl":hashlib.sha256(mdb).hexdigest(),"bu40n1.skw":hashlib.sha256(skb).hexdigest()}
assert SHA["bu40n1.mdl"]=="ea93afcb735078214cf76301f00477f82431a8d81a11f1b127f1336b21d122e9"
assert SHA["bu40n1.skw"]=="4bc9fa4c006d7f6287cde2f4329f500c467b8bf31f6af46c4e11900f01db0b7a"
mdl=mdb.decode(); skw=skb.decode()
matches=list(re.finditer(r'(?im)^\s*\.model\s+(\S+)\s+(NMOS|PMOS)\b',mdl))
CARDS={}
for i,ma in enumerate(matches):
    name=ma.group(1).upper()
    if re.fullmatch(r'[NP]\.\d+',name): CARDS[name]=mdl[ma.start():matches[i+1].start() if i+1<len(matches) else len(mdl)]
assert len(CARDS)==22
SECTIONS={sec.upper():b for sec,b in re.findall(r'(?ims)^\s*\.lib\s+(\w+)\s*\n(.*?)^\s*\.endl\b[^\n]*',skw)}
# Values from ADE log 14 Dec; labels corrected according to its note.
# VDD, T, N section, P section, PBIAS, VLEAK, VREF, VW_MIN, VW_MAX
PVT={'TT':(1.8,27,'NT','PT',1.338,.3165,.6643,1.164,1.354),
     'SS':(1.62,-40,'NS','PS',1.037,.4483,.6473,.8852,1.063),
     'FF':(1.98,125,'NF','PF',1.665,.1609,.659,1.460,1.664),
     'SF':(1.8,27,'NS','PF',1.403,.3711,.7125,1.236,1.420),
     'FS':(1.8,27,'NF','PS',1.274,.262,.6181,1.092,1.288)}
CORNERS=tuple(PVT)
def assignments(s):
    return {k.lower():v.lower() for k,v in re.findall(r'\b(\w+)\s*=\s*([^\s]+)',s)}
def model_lines(c):
    _,_,n,p,*_=PVT[c]
    an,ap=assignments(SECTIONS[n]),assignments(SECTIONS[p])
    for k in an.keys()&ap.keys(): assert an[k]==ap[k]
    lines=[f'.param {k}={v}' for k,v in {**an,**ap}.items()]
    for name,b in CARDS.items():
        b,k=re.subn(r'(?i)\blevel\s*=\s*53\b','LEVEL=49',b);assert k==1
        lines += [re.sub(r"'([^']*)'",r'{\1}',l) if not l.lstrip().startswith('*') else l for l in b.splitlines()]
    return lines

# Extract dimensional bin bounds, without copying proprietary cards.
BINS={}
for name,b in CARDS.items():
    q=assignments(b)
    BINS[name]=tuple(float(q[k])*1e6 for k in ("wmin","wmax","lmin","lmax"))
def candidates(p,w,l):
    return [name for name,(wmin,wmax,lmin,lmax) in BINS.items() if name[0]==p and wmin-1e-8<=w<=wmax+1e-8 and lmin-1e-8<=l<=lmax+1e-8]
def check_size(p,w,l):
    assert .22-1e-8<=w<=50+1e-8 and .18-1e-8<=l<=5+1e-8 and abs(w/.02-round(w/.02))<1e-6 and abs(l/.02-round(l/.02))<1e-6,(p,w,l)
    b=candidates(p,w,l)
    assert b,(p,w,l)
    return b
# Same geometry as first-pass ROHM PCell contacted diffusion. For W<.44 model
# a dogbone contact (0.44 x .50 rectangle; conservative rather than zero AD/PD).
# Shared adjacent drains have one common diffusion between 2 gates, equal
# split of area/perimeter; count gate perimeter for each instance.
def geom(w,shared=False,stretch=.50):
    width=max(.44,w)
    if shared:
        gap=.56 # two gate-to-contact spaces + one contact; layout verification required
        return width*gap/2, width+gap
    return width*stretch, 2*(width+stretch)
def mos(name,d,g,s,b,p,w,l,m=1,sd="contact",dd=None,explicit=False,geometry=True):
    keys=check_size(p,w,l)
    model=keys[0] if explicit else p
    out=f'M{name} {d} {g} {s} {b} {model} w={w:.12g}u l={l:.12g}u m={m}'
    if geometry:
        ad,pd=geom(w,dd=="share") if dd!="zero" else (0.,0.)
        ass,ps=geom(w,sd=="share") if sd!="zero" else (0.,0.)
        out+=f' ad={ad:.12g}p as={ass:.12g}p pd={pd:.12g}u ps={ps:.12g}u'
    return out

CB=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int,C.c_void_p)
EX=C.CFUNCTYPE(C.c_int,C.c_int,C.c_bool,C.c_bool,C.c_int,C.c_void_p)
class Complex(C.Structure):_fields_=[('cx_real',C.c_double),('cx_imag',C.c_double)]
class Vector(C.Structure):
    _fields_=[('v_name',C.c_char_p),('v_type',C.c_int),('v_flags',C.c_short),('v_realdata',C.POINTER(C.c_double)),('v_compdata',C.POINTER(Complex)),('v_length',C.c_int)]
LIB=C.CDLL(os.environ.get('NGSPICE_LIB','libngspice.so.0'))
LIB.ngSpice_Init.argtypes=[C.c_void_p]*7;LIB.ngSpice_Init.restype=C.c_int
LIB.ngSpice_Command.argtypes=[C.c_char_p];LIB.ngSpice_Command.restype=C.c_int
LIB.ngSpice_Circ.argtypes=[C.POINTER(C.c_char_p)];LIB.ngSpice_Circ.restype=C.c_int
LIB.ngGet_Vec_Info.argtypes=[C.c_char_p];LIB.ngGet_Vec_Info.restype=C.POINTER(Vector)
LIB.ngSpice_CurPlot.restype=C.c_char_p
LIB.ngSpice_AllVecs.argtypes=[C.c_char_p];LIB.ngSpice_AllVecs.restype=C.POINTER(C.c_char_p)
class Spice:
    def __init__(self):
        self.log=[]; self.exits=[]; self.diags=[]
        @CB
        def send(s,i,p): self.log.append(s.decode(errors='replace'));return 0
        @EX
        def exitcb(status,immediate,quit_,id,p): self.exits.append((int(status),immediate,quit_));return 0
        self.cb=send;self.ex=exitcb
        LIB.ngSpice_Init(self.cb,None,self.ex,None,None,None,None)
        self.cmd('set nomoremode');self.cmd('set noaskquit');self.cmd('set ngbehavior=hsa');self.cmd('version')
        self.version=next((x for x in self.log if re.search(r'ngspice-\d',x,re.I)),"version unknown")
    def cmd(self,s): return LIB.ngSpice_Command(s.encode())
    def circuit(self,L):
        self.cmd('destroy all');self.cmd('remcirc')
        self.log=[];self.exits=[]
        a=[v.encode('utf-8') for v in L];arr=(C.c_char_p*(len(a)+1))(*a,None)
        ret=LIB.ngSpice_Circ(arr)
        if ret or self.exits: raise RuntimeError('ngspice circuit load error')
    def vec(self,k):
        v=LIB.ngGet_Vec_Info(k.encode())
        if not v: raise KeyError(k)
        v=v.contents
        if v.v_length<1: raise ValueError((k,v.v_length))
        if v.v_realdata: return np.ctypeslib.as_array(v.v_realdata,shape=(v.v_length,)).copy()
        if v.v_compdata:
            rr=np.array([v.v_compdata[j].cx_real for j in range(v.v_length)])
            ii=np.array([v.v_compdata[j].cx_imag for j in range(v.v_length)])
            return rr+1j*ii
        raise ValueError(k+' missing data')
    def run(self,corner,body,analysis,keys,options="",label=""):
        vdd,temp,*_=PVT[corner]
        deck=['ROHM18 SNN pre-design (private in-memory models)',f'.temp {temp}',
            '.options reltol=1e-4 abstol=2e-16 vntol=1e-8 gmin=1e-15 itl1=500 itl4=500 method=gear maxord=2 '+options]+body+model_lines(corner)+['.save '+' '.join(keys),analysis,'.end']
        self.circuit(deck)
        start=time.monotonic()
        ret=self.cmd('run')
        # Don't export logs; diagnostic summaries only. Raise on errors/truncation.
        errs=[s for s in self.log if re.search(r'(^|\b)(error:|fatal|timestep too small|simulation\(s\) aborted|doAnalyses:)',s,re.I)]
        if ret or self.exits or errs:
            print('Simulation issue:',label,corner,'return',ret,'exits',self.exits,'errors',len(errs),file=sys.stderr)
            # Internal-only log excluded from package.
            # Retain diagnostic messages in process memory only.
            raise RuntimeError('ngspice run failed: '+label)
        dat={k:self.vec(k) for k in keys}
        met={'corner':corner,'label':label,'seconds':round(time.monotonic()-start,4),
             'warning_count':sum('warning' in x.lower() for x in self.log),
             'npoints':len(next(iter(dat.values())))}
        self.diags.append(met)
        return dat

def pwl(name,p,n,pts):
    assert all(pts[i][0]>pts[i-1][0] for i in range(1,len(pts))),pts
    return f'{name} {p} {n} PWL('+' '.join(f'{t:.13g} {v:.13g}' for t,v in pts)+')'
def digital(name,p,vdd,events,edge=1e-9,base=0):
    pts=[(0,base)]
    for start,end in events:
        pts += [(start-edge/2,base),(start+edge/2,vdd),(end-edge/2,vdd),(end+edge/2,base)]
    return pwl(name,p,'0',pts)
def vsrc(n,v,ac=None):
    return f'V{n} {n} 0 DC {v:.13g}'+(f' AC {ac}' if ac is not None else '')
def csvout(path,rows):
    import csv
    if not rows:return
    P.Path(path).parent.mkdir(parents=True,exist_ok=True)
    with open(path,'w',newline='') as f:
        cw=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='raise');cw.writeheader();cw.writerows(rows)
if __name__=='__main__':
    s=Spice()
    print(s.version, SHA)
    x=s.run('TT',[vsrc('vdd',1.8),vsrc('g',1.2),vsrc('d',.5),mos('t','d','g','vdd','vdd','P',.36,1.5)],'.op',['v(d)','i(vd)'])
    print(x, s.diags)
