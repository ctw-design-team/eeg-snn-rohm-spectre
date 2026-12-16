"""NDA-safe in-memory ROHM 0.18um model loader and ngspice-42 CLI runner.

Reads bu40n1.mdl and bu40n1.skw strictly from the external private PDK directory
(/mnt/d/EEG/rohm_pdk_private/rohm018_cadence/rohm_model). Never copies, exports,
or logs model card contents into the repository.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import re
import subprocess
import time
from typing import Iterable

PDK_MODEL_DIR = pathlib.Path(
    os.environ.get(
        "ROHM_PDK_MODEL_DIR",
        "/mnt/d/EEG/rohm_pdk_private/rohm018_cadence/rohm_model",
    )
)
MDL_PATH = PDK_MODEL_DIR / "bu40n1.mdl"
SKW_PATH = PDK_MODEL_DIR / "bu40n1.skw"

EXPECTED_MDL_SHA256 = "ea93afcb735078214cf76301f00477f82431a8d81a11f1b127f1336b21d122e9"
EXPECTED_SKW_SHA256 = "4bc9fa4c006d7f6287cde2f4329f500c467b8bf31f6af46c4e11900f01db0b7a"

# 5 PVT corners matching Stage A & Stage B Rev E sign-off
PVT_CORNERS: dict[str, tuple[float, float, str, str]] = {
    "TT": (1.80, 27.0, "NT", "PT"),
    "SS": (1.62, -40.0, "NS", "PS"),
    "FF": (1.98, 125.0, "NF", "PF"),
    "SF": (1.80, 27.0, "NS", "PF"),
    "FS": (1.80, 27.0, "NF", "PS"),
}

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGE_A_LIF_SPICE = (
    REPO_ROOT
    / "stage_b_syn18_stdp18_revE"
    / "package"
    / "reference"
    / "lif18_v02_r5_C7_reconstruction.spice"
)
STAGE_B_REV_E_SPICE = (
    REPO_ROOT
    / "stage_b_syn18_stdp18_revE"
    / "package"
    / "ROHM180_syn18_stdp18_v02.spice"
)


class RohmModelStore:
    """In-memory parser and ngspice BSIM3 LEVEL=49 translator for bu40n1."""

    def __init__(self) -> None:
        if not MDL_PATH.is_file() or not SKW_PATH.is_file():
            raise FileNotFoundError(
                f"Private ROHM models not found at {PDK_MODEL_DIR}"
            )
        mdb = MDL_PATH.read_bytes()
        skb = SKW_PATH.read_bytes()
        mdl_sha = hashlib.sha256(mdb).hexdigest()
        skw_sha = hashlib.sha256(skb).hexdigest()
        if mdl_sha != EXPECTED_MDL_SHA256:
            raise ValueError(f"bu40n1.mdl SHA256 mismatch: {mdl_sha}")
        if skw_sha != EXPECTED_SKW_SHA256:
            raise ValueError(f"bu40n1.skw SHA256 mismatch: {skw_sha}")

        mdl = mdb.decode("utf-8")
        skw = skb.decode("utf-8")

        matches = list(
            re.finditer(r"(?im)^\s*\.model\s+(\S+)\s+(NMOS|PMOS)\b", mdl)
        )
        self.cards: dict[str, str] = {}
        for i, m in enumerate(matches):
            name = m.group(1).upper()
            if re.fullmatch(r"[NP]\.\d+", name):
                end = matches[i + 1].start() if i + 1 < len(matches) else len(mdl)
                self.cards[name] = mdl[m.start() : end]
        if len(self.cards) != 22:
            raise ValueError(f"Expected 22 N/P binned cards, got {len(self.cards)}")

        self.sections: dict[str, str] = {
            sec.upper(): body
            for sec, body in re.findall(
                r"(?ims)^\s*\.lib\s+(\w+)\s*\n(.*?)^\s*\.endl\b[^\n]*", skw
            )
        }

    @staticmethod
    def _assignments(block: str) -> dict[str, str]:
        return {
            k.lower(): v.lower()
            for k, v in re.findall(r"\b(\w+)\s*=\s*([^\s]+)", block)
        }

    def model_lines(self, corner: str) -> list[str]:
        """Return translated .param + .model lines for a given PVT corner."""
        _, _, n_sec, p_sec = PVT_CORNERS[corner]
        an = self._assignments(self.sections[n_sec])
        ap = self._assignments(self.sections[p_sec])
        for k in an.keys() & ap.keys():
            if an[k] != ap[k]:
                raise ValueError(f"Conflicting skew param {k} for {corner}")
        lines = [f".param {k}={v}" for k, v in {**an, **ap}.items()]
        for _, card in self.cards.items():
            converted, count = re.subn(
                r"(?i)\blevel\s*=\s*53\b", "LEVEL=49", card
            )
            if count != 1:
                raise ValueError("Unexpected LEVEL=53 count in card")
            for line in converted.splitlines():
                if line.lstrip().startswith("*"):
                    lines.append(line)
                else:
                    lines.append(re.sub(r"'([^']*)'", r"{\1}", line))
        return lines


def load_rev_e_subckts() -> str:
    """Load Stage A (bias18_v02/lif18_v02) and Stage B Rev E subcircuits."""
    stage_a = STAGE_A_LIF_SPICE.read_text(encoding="utf-8")
    stage_b = STAGE_B_REV_E_SPICE.read_text(encoding="utf-8")
    # Provide explicit bias18_v02 / lif18_v02 aliases wrapping BIAS18 / LIF18
    # so all 11 Rev E cell names are cleanly instantiated without modifying
    # the locked reference files.
    aliases = "\n".join(
        [
            "* Aliases for Stage A locked cells",
            ".subckt bias18_v02 vdd gnd pbias vleak vref vw_min vw_max",
            "XBIAS vdd gnd pbias vleak vref vw_min vw_max BIAS18",
            ".ends bias18_v02",
            "",
            ".subckt lif18_v02 vdd gnd pbias vleak vref rst_ext vmem spike_out",
            "XLIF vdd gnd pbias vleak vref rst_ext vmem spike_out LIF18",
            ".ends lif18_v02",
        ]
    )
    return "\n".join([stage_a, aliases, stage_b])


def run_ngspice_deck(
    deck_lines: Iterable[str],
    spinit_cmds: Iterable[str] = ("set ngbehavior=hsa", "set num_threads=4"),
    timeout_s: float = 1800.0,
) -> tuple[str, float]:
    """Run ngspice -b via stdin with temporary HOME .spiceinit for ngbehavior=hsa."""
    import tempfile

    deck_text = "\n".join(deck_lines) + "\n"
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="ngspice_home_") as tmp_home:
        spiceinit = pathlib.Path(tmp_home) / ".spiceinit"
        spiceinit.write_text("\n".join(spinit_cmds) + "\n", encoding="utf-8")
        env = os.environ.copy()
        env["HOME"] = tmp_home
        proc = subprocess.run(
            ["ngspice", "-b"],
            input=deck_text,
            text=True,
            capture_output=True,
            env=env,
            timeout=timeout_s,
        )
    elapsed = time.monotonic() - t0
    combined = proc.stdout + "\n" + proc.stderr
    abort_match = re.search(
        r"(run simulation\(s\) aborted|timestep too small|doAnalyses:|fatal)",
        combined,
        re.I,
    )
    if proc.returncode != 0 or abort_match:
        err_lines = [
            ln
            for ln in combined.splitlines()
            if re.search(
                r"(error|fatal|abort|timestep too small|convergence|matrix|doAnalyses|trouble)",
                ln,
                re.I,
            )
            and not re.match(r"^\s*\+?\s*(vth0|k1|k2|u0|vsat|rdsw|tox)\b", ln, re.I)
        ]
        raise RuntimeError(
            f"ngspice failed (rc={proc.returncode}) after {elapsed:.2f}s:\n"
            + "\n".join(err_lines[:40])
        )
    return combined, elapsed
