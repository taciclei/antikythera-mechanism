"""Tour de Mars (suite) : calages, contacts voulus, overrides, métadonnées, lois mécaniques et formes fermées.

Les fonctions `bodies`, `outputs_mech`, `outputs_closed`, `identity`, `transmissions` sont des méthodes de MarsTower.
Toutes les poses sont calculées à partir de la géométrie des pièces (goupilles dans les rainures, engrènements
calés dent/creux, Oldham, suiveurs) ; les formes fermées viennent de laws (équant, EQE).
"""
import math

import numpy as np

import frame as F
import laws as LW
import kparts as PT
import tower_mars as TM


def _beta(p, q):
    v = np.asarray(q, float) - np.asarray(p, float)
    return math.atan2(v[1], v[0])


def phases(t):
    """Constantes de calage exactes (dentures calées dent/creux), calculées une fois :
    k_T = θ_S_T − θ_C,T (train réverté Terre), k_E = θ_E − 3·θ_L (couple 3:1), w2 = θ_W2 − θ_W0 (chaîne à un fou,
    roues d'about égales), c2 = calage du bras 2 sur W2 (φ_C,T + 180°), α = direction locale de l'excentrique de V2."""
    zt, zb = TM.Z_GT, TM.Z_BT
    th_bt = LW.mesh_theta(0.0, zt, _beta(t.CT, t.BT), zb)
    t.k_T = float(LW.mesh_theta(th_bt, zb, _beta(t.BT, t.A), zt))
    th_be = LW.mesh_theta(0.0, TM.Z_A, _beta(t.A, t.BE), TM.Z_B)
    t.k_E = float(LW.mesh_theta(th_be, TM.Z_C, _beta(t.BE, t.A), TM.Z_D))
    z0, zi, z2 = t.teeth
    th_i = LW.mesh_theta(0.0, z0, 0.0, zi)
    t.w2ph = float(LW.mesh_theta(th_i, zi, 0.0, z2))
    t.c2 = -math.pi - t.k_T - t.w2ph
    t.alpha = 2.0 * t.el["varpi"] - math.pi - t.k_E - t.w2ph
    t.ecc_local = (t.eps * math.cos(t.alpha), t.eps * math.sin(t.alpha))


