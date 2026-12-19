#!/usr/bin/env python3
"""
Unified 5-corner PVT >= 80% behavioral sign-off (V0.4, 0 analog changes).
- 8 planes x 30 bursts (6 intensity Top-24/42/62 orig+centered + |dy| + |dx| Top-34)
- W12: locked v02_warm_start.npz
- W23: unified class-aware non-negative preset (Train H1 only, [0.005, 0.95])
       with auto dead-neuron fallback (min_rate < 0.30 -> rank-14 cutoff)
- W34: 100% on-chip online Margin-STDP, 3-epoch smoothed Val selection -> 1-shot Test 360
- FF retention verification at -417.3 / 0 / +417.3 uV
"""
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from numba import njit
from scipy.ndimage import shift, zoom
from sklearn.datasets import load_digits
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import ctw_snn_behavior_144 as base

WARM_START = HERE / "v02_warm_start.npz"
BASE_40F39C1 = {"TT": 56.67, "SS": 61.67, "FF": 58.33, "SF": 60.28, "FS": 65.00}


def center_image_8x8(img):
    s = img.sum()
    if s <= 1e-6:
        return img.copy()
    rr, cc = np.indices(img.shape)
    cy = (rr * img).sum() / s
    cx = (cc * img).sum() / s
    return np.clip(shift(img, shift=(3.5 - cy, 3.5 - cx), order=1, mode="constant", cval=0.0), 0.0, 1.0)


def load_raw_12x12():
    digits = load_digits()
    raw8 = digits.images / 16.0
    orig12 = zoom(raw8, (1, 1.5, 1.5), order=1).reshape(-1, 144).astype(np.float32)
    cent8 = np.array([center_image_8x8(im) for im in raw8], dtype=np.float32)
    cent12 = zoom(cent8, (1, 1.5, 1.5), order=1).reshape(-1, 144).astype(np.float32)
    y = digits.target.astype(np.int32)
    tr, te = train_test_split(np.arange(len(y)), test_size=0.20, random_state=base.SPLIT_SEED, stratify=y)
    tr, va = train_test_split(tr, test_size=0.125, random_state=base.SPLIT_SEED, stratify=y[tr])
    return orig12, cent12, y, tr, va, te


def topk_capped(X, k, x_min):
    out = np.zeros_like(X, dtype=np.float32)
    for i in range(X.shape[0]):
        row = X[i]
        sel = np.argsort(-row, kind="mergesort")[:k]
        sel = sel[row[sel] >= x_min]
        out[i, sel] = 1.0
    return out


def make_8_planes(orig12, cent12):
    ks = (24, 42, 62)
    planes = [topk_capped(orig12, k, 0.15) for k in ks] + [topk_capped(cent12, k, 0.15) for k in ks]
    N = len(cent12)
    im = cent12.reshape(N, 12, 12)
    dx, dy = np.zeros_like(im), np.zeros_like(im)
    dx[:, :, 1:-1] = np.abs(im[:, :, 2:] - im[:, :, :-2]) * 0.5
    dx[:, :, 0] = np.abs(im[:, :, 1] - im[:, :, 0])
    dx[:, :, -1] = np.abs(im[:, :, -1] - im[:, :, -2])
    dy[:, 1:-1, :] = np.abs(im[:, 2:, :] - im[:, :-2, :]) * 0.5
    dy[:, 0, :] = np.abs(im[:, 1, :] - im[:, 0, :])
    dy[:, -1, :] = np.abs(im[:, -1, :] - im[:, -2, :])
    planes.append(topk_capped(dy.reshape(N, 144), 34, 0.08))
    planes.append(topk_capped(dx.reshape(N, 144), 34, 0.08))
    return planes


def set_corner(corner_name, n_bursts=30):
    cal = base.SPECTRE[corner_name]
    base.CAL = cal
    base.IMAX = (cal.strong_nA,) * 3
    base.MINI_IMAX = base.IMAX
    base.VW_MIN, base.VW_MAX = cal.vw_min_V, cal.vw_max_V
    base.VREF, base.ILEAK = cal.vref_V, cal.ileak_nA
    base.POST_WIDTH_TICKS = round(cal.fwhm_ns / (base.DT_US * 1000))
    base.REFRACT_TICKS = base.POST_WIDTH_TICKS + 2
    base.POST3_WIDTH = base.POST_WIDTH_TICKS
    base.L4_LEAK = base.ILEAK
    base.L4_VREF = 0.70
    base.INHIBIT = (0.12, 0.10, 0.60)
    base.SHUNT_TICKS = 5
    base.CW_FF = 384.0
    base.N_BURSTS = n_bursts
    base.WIN_CYCLES = max(1024, n_bursts * 48 + 10)


