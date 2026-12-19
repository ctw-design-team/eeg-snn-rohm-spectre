# V0.4 RTL and locked-checkpoint behavioral sign-off

Baseline commit: `40f39c1299e08ea218c83289b1c8bd50cefe8f46`.

## Behavioral verification

**PASS.** Forward-only verification of the supplied W23/W34 checkpoint
achieved at least 80% on all five PVT corners and all three FF retention
points, with 100% VALID. The checkpoint SHA-256 is
`f00c38098d4a13d2d0b08b249264ac12bef4f37c1238701945fc308235ab16f6`.

The verifier loads the original V0.2 W12 and the corner-specific locked
W23/W34. It uses the baseline seed 926031 split (1,257 Train, 180 Validation,
360 Test), eight input planes of 30 bursts, and the unchanged Spectre
calibration. Verification scores Validation and Test without fitting or
selecting weights. Nominal FF is evaluated once and reused at zero drift.

| PVT | Validation accuracy | Test accuracy | Correct / 360 | Test TIE | Unique correct / 360 | VALID |
|---|---:|---:|---:|---:|---:|---:|
| TT | 84.44% | 81.11% | 292 | 1.94% | 290 | 100% |
| SS | 85.56% | 80.28% | 289 | 4.44% | 280 | 100% |
| FF | 83.89% | 84.17% | 303 | 5.28% | 293 | 100% |
| SF | 84.44% | 82.78% | 298 | 3.61% | 292 | 100% |
| FS | 86.67% | 81.39% | 293 | 2.50% | 290 | 100% |

Mean Test Accuracy **81.94%** (mean of the unrounded results).

### FF retention

The sweep uses the V0.4 runner's W34 convention,
`clip(W34 + ΔV / (VW_MAX - VW_MIN), 0.005, 0.995)`.

| W34 shift | Test accuracy | Correct / 360 | TIE | VALID |
|---:|---:|---:|---:|---:|
| -417.3 µV | 81.39% | 293 | 3.89% | 100% |
| +0.0 µV | 84.17% | 303 | 5.28% | 100% |
| +417.3 µV | 81.39% | 293 | 2.78% | 100% |

The nominal corner counts match the supplied reference. At −417.3 µV the
forward check measures 293/360, versus 295/360 in the original report.

### Retraining and solver versions

Retraining can change the logistic W23 preset and the subsequent W34
trajectory. The project reported L-BFGS-B differences with SciPy 1.15.2
and scikit-learn 1.9.1. The sign-off command below bypasses that fit and
verifies the locked weights. This execution used NumPy 2.3.5, SciPy 1.17.0,
scikit-learn 1.8.0, and Numba 0.68.1.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 behavioral/ctw_snn_5pvt_v04.py   --verify-ckpt behavioral/v04_5pvt_checkpoints.npz --workers 2   --out-json /tmp/v04-ckpt-results.json
```

## RTL

Icarus Verilog 11.0: **8/8 PASS, 0 errors**. Testbench coverage includes
accumulation across frames, saturation/overflow retention, rejection
of busy or malformed CLR_CNT, idle clear, and legacy clear-on-START.

| Yosys 0.23 (`synth -noabc`) | Baseline | V0.4 |
|---|---:|---:|
| Flip-flops | 665 | 666 |
| Cells | 4,108 | 4,238 |
| Latches | 0 | 0 |
| `check -assert` problems | 0 | 0 |
| `ltp -noff` levels before ABC | 90 | 91 |

```sh
iverilog -g2001 -Wall -o /tmp/sim_v04 rtl/ctw_snn_ctrl_144.v rtl/tb_ctw_snn_ctrl_144.v
vvp /tmp/sim_v04
yosys -p 'read_verilog rtl/ctw_snn_ctrl_144.v; hierarchy -check -top ctw_snn_ctrl_144; synth -top ctw_snn_ctrl_144 -noabc; check -assert; stat; ltp -noff'
```
