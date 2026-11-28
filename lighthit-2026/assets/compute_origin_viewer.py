#!/usr/bin/env python3
"""Data of the light-origin viewer: who emits the light, and where it is detected.

    LIGHTHIT_DATA=<bundle> python compute_origin_viewer.py EXPERIMENTS NAME OUT.npz

EXPERIMENTS is LightHit's experiments directory. Runs its light_origin.py on
the Geant4 event NAME, run 900 (the same classification as the talk's share
charts and light-origin.csv), then keeps

* the emitted light of the charged steps summed in voxels, separately for
  every class (family, origin, creator) of the emitting particle, with the
  light-weighted centre of each voxel; the voxel size grows from 2 cm until
  at most 60 000 voxels remain;
* the photon-MC charge of run 900 per OM and class (hits by their emitting
  track_uid);
* the OM positions, the vertex (start of the earliest primary step), the
  primary direction and the primary track (its step midpoints, thinned).

Positions are relative to the vertex, in the detector frame (z up).
"""
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path

import numpy as np

experiments, name, out = sys.argv[1], sys.argv[2], sys.argv[3]
MAX_VOXELS = 60000

sys.argv = [f"{experiments}/light_origin.py", name, "--run", "900",
            "--out", str(Path(tempfile.mkdtemp()) / f"{name}.json")]
g = runpy.run_path(f"{experiments}/light_origin.py", run_name="light_origin")
steps, light, cat, hits, primary = g["steps"], g["light"], g["cat"], g["hits"], g["primary_set"]

uid = np.asarray(steps["uid"], np.int64)
start = np.asarray(steps["start_m"]); direction = np.asarray(steps["direction"])
mid = start + 0.5 * np.asarray(steps["length_m"])[:, None] * direction
classes, class_of_uid = [], {}
def class_index(u):
    u = int(u)
    if u not in class_of_uid:
        c = cat(u)
        key = (str(c["family"]), str(c["origin"]), str(c["creator"]), str(c["emitter"]))
        if key not in classes:
            classes.append(key)
        class_of_uid[u] = classes.index(key)
    return class_of_uid[u]
us, inverse = np.unique(uid, return_inverse=True)
step_class = np.array([class_index(u) for u in us], np.int64)[inverse]

is_primary = np.isin(uid, np.fromiter(primary, np.int64))
first = np.flatnonzero(is_primary)[np.argmin(np.asarray(steps["start_ns"])[is_primary])]
vertex, axis = start[first], direction[first]
rel = mid - vertex

size = 0.02
while True:
    cell = np.floor(rel / size).astype(np.int64)
    key = np.column_stack((cell, step_class))
    keys, which = np.unique(key, axis=0, return_inverse=True)
    if len(keys) <= MAX_VOXELS:
        break
    size *= 1.5
which = which.ravel()
w = np.bincount(which, light, len(keys))
centre = np.column_stack([np.bincount(which, light * rel[:, k], len(keys)) for k in range(3)])
centre = centre / np.where(w > 0, w, 1)[:, None]
good = w > 0

track = rel[is_primary]
order = np.argsort(np.asarray(steps["start_ns"])[is_primary])
track = track[order][:: max(1, int(np.ceil(len(track) / 2000)))]

import lighthit as lh
detector = lh.load_model(Path(os.environ["LIGHTHIT_DATA"]) / "model" / "bgvd-model.npz").detector
om_uid = np.asarray(detector.identifiers["uid"]).astype(np.int64)
row = {int(u): i for i, u in enumerate(om_uid)}
hit_row = np.array([row[int(u)] for u in hits["uid"]], np.int64)
hit_class = np.array([class_index(u) if int(u) in g["node"] else -1 for u in hits["track_uid"]], np.int64)
pairs, pair_index = np.unique(np.column_stack((hit_row, hit_class)), axis=0, return_inverse=True)
pe = np.bincount(pair_index.ravel(), np.asarray(hits["phe"], float), len(pairs))

np.savez_compressed(
    out, event=name, classes=np.array([json.dumps(c) for c in classes]), voxel_m=size,
    vertex_m=vertex, axis=axis, voxel_xyz=centre[good].astype(np.float32),
    voxel_light=w[good], voxel_class=keys[good, 3], light_total=float(light.sum()),
    class_light=np.bincount(step_class, light, len(classes)),
    om_xyz=(np.asarray(detector.positions_m) - vertex).astype(np.float32),
    hit_om=pairs[:, 0], hit_class=pairs[:, 1], hit_pe=pe, track_xyz=track.astype(np.float32))
print(name, "voxels", int(good.sum()), "size", round(size, 3), "classes", len(classes),
      "hit pairs", len(pairs), "pe", round(float(pe.sum()), 2))