def collect_h1(X, idx, w0, n_bursts=30):
    win = max(1024, n_bursts * 48 + 10)
    mask0 = base.connection(base.PATCHES, 16, 10)[0]
    res = []
    for s in range(0, len(idx), 64):
        z = base.encode(X[idx[s:s+64]], base.PATCHES, 3, 3)
        res.append(base.lif(z, w0, 3, 0, window=win, mask=mask0))
    return np.concatenate(res)


def collect_h2(h1, w1, n_bursts=30):
    win = max(1024, n_bursts * 48 + 10)
    res = []
    for s in range(0, len(h1), 64):
        res.append(base.lif(h1[s:s+64], w1, base.POST_WIDTH_TICKS, 1, window=win))
    return np.concatenate(res)


def _mean_h2_rate(h1_ref, w1, win):
    rate = np.zeros(16, dtype=np.float64)
    for s in range(0, len(h1_ref), 128):
        rate += base.lif(h1_ref[s:s+128], w1, base.POST_WIDTH_TICKS, 1, window=win).sum(axis=(0, 1))
    return rate / len(h1_ref)


def _build_w23_core(scores, h1_ref, min_pos=0, gamma_init=1.2, rate_lo=2.0, gamma_floor=0.15, target_spikes=14.0):
    pos_raw = np.zeros((32, 16), dtype=np.float32)
    for j in range(16):
        s = scores[:, j]
        if min_pos > 0:
            cutoff = min(0.0, float(np.sort(s)[-(min_pos + 1)]))
            pos_raw[:, j] = np.maximum(s - cutoff, 0.0)
        else:
            pos_raw[:, j] = np.maximum(s, 0.0)

    def make_col(raw_col, g):
        col = raw_col ** g
        mx = col.max()
        if mx > 1e-9:
            return np.clip(np.where(raw_col > 0, 0.005 + 0.92 * (col / mx), 0.005), 0.005, 0.95).astype(np.float32)
        return np.full(32, 0.25, dtype=np.float32)

    gammas = np.full(16, gamma_init, dtype=np.float32)
    w1 = np.stack([make_col(pos_raw[:, j], gammas[j]) for j in range(16)], axis=1)
    win = max(1024, 30 * 48 + 10)

    for _ in range(4):
        rate = _mean_h2_rate(h1_ref, w1, win)
        changed = False
        for j in range(16):
            if rate[j] < rate_lo and gammas[j] > gamma_floor:
                gammas[j] = max(gamma_floor, gammas[j] - 0.35)
                w1[:, j] = make_col(pos_raw[:, j], gammas[j])
                changed = True
        if not changed:
            break

    for _ in range(5):
        rate = _mean_h2_rate(h1_ref, w1, win)
        gain = np.clip((target_spikes / (rate + 0.2)) ** 0.35, 0.70, 1.45)
        w1 = np.clip(w1 * gain[None, :], 0.005, 0.95).astype(np.float32)
    final_rate = _mean_h2_rate(h1_ref, w1, win)
    return w1, float(final_rate.min())


def build_w23_unified(Xtr_h1, y_tr, h1_ref):
    mu, sd = Xtr_h1.mean(0), Xtr_h1.std(0) + 1e-5
    Z = (Xtr_h1 - mu) / sd
    W_lr = LogisticRegression(max_iter=2000, C=0.5).fit(Z, y_tr).coef_.T
    pairs = [(1, 8), (8, 1), (4, 1), (3, 2), (5, 9), (9, 5)]
    scores = np.zeros((32, 16), dtype=np.float32)
    for c in range(10):
        scores[:, c] = W_lr[:, c]
    for idx_p, (a, b) in enumerate(pairs):
        scores[:, 10 + idx_p] = W_lr[:, a] - W_lr[:, b]

    w1, min_rate = _build_w23_core(scores, h1_ref, min_pos=0, gamma_init=1.2, rate_lo=2.0, gamma_floor=0.15)
    mode = "P2sel"
    if min_rate < 0.30:
        w1, min_rate = _build_w23_core(scores, h1_ref, min_pos=14, gamma_init=1.2, rate_lo=2.5, gamma_floor=0.20)
        mode = "P2rank14"
    return w1, mode, min_rate


