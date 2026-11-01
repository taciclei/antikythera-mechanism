"""Tests des tours de Kepler (v2/tools/kepler). Lancer depuis v2/ : $PY -m unittest tests.test_kepler -v

Les tests vérifient aussi que les contrôles NE SONT PAS indulgents : intrus volontaires, pivot décalé, nombre de
dents faux, partenaire mal placé doivent être détectés.
"""
import copy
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
import export as EX  # noqa: E402
import frame as F  # noqa: E402
import geom2d as G  # noqa: E402
import laws as LW  # noqa: E402
import motion as MO  # noqa: E402
import kparts as PT  # noqa: E402
import verify as VF  # noqa: E402

EQ = ["venus", "jupiter", "saturn", "uranus", "neptune"]
RNG = np.random.default_rng(7)


class TestFrame(unittest.TestCase):
    def test_u_and_theta(self):
        np.testing.assert_allclose(F.u(0.0), [0.0, 1.0], atol=1e-15)          # 0° en haut
        np.testing.assert_allclose(F.u(math.pi / 2), [1.0, 0.0], atol=1e-15)  # 90° à droite (horaire vu de face)
        lam = RNG.uniform(-10, 10, 50)
        th = F.theta_of(lam)
        np.testing.assert_allclose(np.stack([np.cos(th), np.sin(th)], -1), F.u(lam), atol=1e-12)
        np.testing.assert_allclose(F.wrap(F.lon_of_vec(F.u(lam)) - lam), 0, atol=1e-12)

    def test_state(self):
        s = F.state_from_jours("earth", 1234.5)
        self.assertEqual(s["L"], s["LT"])
        s = F.state_from_jours("jupiter", 0.0)
        # L₀ de la référence commune (ephem.py, ajustement DE441 2000–2100), plus celui de la table 1 (34,39644051°)
        self.assertAlmostEqual(s["L"], math.radians(34.38010699), places=12)
        self.assertAlmostEqual(F.ELEMENTS["jupiter"]["e"], 0.04838624 - 0.5 * 0.00013253, places=12)


class TestLaws(unittest.TestCase):
    def test_equant_mechanical_equals_closed_form(self):
        for e in (0.0068, 0.048, 0.2):
            w, rho = RNG.uniform(0, 6.3), 17.0
            Q, C, O = LW.uak_points(np.array([3.0, -2.0]), rho, e, w)
            L = RNG.uniform(-50, 50, 4000)
            P = LW.ray_circle(Q, F.theta_of(L), C, rho)
            np.testing.assert_allclose(F.wrap(F.lon_of_vec(P - C) - LW.equant_phi_c(L, e, w)), 0, atol=1e-12)
            np.testing.assert_allclose(F.wrap(F.lon_of_vec(P - O) - LW.equant_true_lon(L, e, w)), 0, atol=1e-12)

    def test_chain_one_idler_keeps_absolute_angle(self):
        arm, w0 = RNG.uniform(-9, 9, 100), RNG.uniform(-9, 9, 100)
        np.testing.assert_allclose(LW.chain_end_angle(arm, w0, [20, 61, 20]), w0, atol=1e-12)
        self.assertFalse(np.allclose(LW.chain_end_angle(arm, w0, [20, 61, 21]), w0))

    def test_mesh_theta_rolls(self):
        th_a = np.linspace(0, 3, 7)
        tb = LW.mesh_theta(th_a, 20, 0.3, 46)
        np.testing.assert_allclose(np.diff(tb), -20 / 46 * np.diff(th_a), atol=1e-14)
        self.assertLess(LW.mesh_phase_error(th_a, 20, tb, 46, 0.3).max(), 1e-12)
        self.assertGreater(LW.mesh_phase_error(th_a, 20, tb + math.pi / 46, 46, 0.3).max(), 0.05)

    def test_oldham_middle(self):
        c1, c2 = np.array([0.3, -0.2]), np.array([-0.4, 0.5])
        th = RNG.uniform(-5, 5, 200)
        M, t = LW.oldham_middle(c1, th, c2)
        u1 = np.stack([np.cos(th), np.sin(th)], -1)
        np.testing.assert_allclose((M - c2) @ np.zeros(2) + ((M - c2) * u1).sum(-1), 0, atol=1e-12)
        self.assertLessEqual(np.abs(t).max(), np.hypot(*(c2 - c1)) + 1e-12)


