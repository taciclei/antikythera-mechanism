"""Classe de base d'une tour de Kepler : pièces, contacts voulus, overrides, lois (point d'extension).

Une tour concrète (tower_eq.py, earth_master.py, tower_mars.py, tower_mercury.py) fournit :
- `parts` (parts.make…) et `contacts` (ajoutés par les méthodes ci-dessous, qui remplissent aussi `links`) ;
- `bodies(L, LT)` → {corps: (x, y, θ)} calculés **à partir de la géométrie des pièces** (tableaux (S,)) ;
- `outputs_mech(L, LT)` et `outputs_closed(L, LT)` → {"geo"|"helio"|"sun"|"phi_p"|"phi_t": longitudes (S,)} ;
- facultatif : `identity(L, LT)` → (G − O mécanique, s·(X_p − X_T) forme fermée), (S, 2) chacun ;
- facultatif : `transmissions(L, LT)` → {contact: angles (S,)} pour les goupilles menées par une rainure ;
- `overrides`, `replaces`, `inputs`, `outputs`, `budget_z`, `params`, `budgets` (écarts admis, degrés).
"""
import numpy as np

import frame as F
import kparts as PT

# budget § 2.5 de mechanisms.md (géométrie totale, degrés) ; seuil = budget × 1,2 + 0,01
BUDGET_DEG = {"mercury": 0.26, "venus": 0.21, "mars": 0.24, "jupiter": 0.07, "saturn": 0.08, "uranus": 0.05,
              "neptune": 0.02, "sun": 0.01}


def threshold_deg(key):
    return BUDGET_DEG[key] * 1.2 + 0.01


