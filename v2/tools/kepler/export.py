"""Export des tours de Kepler → spec/kepler.json (contrat § 5 ; lu par la phase K2, blender/CONTRACT.md § 8).

Usage (depuis v2/) : $PY tools/kepler/export.py [--out FICHIER]
Seules les tours construites sont exportées ; les tours « à faire » sont listées dans meta.todo.
La tour maîtresse est sous la clé « earth » (remplace terre_maitre).
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import frame as F  # noqa: E402
import geom2d as G  # noqa: E402
import motion as MO  # noqa: E402

PART_KEYS = ["id", "tower", "kind", "z", "shapes", "gear", "motion", "links", "label", "role", "layers", "slots",
             "pin_r", "grooves", "lugs", "bore", "shaft_r", "pin_at", "stud_at", "tip_at", "fab", "rack", "shaft_at"]


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.floating, float)):
        return round(float(o), 9)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def part_json(p):
    d = {k: p[k] for k in PART_KEYS if k in p}
    d["shapes"] = [G.to_json(sh) for sh in p["shapes"]]
    return _clean(d)


def tower_json(t):
    return {"kind": t.kind, "origin": [float(v) for v in t.axis], "parts": [part_json(p) for p in t.parts],
            "overrides": _clean(t.overrides), "replaces": list(t.replaces), "inputs": _clean(t.inputs),
            "outputs": _clean(t.outputs), "budget_z": _clean(t.budget_z), "params": _clean(t.params),
            "contacts": _clean(t.contacts), "arch_links": _clean(t.arch_links),
            "requested_changes": list(getattr(t, "requested_changes", []) or [])}


def build_spec():
    st = MO.status()
    towers = MO.built_towers()
    return {"meta": {"title": "Anticythère 2.0 — tours de Kepler (phase K1)", "generated_by": "v2/tools/kepler/export.py",
                     "date": datetime.date.today().isoformat(), "contract": "v2/tools/kepler/CONTRACT.md § 5",
                     "frame": "repère machine (mm) ; formes en repère local (origine au pivot) ; "
                              "pose = motion.pose(part, state_from_jours(tour, jours))",
                     "build_status": {p: ("construite" if s == "ok" else s) for p, s in st.items()},
                     "todo": [p for p, s in st.items() if s != "ok"]},
            "towers": {t.name: tower_json(t) for t in towers}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=F.KEPLER_JSON)
    a = ap.parse_args(argv)
    spec = build_spec()
    with open(a.out, "w") as f:
        json.dump(spec, f, ensure_ascii=False, separators=(",", ":"))
    n = sum(len(t["parts"]) for t in spec["towers"].values())
    print("%s : %d tours, %d pièces, à faire : %s (%.0f ko)" % (a.out, len(spec["towers"]), n,
                                                              ", ".join(spec["meta"]["todo"]) or "aucune",
                                                              os.path.getsize(a.out) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