def contacts(t):
    n, A = t.name, t.A
    tip = t.part("bras1")["tip_at"]
    # E3 : UAK Terre, train réverté
    t.pin_slot("goupille_T", "bras_T", driver="slot")
    t.fixed("goupille_T", "manivelle_T", "goupille chassée")
    t.bearing("manivelle_T", "couronne_T", t.Rd, t.Rd + PT.FIT)
    t.fixed("piliers", "couronne_T", "vissés")
    for k, side in (("bas", "-"), ("haut", "+")):
        t.fixed("piliers", "levre_T_" + k, "vissés")
        t.fixed("levre_T_" + k, "couronne_T", "vissée")
        t.thrust("manivelle_T", "levre_T_" + k, side, t.part("levre_T_" + k)["bore"], t.Rd,
                 "lèvre vissée %s la couronne" % ("sous" if k == "bas" else "sur"))
    t.fixed("piliers", "pont", "vissés")
    t.fixed("Gt", "manivelle_T", "vissée")
    t.mesh("Gt", "BT_bas")
    t.fixed("BT_bas", "BT_arbre", "calé")
    t.fixed("BT_haut", "BT_arbre", "calé")
    t.mesh("BT_haut", "roue_ST")
    for arb, c in (("BT_arbre", t.BT), ("BE_arbre", t.BE)):
        t.bearing(arb, "pont", TM.AXB_R, TM.AXB_R + PT.FIT, bore_at=tuple(c - A))
        t.bearing(arb, "paliers", TM.AXB_R, TM.AXB_R + PT.FIT, bore_at=tuple(c - A))
    t.fixed("paliers", "pont", "vissés")
    # E3 : UAK Mars, Oldham, 3:1
    t.pin_slot("goupille_p", "bras_p", driver="slot")
    t.fixed("goupille_p", "manivelle_p", "goupille chassée")
    t.fixed("bras_p", "arbre_L", "calé sur L")
    t.bearing("manivelle_p", "pont", t.Rp, t.Rp + PT.FIT, bore_at=tuple(t.CP - A))
    t.fixed("collet_p", "manivelle_p", "même corps (collet tourné sur la manivelle)")
    t.fixed("entretoise_p", "pont", "vissée")
    t.fixed("levre_p", "entretoise_p", "vissée")
    t.thrust("collet_p", "pont", "-", t.Rp + PT.FIT, t.Rp + 1.0, "collet posé sur le pont")
    t.thrust("collet_p", "levre_p", "+", t.Rp + 0.3, t.Rp + 1.0, "lèvre sur entretoise")
    t.oldham("manivelle_p", "oldham_p", "moyeu_p")
    t.fixed("moyeu_p", "arbre_p", "chassé")
    t.fixed("roue_p", "bras_p", "soudée")
    t.mesh("roue_p", "BE_bas")
    t.fixed("BE_bas", "BE_arbre", "calé")
    t.fixed("BE_haut", "BE_arbre", "calée")
    t.mesh("BE_haut", "roue_E")
    t.fixed("roue_E", "tube_E", "calée")
    t.fixed("roue_ST", "tube_T", "calée")
    # nid en A : S_p ⊂ E ⊂ S_T ⊂ H
    t.bearing("arbre_p", "tube_E", TM.SP_R, TM.E_R[0])
    t.bearing("tube_E", "tube_T", TM.E_R[1], TM.ST_R[0])
    t.bearing("tube_T", "tube_H", TM.ST_R[1], TM.H_R[0])
    t.bearing("tube_T", "moyeu_H", TM.ST_R[1], TM.ST_R[1] + PT.FIT)
    t.fixed("prise", "tube_H", "calée")
    t.fixed("moyeu_H", "tube_H", "brasée")
    # module : suiveur F, Oldham F → A
    t.bearing("tube_H", "bossage_F", TM.H_R[1], TM.H_R[1] + PT.FIT, bore_at=tuple(A - t.F))
    t.bearing("tube_H", "palier_H", TM.H_R[1], TM.H_R[1] + PT.FIT)
    t.bearing("bossage_F", "suiveur_F", t.r_boss, t.r_boss + PT.FIT)
    t.oldham("suiveur_F", "oldham_F", "moyeu_H")
    # chaînes W et V, bras 1
    t.fixed("W0", "tube_T", "calée")
    t.fixed("V0", "tube_E", "calée")
    for ch in ("W", "V"):
        t.mesh(ch + "0", "fou_" + ch)
        t.mesh("fou_" + ch, ch + "2")
        t.bearing("axe_fou", "fou_" + ch, TM.AXB_R, TM.AXB_R + PT.FIT, shaft_at=t.part("bras1")["stud_at"])
    t.fixed("axe_fou", "bras1", "goujon chassé")
    t.fixed("bras1", "arbre_p", "calé sur S_p")
    t.fixed("V2", "bague_V2", "calée")
    # bague excentrique : trois alésages du bras 1 (fusée, pont, bras) repris en ligne après brasage ; coaxialité de
    # l'usinage (COAX_LINE) comptée dans le jeu par support.py ; W2 tourne sur la fusée
    for bore in ("fusee_1", "pont_1", "bras1"):
        t.bearing("bague_V2", bore, TM.V_R, TM.V_R + PT.FIT_FINE, bore_at=tip, coax=PT.COAX_LINE)
    t.bearing("fusee_1", "W2", TM.FUS_R, TM.FUS_R + PT.FIT, shaft_at=tip)
    t.fixed("fusee_1", "pont_1", "même corps (fusée tournée sous le pont)")
    t.fixed("colonne_1", "bras1", "colonne brasée (alésages de la bague repris en ligne après brasage)")
    t.fixed("colonne_1", "pont_1", "colonne brasée (alésages de la bague repris en ligne après brasage)")
    t.bearing("arbre_B2", "bague_V2", TM.B2_R, TM.B2_R + PT.FIT_FINE, bore_at=t.ecc_local)
    t.oldham("W2", "oldham_tip", "collier_B2")
    t.fixed("collier_B2", "arbre_B2", "goupillé")
    t.fixed("bras2", "arbre_B2", "calé à φ_C,T + 180°")
    t.pin_slot("arbre_B2", "suiveur_F", driver="pin")
    t.fixed("goupille_G", "bras2", "goupille chassée")
    t.pin_slot("goupille_G", "suiveur_O", driver="pin")
    # suiveur O, pont pendu, Oldham O → A
    t.fixed("suiveur_O", "arbre_O", "calé")
    t.bearing("arbre_O", "pont_O", TM.O_ARB_R, TM.O_ARB_R + PT.FIT, bore_at=tuple(t.O - A))
    t.fixed("colonnes_O", "pont_O", "vissées")
    t.thrust("suiveur_O", "pont_O", "+", TM.O_ARB_R + PT.FIT + 0.05, TM.O_HUB_R, "moyeu du suiveur sous le pont")
    t.thrust("moyeu_O", "pont_O", "-", TM.O_ARB_R + PT.FIT + 0.05, TM.O_HUB_R, "collerette de l'arbre sur le pont")
    t.fixed("moyeu_O", "arbre_O", "même corps (collerette tournée au bout de l'arbre)")
    t.oldham("moyeu_O", "oldham_O", "collerette_geo")
    # architecture
    t.link_arch("bras_T", "axe_%s#haut" % n, "fixed", r_shaft=TM.Y_R, r_bore=TM.Y_R)
    t.link_arch("arbre_L", "axe_%s#haut" % n, "bearing", r_shaft=TM.L_R, r_bore=TM.L_R + 0.05,
                guide_z=(155.0, t.part("bras_T")["z"][1]))              # L guidé dans Y jusqu'au bout de Y
    t.mesh("prise", "orr_%s#prise" % n)
    t.link_arch("collerette_geo", "geo_%s#z0" % n, "fixed", r_shaft=TM.GEO_R, r_bore=TM.GEO_R)
    t.link_arch("bossage_geo", "geo_%s#z0" % n, "bearing", r_shaft=TM.GEO_R, r_bore=TM.GEO_R + PT.FIT)
    for pid, plate in (("piliers", "platine_P3"), ("bossage_F", "platine_P2"), ("colonnes_O", "platine_P1"),
                       ("bossage_geo", "platine_P1"), ("palier_H", "platine_P2")):
        t.part(pid)["links"].append(plate)
    # overrides : Y finit au bras Terre ; la roue de prise d'architecture est remplacée (même centre A, même
    # partenaire à 23 mm : orr_mars#prise, m0p, r0 inchangés) ; geo_mars#z0 commence dans la collerette
    t.override("axe_%s#haut" % n, z=[155.0, t.part("bras_T")["z"][1]])
    t.override("orr_%s#prise_axe" % n, remove=True, replaced_by="%s#prise" % n)
    t.override("geo_%s#z0" % n, z=[TM.Z["old_O"][1] + 0.3, 258.5])


