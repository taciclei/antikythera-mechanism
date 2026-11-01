"""Tests de la tour de Mercure (résolveur de Kepler RK + ellipse à deux bras). Depuis v2/ :
$PY -m unittest tests.test_kepler_mercury -v

Lois exactes, boucle fermée sans point mort, contacts, tenue mécanique (§ 6.7), et fautes volontaires qui doivent
être détectées (rapport R_y/ρ_p faux, satellite à 15 dents, crémaillère décalée d'un dixième, goujon de guidage
déplacé, excentrique faux, intrus dans le plan du pignon, manchon du bras 1 au jeu ordinaire, arbre de W2 sans son
pont, guidage de la coulisse hors du plan du maneton, goujons sans tête, butées dans les lumières, porte-satellites
sans flasque, tenons des Oldham F et O dans les bossages).
"""
import math
import os
import sys
import unittest

import numpy as np

V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(V2, "tools", "kepler"))
sys.path.insert(0, os.path.join(V2, "tools"))

import arch as AR  # noqa: E402
import check_laws as CK  # noqa: E402
import check_space as CS  # noqa: E402
import ephem  # noqa: E402
import frame as F  # noqa: E402
import geom2d as G  # noqa: E402
import laws as LW  # noqa: E402
import motion as MO  # noqa: E402
import support as SU  # noqa: E402
import kparts as PT  # noqa: E402
import tower_mercury as TM  # noqa: E402

RNG = np.random.default_rng(11)


def fresh():
    MO.get_tower.cache_clear()
    return TM.build("mercury")


class TestMercuryLaws(unittest.TestCase):
    def test_closed_forms(self):
        el = F.ELEMENTS["mercury"]
        L = RNG.uniform(-10, 10, 2000)
        E = LW.kepler_E(L - el["varpi"], el["e"])
        self.assertLess(np.abs(E - el["e"] * np.sin(E) - (L - el["varpi"])).max(), 1e-13)
        x = LW.ellipse_arms(E, el["a"], el["e"], el["varpi"])
        self.assertLess(np.abs(F.wrap(F.lon_of_vec(x) - LW.kepler_true_lon(L, el["e"], el["varpi"]))).max(), 1e-12)
        self.assertLess(np.abs(np.hypot(x[:, 0], x[:, 1]) - el["a"] * (1 - el["e"] * np.cos(E))).max(), 1e-14)
        self.assertLess(np.abs(F.wrap(LW.kepler_true_lon(L, el["e"], el["varpi"])
                                      - F.lon_of_vec(LW.kepler_pos(L, el["a"], el["e"], el["varpi"])))).max(), 1e-12)

    def test_newton_loop(self):
        x, res = LW.newton_loop(lambda v: v - 0.2 * np.sin(v) - 1.0, np.zeros(5))
        self.assertLess(res, 1e-14)


class TestMercuryTower(unittest.TestCase):
    def setUp(self):
        self.t = fresh()

    def tearDown(self):
        MO.get_tower.cache_clear()

    def test_exactness_identity_and_loop(self):
        L, LT = RNG.uniform(-30, 30, 3000), RNG.uniform(-30, 30, 3000)
        r = CK.exactness(self.t, L, LT)
        self.assertTrue(r["ok"], r)
        self.assertLess(r["identity_G_minus_O_mm"], 1e-9)
        m = self.t.extra_checks(L[:500], LT[:500])
        self.assertTrue(m["ok"], m)
        e = self.t.e
        self.assertAlmostEqual(m["dMdE_min"], 1 - e, places=4)
        self.assertAlmostEqual(m["dMdE_max"], 1 + e, places=4)

    def test_contacts_and_space(self):
        items, _ = AR.apply_overrides(MO.built_towers())
        L, LT, _ = CS.states("mercury", quick=True)
        poses = self.t.pose_all(L, LT)
        r = CK.contacts(self.t, poses, L, LT, items)
        self.assertTrue(r["ok"], [x for x in r["rows"] if not x["ok"]])
        rows, worst = CS.own_interference(self.t, poses, CS.prepared(self.t))
        self.assertTrue(all(x["ok"] for x in rows), worst)
        self.assertTrue(CS.radial_check(self.t, poses)["ok"])

    def test_ephemerides_quick(self):
        j = np.arange(ephem.jours_from_date(2000, 1, 1.0), ephem.jours_from_date(2100, 1, 1.0), 5.0)
        st = F.state_from_jours("mercury", j)
        out = self.t.outputs_mech(st["L"], st["LT"])
        geo = np.degrees(np.abs(F.wrap(out["geo"] - ephem.geo_longitude("mercury", j)))).max()
        hel = np.degrees(np.abs(F.wrap(out["helio"] - ephem.helio_longitude("mercury", j)))).max()
        self.assertLess(geo, 0.26 * 1.2 + 0.01)
        self.assertLess(hel, 0.26 * 1.2 + 0.01)


