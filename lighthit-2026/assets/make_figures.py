#!/usr/bin/env python3
"""Figures of the talk "LightHit: fast and accurate light transport".

Inputs (data/):
  mc-matrix.csv            LightHit / photon MC per event (NTSim report
                           documentation/docs/img/lighthit, photon-mc-matrix,
                           VM, 2026-10-21/22)
  wavelength-quadrature.csv  relative error of the attenuated Cherenkov
                           spectrum for 9, 17, 32, 48 wavelength nodes against
                           a dense reference (same source)
  flash-30m.csv            written by compute_flash.py
Timings (VM with Intel Xeon Gold 5218, one CPU thread per process, 2026-11-27):
LightHit e1e6f2c (after 0.3.0a9) on the r7 glass tables (bundle 183fc71f), one
call of ShowerTransport on the stored steps of the photon-MC matrix events,
Geant4 excluded; the 100 TeV electron streamed through the light sink of
lighthit-g4 (sink 1382 s, the wall time it adds to Geant4, plus 1616 s).
One NTSim photon-MC run per event (experiments/photon_mc.py --run 900, every
photon up to 1 TeV, one photon in ten at 10 TeV), Geant4 included.
Run: python make_figures.py (NumPy + Matplotlib).
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
import numpy as np

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "data", HERE.parent / "media"
BLUE, GOLD, GREEN, RED, VIOLET = "#7cc7ff", "#ffcc8a", "#75ddb8", "#ff9ab0", "#c9a7ff"
INK, MUTED = "#f2f2f2", "#b8c7d1"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 22,
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.edgecolor": MUTED,
    "axes.facecolor": "#000000", "figure.facecolor": "#000000",
    "savefig.facecolor": "#000000", "svg.fonttype": "path",
    "axes.spines.top": False, "axes.spines.right": False,
    "svg.hashsalt": "lighthit-talk-2026",
})


def save(fig, name):
    fig.savefig(OUT / name, metadata={"Date": None}, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


# --- speed -----------------------------------------------------------------
LH_E = np.array([10.0, 100.0, 1000.0, 1.0e4, 1.0e5])   # GeV, electrons
LH_T = np.array([15.9, 43.7, 124.5, 467.4, 1382.0 + 1616.0])   # s, LightHit, measured
MC_E = np.array([10.0, 100.0, 1000.0])
MC_T = np.array([108.6, 955.2, 8836.3])                 # s, one photon-MC run, every photon
MC10_T = 11209.7                                        # s, 10 TeV, one photon in ten (weight 10)
MC_STEPS = {1000.0: 420169, 1.0e4: 4213919}            # charged steps of the two events


def speed():
    # 10 TeV with every photon: per-step part a and per-photon part b from the 1 TeV run
    # (every photon) and the 10 TeV run (one photon in ten, the same number of photons)
    a = (MC10_T - MC_T[-1]) / (MC_STEPS[1.0e4] - MC_STEPS[1000.0])
    photons = MC_T[-1] - a * MC_STEPS[1000.0]
    mc10 = a * MC_STEPS[1.0e4] + 10.0 * photons
    print(f"10 TeV MC, every photon: {mc10:.0f} s (proportional to energy: {10 * MC_T[-1]:.0f} s)")
    e_ext = np.array([1.0e4, 1.0e5])
    mc_ext = MC_T[-1] * e_ext / 1000.0                 # MC above 1 TeV: proportional to energy
    for e, m in zip(MC_E, MC_T):
        print(f"measured ratio at {e:.0f} GeV: {m / LH_T[LH_E == e][0]:.1f}")
    for e, m in zip(e_ext, mc_ext):
        lh = LH_T[LH_E == e][0]
        print(f"{e:.0f} GeV: MC {m / 3600:.3g} h, LightHit {lh / 60:.3g} min, ratio {m / lh:.0f}")

    fig, ax = plt.subplots(figsize=(11, 7.4))
    for t, lab in ((60, "1 minute"), (3600, "1 hour"), (86400, "1 day"), (604800, "1 week")):
        ax.axhline(t, color="#333c44", lw=1.2, zorder=0)
        ax.text(6.5, t * 1.12, lab, color=MUTED, fontsize=18)
    ax.plot(np.r_[MC_E[-1], e_ext], np.r_[MC_T[-1], mc_ext], color=RED, lw=2.5, ls="--")
    ax.plot(MC_E, MC_T, color=RED, lw=3, marker="o", ms=12, label="photon MC, one run")
    ax.plot(LH_E, LH_T, color=BLUE, lw=3, marker="o", ms=12, label="LightHit, expectation")
    ax.plot(e_ext, mc_ext, ls="none", marker="o", ms=12, mfc="none", mec=RED, mew=2.5)
    ax.plot([1.0e4], [MC10_T], ls="none", marker="s", ms=11, mfc="none", mec=RED, mew=2.5,
            label="photon MC, 1 photon in 10")
    for e, m, measured in ((100.0, MC_T[1], True), (1000.0, MC_T[2], True),
                           (1.0e4, mc_ext[0], False), (1.0e5, mc_ext[1], False)):
        lh = LH_T[LH_E == e][0]
        r = m / lh
        txt = f"×{r:.0f}" if measured else f"≈×{float(f'{r:.2g}'):.0f}"
        ax.annotate("", xy=(e, lh * 1.25), xytext=(e, m / 1.25),
                    arrowprops=dict(arrowstyle="<->", color=GOLD, lw=2))
        ax.text(e / 1.2, np.sqrt(m * lh), txt, color=GOLD, fontsize=24, va="center", ha="right",
                fontweight="bold")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(5, 2.5e5); ax.set_ylim(1, 3e6)
    ax.set_xticks([10, 100, 1e3, 1e4, 1e5], ["10 GeV", "100 GeV", "1 TeV", "10 TeV", "100 TeV"])
    ax.set_ylabel("time per event, s (one CPU thread)")
    ax.text(6.5, 2.7e5, "open circles, dashed: MC ∝ energy", color=MUTED, fontsize=18)
    ax.legend(frameon=False, loc="lower right", fontsize=20)
    save(fig, "speed.svg")


# --- agreement with photon MC ------------------------------------------------
def agreement():
    with open(DATA / "mc-matrix.csv") as f:
        rows = list(csv.DictReader(f))
    names = [r["event"].replace(", 80 m outside", ", outside").replace("nu_e", "νe").replace("nu_mu", "νμ").replace("pi+", "π⁺")
             .replace("mu ", "μ ") for r in rows]
    tot = np.array([float(r["ratio_total"]) for r in rows])
    sig = np.array([float(r["sigma_total"]) for r in rows])
    kind = [GREEN if n.startswith("e") else GOLD if n.startswith("π") else
            BLUE if n.startswith("μ") else VIOLET for n in names]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 8.4))
    ax.axvspan(0.97, 1.03, color="#1d2a33", zorder=0)
    ax.axvline(1.0, color=MUTED, lw=1.5)
    for xi, yi, si, ci in zip(tot, y, sig, kind):
        ax.errorbar(xi, yi, xerr=si, fmt="none", ecolor=ci, elinewidth=2.5, capsize=5)
    ax.scatter(tot, y, c=kind, s=110, zorder=3)
    ax.set_yticks(y, names, fontsize=20)
    ax.set_xlim(0.92, 1.08)
    ax.set_xticks([0.95, 1.0, 1.05])
    ax.set_xlabel("LightHit / photon MC, total charge")
    ax.text(1.0, len(rows) - 0.2, "±3 %", color=MUTED, ha="center", fontsize=18)
    ax.tick_params(axis="y", length=0)
    save(fig, "agreement.svg")
    print("agreement range", tot.min().round(3), tot.max().round(3))


# --- wavelength quadrature ------------------------------------------------------
def wavelength():
    d = np.genfromtxt(DATA / "wavelength-quadrature.csv", delimiter=",", names=True)
    fig, ax = plt.subplots(figsize=(9, 6.6))
    ax.axhspan(-1, 1, color="#1d2a33", zorder=0)
    for key, lab, c in (("nodes9", "9", RED), ("nodes17", "17", GOLD),
                        ("nodes32", "32 (used)", GREEN), ("nodes48", "48", BLUE)):
        ax.plot(d["radius_m"], 100 * d[key], color=c, lw=3.5, marker="o", ms=8, label=lab)
    ax.set_xlabel("distance from the source, m")
    ax.set_ylabel("error of the light, %")
    ax.set_xlim(0, 205); ax.set_ylim(-60, 8)
    ax.legend(frameon=False, title="wavelength nodes", fontsize=19, title_fontsize=19,
              loc="lower left")
    save(fig, "wavelength.svg")


# --- flash at 30 m by order ---------------------------------------------------
def flash():
    d = np.loadtxt(DATA / "flash-30m.csv", delimiter=",", skiprows=1)
    edges = np.r_[d[:, 0], d[-1, 1]]
    fig, ax = plt.subplots(figsize=(11, 6.2))
    for i, lab, c in ((2, "0: direct", MUTED), (3, "1: scattered once", BLUE),
                      (4, "≥2: scattered many times", GOLD)):
        ax.stairs(d[:, i], edges, color=c, lw=3.5, label=lab)
    ax.set_yscale("log"); ax.set_ylim(1e-3, 30)
    ax.set_xlim(-20, 200)
    ax.set_xlabel("delay after direct light, ns")
    ax.set_ylabel("expected pe per 5 ns")
    ax.legend(frameon=False, fontsize=20)
    save(fig, "flash.svg")


# --- water length scales --------------------------------------------------------
def scales():
    mu_a, mu_s, g = 0.076, 0.019, 0.9
    items = [("absorption length  1/μa", 1 / mu_a, RED),
             ("scattering length  1/μs", 1 / mu_s, GOLD),
             ("distances source → OM", 300.0, GREEN),
             ("direction forgotten  1/[μs(1−g)]", 1 / (mu_s * (1 - g)), BLUE)]
    fig, ax = plt.subplots(figsize=(13, 4.6))
    for i, (lab, length, c) in enumerate(items[::-1]):
        ax.barh(i, length, color=c, height=0.55)
        txt = "0–300 m" if "distances" in lab else f"{length:.0f} m"
        ax.text(length + 8, i, txt, va="center", fontsize=22, color=c, fontweight="bold")
        ax.text(-10, i, lab, va="center", ha="right", fontsize=21)
    ax.set_xlim(0, 640); ax.set_yticks([]); ax.set_xlabel("m")
    ax.spines["left"].set_visible(False)
    save(fig, "scales.svg")


# --- three kinds of path --------------------------------------------------------
def paths():
    rng = np.random.default_rng(3)
    fig, ax = plt.subplots(figsize=(12, 5.4))
    ax.set_aspect("equal"); ax.axis("off")
    src, om = np.array([0.0, 0.0]), np.array([10.0, 0.0])
    ax.add_patch(Circle(om, 0.55, color=MUTED, zorder=4))
    ax.text(*(om + [0, -1.2]), "OM  ⟨d|", ha="center", fontsize=24)
    ax.plot(*src, marker="*", ms=30, color=GOLD, zorder=4)
    ax.text(*(src + [0, -1.2]), "|q⟩  source", ha="center", fontsize=24)
    ax.annotate("", xy=om - [0.6, 0], xytext=src + [0.3, 0],
                arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=3, mutation_scale=25))
    ax.text(5, 0.35, "0: direct", ha="center", color=MUTED, fontsize=22)
    kink = np.array([4.0, 3.2])
    ax.plot(*np.c_[src, kink, om - [0.4, -0.35]], color=BLUE, lw=3)
    ax.plot(*kink, "o", color=BLUE, ms=10)
    ax.text(3.0, 3.6, "1: one kink", color=BLUE, fontsize=22)
    pts = [src]
    for _ in range(9):
        pts.append(pts[-1] + rng.normal([1.1, -0.45], 0.9))
    pts = np.array(pts + [om + [-0.3, -0.45]])
    pts[1:-1, 1] = -np.abs(pts[1:-1, 1]) - 0.8
    ax.plot(pts[:, 0], pts[:, 1], color=GOLD, lw=3)
    ax.plot(pts[1:-1, 0], pts[1:-1, 1], "o", color=GOLD, ms=8)
    ax.text(5.5, pts[:, 1].min() - 0.9, "≥2: many kinks", color=GOLD, fontsize=22,
            ha="center")
    ax.set_xlim(-1.5, 11.5); ax.set_ylim(pts[:, 1].min() - 1.6, 4.4)
    save(fig, "paths.svg")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    speed(); agreement(); wavelength(); flash(); scales(); paths()