def meta(t):
    n, el, elt = t.name, t.el, t.elt
    v = lambda a: [round(float(x), 9) for x in a]  # noqa: E731
    t.params = {
        "model": "EQE : X = C + a(1 − e²/4)u(φ_C) + (a e²/4)u(3L − 2ϖ)",
        "rho_T_mm": TM.RHO_T, "rho_p_mm": TM.RHO_P, "e_p": el["e"], "varpi_p_deg": math.degrees(el["varpi"]),
        "a_p_au": el["a"], "e_T": elt["e"], "varpi_T_deg": math.degrees(elt["varpi"]), "a_T_au": elt["a"],
        "A": v(t.A), "P1": v(t.A), "C_T_uak": v(t.CT), "C_p_uak": v(t.CP), "O": v(t.O), "F": v(t.F),
        "B_T": v(t.BT), "B_E": v(t.BE), "s_mm_per_au": t.s, "A1_mm": t.A1, "A2_mm": t.A2, "epicyclet_mm": t.eps,
        "chain_teeth": list(t.teeth), "chain_m": TM.M, "earth_reverted_teeth": [TM.Z_GT, TM.Z_BT, TM.Z_BT, TM.Z_GT],
        "epicyclet_3to1_teeth": [TM.Z_A, TM.Z_B, TM.Z_C, TM.Z_D], "module_block_r_mm": F.module_block_radius(n),
        "calage_rad": {"k_T": t.k_T, "k_E": t.k_E, "w2": t.w2ph, "c2": t.c2, "alpha_ecc": t.alpha},
        "oldham_p_offset_mm": t.d_p, "oldham_F_offset_mm": t.d_f, "oldham_O_offset_mm": t.d_o,
        "oldham_tip_offset_mm": t.eps, "boss_F_r_mm": t.r_boss, "bridge1_column_offset_mm": t.d_col1, "columns_r_mm": t.r_col, "dims_mm": t.dims,
        "oldham_p": t.oldham_p, "oldham_F": t.oldham_f, "oldham_tip": t.oldham_tip, "oldham_O": t.oldham_o}
    t.inputs = [{"shaft": "%s_L" % n, "item": "axe_%s#haut" % n, "xy": v(t.A), "law": "L (arbre intérieur)"},
                {"shaft": "Y", "item": "axe_%s#haut" % n, "xy": v(t.A), "law": "LT (tube extérieur)"},
                {"shaft": "mars_epicyclet", "part": "%s#roue_E" % n, "xy": v(t.A),
                 "law": "3L − 2ϖ (couple 3:1 de trains.json : 48 → 16 | 32 → 32 sur l'arbre fixe B_E, phys +1)"}]
    t.outputs = [
        {"name": "geo", "shaft": "%s_geo" % n, "item": "geo_%s#z0" % n, "part": "%s#collerette_geo" % n, "xy": v(t.A),
         "z": [TM.Z["old_O"][1] + 0.3, 258.5],
         "law": "λ_géo = longitude de G − O (suiveur O, Oldham O → A, arbre geo_%s#z0 sur l'axe)" % n},
        {"name": "helio", "shaft": "orrery_%s" % n, "part": "%s#prise" % n, "xy": v(t.A),
         "z": list(t.part("prise")["z"]), "law": "λ_hélio EQE (suiveur F sur le pied de B2, Oldham, tube H)"},
        {"name": "phi_p", "part": "%s#arbre_p" % n, "xy": v(t.A), "law": "φ_C,p (manivelle de Mars, Oldham)"},
        {"name": "phi_t", "part": "%s#tube_T" % n, "xy": v(t.A), "law": "φ_C,T + k_T (train réverté)"},
        {"name": "epi", "part": "%s#bague_V2" % n, "law": "direction de l'excentrique de la bague V2 = 3L − 2ϖ"}]
    t.budget_z = [{"plan": p["id"].split("#")[1], "z": p["z"], "kind": p["kind"]}
                  for p in sorted(t.parts, key=lambda q: (q["z"][0], q["z"][1]))]
    t.requested_changes = []     # couple 3:1 : trains.json décrit 48 → 16 | 32 → 32 (phys +1), contrôlé à la construction
    st = F.state_from_jours(n, F.jours_2026()[0])
    poses = t.pose_all(st["L"], st["LT"])
    for p in t.parts:
        if p["motion"]["law"] != "fixed":
            x, y, _ = poses[p["id"]]
            p["motion"]["pivot"] = [float(x[0]), float(y[0])]


