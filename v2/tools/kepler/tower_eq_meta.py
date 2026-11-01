"""Tour à équant (suite de tower_eq.py) : contacts voulus, overrides, métadonnées, lois mécaniques et formes fermées.

Fonctions importées comme méthodes de EquantTower (self = la tour).
"""
import math

import numpy as np

import arch as AR
import frame as F
import laws as LW
import kparts as PT

def contacts(self):
    n = self.name
    ARB_R, ST_R, H_R, W2_ARB_R, GEO_R = (self.dims[k] for k in ("ARB_R", "ST_R", "H_R", "W2_ARB_R", "GEO_R"))
    self.part("arbre_W2")["pin_r"] = W2_ARB_R
    self.pin_slot("goupille_T", "bras_T", driver="slot")
    self.fixed("goupille_T", "manivelle_T", "goupille chassée")
    self.pin_slot("goupille_p", "bras_p", driver="slot")
    self.fixed("goupille_p", "manivelle_p", "goupille chassée")
    self.fixed("bras_p", "arbre_L", "calé sur L")
    self.fixed("manivelle_p", "arbre_p", "calée sur S_p")
    self.bearing("manivelle_T", "couronne_T", self.Rd, self.Rd + PT.FIT)
    self.fixed("piliers", "levre_T_bas", "vissés")
    self.fixed("levre_T_bas", "couronne_T", "vissée")
    self.fixed("levre_T_haut", "couronne_T", "vissée")
    lip_in = self.part("levre_T_bas")["bore"]
    self.thrust("manivelle_T", "levre_T_haut", "+", lip_in, self.Rd, "lèvre vissée sur la couronne")
    self.thrust("manivelle_T", "levre_T_bas", "-", lip_in, self.Rd, "lèvre vissée sous la couronne")
    self.oldham("manivelle_T", "oldham_T", "moyeu_T")
    self.fixed("moyeu_T", "tube_T", "brasé")
    self.bearing("arbre_p", "moyeu_T", ARB_R, ARB_R + PT.FIT)
    self.bearing("arbre_p", "tube_T", ARB_R, ARB_R + PT.FIT)
    self.bearing("tube_T", "tube_H", ST_R, ST_R + PT.FIT)
    self.bearing("tube_T", "moyeu_H", ST_R, ST_R + PT.FIT)
    self.fixed("prise", "tube_H", "calée")
    self.fixed("moyeu_H", "tube_H", "brasée")
    self.bearing("tube_H", "bossage_F", H_R, H_R + PT.FIT, bore_at=tuple(self.P1 - self.F))
    self.bearing("tube_H", "palier_H", H_R, H_R + PT.FIT)
    self.bearing("bossage_F", "suiveur_F", self.r_boss, self.r_boss + PT.FIT)
    self.oldham("suiveur_F", "oldham_F", "moyeu_H")
    self.fixed("W0", "tube_T", "calée")
    self.mesh("W0", "fou")
    self.mesh("fou", "W2")
    self.bearing("axe_fou", "fou", W2_ARB_R, W2_ARB_R + PT.FIT, shaft_at=self.part("bras1")["stud_at"])
    self.fixed("axe_fou", "bras1", "goujon chassé")
    self.fixed("bras1", "arbre_p", "calé sur S_p")
    self.fixed("W2", "arbre_W2", "calée")
    # bras 1, colonne et pont brasés ensemble, puis les deux alésages de l'arbre de W2 repris en une passe (alésage
    # en ligne) : coaxialité de l'usinage (COAX_LINE), comptée dans le jeu par support.py
    self.bearing("arbre_W2", "bras1", W2_ARB_R, self.w2_bore, bore_at=self.part("bras1")["tip_at"], coax=PT.COAX_LINE)
    self.bearing("arbre_W2", "pont_W2", W2_ARB_R, self.w2_bore, bore_at=self.part("bras1")["tip_at"],
                 coax=PT.COAX_LINE)
    self.fixed("colonne_W2", "bras1", "colonne brasée (alésages de W2 repris en ligne après brasage)")
    self.fixed("colonne_W2", "pont_W2", "colonne brasée (alésages de W2 repris en ligne après brasage)")
    self.fixed("bras2", "arbre_W2", "calé à 180° de W2")
    self.pin_slot("arbre_W2", "suiveur_F", driver="pin")
    self.fixed("goupille_G", "bras2", "goupille chassée")
    self.pin_slot("goupille_G", "suiveur_O", driver="pin")
    self.bearing("bossage_O", "suiveur_O", self.r_bo, self.r_bo + PT.FIT, shaft_at=tuple(self.O - self.A))
    self.oldham("suiveur_O", "oldham_O", "collerette_geo")
    self.link_arch("bras_T", "axe_%s#haut" % n, "fixed", r_shaft=4.0, r_bore=4.0)
    self.link_arch("arbre_L", "axe_%s#haut" % n, "bearing", r_shaft=2.0, r_bore=2.05,
                   guide_z=(155.0, self.part("bras_T")["z"][1]))           # L guidé dans Y jusqu'au bout de Y
    self.mesh("prise", "orr_%s#prise" % n)
    self.link_arch("collerette_geo", "geo_%s#z0" % n, "fixed", r_shaft=GEO_R, r_bore=GEO_R)
    self.link_arch("bossage_O", "geo_%s#z0" % n, "bearing", r_shaft=GEO_R, r_bore=GEO_R + PT.FIT)
    for pid, plate in (("piliers", "platine_P3"), ("bossage_F", "platine_P2"), ("bossage_O", "platine_P1"),
                       ("palier_H", "platine_P2")):
        self.part(pid)["links"].append(plate)                    # posés sur la platine (ids de scene.json)
    # overrides : Y finit au plan a ; roue de prise remplacée, partenaire à 23 mm de P1 ; arbre géocentrique en O
    side = F.TAKEOFF[n][1]
    partner = self.P1 + np.array([side * F.TAKEOFF[n][0], 0.0])
    r0 = AR.item("orr_%s#r0" % n)
    ax0 = AR.rod_axis(partner, r0["q"])
    pl = [round(float(v), 9) for v in partner]
    self.override("axe_%s#haut" % n, z=[155.0, self.part("bras_T")["z"][1]])
    self.override("orr_%s#prise_axe" % n, remove=True, replaced_by="%s#prise" % n)
    self.override("orr_%s#prise" % n, c=pl)
    self.override("orr_%s#m0p" % n, c=pl, axis=ax0)
    self.override("orr_%s#r0" % n, p=pl, axis=ax0)
    self.override("geo_%s#z0" % n, z=[self.part("collerette_geo")["z"][0], 258.5])
    self.partner = partner


