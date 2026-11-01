"""Tour de Mercure (suite) : prise héliocentrique (E3 T1), nid coaxial en A et module vectoriel à ellipse exacte (E2).

Nid en A (de l'intérieur vers l'extérieur) : PE (+E, Ø 2), SE (−E), S_T (φ_C,T), H (héliocentrique). Ordre des
pieds (E3) = ordre des têtes inversé (E2) : un membre ne porte une pièce que là où il est le plus extérieur.
E2, de P2 vers P1 :
  bossage F (fixe, sur P2 ; palier de H en A, porte le suiveur F en F = A − s·C_p) ; suiveur F ; pont du bras 1
  (second palier de l'arbre de W2, dans le plan de l'Oldham F, hors de sa portée) ; Oldham F → A ; moyeu de H ;
  moyeu de S_T ; Oldham S_T → W0 ; excentrique de SE (centre P1' = A + s(a−b)/2·u(ϖ − E)), long de toute la pile
  Oldham W – W0 – bras 1 – Oldham B ; le manchon du bras 1 y tourne, du tube SE au moyeu de PE (palier de précision) ;
  collerette de W0 (moyeu 2 de l'Oldham W) et W0 (chaîne m 0,4 28–10–28) tournent sur ce manchon ; bras 1
  (s(a+b)/2 à ϖ + E), brasé au manchon, à la colonne du pont et au bossage de bout ; Oldham PE → bras 1 ; moyeu de
  PE ; bras 2 (s·a_T à φ_C,T + 180°) sur l'arbre de W2 ; goupille G ; collerette de geo_mercury#z0 ; Oldham O → A ;
  suiveur O (O = A + s(C_T − C_p)) sur un bossage fixe pendu sous P1.
Tenue (§ 6.7, study/kepler.md § 10) : le bras 1 est porté par le corps SE (nid) sur 7,1 mm (jeu 5 µm) et non plus par
W0 ; l'arbre de W2 a trois alésages alignés (pont, bras 1, bossage de bout : 14,1 mm, alésés en ligne après brasage) ;
le suiveur O est descendu au plus près du bras 2.
G − O = s·(X_p − X_T) : X_p = −ae·u(ϖ) + ((a+b)/2)u(ϖ+E) + ((a−b)/2)u(ϖ−E) exactement (ellipse de Kepler).
"""
import math

import numpy as np

import geom2d as G
import kparts as PT
import tower_mercury as TM

W2_ARB_R, G_PIN_R, GEO_R, FOU_STUD = 0.75, 0.75, 2.0, 0.6
R_E = 2.05                            # excentrique de SE (rayon extérieur)
SLV_B1 = (R_E + PT.FIT_FINE, R_E + PT.FIT_FINE + PT.WALL + 0.05)   # manchon du bras 1 sur l'excentrique (alésage, ext.)
COL_R, COL_GAP, TIP_R = 1.0, 0.55, 2.2                      # colonne du pont (Ø 2), jeu à la denture de W2 ; bout
W2_BORE = W2_ARB_R + PT.FIT_FINE                            # alésages de précision de l'arbre de W2 (alignés)
G_ENGAGE = 1.3                                              # engagement de la goupille G dans le suiveur O
# Oldham : corps 1,0 entre deux moyeux, jeu axial 0,3 de chaque côté (écart entre moyeux 1,6), tenons engagés de 1,0.
# Suiveur F : portée de 1,0 mm sur le bossage F (221,2–222,2), puis 0,3 mm de jeu au-dessus du bossage, puis la bande
# des rainures de l'Oldham F (1,0 mm) : les tenons, qui tombent dans l'alésage du suiveur, ne touchent ni le bossage
# ni la portée (2026-10-07 ; avant : suiveur de 1,6 mm, tenons 0,4 mm dans le bossage). Le reste de la pile monte
# de DZ = 0,7 mm (pris sur le bossage O, pendu à P1, qui raccourcit).
DZ = 0.7
ZM = {"boss_f": (221.0, 222.2), "fol_f": (221.2, 222.2 + PT.AX_GAP + 1.0)}
ZM.update({k: (z0 + DZ, z1 + DZ) for k, (z0, z1) in {
    "pont": (223.1, 224.1), "old_f": (223.1, 224.1), "hub_h": (224.4, 225.9), "hub_st": (226.2, 227.7),
    "old_w": (228.0, 229.0), "hub_w0": (229.3, 230.5), "w0": (230.8, 232.3), "b1": (232.6, 234.1),
    "old_b": (234.4, 235.4), "hub_pe": (235.7, 237.2), "b2": (237.5, 238.9), "coll": (239.2, 240.7),
    "old_o": (241.0, 242.0), "fol_o": (242.3, 244.0)}.items()})