class TestMercuryStrict(unittest.TestCase):
    """Fautes volontaires : chaque contrôle doit échouer."""

    def tearDown(self):
        MO.get_tower.cache_clear()

    def _contacts(self, t):
        items, _ = AR.apply_overrides([t])
        L, LT, _ = CS.states("mercury", quick=True)
        return CK.contacts(t, t.pose_all(L, LT), L, LT, items)

    def test_wrong_yoke_ratio(self):
        t = fresh()
        t.R_y *= 1.001                                   # maneton à 1,001·e·ρ_p/2
        r = CK.exactness(t, RNG.uniform(0, 7, 400), RNG.uniform(0, 7, 400))
        self.assertFalse(r["ok"])
        self.assertFalse(t.extra_checks(RNG.uniform(0, 7, 50), RNG.uniform(0, 7, 50))["ok"])

    def test_wrong_satellite_teeth(self):
        t = fresh()
        t.part("p2")["gear"]["teeth"] = 15
        self.assertFalse(self._contacts(t)["ok"])

    def test_rack_phase_and_line(self):
        t = fresh()
        t.part("cremaillere")["rack"]["x0"] += 0.1
        rows = [x for x in self._contacts(t)["rows"] if x["type"] == "rack_mesh"]
        self.assertFalse(rows[0]["ok"])
        t = fresh()
        t.part("cremaillere")["rack"]["pitch_y"] += 0.01
        rows = [x for x in self._contacts(t)["rows"] if x["type"] == "rack_mesh"]
        self.assertFalse(rows[0]["ok"])

    def test_guide_pin_moved(self):
        t = fresh()
        pv = t.part("goujon_g1")["motion"]["pivot"]
        t.part("goujon_g1")["motion"]["pivot"] = [pv[0] + 0.01 * t.n[0], pv[1] + 0.01 * t.n[1]]
        rows = [x for x in self._contacts(t)["rows"] if x.get("pin") == "mercury#goujon_g1"]
        self.assertFalse(rows[0]["ok"])

    def test_wrong_eccentric(self):
        t = fresh()
        t.eps *= 1.01
        r = CK.exactness(t, RNG.uniform(0, 7, 300), RNG.uniform(0, 7, 300))
        self.assertFalse(r["ok"])

    def test_intruder_in_pinion_plane(self):
        t = fresh()
        z = t.part("pignon")["z"]
        c = t.B + 15.0 * t.n
        t.add(PT.make(t.name, "intrus", "arm", z, "fixed", c, [G.shape(G.circle(0.8))], "intrus"))
        L, LT, _ = CS.states("mercury", quick=True)
        rows, _ = CS.own_interference(t, t.pose_all(L, LT), CS.prepared(t))
        self.assertTrue(any(not x["ok"] and "intrus" in x["a"] + x["b"] for x in rows))


