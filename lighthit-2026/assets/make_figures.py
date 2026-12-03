#!/usr/bin/env python3
"""Figures of the talk "LightHit: fast and accurate light transport".

Inputs (data/):
  mc-matrix.csv            LightHit / photon MC per event: LightHit e1e6f2c (muon
                           events: 651ab52, muon secondaries in 100 m pieces) on the
                           r7 glass tables (VM, 2026-11-27) against the 4-32
                           photon-MC runs of 2026-10-21/22 on the same Geant4 steps
                           (LightHit experiments/harness/cases_mcmatrix.py)
  om-sees-shells.csv       the flash map of compute_om_sees.py (OM looking down,
                           532 nm, r7 tables) summed over spherical shells and
                           5 ns of delay (viewers/build_viewers.py shells)
  light-origin.csv         share of the emitted Cherenkov light and of the
                           photon-MC charge by the origin of the emitting particle,
                           one Geant4 event per row (LightHit
                           experiments/light_origin.py, run 900, 2026-11-27)
  wavelength-quadrature.csv  relative error of the attenuated Cherenkov
                           spectrum for 9, 17, 32, 48 wavelength nodes against
                           a dense reference (same source)
  flash-30m.csv            written by compute_flash.py
  scattered-distance.csv,  written by compute_scattered.py (flash at 5-200 m;
  scattered-beam.csv       a beam, 30/60/100 m from the source)
  baikal-energy.json       energy fitted with a direct-light-only model on the full
                           LightHit charges of cluster 1 of Baikal-GVD (288 OMs; LightHit
                           dd5ebe9, glass tables, 2026-12-01). Cascades: the Geant4
                           100 GeV electron of LightHit experiments/inputs placed at 640
                           points 0-250 m from the cluster axis with isotropic directions,
                           charges scaled to E; hits above 1.5 pe, Nhit > 11
                           (arXiv:2309.17070); k = sum of all orders / sum of order 0 over
                           the hit OMs (Poisson maximum likelihood of a model E a_i);
                           weights proportional to the volume. Tracks: the Geant4 10 TeV
                           muon flying upward at 30 deg past the cluster at 7 impact
                           distances, light per metre L_c + Y b(E) E with b(E) E the
                           radiative loss of the PDG water table (muE_water_liquid, 2024),
                           at least 4 OMs above 1.5 pe; eps = L_c / (Y b(E)).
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
import matplotlib.ticker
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
    names = [r["event"].replace(", 80 m outside", ", outside").replace("nu_e CC", "νe CC 100 GeV").replace("nu_mu CC", "νμ CC 1 TeV").replace("pi+", "π⁺")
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


# --- scattered light: a flash at all distances, a beam off its axis ------------
def scattered_distance():
    d = np.loadtxt(DATA / "scattered-distance.csv", delimiter=",", skiprows=1)
    r, share = d[:, 0], 100 * d[:, 1:] / d[:, 1:].sum(axis=1, keepdims=True)
    # at the flash all the light is direct: the scattered share grows as 1 - exp(-mu_s r)
    r, share = np.r_[0.0, r], np.vstack([[100.0, 0.0, 0.0], share])
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.stackplot(r, share.T, colors=[MUTED, BLUE, GOLD], alpha=0.9)
    for x, y, txt in ((22, 30, "0: direct"), (75, 55, "1: once"), (150, 82, "≥2: many times")):
        ax.text(x, y, txt, ha="center", va="center", color="#000000", fontsize=24, fontweight="bold")
    ax.set_xlim(r[0], r[-1]); ax.set_ylim(0, 100)
    ax.set_xlabel("distance from an isotropic flash, m")
    ax.set_ylabel("share of the light, %")
    save(fig, "scattered-distance.svg")


def scattered_beam():
    """Light through a sphere of radius R around a beam: the scalar fluence times the
    area 2 pi R^2 sin(theta) d(theta) of the sphere. The whole sphere is normalised to
    4 pi R^2 times the fluence of an isotropic flash at R (the beam averaged over its
    direction), which also holds the order-1 light within 0.3 deg of the beam."""
    d = np.loadtxt(DATA / "scattered-beam.csv", delimiter=",", skiprows=1)
    flash = np.loadtxt(DATA / "scattered-distance.csv", delimiter=",", skiprows=1)
    fig, ax = plt.subplots(figsize=(12, 6.4))
    grid = np.geomspace(1, 90, 200)
    for radius, c in ((30.0, GREEN), (60.0, BLUE), (100.0, GOLD)):
        rows = d[(d[:, 0] == radius) & (d[:, 1] > 0)]
        t = np.radians(rows[:, 1])
        dens = np.clip(rows[:, 3] + rows[:, 4], 0, None) * 2 * np.pi * radius**2 * np.sin(t)
        piece = 0.5 * (dens[1:] + dens[:-1]) * np.diff(t)          # trapezoids
        beyond = np.r_[np.cumsum(piece[::-1])[::-1], 0.0]           # light beyond each node
        total = 4 * np.pi * radius**2 * flash[flash[:, 0] == radius, 1:].sum()
        tail = np.interp(np.radians(grid), t, beyond)
        ax.plot(grid, 100 * tail / total, color=c, lw=4, label=f"{radius:.0f} m from the source")
    ax.set_xscale("log"); ax.set_xlim(1, 90); ax.set_ylim(0, 80)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}°"))
    ax.set_xticks([1, 2, 5, 10, 20, 45, 90])
    ax.set_xlabel("angle from the beam")
    ax.set_ylabel("light farther from the beam, %")
    ax.legend(frameon=False, fontsize=22)
    save(fig, "scattered-beam.svg")


def beam_sketch():
    """How the angle from the beam is counted: a sphere of radius R around the source."""
    from matplotlib.patches import Arc
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    ax.set_aspect("equal"); ax.axis("off")
    th = np.radians(40)
    ax.add_patch(Arc((0, 0), 2, 2, theta1=0, theta2=360, color=MUTED, lw=2, ls=(0, (4, 4))))
    ax.add_patch(Arc((0, 0), 2, 2, theta1=40, theta2=320, color=BLUE, lw=7))
    ax.annotate("", xy=(1.55, 0), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=4, mutation_scale=30))
    ax.text(1.42, 0.12, "beam", color=GOLD, fontsize=24, ha="center")
    ax.plot([0, np.cos(th)], [0, np.sin(th)], color=INK, lw=2.5)
    ax.text(0.40 * np.cos(th) - 0.06, 0.40 * np.sin(th) + 0.09, "$R$", fontsize=26, ha="center")
    ax.add_patch(Arc((0, 0), 0.75, 0.75, theta1=0, theta2=40, color=INK, lw=2.5))
    ax.text(0.47, 0.15, "θ", fontsize=28, ha="left", va="center")
    ax.plot(0, 0, marker="*", ms=26, color=GOLD, zorder=5)
    ax.text(-0.5, 1.12, "light farther than θ", color=BLUE, fontsize=24, ha="center")
    ax.set_xlim(-1.25, 1.75); ax.set_ylim(-1.15, 1.35)
    save(fig, "beam-sketch.svg")


PHASE_INDEX_450 = 1.3413   # phase index of the r7 bundle's water at 450 nm (SpectralMedium.sample)
EVENT_STYLE = (("laser", "laser, 532 nm", "#5a5a5a"), ("electron-1TeV", "e 1 TeV", GREEN),
               ("pion-1TeV", "π⁺ 1 TeV", VIOLET), ("muon-1TeV-check", "μ 1 TeV", BLUE),
               ("numu-cc", "νμ CC 1 TeV", RED))


def _viewer_payload():
    import json, re
    page = (OUT / "events-viewer.html").read_text()
    return json.loads(re.search(r'<script id="result" type="application/json">(.*?)</script>',
                                page, re.S).group(1))


def _direct_path(source, om):
    """Length of the direct light path from a source of the viewer to each OM, m."""
    p0 = np.asarray(source["position_m"], float)
    v = om - p0
    if source.get("shape") != "track":
        return np.linalg.norm(v, axis=1)
    u = np.asarray(source["direction"], float)
    s = np.asarray(source["timing"]["s_m"], float)
    along = v @ u
    inside = (along > s.min()) & (along < s.max())
    rho = np.linalg.norm(v - np.outer(along, u), axis=1)
    sin_c = np.sqrt(1 - PHASE_INDEX_450**-2)
    end = np.linalg.norm(v - np.outer(np.clip(along, s.min(), s.max()), u), axis=1)
    return np.where(inside, rho / sin_c, end)            # the Cherenkov cone reaches the OM


def scattered_events():
    d = _viewer_payload()
    om = np.asarray(d["detector"]["positions_m"], float)
    events = {e["event_id"]: e for e in d["events"]}
    fig, ax = plt.subplots(figsize=(12, 6.4))
    for event_id, label, color in EVENT_STYLE:
        e = events[event_id]
        charge = np.asarray(e["charge_components"], float)
        q = charge.sum(axis=1)
        lit = q > 0.1
        path = np.min([_direct_path(src, om) for src in e["sources"]], axis=0)
        share = 100 * (charge[:, 1] + charge[:, 2]) / np.where(q > 0, q, 1)
        size = 18 if event_id == "laser" else 50 + 70 * np.log10(1 + q[lit])
        ax.scatter(path[lit], share[lit], s=size, color=color, label=label, edgecolors="none")
    flash = np.loadtxt(DATA / "scattered-distance.csv", delimiter=",", skiprows=1)
    ax.plot(flash[:, 0], 100 * flash[:, 2:].sum(axis=1) / flash[:, 1:].sum(axis=1),
            color=GOLD, lw=4, label="flash, 450 nm")
    ax.set_xlim(0, 300); ax.set_ylim(0, 100)
    ax.set_xlabel("path of the direct light to the OM, m")
    ax.set_ylabel("scattered light in the OM, %")
    ax.legend(frameon=False, fontsize=19, loc="lower right", markerscale=1.3)
    save(fig, "scattered-events.svg")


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

# --- who emits the light: sketches ---------------------------------------------
TEAL, PALE = "#8fe3e3", "#a9c4a0"


def _cascade(ax, start, angle, length, color, rng, depth=4, lw=2.2, ls="-"):
    """A schematic branching cascade: each piece splits into two thinner ones."""
    end = start + length * np.array([np.cos(angle), np.sin(angle)])
    ax.plot(*np.c_[start, end], color=color, lw=lw, ls=ls, solid_capstyle="round")
    if depth > 0:
        for side in (-1, 1):
            _cascade(ax, end, angle + side * rng.uniform(0.12, 0.35), length * rng.uniform(0.55, 0.75),
                     color, rng, depth - 1, max(lw * 0.75, 0.8))
    return end


def processes():
    rng = np.random.default_rng(5)
    fig, ax = plt.subplots(figsize=(13, 5.6))
    ax.set_aspect("equal"); ax.axis("off")
    ax.annotate("", xy=(13.4, 0), xytext=(-0.3, 0),
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=4, mutation_scale=30))
    ax.text(-0.3, 0.35, "μ", color=BLUE, fontsize=30, fontweight="bold")
    for x in rng.uniform(0.3, 12.8, 70):                  # soft knock-on electrons
        a = rng.choice([-1, 1]) * rng.uniform(0.5, 1.3)
        l = rng.uniform(0.12, 0.45)
        ax.plot([x, x + l * np.cos(a)], [0, l * np.sin(a)], color=PALE, lw=1.6)
    ax.text(0.6, -1.0, "δ electrons < 0.1 GeV:\na thin halo", color=PALE, fontsize=19, va="top")
    _cascade(ax, np.array([3.6, 0.0]), 0.6, 1.0, GREEN, rng, depth=2)
    ax.text(3.2, 1.9, "δ electron ≥ 0.1 GeV", color=GREEN, fontsize=19)
    _cascade(ax, np.array([6.4, 0.0]), -0.18, 1.3, GOLD, rng, depth=4)
    ax.text(6.0, -1.9, "e⁺e⁻ pair", color=GOLD, fontsize=19)
    g = np.array([9.0, 0.0]); g2 = g + [1.5, 0.45]
    ax.plot(*np.c_[g, g2], color=RED, lw=2.2, ls=(0, (4, 3)))
    _cascade(ax, g2, 0.2, 0.9, RED, rng, depth=3)
    ax.text(8.6, 1.7, "bremsstrahlung γ", color=RED, fontsize=19)
    h = np.array([11.6, 0.0])
    for a in (-0.9, -0.5, -0.2):
        ax.plot(*np.c_[h, h + 0.9 * np.array([np.cos(a), np.sin(a)])], color=VIOLET, lw=2.2)
    ax.plot(*np.c_[h, h + [0.5, -1.3]], color=VIOLET, lw=2, ls=":")
    ax.text(10.6, -2.0, "photonuclear", color=VIOLET, fontsize=19)
    ax.set_xlim(-0.6, 14.0); ax.set_ylim(-2.4, 2.4)
    save(fig, "process-muon.svg")

    rng = np.random.default_rng(11)
    fig, ax = plt.subplots(figsize=(13, 6.2))
    ax.set_aspect("equal"); ax.axis("off")
    v = np.array([1.6, 0.0])
    ax.plot([-0.4, v[0]], [0, 0], color=GOLD, lw=3.5)
    ax.text(-0.4, 0.3, "π⁺", color=GOLD, fontsize=28, fontweight="bold")
    ax.plot(*v, "o", color=INK, ms=11, zorder=5)
    for a, l in ((0.0, 5.6), (-0.13, 3.9)):              # charged pions: on to the next interactions
        e = v + l * np.array([np.cos(a), np.sin(a)])
        ax.plot(*np.c_[v, e], color=GOLD, lw=3)
        ax.plot(*e, "o", color=INK, ms=8, zorder=5)
        for b in (0.12, -0.15):
            ax.plot(*np.c_[e, e + 1.5 * np.array([np.cos(a + b), np.sin(a + b)])], color=GOLD, lw=2)
    ax.text(8.8, -0.15, "charged\npions", color=GOLD, fontsize=19, va="center")
    p0 = v + [0.5, 0.15]                                  # pi0 -> gamma gamma -> EM cascades
    ax.plot(*np.c_[v, p0], color=GREEN, lw=3)
    for a in (0.42, 0.22):
        g = p0 + 1.3 * np.array([np.cos(a), np.sin(a)])
        ax.plot(*np.c_[p0, g], color=GREEN, lw=2, ls=(0, (4, 3)))
        _cascade(ax, g, a - 0.12, 1.0, GREEN, rng, depth=3)
    ax.text(3.2, 2.55, "π⁰ → γγ → e⁺e⁻ cascades", color=GREEN, fontsize=19)
    et = v + [0.15, 0.4]                                  # eta -> gamma gamma
    ax.plot(*np.c_[v, et], color=TEAL, lw=3)
    for a in (1.05, 1.3):
        g = et + 0.8 * np.array([np.cos(a), np.sin(a)])
        ax.plot(*np.c_[et, g], color=TEAL, lw=2, ls=(0, (4, 3)))
        _cascade(ax, g, a - 0.05, 0.6, TEAL, rng, depth=2)
    ax.text(-0.5, 2.55, "η, other decays", color=TEAL, fontsize=19)
    ax.plot(*np.c_[v, v + [-0.35, -0.9]], color=RED, lw=4)          # protons
    ax.text(-0.5, -1.45, "protons", color=RED, fontsize=19)
    n = [v]                                               # neutrons: wander, are captured
    for _ in range(5):
        n.append(n[-1] + rng.normal([0.55, -0.38], 0.2))
    n = np.array(n)
    ax.plot(n[:, 0], n[:, 1], color=VIOLET, lw=2.4, ls=":")
    c = n[-1]
    ax.plot(*c, marker="*", ms=20, color=VIOLET)
    g = c + [0.9, -0.35]
    ax.plot(*np.c_[c, g], color=VIOLET, lw=2, ls=(0, (4, 3)))
    ax.plot(*np.c_[g, g + [0.35, -0.12]], color=VIOLET, lw=2.4)
    ax.text(c[0] + 1.5, c[1] - 0.35, "neutron capture γ", color=VIOLET, fontsize=19, va="center")
    ax.set_xlim(-0.6, 10.6); ax.set_ylim(-3.2, 3.0)
    save(fig, "process-hadron.svg")


# --- who emits the light: shares ----------------------------------------------------
LILAC, SLATE = "#e3d1ff", "#6c7a86"
MU_EVENTS = [("muon-100GeV", "μ 100 GeV"), ("muon-1TeV-check", "μ 1 TeV"), ("muon-10TeV", "μ 10 TeV")]
HAD_EVENTS = [("pion-10GeV", "π⁺ 10 GeV"), ("pion-100GeV", "π⁺ 100 GeV"), ("pion-1TeV", "π⁺ 1 TeV"),
              ("nue-cc", "νe CC 100 GeV"), ("numu-cc", "νμ CC 1 TeV")]
E_EVENTS = [("electron-10GeV", "e 10 GeV"), ("electron-100GeV", "e 100 GeV"),
            ("electron-1TeV", "e 1 TeV"), ("electron-10TeV", "e 10 TeV")]
MUON_CHAIN = ["muons", "muon decay electrons", "muon: delta electrons", "muon: pair production",
              "muon: bremsstrahlung", "muon: other EM"]
ORIGIN_GROUPS = {
    "muon": ("family", [("muon itself", BLUE, ["primary itself"]),
                        ("δ electrons < 0.1 GeV", PALE, ["muIoni, delta < 0.1 GeV"]),
                        ("δ electrons ≥ 0.1 GeV", GREEN, ["muIoni, delta >= 0.1 GeV"]),
                        ("e⁺e⁻ pairs", GOLD, ["muPairProd"]),
                        ("bremsstrahlung", RED, ["muBrems"]),
                        ("photonuclear", VIOLET, ["muonNuclea"])]),
    "hadron": ("origin", [("π⁰ → γγ", GREEN, ["pi0 -> gamma gamma"]),
                          ("η, other decays", TEAL, ["eta and other meson decays"]),
                          ("electron of νe CC", BLUE, ["EM cascade of the primary"]),
                          ("muon of νμ CC, muons", "#4f8fd0", MUON_CHAIN),
                          ("charged pions", GOLD, ["charged pions"]),
                          ("protons", RED, ["protons"]),
                          ("δ electrons of hadrons", PALE, ["delta electrons of hadrons"]),
                          ("neutrons", VIOLET, ["neutron capture gamma", "neutron interactions"])]),
    "electron": ("creator", [("e⁺e⁻ of γ conversion", GOLD, ["conv"]),
                             ("Compton electrons", GREEN, ["compt"]),
                             ("δ electrons", BLUE, ["eIoni"]),
                             ("the primary electron", INK, ["primary"])]),
}


def _origin_table():
    rows = list(csv.DictReader(open(DATA / "light-origin.csv")))
    table = {}
    for r in rows:
        table.setdefault((r["event"], r["view"]), {})[r["category"]] = (
            float(r["emitted_share"]), float(r["detected_share"]), float(r["detected_sigma"]))
    return table


def _origin_shares(table, event, kind):
    view, groups = ORIGIN_GROUPS[kind]
    cats = dict(table[(event, view)])
    if kind == "hadron" and event.startswith("pion"):
        cats["charged pions"] = tuple(a + b for a, b in zip(cats.get("charged pions", (0, 0, 0)),
                                                             cats.pop("primary itself", (0, 0, 0))))
    if kind == "hadron" and event == "numu-cc":
        cats["muons"] = tuple(a + b for a, b in zip(cats.get("muons", (0, 0, 0)),
                                                     cats.pop("primary itself", (0, 0, 0))))
    out = []
    for label, color, keys in groups:
        e = sum(cats.get(k, (0, 0, 0))[0] for k in keys)
        d = sum(cats.get(k, (0, 0, 0))[1] for k in keys)
        out.append((label, color, e, d))
    rest_e = 1 - sum(o[2] for o in out); rest_d = 1 - sum(o[3] for o in out)
    out.append(("other", SLATE, max(rest_e, 0), max(rest_d, 0)))
    return out


def origins():
    table = _origin_table()
    for kind, events, name in (("muon", MU_EVENTS, "origin-muon.svg"),
                               ("hadron", HAD_EVENTS, "origin-hadron.svg"),
                               ("electron", E_EVENTS, "origin-electron.svg")):
        events = [(e, l) for e, l in events if (e, ORIGIN_GROUPS[kind][0]) in table]
        fig, ax = plt.subplots(figsize=(11, 1.7 * len(events) + 0.9))
        ticks, labels = [], []
        for i, (event, label) in enumerate(events):
            y0 = -i * 1.35
            shares = _origin_shares(table, event, kind)
            for row, (y, which, alpha) in enumerate(((y0, 2, 1.0), (y0 - 0.48, 3, 1.0))):
                left = 0.0
                for cat, color, *v in shares:
                    w = 100 * v[which - 2]
                    ax.barh(y, w, left=left, height=0.44, color=color, alpha=alpha, lw=0)
                    if w >= 7:
                        ax.text(left + w / 2, y, f"{w:.0f}", ha="center", va="center", color="#000000",
                                fontsize=25, fontweight="bold")
                    left += w
            ticks += [y0, y0 - 0.48]; labels += [f"{label}  light", "MC pe"]
        ax.set_yticks(ticks, labels, fontsize=28)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, 100); ax.set_xlabel("share, %", fontsize=26)
        ax.tick_params(axis="x", labelsize=24)
        ax.spines["left"].set_visible(False)
        handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, c, *_ in _origin_shares(table, events[0][0], kind)]
        names = [n for n, *_ in _origin_shares(table, events[0][0], kind)]
        ax.legend(handles, names, frameon=False, fontsize=27, ncol=1, loc="center left",
                  bbox_to_anchor=(1.01, 0.5), handlelength=1.2)
        save(fig, name)


# --- what an OM sees: distance and delay -------------------------------------------------
def om_sees_shells():
    rows = np.loadtxt(DATA / "om-sees-shells.csv", delimiter=",", skiprows=2)
    r0, r1, u0, u1 = rows[:, 0], rows[:, 1], rows[:, 2], rows[:, 3]
    pe = rows[:, 4:]
    r_edges, u_edges = np.unique(np.r_[r0, r1]), np.unique(np.r_[u0, u1])
    nr, nu = len(r_edges) - 1, len(u_edges) - 1
    grid = pe.reshape(nr, nu, 3)
    fig, (left, right) = plt.subplots(1, 2, figsize=(17, 6.4), gridspec_kw={"width_ratios": [1, 1.15]})
    centres = 0.5 * (r_edges[1:] + r_edges[:-1])
    for k, (label, color) in enumerate((("direct", BLUE), ("once scattered", GOLD), ("≥2", VIOLET))):
        left.plot(centres, grid[:, :, k].sum(axis=1), color=color, lw=4, label=label)
    left.set_yscale("log")
    left.set_xlim(0, 60)
    left.set_xlabel("distance to the OM, m", fontsize=26)
    left.set_ylabel("pe per m", fontsize=26)
    left.tick_params(labelsize=22)
    left.legend(frameon=False, fontsize=24, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3,
                handlelength=1.2, columnspacing=1.0)
    scattered = grid[:, :, 1] + grid[:, :, 2]
    for r_mid, color in ((10.5, GREEN), (31.5, GOLD), (49.5, RED)):
        i = int(np.argmin(np.abs(centres - r_mid)))
        later = scattered[i, ::-1].cumsum()[::-1] / scattered[i].sum()
        u, share = u_edges[1:-1], later[1:]
        keep = share > 0
        right.plot(u[keep], share[keep], color=color, lw=4,
                   label=f"{r_edges[i]:.0f}–{r_edges[i + 1]:.0f} m")
    right.set_yscale("log")
    right.set_xlim(0, 30); right.set_ylim(5e-3, 0.3)
    right.set_xlabel("delay after direct light, ns", fontsize=26)
    right.set_ylabel("scattered light arriving later", fontsize=26)
    right.tick_params(labelsize=22)
    right.legend(frameon=False, fontsize=24, loc="lower left")
    fig.tight_layout()
    save(fig, "om-sees-shells.svg")
    total = grid.sum(axis=(0, 1)) * np.diff(r_edges)[0]
    print("om-sees shells: pe per photon per m^3 by order", np.round(total, 4))


# --- scattering g^l and the free tail above L ----------------------------------
def scattering_tail():
    """Henyey-Greenstein eigenvalues g^l (g = 0.9) and the scattering degree
    L = 96 of the LightHit r7 glass tables (kernel_settings.scattering_degree of
    shower-data.json and muon-data.json; docs/build-receiver-bundle.md)."""
    g, L, top = 0.9, 96, 156
    ell = np.arange(top + 1)
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.axvspan(L + 0.5, top + 0.9, color=BLUE, alpha=0.12, lw=0)
    ax.bar(ell[:L + 1], g ** ell[:L + 1], width=0.72, color=GOLD)
    ax.bar(ell[L + 1:], g ** ell[L + 1:], width=0.72, color=MUTED, alpha=0.35)
    ax.axvline(L + 0.5, color=BLUE, lw=3)
    ax.text(L / 2, 1.06, "scattering kept", ha="center", color=GOLD, fontsize=26,
            fontweight="bold")
    ax.text((L + top) / 2 + 1.5, 1.02, "only flight:\nsolved exactly", ha="center",
            va="center", color=BLUE, fontsize=26, fontweight="bold")
    mant, expo = f"{g ** L:.0e}".split("e")
    ax.annotate(f"$g^{{{L}}}={mant}\\cdot10^{{{int(expo)}}}$", xy=(L, g ** L), xytext=(L - 52, 0.42),
                fontsize=26, color=INK,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=2, mutation_scale=22))
    ax.text(L + 2, 0.62, f"L = {L}", ha="left", color=BLUE, fontsize=26,
            fontweight="bold")
    ax.set_xlim(-0.9, top + 0.9); ax.set_ylim(0, 1.18)
    ax.set_xlabel("harmonic ℓ", fontsize=26)
    ax.set_ylabel("$g^\\ell$,  g = 0.9", fontsize=26)
    ax.tick_params(labelsize=22)
    save(fig, "scattering-tail.svg")


def mc_cost():
    """One NTSim photon-MC run of an electron, one CPU thread (MC_E, MC_T):
    ten times the energy, about ten times the time."""
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    x = np.arange(len(MC_E))
    labels = ["109 s", "955 s", "2.5 h"]
    ax.bar(x, MC_T, width=0.5, color=RED, alpha=0.85)
    for xi, t, lab in zip(x, MC_T, labels):
        ax.text(xi, t * 1.2, lab, ha="center", va="bottom", fontsize=30, fontweight="bold", color=INK)
    for i in range(len(x) - 1):
        r = MC_T[i + 1] / MC_T[i]
        y0, y1 = MC_T[i] * 3.6, MC_T[i + 1] * 3.6
        ax.annotate("", xy=(x[i + 1] - 0.12, y1), xytext=(x[i] + 0.12, y0),
                    arrowprops=dict(arrowstyle="->", color=GOLD, lw=3,
                                    connectionstyle="arc3,rad=-0.3"))
        ax.text(x[i] + 0.38, np.sqrt(y0 * y1) * 2.6, f"×{r:.1f}", ha="center",
                color=GOLD, fontsize=30, fontweight="bold")
    ax.set_yscale("log"); ax.set_ylim(40, 4e5)
    ax.yaxis.set_major_locator(matplotlib.ticker.NullLocator())
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.spines["left"].set_visible(False)
    ax.set_xlim(-0.45, 2.45)
    ax.set_xticks(x, ["10 GeV", "100 GeV", "1 TeV"], fontsize=28)
    ax.tick_params(axis="x", length=0, pad=10)
    ax.set_xlabel("electron energy: ×10 per step", fontsize=26, labelpad=12)
    save(fig, "mc-cost.svg")

# --- energy from a direct-light-only fit ---------------------------------------
def _baikal_energy():
    import json
    return json.loads((DATA / "baikal-energy.json").read_text())


def energy_cascades():
    d = _baikal_energy()["cascades"]
    rho = np.asarray(d["rho_m"], float)
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.axvspan(0, 60, color="#1c2a33", zorder=0)
    ax.text(30, 6.55, "inside the cluster", ha="center", color=MUTED, fontsize=21)
    for key, label, color in (("k_10TeV", "10 TeV", GREEN), ("k_100TeV", "100 TeV", BLUE),
                              ("k_1000TeV", "1 PeV", RED)):
        k = np.array([np.nan if v is None else v for v in d[key]], float)
        ax.scatter(rho, k, s=34, color=color, alpha=0.75, edgecolors="none", label=label)
    ax.set_xlim(0, 200); ax.set_ylim(1, 7)
    ax.set_xlabel("distance of the cascade from the cluster axis, m")
    ax.set_ylabel(r"$k=E_\mathrm{fit}/E$")
    ax.legend(frameon=False, fontsize=20, loc="upper left", bbox_to_anchor=(0.36, 1.0), markerscale=1.6)
    save(fig, "energy-cascades.svg")


def energy_cascades_E():
    d = _baikal_energy()["cascade_k_vs_E"]
    e, lo, med, hi = np.asarray(d["rows"], float).T
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.fill_between(e / 1e3, lo, hi, color=BLUE, alpha=0.45, edgecolor="none", label="16–84 % of the cascades")
    ax.plot(e / 1e3, med, color=BLUE, lw=4, label="median")
    ax.set_xscale("log"); ax.set_xlim(1.5, 3000); ax.set_ylim(1, 6.5)
    ax.set_xlabel("cascade energy, TeV"); ax.set_ylabel(r"$k=E_\mathrm{fit}/E$")
    ax.legend(frameon=False, fontsize=20, loc="upper left")
    save(fig, "energy-cascades-E.svg")


def energy_tracks():
    d = _baikal_energy()["tracks"]
    colors = {1.36: GOLD, 3.94: BLUE, 5.9: GREEN, 8.86: VIOLET, 18.69: RED}
    fig, ax = plt.subplots(figsize=(12, 6.4))
    for t in sorted(d, key=lambda t: t["nearest_om_m"]):
        color = colors.get(round(t["nearest_om_m"], 2), MUTED)
        ax.plot(np.asarray(t["E_GeV"]) / 1e3, t["ratio"], color=color, lw=4,
                label=f"{t['nearest_om_m']:.0f} m")
    ax.set_xscale("log"); ax.set_xlim(0.3, 100); ax.set_ylim(1, 3.5)
    ax.set_xlabel("muon energy at the cluster, TeV"); ax.set_ylabel(r"$E_\mathrm{fit}/E$")
    ax.legend(frameon=False, fontsize=20, title="track to the nearest OM", title_fontsize=19,
              loc="upper right", ncol=2)
    save(fig, "energy-tracks.svg")


if __name__ == "__main__":
    import sys
    OUT.mkdir(exist_ok=True)
    if len(sys.argv) > 1:
        for name in sys.argv[1:]:
            globals()[name]()
        raise SystemExit
    speed(); agreement(); wavelength(); flash(); scales(); paths(); processes(); origins(); om_sees_shells()
    scattering_tail(); mc_cost(); scattered_distance(); scattered_beam(); beam_sketch(); scattered_events()
    energy_cascades(); energy_cascades_E(); energy_tracks()