def meta(self):
    n, el, elt = self.name, self.el, self.elt
    v = lambda a: [round(float(x), 9) for x in a]  # noqa: E731
    self.params = {
        "rho_T_mm": 19.0, "rho_p_mm": 12.0, "e_p": el["e"], "varpi_p_deg": math.degrees(el["varpi"]),
        "a_p_au": el["a"], "e_T": elt["e"], "varpi_T_deg": math.degrees(elt["varpi"]), "a_T_au": elt["a"],
        "A": v(self.A), "P1": v(self.P1), "C_T_uak": v(self.CT), "O": v(self.O), "F": v(self.F),
        "s_mm_per_au": self.s, "A1_mm": self.A1, "A2_mm": self.A2, "chain_teeth": list(self.teeth), "chain_m": 0.5,
        "oldham_T_offset_mm": self.d_t, "oldham_F_offset_mm": self.d_f, "boss_r_mm": self.r_boss,
        "crank_T_disc_r_mm": self.Rd, "prise_partner": v(self.partner), "module_block_r_mm": F.module_block_radius(n),
        "oldham_O_offset_mm": self.d_o, "boss_O_r_mm": self.r_bo, "dims_mm": self.dims,
        "oldham_T": self.oldham_t, "oldham_F": self.oldham_f, "oldham_O": self.oldham_o}
    self.inputs = [{"shaft": "%s_L" % n, "item": "axe_%s#haut" % n, "xy": v(self.A), "law": "L (arbre intérieur)"},
                   {"shaft": "Y", "item": "axe_%s#haut" % n, "xy": v(self.A), "law": "LT (tube extérieur)"}]
    self.outputs = [
        {"name": "geo", "shaft": "%s_geo" % n, "item": "geo_%s#z0" % n, "part": "%s#collerette_geo" % n, "xy": v(self.A),
         "z": [self.part("collerette_geo")["z"][0], 258.5],
         "law": "λ_géo = longitude de G − O (suiveur O, Oldham O → A, arbre geo_%s#z0 sur l'axe)" % n},
        {"name": "helio", "shaft": "orrery_%s" % n, "part": "%s#prise" % n, "xy": v(self.P1),
         "z": list(self.part("prise")["z"]), "law": "λ_hélio (suiveur F, Oldham, tube H) → orr_%s#prise" % n},
        {"name": "phi_p", "part": "%s#arbre_p" % n, "xy": v(self.P1), "law": "φ_C,p (manivelle planète)"},
        {"name": "phi_t", "part": "%s#tube_T" % n, "xy": v(self.P1), "law": "φ_C,T (manivelle Terre, Oldham)"}]
    self.budget_z = [{"plan": p["id"].split("#")[1], "z": p["z"], "kind": p["kind"]}
                     for p in sorted(self.parts, key=lambda q: (q["z"][0], q["z"][1]))]
    # pivots de repos des pièces à pivot mobile : pose au 2026-01-01
    st = F.state_from_jours(n, F.jours_2026()[0])
    poses = self.pose_all(st["L"], st["LT"])
    for p in self.parts:
        if p["motion"]["law"] != "fixed":
            x, y, _ = poses[p["id"]]
            p["motion"]["pivot"] = [float(x[0]), float(y[0])]


