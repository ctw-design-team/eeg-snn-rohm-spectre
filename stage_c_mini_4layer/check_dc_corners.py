"""Quick 5-corner DC verification of Stage A bias18_v02 + Stage B Rev E ref bank."""

from __future__ import annotations

import re
from rohm_models import (
    PVT_CORNERS,
    RohmModelStore,
    load_rev_e_subckts,
    run_ngspice_deck,
)


def main() -> None:
    store = RohmModelStore()
    subckts = load_rev_e_subckts()

    for corner, (vdd, temp, _, _) in PVT_CORNERS.items():
        deck = [
            f"* DC check {corner}",
            f".temp {temp}",
            ".options klu reltol=1e-4 abstol=2e-16 vntol=1e-8 gmin=1e-15 itl1=500",
            f"VVDD vdd 0 DC {vdd}",
            "XBIAS vdd 0 pbias vleak vref vw_min vw_max bias18_v02",
            "XREF vw_min vw_max pbias vwrite_lo vwrite_hi vinit nbias vdd 0 stdp18_ref_bank",
            "XRPRE vinit pbias vleak vg0_pre ptr_pre vdd 0 stdp18_trace_ref_pre",
            "XRPOST vwrite_hi pbias vleak vg0_post ptr_post vdd 0 stdp18_trace_ref_post",
            "VRST rst_ext 0 DC 0",
            "XLIF vdd 0 pbias vleak vref rst_ext vmem spike_out lif18_v02",
            subckts,
            *store.model_lines(corner),
            ".op",
            ".control",
            "run",
            "print v(pbias) v(vleak) v(vref) v(vw_min) v(vw_max) v(vwrite_lo) v(vwrite_hi) v(vinit) v(nbias) v(vg0_pre) v(vg0_post) i(VVDD)",
            "quit",
            ".endc",
            ".end",
        ]
        out, elapsed = run_ngspice_deck(deck)
        vals = {}
        for ln in out.splitlines():
            m = re.match(r"^\s*([vi]\([^)]+\)|v\([^)]+\))\s*=\s*([-+0-9.eE]+)", ln, re.I)
            if m:
                vals[m.group(1).lower()] = float(m.group(2))
        has_klu = any("klu" in ln.lower() for ln in out.splitlines())
        print(
            f"{corner} ({elapsed:.2f}s, klu={has_klu}): "
            f"PBIAS={vals.get('v(pbias)', float('nan')):.4f} "
            f"VLEAK={vals.get('v(vleak)', float('nan')):.4f} "
            f"VREF={vals.get('v(vref)', float('nan')):.4f} "
            f"VW_MIN={vals.get('v(vw_min)', float('nan')):.4f} "
            f"VW_MAX={vals.get('v(vw_max)', float('nan')):.4f} "
            f"WLO={vals.get('v(vwrite_lo)', float('nan')):.4f} "
            f"WHI={vals.get('v(vwrite_hi)', float('nan')):.4f} "
            f"VINIT={vals.get('v(vinit)', float('nan')):.4f} "
            f"NB={vals.get('v(nbias)', float('nan')):.4f} "
            f"VG0P={vals.get('v(vg0_pre)', float('nan')):.4f} "
            f"VG0O={vals.get('v(vg0_post)', float('nan')):.4f}"
        )


if __name__ == "__main__":
    main()
