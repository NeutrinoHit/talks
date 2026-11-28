#!/usr/bin/env python3
"""A nu_tau CC event of nupropagator through Geant4 and LightHit: the viewer of the talk.

    LIGHTHIT_DATA=<glass bundle> LIGHTHIT_G4_DATA=<Geant4 data> \
    PYTHONPATH=<LightHit src>:<lighthit-g4 src>:<pythia8mc> \
        python compute_nutau_event.py EVENT.json EXPERIMENTS OUTDIR [THREADS]

EVENT.json: one event of nupropagator (examples/nutau_events.py, fixed energy,
CC) with its hadrons from Pythia 8 (examples/hadronize_events.py): the tau
4-momentum and the PDG codes and 4-momenta of the hadrons, GeV, in the
generator's frame. The event is turned so that the neutrino flies along
DIRECTION and placed at VERTEX (cluster 0 of the kit, its centre plus
(-15, 10, -60) m), as the earlier pseudo event. Geant4 runs every particle,
the tau decays in Pythia 8 (helicity -1 for tau-, +1 for tau+); only the light
is kept (light sink), then EventTransport on the streamed showers.
Components: the hadronic cascade, the tau track, the tau decay cascade.
Writes OUTDIR/nutau-viewer.html and OUTDIR/nutau.json (data/nutau-event.json);
the light of Geant4 is kept in OUTDIR/light.npz and reused by a rerun. The event
of the talk: data/nutau-event-input.json (event 33 of 50, y = 0.243).
"""
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

event_path, experiments, outdir = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
threads = int(sys.argv[4]) if len(sys.argv) > 4 else 16
sys.path[:0] = [experiments]
from harness.context import Context                                    # noqa: E402

from lighthit.event import EventTransport, SourceComponent               # noqa: E402
from lighthit.streamed import StreamPlan, streamed_showers               # noqa: E402
from lighthit.viewer import viewer_payload, write_event_viewer           # noqa: E402
from lighthit_g4 import Config, LightSink, Primary, Simulation, decay_vertex   # noqa: E402

DIRECTION = np.array([0.45, -0.25, 0.86]) / np.linalg.norm([0.45, -0.25, 0.86])
LABELS = ["hadronic cascade", "tau track", "tau decay cascade"]
DETECTOR = "Baikal-GVD clusters 1-5 (1440 OMs)"
SEED = 589
outdir.mkdir(parents=True, exist_ok=True)
ev = json.loads(event_path.read_text())


def rotation(a, b):
    """The rotation taking unit vector a to unit vector b."""
    a, b = np.asarray(a, float) / np.linalg.norm(a), np.asarray(b, float) / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx / (1 + c)


def kinetic(p4, pdg):
    """Kinetic energy, GeV, from (E, px, py, pz) with the mass of the 4-vector."""
    e, p = p4[0], np.linalg.norm(p4[1:])
    mass = np.sqrt(max(e * e - p * p, 0.0))
    return e - mass


kernel = Context().kernel()
route_kernel = EventTransport(kernel).shower_route().kernel
cluster = np.asarray(kernel.detector.identifiers["cluster_id"]) == 0
vertex = tuple(kernel.detector.positions_m[cluster].mean(axis=0) + np.array([-15.0, 10.0, -60.0]))
R = rotation(ev["direction"], DIRECTION)

primaries, components, decays = [], [], []
for pdg, p4 in zip(ev["hadron_pdg"], ev["hadron_p4"]):
    p4 = np.asarray(p4, float)
    primaries.append(Primary(int(pdg), kinetic(p4, pdg), vertex, tuple(R @ p4[1:])))
    components.append(0); decays.append(None)
lp4 = np.asarray(ev["lepton_p4"], float)
tau_pdg = int(ev["lepton_pdg"])
primaries.append(Primary(tau_pdg, kinetic(lp4, tau_pdg), vertex, tuple(R @ lp4[1:]),
                         polarization=-1.0 if tau_pdg == 15 else 1.0))
components.append(1); decays.append(2)
tau_uid = len(primaries)

record = dict(event=ev["source"], event_index=ev["event"], energy_gev=ev["energy_gev"],
              x=ev["x"], y=ev["y"], vertex_m=list(vertex), threads=threads,
              tau_energy_gev=float(lp4[0]),
              hadrons=len(ev["hadron_pdg"]), hadron_energy_gev=float(sum(p[0] for p in ev["hadron_p4"])))
plan = StreamPlan.of(route_kernel, vertex, axis=tuple(DIRECTION), components=3)
stored = outdir / "light.npz"
if not stored.exists():
    sim = Simulation(Config(tau_decayer="pythia", seed=1, center_m=vertex))
    sink = LightSink(plan, threads=threads)
    began = time.perf_counter()
    lean = sim.run(primaries, seed=SEED, light=sink, tracks=False, particles="primaries",
                   components=components, decay_components=decays)
    record["geant4_s"] = time.perf_counter() - began
    light = lean.light
    record["steps"] = light["steps"].tolist()
    decay_m, _ = decay_vertex(lean, tau_uid)
    record["tau_length_m"] = float(np.linalg.norm(np.asarray(decay_m) - np.asarray(vertex)))
    np.savez(stored, **{k: v for k, v in light.items() if not k.startswith("cell_")},
             **{f"cell_key_{k}": v for k, v in enumerate(light["cell_key"])},
             **{f"cell_sums_{k}": v for k, v in enumerate(light["cell_sums"])})
    (outdir / "geant4.json").write_text(json.dumps(record, indent=1))
    print("geant4", json.dumps(record), flush=True)
record = json.loads((outdir / "geant4.json").read_text()) | dict(threads=threads)
saved = np.load(stored)
light = {k: saved[k] for k in saved.files if not k.startswith("cell_")}
light["cell_key"] = [saved[f"cell_key_{k}"] for k in range(3)]
light["cell_sums"] = [saved[f"cell_sums_{k}"] for k in range(3)]

began = time.perf_counter()
showers = streamed_showers(plan, light, labels=LABELS)
record["cells_s"] = time.perf_counter() - began
sources = [SourceComponent("shower", s, label=l) for s, l in zip(showers, LABELS)]
began = time.perf_counter()
response = EventTransport(kernel, threads=threads)(sources)
record["lighthit_s"] = time.perf_counter() - began
record["charge_pe_by_order"] = np.asarray(response.charge_components_pe).sum(axis=0).tolist()
record["active_oms"] = int(np.asarray(response.active).sum())
record["peak_GB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2
print("lighthit", json.dumps(record), flush=True)

label = (f"ντ CC {ev['energy_gev'] / 1e3:.0f} TeV, y = {ev['y']:.2f} (nupropagator, Pythia 8): "
         f"τ {lp4[0] / 1e3:.0f} TeV, {len(ev['hadron_pdg'])} particles of the hadronic vertex, τ flies {record['tau_length_m']:.1f} m")
payload = viewer_payload(response, source=sources, event_id="nutau-cc", label=label, detector_label=DETECTOR)
for e in payload["events"]:
    e["diagnostics"] = {k: v for k, v in e["diagnostics"].items() if len(json.dumps(v, default=str)) < 4000}
write_event_viewer(payload, outdir / "nutau-viewer.html")
(outdir / "nutau.json").write_text(json.dumps(record, indent=1))
print("done", flush=True)