def bodies(self, L, LT):
    """Corps rigides (x, y, θ) calculés à partir de la géométrie des pièces."""
    L, LT = np.atleast_1d(np.asarray(L, float)), np.atleast_1d(np.asarray(LT, float))
    pv = lambda pid: np.array(self.part(pid)["motion"]["pivot"], float) if self.part(pid)["motion"]["law"] == "fixed" \
        else None  # noqa: E731
    A, CT, P1 = self.A, self.CT, self.P1
    Fp, O = pv("bossage_F"), self.O
    th_at, th_ap = F.theta_of(LT), F.theta_of(L)
    PTp = LW.ray_circle(A, th_at, pv("couronne_T"), self.part("manivelle_T")["pin_at"][0])
    th_ct = th_at + F.wrap(LW.angle_to(CT, PTp) - th_at)   # continu (suit l'entrée, pas de saut de 2π)
    PPp = LW.ray_circle(A, th_ap, P1, self.part("manivelle_p")["pin_at"][0])
    th_cp = th_ap + F.wrap(LW.angle_to(P1, PPp) - th_ap)
    Mt, _ = LW.oldham_middle(CT, th_ct, P1)
    th_st = th_ct
    z0, zi, z2 = [self.part(g)["gear"]["teeth"] for g in ("W0", "fou", "W2")]
    th_i = LW.mesh_theta(th_st, z0, th_cp, zi)          # fou calé dent/creux sur W0 (ligne des centres = bras 1)
    th_w2 = LW.mesh_theta(th_i, zi, th_cp, z2)          # W2 calée sur le fou
    I = P1 + LW.rot(self.part("bras1")["stud_at"], th_cp)
    T = P1 + LW.rot(self.part("bras1")["tip_at"], th_cp)
    th_b2 = th_w2 - self.w2_phase + math.pi             # bras 2 à 180° de W0 (φ_C,T + 180°), calage fixe
    Gp = T + LW.rot(self.part("bras2")["pin_at"], th_b2)
    th_fo = LW.angle_to(O, Gp)
    th_ff = LW.angle_to(Fp, T)
    Mf, _ = LW.oldham_middle(Fp, th_ff, P1)
    Mo, _ = LW.oldham_middle(O, th_fo, A)
    z = np.zeros_like(L)
    c = lambda p, th: (z + p[0], z + p[1], th)  # noqa: E731
    xy = lambda q, th: (q[:, 0], q[:, 1], th)  # noqa: E731
    return {"arm_t": c(A, th_at), "arm_p": c(A, th_ap), "pin_t": xy(PTp, th_ct), "pin_p": xy(PPp, th_cp),
            "crank_t": c(CT, th_ct), "crank_p": c(P1, th_cp), "old_t": xy(Mt, th_ct), "st": c(P1, th_st),
            "idler": xy(I, th_i), "w2": xy(T, th_w2), "b2": xy(T, th_b2), "g": xy(Gp, th_b2),
            "fol_o": c(O, th_fo), "fol_f": c(Fp, th_ff), "old_f": xy(Mf, th_ff), "h": c(P1, th_ff),
            "old_o": xy(Mo, th_fo), "geo": c(A, th_fo)}


def w2_phase(z0, zi, z2):
    """θ_W2 − θ_W0 (constante exacte de la chaîne à un fou, roues d'about égales) : π(1 − z_fou/z0) − … ; calculée
    à partir des calages dent/creux pour θ_bras = 0."""
    th_i = LW.mesh_theta(0.0, z0, 0.0, zi)
    return float(LW.mesh_theta(th_i, zi, 0.0, z2))


def outputs_mech(self, L, LT):
    b = self.bodies(L, LT)
    return {"geo": F.lon_of_theta(b["geo"][2]), "helio": F.lon_of_theta(b["h"][2]),
            "phi_p": F.lon_of_theta(b["crank_p"][2]), "phi_t": F.lon_of_theta(b["st"][2]),
            "phi_t_bras2": F.lon_of_theta(b["b2"][2]) - math.pi}


def outputs_closed(self, L, LT):
    el, elt = self.el, self.elt
    pp = LW.equant_phi_c(L, el["e"], el["varpi"])
    pt = LW.equant_phi_c(LT, elt["e"], elt["varpi"])
    return {"geo": F.lon_of_vec(LW.module_G_minus_O(pp, pt, self.s, el, elt)),
            "helio": LW.equant_true_lon(L, el["e"], el["varpi"]), "phi_p": pp, "phi_t": pt, "phi_t_bras2": pt}


def identity(self, L, LT):
    """(G − O) des pièces et s·(X_p − X_T) en forme fermée (mm)."""
    b = self.bodies(L, LT)
    g = np.stack(b["g"][:2], axis=-1) - self.O
    el, elt = self.el, self.elt
    cf = LW.module_G_minus_O(LW.equant_phi_c(L, el["e"], el["varpi"]), LW.equant_phi_c(LT, elt["e"], elt["varpi"]),
                             self.s, el, elt)
    return g, cf


def transmissions(self, L, LT):
    b = self.bodies(L, LT)
    pin = lambda k: np.stack(b[k][:2], axis=-1)  # noqa: E731
    return {"goupille_T←bras_T": LW.transmission_angle(b["arm_t"][2], pin("pin_t"), self.CT),
            "goupille_p←bras_p": LW.transmission_angle(b["arm_p"][2], pin("pin_p"), self.P1)}
