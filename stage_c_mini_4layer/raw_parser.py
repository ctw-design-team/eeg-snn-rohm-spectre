"""Binary ngspice .raw file reader (double-precision real transient vectors)."""

from __future__ import annotations

import pathlib
import numpy as np


def read_ngspice_raw(path: str | pathlib.Path) -> dict[str, np.ndarray]:
    """Parse an ngspice binary .raw file into {var_name: 1D float64 numpy array}."""
    data = pathlib.Path(path).read_bytes()
    marker = b"\nBinary:\n"
    idx = data.find(marker)
    if idx < 0:
        marker = b"\r\nBinary:\r\n"
        idx = data.find(marker)
    if idx < 0:
        raise ValueError("Binary marker not found in raw file")

    header = data[:idx].decode("utf-8", errors="replace")
    payload = data[idx + len(marker) :]

    n_vars = 0
    n_pts = 0
    flags = ""
    var_names: list[str] = []
    in_vars = False
    for line in header.splitlines():
        low = line.strip().lower()
        if low.startswith("no. variables:"):
            n_vars = int(line.split(":", 1)[1].strip())
        elif low.startswith("no. points:"):
            n_pts = int(line.split(":", 1)[1].strip())
        elif low.startswith("flags:"):
            flags = low.split(":", 1)[1].strip()
        elif low.startswith("variables:"):
            in_vars = True
        elif in_vars:
            parts = line.strip().split()
            if len(parts) >= 2 and parts[0].isdigit():
                var_names.append(parts[1].lower())

    if "complex" in flags:
        raise ValueError(f"Expected real transient rawfile, got flags={flags}")
    if len(var_names) != n_vars:
        raise ValueError(f"Header var count mismatch: {len(var_names)} vs {n_vars}")

    arr = np.frombuffer(payload, dtype="<f8", count=n_pts * n_vars).reshape(n_pts, n_vars)
    return {name: arr[:, i].copy() for i, name in enumerate(var_names)}
