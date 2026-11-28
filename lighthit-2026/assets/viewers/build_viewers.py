#!/usr/bin/env python3
"""Build the talk's light-origin and <d|G viewers from the computed data.

    python build_viewers.py origin ORIGIN_DIR      # data of compute_origin_viewer.py, one npz per event
    python build_viewers.py om-sees OM_SEES.npz    # data of compute_om_sees.py

Writes media/light-origin-viewer.html and media/om-sees-viewer.html. The
categories, their colours and the event labels are those of the share charts
(make_figures.py); the shares of every event are checked against
data/light-origin.csv.
"""
import base64
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent
sys.path.insert(0, str(ASSETS))
import make_figures as mf                          # noqa: E402

MEDIA = ASSETS.parent / "media"
MAX_POINTS = 25000


def _embed(template, data, out):
    text = (HERE / template).read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    payload = payload.replace("<", "\\u003c")
    assert text.count("/*DATA*/") == 1, template
    out.write_text(text.replace("/*DATA*/", payload), encoding="utf-8")
    print(out, round(out.stat().st_size / 1e6, 2), "MB")


# --- light origin ---------------------------------------------------------------------
EVENTS = ([(e, l, "muons", "muon") for e, l in mf.MU_EVENTS]
          + [(e, l, "electrons", "electron") for e, l in mf.E_EVENTS]
          + [(e, l, "pions", "hadron") for e, l in mf.HAD_EVENTS if e.startswith("pion")])
FIELD = {"family": 0, "origin": 1, "creator": 2}


def _category(cls, event, kind):
    """Index of the chart category of one class (family, origin, creator, emitter)."""
    view, groups = mf.ORIGIN_GROUPS[kind]
    key = cls[FIELD[view]]
    if kind == "hadron" and event.startswith("pion") and key == "primary itself":
        key = "charged pions"
    for i, (_, _, keys) in enumerate(groups):
        if key in keys:
            return i
    return len(groups)                               # other


def _thin(xyz, w, c, size):
    """Merge voxels of one category into larger cells until at most MAX_POINTS remain."""
    while len(w) > MAX_POINTS:
        size *= 1.5
        key = np.column_stack((np.floor(xyz / size).astype(np.int64), c))
        keys, which = np.unique(key, axis=0, return_inverse=True)
        which = which.ravel()
        nw = np.bincount(which, w, len(keys))
        xyz = np.column_stack([np.bincount(which, w * xyz[:, k], len(keys)) for k in range(3)]) / nw[:, None]
        w, c = nw, keys[:, 3]
    return xyz, w, c, size


def origin(directory):
    directory = Path(directory)
    table = mf._origin_table()
    events = []
    for event, label, group, kind in EVENTS:
        d = np.load(directory / f"{event}.npz")
        classes = [tuple(json.loads(s)) for s in d["classes"]]
        groups = mf.ORIGIN_GROUPS[kind][1] + [("other", mf.SLATE, [])]
        cat_of_class = np.array([_category(c, event, kind) for c in classes] + [len(groups) - 1])
        total = float(d["light_total"])
        xyz, w, c, size = _thin(np.asarray(d["voxel_xyz"], float), np.asarray(d["voxel_light"]) / total,
                                cat_of_class[np.asarray(d["voxel_class"])], float(d["voxel_m"]))
        emitted = np.bincount(c, w, len(groups))
        pe = np.zeros((len(d["om_xyz"]), len(groups)))
        np.add.at(pe, (np.asarray(d["hit_om"]), cat_of_class[np.asarray(d["hit_class"])]), np.asarray(d["hit_pe"]))
        detected = pe.sum(axis=0) / pe.sum()
        charts = mf._origin_shares(table, event, kind)
        for (name, _, e_chart, d_chart), e_here, d_here in zip(charts, emitted, detected):
            if abs(e_chart - e_here) > 2e-3 or abs(d_chart - d_here) > 2e-3:
                raise ValueError(f"{event} {name}: shares {e_here:.4f}/{d_here:.4f} "
                                 f"against the chart {e_chart:.4f}/{d_chart:.4f}")
        keep = np.flatnonzero(w > 0)
        events.append({
            "id": event, "label": label, "group": group,
            "frame": {"origin_m": np.round(d["vertex_m"], 3).tolist(), "axis": np.round(d["axis"], 5).tolist()},
            "categories": [{"key": f"c{i}", "label": n, "color": col} for i, (n, col, _) in enumerate(groups)],
            "emitted_share": np.round(emitted, 5).tolist(),
            "detected_share": np.round(detected, 5).tolist(),
            "points": {"x": np.round(xyz[keep, 0], 3).tolist(), "y": np.round(xyz[keep, 1], 3).tolist(),
                       "z": np.round(xyz[keep, 2], 3).tolist(),
                       "w": [float(f"{v:.3g}") for v in w[keep]], "c": c[keep].tolist(),
                       "voxel_m": round(size, 4)},
            "track": np.round(np.asarray(d["track_xyz"], float), 2).tolist() if group == "muons" else [],
            "oms": {"x": np.round(d["om_xyz"][:, 0], 2).tolist(), "y": np.round(d["om_xyz"][:, 1], 2).tolist(),
                    "z": np.round(d["om_xyz"][:, 2], 2).tolist(),
                    "pe": [[float(f"{v:.3g}") for v in row] for row in pe]},
            "notes": (f"One Geant4 event. Emitted light: the Cherenkov light of every charged step, "
                      f"in cells of {size * 100:.0f} cm. OMs: photon MC, one run "
                      f"({pe.sum():.1f} pe in all).")})
        print(event, len(keep), "points", f"{size:.3f} m", "pe", round(pe.sum(), 2))
    _embed("light-origin.template.html", {"title": "Who emits the light", "events": events},
           MEDIA / "light-origin-viewer.html")


