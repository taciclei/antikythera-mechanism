"""Tests de la tour de Mars (EQE). Lancer depuis v2/ : $PY -m unittest tests.test_kepler_mars -v

Ils vérifient la formule EQE contre Kepler exact, l'exactitude des lois de la tour, la cohérence avec trains.json,
et que les contrôles NE SONT PAS indulgents pour cette tour (calage de l'excentrique faux, épicyclet retourné,
arbre fixe déplacé d'un centième, moyeu qui déborde, roue de prise mal placée, bague excentrique sans son pont,
ajustement ordinaire ou alésages mal alignés au bout du bras 1).
"""
import copy
import math
import os
import sys
import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(V2, "tools", "kepler"))
sys.path.insert(0, os.path.join(V2, "tools"))

import arch as AR  # noqa: E402
import check_laws as CK  # noqa: E402
import check_space as CS  # noqa: E402
import frame as F  # noqa: E402
import laws as LW  # noqa: E402
import motion as MO  # noqa: E402
import kparts as PT  # noqa: E402
import support as SU  # noqa: E402
import tower_mars as TM  # noqa: E402

RNG = np.random.default_rng(11)
EL = F.ELEMENTS["mars"]
ORIG_LOAD = F._load


def fresh():
    return TM.build("mars")


class TestEQE(unittest.TestCase):
    def test_eqe_vs_kepler(self):
        L = np.linspace(0, 2 * np.pi, 50001)
        a, e, w = EL["a"], EL["e"], EL["varpi"]
        xk = LW.kepler_pos(L, a, e, w)
        dp = lambda x: float(np.hypot(*(x - xk).T).max() / a)  # noqa: E731
        da = lambda x: float(np.degrees(np.abs(F.wrap(F.lon_of_vec(x) - F.lon_of_vec(xk)))).max())  # noqa: E731
        xe = LW.eqe_pos(L, a, e, w)
        self.assertLess(dp(xe), 5.0e-4)                  # mechanisms.md § 1.4 : 0,00049
        self.assertLess(da(xe), 0.020)                   # 0,019°
        xq = LW.equant_pos(LW.equant_phi_c(L, e, w), a, e, w)
        self.assertGreater(da(xq), 0.14)                 # l'équant seul : 0,149°
        k = e * e / 4
        xs = LW.centre_offset(a, e, w) + a * (1 - k) * F.u(LW.equant_phi_c(L, e, w)) - a * k * F.u(3 * L - 2 * w)
        self.assertGreater(dp(xs), 4e-3)                 # épicyclet retourné : pire que l'équant

    def test_kepler_pos_is_exact(self):
        L = RNG.uniform(-10, 10, 2000)
        x = LW.kepler_pos(L, 1.0, EL["e"], EL["varpi"])
        r = np.hypot(*x.T)
        E = LW.kepler_E(L - EL["varpi"], EL["e"])
        np.testing.assert_allclose(r, 1 - EL["e"] * np.cos(E), atol=1e-13)


