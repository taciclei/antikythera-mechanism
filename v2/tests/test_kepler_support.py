"""Tests du contrôle de tenue mécanique des tours de Kepler (tools/kepler/support.py, § 6.7 du rapport).

Lancer depuis v2/ : $PY -m unittest tests.test_kepler_support -v

Comme pour les autres contrôles, les tests injectent des fautes (second palier du nid retiré, lèvre retirée, pont de
l'arbre de W2 retiré, ajustement ordinaire au lieu du palier de précision, alésages de W2 mal alignés, butée trop
lâche ou posée sur un trou, guidage d'architecture hors de la pièce, corps sans palier) : chaque critère doit échouer
comme il doit.
"""
import math
import os
import sys
import unittest

V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(V2, "tools", "kepler"))
sys.path.insert(0, os.path.join(V2, "tools"))

import arch as AR  # noqa: E402
import check_laws as CK  # noqa: E402
import check_space as CS  # noqa: E402
import motion as MO  # noqa: E402
import kparts as PT  # noqa: E402
import support as SU  # noqa: E402
import verify as VF  # noqa: E402


def fresh(p):
    """Tour reconstruite (hors cache) : les tests la modifient."""
    MO.get_tower.cache_clear()
    return __import__(MO.TOWER_MODULES[p]).build(p)


def run(t):
    L, LT, _ = CS.states(t.name, quick=True)
    return SU.analyse(t, t.pose_all(L, LT), L, LT)


def contacts(t):
    L, LT, _ = CS.states(t.name, quick=True)
    items, _ = AR.apply_overrides([t])
    return CK.contacts(t, t.pose_all(L, LT), L, LT, items)


def drop(t, pred):
    n = len(t.contacts)
    t.contacts = [c for c in t.contacts if not pred(c)]
    assert len(t.contacts) < n, "faute non injectée"