ZM["boss_o"] = (ZM["fol_o"][1] - 1.2, 249.0)            # portée du suiveur O : 1,2 mm (bossage pendu sous P1)
ZM["boss_se"] = (ZM["old_w"][0], ZM["old_b"][1])          # excentrique : de l'Oldham W à l'Oldham B compris
ZM["slv_b1"] = (ZM["boss_se"][0] + PT.AX_GAP, ZM["boss_se"][1])   # manchon du bras 1 : au-dessus du tube SE (jeu axial)
ZM["tip_b1"] = (ZM["b1"][0], ZM["hub_pe"][1])             # bossage de bout du bras 1 (troisième palier de W2)


def oldham_dims(d, r_free, lug=1.2, w=1.0, g_min=0.0):
    """Cotes d'un Oldham (décalage d, éventuellement variable ≤ d) : disque r_free → l_out + 0,3, tenons l_in → l_out,
    rainures des moyeux g_in → g_out (course ≥ 0,3 mm de chaque côté). g_min : fond de rainure minimal (alésage d'un
    moyeu qui est une portée + paroi WALL, comme `kparts.oldham_sizes`) ; sans g_min, g_in peut déboucher dans
    l'alésage, ce qui n'est admis que si la bande des rainures est hors de toute portée (contrôle « groove_journal »)."""
    l_in = max(r_free + 0.3, g_min + d + PT.SLOT_MARGIN + 1e-3)
    l_out = l_in + lug
    g_in = max(0.0, l_in - d - PT.SLOT_MARGIN - 1e-3)
    g_out = l_out + d + PT.SLOT_MARGIN + 1e-3
    return {"d": d, "g_in": g_in, "g_out": g_out, "l_in": l_in, "l_out": l_out, "w": w, "mid_r_in": r_free,
            "mid_r_out": l_out + 0.3, "hub_r_min": g_out + PT.WALL}


