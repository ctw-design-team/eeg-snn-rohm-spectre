"""18 -> 4 -> 4 -> 2 full-transistor Rev E SNN netlist & 3-phase testbench builder.

Uses all 11 real Rev E cells (no ideal biases):
  bias18_v02, lif18_v02, syn18_v02, syn18_current_budget,
  stdp18_v02, stdp18_ctrl, stdp18_trace, stdp18_trace_ref_pre,
  stdp18_trace_ref_post, stdp18_clip_guard, stdp18_ref_bank.

Auxiliary CMOS circuits (L4 teacher POST gate, H2 soft WTA & adaptation)
are built strictly from legal ROHM 0.18um N/P MOS and MIM capacitors.
"""

from __future__ import annotations

import json
import pathlib
from typing import Sequence

from rohm_models import PVT_CORNERS, REPO_ROOT, RohmModelStore, load_rev_e_subckts

CASES_JSON = REPO_ROOT / "behavioral" / "spectre_18_4_4_2" / "v02" / "cases.json"


def load_mini_masks() -> tuple[list[int], list[int]]:
    """Load the 18-bit class 0 and class 1 diagnostic masks from cases.json."""
    data = json.loads(CASES_JSON.read_text(encoding="utf-8"))
    by_label = {int(c["label"]): [int(b) for b in c["mask18"]] for c in data["cases"]}
    return by_label[0], by_label[1]


def _geom(w: float, stretch: float = 0.50) -> tuple[float, float]:
    width = max(0.44, w)
    return width * stretch, 2.0 * (width + stretch)


def _mos(
    name: str,
    d: str,
    g: str,
    s: str,
    b: str,
    model: str,
    w: float,
    l: float,
    m: int = 1,
) -> str:
    ad, pd = _geom(w)
    return (
        f"M{name} {d} {g} {s} {b} {model} "
        f"w={w:.6g}u l={l:.6g}u m={m} ad={ad:.6g}p as={ad:.6g}p pd={pd:.6g}u ps={pd:.6g}u"
    )


