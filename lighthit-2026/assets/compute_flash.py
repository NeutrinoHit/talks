#!/usr/bin/env python3
"""Expected signal of an isotropic flash 30 m away, split by collision order.

Same calculation as the practice example of lecture 3 of the course
"Light propagation in media" (rte_lectures/examples/03_flash.py): BaikalWater
at 450 nm (mu_a = 0.076 1/m, mu_s = 0.019 1/m, HG g = 0.9, n_g = 1.3713237),
1e8 photons, an idealised isotropic receiver of 0.13 m^2 with efficiency 0.20.
Writes data/flash-30m.csv. Needs lighthit (pip install lighthit).
"""
from pathlib import Path

import lighthit as lh
import numpy as np

OUT = Path(__file__).resolve().parent / "data"


def main():
    medium = lh.Medium(0.076, 0.019, 0.9, 1.3713237239062512, 450.0,
                       "BaikalWater at 450 nm; HG g=0.9")
    settings = lh.SolverSettings(scattering_degree=64, spatial_degree=0,
                                 k_max_per_m=8.0, k_panel_per_m=0.04, k_order=8)
    solver = lh.PointGreenSolver(medium, settings, angular_backend="numpy",
                                 single_backend="numpy")
    result = solver.solve(np.linspace(0, 1.2, 321), [[30.0, 0, 0]], direction=None,
                          photons=1e8)
    front = float(result.front_time_ns[0])
    edges = front + np.arange(-20.0, 405.0, 5.0)
    bins = result.readout(edges, sigma_ns=0.0).components[0] * 0.13 * 0.20
    charge = result.components[0, 0].real * 0.13 * 0.20
    OUT.mkdir(exist_ok=True)
    np.savetxt(OUT / "flash-30m.csv",
               np.column_stack((edges[:-1] - front, edges[1:] - front, bins)),
               delimiter=",", comments="",
               header="delay_left_ns,delay_right_ns,pe_order0,pe_order1,pe_ge2")
    print("charge per order, pe:", np.round(charge, 2))


if __name__ == "__main__":
    main()