def module(self):
    n, A, Fp, O = self.name, self.A, self.Fp, self.O
    L = lambda k: "%s#%s" % (n, k)  # noqa: E731
    lay2, lay = ["E2.mod"], ["E3.uak", "E3.T1", "P2", "E2.mod"]
    FIT = PT.FIT
    self.r_fou = TM.M4 * (self.z0 + self.zi) / 2.0
    self.rho_t = TM.RHO_T
    z = TM.Z
    # ---- nid coaxial en A
    self.add(PT.tube_part(n, "tube_PE", (z["c1"][0], ZM["hub_pe"][1]), "pe", A, TM.R_PE, 0.0, "arbre PE (+E)",
                          "de la roue PE au moyeu de PE (bras 1)", layers=lay, kind="arbor"))
    self.add(PT.tube_part(n, "tube_SE", (z["c4"][0], ZM["boss_se"][0]), "se", A, TM.R_SE, TM.R_PE + FIT,
                          "tube SE (−E)", "de la roue SE à l'excentrique", layers=lay))
    self.add(PT.tube_part(n, "tube_ST", (z["c5"][0], ZM["hub_st"][0] + 1.0), "st", A, TM.R_ST, TM.R_SE + FIT,
                          "tube S_T (φ_C,T)", "de la roue S_T au moyeu de l'Oldham W0", layers=lay))
    self.add(PT.tube_part(n, "tube_H", (z["prise"][0], ZM["hub_h"][1]), "h", A, TM.R_H, TM.R_ST + FIT,
                          "tube H (longitude héliocentrique)", "du suiveur F (par l'Oldham) à la roue de prise",
                          layers=["E3.T1", "P2", "E2.mod"]))
    self.add(PT.gear_part(n, "prise", z["prise"], "h", A, 46, 0.5, TM.R_H, "roue de prise héliocentrique",
                          "46 dents m 0,5 sur le tube H (A), mène orr_%s#prise à 23 mm" % n,
                          mesh_with=["orr_%s#prise" % n], layers=["E3.T1"]))
    import arch as AR
    hole = AR.plate_hole_around("platine_P2", A)
    r_ph = TM.R_H + FIT + PT.WALL + TM.GAP
    if hole is not None:
        r_ph = max(r_ph, hole["r"] + float(np.hypot(*(A - np.asarray(hole["c"], float)))) + 2.0)
    self.add(PT.make(n, "palier_H", "plate_bush", z["pal_h"], "fixed", A, [PT.ring_shape(r_ph, TM.R_H + FIT)],
                     "palier du tube H pendu sous P2", "second palier fixe du nid (avec le bossage F) : portée %.1f mm"
                     % (ZM["boss_f"][1] - z["pal_h"][0]), layers=["E3.T1"], bore=TM.R_H + FIT))
    # ---- suiveur F (héliocentrique) et Oldham F → A
    d_f = float(np.hypot(*(Fp - A)))
    r_boss = TM.R_H + FIT + d_f + PT.WALL + TM.GAP
    of = oldham_dims(d_f, TM.R_H + d_f + 0.5 + TM.GAP)
    self.add(PT.make(n, "bossage_F", "plate_bush", ZM["boss_f"], "fixed", Fp,
                     [PT.ring_shape(r_boss, TM.R_H + FIT, tuple(A - Fp))], "bossage excentrique fixe (sur P2)",
                     "palier de H (centre A) ; porte le suiveur F (centre F)", layers=lay2, bore=TM.R_H + FIT))
    rmin, rmax = self.el["a"] * (1 - self.e), self.el["a"] * (1 + self.e)
    fhw = PT.slot_hw(W2_ARB_R)
    x0, x1 = PT.slot_extent(self.s * rmin * (1 - 1e-4), self.s * rmax * (1 + 1e-4), W2_ARB_R)
    Rh = max(of["hub_r_min"], r_boss + FIT + PT.WALL)
    self.add(PT.make(n, "suiveur_F", "follower", ZM["fol_f"], "fol_f", Fp,
                     [PT.slotted_arm_shape(Rh, r_boss + FIT, x1, 1.6, (x0, x1), fhw)], "suiveur F (héliocentrique)",
                     "pivot F = A − s·C_p ; lit l'arbre de W2 (point planète)", slots=[PT.slot_record(x0, x1, fhw)],
                     grooves=PT.grooves(of, "y"), bore=r_boss + FIT, layers=lay2))
    self.add(PT.make(n, "oldham_F", "oldham_disc", ZM["old_f"], "old_f", A, [PT.oldham_mid_shape(of)],
                     "disque d'Oldham (héliocentrique)", "A ↔ F, 1:1 exact", lugs=PT.lugs(of), layers=lay2))
    self.add(PT.make(n, "moyeu_H", "bush", ZM["hub_h"], "h", A, [PT.ring_shape(of["hub_r_min"], TM.R_ST + FIT)],
                     "moyeu du tube H", "moyeu 1 de l'Oldham F", grooves=PT.grooves(of, "x"), bore=TM.R_ST + FIT,
                     layers=lay2))
    # ---- S_T → W0 (Oldham), excentrique de SE, manchon et bras 1, W0, Oldham PE → bras 1
    # Les deux Oldham entourent le manchon du bras 1 (corps du disque : r libre = manchon + 2·décalage + 0,5).
    eps = self.eps
    r_mid = SLV_B1[1] + 2 * eps + 0.5 + TM.GAP
    ow = oldham_dims(eps, r_mid, lug=1.0, g_min=SLV_B1[1] + FIT + PT.WALL)   # moyeu de W0 : portée sur le manchon
    self.add(PT.make(n, "moyeu_ST", "bush", ZM["hub_st"], "st", A, [PT.ring_shape(ow["hub_r_min"], TM.R_SE + FIT)],
                     "moyeu du tube S_T", "moyeu 1 de l'Oldham W0", grooves=PT.grooves(ow, "x"), bore=TM.R_SE + FIT,
                     layers=lay2))
    self.add(PT.make(n, "oldham_W", "oldham_disc", ZM["old_w"], "old_w", A, [PT.oldham_mid_shape(ow)],
                     "disque d'Oldham (Terre → W0)", "A → P1' (décalage tournant de s(a−b)/2), 1:1 exact ; entoure "
                     "le manchon du bras 1", lugs=PT.lugs(ow), layers=lay2))
    self.add(PT.make(n, "excentrique", "bush", ZM["boss_se"], "se_e", A,
                     [G.shape(G.circle(R_E, (eps, 0.0)), [G.circle(TM.R_PE + FIT, solid=False)])],
                     "excentrique de SE (petit bras (a − b)/2)", "centre P1' à s(a−b)/2 de A, à l'angle ϖ − E ; "
                     "tourillon du manchon du bras 1 sur %.1f mm" % (ZM["boss_se"][1] - ZM["boss_se"][0]),
                     bore=TM.R_PE + FIT, shaft_at=[eps, 0.0], layers=lay2))
    self.add(PT.tube_part(n, "manchon_b1", ZM["slv_b1"], "b1", A, SLV_B1[1], SLV_B1[0], "manchon du bras 1",
                          "tourne sur l'excentrique (palier de précision, jeu %.3f mm) ; porte W0 ; brasé au bras 1"
                          % PT.FIT_FINE, layers=lay2, kind="tube"))
    self.add(PT.make(n, "moyeu_W0", "bush", ZM["hub_w0"], "w0", A, [PT.ring_shape(ow["hub_r_min"], SLV_B1[1] + FIT)],
                     "collerette de W0", "moyeu 2 de l'Oldham W0 (les rainures restent hors de la denture de W0)",
                     grooves=PT.grooves(ow, "y"), bore=SLV_B1[1] + FIT, layers=lay2))
    self.add(PT.gear_part(n, "W0", (ZM["hub_w0"][1], ZM["w0"][1]), "w0", A, self.z0, TM.M4, SLV_B1[1] + FIT,
                          "roue W0 (au pivot du bras 1)", "28 dents m 0,4 ; tourne sur le manchon du bras 1 ; angle "
                          "φ_C,T (Oldham)", mesh_with=[L("fou")], layers=lay2))
    ob = oldham_dims(eps, r_mid, g_min=SLV_B1[1] + PT.WALL)            # paroi rainure/alésage du bras 1 ≥ 0,8
    A1 = self.A1
    d_col = PT.gear_tip_r(self.z0, TM.M4) + COL_GAP + COL_R    # colonne du pont, à côté de W2, perpendiculaire
    stub = PT.place(PT.crank_shape(TIP_R, W2_BORE, d_col, 1.6, COL_R, r_tip=TIP_R), A1, 0.0, math.pi / 2)
    self.add(PT.make(n, "bras1", "arm", ZM["b1"], "b1", A,
                     [PT.crank_shape(ob["hub_r_min"], SLV_B1[1], A1, 2.0, W2_BORE, r_tip=TIP_R), stub],
                     "bras 1 (grand bras planète (a + b)/2)", "pivot P1' (manchon sur l'excentrique) ; s(a+b)/2 à "
                     "ϖ + E ; ergot portant la colonne du pont", stud_at=[self.r_fou, 0.0], tip_at=[A1, 0.0],
                     col_at=[A1, d_col], bore=SLV_B1[1], grooves=PT.grooves(ob, "y"), layers=lay2))
    self.add(PT.make(n, "pont_W2", "arm", ZM["pont"], "b1", A, [stub], "pont de l'arbre de W2",
                     "palier bas de l'arbre de W2, sous la chaîne, dans le plan de l'Oldham F (hors de sa portée) ; "
                     "porté par la colonne, brasé, alésé en ligne avec le bras 1", bore=W2_BORE, layers=lay2))
    self.add(PT.make(n, "colonne_b1", "arbor", (ZM["pont"][0], ZM["b1"][1]), "b1", A,
                     [G.shape(G.circle(COL_R, (A1, d_col)))], "colonne du pont de W2",
                     "brasée dans le bras 1 et dans le pont ; les alésages de l'arbre de W2 sont repris en une passe "
                     "après brasage", layers=lay2))
    self.add(PT.make(n, "bossage_b1", "bush", ZM["tip_b1"], "b1", A,
                     [G.shape(G.circle(TIP_R, (A1, 0.0)), [G.circle(W2_BORE, (A1, 0.0), solid=False)])],
                     "bossage de bout du bras 1", "palier haut de l'arbre de W2 (jusque sous le bras 2), brasé dans le "
                     "bras 1", bore=W2_BORE, layers=lay2))
    self.add(PT.make(n, "goujon_fou", "arbor", (ZM["w0"][0], ZM["b1"][1]), "b1", A,
                     [G.shape(G.circle(FOU_STUD, (self.r_fou, 0.0)))], "axe du fou (sur le bras 1)", "goujon chassé",
                     layers=lay2))
    self.add(PT.gear_part(n, "fou", ZM["w0"], "fou", A, self.zi, TM.M4, FOU_STUD + FIT, "fou de la chaîne 1:1",
                          "10 dents m 0,4", mesh_with=[L("W0"), L("W2")], layers=lay2))
    self.add(PT.gear_part(n, "W2", ZM["w0"], "w2", A, self.z0, TM.M4, W2_ARB_R, "roue W2 (bout du bras 1)",
                          "28 dents : garde l'angle absolu φ_C,T", mesh_with=[L("fou")], layers=lay2))
    self.add(PT.tube_part(n, "arbre_W2", (ZM["fol_f"][0], ZM["b2"][1]), "w2", A, W2_ARB_R, 0.0, "arbre de W2",
                          "point planète : son pied est la goupille du suiveur F ; porte W2 et le bras 2 ; trois "
                          "alésages alignés (pont, bras 1, bossage)", layers=lay2, kind="arbor"))
    self.part("arbre_W2")["pin_r"] = W2_ARB_R
    self.add(PT.make(n, "oldham_B", "oldham_disc", ZM["old_b"], "old_b", A, [PT.oldham_mid_shape(ob)],
                     "disque d'Oldham (PE → bras 1)", "A → P1', 1:1 exact ; entoure le manchon du bras 1",
                     lugs=PT.lugs(ob), layers=lay2))
    self.add(PT.make(n, "moyeu_PE", "bush", ZM["hub_pe"], "pe_hub", A, [PT.ring_shape(ob["hub_r_min"], TM.R_PE)],
                     "moyeu de PE (tête de l'arbre)", "moyeu 1 de l'Oldham du bras 1", grooves=PT.grooves(ob, "x"),
                     bore=TM.R_PE, layers=lay2))
    self.d_col = d_col
    # ---- bras 2, goupille G, suiveur O, Oldham O → A
    b2 = PT.crank_shape(2.0, 0.0, self.A2, 1.6, G_PIN_R)
    self.add(PT.make(n, "bras2", "arm", ZM["b2"], "b2", A, [b2], "bras 2 (vecteur Terre → Soleil)",
                     "sur l'arbre de W2 à φ_C,T + 180° ; A2 = s·a_T", pin_at=[self.A2, 0.0], layers=lay2))
    self.add(PT.pin_part(n, "goupille_G", (ZM["b2"][0], ZM["fol_o"][0] + G_ENGAGE), "g", A, "goupille G",
                         "G − O = s·(planète − Terre) ; monte jusqu'au suiveur O", r=G_PIN_R, layers=lay2))
    d_o = float(np.hypot(*(O - A)))
    r_bo = GEO_R + FIT + d_o + PT.WALL + TM.GAP
    # rainures du suiveur O hors de sa portée sur le bossage (paroi WALL) : tenons au-delà du bossage
    oo = oldham_dims(d_o, GEO_R + d_o + 0.5 + TM.GAP, g_min=r_bo + FIT + PT.WALL)
    self.add(PT.make(n, "bossage_O", "plate_bush", ZM["boss_o"], "fixed", A,
                     [G.shape(G.circle(r_bo, tuple(O - A)), [G.circle(GEO_R + FIT, solid=False)])],
                     "bossage excentrique fixe (sous P1)", "palier de geo_%s#z0 (A) ; porte le suiveur O (O)" % n,
                     layers=lay2, bore=GEO_R + FIT))
    gr = self.geo_r_range()
    ghw = PT.slot_hw(G_PIN_R)
    x0, x1 = PT.slot_extent(self.s * gr[0], self.s * gr[1], G_PIN_R)
    self.add(PT.make(n, "suiveur_O", "follower", ZM["fol_o"], "fol_o", O,
                     [PT.slotted_arm_shape(max(oo["hub_r_min"], r_bo + FIT + PT.WALL), r_bo + FIT, x1, 1.6,
                                           (x0, x1), ghw)],
                     "suiveur O (géocentrique)", "pivot O = A + s(C_T − C_p) ; moyeu 2 de l'Oldham O",
                     slots=[PT.slot_record(x0, x1, ghw)], grooves=PT.grooves(oo, "y"), bore=r_bo + FIT,
                     layers=lay2))
    self.add(PT.make(n, "oldham_O", "oldham_disc", ZM["old_o"], "old_o", A, [PT.oldham_mid_shape(oo)],
                     "disque d'Oldham (géocentrique)", "O → A, 1:1 exact", lugs=PT.lugs(oo), layers=lay2))
    self.add(PT.make(n, "collerette_geo", "bush", ZM["coll"], "geo", A, [PT.ring_shape(oo["hub_r_min"], GEO_R)],
                     "collerette de geo_%s#z0" % n, "moyeu 1 de l'Oldham O ; calée au pied de l'arbre géocentrique",
                     grooves=PT.grooves(oo, "x"), bore=GEO_R, layers=lay2))
    self.oldhams = {"F": of, "W": ow, "B": ob, "O": oo}
    self.d_f, self.d_o, self.r_boss, self.r_bo = d_f, d_o, r_boss, r_bo


def geo_r_range(self):
    """|X_p − X_T| (u.a.) sur l'espace d'état (E × φ_C,T, grille 721 × 721), marge relative 1e-3."""
    import laws as LW
    g = np.linspace(0, 2 * np.pi, 721)
    xp = LW.ellipse_arms(g, self.el["a"], self.e, self.el["varpi"])
    xt = LW.equant_pos(g, self.elt["a"], self.elt["e"], self.elt["varpi"])
    d = np.hypot(xp[:, None, 0] - xt[None, :, 0], xp[:, None, 1] - xt[None, :, 1])
    return d.min() * (1 - 1e-3), d.max() * (1 + 1e-3)
