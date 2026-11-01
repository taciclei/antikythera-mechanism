"""Sens de rotation aux liaisons rigides avec l'architecture (contrat § 6.4, « contrôle du contact voulu »).

Une pièce de tour déclarée « fixed » sur une pièce d'architecture (bras Terre sur le tube Y, collerette sur l'arbre
geo_<p>#z0, plateau du Soleil sur axe_soleil…) doit tourner AVEC elle. La loi de la pièce d'architecture est celle de
spec/scene.json, telle que la phase K2 l'anime (blender/animate.py) : « linear » → −2π·phys·|rate|·j + phase,
« ephem:<clé> » → scale·ephem.value(clé, j) + phase, autour de son axe (±z). On compare θ_pièce(j) (rotation autour
de +z) à cet angle sur 2026, jour par jour : la différence doit rester constante (calage), à l'erreur de mécanisme près
pour une loi « ephem: » (vérité éphémérides contre sortie de la machine) : tolérance TOL_DEG. Un sens inversé donne une
dérive de 2λ (des dizaines de degrés en un an).
"""
import json
import os

import numpy as np

import ephem
import frame as F

TOL_DEG = 1.0
DEFAULT_SCALE = -1.0       # blender/animate.py : échelle par défaut d'une loi « ephem: »


def _scene():
    with open(os.path.join(F.V2, "spec", "scene.json")) as f:
        return {p["id"]: p for p in json.load(f)["parts"]}


def scene_angle(item, j):
    """Angle animé (rad) d'une pièce de scene.json autour de +z, ou None (pièce fixe, axe non ±z)."""
    ax = item.get("axis") or [0.0, 0.0, 1.0]
    if abs(ax[0]) > 1e-9 or abs(ax[1]) > 1e-9:
        return None
    sgn = 1.0 if ax[2] > 0 else -1.0
    m = str(item.get("motion", "fixed"))
    if m == "linear":
        a = -2 * np.pi * float(item.get("phys", 1.0)) * abs(float(item.get("rate", 0.0))) * j
    elif m.startswith("ephem:"):
        a = float(item.get("scale", DEFAULT_SCALE)) * np.asarray(ephem.values(m[6:], j), float)
    else:
        return None
    return sgn * (a + float(item.get("phase", 0.0)))


def check(tower):
    """Lignes {part, item, drift_deg, ok} pour chaque liaison « fixed » avec une pièce mobile de scene.json."""
    sc = _scene()
    j = F.jours_2026()
    st = F.state_from_jours(tower.name, j)
    poses = tower.pose_all(st["L"], st["LT"])
    rows = []
    for al in tower.arch_links:
        if al["type"] != "fixed" or al["item"] not in sc:
            continue
        it = sc[al["item"]]
        a = scene_angle(it, j)
        if a is None:
            continue
        d = F.wrap(poses[al["part"]][2] - a)
        d = F.wrap(d - d[0])
        drift = float(np.degrees(np.abs(d).max()))
        rows.append({"part": al["part"], "item": al["item"], "scene_motion": it.get("motion"),
                     "scene_phys": it.get("phys"), "drift_deg_2026": round(drift, 4), "ok": drift <= TOL_DEG})
    return rows