def bodies(self, L, LT):
    """Corps rigides (x, y, θ), calculés à partir de la géométrie des pièces."""
    L, LT = np.atleast_1d(np.asarray(L, float)), np.atleast_1d(np.asarray(LT, float))
    A, CT, CP, BT, BE, O, Fp = self.A, self.CT, self.CP, self.BT, self.BE, self.O, self.F
    pin = lambda pid: self.part(pid)["pin_at"][0]  # noqa: E731
    th_at, th_ap = F.theta_of(LT), F.theta_of(L)
    PTp = LW.ray_circle(A, th_at, CT, pin("manivelle_T"))
    th_ct = th_at + F.wrap(LW.angle_to(CT, PTp) - th_at)   # continu (suit l'entrée, pas de saut de 2π)
    PPp = LW.ray_circle(A, th_ap, CP, pin("manivelle_p"))
    th_cp = th_ap + F.wrap(LW.angle_to(CP, PPp) - th_ap)
    th_bt = LW.mesh_theta(th_ct, TM.Z_GT, _beta(CT, BT), TM.Z_BT)
    th_st = LW.mesh_theta(th_bt, TM.Z_BT, _beta(BT, A), TM.Z_GT)
    th_be = LW.mesh_theta(th_ap, TM.Z_A, _beta(A, BE), TM.Z_B)
    th_e = LW.mesh_theta(th_be, TM.Z_C, _beta(BE, A), TM.Z_D)
    Mp, _ = LW.oldham_middle(CP, th_cp, A)
    z0, zi, z2 = self.teeth
    th_iw = LW.mesh_theta(th_st, z0, th_cp, zi)
    th_w2 = LW.mesh_theta(th_iw, zi, th_cp, z2)
    th_iv = LW.mesh_theta(th_e, z0, th_cp, zi)
    th_v2 = LW.mesh_theta(th_iv, zi, th_cp, z2)
    b1 = self.part("bras1")
    I = A + LW.rot(b1["stud_at"], th_cp)
    T = A + LW.rot(b1["tip_at"], th_cp)
    Tp = T + LW.rot(self.ecc_local, th_v2)
    Mt, _ = LW.oldham_middle(T, th_w2, Tp)
    th_b2 = th_w2 + self.c2
    Gp = Tp + LW.rot(self.part("bras2")["pin_at"], th_b2)
    th_fo = LW.angle_to(O, Gp)
    th_ff = LW.angle_to(Fp, Tp)
    Mf, _ = LW.oldham_middle(Fp, th_ff, A)
    Mo, _ = LW.oldham_middle(O, th_fo, A)
    z = np.zeros_like(L)
    c = lambda p, th: (z + p[0], z + p[1], th)  # noqa: E731
    xy = lambda q, th: (q[:, 0], q[:, 1], th)  # noqa: E731
    return {"arm_t": c(A, th_at), "pin_t": xy(PTp, th_ct), "crank_t": c(CT, th_ct), "bt": c(BT, th_bt),
            "st": c(A, th_st), "arm_p": c(A, th_ap), "pin_p": xy(PPp, th_cp), "crank_p": c(CP, th_cp),
            "old_p": xy(Mp, th_cp), "sp": c(A, th_cp), "be": c(BE, th_be), "e": c(A, th_e),
            "iw": xy(I, th_iw), "w2": xy(T, th_w2), "iv": xy(I, th_iv), "v2": xy(T, th_v2),
            "old_tip": xy(Mt, th_w2), "b2c": xy(Tp, th_w2), "b2": xy(Tp, th_b2), "g": xy(Gp, th_b2),
            "fol_f": c(Fp, th_ff), "old_f": xy(Mf, th_ff), "h": c(A, th_ff),
            "fol_o": c(O, th_fo), "old_o": xy(Mo, th_fo), "geo": c(A, th_fo)}