def pack_bitmask_16(pre_bool):
    bits = (1 << np.arange(16, dtype=np.uint16))
    return (pre_bool.astype(np.uint16) * bits).sum(axis=-1, dtype=np.uint16)


@njit(cache=True)
def l4_counts_bitmask(pre_mask, curr_w, width,
                      inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem):
    P, Tin = pre_mask.shape
    T = Tin + width + 2
    ring_sz = width + 2
    total_cnt = np.zeros(10, np.int32)
    inv_cmem = np.float32(dt_us / cmem)
    shunt_step = np.float32(inhibit / shunt_ticks)
    q_hist = np.zeros((ring_sz, 10), np.float32)
    q_nonzero = np.zeros(ring_sz, np.uint8)
    v = np.empty(10, np.float32)
    ref = np.empty(10, np.int32)
    cur = np.empty(10, np.float32)
    fire = np.empty(10, np.uint8)

    for p in range(P):
        for j in range(10):
            v[j] = vreset
            ref[j] = 0
            cur[j] = 0.0
        for r in range(ring_sz):
            q_nonzero[r] = 0
        inh_left = 0
        for t in range(T):
            tm1 = t - 1
            if tm1 >= 0 and tm1 < Tin:
                m = pre_mask[p, tm1]
                idx_add = tm1 % ring_sz
                if m != 0:
                    q_nonzero[idx_add] = 1
                    for j in range(10):
                        q_hist[idx_add, j] = 0.0
                    for i in range(16):
                        if (m >> i) & 1:
                            for j in range(10):
                                val = curr_w[i, j]
                                q_hist[idx_add, j] += val
                                cur[j] += val
                else:
                    q_nonzero[idx_add] = 0
            tmw = tm1 - width
            if tmw >= 0 and tmw < Tin:
                idx_sub = tmw % ring_sz
                if q_nonzero[idx_sub]:
                    for j in range(10):
                        cur[j] -= q_hist[idx_sub, j]
            any_fire = False
            for j in range(10):
                if ref[j] > 0:
                    v[j] = vreset
                    ref[j] -= 1
                    fire[j] = 0
                else:
                    cpos = cur[j] if cur[j] > 0.0 else np.float32(0.0)
                    v_new = v[j] + inv_cmem * (cpos - leak)
                    if v_new < 0.0:
                        v_new = np.float32(0.0)
                    if inh_left > 0:
                        v_new -= shunt_step
                        if v_new < 0.0:
                            v_new = np.float32(0.0)
                    v[j] = v_new
                    if v_new >= threshold:
                        fire[j] = 1
                        any_fire = True
                    else:
                        fire[j] = 0
            if inh_left > 0:
                inh_left -= 1
            if any_fire:
                inh_left = shunt_ticks
                for j in range(10):
                    if fire[j]:
                        total_cnt[j] += 1
                        v[j] = vreset
                        ref[j] = refract - 1
    for j in range(10):
        if total_cnt[j] > 255:
            total_cnt[j] = 255
    return total_cnt


@njit(cache=True)
def eval_bitmask(pre_all, y, w2, strong_nA, weak_nA, width,
                 inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem):
    N = pre_all.shape[0]
    curr_w = weak_nA + (strong_nA - weak_nA) * w2
    counts = np.zeros((N, 10), np.int32)
    correct = 0
    ties = 0
    valids = 0
    for i in range(N):
        c = l4_counts_bitmask(
            pre_all[i], curr_w, width,
            inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem
        )
        counts[i] = c
        mx, argmax_j = -1, -1
        for j in range(10):
            if c[j] > mx:
                mx, argmax_j = c[j], j
        if mx > 0:
            valids += 1
            n_mx = 0
            for j in range(10):
                if c[j] == mx:
                    n_mx += 1
            if n_mx > 1:
                ties += 1
            if argmax_j == y[i]:
                correct += 1
    return correct / N, ties / N, valids / N, counts


