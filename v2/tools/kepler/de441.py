"""Diagnostic hors contrat : la machine contre le vrai ciel (DE441), sans passer par tools/ephem.py.

Le contrôle § 6.2 compare la machine au modèle képlérien d'ephem.py ; il ne dit pas à quelle distance du ciel réel
elle se trouve (perturbations mutuelles, mouvement réflexe du Soleil autour du barycentre, que des orbites
képlériennes figées ne représentent pas). Ce module mesure cet écart directement contre JPL Horizons (DE441) :
éléments osculateurs héliocentriques des barycentres (centre 500@10, écliptique J2000), 2000–2100 au pas de 10 j
(research/sources/horizons/*.csv.gz, Terre = barycentre Terre-Lune), convertis en positions par une conversion
propre (même méthode que tests/test_ephem.py::horizons_xyz, indépendante d'ephem.py).

Rien ici n'entre dans un verdict : chiffres publiés à côté de ceux du § 6.2 (rapport et study/kepler.md § 9).
"""
import gzip
import os

import numpy as np

import ephem
import frame as F

HORIZONS = os.path.join(F.V2, "research", "sources", "horizons", "horizons_%s_2000_2100.csv.gz")


def _rot(axis, ang):
    c, s, o, u = np.cos(ang), np.sin(ang), np.zeros_like(ang), np.ones_like(ang)
    m = [[c, -s, o], [s, c, o], [o, o, u]] if axis == "z" else [[u, o, o], [o, c, -s], [o, s, c]]
    return np.moveaxis(np.array(m), -1, 0)


def horizons_xyz(body):
    """(jours depuis J2000, x, y) héliocentriques écliptiques J2000 (ua), d'après les éléments osculateurs."""
    with gzip.open(HORIZONS % body, "rt") as fh:
        rows = [ln.split(",") for ln in fh if ln.strip() and not ln.startswith("#")]
    a = np.array([[float(v) for v in r[:7]] for r in rows])
    jd, ec, inc, om, w, ma, sma = a.T
    m = np.radians(ma)
    e_an = m.copy()
    for _ in range(200):                                   # Kepler par point fixe (e < 0,21)
        e_an = m + ec * np.sin(e_an)
    nu = 2.0 * np.arctan2(np.sqrt(1.0 + ec) * np.sin(e_an / 2), np.sqrt(1.0 - ec) * np.cos(e_an / 2))
    r = sma * (1.0 - ec * np.cos(e_an))
    p = np.stack([r * np.cos(nu), r * np.sin(nu), np.zeros_like(r)], axis=-1)
    rm = _rot("z", np.radians(om)) @ _rot("x", np.radians(inc)) @ _rot("z", np.radians(w))
    x, y, _ = np.einsum("nij,nj->ni", rm, p).T
    return jd - ephem.J2000, x, y


def _err(a, b):
    return np.degrees(np.abs(F.wrap(np.asarray(a) - np.asarray(b))))


def machine_vs_de441(tower):
    """{"geo"|"sun", "helio" : {machine_max_deg, ephem_max_deg, machine_rms_deg, at_jours}} contre DE441."""
    p = tower.name
    j, xe, ye = horizons_xyz("earth")
    st = F.state_from_jours(p, j)
    out = tower.outputs_mech(st["L"], st["LT"])
    if p == "earth":
        refs = {"sun": (np.arctan2(-ye, -xe), ephem.sun_longitude(j)),
                "helio": (np.arctan2(ye, xe), ephem.helio_longitude("earth", j))}
    else:
        jp, x, y = horizons_xyz(p)
        assert np.allclose(jp, j)
        refs = {"geo": (np.arctan2(y - ye, x - xe), ephem.geo_longitude(p, j)),
                "helio": (np.arctan2(y, x), ephem.helio_longitude(p, j))}
    res = {"source": "JPL Horizons DE441 (research/sources/horizons), 2000–2100, pas de 10 j", "n": int(len(j)),
           "gating": False}
    for k, (ref, eph) in refs.items():
        em, ee = _err(out[k], ref), _err(eph, ref)
        i = int(np.argmax(em))
        res[k] = {"machine_max_deg": round(float(em.max()), 5), "machine_rms_deg": round(float(np.sqrt((em ** 2)
                  .mean())), 5), "at_jours": float(j[i]), "ephem_max_deg": round(float(ee.max()), 5)}
    return res
