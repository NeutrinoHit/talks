#!/usr/bin/env python3
"""LightHit event viewers of the talk's Geant4 events and of the calibration laser.

    LIGHTHIT_DATA=<glass bundle> LIGHTHIT_SHOWER_DATA=<bundle>/tables/shower-data.json \
    LIGHTHIT_MUON_DATA=<bundle>/tables/muon-data.json LIGHTHIT_LASER_TABLES=<532 nm glass table> \
    python compute_event_viewers.py EXPERIMENTS OUTDIR [THREADS]

EXPERIMENTS is LightHit's experiments directory (its harness and inputs: the
stored Geant4 steps of experiments/regenerate_inputs.py). Every event goes
through EventTransport with the defaults (scattering degree 96, light counted
at the first entry into the OM glass), on the 1440 OMs of clusters 1-5; the
laser flash through the calibration laser route with its 532 nm glass table. The muons and showers
are drawn from the primary particles of each event header (vertex, directions,
energies), starting at the vertex at t = 0. One viewer per Geant4
event and events-viewer.html with the four Geant4 events and the laser flash
behind one selector.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

experiments, outdir = sys.argv[1], Path(sys.argv[2])
threads = int(sys.argv[3]) if len(sys.argv) > 3 else None
sys.path[:0] = [experiments]
from harness.cases_mcmatrix import _components   # noqa: E402
from harness.context import Context               # noqa: E402
from harness.inputs import inputs_dir, laser_flash, LASER   # noqa: E402

from lighthit.event import EventTransport          # noqa: E402
from lighthit.viewer import merge_event_viewers, viewer_payload, write_event_viewer   # noqa: E402

EVENTS = [("electron-1TeV", "Geant4 electron, 1 TeV"),
          ("pion-1TeV", "Geant4 π⁺, 1 TeV"),
          ("muon-1TeV-check", "Geant4 muon, 1 TeV"),
          ("numu-cc", "νμ CC 1 TeV: μ 800 GeV, π⁺ 150 GeV, p 50 GeV")]
DETECTOR = "Baikal-GVD clusters 1-5 (1440 OMs)"
outdir.mkdir(parents=True, exist_ok=True)
context = Context()
kernel = context.kernel()
route = EventTransport(kernel, threads=threads)
payloads = []
for name, label in EVENTS:
    steps_file = inputs_dir() / f"{name}-steps.npz"
    _, components = _components(steps_file)
    with np.load(steps_file) as stored:   # event header: vertex and primary particles
        header = json.loads(str(stored["metadata"]))
    began = time.perf_counter()
    response = route(components)
    payload = viewer_payload(response, source=components, event_id=name, label=label,
                             detector_label=DETECTOR, header=header)
    payloads.append(payload)
    write_event_viewer(payload, outdir / f"{name}-viewer.html")
    print(name, round(time.perf_counter() - began, 1), "s", flush=True)
flash = laser_flash()
response = EventTransport(kernel, laser_kernel=context.laser_kernel(),
                           threads=threads)(flash)
label = f"Calibration laser, {LASER['wavelength_nm']:.0f} nm, 1e15 photons"
payloads.append(viewer_payload(response, source=flash, event_id="laser", label=label,
                               detector_label=DETECTOR))


def six_digits(value):
    """The expected pe of the viewer to 6 significant digits (keeps the page small)."""
    if isinstance(value, float):
        return float(f"{value:.6g}")
    if isinstance(value, list):
        return [six_digits(item) for item in value]
    return value


merged = merge_event_viewers(*payloads)
for event in merged["events"]:
    event["components"] = six_digits(event["components"])
write_event_viewer(merged, outdir / "events-viewer.html")
print("laser done", flush=True)