class TestMarsTower(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = MO.get_tower("mars")

    def test_trains_consistency(self):
        sh = {s["id"]: s for s in F._load(F.TRAINS_JSON)["shafts"]}
        self.assertEqual(Fraction(sh["mars_epicyclet"]["ratio"]), 3)
        self.assertEqual(Fraction(sh["mars_epicyclet"]["rate_turns_per_day"]), 3 * F.RATES["mars"])
        self.assertEqual(Fraction(TM.Z_A * TM.Z_C, TM.Z_B * TM.Z_D), 3)
        epi = sh["mars_epicyclet"]                       # mêmes roues que la tour, même sens que L
        self.assertEqual(epi["stages"], [[TM.Z_A, TM.Z_B, "external"], [TM.Z_C, TM.Z_D, "external"]])
        self.assertEqual(epi["phys"], sh["mars_L"]["phys"])
        self.assertEqual([g["centre_distance_mm"] for g in epi["geometry"]], [self.t.dBE, self.t.dBE])
        self.assertEqual(self.t.requested_changes, [])

    def test_trains_mismatch_detected(self):
        """Un trains.json qui décrirait encore l'étage unique 60:20 (phys −1) est refusé à la construction."""
        data = copy.deepcopy(F._load(F.TRAINS_JSON))
        epi = [s for s in data["shafts"] if s["id"] == "mars_epicyclet"][0]
        epi.update(stages=[[60, 20, "external"]], modules_mm=["1/2"], phys=-1,
                   geometry=[{"pitch_d_mm": [30.0, 10.0], "centre_distance_mm": 20.0}])
        with mock.patch.object(F, "_load", lambda path: data if path == F.TRAINS_JSON else ORIG_LOAD(path)):
            with self.assertRaises(ValueError):
                TM.epicyclet_train()

    def test_dimensions(self):
        t = self.t
        z0, zi, z2 = t.teeth
        self.assertEqual(z0, z2)
        self.assertAlmostEqual(t.A1, TM.M * (z0 + zi), places=12)
        self.assertAlmostEqual(t.A1, t.s * EL["a"] * (1 - EL["e"] ** 2 / 4), places=12)
        self.assertAlmostEqual(t.eps, t.s * EL["a"] * EL["e"] ** 2 / 4, places=15)
        self.assertAlmostEqual(math.hypot(*t.ecc_local), t.eps, places=15)
        for p, q, d in ((t.CT, t.BT, t.dBT), (t.A, t.BT, t.dBT), (t.A, t.BE, t.dBE)):
            self.assertAlmostEqual(float(np.hypot(*(q - p))), d, places=12)
        self.assertLess(t.eps, 0.09)                     # ≈ 0,087 mm annoncé (mechanisms.md § 2.3)

    def test_exactness_identity_and_helio_point(self):
        t = self.t
        L, LT = RNG.uniform(-30, 30, 4000), RNG.uniform(-30, 30, 4000)
        r = CK.exactness(t, L, LT)
        self.assertTrue(r["ok"], r)
        self.assertLess(r["identity_G_minus_O_mm"], 1e-9)
        self.assertLess(r["max_rad"]["epi"], 1e-9)
        b = t.bodies(L, LT)
        tp = np.stack(b["b2"][:2], -1) - t.F                  # pied de B2 vu de F = s·X_p (EQE)
        np.testing.assert_allclose(tp, t.s * LW.eqe_pos(L, EL["a"], EL["e"], EL["varpi"]), atol=1e-9)

    def test_contacts_and_space_quick(self):
        t = self.t
        items, _ = AR.apply_overrides(MO.built_towers())
        L, LT, _ = CS.states("mars", quick=True)
        poses = t.pose_all(L, LT)
        r = CK.contacts(t, poses, L, LT, items)
        self.assertTrue(r["ok"], [x for x in r["rows"] if not x["ok"]])
        rows, worst = CS.own_interference(t, poses, CS.prepared(t))
        self.assertTrue(all(x["ok"] for x in rows), worst)
        self.assertTrue(CS.fab_check(t)["ok"])
        self.assertTrue(CS.radial_check(t, poses)["ok"])
        self.assertTrue(CS.plates_check(t, poses)["ok"])

    def test_prise_at_axis_partner_unmoved(self):
        t = self.t
        self.assertNotIn("orr_mars#prise", [o["id"] for o in t.overrides])
        partner = AR.item("orr_mars#prise")
        self.assertAlmostEqual(float(np.hypot(*(np.array(partner["c"]) - t.A))), 23.0, places=9)


class TestMarsCheckersAreStrict(unittest.TestCase):
    """Fautes volontaires sur la tour de Mars : chaque contrôle doit échouer."""

    def test_wrong_eccentric_phase(self):
        t = fresh()
        t.alpha += 1e-3
        t.ecc_local = (t.eps * math.cos(t.alpha), t.eps * math.sin(t.alpha))
        r = CK.exactness(t, RNG.uniform(0, 7, 500), RNG.uniform(0, 7, 500))
        self.assertFalse(r["ok"])

    def test_reversed_epicyclet_fails_ephemerides(self):
        t = fresh()
        t.ecc_local = (-t.ecc_local[0], -t.ecc_local[1])
        r = CK.exactness(t, RNG.uniform(0, 7, 500), RNG.uniform(0, 7, 500))
        self.assertFalse(r["ok"])
        e = CK.ephemerides(t, quick=True)
        self.assertGreater(e["helio"]["max_deg"], 0.2, e)              # 0,069° avec le bon sens

    def test_shifted_fixed_arbor_breaks_mesh(self):
        t = fresh()
        t.BE = t.BE + np.array([0.01, 0.0])
        items, _ = AR.apply_overrides([t])
        L, LT, _ = CS.states("mars", quick=True)
        r = CK.contacts(t, t.pose_all(L, LT), L, LT, items)
        bad = [x for x in r["rows"] if not x["ok"]]
        self.assertTrue(any(x["type"] == "mesh" for x in bad), bad)

    def test_oversized_hub_detected(self):
        t = fresh()
        t.part("moyeu_p")["shapes"] = [PT.ring_shape(14.2, 0.0)]       # touche l'arbre B_E (r 15 − 0,75)
        L, LT, _ = CS.states("mars", quick=True)
        rows, worst = CS.own_interference(t, t.pose_all(L, LT), CS.prepared(t))
        self.assertTrue(any(not x["ok"] and "moyeu_p" in x["a"] + x["b"] for x in rows), worst)

    def test_gear_root_wall_checked(self):
        t = fresh()
        self.assertTrue(CS.fab_check(t)["ok"])
        g = t.part("roue_p")                                             # trou décentré près du pied de denture
        g["shapes"][0]["holes"].append(TM.G.circle(0.3, (11.0 - 0.3 - 0.5, 0.0), solid=False))
        self.assertFalse(CS.fab_check(t)["ok"])

    def test_misplaced_prise_detected(self):
        t = fresh()
        t.A = t.A + np.array([0.0, 0.01])                                # nid (et roue de prise) décalé
        items, _ = AR.apply_overrides([t])
        L, LT, _ = CS.states("mars", quick=True)
        r = CK.contacts(t, t.pose_all(L, LT), L, LT, items)
        self.assertFalse(r["ok"])


def support(t):
    L, LT, _ = CS.states("mars", quick=True)
    return SU.analyse(t, t.pose_all(L, LT), L, LT)


class TestMarsSupport(unittest.TestCase):
    """Tenue mécanique (§ 6.7) : la bague excentrique est tenue sur 7,9 mm par trois alésages du bras 1 repris en
    ligne (fusée, pont, bras) ; le pied de B2 et la goupille G restent sous 0,02 mm de déport."""

    def tearDown(self):
        MO.get_tower.cache_clear()

    def test_support_passes(self):
        r = support(fresh())
        self.assertTrue(r["ok"], r["fails"])
        pins = {x["pin"]: x for x in r["pins"]}
        for k in ("mars#arbre_B2", "mars#goupille_G"):
            self.assertLessEqual(pins[k]["disp_mm"], PT.PIN_PLAY)
        v2 = [b for b in r["bodies"] if b["body"] == "v2"][0]
        self.assertEqual(v2["carriers"], ["sp"])
        self.assertAlmostEqual(v2["span_mm"], TM.Z["b1"][1] - TM.Z["W"][0], places=9)
        self.assertAlmostEqual(v2["fit_mm"], PT.FIT_FINE + PT.COAX_LINE, places=9)

    def test_bague_without_bridge_fails_c2(self):
        """Bague tenue par le seul bras 1 (fusée et pont retirés) : le pied de B2 déporte de 0,2 mm."""
        t = fresh()
        t.contacts = [c for c in t.contacts if not (c["type"] == "bearing" and c["shaft"] == "mars#bague_V2"
                                                    and c["bore"] in ("mars#fusee_1", "mars#pont_1"))]
        r = support(t)
        self.assertTrue(any(f.startswith("C2 mars#arbre_B2") for f in r["fails"]), r["fails"])

    def test_ordinary_fit_or_misaligned_bores_fail_c2(self):
        for fit, coax in ((PT.FIT, PT.COAX_LINE), (PT.FIT_FINE, 0.02)):
            t = fresh()
            for c in t.contacts:
                if c["type"] == "bearing" and c["shaft"] == "mars#bague_V2":
                    c["r_bore"], c["coax"] = c["r_shaft"] + fit, coax
            r = support(t)
            self.assertFalse(r["ok"], (fit, coax))
            self.assertTrue(any(f.startswith("C2 mars#arbre_B2") for f in r["fails"]), r["fails"])

    def test_bridge_is_one_brazed_body(self):
        """Pont, fusée, colonne et bras 1 forment un seul corps (S_p) ; la colonne est emboîtée ≥ 1 mm des deux côtés
        et évite V2 et le fou de V."""
        t = fresh()
        asm = SU.assemblies(t)
        self.assertEqual(len({asm["mars#" + k] for k in ("bras1", "pont_1", "fusee_1", "colonne_1", "arbre_p")}), 1)
        col = t.part("colonne_1")
        for k in ("bras1", "pont_1"):
            zp = t.part(k)["z"]
            self.assertGreaterEqual(min(col["z"][1], zp[1]) - max(col["z"][0], zp[0]), 1.0 - 1e-9)
        c = np.array(t.part("bras1")["col_at"])
        tip, stud = np.array(t.part("bras1")["tip_at"]), np.array(t.part("bras1")["stud_at"])
        z0, zi, _ = t.teeth
        self.assertGreaterEqual(np.hypot(*(c - tip)) - TM.COL_R - PT.gear_tip_r(z0, TM.M), 0.5)
        self.assertGreaterEqual(np.hypot(*(c - stud)) - TM.COL_R - PT.gear_tip_r(zi, TM.M), 0.5)


if __name__ == "__main__":
    unittest.main()