class TestMercurySupport(unittest.TestCase):
    """§ 6.7 : bras 1 porté par l'excentrique (nid), arbre de W2 sur trois alésages alignés, coulisse guidée dans le
    plan du maneton ; chaque relâchement doit faire échouer le C2."""

    def tearDown(self):
        MO.get_tower.cache_clear()

    def _support(self, t):
        L, LT, _ = CS.states("mercury", quick=True)
        return SU.analyse(t, t.pose_all(L, LT), L, LT)

    @staticmethod
    def _pin(s, pid):
        return next(r for r in s["pins"] if r["pin"] == "mercury#" + pid)

    @staticmethod
    def _contacts(t):
        L, LT, _ = CS.states("mercury", quick=True)
        items, _ = AR.apply_overrides([t])
        return CK.contacts(t, t.pose_all(L, LT), L, LT, items)

    def test_support_ok(self):
        s = self._support(fresh())
        self.assertTrue(s["ok"], s["fails"])
        for r in s["pins"]:
            self.assertFalse(r["unbounded"], r)
            self.assertLessEqual(r["disp_mm"], PT.PIN_PLAY + 1e-12, r)
        b1 = next(b for b in s["bodies"] if b["body"] == "b1")
        self.assertEqual(b1["carriers"], ["se+se_e"])          # porté par le nid, pas par W0

    def test_loose_arm_sleeve_fails(self):
        t = fresh()
        c = next(c for c in t.contacts if c["type"] == "bearing" and c["bore"] == "mercury#manchon_b1")
        c["r_bore"] = c["r_shaft"] + PT.FIT                     # jeu ordinaire au lieu du palier de précision
        s = self._support(t)
        self.assertFalse(self._pin(s, "goupille_G")["ok"])

    def test_w2_without_bridge_fails(self):
        t = fresh()
        t.contacts = [c for c in t.contacts if not (c["type"] == "bearing" and c["bore"] == "mercury#pont_W2")]
        s = self._support(t)
        self.assertFalse(self._pin(s, "goupille_G")["ok"])

    def test_slider_guided_off_plane_fails(self):
        t = fresh()
        z0 = t.part("coulisse")["z"][0]
        for k in ("goujon_g1", "goujon_g2"):                    # goujons arrêtés au bas de la plaque, sans tête : le
            t.part(k)["z"] = [187.0, z0 + 0.5]                  # contact du maneton est hors de la zone guidée et
        t.contacts = [c for c in t.contacts                     # rien ne retient le basculement vers le haut
                      if not (c["type"] == "thrust" and c["part"].startswith("mercury#tete_"))]
        r = self._pin(self._support(t), "maneton")
        self.assertTrue(r["unbounded"])
        self.assertFalse(r["ok"])

    def test_rack_counts_in_c2(self):
        """La crémaillère (3,6 mm sous la plaque, même corps) compte au C2 le long de sa ligne : bornée par les
        collets et les têtes des goujons ; sans les têtes, le basculement autour de la normale à la glissière est
        libre et le contact pignon/crémaillère échoue (il passait inaperçu avant le 2026-10-07)."""
        s = self._support(fresh())
        r = next(x for x in s["pins"] if x.get("type") == "rack_mesh")
        self.assertEqual((r["pin"], r["slot_part"]), ("mercury#pignon", "mercury#cremaillere"))
        self.assertFalse(r["unbounded"])
        self.assertTrue(r["ok"])
        self.assertGreater(r["disp_slot_mm"], 0.0)
        self.assertIn("retenu par 4 butées", r["note"])
        t = fresh()
        t.contacts = [c for c in t.contacts if not (c["type"] == "thrust" and c["part"].startswith("mercury#tete_"))]
        r = next(x for x in self._support(t)["pins"] if x.get("type") == "rack_mesh")
        self.assertTrue(r["unbounded"])
        self.assertFalse(r["ok"])

    def test_guide_stops_are_real_faces(self):
        """Collets et têtes : jeu 0,005–0,05 mm, anneau de contact sur la matière de la plaque dans toutes ses
        positions (hors des lumières des goujons)."""
        t = fresh()
        rows = [x for x in self._contacts(t)["rows"] if x["type"] == "thrust" and x["stop"] == "mercury#coulisse"]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(x["ok"] and x["matter_stop"] for x in rows), rows)
        for c in t.contacts:                                    # anneau dans la lumière : refusé
            if c["type"] == "thrust" and c["stop"] == "mercury#coulisse":
                c["r_in"], c["r_out"] = 1.0, 2.0
        rows = [x for x in self._contacts(t)["rows"] if x["type"] == "thrust" and x["stop"] == "mercury#coulisse"]
        self.assertTrue(all(not x["matter_stop"] and not x["ok"] for x in rows))

    def test_carrier_needs_its_lower_plate(self):
        """Porte-satellites : flasque sur l'axe B et pignon sur le manchon s2 (portée 8,2 mm, C1 du nid) ; sans le
        flasque il ne tient que par 1,5 mm (le C1, étendu aux descendants du nid, échoue)."""
        s = self._support(fresh())
        car = next(b for b in s["bodies"] if b["body"] == "carrier")
        self.assertAlmostEqual(car["span_mm"], 8.2, places=6)
        self.assertGreaterEqual(car["c1_span_ratio"], SU.SPAN_RATIO)
        t = fresh()
        t.contacts = [c for c in t.contacts if not (c["type"] == "bearing" and c["bore"] == "mercury#flasque")]
        s = self._support(t)
        self.assertTrue(any(f.startswith("C1 carrier") for f in s["fails"]), s["fails"])