def build_aux_subckts() -> str:
    """Build 100% ROHM-MOS auxiliary subcircuits for L4 teacher gate & H2 competition."""
    lines: list[str] = [
        "* Auxiliary 100% ROHM-MOS circuits (no ideal sources)",
        "* CMOS 2-input INV/NAND/NOR building blocks use legal ROHM N/P bins.",
        "",
        "* L4 supervised POST gate:",
        "*   POST_TRACE = (SPIKE_OUT & TEACHER_MASK) | TEACH_PULSE",
        "*   When TEACHER_MASK=1 (target), natural spikes + causal TEACH_LTP drive trace.",
        "*   When TEACHER_MASK=0 (rival), false natural spikes are blocked; TEACH_LTD drives trace.",
        ".subckt l4_teacher_post_gate SPIKE_OUT TEACHER_MASK TEACH_PULSE POST_TRACE VDD GND",
        _mos("TP_inv_m", "t_maskb", "TEACHER_MASK", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_inv_m", "t_maskb", "TEACHER_MASK", "GND", "GND", "N", 0.44, 0.18),
        _mos("TP_inv_t", "t_pulseb", "TEACH_PULSE", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_inv_t", "t_pulseb", "TEACH_PULSE", "GND", "GND", "N", 0.44, 0.18),
        "* AND2 = NAND2(SPIKE_OUT, TEACHER_MASK) + INV",
        _mos("TP_nand1", "t_andb", "SPIKE_OUT", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TP_nand2", "t_andb", "TEACHER_MASK", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_nand1", "t_andb", "SPIKE_OUT", "t_ands", "GND", "N", 0.66, 0.18),
        _mos("TN_nand2", "t_ands", "TEACHER_MASK", "GND", "GND", "N", 0.66, 0.18),
        _mos("TP_and", "t_and", "t_andb", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_and", "t_and", "t_andb", "GND", "GND", "N", 0.44, 0.18),
        "* OR2 = NOR2(t_and, TEACH_PULSE) + INV",
        _mos("TP_nor1", "t_nors", "t_and", "VDD", "VDD", "P", 0.88, 0.18),
        _mos("TP_nor2", "t_norb", "TEACH_PULSE", "t_nors", "VDD", "P", 0.88, 0.18),
        _mos("TN_nor1", "t_norb", "t_and", "GND", "GND", "N", 0.44, 0.18),
        _mos("TN_nor2", "t_norb", "TEACH_PULSE", "GND", "GND", "N", 0.44, 0.18),
        _mos("TP_out", "POST_TRACE", "t_norb", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_out", "POST_TRACE", "t_norb", "GND", "GND", "N", 0.44, 0.18),
        ".ends l4_teacher_post_gate",
        "",
        "* Soft PVT-compensated lateral inhibition sink (VLEAK-mirrored ~1.2 uA when INH_SPIKE=1)",
        "* VLEAK reference diode is 1u/4u (5 nA), so 30u/0.5u mirrors 240x5nA ~ 1.2 uA.",
        ".subckt soft_wta_shunt INH_SPIKE VLEAK VMEM_TARGET GND",
        _mos("TW_sw", "wta_mid", "INH_SPIKE", "VMEM_TARGET", "GND", "N", 0.88, 0.18),
        _mos("TW_sink", "wta_mid", "VLEAK", "GND", "GND", "N", 30.0, 0.50),
        ".ends soft_wta_shunt",
        "",
        "* Spike-frequency adaptation for H2 specialization (~400 nA pull-down while adapted)",
        "* C_ADAPT=84fF (64f+20f MIM) holds ~202-281 nA across 17.5 us on all 5 PVT corners and decays to <1 nA by 35.5 us.",
        ".subckt h2_adapt_cell SPIKE_OUT RST_EXT LEARNB VLEAK VMEM VDD GND",
        "CA_mem1 v_ad GND 64f",
        "CA_mem2 v_ad GND 20f",
        _mos("TA_invp", "spk_b", "SPIKE_OUT", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TA_invn", "spk_b", "SPIKE_OUT", "GND", "GND", "N", 0.44, 0.18),
        _mos("TA_chg", "v_ad", "spk_b", "VDD", "VDD", "P", 1.32, 0.18),
        _mos("TA_rst", "v_ad", "RST_EXT", "GND", "GND", "N", 0.66, 0.18),
        _mos("TA_rst_inf", "v_ad", "LEARNB", "GND", "GND", "N", 0.66, 0.18),
        _mos("TA_bleed", "v_ad", "VLEAK", "GND", "GND", "N", 1.0, 4.0),
        _mos("TA_gate", "VMEM", "v_ad", "ad_src", "GND", "N", 0.66, 0.18),
        _mos("TA_sink", "ad_src", "VLEAK", "GND", "GND", "N", 10.0, 0.50),
        ".ends h2_adapt_cell",
        "",
        "* PVT-compensated CMOS pulse stretcher (param cap_str=36f -> ~210ns; 64f -> ~304ns)",
        "* Uses PBIAS-mirrored 275 nA PMOS (4u/2u m=1) charging cap_str.",
        "* 3-inverter chain (odd inversion of active-low v_str) gives 0 V idle and sharp edges.",
        ".subckt cmos_pulse_stretcher SPIKE_IN PBIAS SPIKE_OUT VDD GND cap_str=36f",
        "CS_str v_str GND {cap_str}",
        _mos("TP_src", "v_str", "PBIAS", "VDD", "VDD", "P", 4.0, 2.0),
        _mos("TN_rst", "v_str", "SPIKE_IN", "GND", "GND", "N", 0.88, 0.18),
        _mos("TP_inv1", "str_1", "v_str", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_inv1", "str_1", "v_str", "GND", "GND", "N", 0.44, 0.18),
        _mos("TP_inv2", "str_2", "str_1", "VDD", "VDD", "P", 0.66, 0.18),
        _mos("TN_inv2", "str_2", "str_1", "GND", "GND", "N", 0.44, 0.18),
        _mos("TP_inv3", "SPIKE_OUT", "str_2", "VDD", "VDD", "P", 0.88, 0.18),
        _mos("TN_inv3", "SPIKE_OUT", "str_2", "GND", "GND", "N", 0.44, 0.18),
        ".ends cmos_pulse_stretcher",
        "",
        "* P-input 5T OTA unity buffer for VLEAK distribution to high-gate-area STDP trace_refs",
        "* Adds only 16 fF (1 PMOS gate) to BIAS18 VLEAK so VLEAK settles in ~26 us (Stage A spec).",
        ".subckt vleak_unity_buf IN OUT PBIAS VDD GND",
        _mos("TV_tail", "vt", "PBIAS", "VDD", "VDD", "P", 4.0, 2.0, m=4),
        _mos("TV_inp", "na", "IN", "vt", "VDD", "P", 4.0, 1.0, m=2),
        _mos("TV_inn", "OUT", "OUT", "vt", "VDD", "P", 4.0, 1.0, m=2),
        _mos("TV_ld1", "na", "na", "GND", "GND", "N", 2.0, 2.0),
        _mos("TV_ld2", "OUT", "na", "GND", "GND", "N", 2.0, 2.0),
        ".ends vleak_unity_buf",
    ]
    return "\n".join(lines)


def _pwl_source(name: str, node: str, pts: Sequence[tuple[float, float]]) -> str:
    """Format a monotonic PWL voltage source."""
    cleaned: list[tuple[float, float]] = []
    for t, v in pts:
        if not cleaned or t > cleaned[-1][0] + 1e-15:
            cleaned.append((t, v))
        else:
            # Ensure strictly increasing timestamps
            cleaned.append((cleaned[-1][0] + 1e-12, v))
    body = " ".join(f"{t:.12g} {v:.12g}" for t, v in cleaned)
    return f"V{name} {node} 0 PWL({body})"


def _pulse_train_pts(
    events: Sequence[tuple[float, float]],
    v_high: float,
    t_end: float,
    edge: float = 2e-9,
) -> list[tuple[float, float]]:
    """Build clean PWL points from sorted non-overlapping (start, stop) intervals."""
    pts: list[tuple[float, float]] = [(0.0, 0.0)]
    for t0, t1 in sorted(events):
        if t1 <= t0 + edge:
            continue
        if t0 - edge / 2.0 > pts[-1][0]:
            pts.append((t0 - edge / 2.0, 0.0))
        pts.append((t0 + edge / 2.0, v_high))
        pts.append((t1 - edge / 2.0, v_high))
        pts.append((t1 + edge / 2.0, 0.0))
    if pts[-1][0] < t_end:
        pts.append((t_end, 0.0))
    return pts


def generate_schedule(
    vdd: float,
    n_train_pairs: int = 3,
    n_bursts_train: int = 4,
    n_bursts_infer: int = 16,
    pulse_w: float = 105e-9,
    stagger: float = 20e-9,
    burst_period: float = 180e-9,
    quiet_gap: float = 15.0e-6,
    infer_gap: float = 20.0e-6,
    teach_ltp_w: float = 220e-9,
    teach_ltd_w: float = 280e-9,
) -> dict:
    """Generate 3-phase continuous transient stimulus schedule (Pha 0, Pha 1, Pha 2)."""
    mask0, mask1 = load_mini_masks()

    # Pha 0: 0 -> 40 us
    # Ramp VDD 0->vdd in 1 us; keep W_RST=1 until 38 us, RST_EXT=1 until 40 us, READY rises at 40.2 us.
    t_startup_end = 40.0e-6
    t_wrst_fall = 38.0e-6
    t_ready_rise = 40.2e-6
    t_learn_rise = 40.6e-6

    ch_events: list[list[tuple[float, float]]] = [[] for _ in range(18)]
    teach_pulse_events: list[list[tuple[float, float]]] = [[], []]
    teach_mask_events: list[list[tuple[float, float]]] = [[], []]

    t_cur = 41.2e-6
    train_windows: list[dict] = []

    for pair_idx in range(n_train_pairs):
        for label, mask in ((0, mask0), (1, mask1)):
            # Input bursts start at t_cur + 0.20 us; H2 integrates over ~1.5..4.4 us
            t_in_start = t_cur + 0.20e-6
            for b in range(n_bursts_train):
                tb = t_in_start + b * burst_period
                # Patch 0 (ch 0..8) at tb, Patch 1 (ch 9..17) staggered by 20 ns
                for ch in range(9):
                    if mask[ch]:
                        ch_events[ch].append((tb, tb + pulse_w))
                for ch in range(9, 18):
                    if mask[ch]:
                        ch_events[ch].append((tb + stagger, tb + stagger + pulse_w))

            t_in_end = t_in_start + (n_bursts_train - 1) * burst_period + stagger + pulse_w
            # Two anti-causal LTD teacher pulses mid-input buildup (0.5+ us before H2 spikes)
            t_ltd_start = t_in_start + 0.35e-6
            t_ltd_stop = t_ltd_start + teach_ltd_w
            t_ltd2_start = t_ltd_stop + 0.15e-6
            t_ltd2_stop = t_ltd2_start + teach_ltd_w
            # Two causal LTP teacher pulses right after input bursts & H2 spikes finish
            t_ltp_start = t_in_end + 1.15e-6
            t_ltp_stop = t_ltp_start + teach_ltp_w
            t_ltp2_start = t_ltp_stop + 0.15e-6
            t_ltp2_stop = t_ltp2_start + teach_ltp_w

            # Hold TEACHER_MASK[label]=1 across the whole sample window
            t_win_end = t_ltp2_stop + 0.35e-6
            teach_mask_events[label].append((t_cur + 0.05e-6, t_win_end))
            # Target output gets causal LTP pulses; rival output gets anti-causal LTD pulses
            teach_pulse_events[label].append((t_ltp_start, t_ltp_stop))
            teach_pulse_events[label].append((t_ltp2_start, t_ltp2_stop))
            teach_pulse_events[1 - label].append((t_ltd_start, t_ltd_stop))
            teach_pulse_events[1 - label].append((t_ltd2_start, t_ltd2_stop))

            train_windows.append(
                {
                    "pair": pair_idx,
                    "label": label,
                    "t_start": t_cur,
                    "t_in_start": t_in_start,
                    "t_in_end": t_in_end,
                    "t_ltp_start": t_ltp_start,
                    "t_ltd_start": t_ltd_start,
                    "t_end": t_win_end,
                }
            )
            t_cur = t_win_end + quiet_gap

    # End of Pha 1: turn LEARN_EN off cleanly after all STDP traces have timed out
    t_learn_fall = t_cur - 0.5e-6

    # Pha 2: Inference (LEARN_EN = 0), 1 sample Class 0 + 1 sample Class 1
    # Use 20 us inter-frame bleed so all VMEM nodes drain cleanly to 0 V via VLEAK (~5 nA)
    t_cur += max(1.0e-6, infer_gap - quiet_gap)
    infer_windows: list[dict] = []
    for label, mask in ((0, mask0), (1, mask1)):
        t_in_start = t_cur
        for b in range(n_bursts_infer):
            tb = t_in_start + b * burst_period
            for ch in range(9):
                if mask[ch]:
                    ch_events[ch].append((tb, tb + pulse_w))
            for ch in range(9, 18):
                if mask[ch]:
                    ch_events[ch].append((tb + stagger, tb + stagger + pulse_w))
        t_in_end = t_in_start + (n_bursts_infer - 1) * burst_period + stagger + pulse_w
        t_obs_end = t_in_end + 1.5e-6
        infer_windows.append(
            {
                "label": label,
                "t_start": t_in_start,
                "t_in_end": t_in_end,
                "t_end": t_obs_end,
            }
        )
        t_cur = t_obs_end + infer_gap

    t_stop = t_cur

    return {
        "vdd": vdd,
        "t_startup_end": t_startup_end,
        "t_wrst_fall": t_wrst_fall,
        "t_ready_rise": t_ready_rise,
        "t_learn_rise": t_learn_rise,
        "t_learn_fall": t_learn_fall,
        "t_stop": t_stop,
        "ch_events": ch_events,
        "teach_pulse_events": teach_pulse_events,
        "teach_mask_events": teach_mask_events,
        "train_windows": train_windows,
        "infer_windows": infer_windows,
    }


def build_deck(
    corner: str,
    store: RohmModelStore,
    raw_path: str,
    step_s: float = 4e-9,
    tmax_s: float | None = None,
    c_par_vmem_fF: float = 10.0,
    c_par_spike_fF: float = 30.0,
    sched_kwargs: dict | None = None,
) -> tuple[list[str], dict]:
    """Assemble full 18->4->4->2 Rev E SPICE deck for a PVT corner."""
    vdd, temp, _, _ = PVT_CORNERS[corner]
    sched = generate_schedule(vdd, **(sched_kwargs or {}))

    lines: list[str] = [
        f"* Stage C Mini 4-Layer SNN (18->4->4->2) 100% Rev E | Corner {corner}",
        f".temp {temp}",
        ".options klu reltol=1e-3 abstol=1e-12 vntol=1e-6 gmin=2e-12 trtol=1 method=trap xmu=0.49 itl4=500",
        "",
        "* Realistic global STDP control bus routing capacitance (~10 fF/crosspoint)",
        "C_BUS_RSTB rstb 0 600f",
        "C_BUS_LEARN learn 0 600f",
        "C_BUS_LEARNB learnb 0 600f",
        "",
        "* Power supply ramp: 0 -> VDD in 1 us",
        _pwl_source("VDD", "vdd", [(0.0, 0.0), (1e-6, vdd), (sched["t_stop"], vdd)]),
        "* Pha 0 reset controls (ramp with VDD 0 -> vdd in 1 us, then hold until release)",
        _pwl_source(
            "WRST",
            "w_rst",
            [
                (0.0, 0.0),
                (1e-6, vdd),
                (sched["t_wrst_fall"], vdd),
                (sched["t_wrst_fall"] + 2e-9, 0.0),
                (sched["t_stop"], 0.0),
            ],
        ),
        _pwl_source(
            "RSTEXT",
            "rst_ext",
            [
                (0.0, 0.0),
                (1e-6, vdd),
                (sched["t_startup_end"], vdd),
                (sched["t_startup_end"] + 2e-9, 0.0),
                (sched["t_stop"], 0.0),
            ],
        ),
        _pwl_source(
            "READY",
            "ready",
            [
                (0.0, 0.0),
                (sched["t_ready_rise"], 0.0),
                (sched["t_ready_rise"] + 2e-9, vdd),
                (sched["t_stop"], vdd),
            ],
        ),
        _pwl_source(
            "LEARNEN",
            "learn_en",
            [
                (0.0, 0.0),
                (sched["t_learn_rise"], 0.0),
                (sched["t_learn_rise"] + 2e-9, vdd),
                (sched["t_learn_fall"], vdd),
                (sched["t_learn_fall"] + 2e-9, 0.0),
                (sched["t_stop"], 0.0),
            ],
        ),
    ]

    # 18 PRE input channels (100 ohm realistic driver impedance)
    for ch in range(18):
        pts = _pulse_train_pts(sched["ch_events"][ch], vdd, sched["t_stop"])
        lines.append(_pwl_source(f"PRE{ch}", f"pre_in_{ch}_raw", pts))
        lines.append(f"Rpre_drv_{ch} pre_in_{ch}_raw pre_in_{ch} 100")

    # Supervised L4 teacher signals
    for k in range(2):
        pts_m = _pulse_train_pts(sched["teach_mask_events"][k], vdd, sched["t_stop"])
        pts_p = _pulse_train_pts(sched["teach_pulse_events"][k], vdd, sched["t_stop"])
        lines.append(_pwl_source(f"TMASK{k}", f"teacher_mask_{k}", pts_m))
        lines.append(_pwl_source(f"TPULSE{k}", f"teach_pulse_{k}", pts_p))

    lines += [
        "",
        "* 1. Global Bias (Stage A bias18_v02), VLEAK buffer, & STDP Control (stdp18_ctrl)",
        "XBIAS vdd 0 pbias vleak vref vw_min vw_max bias18_v02",
        "XVBUF vleak vleak_buf pbias vdd 0 vleak_unity_buf",
        "XCTRL learn_en ready w_rst learn learnb rstb vdd 0 stdp18_ctrl",
        "",
        "* 2. Shared Ref Banks (<=32 CW per bank): L12A(18), L12B(18), L23(16), L34(8)",
        "XREF_L12A vw_min vw_max pbias wlo_12a whi_12a vinit_12a nb_12a vdd 0 stdp18_ref_bank",
        "XREF_L12B vw_min vw_max pbias wlo_12b whi_12b vinit_12b nb_12b vdd 0 stdp18_ref_bank",
        "XREF_L23  vw_min vw_max pbias wlo_23  whi_23  vinit_23  nb_23  vdd 0 stdp18_ref_bank",
        "XREF_L34  vw_min vw_max pbias wlo_34  whi_34  vinit_34  nb_34  vdd 0 stdp18_ref_bank",
        "",
        "* 3. Trace Reference Groups (<=4 simultaneous trace resets per group)",
    ]

    # L1->L2 PRE trace refs: 6 groups of 3 inputs (driven by vleak_buf so BIAS18 vleak stays unloaded)
    for g in range(6):
        bank = "12a" if g < 3 else "12b"
        lines.append(
            f"XRPRE_L1_{g} vinit_{bank} pbias vleak_buf vg0_pre_l1_{g} ptr_pre_l1_{g} vdd 0 stdp18_trace_ref_pre"
        )
    # L1->L2 POST trace refs
    lines.append("XRPOST_L2A whi_12a pbias vleak_buf vg0_post_l2a ptr_post_l2a vdd 0 stdp18_trace_ref_post")
    lines.append("XRPOST_L2B whi_12b pbias vleak_buf vg0_post_l2b ptr_post_l2b vdd 0 stdp18_trace_ref_post")
    # L2->L3 PRE (H1[0..3]) & POST (H2[0..3])
    lines.append("XRPRE_L2 vinit_23 pbias vleak_buf vg0_pre_l2 ptr_pre_l2 vdd 0 stdp18_trace_ref_pre")
    lines.append("XRPOST_L3 whi_23 pbias vleak_buf vg0_post_l3 ptr_post_l3 vdd 0 stdp18_trace_ref_post")
    # L3->L4 PRE (H2[0..3]) & POST (OUT[0..1])
    lines.append("XRPRE_L3 vinit_34 pbias vleak_buf vg0_pre_l3 ptr_pre_l3 vdd 0 stdp18_trace_ref_pre")
    lines.append("XRPOST_L4 whi_34 pbias vleak_buf vg0_post_l4 ptr_post_l4 vdd 0 stdp18_trace_ref_post")

    lines += ["", "* 4. Neurons (10 x lif18_v02) + Current Budgets (10 x syn18_current_budget) + Parasitic Caps"]
    # H1[0..3] + CMOS pulse stretchers (400f -> ~1.60 us) for downstream L2->L3 synapses
    for j in range(4):
        lines.append(f"XLIF_H1_{j} vdd 0 pbias vleak vref rst_ext vmem_h1_{j} spk_h1_{j} lif18_v02")
        lines.append(f"XBUD_H1_{j} pbias vsrc_h1_{j} vdd 0 syn18_current_budget")
        lines.append(f"XSTR_H1_{j} spk_h1_{j} pbias spk_h1_str_{j} vdd 0 cmos_pulse_stretcher cap_str=400f")
        lines.append(f"CPAR_VMEM_H1_{j} vmem_h1_{j} 0 {c_par_vmem_fF:.4g}f")
        lines.append(f"CPAR_SPK_H1_{j} spk_h1_{j} 0 {c_par_spike_fF:.4g}f")

    # H2[0..3] with realistic parasitic asymmetry between {0,1} (4 fF) and {2,3} (16 fF)
    # plus soft CMOS WTA + learning-time adaptation + CMOS pulse stretchers (430f -> ~1.72 us) for L3->L4
    h2_cpar = [4.0, 4.5, 16.0, 16.5]
    for j in range(4):
        lines.append(f"XLIF_H2_{j} vdd 0 pbias vleak vref rst_ext vmem_h2_{j} spk_h2_{j} lif18_v02")
        lines.append(f"XBUD_H2_{j} pbias vsrc_h2_{j} vdd 0 syn18_current_budget")
        lines.append(f"XSTR_H2_{j} spk_h2_{j} pbias spk_h2_str_{j} vdd 0 cmos_pulse_stretcher cap_str=430f")
        lines.append(f"CPAR_VMEM_H2_{j} vmem_h2_{j} 0 {h2_cpar[j]:.4g}f")
        lines.append(f"CPAR_SPK_H2_{j} spk_h2_{j} 0 {c_par_spike_fF:.4g}f")
        lines.append(f"XADAPT_H2_{j} spk_h2_{j} rst_ext learnb vleak_buf vmem_h2_{j} vdd 0 h2_adapt_cell")

    # Cross-group soft WTA inhibition on H2: {0,1} <-> {2,3} driven by stretched spike
    for a in (0, 1):
        for b in (2, 3):
            lines.append(f"XWTA_H2_{a}_{b} spk_h2_str_{a} vleak_buf vmem_h2_{b} 0 soft_wta_shunt")
            lines.append(f"XWTA_H2_{b}_{a} spk_h2_str_{b} vleak_buf vmem_h2_{a} 0 soft_wta_shunt")

    # OUT[0..1]
    for j in range(2):
        lines.append(f"XLIF_OUT_{j} vdd 0 pbias vleak vref rst_ext vmem_out_{j} spk_out_{j} lif18_v02")
        lines.append(f"XBUD_OUT_{j} pbias vsrc_out_{j} vdd 0 syn18_current_budget")
        lines.append(f"CPAR_VMEM_OUT_{j} vmem_out_{j} 0 {c_par_vmem_fF:.4g}f")
        lines.append(f"CPAR_SPK_OUT_{j} spk_out_{j} 0 {c_par_spike_fF:.4g}f")
        lines.append(
            f"XTGATE_OUT_{j} spk_out_{j} teacher_mask_{j} teach_pulse_{j} post_tr_in_l4_{j} vdd 0 l4_teacher_post_gate"
        )

    lines += ["", "* 5. STDP Traces (36 x stdp18_trace)"]
    # L1 PRE traces (18)
    for i in range(18):
        g = i // 3
        lines.append(
            f"XTR_L1_PRE_{i} pre_in_{i} learn vg0_pre_l1_{g} ptr_pre_l1_{g} pbias vref "
            f"e_l1_{i} eb_l1_{i} tr_l1_{i} val_l1_{i} vdd 0 stdp18_trace"
        )
    # L1->L2 POST traces (4) & L2->L3 PRE traces (4)
    for j in range(4):
        grp = "l2a" if j < 2 else "l2b"
        lines.append(
            f"XTR_L2_POST_{j} spk_h1_{j} learn vg0_post_{grp} ptr_post_{grp} pbias vref "
            f"e_h1post_{j} eb_h1post_{j} tr_h1post_{j} val_h1post_{j} vdd 0 stdp18_trace"
        )
        lines.append(
            f"XTR_L2_PRE_{j} spk_h1_{j} learn vg0_pre_l2 ptr_pre_l2 pbias vref "
            f"e_h1pre_{j} eb_h1pre_{j} tr_h1pre_{j} val_h1pre_{j} vdd 0 stdp18_trace"
        )
    # L2->L3 POST traces (4) & L3->L4 PRE traces (4)
    for j in range(4):
        lines.append(
            f"XTR_L3_POST_{j} spk_h2_{j} learn vg0_post_l3 ptr_post_l3 pbias vref "
            f"e_h2post_{j} eb_h2post_{j} tr_h2post_{j} val_h2post_{j} vdd 0 stdp18_trace"
        )
        lines.append(
            f"XTR_L3_PRE_{j} spk_h2_{j} learn vg0_pre_l3 ptr_pre_l3 pbias vref "
            f"e_h2pre_{j} eb_h2pre_{j} tr_h2pre_{j} val_h2pre_{j} vdd 0 stdp18_trace"
        )
    # L3->L4 POST traces (2)
    for j in range(2):
        lines.append(
            f"XTR_L4_POST_{j} post_tr_in_l4_{j} learn vg0_post_l4 ptr_post_l4 pbias vref "
            f"e_outpost_{j} eb_outpost_{j} tr_outpost_{j} val_outpost_{j} vdd 0 stdp18_trace"
        )

    lines += ["", "* 6. Synaptic Crosspoints (60 x crosspoint18_v02: guard + stdp18_v02 + syn18_v02)"]
    save_vw_nodes: list[str] = []

    # L1 -> L2: 36 crosspoints (patch 0 -> H1[0,1]; patch 1 -> H1[2,3])
    for j in range(4):
        inputs = range(0, 9) if j < 2 else range(9, 18)
        bank = "12a" if j < 2 else "12b"
        for i in inputs:
            vw = f"vw_l12_{i}_{j}"
            save_vw_nodes.append(f"v({vw})")
            lines.append(
                f"XX_L12_{i}_{j} pre_in_{i} e_l1_{i} eb_l1_{i} e_h1post_{j} eb_h1post_{j} "
                f"tr_l1_{i} tr_h1post_{j} val_l1_{i} val_h1post_{j} learn learnb rstb "
                f"wlo_{bank} whi_{bank} vinit_{bank} {vw} vmem_h1_{j} ready nb_{bank} vsrc_h1_{j} vdd 0 crosspoint18_v02"
            )

    # L2 -> L3: 16 crosspoints (H1[0..3] -> H2[0..3]), using stretched PRE pulses for 4-input gain
    for i in range(4):
        for j in range(4):
            vw = f"vw_l23_{i}_{j}"
            save_vw_nodes.append(f"v({vw})")
            lines.append(
                f"XX_L23_{i}_{j} spk_h1_str_{i} e_h1pre_{i} eb_h1pre_{i} e_h2post_{j} eb_h2post_{j} "
                f"tr_h1pre_{i} tr_h2post_{j} val_h1pre_{i} val_h2post_{j} learn learnb rstb "
                f"wlo_23 whi_23 vinit_23 {vw} vmem_h2_{j} ready nb_23 vsrc_h2_{j} vdd 0 crosspoint18_v02"
            )

    # L3 -> L4: 8 crosspoints (H2[0..3] -> OUT[0..1]), using stretched PRE pulses for 4-input gain
    for i in range(4):
        for j in range(2):
            vw = f"vw_l34_{i}_{j}"
            save_vw_nodes.append(f"v({vw})")
            lines.append(
                f"XX_L34_{i}_{j} spk_h2_str_{i} e_h2pre_{i} eb_h2pre_{i} e_outpost_{j} eb_outpost_{j} "
                f"tr_h2pre_{i} tr_outpost_{j} val_h2pre_{i} val_outpost_{j} learn learnb rstb "
                f"wlo_34 whi_34 vinit_34 {vw} vmem_out_{j} ready nb_34 vsrc_out_{j} vdd 0 crosspoint18_v02"
            )

    # Append subcircuits and private in-memory models
    lines += ["", load_rev_e_subckts(), "", build_aux_subckts(), ""]
    lines.extend(store.model_lines(corner))

    # Signals to save cleanly into rawfile
    save_signals = [
        "v(vdd)",
        "v(rst_ext)",
        "v(w_rst)",
        "v(ready)",
        "v(learn_en)",
        "v(learn)",
        "v(pbias)",
        "v(vleak)",
        "v(vref)",
        "v(vw_min)",
        "v(vw_max)",
        "v(wlo_12a)",
        "v(whi_12a)",
        "v(vinit_12a)",
        "v(wlo_23)",
        "v(whi_23)",
        "v(vinit_23)",
        "v(wlo_34)",
        "v(whi_34)",
        "v(vinit_34)",
        "v(vg0_pre_l1_0)",
        "v(vg0_pre_l2)",
        "v(vg0_pre_l3)",
        "v(vg0_post_l2a)",
        "v(vg0_post_l3)",
        "v(vg0_post_l4)",
        "i(VVDD)",
    ]
    for j in range(4):
        save_signals += [f"v(vmem_h1_{j})", f"v(spk_h1_{j})"]
    for j in range(4):
        save_signals += [f"v(vmem_h2_{j})", f"v(spk_h2_{j})"]
    for j in range(2):
        save_signals += [f"v(vmem_out_{j})", f"v(spk_out_{j})"]
    save_signals.extend(save_vw_nodes)

    tmax_val = step_s if tmax_s is None else tmax_s
    lines += [
        "",
        ".save " + " ".join(save_signals),
        f".tran {step_s:.12g} {sched['t_stop']:.12g} 0 {tmax_val:.12g}",
        ".control",
        "run",
        f"write {raw_path}",
        "quit",
        ".endc",
        ".end",
    ]
    return lines, sched