# --- what an OM sees ------------------------------------------------------------------
def _b64(array):
    return base64.b64encode(np.ascontiguousarray(array).tobytes()).decode("ascii")


def _log16(values, lo, hi):
    """uint16 log code: 0 for values below 10**lo (and <= 0), 65535 for NaN."""
    v = np.asarray(values, float)
    q = np.zeros(v.shape, np.uint16)
    good = np.isfinite(v) & (v >= 10.0 ** lo)
    q[good] = np.clip(np.rint((np.log10(v[good]) - lo) / (hi - lo) * 65535), 1, 65534)
    q[~np.isfinite(v)] = 65535
    return q


def _range(*arrays, decades=12):
    top = max(np.nanmax(np.where(a > 0, a, np.nan)) for a in arrays)
    hi = float(np.ceil(np.log10(top)))
    return hi - decades, hi


FLOOR = 2e-3
TRACK_BINS = 16        # the track in time: -10 to 70 ns (later: 0.15 % of the light, median cell)


def _floored(bins):
    """Bins with the cells' faint bins set to 0.

    The tables hold frequencies up to 1.2 rad/ns: the 5 ns bins carry a ripple of
    about 1e-3 of the cell's brightest bin. Bins below FLOOR of it are not shown.
    """
    keep = np.array(bins, float)
    total = keep.sum(axis=2)
    keep[total < FLOOR * np.fmax.reduce(total, axis=1)[:, None]] = 0.0
    return keep


def _time(keep, t0, tlo, thi, bin_ns):
    return {"t0_ns": _b64(t0.astype("<f4")), "nbins": keep.shape[1], "bin_ns": bin_ns,
            "lo": tlo, "hi": thi, "nan_code": 65535,
            "bins": {str(o): _b64(_log16(keep[:, :, o], tlo, thi).ravel()) for o in range(3)}}


def om_sees(directory):
    directory = Path(directory)
    sources = []
    d = np.load(directory / "iso.npz")
    axis = d["iso_axis_m"]; q = d["iso_charge"]; t0 = d["iso_t0"]
    edges = d["relative_time_edges_ns"]
    first = int(np.searchsorted(edges, -10.0)); nb = 60
    keep = _floored(d["iso_bins"][:, first:first + nb, :])
    lo, hi = _range(q)
    tlo, thi = _range(keep)
    bin_ns = float(d["bin_ns"])
    sources.append({
        "key": "iso", "label": "⟨d|G over all photon directions (flash 532 nm)", "direction": None,
        "unit": "pe per 10⁹ photons at 532 nm", "grid": {"x_m": axis.tolist(), "z_m": axis.tolist()},
        "charge": {"dtype": "uint16log", "nan_code": 65535, "lo": lo, "hi": hi,
                   **{str(o): _b64(_log16(q[:, o], lo, hi)) for o in range(3)}},
        "time": _time(keep, t0 + edges[first], tlo, thi, bin_ns)})
    parts = sorted((np.load(f) for f in directory.glob("cher_*.npz")), key=lambda x: float(x["angle_deg"]))
    lo, hi = _range(*[p["cher_charge"] for p in parts])
    piece = float(parts[0]["piece_m"])
    timed = all("cher_bins" in p for p in parts)
    if timed:
        kept = [_floored(p["cher_bins"][:, :TRACK_BINS]) for p in parts]
        tlo, thi = _range(*kept)
    for j, p in enumerate(parts):
        a, q, axis = float(p["angle_deg"]), p["cher_charge"], p["cher_axis_m"]
        r = np.radians(a)
        time = None
        if timed:
            t_first = p["relative_time_edges_ns"][int(p["cher_first_bin"])]
            time = _time(kept[j], p["cher_t0"] + t_first, tlo, thi, bin_ns)
        sources.append({
            "key": f"cher_{a:05.1f}", "label": f"⟨d|G|q⟩ for a track, {a:g}°",
            "direction": [round(float(np.cos(r)), 6), 0.0, round(float(np.sin(r)), 6)],
            "unit": f"pe from {piece:g} m of a β = 1 track", "cone_deg": 41,
            "grid": {"x_m": axis.tolist(), "z_m": axis.tolist()},
            "charge": {"dtype": "uint16log", "nan_code": 65535, "lo": lo, "hi": hi,
                       **{str(o): _b64(_log16(q[:, o], lo, hi)) for o in range(3)}},
            "time": time})
    data = {"title": "What an optical module sees: ⟨d|G", "unit": "pe", "om": {"radius_m": 0.216, "axis": [0, 0, -1]},
            "bin_ns": bin_ns, "sources": sources,
            "notes": ("⟨d|G(y, s0, t) is the expected number of photoelectrons of the OM from one "
                      "photon emitted at y in direction s0 at time t; by reciprocity, the light "
                      "of a lamp in the OM that shines with the OM's acceptance. LightHit, the "
                      "tables of Baikal water and the Baikal-GVD OM (glass sphere, looking down). "
                      "Each cell: the expected photoelectrons of one OM at the "
                      "centre from a source placed in the cell: an isotropic flash at 532 nm (the "
                      "calibration laser) or the Cherenkov light of a 2 m piece of a β = 1 track "
                      "centred on the cell. Cells within 1 m of the OM (3 m for the flash) are "
                      "not computed; within 3 m, order ≥2 of the track uses the near-field limit "
                      "of the tables. The track in time: the first 80 ns from -10 ns. In time: 5 ns bins below 0.2 % of the cell's "
                      "brightest bin are not shown; there the bins carry the ripple of the "
                      "finite frequency range of the tables (up to 1.2 rad/ns).")}
    _embed("om-sees.template.html", data, MEDIA / "om-sees-viewer.html")


