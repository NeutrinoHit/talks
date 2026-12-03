#!/usr/bin/env python3
"""How much of the light is scattered, by collision order: a flash and a beam.

BaikalWater at 450 nm (mu_a = 0.076 1/m, mu_s = 0.019 1/m, HG g = 0.9,
n_g = 1.3713237), the same water as compute_flash.py. One photon, a point
receiver (fluence, 1/m^2), time-integrated (omega = 0), orders 0, 1 and >=2
(>=2 is the full G minus orders 0 and 1, all higher orders summed).

  data/scattered-distance.csv  isotropic flash, receiver at 0.5-200 m
  data/scattered-beam.csv      a beam along +z; receivers at 30, 60, 100 m and
                               angle theta from the beam (0.3-180 deg); order 0
                               is zero off the beam; the row theta = 0 holds
                               exp(-(mu_a + mu_s) R), the direct light through
                               the sphere of radius R (fluence times area)

Needs lighthit (pip install lighthit).
"""
import warnings
from pathlib import Path

import lighthit as lh
import numpy as np

OUT = Path(__file__).resolve().parent / "data"
MEDIUM = lh.Medium(0.076, 0.019, 0.9, 1.3713237239062512, 450.0,
                   "BaikalWater at 450 nm; HG g=0.9")


def solve(settings, points, direction):
    solver = lh.PointGreenSolver(MEDIUM, settings, angular_backend="numpy",
                                 single_backend="numpy")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # near-forward refinement note
        return solver.solve(np.array([0.0]), points, direction=direction).components[0].real


def main():
    OUT.mkdir(exist_ok=True)
    radius = np.array([0.5, 1, 2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 120, 150, 200.0])
    flash = solve(lh.SolverSettings(96, 0, 8.0, 0.04, 8),
                  np.c_[radius, 0 * radius, 0 * radius], None)
    np.savetxt(OUT / "scattered-distance.csv", np.c_[radius, flash], delimiter=",",
               comments="", header="radius_m,order0,order1,order_ge2")
    theta = np.r_[np.geomspace(0.3, 10, 30, endpoint=False), np.linspace(10, 180, 69)]
    rows = []
    for r in (30.0, 60.0, 100.0):
        t = np.radians(theta)
        beam = solve(lh.SolverSettings(96, 320, 8.0, 0.04, 8),
                     np.c_[r * np.sin(t), 0 * t, r * np.cos(t)], (0.0, 0.0, 1.0))
        rows.append([r, 0.0, np.exp(-(MEDIUM.absorption_per_m + MEDIUM.scattering_per_m) * r), 0.0, 0.0])
        rows += [[r, a, 0.0, *c[1:]] for a, c in zip(theta, beam)]
    np.savetxt(OUT / "scattered-beam.csv", np.array(rows), delimiter=",", comments="",
               header="radius_m,theta_deg,direct_through_sphere,order1,order_ge2")
    print("flash shares, %:")
    for r, c in zip(radius, flash):
        print(f"  {r:5.1f} m", np.round(100 * c / c.sum(), 1))


if __name__ == "__main__":
    main()
