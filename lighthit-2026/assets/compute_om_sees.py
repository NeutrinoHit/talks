#!/usr/bin/env python3
"""What an optical module sees: <d|G of one Baikal-GVD OM on a vertical plane.

The water is homogeneous, so the signal of an OM at x from a source at y
depends on x - y only. One LightHit call with virtual OMs at -y_j (all
looking down, as in Baikal-GVD) and the source at the origin gives the
signal of one OM at the origin from a source at every grid point y_j of the
x-z plane (z up).

Sources:
  cher_PHI  a 2 m piece of a beta = 1 charged track centred on the grid
            point (Cherenkov light of the kernel's wavelength window;
            c0 = 2 pi alpha 1e9 per metre, c2 = -c0), pointing at angle PHI
            in the x-z plane (0 deg: +x, 90 deg: up), with 5 ns bins
            from -10 ns;
  iso       isotropic flash of 1e9 photons at 532 nm (the wavelength of the
            calibration laser) with 5 ns bins; its point-source table at
            532 nm is built once into FLASH_CACHE (cells within 3 m of the
            OM are left out).

    LIGHTHIT_DATA=<bundle> python compute_om_sees.py OUT.npz PART [THREADS] [FLASH_CACHE]

PART is iso or a direction PHI in degrees (one process per part; the
single-scattering work of the shower route runs per OM on one core).

Grids: iso 1.5 m over +-60 m, cher 1 m over +-40 m; cells within 1 m of the
OM (3 m for iso) are left out. Needs lighthit and the data bundle.
"""
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import lighthit as lh
from lighthit.shower import ShowerTransport

out = Path(sys.argv[1])
part = sys.argv[2]
threads = int(sys.argv[3]) if len(sys.argv) > 3 else None
flash_cache = Path(sys.argv[4]) if len(sys.argv) > 4 else out.parent / "flash-cache"
data = Path(os.environ["LIGHTHIT_DATA"])
ALPHA = 7.2973525693e-3                  # fine-structure constant (CODATA 2018)
ANGLES = np.arange(0.0, 360.0, 22.5)
ISO_HALF_M, CHER_HALF_M, ISO_STEP_M, CHER_STEP_M, NEAR_M = 60.0, 40.0, 1.5, 1.0, 1.0
PIECE_M = 2.0
# The track is made SCALE times brighter and the result divided by SCALE: LightHit
# computes time bins only for OMs above threshold_pe (0.01 pe), and one 2 m piece
# gives most cells less than that. The response is linear in the source.
SCALE = float(os.environ.get("OMSEES_SCALE", "1e5"))
CHER_STEP_M = float(os.environ.get("OMSEES_STEP", CHER_STEP_M))
ISO_NEAR_M = 3.0

model = lh.load_model(data / "model" / "bgvd-model.npz")
config = lh.KernelConfig(omega_per_ns=np.linspace(0.0, 1.2, 65),
                         readout_omega_per_ns=np.linspace(0.0, 1.2, 321),
                         relative_time_edges_ns=np.arange(-60.0, 745.0, 5.0),
                         cache_directory=data / "tables" / "rte-cache", cache_policy="require")
kernel = model.kernel(config)
centre = np.asarray(kernel.detector.positions_m).mean(axis=0)


def grid(step, half, near=NEAR_M):
    """Virtual OMs at centre - y for the cells y of the x-z plane."""
    axis = np.arange(-half, half + step / 2, step)
    X, Z = np.meshgrid(axis, axis)                    # rows: z, columns: x
    y = np.column_stack((X.ravel(), np.zeros(X.size), Z.ravel()))
    keep = np.linalg.norm(y, axis=1) > near
    n = int(keep.sum())
    om = replace(kernel.detector.subset(np.zeros(n, int)), positions_m=centre - y[keep],
                 orientations=np.tile([0.0, 0.0, -1.0], (n, 1)),
                 identifiers={"string_id": np.zeros(n, int), "cluster_id": np.zeros(n, int)})
    return axis, keep, om


def store(response, keep, bins=True):
    q = np.full((keep.size, 3), np.nan)
    q[keep] = np.asarray(response.charge_components_pe)
    t0 = np.full(keep.size, np.nan)
    t0[keep] = np.asarray(response.time_origin_ns)
    if not bins:
        return q, None, t0
    b = np.asarray(response.components_pe)
    full = np.full((keep.size,) + b.shape[1:], np.nan)
    full[keep] = b
    return q, full, t0


result = dict(angles_deg=ANGLES, near_m=NEAR_M, piece_m=PIECE_M,
              bin_ns=float(np.diff(config.relative_time_edges_ns)[0]),
              relative_time_edges_ns=np.asarray(config.relative_time_edges_ns))

def piece(direction, length=PIECE_M):
    """A piece of a beta = 1 track centred on the origin of the grid."""
    d = np.asarray(direction, float)[None]
    c0 = np.array([2 * np.pi * ALPHA * 1e9 * length * SCALE])
    return lh.SpectralLightElements(
        start_m=centre - 0.5 * length * d, direction=d, length_m=np.array([length]),
        coefficient0=c0, coefficient2=-c0, beta=np.ones(1), start_ns=np.zeros(1),
        end_ns=np.array([length / 0.299792458]), row_index=np.arange(1), uid=np.arange(1, 2),
        cone_model="spectral")


began = time.perf_counter()
if part == "iso":
    axis, keep, om = grid(ISO_STEP_M, ISO_HALF_M, near=ISO_NEAR_M)
    flash_kernel = lh.TransportKernel(kernel.medium, om, replace(
        kernel.config, cache_directory=flash_cache, cache_policy="build"))
    q, bins, t0 = store(flash_kernel.transport(lh.IsotropicFlash.monochromatic(centre, 1e9, 532.0)), keep)
    result.update(iso_axis_m=axis, iso_charge=q, iso_bins=bins, iso_t0=t0)
else:
    phi = float(part)
    axis, keep, om = grid(CHER_STEP_M, CHER_HALF_M)
    route = ShowerTransport(lh.TransportKernel(kernel.medium, om, kernel.config), threads=threads)
    q, bins, t0 = store(route(piece([np.cos(np.radians(phi)), 0.0, np.sin(np.radians(phi))])), keep)
    q, bins = q / SCALE, bins / SCALE
    edges = np.asarray(config.relative_time_edges_ns)
    first = int(np.searchsorted(edges, -10.0))           # 60 bins of 5 ns from -10 ns
    result.update(cher_axis_m=axis, angle_deg=phi, scale=SCALE, cher_charge=q, cher_t0=t0,
                  cher_bins=bins[:, first:first + 60].astype(np.float32), cher_first_bin=first)
print(part, len(axis), "x", len(axis), round(time.perf_counter() - began, 1), "s, charge",
      np.nansum(q, axis=0), flush=True)
np.savez_compressed(out, **result)