def shells(path, out=ASSETS / "data" / "om-sees-shells.csv", r_step=3.0, r_min=3.0, r_max=60.0):
    """The flash map summed over spherical shells around the OM, per 5 ns of delay.

    Shells of 3 m from 3 m (the flash map leaves out the cells within 3 m).
    The field is symmetric about the vertical axis of the OM, so a cell of the
    x-z plane at x stands for the ring of volume pi |x| dx dz (both signs of x
    cover the ring once). Per photon emitted isotropically with a density of
    1 per m^3: pe per metre of distance and per 5 ns of delay after the direct
    light, by order; the bins are kept signed. The tables resolve about 3 ns
    (frequencies up to 1.2 rad/ns), so part of the light within the first
    bin after the direct light lands in the bins before it: the first delay
    bin holds all light up to 5 ns.
    """
    d = np.load(path)
    axis, q, bins = d["iso_axis_m"], d["iso_charge"], d["iso_bins"]
    edges = d["relative_time_edges_ns"]
    step = float(axis[1] - axis[0])
    X, Z = np.meshgrid(axis, axis)
    r = np.hypot(X, Z).ravel()
    volume = np.pi * np.abs(X.ravel()) * step * step
    ok = np.isfinite(q[:, 0]) & (r >= r_min) & (r < r_max)
    r_edges = np.arange(r_min, r_max + r_step / 2, r_step)
    which = np.digitize(r[ok], r_edges) - 1
    first = int(np.searchsorted(edges, 0.0)); last = int(np.searchsorted(edges, 300.0))
    signed = bins[ok][:, :last, :].copy()
    signed[:, first, :] += signed[:, :first, :].sum(axis=1)   # within 5 ns of the direct light
    w = (volume[ok] / 1e9)[:, None, None] * signed[:, first:, :]
    table = np.zeros((len(r_edges) - 1, last - first, 3))
    np.add.at(table, which, w)
    table /= r_step
    rows = []
    for i in range(len(r_edges) - 1):
        for j in range(last - first):
            rows.append([r_edges[i], r_edges[i + 1], edges[first + j], edges[first + j + 1], *table[i, j]])
    with open(out, "w", newline="") as f:
        f.write("# om-sees: flash map of compute_om_sees.py (iso, 532 nm) summed over shells; pe per metre "
                "per 5 ns for 1 photon per m^3 emitted isotropically; delay after the direct light, "
                "the first bin holds all light up to 5 ns\n")
        csv.writer(f).writerow(["r_left_m", "r_right_m", "delay_left_ns", "delay_right_ns",
                                "pe_order0", "pe_order1", "pe_ge2"])
        csv.writer(f).writerows([[f"{v:.6g}" for v in row] for row in rows])
    veff = np.nansum(volume[ok, None] * q[ok] / 1e9, axis=0)
    print("effective volume within", r_max, "m, m^3 per order:", np.round(veff, 3), out)


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    {"origin": origin, "om-sees": om_sees, "shells": shells}[mode](path)