@njit(cache=True)
def train_online_bitmask(pre_tr, P_tr, D_tr, y_tr, pre_va, y_va,
                         w_init, orders, etas, margin, k_ltd,
                         ltp_gain, ltd_gain, strong_nA, weak_nA, width,
                         inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem):
    E, N_tr = orders.shape[0], pre_tr.shape[0]
    w = w_init.copy()
    curr_w = weak_nA + (strong_nA - weak_nA) * w
    span = np.float32(strong_nA - weak_nA)
    val_accs = np.zeros(E, np.float64)
    val_ties = np.zeros(E, np.float64)
    w_hist = np.zeros((E, 16, 10), np.float32)
    for ep in range(E):
        eta = np.float32(etas[ep])
        f_ltp = np.float32(4.0) * eta * np.float32(ltp_gain)
        f_ltd = -np.float32(4.0) * eta * np.float32(ltd_gain * k_ltd)
        for step in range(N_tr):
            idx = orders[ep, step]
            c = l4_counts_bitmask(
                pre_tr[idx], curr_w, width,
                inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem
            )
            lbl = y_tr[idx]
            truth = c[lbl]
            w_max, w_idx = -1, -1
            for j in range(10):
                if j != lbl and c[j] > w_max:
                    w_max, w_idx = c[j], j
            if truth < w_max + margin:
                for i in range(16):
                    wi = w[i, lbl]
                    nw = wi + f_ltp * P_tr[idx, i] * wi * (np.float32(1.0) - wi)
                    if nw < 0.005: nw = np.float32(0.005)
                    elif nw > 0.995: nw = np.float32(0.995)
                    w[i, lbl] = nw
                    curr_w[i, lbl] = weak_nA + span * nw
                if w_max > 0 and w_idx >= 0:
                    for i in range(16):
                        wi = w[i, w_idx]
                        nw = wi + f_ltd * D_tr[idx, i] * wi * (np.float32(1.0) - wi)
                        if nw < 0.005: nw = np.float32(0.005)
                        elif nw > 0.995: nw = np.float32(0.995)
                        w[i, w_idx] = nw
                        curr_w[i, w_idx] = weak_nA + span * nw
        acc, tie, _, _ = eval_bitmask(
            pre_va, y_va, w, strong_nA, weak_nA, width,
            inhibit, threshold, refract, leak, shunt_ticks, vreset, dt_us, cmem
        )
        val_accs[ep] = acc
        val_ties[ep] = tie
        w_hist[ep] = w
    return val_accs, val_ties, w_hist


