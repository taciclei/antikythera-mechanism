"""Tours de Kepler — constantes figées, repère et longitudes moyennes de la machine (contrat § 2–3).

- Éléments JPL table 1 (research/constants.json) **évalués en 2050.0** (T = 0,5 siècle) pour a, e, ϖ ;
  L₀ = longitude moyenne à J2000 de la référence commune (tools/ephem.py, `mean_longitude` : ajustement DE441
  2000–2100, le même que les taux visés par les trains).
- Taux de la machine : `rate_turns_per_day` (Fraction) des arbres `<p>_L` et `Y` de spec/trains.json.
- Repère machine (mm) : x à droite, y en haut, z vers l'avant. Longitude → direction : u(λ) = (sin λ, cos λ)
  (cadran avant, φ = −λ). Une pièce dont le « nez » (axe local +x) montre λ a θ = π/2 − λ.
- `state_from_jours(p, j)` → {"L": rad, "LT": rad} (continus ; pour la tour « earth », L = LT).

Ce module est importé par sys.path (pas de paquet) : `import frame`.
"""
import json
import math
import os
import sys
from fractions import Fraction

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
V2 = os.path.dirname(TOOLS)
for _d in (HERE, TOOLS):
    if _d not in sys.path:
        sys.path.insert(0, _d)

import arch_layout as AL  # noqa: E402
import ephem  # noqa: E402

TWO_PI = 2.0 * math.pi
DEG = math.pi / 180.0
T_FROZEN = 0.5                      # siècles juliens après J2000 : formes figées en 2050.0
PLANETS = ["mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune"]
TOWER_NAMES = ["earth"] + PLANETS   # « earth » = UAK maîtresse au centre (remplace terre_maitre)
NAME_FR = dict(AL.NAME_FR)

CONSTANTS_JSON = os.path.join(V2, "research", "constants.json")
TRAINS_JSON = os.path.join(V2, "spec", "trains.json")
ARCH_JSON = os.path.join(V2, "spec", "architecture.json")
MODULES_JSON = os.path.join(V2, "research", "calc", "modules_results.json")
KEPLER_JSON = os.path.join(V2, "spec", "kepler.json")
REPORT_JSON = os.path.join(V2, "spec", "kepler_report.json")


def _load(path):
    with open(path) as f:
        return json.load(f)


def _elements():
    """{corps: dict(a, e, varpi, L0, i, Omega)} : a, e, ϖ, i, Ω en 2050.0 (table 1) ; L0 à J2000 (radians), celui
    de la référence commune d'ephem.py (DE441), pour que machine et éphémérides partent de la même longitude."""
    c = _load(CONSTANTS_JSON)["planets"]
    out = {}
    for body in ["earth"] + PLANETS:
        t1 = c[body]["jpl_table1_1800_2050"]
        el, rt = t1["elements"], t1["rates_per_century"]
        f = lambda k: el[k] + T_FROZEN * rt[k]  # noqa: E731
        out[body] = {"a": f("a_au"), "e": f("e"), "varpi": f("varpi_deg") * DEG, "i": f("i_deg") * DEG,
                     "Omega": f("Omega_deg") * DEG, "L0": float(ephem.mean_longitude(body, 0.0))}
    return out


def _rates():
    """{corps: Fraction tours/jour} des arbres de la machine (Y pour la Terre)."""
    shafts = {s["id"]: s for s in _load(TRAINS_JSON)["shafts"]}
    out = {"earth": Fraction(shafts["Y"]["rate_turns_per_day"])}
    for p in PLANETS:
        out[p] = Fraction(shafts[p + "_L"]["rate_turns_per_day"])
    return out


ELEMENTS = _elements()
RATES = _rates()
RATES_F = {k: float(v) for k, v in RATES.items()}
TOWERS = dict(AL.TOWERS)
TOWERS["earth"] = tuple(AL.CENTRE)
TAKEOFF = dict(AL.TAKEOFF)

# Couches (z, mm), d'après arch_layout (FLOOR_STACK) : contrat § 1
_F = AL.FLOORS
LAYERS = {
    "E3.uak": tuple(_F["E3"]["sub"]["uak"]),
    "E3.T1": tuple(_F["E3"]["sub"]["T1"]),
    "P2": tuple(AL.PLATES_Z["P2"]),
    "E2.mod": tuple(_F["E2"]["sub"]["mod"]),
    "P1": tuple(AL.PLATES_Z["P1"]),
    "E1.T1": tuple(_F["E1"]["sub"]["T1"]),
    "P3": tuple(AL.PLATES_Z["P3"]),
}
LAYER_ORDER = ["P3", "E3.uak", "E3.T1", "P2", "E2.mod", "P1", "E1.T1"]
UAK_R = AL.UAK_R
RK_MERCURY_R = AL.RK_MERCURY_R
MODULE_FRAME = AL.MODULE_FRAME


def module_block_radius(p):
    """Rayon du bloc mod_<p> (R + 5) lu dans architecture.json."""
    for it in _load(ARCH_JSON)["items"]:
        if it["id"] == "mod_%s" % p:
            return float(it["r"])
    raise KeyError(p)


def u(lam):
    """Direction machine d'une longitude : u(λ) = (sin λ, cos λ) ; λ scalaire ou tableau → (..., 2)."""
    lam = np.asarray(lam, dtype=float)
    return np.stack([np.sin(lam), np.cos(lam)], axis=-1)


def theta_of(lam):
    """Angle de pièce (trigonométrique autour de +z) dont l'axe local +x montre la longitude λ."""
    return math.pi / 2 - np.asarray(lam, dtype=float)


def lon_of_theta(theta):
    """Longitude montrée par l'axe local +x d'une pièce d'angle θ."""
    return math.pi / 2 - np.asarray(theta, dtype=float)


def lon_of_vec(v):
    """Longitude d'un vecteur machine (x, y) : λ = atan2(x, y)."""
    v = np.asarray(v, dtype=float)
    return np.arctan2(v[..., 0], v[..., 1])


def wrap(a):
    """Ramène un angle dans ]−π, π]."""
    return np.pi - np.mod(np.pi - np.asarray(a, dtype=float), TWO_PI)


def mean_longitude(body, jours):
    """Longitude moyenne continue de la machine : L₀ + 2π·taux·j (radians)."""
    return ELEMENTS[body]["L0"] + TWO_PI * RATES_F[body] * np.asarray(jours, dtype=float)


def state_from_jours(p, j):
    """État d'une tour à l'instant j (jours depuis J2000) : {"L", "LT"} (radians, continus).

    Pour la tour « earth » (UAK maîtresse), L = LT exactement."""
    lt = mean_longitude("earth", j)
    lp = lt if p == "earth" else mean_longitude(p, j)
    if np.ndim(lt) == 0:
        return {"L": float(lp), "LT": float(lt)}
    return {"L": lp, "LT": lt}


def jours_2026():
    """Les 365 jours de 2026 (minuit civil, 1er janvier → 31 décembre)."""
    j0 = ephem.jours_from_date(2026, 1, 1.0)
    return j0 + np.arange(365.0)
