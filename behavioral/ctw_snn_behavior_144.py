#!/usr/bin/env python3
"""CTW ROHM SNN behavioral model calibrated to the Spectre silicon baseline.
Dependencies: python -m pip install numpy scipy scikit-learn matplotlib numba
Run: python ctw_snn_behavior_144.py --out snn_results --corner TT
Device-level calibration uses the sign-off measurements. Network predictions
come from the behavioral model and its offline STDP replay.
Times: integer ticks at 20 ns. Voltages V, currents nA, caps fF.
Optional synaptic normalization is an offline training helper requiring
hardware support or periodic external weight preset. --pure-stdp disables it.
No backpropagation, softmax or fitted software classifier. Inference is
count/argmax (ties choose lowest index, no spikes invalid).
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import argparse, csv, json, math
from pathlib import Path
from typing import NamedTuple
import numpy as np
from scipy.ndimage import zoom
from numba import njit
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EST = "[Mô hình hành vi hiệu chuẩn theo số đo Spectre]"
DT_US = .020
CMEM = 100.


class Corner(NamedTuple):
    strong_nA: float
    weak_nA: float
    ratio_sw: float
    fwhm_ns: float
    dv_ltp_mV: float
    dv_ltd_mV: float
    drift_20us_uV: float
    vw_min_V: float
    vw_max_V: float
    vref_V: float
    ileak_nA: float


# Synapse Interactive.0, coupled LIF FWHM_1, baseline STDP Interactive.0,
# and the measured rails and I_5 from the Stage A bias report.
SPECTRE = {
    "TT": Corner(170.0, 14.76, 11.52, 93.28, -78.18, 72.30, 364.1, 1.164, 1.354, .6643, 5.053),
    "SS": Corner(167.2, 15.37, 10.88, 88.46, -36.24, 40.77, 303.8, .8852, 1.063, .6474, 4.920),
    "FF": Corner(165.5, 14.47, 11.44, 106.6, -118.4, 101.9, 417.3, 1.460, 1.664, .6589, 5.048),
    "SF": Corner(160.6, 13.69, 11.73, 101.1, -97.84, 88.56, 347.7, 1.236, 1.420, .7130, 5.392),
    "FS": Corner(180.4, 16.13, 11.19, 85.26, -59.03, 56.30, 378.7, 1.092, 1.288, .6183, 4.730),
}
CAL = SPECTRE["TT"]
VRESET = .10
VREF, ILEAK = CAL.vref_V, CAL.ileak_nA
VW_MIN, VW_MAX = CAL.vw_min_V, CAL.vw_max_V
CW_FF = 384.
STDP_US=5.
TAU_US=2.
POST3_WIDTH=5
POST_WIDTH_TICKS=5
REFRACT_TICKS=7         # Quantized FWHM plus the model's two-tick reset margin.
WIN_CYCLES=1024
IMAX = (CAL.strong_nA,) * 3
MINI_IMAX = IMAX
INHIBIT = (.12,.10,.60)
L4_LEAK=5.
L4_VREF=.70
SHUNT_TICKS=5
N_BURSTS=16
RATE=False
ETA_OUT=.8
OUT_BASE=.55
MARGIN=2
HOME=.10
HID_TARGET=.09
PROTO=True
ACT_TARGET=4.0
ACT_HOME=0.
TEACH_MODE="V03 actual-firing selective rival LTD; V02 warm start"
HOME_PASSES=4
TEACH_SEED=122
SPLIT_SEED=926031
MINI_PERIOD=16
THRESH=.30
PATCHES=np.array([[12*(3*(p//4)+i)+3*(p%4)+j
                   for i in range(3) for j in range(3)] for p in range(16)])
SEED=20261212

def data(seed):
    digits=load_digits()
    X=zoom(digits.images/16.,(1,1.5,1.5),order=1)
    assert X.shape[1:]==(12,12)
    X=X.reshape(-1,144).astype(np.float32)
    if not RATE: X=(X>=THRESH).astype(np.float32)
    y=digits.target
    tr,te=train_test_split(np.arange(len(y)),test_size=.20,random_state=SPLIT_SEED,stratify=y)
    tr,va=train_test_split(tr,test_size=.125,random_state=SPLIT_SEED,stratify=y[tr])
    return X,y,tr,va,te

def encode(x,groups,pulse,stagger):
    """Repeated scan, deterministic optional grayscale pulse-density.
    Mini keeps the full 16-slot period so timing is comparable."""
    slot=max(pulse,stagger); period=(16 if len(groups)==16 else MINI_PERIOD)*slot
    length=N_BURSTS*period
    z=np.zeros((len(x),length,x.shape[1]),bool)
    for b in range(N_BURSTS):
        for g,inds in enumerate(groups):
            a=x[:,inds]
            if RATE:
                # Each input emits round(N_BURSTS*intensity) spikes, distributed.
                n=np.rint(a*N_BURSTS).astype(int)
                active=((b+1)*n//N_BURSTS)>(b*n//N_BURSTS)
            else: active=a>0
            z[:,b*period+g*slot,inds]=active
    assert int(z.sum(axis=2).max())<=9
    return z

def connection(groups,h2,h3):
    n=sum(map(len,groups)); h1=2*len(groups)
    c1=np.zeros((n,h1),bool)
    for p,idx in enumerate(groups): c1[idx,2*p:2*p+2]=True
    return [c1,np.ones((h1,h2),bool),np.ones((h2,h3),bool)]

def init_weights(rng,masks):
    means=(.48,.31,.24) if masks[0].shape[0]==144 else (.48,.75,.65)
    return [np.where(m,np.clip(rng.normal(mu,.11,m.shape),.05,.90),0.).astype(np.float32)
            for m,mu in zip(masks,means)]

@njit(cache=True)
def integrate(drive,layer,inhibit,threshold,refract,leak,shunt_ticks):
    B,T,N=drive.shape
    out=np.zeros((B,T,N),np.bool_)
    for b in range(B):
        v=np.full(N,VRESET,np.float32)
        ref=np.zeros(N,np.int32)
        cur=np.zeros(N,np.float32)
        fire=np.zeros(N,np.bool_)
        inh_left=0
        for t in range(T):
            for j in range(N):
                cur[j]+=drive[b,t,j]
                if ref[j]>0:
                    v[j]=VRESET; ref[j]-=1; fire[j]=False
                else:
                    v[j]=max(0.,v[j]+DT_US*(max(cur[j],0.)-leak)/CMEM)
                    # One shared OR bus, asserted one tick after any L4 POST.
                    # Shunt active non-refractory cells; own POST/reset exempts sender.
                    if layer==2 and inh_left>0:
                        v[j]=max(0.,v[j]-inhibit/shunt_ticks)
                    fire[j]=v[j]>=threshold[j]
            if layer==0:
                for a in range(0,N,2):
                    if fire[a] and fire[a+1]:
                        if v[a]>=v[a+1]:fire[a+1]=False
                        else:fire[a]=False
                    if fire[a]: v[a+1]=max(0.,v[a+1]-inhibit)
                    if fire[a+1]: v[a]=max(0.,v[a]-inhibit)
            elif layer==1:
                # soft global WTA: only simultaneous candidates compete;
                # surviving winner inhibits each other neuron.
                winner=-1
                for j in range(N):
                    if fire[j] and (winner<0 or v[j]>v[winner]):winner=j
                if winner>=0:
                    for j in range(N):
                        if j!=winner:
                            fire[j]=False;v[j]=max(0.,v[j]-inhibit)
            if layer==2:
                if inh_left>0:inh_left-=1
                if fire.any():inh_left=shunt_ticks
            for j in range(N):
                if fire[j]:
                    out[b,t,j]=True;v[j]=VRESET;ref[j]=refract-1
    return out

def synapse_current(w, strong_nA, mask=None):
    """Affine interpolation in normalized efficacy between the measured endpoints."""
    weak_nA = CAL.weak_nA * strong_nA / CAL.strong_nA
    current = weak_nA + (strong_nA - weak_nA) * w
    return current if mask is None else np.where(mask, current, 0.)


def lif(pre,w,width,layer,window=WIN_CYCLES,threshold=None,mask=None):
    B,tin,_=pre.shape; n=w.shape[1]; T=min(window,tin+width+2)
    imax = MINI_IMAX[layer] if (layer==0 and w.shape[0]==18 or layer==1 and w.shape[0]==4 or layer==2 and w.shape[0]==4) else IMAX[layer]
    if layer == 0 and mask is None:
        mask = w != 0
    q=pre[:,:min(tin,T)].astype(np.float32) @ synapse_current(w,imax,mask)
    drive=np.zeros((B,T,n),np.float32)
    k=min(q.shape[1],T-1);drive[:,1:1+k]+=q[:,:k]
    k=min(q.shape[1],max(0,T-1-width));drive[:,1+width:1+width+k]-=q[:,:k]
    if threshold is None:threshold=np.full(n,L4_VREF if layer==2 else VREF,np.float32)
    return integrate(drive,layer,INHIBIT[layer],np.asarray(threshold,np.float32),REFRACT_TICKS,L4_LEAK if layer==2 else ILEAK,SHUNT_TICKS)

def pad(z,T):
    x=np.zeros((len(z),T,z.shape[-1]),np.float32)
    x[:,:z.shape[1]]=z
    return x

@njit(cache=True)
def trace(z):
    B,T,N=z.shape; a=np.float32(math.exp(-DT_US/TAU_US)); cutoff=int(round(STDP_US/DT_US))
    y=np.zeros_like(z); tail=np.float32(a**(cutoff+1))
    for b in range(B):
        for t in range(1,T):
            for j in range(N):
                val=a*(y[b,t-1,j]+z[b,t-1,j])
                if t>cutoff:val-=tail*z[b,t-cutoff-1,j]
                y[b,t,j]=max(0.,val)
    return y

def pair_terms(pre,post):
    T=max(pre.shape[1],post.shape[1])
    a,b=pad(pre,T),pad(post,T)
    x=trace(a).reshape(-1,a.shape[2]); y=trace(b).reshape(-1,b.shape[2])
    plus=x.T@b.reshape(-1,b.shape[2]); minus=a.reshape(-1,a.shape[2]).T@y
    return plus/len(pre),minus/len(pre)

def forward(x,groups,weights,pulse,stagger):
    z=encode(x,groups,pulse,stagger)
    mask=connection(groups,weights[1].shape[1],weights[2].shape[1])[0]
    a=lif(z,weights[0],pulse,0,mask=mask)
    b=lif(a,weights[1],POST_WIDTH_TICKS,1)
    c=lif(b,weights[2],POST3_WIDTH,2)
    return z,a,b,c

def soft_step(w,m,plus,minus,eta):
    # Factors 2 and 4 localize the measured gains at mid-range after the soft bounds.
    ltp, ltd = stdp_gains()
    return np.where(m,np.clip(w+2*eta*(ltp*plus*(1-w)-ltd*minus*w),0,1),0).astype(np.float32)


def stdp_gains():
    scale = (384. / CW_FF) / (1000 * (VW_MAX - VW_MIN))
    return -CAL.dv_ltp_mV * scale, CAL.dv_ltd_mV * scale


def replay_step(w, plus, minus, eta=None):
    ltp, ltd = stdp_gains()
    if eta is None:
        eta = ETA_OUT
    return np.clip(w + 4 * eta * (ltp * plus - ltd * minus) * w * (1 - w), .005, .995).astype(np.float32)

def replay_eligibility(pre,period):
    """Causal and anti-causal traces sampled at teacher events per burst.
    Training replay uses the recorded L3 PRE spike train. LTP teacher POST
    follows the last event by 2 ticks; LTD teacher POST precedes first by
    one tick. The latter is enabled only for actual false firing rivals.
    This is event-level training scheduling, not gradient/backprop.
    """
    a=pad(pre,pre.shape[1]+2)
    past=trace(a); future=trace(a[:,::-1].copy())[:,::-1]
    P=np.zeros((len(pre),pre.shape[2]),np.float64);D=np.zeros_like(P)
    for i in range(len(pre)):
        for start in range(0,pre.shape[1],period):
            ev=np.flatnonzero(pre[i,start:start+period].any(1))
            if len(ev):
                P[i]+=past[i,start+ev[-1]+2]
                D[i]+=future[i,max(0,start+ev[0]-1)]
    return (P/N_BURSTS).astype(np.float32),(D/N_BURSTS).astype(np.float32)

def teacher_gates(count,labels,margin=MARGIN):
    truth=count[np.arange(len(count)),labels]
    others=count.copy();others[np.arange(len(count)),labels]=-1
    err=truth<others.max(1)+margin
    neg=(others>0)&(others==others.max(1,keepdims=True))&err[:,None]
    # Each actual highest-scoring rival receives equal share of LTD budget.
    # A silent class can never have a negative gate.
    return err,neg

def supervised(pre,y,w2,period,epochs,batch,quiet):
    P,D=replay_eligibility(pre,period)
    Y=np.eye(w2.shape[1],dtype=np.float32)[y]
    rng=np.random.default_rng(TEACH_SEED)
    for ep in range(epochs):
        errors=wrong_events=0
        for ii in np.array_split(rng.permutation(len(pre)),max(1,len(pre)//batch)):
            c=lif(pre[ii],w2,POST3_WIDTH,2).sum(1)
            err,neg=teacher_gates(c,y[ii])
            errors+=int(err.sum());wrong_events+=int(neg.sum())
            neg=neg/np.maximum(neg.sum(1,keepdims=True),1)
            pp=P[ii].T@(Y[ii]*err[:,None])/len(ii)
            mm=D[ii].T@neg/len(ii)
            # Symmetric soft-bound factor; both signs vanish at rails.
            w2=replay_step(w2,pp,mm)
        if not quiet:print("Teacher epoch",ep+1,"LTP gates",errors,"wrong rival gates",wrong_events,flush=True)
    return w2

def collect_hidden(X,idx,groups,w,pulse,stagger,batch,level):
    result=[]
    mask=connection(groups,w[1].shape[1],w[2].shape[1])[0]
    for start in range(0,len(idx),batch):
        z=encode(X[idx[start:start+batch]],groups,pulse,stagger)
        for l in range(level):
            z=lif(z,w[l],pulse if l==0 else POST_WIDTH_TICKS,l,mask=mask if l==0 else None)
        result.append(z)
    return np.concatenate(result)

def train(X,y,idx,groups,masks,rng,pulse,stagger,epochs,batch,scale=True,quiet=False):
    global POST3_WIDTH,INHIBIT
    w=init_weights(rng,masks)
    # Pretrain hidden STDP with 100ns L3 output; then trim L3 timer
    # and homeostatically balance activity using TRAIN data only.
    final_width,final_inh=POST3_WIDTH,INHIBIT
    POST3_WIDTH=5; INHIBIT=(final_inh[0],.07,final_inh[2])
    # Stronger initial variation prevents identical competing features.
    for layer in range(2):
        h2=(layer==1)
        target=(.61,HID_TARGET)[layer] if len(groups)==16 else (.72,.68)[layer]
        # Random heterogeneous but bounded starting weights; same topology.
        w[layer]=np.where(masks[layer],np.clip(rng.beta(1.7,1.7,masks[layer].shape)*target*2,.06,.94),0.).astype(np.float32)
        pre_cache=collect_hidden(X,idx,groups,w,pulse,stagger,batch,layer)
        if layer==1 and PROTO:
            # Unlabelled diverse initial presets, derived from L2 spike counts.
            # This is offline initialization, not a trained software classifier.
            f=pre_cache.sum(1).astype(np.float32)
            f=(f-f.mean(0))/(f.std(0)+1.)
            f/=np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-6)
            sel=[int(rng.integers(len(f)))]
            dist=1-f@f[sel[0]]
            for _ in range(1,w[layer].shape[1]):
                k=int(dist.argmax());sel.append(k);dist=np.minimum(dist,1-f@f[k])
            for j,k in enumerate(sel):
                importance=np.maximum(f[k],0.)+.015
                importance/=importance.mean()
                w[layer][:,j]=np.clip(target*importance,.025,.90)
        ema=np.full(w[layer].shape[1],.1,np.float32)
        for ep in range(epochs[layer]):
            order=rng.permutation(len(idx)); active=0
            for start in range(0,len(order),batch):
                ids=order[start:start+batch];z=pre_cache[ids]
                # Training-time threshold balance, capped +/- 35 mV;
                # reset to fixed VREF for every frozen/inference layer.
                if scale:
                    if layer==0: diff=ema-ema.reshape(-1,2).mean(1).repeat(2)
                    else: diff=ema-ema.mean()
                    th=VREF+np.clip(.14*diff,-.035,.035)
                else:th=None
                post=lif(z,w[layer],pulse if layer==0 else POST_WIDTH_TICKS,layer,threshold=th,mask=masks[layer])
                cnt=post.sum(1);active+=int(cnt.sum())
                ema=.9*ema+.1*(cnt.mean(0)/N_BURSTS)
                # Winner-selective plasticity. Each competing neuron can fire
                # but only the frame winner(s) receive an STDP update.
                learnpost=post.copy()
                if layer==0:
                    cc=cnt.reshape(len(ids),-1,2)
                    winners=cc.argmax(2)
                    gate=np.arange(2)[None,None,:]==winners[:,:,None]
                    learnpost &= gate.reshape(len(ids),1,-1)
                else:
                    # First-spike competition plus activity-balancing within training.
                    first=np.where(post.any(1),post.argmax(1),post.shape[1]+1)
                    scores=cnt.astype(float)-.002*first-.4*ema[None,:]
                    win=scores.argmax(1)
                    learnpost &= (np.arange(post.shape[2])[None,:]==win[:,None])[:,None,:]
                pp,mm=pair_terms(z,learnpost)
                w[layer]=soft_step(w[layer],masks[layer],pp/N_BURSTS,mm/N_BURSTS,(.018,.012)[layer])
                if scale:
                    # Weak bounded column budget correction; no direct clip to rails
                    mean=(w[layer]*masks[layer]).sum(0)/masks[layer].sum(0)
                    if layer==1 and ACT_HOME>0:
                        delta=ACT_HOME*(ACT_TARGET/N_BURSTS-ema)
                        w[layer]=np.where(masks[layer],np.clip(w[layer]+delta*w[layer]*(1-w[layer]),.005,.995),0).astype(np.float32)
                    else:
                        delta=HOME*(target-mean)
                        w[layer]=np.where(masks[layer],w[layer]+np.where(delta>=0,delta*(1-w[layer]),delta*w[layer]),0).astype(np.float32)
            if not quiet: print("Train layer",layer+1,"epoch",ep+1,"events",active,flush=True)
        del pre_cache
    POST3_WIDTH=final_width;INHIBIT=final_inh
    l2=collect_hidden(X,idx,groups,w,pulse,stagger,batch,1)
    if scale:
        for n in range(HOME_PASSES):
            z=lif(l2,w[1],POST_WIDTH_TICKS,1);rate=z.sum(1).mean(0)
            gain=np.clip((ACT_TARGET/(rate+.1))**.35,.75,1.4)
            w[1]=np.clip(w[1]*gain,.005,.95).astype(np.float32)
            if not quiet: print("L3 homeostasis pass",n+1,"mean spikes",round(float(rate.mean()),2),flush=True)
    pre_cache=lif(l2,w[1],POST_WIDTH_TICKS,1)
    w[2]=np.full_like(w[2],OUT_BASE)
    period=(16 if len(groups)==16 else MINI_PERIOD)*max(pulse,stagger)
    w[2]=supervised(pre_cache,y[idx],w[2],period,epochs[2],batch,quiet)
    return w

def finetune_v03(X,y,tr,base,pulse,stagger,epochs,batch,scale=True, validation=None, sweep_log=None):
    """Reproduce the validation-selected V03 checkpoint (no test access).
    Frozen L1; four train-only L3 homeostatic passes; local replay STDP L4.
    Analog preset/weight programming is assumed for the offline calibration.
    """
    global INHIBIT,L4_VREF,SHUNT_TICKS,L4_LEAK
    # The output training configuration was frozen before the separate
    # validation-only inference bias/threshold/shunt sweep.
    final_cfg=INHIBIT,L4_VREF,SHUNT_TICKS,L4_LEAK
    INHIBIT=(*INHIBIT[:2],.18)
    L4_VREF=VREF; SHUNT_TICKS=3; L4_LEAK=ILEAK
    w=[a.copy() for a in base]
    l2=collect_hidden(X,tr,PATCHES,w,pulse,stagger,32,1)
    if scale:
        for _ in range(HOME_PASSES):
            rate=lif(l2,w[1],POST_WIDTH_TICKS,1).sum(1).mean(0)
            w[1]=np.clip(w[1]*np.clip((ACT_TARGET/(rate+.1))**.35,.75,1.4),.005,.95).astype(np.float32)
    z=lif(l2,w[1],POST_WIDTH_TICKS,1)
    P,D=replay_eligibility(z,16*max(pulse,stagger))
    labels=y[tr]; Y=np.eye(10,dtype=np.float32)[labels]
    ww=np.clip(base[2]*.7+OUT_BASE*.3,.005,.995).astype(np.float32)
    initial = ww
    best = None
    best_key = (-1, -1)
    if validation is not None:
        # Existing eligibility already includes exponential decay. Scale the
        # replay gain to the measured effective step without a second decay.
        zv = collect_hidden(X,validation,PATCHES,w,pulse,stagger,32,2)
    gains = (.15, .25, .35) if validation is not None else (ETA_OUT,)
    for gain in gains:
        rng=np.random.default_rng(TEACH_SEED)
        ww = initial.copy()
        for ep in range(epochs):
            for ii in np.array_split(rng.permutation(len(z)),max(1,len(z)//batch)):
                cnt=lif(z[ii],ww,POST_WIDTH_TICKS,2).sum(1)
                truth=cnt[np.arange(len(ii)),labels[ii]]
                wrong=cnt.copy();wrong[np.arange(len(ii)),labels[ii]]=-1
                err=truth<wrong.max(1)+2
                neg=(wrong>0)&(((wrong>=np.maximum(truth[:,None]-1,1))&err[:,None]) | (wrong>3))
                ng=neg/np.maximum(neg.sum(1,keepdims=True),1)
                pp=P[ii].T@(Y[ii]*err[:,None])/len(ii)
                mm=D[ii].T@ng/len(ii)
                ww=replay_step(ww,pp,mm,gain)
            if validation is None:
                if ep%5==4 or ep==epochs-1:
                    print("V03 train-only teacher epoch",ep+1,flush=True)
                continue

            INHIBIT,L4_VREF,SHUNT_TICKS,L4_LEAK=final_cfg
            accuracy, tie, valid = validation_scores(zv,y[validation],ww,batch)
            row = dict(eta_out=gain, epoch=ep+1, accuracy=accuracy,
                       tie=tie, valid=valid, near_rail=near_rail_count(ww))
            sweep_log["epochs"].append(row)
            key = accuracy, -tie
            if key > best_key:
                best_key, best = key, ww.copy()
                sweep_log["selected"] = row
            INHIBIT=(*final_cfg[0][:2],.18)
            L4_VREF=VREF; SHUNT_TICKS=3; L4_LEAK=ILEAK
        if validation is not None:
            print("Validation sweep completed for ETA_OUT", gain, flush=True)

    INHIBIT,L4_VREF,SHUNT_TICKS,L4_LEAK=final_cfg
    w[2]=ww if best is None else best
    if best is not None:
        sweep_log["threshold_sensitivity"] = {}
        try:
            for offset in (-.02, 0., .02):
                L4_VREF = final_cfg[1] + offset
                sweep_log["threshold_sensitivity"][f"{L4_VREF:.3f} V"] = validation_scores(
                    zv,y[validation],best,batch)
        finally:
            L4_VREF = final_cfg[1]
    return w

def near_rail_count(weights):
    return int(np.count_nonzero((weights <= .05) | (weights >= .95)))


def validation_scores(pre, labels, weights, batch):
    counts = np.concatenate([
        np.minimum(lif(pre[i:i+batch],weights,POST3_WIDTH,2).sum(1),255)
        for i in range(0,len(pre),batch)
    ])
    valid = counts.max(1) > 0
    pred = np.where(valid,counts.argmax(1),-1)
    tie = valid & ((counts == counts.max(1,keepdims=True)).sum(1) > 1)
    return float((pred == labels).mean()), float(tie.mean()), float(valid.mean())


def evaluate(X,y,idx,groups,w,pulse,stagger,batch):
    cc=[]; layer_activity=[]
    for k in range(0,len(idx),batch):
        ids=idx[k:k+batch]; _,a,b,c=forward(X[ids],groups,w,pulse,stagger)
        cc.append(np.minimum(c.sum(1),255))
        layer_activity.append([a.sum(),b.sum(),c.sum()])
    counts=np.concatenate(cc)
    valid=counts.max(1)>0
    pred=np.where(valid,counts.argmax(1),-1)
    tie=valid & ((counts==counts.max(1,keepdims=True)).sum(1)>1)
    wrong_max=np.where(np.arange(counts.shape[1])[None,:]==y[idx,None],-1,counts).max(1)
    return dict(clear_separated_count=int(((counts[np.arange(len(idx)),y[idx]]>=5)&(counts[np.arange(len(idx)),y[idx]]<=15)&(wrong_max<=3)).sum()), unique_correct_count=int(((pred==y[idx])&~tie).sum()), true_margin_ge2_count=int(((counts[np.arange(len(idx)),y[idx]]-wrong_max)>=2).sum()), winner_5_to_15=float(((counts.max(1)>=5)&(counts.max(1)<=15)).mean()), target_5_to_15_wrong_le3=float(((counts[np.arange(len(idx)),y[idx]]>=5)&(counts[np.arange(len(idx)),y[idx]]<=15)&(wrong_max<=3)).mean()), accuracy=float(np.mean(pred==y[idx])),valid=float(valid.mean()),
                tie=float(tie.mean()),pred=pred,counts=counts,
                events=np.sum(layer_activity,axis=0).tolist(), winner_mean=float(counts.max(1).mean()), true_mean=float(counts[np.arange(len(idx)),y[idx]].mean()), wrong_max_mean=float(np.where(np.arange(counts.shape[1])[None,:]==y[idx,None],-1,counts).max(1).mean()))

def vw(w): return VW_MAX-(VW_MAX-VW_MIN)*w


def retention_weights(weights, masks, delta_v_uV):
    delta = delta_v_uV * 1e-6 / (VW_MAX - VW_MIN)
    return [np.where(m, np.clip(w - delta, 0, 1), 0.).astype(np.float32) for w,m in zip(weights,masks)]
def save_weights(path,w,masks):
    stats=[]
    for j,(wi,mi) in enumerate(zip(w,masks),1):
        vi=vw(wi[mi])
        with (path/f"vw_layer{j}.csv").open("w",newline="") as f:
            writer=csv.writer(f); writer.writerow(["pre_index","post_index","VW_V"])
            for a,b in zip(*np.where(mi)): writer.writerow([a,b,round(float(vw(wi[a,b])),7)])
        stats.append(dict(layer=j,count=len(vi),min=float(vi.min()),max=float(vi.max()),
                          mean=float(vi.mean()),std=float(vi.std()),p10=float(np.quantile(vi,.1)),
                          p50=float(np.quantile(vi,.5)),p90=float(np.quantile(vi,.9)),
                          clipped=int(((wi[mi]<=0)|(wi[mi]>=1)).sum()),near_bound=int(((wi[mi]<=.010001)|(wi[mi]>=.989999)).sum())))
    return stats

def mini_export(path,X,y,tr,rng,pulse,stagger,batch,scale):
    """Choose diagnostic patches using training examples ONLY; construct a
    separate diagnostic W_INIT preset. Select two images on train set,
    preferably correctly classified and representative of class.
    """
    # For the default dataset/seed, patches 11 and 15 were selected on
    # TRAIN ONLY by comparing both classes' unique-win rates across
    # candidate pairs. This is a deliberately chosen diagnostic pair.
    global INHIBIT,POST3_WIDTH
    old_inh,old_width=INHIBIT,POST3_WIDTH
    INHIBIT=(.12,.07,0.);POST3_WIDTH=5
    patches=np.array([11,15])
    orig=PATCHES[patches].reshape(-1)
    Z=X[:,orig]; members=tr[np.isin(y[tr],[0,1])]
    groups=np.arange(18).reshape(2,9); masks=connection(groups,4,2)
    # Fixed smoke-test presets, selected to route the two patches to
    # different outputs. Not a learned mini-classifier or generalization test.
    w0=np.zeros((18,4),np.float32)
    w0[:9,0]=.93;w0[:9,1]=.60;w0[9:,2]=.93;w0[9:,3]=.60
    w1=np.full((4,4),.01,np.float32);w1[:2,:2]=.92;w1[2:,2:]=.92
    w2=np.full((4,2),.01,np.float32);w2[:2,0]=.92;w2[2:,1]=.92
    weights=[w0,w1,w2]
    ev=evaluate(Z,y,members,groups,weights,pulse,stagger,batch)
    sd=path/"spectre_18_4_4_2"; sd.mkdir(exist_ok=True)
    save_weights(sd,weights,masks)
    cases=[]; selected=[]
    def row_events(z):
        return [dict(channel=int(ch),time_ns=int(t)*20) for t,ch in zip(*np.where(z[0]))]
    for label in [0,1]:
        candidates=np.flatnonzero(y[members]==label)
        predgood=candidates[(ev["pred"][candidates]==label) & (ev["counts"][candidates,0]!=ev["counts"][candidates,1])]
        strict=predgood[(ev["counts"][predgood,label]>=5)&(ev["counts"][predgood,label]<=15)&(ev["counts"][predgood,1-label]==0)]
        pool=strict if len(strict) else (predgood if len(predgood) else candidates)
        if not len(predgood): print("WARNING mini class",label,"has no unique correct training example",flush=True)
        # representative mask closest to class centroid on the two patches
        centroid=Z[members[candidates]].mean(0)
        which=pool[np.argmax(ev["counts"][pool,label]-ev["counts"][pool,1-label])]
        ix=int(members[which]); selected.append(ix); bits=Z[ix]; z,a,b,c=forward(Z[ix:ix+1],groups,weights,pulse,stagger)
        counts=np.minimum(c.sum(1)[0],255); valid=bool(counts.max()>0)
        # Rows in pre_pulses.csv contain inputs; no analog waveforms invented.
        events=row_events(z)
        with (sd/f"pre_{label}.csv").open("w",newline="") as f:
            wr=csv.writer(f);wr.writerow(["channel","original_pixel","start_ns","stop_ns","level_V"])
            for e in events: wr.writerow([e["channel"],int(orig[e["channel"]]),1000+e["time_ns"],1000+e["time_ns"]+pulse*20,1.8])
        # Explicit 18-channel PWL points, inactive channels remain at zero.
        with (sd/f"pwl_{label}.csv").open("w",newline="") as f:
            wr=csv.writer(f);wr.writerow(["channel","time_ns","voltage_V"])
            for ch in range(18):
                wr.writerow([ch,0,0])
                match=[e for e in events if e["channel"]==ch]
                for e in match:
                    t=1000+e["time_ns"]
                    for t1,v1 in [(t,0),(t+2,1.8),(t+pulse*20-2,1.8),(t+pulse*20,0)]:
                        wr.writerow([ch,t1,v1])
                wr.writerow([ch,21000,0])
        cases.append(dict(label=label,dataset_index=ix,mask18_hex=f"{sum(int(bit>0)<<i for i,bit in enumerate(bits)):05x}",
                          mask18=(bits>0).astype(int).tolist(),pixel_intensity=bits.tolist(),teacher_mask_hex=f"{1<<label:03x}",
                          expected_behavioral_counts=counts.astype(int).tolist(),
                          expected_behavioral_winner=int(counts.argmax()) if valid else -1,
                          behavioral_valid=valid,behavioral_tie=bool(valid and (counts==counts.max()).sum()>1),pre_events=events,
                          hidden1_events=row_events(a),hidden2_events=row_events(b),output_events=row_events(c)))
    fig,axes=plt.subplots(2,3,figsize=(7.8,5),layout="constrained")
    from matplotlib.patches import Rectangle
    for row,ix in enumerate(selected):
        axes[row,0].imshow(X[ix].reshape(12,12),cmap="gray_r",vmin=0,vmax=1)
        axes[row,0].set_title(f"Digit {y[ix]} · dataset #{ix}")
        for pn,c in zip(patches,["#e4572e","#2584bd"]):
            axes[row,0].add_patch(Rectangle((3*(pn%4)-.5,3*(pn//4)-.5),3,3,fill=False,ec=c,lw=2))
        for col,pn in enumerate(patches,1):
            axes[row,col].imshow(X[ix,PATCHES[pn]].reshape(3,3),cmap="gray_r",vmin=0,vmax=1)
            axes[row,col].set_title(f"Patch {pn}")
        for ax in axes[row]: ax.set_xticks([]);ax.set_yticks([])
    fig.savefig(sd/"selected_pair.png",dpi=160);plt.close(fig)
    (sd/"cases.json").write_text(json.dumps(dict(status=EST,CW_fF=CW_FF,patches_original=patches.tolist(),pixel_map=orig.tolist(),
        topology=[18,4,4,2],counts=[36,16,8],pre_csv_offset_ns=1000,pulse_width_ns=pulse*20,slot_ns=max(pulse,stagger)*20,N_BURSTS=N_BURSTS,burst_period_ns=MINI_PERIOD*max(pulse,stagger)*20,teacher_mode="only during training; inference teacher disabled",
        mini_train_accuracy=ev["accuracy"],preset_type="diagnostic hand preset; NOT trained STDP mini-classifier",mini_IMAX_nA=MINI_IMAX,mini_inhibition_V=INHIBIT,l4_leak_nA=L4_LEAK,l4_vref_V=L4_VREF,l4_shunt_ticks=SHUNT_TICKS,mini_l3_post_width_ns=POST3_WIDTH*20,cases=cases),indent=2,ensure_ascii=False))
    (sd/"README.txt").write_text("Offline estimated VW presets and PRE PWL events for Spectre. CSV weights are sparse pre/post indices; set initial VW from CSV, use VDD-scaled PRE pulses. Diagnostic hand preset (not learned). Use two local groups in each repeated scan, disable teaching at inference. CSV has 1 us setup offset and 2ns edges (PWL); JSON event times relative to frame start; adjust level to PVT VDD. Mini currents use separate assumed gains due to lower fan-in. Expected behavioral counts in cases.json are Python outputs, not Spectre. Test actual current mapping, delay, LIF and STDP before claiming equivalence.\n")
    INHIBIT,POST3_WIDTH=old_inh,old_width
    return patches.tolist(),cases,ev["accuracy"]

def selfcheck():
    assert abs(CAL.strong_nA / CAL.weak_nA - CAL.ratio_sw) < .015
    np.testing.assert_allclose(synapse_current(np.array([0.,1.]),CAL.strong_nA),
                               [CAL.weak_nA,CAL.strong_nA])
    np.testing.assert_allclose(synapse_current(np.array([0.,1.]),CAL.strong_nA,[False,True]),
                               [0.,CAL.strong_nA])
    np.testing.assert_allclose(vw(np.array([0.,1.])),[VW_MAX,VW_MIN])
    assert min(stdp_gains()) > 0 and POST_WIDTH_TICKS in (4,5,6)
    # One event before/after the exact STDP window, same-time is excluded.
    p=np.zeros((1,253,1),bool); p[0,0,0]=True
    q=np.zeros_like(p);q[0,250,0]=True
    a,b=pair_terms(p,q); assert a.item()>0 and abs(b.item())<1e-6
    q[:]=False;q[0,251,0]=True
    a,b=pair_terms(p,q); assert abs(a.item())<1e-6 and abs(b.item())<1e-6
    a,b=pair_terms(q,p); assert abs(a.item())<1e-6 and abs(b.item())<1e-6
    q[:]=False;q[0,250,0]=True
    a,b=pair_terms(q,p); assert abs(a.item())<1e-6 and b.item()>0
    a,b=pair_terms(p,p); assert abs(a.item())<1e-6 and abs(b.item())<1e-6
    err,neg=teacher_gates(np.array([[6,0,3],[0,2,1],[0,0,0]]),np.array([0,0,1]))
    assert err.tolist()==[False,True,True]
    assert neg.tolist()==[[False,False,False],[False,True,False],[False,False,False]]
    z=encode(np.ones((1,144),np.float32),PATCHES,3,3)
    assert z.sum()==144*N_BURSTS and z.shape[1]==48*N_BURSTS
    print("Self-check: calibration endpoints, STDP cutoff, teacher gates and PRE burst count PASS",flush=True)

def main():
    global IMAX,MINI_IMAX,CW_FF,N_BURSTS,RATE,ETA_OUT,OUT_BASE,INHIBIT,HOME,HID_TARGET,PROTO,ACT_TARGET,ACT_HOME,POST3_WIDTH,L4_LEAK,L4_VREF,SHUNT_TICKS
    global CAL,VW_MIN,VW_MAX,VREF,ILEAK,POST_WIDTH_TICKS,REFRACT_TICKS
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",default="snn_results");p.add_argument("--seed",type=int,default=SEED)
    p.add_argument("--corner",type=str.upper,choices=SPECTRE,default="TT")
    p.add_argument("--epochs",type=int,nargs=3,default=[2,2,30])
    p.add_argument("--batch",type=int,default=16)
    p.add_argument("--bursts",type=int,choices=[12,16],default=16)
    p.add_argument("--rate",action="store_true")
    p.add_argument("--eta-out",type=float,default=ETA_OUT)
    p.add_argument("--out-base",type=float,default=OUT_BASE)
    p.add_argument("--inhibit",nargs=2,type=float,default=list(INHIBIT[:2]))
    p.add_argument("--home",type=float,default=HOME)
    p.add_argument("--hidden-target",type=float,default=HID_TARGET)
    p.add_argument("--no-proto",action="store_true")
    p.add_argument("--act-target",type=float,default=ACT_TARGET)
    p.add_argument("--act-home",type=float,default=ACT_HOME)
    p.add_argument("--post3",type=int,choices=[4,5,6],help="optional L3 pulse width override, in ticks")
    p.add_argument("--l4-inh",type=float,default=INHIBIT[2])
    p.add_argument("--l4-leak",type=float,help="optional L4 leakage override, in nA")
    p.add_argument("--l4-vref",type=float,default=L4_VREF)
    p.add_argument("--shunt-ticks",type=int,default=SHUNT_TICKS)
    p.add_argument("--pulse",type=int,choices=[1,2,3],default=3)
    p.add_argument("--stagger",type=int,choices=[1,2,3],default=3)
    p.add_argument("--pure-stdp",action="store_true",help="disable optional offline synaptic-budget normalization")
    p.add_argument("--skip-mini",action="store_true",default=True,help="V03 does not validate the legacy mini preset")
    p.add_argument("--warm-start",type=Path,default=Path(__file__).resolve().parent/"v02_warm_start.npz")
    p.add_argument("--imax",nargs=3,type=float,help="optional strong-current override, in nA by layer")
    p.add_argument("--mini-imax",nargs=3,type=float,help="optional mini strong-current override, in nA by layer")
    p.add_argument("--cw",type=float,choices=[100.,150.,300.,384.],default=384.,help="CW fF, 384 for silicon baseline")
    p.add_argument("--validation-only",action="store_true")
    p.add_argument("--load-weights",type=Path,default=None,help="reuse frozen validation-selected weights")
    p.add_argument("--anti-saturation",action="store_true",help="select replay gain and epoch on validation")
    args=p.parse_args()
    if args.anti_saturation and (args.load_weights is not None or args.epochs[2] > 30):
        p.error("--anti-saturation requires training for at most 30 epochs")
    CAL=SPECTRE[args.corner]
    IMAX=tuple(args.imax) if args.imax else (CAL.strong_nA,)*3
    MINI_IMAX=tuple(args.mini_imax) if args.mini_imax else (CAL.strong_nA,)*3
    if args.batch<=0 or min(args.epochs)<=0 or min(IMAX+MINI_IMAX)<=0: p.error("batch, epochs, currents must be positive")
    VW_MIN,VW_MAX=CAL.vw_min_V,CAL.vw_max_V
    VREF,ILEAK=CAL.vref_V,CAL.ileak_nA
    POST_WIDTH_TICKS=round(CAL.fwhm_ns/(DT_US*1000))
    REFRACT_TICKS=POST_WIDTH_TICKS+2
    CW_FF=args.cw
    N_BURSTS=args.bursts; RATE=args.rate; ETA_OUT=args.eta_out; OUT_BASE=args.out_base; INHIBIT=tuple(args.inhibit)+(args.l4_inh,);HOME=args.home; HID_TARGET=args.hidden_target; PROTO=not args.no_proto; ACT_TARGET=args.act_target; ACT_HOME=args.act_home; POST3_WIDTH=args.post3 or POST_WIDTH_TICKS; L4_LEAK=ILEAK if args.l4_leak is None else args.l4_leak; L4_VREF=args.l4_vref; SHUNT_TICKS=args.shunt_ticks
    if SHUNT_TICKS<1: p.error("shunt ticks >= 1")
    selfcheck()
    path=Path(args.out);path.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(args.seed)
    X,y,tr,va,te=data(args.seed)
    print(EST,flush=True)
    print("sklearn digits 8x8 -> bilinear 12x12; RATE=",RATE,"threshold",THRESH,
          "train/val/test",len(tr),len(va),len(te),flush=True)
    print("Corner",args.corner,"slot ns",max(args.pulse,args.stagger)*20,"CW fF",CW_FF,
          "strong / weak nA",CAL.strong_nA,CAL.weak_nA,flush=True)
    masks=connection(PATCHES,16,10)
    assert [int(m.sum()) for m in masks]==[288,512,160]
    if args.load_weights is None:
        if not args.warm_start.exists(): p.error("V02 checkpoint required: use --warm-start or --load-weights")
        with np.load(args.warm_start) as f: base=[f[f"w{i}"] for i in range(3)]
        sweep = {"epochs": []} if args.anti_saturation else None
        weights=finetune_v03(X,y,tr,base,args.pulse,args.stagger,args.epochs[2],
                             args.batch,not args.pure_stdp,
                             validation=va if args.anti_saturation else None,
                             sweep_log=sweep)
        if sweep is not None:
            (path/"validation_sweep.json").write_text(json.dumps(sweep,indent=2)+"\n")
            ETA_OUT = sweep["selected"]["eta_out"]
            args.epochs[2] = sweep["selected"]["epoch"]
    else:
        with np.load(args.load_weights) as f: weights=[f[f"w{i}"] for i in range(3)]
    assert all(wi.shape==mi.shape and np.all(wi[~mi]==0) and np.all((wi[mi]>=0)&(wi[mi]<=1)) for wi,mi in zip(weights,masks))
    np.savez(path/"frozen_weights.npz",w0=weights[0],w1=weights[1],w2=weights[2])
    np.savez(path/"split_indices.npz",train=tr,val=va,test=te)
    val=evaluate(X,y,va,PATCHES,weights,args.pulse,args.stagger,args.batch)
    print("Validation accuracy: %.2f%%; valid %.2f%%; tie %.2f%%"%(val["accuracy"]*100,val["valid"]*100,val["tie"]*100),flush=True)
    if args.validation_only:
        np.savez(path/"validation_weights.npz",w0=weights[0],w1=weights[1],w2=weights[2]); (path/"validation.json").write_text(json.dumps({k:v for k,v in val.items() if k not in ("pred","counts")},indent=2)); return
    test=evaluate(X,y,te,PATCHES,weights,args.pulse,args.stagger,args.batch)
    retention={}
    if args.corner == "FF":
        for direction in (-1,1):
            delta=direction*CAL.drift_20us_uV
            moved=retention_weights(weights,masks,delta)
            drifted=evaluate(X,y,te,PATCHES,moved,args.pulse,args.stagger,args.batch)
            retention[f"{delta:+g} uV"]={k:drifted[k] for k in ("accuracy","valid","tie","unique_correct_count")}
    # Separate invalid class. A no-spike classification is an error.
    cm=confusion_matrix(y[te],np.where(test["pred"]<0,10,test["pred"]),labels=list(range(11)))[:10,:]
    assert int(cm.sum())==len(te)
    print("Validation accuracy: %.2f%%"%(val["accuracy"]*100))
    print("Test accuracy: %.2f%%; valid %.2f%%; tie %.2f%%"%(test["accuracy"]*100,test["valid"]*100,test["tie"]*100))
    print("Confusion rows=true (0..9), cols=prediction (0..9, INVALID)\n",cm)
    with (path/"confusion_matrix.csv").open("w",newline="") as f:
        wr=csv.writer(f);wr.writerow(["true"]+list(range(10))+["INVALID"])
        for j,r in enumerate(cm):wr.writerow([j]+r.tolist())
    assert all(np.all((wi[mi]>=0)&(wi[mi]<=1)) for wi,mi in zip(weights,masks))
    stats=save_weights(path,weights,masks)
    print("Weight distributions:",json.dumps(stats,indent=2))
    with (path/"test_predictions.csv").open("w",newline="") as f:
        wr=csv.writer(f);wr.writerow(["dataset_index","label","predicted","valid"]+[f"cnt{i}" for i in range(10)])
        for k,i in enumerate(te):wr.writerow([int(i),int(y[i]),int(test["pred"][k]),int(test["pred"][k]>=0)]+test["counts"][k].tolist())
    fig,ax=plt.subplots(1,2,figsize=(13,5),layout="constrained")
    im=ax[0].imshow(cm,cmap="Blues");ax[0].set_xticks(range(11),list(range(10))+["INV"]);ax[0].set_yticks(range(10))
    ax[0].set(xlabel="Predicted (count argmax)",ylabel="True",title=f"Test confusion · {100*test['accuracy']:.1f}%")
    for i in range(10):
        for j in range(11):ax[0].text(j,i,int(cm[i,j]),ha="center",va="center",fontsize=7,color="white" if cm[i,j]>cm.max()*.55 else "black")
    fig.colorbar(im,ax=ax[0],fraction=.046)
    for j,(w,m) in enumerate(zip(weights,masks),1):
        ax[1].hist(vw(w[m]),bins=np.linspace(VW_MIN,VW_MAX,23),alpha=.45,label=f"L{j}→L{j+1} ({m.sum()})")
    ax[1].set(xlabel="VW (V)",ylabel="Crosspoints",title="Learned weight voltage distribution");ax[1].legend()
    fig.savefig(path/"behavioral_results.png",dpi=160);plt.close(fig)
    mini=None
    if not args.skip_mini:
        patches,cases,acc=mini_export(path,X,y,tr,np.random.default_rng(args.seed+1),args.pulse,args.stagger,args.batch,not args.pure_stdp)
        mini=dict(patches=patches,mini_train_accuracy=acc,cases=[{k:c[k] for k in ["label","dataset_index","expected_behavioral_counts","expected_behavioral_winner"]} for c in cases])
        print("Reduced network:",mini,flush=True)
    def brief(d):return {k:v for k,v in d.items() if k not in ("pred","counts")}
    (path/"metrics.json").write_text(json.dumps(dict(status=EST,dataset="sklearn load_digits 8x8 resized to 12x12; not MNIST",exploratory_test="New stratified V0.2 split reused in V0.3, test evaluation after validation selection only; the same test split was already evaluated in V0.2, so it is not a new blind external test.",
        seed=args.seed,split_seed=SPLIT_SEED,bursts=N_BURSTS,rate_encoding=RATE,eta_out=ETA_OUT,out_base=OUT_BASE,home=HOME,hid_target=HID_TARGET,warm_start="V02 frozen STDP weights; L1 frozen, L3 train-only calibration, L4 replay fine-tune",prototype_init=PROTO,activity_target=ACT_TARGET,activity_home=ACT_HOME,home_passes=HOME_PASSES,teacher_seed=TEACH_SEED,teacher_mode=TEACH_MODE,frame_scan_us=N_BURSTS*16*max(args.pulse,args.stagger)*DT_US,split={"train":len(tr),"validation":len(va),"test":len(te)},epochs=args.epochs,v03_new_training_epochs={"L1_L2":0,"L2_L3_homeostasis":HOME_PASSES,"L3_L4":args.epochs[2]},
        pulse_cycles=args.pulse,stagger_cycles=args.stagger,slot_cycles=max(args.pulse,args.stagger),
        corner=args.corner,spectre_calibration=CAL._asdict(),silicon_MW_isodum_WL="220n/380n",
        retention_20us_test_sensitivity=retention,
        parameters=dict(CMEM_fF=CMEM,CW_fF=CW_FF,VREF_V=VREF,VRESET_V=VRESET,ILEAK_nA=ILEAK,dt_ns=20,
                        VW_MIN=VW_MIN,VW_MAX=VW_MAX,STDP_window_us=STDP_US,tau_us=TAU_US,
                        synapse_IMAX_nA=IMAX,mini_IMAX_nA=MINI_IMAX,training_output_config=dict(Imax_nA=IMAX[2],vref_V=VREF,shunt_drop_V=.18,shunt_ticks=3,leak_nA=ILEAK),post_width_ns=POST_WIDTH_TICKS*20,l3_post_width_ns=POST3_WIDTH*20,inhibition_V=INHIBIT,l4_leak_nA=L4_LEAK,l4_vref_V=L4_VREF,l4_shunt_ticks=SHUNT_TICKS,
                        min_rise_separation_ns=REFRACT_TICKS*20,l3_min_rise_separation_ns=(POST3_WIDTH+2)*20,optional_synaptic_scaling=not args.pure_stdp),validation=brief(val),test=brief(test),weights=stats,mini=mini),indent=2,ensure_ascii=False))
    print("Saved",path.resolve(),flush=True)
if __name__=="__main__":main()
