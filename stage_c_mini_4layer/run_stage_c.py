"""Stage C runner: 18->4->4->2 full-transistor Rev E SNN across 5 PVT corners."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from build_snn_18_4_4_2 import build_deck
from raw_parser import read_ngspice_raw
from rohm_models import PVT_CORNERS, RohmModelStore, run_ngspice_deck

RESULTS_DIR = pathlib.Path(__file__).resolve().parent / "results"


def count_spikes_and_fwhm(
    t: np.ndarray,
    sig: np.ndarray,
    vdd: float,
    t0: float,
    t1: float,
) -> tuple[int, list[float], list[float]]:
    """Count 50% VDD rising crossings and compute pulse FWHM in [t0, t1)."""
    thr = 0.5 * vdd
    mask = (t >= t0) & (t < t1)
    tt = t[mask]
    yy = sig[mask]
    if len(tt) < 3:
        return 0, [], []

    rises_idx = np.where((yy[:-1] < thr) & (yy[1:] >= thr))[0]
    falls_idx = np.where((yy[:-1] >= thr) & (yy[1:] < thr))[0]

    rise_times: list[float] = []
    for k in rises_idx:
        frac = (thr - yy[k]) / max(yy[k + 1] - yy[k], 1e-18)
        rise_times.append(float(tt[k] + frac * (tt[k + 1] - tt[k])))

    fall_times: list[float] = []
    for k in falls_idx:
        frac = (thr - yy[k]) / min(yy[k + 1] - yy[k], -1e-18)
        fall_times.append(float(tt[k] + frac * (tt[k + 1] - tt[k])))

    fwhms: list[float] = []
    f_ptr = 0
    for rt in rise_times:
        while f_ptr < len(fall_times) and fall_times[f_ptr] <= rt:
            f_ptr += 1
        if f_ptr < len(fall_times):
            fwhms.append(float((fall_times[f_ptr] - rt) * 1e9))  # ns
    return len(rise_times), rise_times, fwhms


def analyze_corner(
    corner: str,
    step_s: float = 4e-9,
    tmax_s: float = 8e-9,
    sched_kwargs: dict | None = None,
) -> dict:
    """Run ngspice-42 transient for one PVT corner and extract all Stage C metrics."""
    store = RohmModelStore()
    vdd, temp, n_sec, p_sec = PVT_CORNERS[corner]

    with tempfile.TemporaryDirectory(prefix=f"stagec_{corner}_") as tmpdir:
        raw_path = str(pathlib.Path(tmpdir) / f"{corner}.raw")
        deck, sched = build_deck(
            corner,
            store,
            raw_path=raw_path,
            step_s=step_s,
            tmax_s=tmax_s,
            sched_kwargs=sched_kwargs,
        )
        out_log, elapsed = run_ngspice_deck(deck, timeout_s=3600.0)
        raw = read_ngspice_raw(raw_path)

    t = raw["time"]
    t_startup_end = sched["t_startup_end"]
    t_learn_rise = sched["t_learn_rise"]
    t_learn_fall = sched["t_learn_fall"]
    t_stop = sched["t_stop"]
    infer_wins = sched["infer_windows"]

    # 1. Pha 0 startup check (false spikes during 0 -> 40.2 us before READY)
    startup_false_spikes = {}
    for prefix, cnt in [("h1", 4), ("h2", 4), ("out", 2)]:
        for j in range(cnt):
            n_spk, _, _ = count_spikes_and_fwhm(
                t, raw[f"v(spk_{prefix}_{j})"], vdd, 0.0, sched["t_ready_rise"]
            )
            if n_spk > 0:
                startup_false_spikes[f"{prefix}_{j}"] = n_spk

    # 2. Bias & ref-bank settle values at 39.8 us (just before RST_EXT release)
    # and max droop during active Phases 1 & 2 (t >= 40.5 us)
    idx_ref = int(np.searchsorted(t, 39.8e-6))
    active_mask = t >= 40.5e-6

    droop_nodes = {
        "VREF": "v(vref)",
        "PBIAS": "v(pbias)",
        "VWRITE_LO": "v(wlo_34)",
        "VWRITE_HI": "v(whi_34)",
        "VINIT": "v(vinit_34)",
        "VG0_PRE": "v(vg0_pre_l3)",
        "VG0_POST": "v(vg0_post_l4)",
    }
    # Also check all banks for worst-case VWRITE_LO/HI/VINIT/VG0 droop
    extra_bank_map = {
        "VWRITE_LO": ["v(wlo_12a)", "v(wlo_23)", "v(wlo_34)"],
        "VWRITE_HI": ["v(whi_12a)", "v(whi_23)", "v(whi_34)"],
        "VINIT": ["v(vinit_12a)", "v(vinit_23)", "v(vinit_34)"],
        "VG0_PRE": ["v(vg0_pre_l1_0)", "v(vg0_pre_l2)", "v(vg0_pre_l3)"],
        "VG0_POST": ["v(vg0_post_l2a)", "v(vg0_post_l3)", "v(vg0_post_l4)"],
    }

    rail_metrics = {}
    for label, key in droop_nodes.items():
        keys = extra_bank_map.get(label, [key])
        worst_droop_mV = 0.0
        worst_rise_mV = 0.0
        nom_val = float(raw[key][idx_ref])
        for k in keys:
            v_nom = float(raw[k][idx_ref])
            v_act = raw[k][active_mask]
            droop = float((v_nom - v_act.min()) * 1e3)
            rise = float((v_act.max() - v_nom) * 1e3)
            if droop > worst_droop_mV:
                worst_droop_mV = droop
                nom_val = v_nom
            if rise > worst_rise_mV:
                worst_rise_mV = rise
        rail_metrics[label] = {
            "settled_39p8us_V": round(nom_val, 6),
            "max_droop_mV": round(worst_droop_mV, 4),
            "max_overshoot_mV": round(worst_rise_mV, 4),
        }

    # 3. Spike counts per layer in Pha 1 (Training) and Pha 2 (Inference)
    def layer_counts(t0: float, t1: float) -> dict:
        res = {"H1": [], "H2": [], "OUT": [], "fwhm_all_ns": []}
        for j in range(4):
            n, _, fwhms = count_spikes_and_fwhm(t, raw[f"v(spk_h1_{j})"], vdd, t0, t1)
            res["H1"].append(n)
            res["fwhm_all_ns"].extend(fwhms)
        for j in range(4):
            n, _, fwhms = count_spikes_and_fwhm(t, raw[f"v(spk_h2_{j})"], vdd, t0, t1)
            res["H2"].append(n)
            res["fwhm_all_ns"].extend(fwhms)
        for j in range(2):
            n, _, fwhms = count_spikes_and_fwhm(t, raw[f"v(spk_out_{j})"], vdd, t0, t1)
            res["OUT"].append(n)
            res["fwhm_all_ns"].extend(fwhms)
        return res

    pha1_counts = layer_counts(t_learn_rise, t_learn_fall)
    pha2_per_sample = []
    for iw in infer_wins:
        c = layer_counts(iw["t_start"], iw["t_end"])
        out0, out1 = c["OUT"]
        pred = 0 if out0 > out1 else (1 if out1 > out0 else -1)
        pha2_per_sample.append(
            {
                "true_label": iw["label"],
                "t_start_us": round(iw["t_start"] * 1e6, 3),
                "t_end_us": round(iw["t_end"] * 1e6, 3),
                "H1_spikes": c["H1"],
                "H2_spikes": c["H2"],
                "OUT0_spikes": out0,
                "OUT1_spikes": out1,
                "predicted_label": pred,
                "correct": pred == iw["label"] and max(out0, out1) > 0,
                "fwhm_ns": c["fwhm_all_ns"],
            }
        )

    # 4. STDP VW evolution:
    # - Sample right after LEARN_EN=1 settles (t_learn_rise + 0.3 us) to right before LEARN_EN=0 (t_learn_fall - 0.1 us)
    #   so pure STDP dVW is separated from LEARNB switch charge-injection step.
    # - Sample inference retention from (t_learn_fall + 0.5 us) to t_stop.
    idx_before_learn = int(np.searchsorted(t, t_learn_rise + 0.3e-6))
    idx_after_learn = int(np.searchsorted(t, t_learn_fall - 0.1e-6))
    idx_infer_start = int(np.searchsorted(t, t_learn_fall + 0.5e-6))
    idx_end_infer = len(t) - 1

    vw_keys = [k for k in raw if k.startswith("v(vw_l")]
    vw_summary = {}
    dvw_ltp_all_mV = []
    dvw_ltd_all_mV = []
    infer_drift_mV = []

    for k in sorted(vw_keys):
        v0 = float(raw[k][idx_before_learn])
        v1 = float(raw[k][idx_after_learn])
        v_inf0 = float(raw[k][idx_infer_start])
        v2 = float(raw[k][idx_end_infer])
        d_learn = (v1 - v0) * 1e3
        d_infer = (v2 - v_inf0) * 1e3
        vw_summary[k[2:-1]] = {
            "vw_learn_start_V": round(v0, 6),
            "vw_learn_end_V": round(v1, 6),
            "vw_infer_start_V": round(v_inf0, 6),
            "vw_infer_end_V": round(v2, 6),
            "dvw_train_mV": round(d_learn, 4),
            "dvw_infer_drift_mV": round(d_infer, 4),
        }
        if d_learn < -0.5:
            dvw_ltp_all_mV.append(d_learn)
        elif d_learn > 0.5:
            dvw_ltd_all_mV.append(d_learn)
        infer_drift_mV.append(abs(d_infer))

    # L3->L4 specific VW matrix for clear inspection
    l34_matrix = {
        f"H2_{i}->OUT_{j}": vw_summary[f"vw_l34_{i}_{j}"]
        for i in range(4)
        for j in range(2)
    }
    l23_matrix = {
        f"H1_{i}->H2_{j}": vw_summary[f"vw_l23_{i}_{j}"]
        for i in range(4)
        for j in range(4)
    }

    # 5. VMEM undershoot minimum across all 10 LIFs during active phases (t >= 40.5 us)
    vmem_keys = [
        f"v(vmem_h1_{j})" for j in range(4)
    ] + [
        f"v(vmem_h2_{j})" for j in range(4)
    ] + [
        f"v(vmem_out_{j})" for j in range(2)
    ]
    vmem_min_mV = min(float(raw[k][active_mask].min() * 1e3) for k in vmem_keys)
    vmem_max_V = max(float(raw[k][active_mask].max()) for k in vmem_keys)

    # 5b. Diagnostics: VMEM peak/init per inference window + H2 spike times in Pha 1
    infer_diag = []
    for w in infer_wins:
        i0 = int(np.searchsorted(t, w["t_start"]))
        i1 = int(np.searchsorted(t, w["t_end"]))
        infer_diag.append(
            {
                "label": w["label"],
                "h2_vmem_init_V": [round(float(raw[f"v(vmem_h2_{j})"][i0]), 4) for j in range(4)],
                "h2_vmem_max_V": [round(float(raw[f"v(vmem_h2_{j})"][i0:i1].max()), 4) for j in range(4)],
                "out_vmem_max_V": [round(float(raw[f"v(vmem_out_{j})"][i0:i1].max()), 4) for j in range(2)],
            }
        )
    pha1_h2_times_us = [
        [round(float(ts * 1e6), 3) for ts in count_spikes_and_fwhm(t, raw[f"v(spk_h2_{j})"], vdd, t_learn_rise, t_learn_fall)[1]]
        for j in range(4)
    ]

    # 6. SPIKE_OUT FWHM across active phases
    all_fwhm = pha1_counts["fwhm_all_ns"] + [
        w for s in pha2_per_sample for w in s["fwhm_ns"]
    ]

    # 7. Supply current I_VDD = -i(VVDD) during active phases (t >= 40.5 us)
    # Note: in SPICE, i(VVDD) is current flowing INTO + terminal (so -i(VVDD) is current drawn from VDD).
    ivdd_active = -raw["i(vvdd)"][active_mask]
    t_act = t[active_mask]
    ivdd_peak_mA = float(ivdd_active.max() * 1e3)
    _trapz = getattr(np, "trapezoid", None) or np.trapz
    ivdd_avg_mA = float(_trapz(ivdd_active, t_act) / (t_act[-1] - t_act[0]) * 1e3)

    # Extrapolation to full chip (144->32->16->10: 58 LIF, 960 crosspoints, 250 traces, 30 ref_banks)
    # Mini has: 10 LIF, 60 crosspoints, 36 traces, 4 ref_banks, 1 bias18.
    # Static DC portion (~ref_banks, followers, traces) scales mostly with crosspoints/banks (~16x crosspoints, ~7.5x banks, ~5.8x LIF);
    # Dynamic peak depends on simultaneous switching LIF/synapse/trace (~5.8x LIF + ~8-16x crosspoints).
    # Report both linear crosspoint/neuron-weighted bounds transparently:
    scale_lif = 58.0 / 10.0
    scale_xp = 960.0 / 60.0
    ivdd_avg_extrap_lif_mA = ivdd_avg_mA * scale_lif
    ivdd_avg_extrap_xp_mA = ivdd_avg_mA * scale_xp
    ivdd_peak_extrap_lif_mA = ivdd_peak_mA * scale_lif
    ivdd_peak_extrap_xp_mA = ivdd_peak_mA * scale_xp

    has_klu = any("klu" in ln.lower() for ln in out_log.splitlines())

    result = {
        "corner": corner,
        "vdd_V": vdd,
        "temp_C": temp,
        "n_sec": n_sec,
        "p_sec": p_sec,
        "elapsed_s": round(elapsed, 2),
        "npoints": int(len(t)),
        "klu_active": has_klu,
        "t_stop_us": round(t_stop * 1e6, 3),
        "pha0_false_spikes": startup_false_spikes,
        "rail_droop": rail_metrics,
        "pha1_spikes": {
            "H1": pha1_counts["H1"],
            "H2": pha1_counts["H2"],
            "OUT": pha1_counts["OUT"],
            "total_H1": sum(pha1_counts["H1"]),
            "total_H2": sum(pha1_counts["H2"]),
            "total_OUT": sum(pha1_counts["OUT"]),
        },
        "stdp_metrics": {
            "max_LTP_dVW_mV": round(min(dvw_ltp_all_mV), 4) if dvw_ltp_all_mV else 0.0,
            "max_LTD_dVW_mV": round(max(dvw_ltd_all_mV), 4) if dvw_ltd_all_mV else 0.0,
            "max_infer_drift_mV": round(max(infer_drift_mV), 4) if infer_drift_mV else 0.0,
            "l34_weights": l34_matrix,
            "l23_weights": l23_matrix,
        },
        "pha2_inference": pha2_per_sample,
        "pha2_pass": all(s["correct"] for s in pha2_per_sample),
        "diag": {
            "pha1_h2_times_us": pha1_h2_times_us,
            "infer_vmem": infer_diag,
        },
        "vmem_undershoot_min_mV": round(vmem_min_mV, 4),
        "vmem_max_V": round(vmem_max_V, 4),
        "spike_fwhm_min_ns": round(min(all_fwhm), 3) if all_fwhm else None,
        "spike_fwhm_max_ns": round(max(all_fwhm), 3) if all_fwhm else None,
        "ivdd_mini_peak_mA": round(ivdd_peak_mA, 4),
        "ivdd_mini_avg_mA": round(ivdd_avg_mA, 4),
        "ivdd_fullchip_extrap_5p8x_LIF": {
            "peak_mA": round(ivdd_peak_extrap_lif_mA, 3),
            "avg_mA": round(ivdd_avg_extrap_lif_mA, 3),
        },
        "ivdd_fullchip_extrap_16x_XP": {
            "peak_mA": round(ivdd_peak_extrap_xp_mA, 3),
            "avg_mA": round(ivdd_avg_extrap_xp_mA, 3),
        },
        "vw_all": vw_summary,
    }
    return result


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--corners", nargs="+", default=["TT"])
    p.add_argument("--step-ns", type=float, default=3.5)
    p.add_argument("--tmax-ns", type=float, default=10.0)
    p.add_argument("--train-pairs", type=int, default=3)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    sched_kw = {"n_train_pairs": args.train_pairs}
    step_s = args.step_ns * 1e-9
    tmax_s = args.tmax_ns * 1e-9

    results: dict[str, dict] = {}
    if len(args.corners) == 1 or args.workers <= 1:
        for c in args.corners:
            print(f"[Stage C] Starting {c}...", flush=True)
            res = analyze_corner(c, step_s=step_s, tmax_s=tmax_s, sched_kwargs=sched_kw)
            results[c] = res
            (RESULTS_DIR / f"{c}_summary.json").write_text(
                json.dumps(res, indent=2), encoding="utf-8"
            )
            print(
                f"[Stage C] Done {c} in {res['elapsed_s']}s | "
                f"Pha0 false={res['pha0_false_spikes']} | "
                f"LTP={res['stdp_metrics']['max_LTP_dVW_mV']}mV LTD={res['stdp_metrics']['max_LTD_dVW_mV']}mV | "
                f"Pha2 PASS={res['pha2_pass']} | "
                f"Infer={[(s['true_label'], s['OUT0_spikes'], s['OUT1_spikes']) for s in res['pha2_inference']]}",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futs = {
                pool.submit(analyze_corner, c, step_s, tmax_s, sched_kw): c
                for c in args.corners
            }
            for fut in as_completed(futs):
                c = futs[fut]
                res = fut.result()
                results[c] = res
                (RESULTS_DIR / f"{c}_summary.json").write_text(
                    json.dumps(res, indent=2), encoding="utf-8"
                )
                print(
                    f"[Stage C] Done {c} in {res['elapsed_s']}s | "
                    f"Pha0 false={res['pha0_false_spikes']} | "
                    f"LTP={res['stdp_metrics']['max_LTP_dVW_mV']}mV LTD={res['stdp_metrics']['max_LTD_dVW_mV']}mV | "
                    f"Pha2 PASS={res['pha2_pass']} | "
                    f"Infer={[(s['true_label'], s['OUT0_spikes'], s['OUT1_spikes']) for s in res['pha2_inference']]}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