def outputs_mech(self, L, LT):
    b = self.bodies(L, LT)
    return {"geo": F.lon_of_theta(b["geo"][2]), "helio": F.lon_of_theta(b["h"][2]),
            "phi_p": F.lon_of_theta(b["sp"][2]), "phi_t": F.lon_of_theta(b["st"][2] - self.k_T),
            "phi_t_bras2": F.lon_of_theta(b["b2"][2]) - math.pi,
            "epi": F.lon_of_theta(b["v2"][2] + self.alpha)}


def outputs_closed(self, L, LT):
    el, elt = self.el, self.elt
    L, LT = np.asarray(L, float), np.asarray(LT, float)
    pt = LW.equant_phi_c(LT, elt["e"], elt["varpi"])
    xp = LW.eqe_pos(L, el["a"], el["e"], el["varpi"])
    xt = LW.equant_pos(pt, elt["a"], elt["e"], elt["varpi"])
    return {"geo": F.lon_of_vec(self.s * (xp - xt)), "helio": LW.eqe_true_lon(L, el["e"], el["varpi"]),
            "phi_p": LW.equant_phi_c(L, el["e"], el["varpi"]), "phi_t": pt, "phi_t_bras2": pt,
            "epi": LW.eqe_epicyclet_lon(L, el["varpi"])}


def identity(self, L, LT):
    """(G − O) des pièces et s·(X_p − X_T) en forme fermée (mm), X_p du modèle EQE."""
    b = self.bodies(L, LT)
    g = np.stack(b["g"][:2], axis=-1) - self.O
    el, elt = self.el, self.elt
    xp = LW.eqe_pos(L, el["a"], el["e"], el["varpi"])
    xt = LW.equant_pos(LW.equant_phi_c(LT, elt["e"], elt["varpi"]), elt["a"], elt["e"], elt["varpi"])
    return g, self.s * (xp - xt)


def transmissions(self, L, LT):
    b = self.bodies(L, LT)
    pin = lambda k: np.stack(b[k][:2], axis=-1)  # noqa: E731
    return {"goupille_T←bras_T": LW.transmission_angle(b["arm_t"][2], pin("pin_t"), self.CT),
            "goupille_p←bras_p": LW.transmission_angle(b["arm_p"][2], pin("pin_p"), self.CP)}
