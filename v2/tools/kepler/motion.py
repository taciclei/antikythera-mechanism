"""API de mouvement des tours de Kepler (lue par la phase K2) et registre des tours.

- `pose(part, state)` → (x, y, θ) du pivot de la pièce, repère machine absolu (mm), θ tourne ses formes locales ;
- `outputs(p, state)` → {"phi_p", "phi_t", "geo", "helio", "sun"…} (radians, longitudes machine) ;
- `state_from_jours(p, jours)` → {"L", "LT"} (frame.py) ;
- registre : `TOWER_MODULES` (tour → module exposant `build(p) -> Tower`), `get_tower(p)`, `status()`.
  Une tour dont le module manque ou lève NotImplementedError est « à faire » (rapportée, sans bloquer les autres).

`part` est un dict de spec/kepler.json (champs `tower`, `motion.law` = « <tour>:<corps> » ou « fixed »,
`motion.pivot`). Les lois sont recalculées à partir des pièces construites par les modules des tours.
"""
import functools
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import frame as F  # noqa: E402

state_from_jours = F.state_from_jours

TOWER_MODULES = {"earth": "earth_master", "venus": "tower_eq", "jupiter": "tower_eq", "saturn": "tower_eq",
                 "uranus": "tower_eq", "neptune": "tower_eq", "mars": "tower_mars", "mercury": "tower_mercury"}
ORDER = ["earth", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"]


class TowerTodo(Exception):
    """Tour pas encore conçue (module absent ou build() non écrit)."""


@functools.lru_cache(maxsize=None)
def get_tower(p):
    """Tour construite (mise en cache) ; TowerTodo si elle est « à faire »."""
    name = TOWER_MODULES[p]
    try:
        mod = importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name == name:
            raise TowerTodo("module %s.py absent" % name) from e
        raise
    try:
        return mod.build(p)
    except NotImplementedError as e:
        raise TowerTodo(str(e) or "build() non écrit") from e


def status():
    """{tour: "ok" | "à faire : raison"}."""
    out = {}
    for p in ORDER:
        try:
            get_tower(p)
            out[p] = "ok"
        except TowerTodo as e:
            out[p] = "à faire : %s" % e
    return out


def built_towers(names=None):
    """Tours construites parmi `names` (toutes par défaut), dans l'ordre ; les tours à faire sont ignorées."""
    res = []
    for p in (names or ORDER):
        try:
            res.append(get_tower(p))
        except TowerTodo:
            pass
    return res


@functools.lru_cache(maxsize=4096)
def _bodies(p, L, LT):
    t = get_tower(p)
    b = t.bodies(np.array([L]), np.array([LT]))
    return {k: (float(np.asarray(v[0]).ravel()[0]), float(np.asarray(v[1]).ravel()[0]),
                float(np.asarray(v[2]).ravel()[0])) for k, v in b.items()}


def pose(part, state):
    """(x, y, θ) du pivot de la pièce dans le repère machine (mm, rad)."""
    law = (part.get("motion") or {}).get("law", "fixed")
    if law == "fixed":
        pv = part["motion"]["pivot"]
        return float(pv[0]), float(pv[1]), 0.0
    tower, body = law.split(":", 1)
    return _bodies(tower, float(state["L"]), float(state["LT"]))[body]


def outputs(p, state):
    """Sorties d'une tour pour un état : longitudes machine (radians)."""
    t = get_tower(p)
    o = t.outputs_mech(np.array([float(state["L"])]), np.array([float(state["LT"])]))
    return {k: float(np.asarray(v).ravel()[0]) for k, v in o.items()}


def poses_all(p, L, LT):
    """{id: (x, y, θ)} vectorisé (tableaux) pour toutes les pièces d'une tour."""
    return get_tower(p).pose_all(L, LT)
