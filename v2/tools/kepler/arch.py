"""Pièces d'architecture.json vues par les tours de Kepler : lecture, overrides, formes 2D (cercle ou tringle).

Les cylindres (`cyl`) sont des cercles (c, r) ; les tringles (`rod`) des oblongs de p à q (rayon r), dans le plan
(les tringles sont couchées dans leur couche). Les pièces retirées par les tours (`remove`, `replaced_by`) et les
blocs remplacés (`replaces`) disparaissent ; les champs c, z, p, q, r des overrides remplacent ceux de la source.
"""
import copy
import functools

import numpy as np

import frame as F
import geom2d as G

OVERRIDE_KEYS = ("c", "z", "p", "q", "r", "r_in", "width", "axis", "phase")


@functools.lru_cache(maxsize=1)
def _raw():
    return F._load(F.ARCH_JSON)["items"]


def items():
    return copy.deepcopy(_raw())


def item(iid):
    for it in _raw():
        if it["id"] == iid:
            return copy.deepcopy(it)
    raise KeyError(iid)


def apply_overrides(towers):
    """Pièces d'architecture après remplacement des blocs et overrides de toutes les tours données.

    Retour : (liste des pièces, rapport {"replaced", "removed", "overridden", "unknown"})."""
    its = items()
    by = {i["id"]: i for i in its}
    drop, ovs = set(), {}
    for t in towers:
        drop.update(t.replaces)
        for o in t.overrides:
            if o.get("remove") or o.get("replaced_by"):
                drop.add(o["id"])
            else:
                ovs.setdefault(o["id"], {}).update({k: v for k, v in o.items() if k in OVERRIDE_KEYS})
    out = []
    for i in its:
        if i["id"] in drop:
            continue
        if i["id"] in ovs:
            i.update(copy.deepcopy(ovs[i["id"]]))
        out.append(i)
    rep = {"replaced_or_removed": sorted(drop & set(by)), "overridden": sorted(set(ovs) & set(by)),
           "unknown": sorted((drop | set(ovs)) - set(by))}
    return out, rep


def shape_of(it):
    """Forme 2D (repère machine, pose identité) d'une pièce d'architecture."""
    if it["kind"] == "rod":
        p, q = np.asarray(it["p"], float), np.asarray(it["q"], float)
        return G.shape(G.stadium(p, q, float(it["r"])))
    c, r = it["c"], float(it["r"])
    holes = [G.circle(float(it["r_in"]), c, solid=False)] if it.get("r_in") else []
    return G.shape(G.circle(r, c), holes)


def xy_bound(it):
    """(centre, rayon) englobant."""
    if it["kind"] == "rod":
        p, q = np.asarray(it["p"], float), np.asarray(it["q"], float)
        return (p + q) / 2, float(np.hypot(*(q - p)) / 2 + it["r"])
    return np.asarray(it["c"], float), float(it["r"])


def rod_axis(p, q):
    v = np.asarray(q, float) - np.asarray(p, float)
    v = v / np.hypot(*v)
    return [round(float(v[0]), 12), round(float(v[1]), 12), 0.0]


@functools.lru_cache(maxsize=1)
def _scene_plates():
    import json
    import os
    with open(os.path.join(F.V2, "spec", "scene.json")) as f:
        return tuple(p for p in json.load(f)["parts"] if p["kind"] == "plate")


def scene_plates():
    """Platines de spec/scene.json (z, contour, trous {c, r, ids})."""
    return copy.deepcopy(list(_scene_plates()))


def plate(pid):
    for p in _scene_plates():
        if p["id"] == pid:
            return copy.deepcopy(p)
    raise KeyError(pid)


def plate_hole_around(pid, xy):
    """Trou de la platine `pid` qui contient le point xy (dict {c, r, ids}) ou None."""
    best = None
    for h in plate(pid).get("holes", []):
        d = float(np.hypot(xy[0] - h["c"][0], xy[1] - h["c"][1]))
        if d < h["r"] and (best is None or h["r"] - d > best[0]):
            best = (h["r"] - d, h)
    return None if best is None else best[1]