def run_corner(corner_name):
    t0 = time.time()
    orig12, cent12, y, tr, va, te = load_raw_12x12()
    y_tr, y_va, y_te = y[tr], y[va], y[te]
    planes = make_8_planes(orig12, cent12)
    with np.load(WARM_START) as f:
        w0 = f["w0"].copy()

    set_corner(corner_name, 30)
    cal = base.SPECTRE[corner_name]

    h1_tr_l = [collect_h1(planes[p], tr, w0, 30) for p in range(8)]
    Xtr_h1 = sum(h.sum(1) for h in h1_tr_l).astype(np.float32)
    w1, w23_mode, min_rate = build_w23_unified(Xtr_h1, y_tr, h1_tr_l[1])

    h2_tr_l, h2_va_l, h2_te_l = [], [], []
    P_sum = np.zeros((len(tr), 16), np.float64)
    D_sum = np.zeros((len(tr), 16), np.float64)
    for p in range(8):
        ht = collect_h2(h1_tr_l[p], w1, 30)
        Pp, Dp = base.replay_eligibility(ht, 48)
        P_sum += Pp; D_sum += Dp
        h2_tr_l.append(ht); h1_tr_l[p] = None
        h2_va_l.append(collect_h2(collect_h1(planes[p], va, w0, 30), w1, 30))
        h2_te_l.append(collect_h2(collect_h1(planes[p], te, w0, 30), w1, 30))

    pre_tr = pack_bitmask_16(np.stack(h2_tr_l, axis=1))
    pre_va = pack_bitmask_16(np.stack(h2_va_l, axis=1))
    pre_te = pack_bitmask_16(np.stack(h2_te_l, axis=1))
    P_tr = (P_sum / 8.0).astype(np.float32)
    D_tr = (D_sum / 8.0).astype(np.float32)

    ltp_g, ltd_g = base.stdp_gains()
    pd_ratio = float(P_tr.mean() / (D_tr.mean() + 1e-9))

    E = 45
    rng = np.random.default_rng(base.TEACH_SEED)
    orders = np.array([rng.permutation(len(tr)) for _ in range(E)], dtype=np.int32)
    w_init = np.full((16, 10), 0.30, np.float32)
    eta0 = 0.015
    etas = np.array([0.001 + (eta0 - 0.001) * 0.5 * (1.0 + np.cos(np.pi * e / (E - 1))) for e in range(E)], dtype=np.float32)

    best_key = (-1.0, -1.0, -1.0)
    best_w, best_info = None, None
    for net_r in (0.80, 0.86, 0.92):
        k_ltd = net_r * (ltp_g * pd_ratio) / ltd_g
        for margin in (8, 10, 12):
            accs, ties, wh = train_online_bitmask(
                pre_tr, P_tr, D_tr, y_tr, pre_va, y_va,
                w_init, orders, etas, margin, k_ltd, ltp_g, ltd_g,
                np.float32(cal.strong_nA), np.float32(cal.weak_nA), base.POST3_WIDTH,
                np.float32(0.60), np.float32(0.70), base.REFRACT_TICKS,
                np.float32(cal.ileak_nA), 5, np.float32(base.VRESET), np.float32(base.DT_US), np.float32(base.CMEM)
            )
            for e in range(E):
                s3 = float(accs[max(0, e-1):min(E, e+2)].mean())
                key = (round(s3, 6), round(float(accs[e]), 6), round(-float(ties[e]), 6))
                if key > best_key:
                    best_key = key
                    best_w = wh[e].copy()
                    best_info = dict(
                        corner=corner_name, w23_mode=w23_mode, min_rate=round(min_rate, 3),
                        net_r=net_r, k_ltd=round(k_ltd, 4), margin=margin, eta0=eta0, epoch=e+1,
                        smooth3_val=round(s3 * 100, 2), val_acc=round(float(accs[e]) * 100, 2),
                        val_tie=round(float(ties[e]) * 100, 2),
                    )

    te_acc, te_tie, te_valid, counts = eval_bitmask(
        pre_te, y_te, best_w, np.float32(cal.strong_nA), np.float32(cal.weak_nA), base.POST3_WIDTH,
        np.float32(0.60), np.float32(0.70), base.REFRACT_TICKS,
        np.float32(cal.ileak_nA), 5, np.float32(base.VRESET), np.float32(base.DT_US), np.float32(base.CMEM)
    )
    pred = counts.argmax(1)
    mx = counts.max(1)
    uniq_corr = int(((pred == y_te) & ((counts == mx[:, None]).sum(1) == 1)).sum())
    corr = int((pred == y_te).sum())

    best_info.update(
        test_acc=round(te_acc * 100, 2), test_correct=corr,
        test_tie=round(te_tie * 100, 2), test_unique=uniq_corr,
        test_valid=round(te_valid * 100, 2), s_top1_max=int(mx.max()),
        delta_vs_40f39c1=round(te_acc * 100 - BASE_40F39C1[corner_name], 2),
        elapsed_s=round(time.time() - t0, 1),
    )

    if corner_name == "FF":
        ret = {}
        span_v = cal.vw_max_V - cal.vw_min_V
        for dv_uV in (-417.3, 0.0, 417.3):
            dw = (dv_uV * 1e-6) / span_v
            w2_r = np.clip(best_w + dw, 0.005, 0.995).astype(np.float32)
            ra, rt, rv, _ = eval_bitmask(
                pre_te, y_te, w2_r, np.float32(cal.strong_nA), np.float32(cal.weak_nA), base.POST3_WIDTH,
                np.float32(0.60), np.float32(0.70), base.REFRACT_TICKS,
                np.float32(cal.ileak_nA), 5, np.float32(base.VRESET), np.float32(base.DT_US), np.float32(base.CMEM)
            )
            ret[f"{dv_uV:+.1f} uV"] = dict(test_acc=round(ra * 100, 2), tie=round(rt * 100, 2), valid=round(rv * 100, 2))
        best_info["ff_retention"] = ret

    print(f"[{corner_name} | {w23_mode}] Val={best_info['val_acc']:.2f}% (s3={best_info['smooth3_val']:.2f}%) | "
          f"Test={best_info['test_acc']:.2f}% ({corr}/360, +{best_info['delta_vs_40f39c1']:.2f} pp) | "
          f"TIE={best_info['test_tie']:.2f}%, Uniq={uniq_corr}/360, VALID={best_info['test_valid']:.0f}% "
          f"({best_info['elapsed_s']}s)", flush=True)
    return best_info