class TestGeom(unittest.TestCase):
    def setUp(self):
        self.a = G.Prepared([G.shape(G.circle(2.0))])
        self.b = G.Prepared([G.shape(G.circle(1.0))])
        self.ring = G.Prepared([PT.ring_shape(5.0, 3.0)])

    def pose(self, x):
        x = np.atleast_1d(np.asarray(x, float))
        return (x, 0 * x, 0 * x)

    def test_distance_and_overlap(self):
        d = G.min_distance(self.a, self.b, self.pose([0, 0]), self.pose([3.5, 2.9]), cap=2.0)
        self.assertTrue(0.5 - 2 * G.TOL - 1e-9 <= d[0] <= 0.5)          # conservatif : jamais surestimée
        self.assertEqual(d[1], -1.0)                                   # recouvrement
        d = G.min_distance(self.ring, self.b, self.pose([0, 0, 0]), self.pose([0.0, 1.5, 4.0]), cap=2.0)
        tol = 2 * G.TOL + 1e-9                                          # polygones du côté sûr (≤ TOL chacun)
        self.assertTrue(2.0 - tol <= d[0] <= 2.0)                       # dans le trou : distance au bord
        self.assertTrue(0.5 - tol <= d[1] <= 0.5)
        self.assertEqual(d[2], -1.0)                                    # dans la matière, sans croisement d'arête

    def test_wall(self):
        w = G.wall_min(PT.ring_shape(5.0, 4.0, (0.3, 0.0)))
        self.assertTrue(0.7 <= w <= 0.7 + 2 * G.TOL + 1e-9, w)


class TestTowers(unittest.TestCase):
    def test_status(self):
        st = MO.status()
        for p in ["earth"] + EQ:
            self.assertEqual(st[p], "ok")
        self.assertTrue(st["mars"].startswith("à faire") or st["mars"] == "ok")
        self.assertTrue(st["mercury"].startswith("à faire") or st["mercury"] == "ok")

    def test_exactness_and_identity(self):
        L, LT = RNG.uniform(-30, 30, 3000), RNG.uniform(-30, 30, 3000)
        for p in ["earth"] + EQ:
            t = MO.get_tower(p)
            r = CK.exactness(t, LT if p == "earth" else L, LT)
            self.assertTrue(r["ok"], (p, r))
            if p != "earth":
                self.assertLess(r["identity_G_minus_O_mm"], 1e-9)

    def test_contacts_all_towers(self):
        items, _ = AR.apply_overrides(MO.built_towers())
        for p in ["earth"] + EQ:
            t = MO.get_tower(p)
            L, LT, _ = CS.states(p, quick=True)
            r = CK.contacts(t, t.pose_all(L, LT), L, LT, items)
            self.assertTrue(r["ok"], (p, [x for x in r["rows"] if not x["ok"]]))

    def test_pose_api(self):
        spec = EX.build_spec()
        for p, tw in spec["towers"].items():
            st = F.state_from_jours(p, 9800.25)
            pa = MO.poses_all(p, st["L"], st["LT"])
            for q in tw["parts"]:
                x, y, th = MO.pose(q, st)
                self.assertAlmostEqual(x, pa[q["id"]][0][0], places=6)
                self.assertAlmostEqual(math.cos(th - pa[q["id"]][2][0]), 1.0, places=9)
        self.assertIn("earth", spec["towers"])
        self.assertNotIn("terre_maitre", [o["id"] for o in spec["towers"]["earth"]["overrides"]])
        self.assertIn("terre_maitre", spec["towers"]["earth"]["replaces"])