class Tower:
    kind = "base"

    def __init__(self, name):
        self.name = name
        self.axis = tuple(F.TOWERS[name])
        self.parts, self.contacts, self.overrides = [], [], []
        self.replaces = ["terre_maitre"] if name == "earth" else ["uak_%s" % name, "mod_%s" % name]
        self.inputs, self.outputs, self.budget_z, self.params = [], [], [], {}
        self.arch_links = []          # (id pièce, id architecture, type)
        self.notes = []

    # ---------------------------------------------------------------- construction
    def add(self, part):
        if any(p["id"] == part["id"] for p in self.parts):
            raise ValueError("id en double : %s" % part["id"])
        self.parts.append(part)
        return part

    def part(self, pid):
        if "#" not in pid:
            pid = "%s#%s" % (self.name, pid)
        for p in self.parts:
            if p["id"] == pid:
                return p
        raise KeyError(pid)

    def _link(self, a, b):
        pa, pb = self.part(a), self.part(b)
        if pb["id"] not in pa["links"]:
            pa["links"].append(pb["id"])
        if pa["id"] not in pb["links"]:
            pb["links"].append(pa["id"])

    def _is_own(self, pid):
        try:
            self.part(pid)
            return True
        except KeyError:
            return False

    def _full(self, pid):
        return self.part(pid)["id"]

    def pin_slot(self, pin, slot_part, slot=0, driver="slot"):
        """Goupille dans une rainure (driver : « slot » = la rainure mène la pièce de la goupille, « pin »)."""
        self.contacts.append({"type": "pin_slot", "pin": self._full(pin), "slot_part": self._full(slot_part),
                              "slot": slot, "driver": driver})
        self._link(pin, slot_part)

    def mesh(self, a, b):
        """Engrènement (b peut être une pièce d'architecture.json)."""
        own_b = self._is_own(b)
        self.contacts.append({"type": "mesh", "a": self._full(a), "b": self._full(b) if own_b else b,
                              "arch": not own_b})
        if own_b:
            self._link(a, b)
        else:
            self.link_arch(a, b, "mesh")

    def oldham(self, hub1, mid, hub2):
        self.contacts.append({"type": "oldham", "hub1": self._full(hub1), "mid": self._full(mid),
                              "hub2": self._full(hub2)})
        self._link(mid, hub1)
        self._link(mid, hub2)

    def bearing(self, shaft, bore, r_shaft, r_bore, shaft_at=(0.0, 0.0), bore_at=(0.0, 0.0), coax=None):
        """Palier : `shaft` (rayon r_shaft, centre local shaft_at) tourne dans l'alésage r_bore (centre local bore_at)
        de `bore` ; les deux centres doivent coïncider dans tous les états. `coax` (mm) : défaut de coaxialité admis
        entre cet alésage et les autres paliers du même arbre quand ils sont dans des pièces assemblées (alésées en
        ligne) ; support.py l'ajoute au jeu radial."""
        c = {"type": "bearing", "shaft": self._full(shaft), "bore": self._full(bore),
             "r_shaft": float(r_shaft), "r_bore": float(r_bore),
             "shaft_at": [float(v) for v in shaft_at], "bore_at": [float(v) for v in bore_at]}
        if coax is not None:
            c["coax"] = float(coax)
        self.contacts.append(c)
        self._link(shaft, bore)

    def fixed(self, a, b, note="solidaires"):
        """Assemblage rigide (même corps ou pièces fixes entre elles)."""
        self.contacts.append({"type": "fixed", "a": self._full(a), "b": self._full(b), "note": note})
        self._link(a, b)

    def thrust(self, part, stop, side, r_in, r_out, note="butée", sector=None):
        """Butée axiale : la face de `part` tournée vers `stop` (côté « + » : stop au-dessus, z croissant ; « − » :
        au-dessous) frotte sur `stop` avec un jeu (écart des faces en z) ; anneau de contact [r_in, r_out] autour de
        l'axe de `part` (son origine locale). `sector` = (a0, a1) : secteur angulaire (radians, repère machine, sens
        trigonométrique de a0 vers a1) où la face de `stop` existe (lèvre en arc) ; None = anneau complet.
        Contrôlé par check_laws (jeu, matière des deux pièces sur l'anneau) ; lu par support.py."""
        self.contacts.append({"type": "thrust", "part": self._full(part), "stop": self._full(stop), "side": side,
                              "r_in": float(r_in), "r_out": float(r_out), "note": note,
                              "sector": None if sector is None else [float(sector[0]), float(sector[1])]})
        self._link(part, stop)

    def link_arch(self, part, item, kind, r_shaft=None, r_bore=None, guide_z=None):
        """Contact voulu avec une pièce d'architecture.json (arbre, roue partenaire, tringle). `guide_z` (palier
        seulement) : étendue en z du guidage par l'architecture quand la pièce prolonge un arbre d'architecture
        (bout de l'arbre L, guidé dans le tube Y sur toute sa longueur) ; défaut : le z de la pièce."""
        pid = self._full(part)
        self.arch_links.append({"part": pid, "item": item, "type": kind, "r_shaft": r_shaft, "r_bore": r_bore})
        if guide_z is not None:
            self.arch_links[-1]["guide_z"] = [float(guide_z[0]), float(guide_z[1])]
        p = self.part(pid)
        if item not in p["links"]:
            p["links"].append(item)

    def override(self, item, **fields):
        d = {"id": item}
        d.update(fields)
        self.overrides.append(d)

    # ---------------------------------------------------------------- poses
    def bodies(self, L, LT):  # pragma: no cover - abstrait
        raise NotImplementedError

    def pose_all(self, L, LT):
        """{id: (x, y, θ)} tableaux (S,) pour toutes les pièces."""
        L = np.atleast_1d(np.asarray(L, float))
        LT = np.atleast_1d(np.asarray(LT, float))
        b = self.bodies(L, LT)
        z = np.zeros_like(L)
        out = {}
        for p in self.parts:
            name = PT.body_of(p)
            if name is None:
                out[p["id"]] = (z + p["motion"]["pivot"][0], z + p["motion"]["pivot"][1], z)
            else:
                x, y, t = b[name]
                out[p["id"]] = (np.broadcast_to(x, L.shape).astype(float), np.broadcast_to(y, L.shape).astype(float),
                                np.broadcast_to(t, L.shape).astype(float))
        return out

    def outputs_mech(self, L, LT):  # pragma: no cover
        raise NotImplementedError

    def outputs_closed(self, L, LT):  # pragma: no cover
        raise NotImplementedError

    def identity(self, L, LT):
        return None

    def transmissions(self, L, LT):
        return {}

    # ---------------------------------------------------------------- résumé
    def summary(self):
        return {"tower": self.name, "kind": self.kind, "axis": list(self.axis), "n_parts": len(self.parts),
                "params": self.params}