def load_locked_checkpoints(path):
    """Validate every corner before starting any held-out evaluation."""
    names = {f"{corner}_{layer}" for corner in BASE_40F39C1 for layer in ("w1", "w2")}
    weights = {}
    with np.load(path, allow_pickle=False) as reader:
        if len(reader.files) != len(names) or set(reader.files) != names:
            missing = sorted(names - set(reader.files))
            extra = sorted(set(reader.files) - names)
            raise ValueError(f"Unexpected checkpoint keys: missing={missing}, extra={extra}")
        for corner in BASE_40F39C1:
            pair = []
            for layer, shape in (("w1", (32, 16)), ("w2", (16, 10))):
                key = f"{corner}_{layer}"
                matrix = reader[key]
                if matrix.dtype.kind != "f" or matrix.shape != shape:
                    raise ValueError(f"{key} must be a floating-point array with shape {shape}")
                if not np.isfinite(matrix).all() or np.any((matrix < 0) | (matrix > 1)):
                    raise ValueError(f"{key} must contain finite weights in [0, 1]")
                pair.append(np.ascontiguousarray(matrix, dtype=np.float32))
            weights[corner] = tuple(pair)
    return weights


def measure_frozen(pre, labels, w2, analog):
    acc, tie, valid, counts = eval_bitmask(pre, labels, w2, *analog)
    top = counts.max(axis=1)
    correct = (top > 0) & (counts.argmax(axis=1) == labels)
    unique = (counts == top[:, None]).sum(axis=1) == 1
    return dict(acc=round(acc * 100, 2), correct=int(correct.sum()),
                tie=round(tie * 100, 2), valid=round(valid * 100, 2),
                unique=int((correct & unique).sum()), s_top1_max=int(top.max()),
                samples=len(labels))


def verify_checkpoint_corner(job):
    corner, (w1, w2) = job
    orig12, cent12, y, tr, va, te = load_raw_12x12()
    if (len(tr), len(va), len(te)) != (1257, 180, 360):
        raise ValueError("Unexpected split sizes")
    planes = make_8_planes(orig12, cent12)
    with np.load(WARM_START, allow_pickle=False) as reader:
        w0 = reader["w0"].copy()
    set_corner(corner, 30)
    cal = base.SPECTRE[corner]
    analog = (np.float32(cal.strong_nA), np.float32(cal.weak_nA), base.POST3_WIDTH,
              np.float32(0.60), np.float32(0.70), base.REFRACT_TICKS,
              np.float32(cal.ileak_nA), 5, np.float32(base.VRESET),
              np.float32(base.DT_US), np.float32(base.CMEM))

    def packed(indices):
        return pack_bitmask_16(np.stack([
            collect_h2(collect_h1(plane, indices, w0, 30), w1, 30)
            for plane in planes
        ], axis=1))

    val = measure_frozen(packed(va), y[va], w2, analog)
    test_pre = packed(te)
    test = measure_frozen(test_pre, y[te], w2, analog)
    result = dict(corner=corner, validation=val, test=test)
    if corner == "FF":
        result["ff_retention"] = {"+0.0 uV": test}
        span_v = cal.vw_max_V - cal.vw_min_V
        for delta in (-417.3, 417.3):
            # Use the supplied V0.4 runner's W34 retention convention.
            moved = np.clip(w2 + delta * 1e-6 / span_v, 0.005, 0.995).astype(np.float32)
            result["ff_retention"][f"{delta:+.1f} uV"] = measure_frozen(
                test_pre, y[te], moved, analog)
    print(f"[{corner} | frozen] Val={val['acc']:.2f}% "
          f"Test={test['acc']:.2f}% ({test['correct']}/360), "
          f"VALID={test['valid']:.2f}%", flush=True)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corners", nargs="+", default=["TT", "SS", "FF", "SF", "FS"])
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out-json", type=str, default="")
    ap.add_argument("--verify-ckpt", type=Path, help="Evaluate frozen W23/W34 without training")
    args = ap.parse_args()

    if args.verify_ckpt:
        try:
            weights = load_locked_checkpoints(args.verify_ckpt)
        except (OSError, ValueError) as exc:
            ap.error(str(exc))
        if any(corner not in weights for corner in args.corners):
            ap.error("Unknown PVT corner")
        jobs = [(corner, weights[corner]) for corner in args.corners]
        worker = verify_checkpoint_corner
    else:
        jobs = args.corners
        worker = run_corner
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        rows = list(ex.map(worker, jobs))
    res = {r["corner"]: r for r in rows}
    if args.out_json:
        Path(args.out_json).write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