class TestCheckersAreStrict(unittest.TestCase):
    """Fautes volontaires : chaque contrôle doit échouer."""

    def tower(self, p="jupiter"):
        MO.get_tower.cache_clear()
        mod = __import__("tower_eq")
        return mod.build(p)

    def test_intruder_detected(self):
        t = self.tower()
        cp = t.part("manivelle_p")
        bad = PT.make(t.name, "intrus", "arm", cp["z"], "crank_t", t.CT, [G.shape(G.rect(15.0, 22.0, -1.0, 1.0))],
                      "intrus")
        t.add(bad)
        L, LT, _ = CS.states(t.name, quick=True)
        poses = t.pose_all(L, LT)
        rows, worst = CS.own_interference(t, poses, CS.prepared(t))
        self.assertTrue(any(not r["ok"] and "intrus" in (r["a"] + r["b"]) for r in rows), worst)

    def test_shifted_pivot_breaks_exactness(self):
        t = self.tower()
        t.P1 = t.P1 + np.array([1e-6, 0.0])            # manivelle décalée d'un micron
        r = CK.exactness(t, RNG.uniform(0, 7, 500), RNG.uniform(0, 7, 500))
        self.assertFalse(r["ok"])

    def test_wrong_teeth_detected(self):
        t = self.tower()
        t.part("W2")["gear"]["teeth"] = 21
        L, LT, _ = CS.states(t.name, quick=True)
        items, _ = AR.apply_overrides([t])
        r = CK.contacts(t, t.pose_all(L, LT), L, LT, items)
        self.assertFalse(r["ok"])

    def test_misplaced_partner_detected(self):
        t = self.tower()
        for o in t.overrides:
            if o["id"] == "orr_jupiter#prise":
                o["c"] = [o["c"][0] + 0.01, o["c"][1]]
        items, _ = AR.apply_overrides([t])
        L, LT, _ = CS.states(t.name, quick=True)
        r = CK.contacts(t, t.pose_all(L, LT), L, LT, items)
        self.assertFalse(r["ok"])

    def test_arch_collision_detected(self):
        t = self.tower()
        items, _ = AR.apply_overrides([t])
        partner = [i for i in items if i["id"] == "orr_jupiter#prise"][0]
        g = t.part("prise")
        g["links"] = [x for x in g["links"] if x != "orr_jupiter#prise"]   # sans le lien voulu : collision
        L, LT, _ = CS.states(t.name, quick=True)
        poses = t.pose_all(L, LT)
        prep = CS.prepared(t)
        rows, _ = CS.arch_check(t, poses, prep, [partner], CS.swept(t, poses, prep))
        self.assertTrue(rows and not rows[0]["ok"])

    def tearDown(self):
        MO.get_tower.cache_clear()