class TestSupportVerdicts(unittest.TestCase):
    def tearDown(self):
        MO.get_tower.cache_clear()

    def test_equant_and_earth_towers_are_held(self):
        for p in ("earth", "jupiter", "venus"):
            r = run(fresh(p))
            self.assertTrue(r["ok"], (p, r["fails"]))
        r = run(fresh("jupiter"))
        h = [b for b in r["bodies"] if b["body"] == "h"][0]
        self.assertEqual(r["nest_roots"], ["h"])
        self.assertGreaterEqual(h["c1_span_ratio"], SU.SPAN_RATIO)
        crank = [b for b in r["bodies"] if b["body"] == "crank_t+pin_t"][0]
        self.assertTrue(crank["stops"]["+"] and crank["stops"]["-"])
        self.assertLess(crank["c3_plate_ld"], SU.PLATE_LD)

    def test_w2_arbor_two_precision_journals(self):
        """Arbre de W2 (tours à équant) : bras 1 + pont brasés et alésés en ligne, portée 11,4 mm, jeu 5 µm plus la
        coaxialité de l'alésage en ligne (3 µm) → α = 2·(0,005 + 0,003)/11,4."""
        t = fresh("saturn")
        r = run(t)
        w2 = [b for b in r["bodies"] if b["body"] == "b2+g+w2"][0]
        self.assertAlmostEqual(w2["span_mm"], 11.4, places=6)
        self.assertAlmostEqual(w2["alpha_rel_mrad"], 1e3 * 2 * (PT.FIT_FINE + PT.COAX_LINE) / 11.4, places=2)
        foot = [x for x in r["pins"] if x["pin"].endswith("arbre_W2")][0]
        self.assertLess(foot["disp_mm"], 0.005)          # était 0,219 mm avant le pont
        self.assertTrue(all(c.get("coax") == PT.COAX_LINE for c in t.contacts
                            if c["type"] == "bearing" and c["shaft"].endswith("#arbre_W2")))

    def test_w2_coaxiality_is_counted(self):
        """Sans le défaut de coaxialité, α serait plus petit : le contrôle le compte bien."""
        t = fresh("neptune")
        for c in t.contacts:
            if c["type"] == "bearing" and c["shaft"].endswith("#arbre_W2"):
                c["coax"] = 0.05
        r = run(t)
        g = [x for x in r["pins"] if x["pin"].endswith("goupille_G")][0]
        self.assertFalse(g["ok"])

    def test_thrust_faces_do_not_widen_the_guided_zone(self):
        """Mars, suiveur O guidé par les faces du pont : la goupille G engage sous ses paliers ; le basculement α_face
        y déporte le suiveur (les faces limitent α, pas la translation)."""
        r = run(fresh("mars"))
        fo = [b for b in r["bodies"] if b["body"] == "fol_o"][0]
        self.assertEqual(fo["zone"], fo["z"])
        g = [x for x in r["pins"] if x["pin"] == "mars#goupille_G"][0]
        want = fo["alpha_rel_mrad"] * 1e-3 * (fo["z"][0] - g["z_engagement"])
        self.assertAlmostEqual(g["disp_slot_mm"], want, places=4)
        self.assertGreater(g["disp_slot_mm"], 0.0)

    def test_mercury_slider_side_is_computed(self):
        """Coulisse de Mercure : côté rainure calculé (rotation dans le jeu des goujons, basculements). Les goujons
        montent jusqu'au plan du maneton et guident la plaque même : le basculement autour de la normale à la
        glissière agit à 0 mm du plan des goujons, le contact maneton/coulisse est borné."""
        r = run(fresh("mercury"))
        rows = {x["pin"]: x for x in r["pins"] if x["slot_part"] in ("mercury#coulisse", "mercury#cremaillere")}
        m = rows["mercury#maneton"]
        self.assertFalse(m["unbounded"])
        self.assertIsNotNone(m["disp_mm"])
        self.assertLessEqual(m["disp_mm"], SU.PIN_DISP_MAX)
        self.assertGreater(m["disp_slot_mm"], 0.0)       # rotation dans le jeu des goujons : comptée
        self.assertTrue(m["ok"])
        self.assertIn("à 0.00 mm du plan des goujons", m["note"])
        for k in ("mercury#goujon_g1", "mercury#goujon_g2"):
            self.assertEqual(rows[k]["disp_slot_mm"], 0.0)
            self.assertTrue(rows[k]["ok"])

    def test_mars_and_mercury_are_held(self):
        """Mars (pont du bras 1 : fusée, pont, bras 1 alésés en ligne sur la bague excentrique) et Mercure (bras 1 sur
        l'excentrique par son manchon, arbre de W2 sur trois alésages en ligne, goujons au plan du maneton) passent
        C0–C3 ; chaque contact goupille/rainure reste dans le jeu de 0,02 mm (study/kepler.md § 9)."""
        for p in ("mars", "mercury"):
            r = run(fresh(p))
            self.assertTrue(r["ok"], (p, r["fails"]))
            for x in r["pins"]:
                self.assertFalse(x["unbounded"], (p, x["pin"]))
                self.assertLessEqual(x["disp_mm"], SU.PIN_DISP_MAX, (p, x["pin"]))

    def test_verify_gates_support(self):
        """verify refuse une tour dont la tenue échoue : Mars privé des paliers de fusée et de pont de sa bague."""
        t = fresh("mars")
        t.contacts = [c for c in t.contacts if not (c["type"] == "bearing" and c["shaft"] == "mars#bague_V2"
                                                    and c["bore"] in ("mars#fusee_1", "mars#pont_1"))]
        items, _ = AR.apply_overrides(MO.built_towers())
        ok, res, rc, *_ = VF.check_tower(t, items, quick=True)
        self.assertFalse(ok)
        self.assertIn("support", res["summary"]["failed"])
        self.assertTrue(any(x.startswith("tenue mécanique") for x in rc))