class TestMercuryOldhamLugs(unittest.TestCase):
    """Tenons des Oldham F et O (2026-10-07) : volume des tenons dans le contrôle d'interférence, rainures hors des
    portées des suiveurs sur leurs bossages."""

    def tearDown(self):
        MO.get_tower.cache_clear()

    def _state(self, t):
        L, LT, _ = CS.states("mercury", quick=True)
        return L, LT, t.pose_all(L, LT)

    def test_lugs_clear_of_bosses(self):
        t = fresh()
        _, _, poses = self._state(t)
        rows, _ = CS.own_interference(t, poses, CS.prepared(t))
        lugs = [r for r in rows if r.get("lugs")]
        self.assertTrue(lugs and all(r["ok"] for r in lugs), [r for r in lugs if not r["ok"]])
        self.assertFalse(any(r["b"] == "mercury#bossage_F" for r in lugs))     # F : 0,3 mm au-dessus du bossage
        o = next(r for r in lugs if r["b"] == "mercury#bossage_O")              # O : tenons au-delà du bossage
        self.assertGreaterEqual(o["min_mm"], CS.CLEAR)

    def test_lugs_into_boss_are_caught(self):
        t = fresh()                                             # disque F redescendu de 0,7 mm (pile d'avant)
        z = t.part("oldham_F")["z"]
        t.part("oldham_F")["z"] = [z[0] - 0.7, z[1] - 0.7]
        _, _, poses = self._state(t)
        rows, _ = CS.own_interference(t, poses, CS.prepared(t))
        self.assertTrue(any(not r["ok"] and r.get("lugs") and r["b"] == "mercury#bossage_F" for r in rows))

    def test_groove_through_journal_is_caught(self):
        t = fresh()                                             # rainures du suiveur O jusque dans son alésage
        t.part("suiveur_O")["grooves"][0]["g_in"] = 2.5
        L, LT, poses = self._state(t)
        items, _ = AR.apply_overrides([t])
        r = next(x for x in CK.contacts(t, poses, L, LT, items)["rows"]
                 if x["type"] == "oldham" and x["mid"] == "mercury#oldham_O")
        self.assertFalse(r["groove_journal_hub2"]["ok"])
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