class TestVerifySummary(unittest.TestCase):
    """Bloc de tête du rapport : le verdict vient des contrôles, pas de la construction ; code de sortie ≠ 0."""

    STATUS = {"earth": "ok", "saturn": "ok", "mars": "à faire : build() non écrit"}

    def report(self, sat_ok, global_ok=True):
        return {"towers": {"earth": {"ok": True}, "saturn": {"ok": sat_ok}},
                "global": {"inter_tower": {"ok": global_ok}}}

    def test_failed_tower_is_reported_and_fails_exit(self):
        r = VF.summarize(self.report(False), self.STATUS, ok_built=False)
        self.assertEqual(r["check_status"], {"earth": "ok", "saturn": "échec", "mars": "à faire : build() non écrit"})
        self.assertEqual(r["failed_towers"], ["saturn"])
        self.assertFalse(r["ok"])
        self.assertEqual(VF.exit_code(r), 1)
        self.assertEqual(VF.build_status(self.STATUS)["saturn"], "construite")   # construite ≠ « ok »

    def test_ok_flag_cannot_mask_a_failed_tower(self):
        r = VF.summarize(self.report(False), self.STATUS, ok_built=True)       # ok_built incohérent : la tour gagne
        self.assertFalse(r["ok"])
        self.assertEqual(VF.exit_code(r), 1)

    def test_unchecked_built_tower_is_a_failure(self):
        rep = self.report(True)
        del rep["towers"]["saturn"]
        r = VF.summarize(rep, self.STATUS, ok_built=True)
        self.assertEqual(r["check_status"]["saturn"], "échec")
        self.assertEqual(VF.exit_code(r), 1)

    def test_global_failure_and_todo(self):
        r = VF.summarize(self.report(True, global_ok=False), self.STATUS, ok_built=True)
        self.assertEqual(r["failed_towers"], [])
        self.assertEqual(VF.exit_code(r), 1)
        r = VF.summarize(self.report(True), self.STATUS, ok_built=True)
        self.assertTrue(r["ok"])
        self.assertEqual(VF.exit_code(r), 0)
        self.assertEqual(VF.exit_code(r, require_all=True), 1)                 # --all : mars est à faire
        self.assertFalse(r["ok_all_towers"])

    def test_partial_or_quick_run_is_not_complete(self):
        status = {"earth": "ok"}
        rep = {"towers": {"earth": {"ok": True}}, "global": {"inter_tower": {"ok": True}}}
        r = VF.summarize(rep, status, ok_built=True, names=["earth"], quick=False)
        self.assertTrue(r["ok"])
        self.assertFalse(r["complete"])
        self.assertFalse(r["ok_all_towers"])
        self.assertFalse(r["conforme_contrat"])
        self.assertEqual(len(r["not_checked"]), len(MO.ORDER) - 1)
        all_ok = {p: "ok" for p in MO.ORDER}
        rep = {"towers": {p: {"ok": True} for p in MO.ORDER}, "global": {"inter_tower": {"ok": True}}}
        r = VF.summarize(rep, all_ok, ok_built=True, names=list(MO.ORDER), quick=True)
        self.assertTrue(r["ok_all_towers"])
        self.assertFalse(r["conforme_contrat"])                                # grille 24 × 24 < 72 × 72
        r = VF.summarize(rep, all_ok, ok_built=True, names=list(MO.ORDER), quick=False)
        self.assertTrue(r["conforme_contrat"])

    def test_partial_run_requires_out(self):
        with self.assertRaises(SystemExit):
            VF.main(["--quick", "--towers", "earth"])


class TestK2Interface(unittest.TestCase):
    """Ce que la phase K2 (Blender) suppose de l'API : angles continus, import sans homonyme."""

    def test_daily_angles_are_continuous(self):
        """θ déroulé (np.unwrap) de chaque pièce, pas d'un jour sur 2026 : |Δθ| < 0,5 rad (un fou dont l'angle
        sautait d'un nombre non entier de pas de dents quand une entrée repassait par ±π donnait 3 rad)."""
        j = F.jours_2026()
        for p in MO.ORDER:
            t = MO.get_tower(p)
            st = F.state_from_jours(p, j)
            for pid, (_, _, th) in t.pose_all(st["L"], st["LT"]).items():
                step = float(np.abs(np.diff(np.unwrap(th))).max())
                self.assertLess(step, 0.5, "%s : pas journalier %.3f rad" % (pid, step))

    def test_api_ignores_blender_parts_module(self):
        """blender/parts.py est déjà importé (sous le nom « parts ») quand K2 charge l'API : aucun module de
        tools/kepler ne doit porter un nom de module de blender/ (sinon les `import x` absolus prennent le mauvais)."""
        blender = {f[:-3] for f in os.listdir(os.path.join(V2, "blender")) if f.endswith(".py")}
        lib = {f[:-3] for f in os.listdir(os.path.join(V2, "blender", "lib")) if f.endswith(".py")}
        own = {f[:-3] for f in os.listdir(os.path.join(V2, "tools", "kepler")) if f.endswith(".py")}
        self.assertEqual(own & (blender | lib), set())
        code = ("import sys, types; f = types.ModuleType('parts'); f.__file__ = %r; sys.modules['parts'] = f; "
                "sys.path.insert(0, %r); import motion as MO, frame as F; "
                "[MO.pose(MO.get_tower(p).parts[-1], F.state_from_jours(p, F.jours_2026()[0])) for p in MO.ORDER]; "
                "print('ok')" % (os.path.join(V2, "blender", "parts.py"), os.path.join(V2, "tools", "kepler")))
        import subprocess
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
