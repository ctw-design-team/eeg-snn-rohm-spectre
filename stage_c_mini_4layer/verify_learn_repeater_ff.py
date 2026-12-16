#!/usr/bin/env python3
"""Measure the pre-layout LEARN-off transient with real CMOS drivers and 960 loads."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np

from build_snn_18_4_4_2 import _mos
from raw_parser import read_ngspice_raw
from rohm_models import RohmModelStore, load_rev_e_subckts

VDD = 1.98
COUNTS = (288, 512, 160)
DRIVE_MULTIPLICITIES = (5, 9, 3)
WIRE_FF_PER_CROSSPOINT = 10.0
START_NS = 25.0
STOP_NS = 100.0
LIMIT_A = 0.045
DELAY_R_OHM = 24000
DELAY_C_FF = 450.0


def inverter(name, src, dst, wn, wp, m=1):
    return [
        _mos(f"{name}N", dst, src, "0", "0", "N", wn, .18, m),
        _mos(f"{name}P", dst, src, "vdrv", "vdrv", "P", wp, .18, m),
    ]


def build_deck(cap_ff, wire_ff, drive_m, grouped=False, writers_only=False):
    cells = load_rev_e_subckts()
    writer = re.search(r"(?ms)^\.subckt stdp18_v02\b.*?^\.ends stdp18_v02\b", cells)
    if not writer or not re.search(r"(?m)^MW_isodum\b.*\bw=0\.22u l=0\.38u\b", writer[0]):
        raise ValueError("Expected the silicon baseline MW_isodum of 220n/380n")
    baseline, edits = re.subn(r"(?m)^CW_cw_7 VW GND 64f\s*$", "", writer[0])
    if edits != 1 or len(re.findall(r"(?m)^CW_cw_[1-6] VW GND 64f$", baseline)) != 6:
        raise ValueError("Expected six 64 fF weight-capacitor units")
    cells = cells[:writer.start()] + baseline + cells[writer.end():]

    deck = ["* CTW physical LEARN repeater, FF, quiet PRE/POST", ".temp 125",
            ".options klu reltol=1e-3 abstol=1e-12 vntol=1e-6 trtol=1 method=gear maxord=2 gmin=1e-11 rshunt=1e12",
            f"VSUP vdd 0 {VDD}", "VDRVSENSE vdd vdrv 0",
            f"VEN cmd 0 PULSE({VDD} 0 {START_NS}n .5n .5n 1u 2u)",
            "XCTRL cmd vdd 0 ctl_le ctl_leb ctl_rstb vdrv 0 stdp18_ctrl",
            "VLO wlo 0 1.4794284493", "VHI whi 0 1.6415302046",
            "VINIT wi 0 1.5590746244", "VNB nb 0 0.34887616918"]
    reference_sources = ["vlo", "vhi", "vinit", "vnb"]
    save = ["i(vsup)", "i(vdrvsense)", "v(cmd)", "v(ctl_le)", "v(ctl_leb)",
            *(f"i({source})" for source in reference_sources)]
    deck += inverter("launch0", "ctl_le", "launch_inv", .44, .66)
    deck += inverter("launch1", "launch_inv", "tap0", .88, 1.32)
    for stage in (1, 2):
        slow, flipped = f"delay_rc{stage}", f"delay_neg{stage}"
        deck += [f"Rdelay{stage} tap{stage - 1} {slow} {DELAY_R_OHM}",
                 f"Cdelay{stage} {slow} 0 {cap_ff:g}f"]
        deck += inverter(f"delay{stage}a", slow, flipped, .44, .66)
        deck += inverter(f"delay{stage}b", flipped, f"tap{stage}", .88, 1.32)
    for stage, (count, mult) in enumerate(zip(COUNTS, drive_m)):
        deck += inverter(f"polarity{stage}", f"tap{stage}", f"tapb{stage}", .88, 1.32)
        for rail in ("le", "leb"):
            bus = f"{rail}{stage}"
            src = f"tap{stage}" if rail == "le" else f"tapb{stage}"
            deck += inverter(f"{bus}a", src, f"{bus}_mid", 1.76, 2.64)
            deck += inverter(f"{bus}b", f"{bus}_mid", bus, 1.76, 2.64 if rail == "le" else 5.28, mult)
            deck.append(f"CWIRE{bus} {bus} 0 {wire_ff * count:g}f")
            save.append(f"v({bus})")

    for stage, count in enumerate(COUNTS):
        deck.append(f"VARRAY{stage} vdd vbank{stage} 0")
        save.append(f"i(varray{stage})")
        for index in range(count):
            name = f"xw{stage}_{index}"
            weight = f"vw{stage}_{index}"
            seed = (1.51, 1.56, 1.61)[index % 3]
            if grouped:
                # Fast screen: scale physically identical copies of each initial state.
                # The verification run instantiates all 960 crosspoints explicitly.
                if index >= 3:
                    break
                copies = len(range(index, count, 3))
                subckt, scaled_cells = parallel_cell(cells, copies)
                if scaled_cells[0] not in deck:
                    deck.extend(scaled_cells)
            else:
                subckt = "crosspoint18_v02"
            common = f"0 vdd 0 vdd vdd vdd 0 0 le{stage} leb{stage} vdd wlo whi wi {weight}"
            if writers_only:
                deck.append(f"{name} {common} vbank{stage} 0 stdp18_v02")
                work = f"{name}.w_wrk"
            else:
                deck.append(f"{name} 0 {common} 0 vdd nb vdd vbank{stage} 0 {subckt}")
                work = f"{name}.xstore.w_wrk"
            deck.append(f".ic v({weight})={seed} v({work})={seed}")
            if index < 3:
                save.append(f"v({weight})")
    deck += [cells, *RohmModelStore().model_lines("FF"), ".save " + " ".join(save)]
    return deck


def parallel_cell(cells, copies):
    """Scale MOS multiplicity and capacitors for a fast identical-branch screen."""
    names = ("crosspoint18_v02", "stdp18_clip_guard", "stdp18_v02", "syn18_v02")
    blocks = []
    for name in names:
        found = re.search(rf"(?ms)^\.subckt {name}\b.*?^\.ends {name}\b", cells)
        if not found:
            raise ValueError(f"Missing clean design subcircuit {name}")
        body = found[0]
        for cell in names:
            body = re.sub(rf"\b{cell}\b", f"{cell}_parallel{copies}", body)
        body = re.sub(r"\bm=(\d+)\b", lambda x: f"m={int(x[1]) * copies}", body)
        body = re.sub(r"(?m)^(C\S+ \S+ \S+ )(\d+(?:\.\d+)?)f$",
                      lambda x: f"{x[1]}{float(x[2]) * copies:g}f", body)
        blocks.append(body)
    return f"{names[0]}_parallel{copies}", blocks


def crossing(t, v, level, rising):
    y = v if rising else -v
    level = level if rising else -level
    ix = np.flatnonzero((t[1:] > START_NS) & (y[:-1] < level) & (y[1:] >= level))
    if len(ix) != 1:
        raise ValueError(f"Expected one monotonic crossing at {level:g} V, got {len(ix)}")
    j = int(ix[0])
    return float(t[j] + (t[j + 1] - t[j]) * (level - y[j]) / (y[j + 1] - y[j]))


def q_excess(t, current):
    y = current - LIMIT_A
    dt = np.diff(t)
    a, b = y[:-1], y[1:]
    both = (a >= 0) & (b >= 0)
    crosses = (a * b) < 0
    peak = np.maximum(a[crosses], b[crosses])
    return float(1000 * (np.sum(dt[both] * (a[both] + b[both]) / 2)
                         + np.sum(dt[crosses] * peak**2 / (2 * np.abs(a[crosses] - b[crosses])))))


def measure(raw, stop_ns=STOP_NS):
    t = raw["time"] * 1e9
    current = -raw["i(vsup)"]
    source_names = ("vlo", "vhi", "vinit", "vnb")
    reference_draw = sum(np.maximum(-raw[f"i({name})"], 0)
                         for name in source_names if f"i({name})" in raw)
    with_references = current + reference_draw
    off = (t >= START_NS - 1) & (t <= stop_ns)
    buses = []
    for stage, count in enumerate(COUNTS):
        row = {"crosspoints": count}
        for rail in ("le", "leb"):
            v = raw[f"v({rail}{stage})"]
            if (rail == "le" and not (v[0] > .9 * VDD and v[-1] < .1 * VDD)
                    or rail == "leb" and not (v[0] < .1 * VDD and v[-1] > .9 * VDD)):
                raise ValueError(f"Invalid steady state on {rail}{stage}")
            points = [crossing(t, v, VDD * p, rail == "leb") for p in (.1, .5, .9)]
            row[f"{rail}_t50_ns"] = points[1]
            row[f"{rail}_slew_ns"] = abs(points[2] - points[0])
        row["complement_skew_ns"] = row["leb_t50_ns"] - row["le_t50_ns"]
        row["delta_vw_mV"] = [float(1000 * (raw[f"v(vw{stage}_{j})"][-1] -
                                             np.interp(START_NS - 1, t, raw[f"v(vw{stage}_{j})"])))
                               for j in range(3)]
        buses.append(row)
    return {"peak_mA": float(1000 * current[off].max()),
            "peak_ns": float(t[off][np.argmax(current[off])]),
            "driver_peak_mA": float(1000 * raw["i(vdrvsense)"][off].max()),
            "q_excess_pC": q_excess(t[off], current[off]),
            "peak_with_positive_reference_draw_mA": float(1000 * with_references[off].max()),
            "q_excess_with_positive_reference_draw_pC": q_excess(t[off], with_references[off]),
            "idle_mA": float(1000 * np.interp(START_NS - 1, t, current)),
            "buses": buses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--step-ps", type=float, default=50.0)
    parser.add_argument("--stop-ns", type=float, default=STOP_NS)
    parser.add_argument("--delay-cap-ff", type=float, default=DELAY_C_FF)
    parser.add_argument("--wire-ff", type=float, default=WIRE_FF_PER_CROSSPOINT)
    parser.add_argument("--drive-m", type=int, nargs=3, default=DRIVE_MULTIPLICITIES)
    parser.add_argument("--screen", action="store_true")
    parser.add_argument("--writers-only", action="store_true", help="keep 960 actual writers and omit the guard and synapse")
    args = parser.parse_args()
    if min(args.step_ps, args.delay_cap_ff, *args.drive_m) <= 0 or args.wire_ff < 0:
        parser.error("Step, delay capacitance and multiplicities must be positive. Wire load must be nonnegative.")
    if args.screen and args.writers_only:
        parser.error("The screen uses grouped crosspoints.")
    if args.stop_ns < 60:
        parser.error("Stop must include at least 60 ns to verify all three buses have settled.")
    body = build_deck(args.delay_cap_ff, args.wire_ff, args.drive_m, args.screen, args.writers_only)
    with tempfile.TemporaryDirectory(prefix="ctw_learn_ff_") as folder:
        raw = Path(folder) / "wave.raw"
        Path(folder, ".spiceinit").write_text("set ngbehavior=hsa\n", encoding="utf-8")
        body += [f".tran {args.step_ps:g}p {args.stop_ns:g}n 0 {args.step_ps:g}p",
                 ".control", "set filetype=binary", "run", f"write {raw}", "quit", ".endc", ".end"]
        env = dict(os.environ, HOME=folder, OMP_NUM_THREADS="1")
        with Path(folder, "simulator.log").open("w", encoding="utf-8") as log:
            run = subprocess.run([args.ngspice, "-b"], input="\n".join(body) + "\n", text=True,
                                 stdout=log, stderr=subprocess.STDOUT, timeout=1800, env=env)
        # Do not display simulator logs since warnings can contain licensed model data.
        if run.returncode or not raw.exists():
            raise RuntimeError(f"ngspice failed with status {run.returncode}")
        wave = read_ngspice_raw(raw)
        if wave["time"][-1] < args.stop_ns * 1e-9 * .99999:
            raise RuntimeError(f"Incomplete transient at {wave['time'][-1] * 1e9:.3f} ns")
        metrics = measure(wave, args.stop_ns)
    metrics.update(step_ps=args.step_ps, stop_ns=args.stop_ns, delay_cap_ff=args.delay_cap_ff, delay_r_ohm=DELAY_R_OHM,
                   drive_m=args.drive_m, wire_ff_per_crosspoint=args.wire_ff,
                   explicit_crosspoints=sum(COUNTS) if not (args.screen or args.writers_only) else 0,
                   explicit_writers=sum(COUNTS) if not args.screen else 0)
    args.out.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