class TestSupportIsStrict(unittest.TestCase):
    """Fautes volontaires : chaque critère doit échouer."""

    def tearDown(self):
        MO.get_tower.cache_clear()

    def test_nest_without_second_journal_fails_c1(self):
        t = fresh("jupiter")
        drop(t, lambda c: c["type"] == "bearing" and c["bore"].endswith("#palier_H"))
        r = run(t)
        self.assertTrue(any(f.startswith("C1 h") for f in r["fails"]), r["fails"])

    def test_plate_without_lip_fails_c3(self):
        for p in ("neptune", "earth", "mars", "mercury"):
            t = fresh(p)
            drop(t, lambda c: c["type"] == "thrust" and c["side"] == "+")
            r = run(t)
            self.assertTrue(any(f.startswith("C3 ") for f in r["fails"]), (p, r["fails"]))

    def test_w2_without_bridge_fails_c2(self):
        t = fresh("uranus")
        drop(t, lambda c: c["type"] == "bearing" and c["bore"].endswith("#pont_W2"))
        r = run(t)
        self.assertTrue(any(f.startswith("C2 uranus#arbre_W2") for f in r["fails"]), r["fails"])

    def test_w2_ordinary_fit_fails_c2_at_g(self):
        """Ajustement ordinaire (jeu 0,02) au lieu du palier de précision : G déporté de 2·(0,02 + 0,003)/11,4 ×
        11,95 mm (jeu plus coaxialité de l'alésage en ligne)."""
        t = fresh("venus")
        for c in t.contacts:
            if c["type"] == "bearing" and c["shaft"].endswith("#arbre_W2"):
                c["r_bore"] = c["r_shaft"] + PT.FIT
        r = run(t)
        g = [x for x in r["pins"] if x["pin"].endswith("goupille_G")][0]
        self.assertAlmostEqual(g["disp_mm"], 2 * (PT.FIT + PT.COAX_LINE) / 11.4 * 11.95, places=3)
        self.assertFalse(g["ok"])

    def test_nest_descendants_judged_by_c1_and_text_reading_published(self):
        """Nid coaxial : C1 juge la racine H et (plus strict que le contrat) ses descendants coaxiaux S_T et S_p ;
        le C2 lu au texte du § 6.7 (chaîne arrêtée aux seules racines) est publié hors verdict, en attendant la
        décision du propriétaire sur la lecture du nid."""
        r = run(fresh("venus"))
        self.assertEqual(r["nest_reading"]["descendants"], ["crank_p+pin_p", "st"])
        for b in (b for b in r["bodies"] if b["body"] in ("h", "st", "crank_p+pin_p")):
            self.assertGreaterEqual(b["c1_span_ratio"], SU.SPAN_RATIO, b["body"])
        g = next(x for x in r["pins"] if x["pin"] == "venus#goupille_G")
        self.assertGreater(g["disp_text_mm"], SU.PIN_DISP_MAX)       # 0,066 mm au texte : hors verdict
        self.assertLessEqual(g["disp_mm"], SU.PIN_DISP_MAX)
        self.assertFalse(r["nest_reading"]["ok_text"])
        self.assertTrue(r["ok"])
        t = fresh("venus")                                          # S_T ne tient plus que par le moyeu de H
        drop(t, lambda c: c["type"] == "bearing" and c["shaft"] == "venus#tube_T" and c["bore"] == "venus#tube_H")
        r = run(t)
        self.assertTrue(any(f.startswith("C1 st") for f in r["fails"]), r["fails"])

    def test_unguided_body_fails_c0(self):
        t = fresh("jupiter")
        drop(t, lambda c: c["type"] == "bearing" and c["bore"].endswith("#fou"))
        r = run(t)
        self.assertTrue(any(f.startswith("C0 idler") for f in r["fails"]), r["fails"])

    def test_thrust_too_loose_or_on_a_hole_is_refused(self):
        t = fresh("jupiter")
        lip = t.part("levre_T_haut")
        lip["z"] = [lip["z"][0] + 0.1, lip["z"][1] + 0.1]          # jeu 0,12 > 0,05
        rows = [x for x in contacts(t)["rows"] if x["type"] == "thrust"]
        self.assertTrue(any(not x["ok"] and x["gap_mm"] > CK.THRUST_GAP_MAX for x in rows))
        t = fresh("jupiter")
        for c in t.contacts:                                         # anneau sur le trou de la goupille Terre
            if c["type"] == "thrust" and c["side"] == "+":
                c["r_in"] = 18.0
        rows = [x for x in contacts(t)["rows"] if x["type"] == "thrust" and x["side"] == "+"]
        self.assertTrue(rows and not rows[0]["matter_part"] and not rows[0]["ok"])

    def test_arc_lip_must_cover_half_a_turn(self):
        t = fresh("mercury")
        for c in t.contacts:
            if c["type"] == "thrust" and c.get("sector"):
                c["sector"] = [c["sector"][0], c["sector"][0] + math.radians(170.0)]
        rows = [x for x in contacts(t)["rows"] if x["type"] == "thrust" and x["cover_deg"] < 360]
        self.assertTrue(rows and not rows[0]["ok"])

    def test_architecture_guide_outside_item_is_refused(self):
        t = fresh("saturn")
        for al in t.arch_links:
            if "guide_z" in al:
                al["guide_z"] = [100.0, al["guide_z"][1]]          # sous le début d'axe_saturn#haut (z 155)
        rows = [x for x in contacts(t)["rows"] if x.get("guide_z")]
        self.assertTrue(rows and not rows[0]["ok"])


if __name__ == "__main__":
    unittest.main()
