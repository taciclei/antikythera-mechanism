"""Tour de Mars (suite) : module vectoriel EQE (E2, z 221–249), voir tower_mars.py.

De l'arrière vers l'avant (pivot du bras 1 = axe A) :
  boss_F / f / old_F / hub_H : bossage fixe sur P2 (palier de H en A, suiveur F en F = A − s·C_p), Oldham F → A ;
  col_B2 / old_tip : au bout du bras 1, collier de l'arbre B2 et disque d'Oldham T → T' (décalage ε) ;
  W : chaîne W0 (S_T) – fou – W2 (angle absolu φ_C,T) ; W2 est le moyeu 1 de l'Oldham du bout, tourne sur la fusée ;
  pont_1 : pont du bras 1 (colonne brasée à côté de V2) ; sa fusée descend dans W2 : avec le bras 1, trois alésages
           repris en ligne tiennent la bague sur 7,9 mm ;
  V : chaîne V0 (E) – fou – V2 (angle absolu 3L − 2ϖ) ; V2 = bague excentrique : son alésage, décalé de ε, porte B2 ;
  b1 : bras 1 sur S_p, A1 = m(z0 + z_fou) = s·a(1 − e²/4) ; b2 : bras 2 sur B2 (T'), A2 = s·a_T à φ_C,T + 180° ;
  o : suiveur O (géocentrique) posé sur le bras 2, calé sur son arbre (centre O = A + s(C_T − C_p)) ;
  pont_O : pont fixe pendu à P1 (trois colonnes), palier de l'arbre du suiveur O ;
  hub_O / old_O / col_geo : Oldham O → A au-dessus du suiveur (hors de portée de la goupille G) ; boss_geo sous P1.
"""
import numpy as np

import geom2d as G
import laws as LW
import kparts as PT
import tower_mars as TM

Z = TM.Z


def build_module(t):
    n, A, Fp, O = t.name, t.A, t.F, t.O
    z0, zi, _ = t.teeth
    s, A1, A2, ci, eps = t.s, t.A1, t.A2, t.ci, t.eps
    lay = ["E2.mod"]
    # ---- suiveur F (héliocentrique) et Oldham F → A
    d_f = float(np.hypot(*(Fp - A)))
    r_boss = TM.H_R[1] + PT.FIT + d_f + PT.WALL + TM.GAP
    of = PT.oldham_sizes(d_f, TM.H_R[1] + d_f + 0.5 + TM.GAP, r_boss + PT.FIT, TM.ST_R[1] + PT.FIT)
    t.add(PT.make(n, "bossage_F", "plate_bush", Z["boss_F"], "fixed", Fp,
                  [PT.ring_shape(r_boss, TM.H_R[1] + PT.FIT, tuple(A - Fp))], "bossage excentrique fixe (sur P2)",
                  "palier de H (centre A) ; porte le suiveur F (centre F)", layers=lay, bore=TM.H_R[1] + PT.FIT))
    rp = t.planet_r_range()
    fhw = PT.slot_hw(TM.B2_R)
    x0, x1 = PT.slot_extent(s * rp[0], s * rp[1], TM.B2_R)
    t.add(PT.make(n, "suiveur_F", "follower", Z["f"], "fol_f", Fp,
                  [PT.slotted_arm_shape(of["hub_r_min"], r_boss + PT.FIT, x1, 1.6, (x0, x1), fhw)],
                  "suiveur F (héliocentrique)", "pivot F = A − s·C_p ; lit le pied de l'arbre B2 (point planète EQE)",
                  slots=[PT.slot_record(x0, x1, fhw)], grooves=PT.grooves(of, "x"), bore=r_boss + PT.FIT,
                  layers=lay))
    t.add(PT.make(n, "oldham_F", "oldham_disc", Z["old_F"], "old_f", A, [PT.oldham_mid_shape(of)],
                  "disque d'Oldham (héliocentrique)", "F → A, 1:1 exact", lugs=PT.lugs(of), layers=lay))
    t.add(PT.make(n, "moyeu_H", "bush", Z["hub_H"], "h", A, [PT.ring_shape(of["hub_r_min"], TM.ST_R[1] + PT.FIT)],
                  "collerette du tube H", "moyeu 2 de l'Oldham F", grooves=PT.grooves(of, "y"),
                  bore=TM.ST_R[1] + PT.FIT, layers=lay))
    # ---- chaînes W (φ_C,T) et V (3L − 2ϖ) sur le bras 1
    for ch, body0, r0, body_i, body_2 in (("W", "st", TM.ST_R[1], "iw", "w2"), ("V", "e", TM.E_R[1], "iv", "v2")):
        t.add(PT.gear_part(n, ch + "0", Z[ch], body0, A, z0, TM.M, r0, "roue %s0 (au pivot du bras 1)" % ch,
                           "calée sur %s" % ("S_T : φ_C,T" if ch == "W" else "E : 3L − 2ϖ"),
                           mesh_with=["%s#fou_%s" % (n, ch)]))
        t.add(PT.gear_part(n, "fou_" + ch, Z[ch], body_i, A + [ci, 0.0], zi, TM.M, TM.AXB_R + PT.FIT,
                           "pignon fou de la chaîne %s" % ch, "tourne sur le goujon du bras 1",
                           mesh_with=["%s#%s0" % (n, ch), "%s#%s2" % (n, ch)]))
    w2_bore = TM.FUS_R + PT.FIT                    # W2 tourne sur la fusée du pont du bras 1
    ot = PT.oldham_sizes(eps, TM.B2_R + eps + 0.5 + TM.GAP, w2_bore, TM.B2_R, lug_len=1.4)   # paroi ≥ 0,8 sous le pied
    t.add(PT.gear_part(n, "W2", Z["W"], "w2", A + [A1, 0.0], z0, TM.M, w2_bore, "roue W2 (bout du bras 1)",
                       "angle absolu φ_C,T ; tourne sur la fusée du pont du bras 1 ; moyeu 1 de l'Oldham T → T'",
                       mesh_with=["%s#fou_W" % n]))
    t.part("W2")["grooves"] = PT.grooves(ot, "x")
    ex, ey = t.ecc_local
    hole = (ex, ey, TM.B2_R + PT.FIT_FINE)         # palier de précision de B2 (porte-à-faux du pied et de G)
    t.add(PT.gear_part(n, "V2", Z["V"], "v2", A + [A1, 0.0], z0, TM.M, TM.V_R, "roue V2 (bout du bras 1)",
                       "angle absolu 3L − 2ϖ ; calée sur la bague excentrique", mesh_with=["%s#fou_V" % n]))
    t.add(PT.make(n, "bague_V2", "bush", (Z["old_tip"][1] + 0.3, Z["b1"][1]), "v2", A + [A1, 0.0],
                  [G.shape(G.circle(TM.V_R), [G.circle(hole[2], (ex, ey), solid=False)])],
                  "bague excentrique (épicyclet)", "tourne dans la fusée et le pont du bras 1 et dans le bras 1 (centre "
                  "T, trois alésages repris en ligne : portée %.1f mm) ; porte V2 ; alésage décalé de ε = %.4f mm qui "
                  "porte l'arbre B2" % (Z["b1"][1] - Z["W"][0], eps),
                  layers=lay, bore=hole[2]))
    t.add(PT.make(n, "axe_fou", "arbor", (Z["W"][0], Z["b1"][1]), "sp", A, [G.shape(G.circle(TM.AXB_R, (ci, 0.0)))],
                  "goujon des fous (sur le bras 1)", "porte les fous des chaînes W et V", layers=lay))
    # bout du bras 1 : la bague est tenue sur toute la hauteur de la chaîne (avenant § 6.7, C2 au pied de B2 et à G) ;
    # pont sous V2 (entre les plans W et V) porté par une colonne à côté de V2, perpendiculaire au bras, et fusée sous
    # le pont dans l'alésage de W2 ; bras 1, colonne et pont brasés, puis les trois alésages de la bague (fusée, pont,
    # bras 1) repris en une passe (alésage en ligne, FIT_FINE + COAX_LINE)
    v_bore = TM.V_R + PT.FIT_FINE
    d_col = PT.gear_tip_r(z0, TM.M) + TM.COL_GAP + TM.COL_R
    stub = lambda: PT.place(PT.crank_shape(2.6, v_bore, d_col, 1.6, TM.COL_R, r_tip=2.2), A1, 0.0,  # noqa: E731
                            np.pi / 2)
    t.add(PT.make(n, "bras1", "arm", Z["b1"], "sp", A,
                  [PT.crank_shape(3.0, TM.SP_R, A1, 2.0, v_bore, r_tip=2.6, extra_holes=[(ci, 0.0, TM.AXB_R)]),
                   stub()],
                  "bras 1 (vecteur planète, manivelle raccourcie)", "calé sur S_p : A1 = s·a(1 − e²/4) à φ_C,p ; ergot "
                  "portant la colonne du pont", stud_at=[ci, 0.0], tip_at=[A1, 0.0], col_at=[A1, d_col], bore=TM.SP_R,
                  layers=lay))
    t.add(PT.make(n, "pont_1", "arm", Z["pont_1"], "sp", A, [stub()], "pont du bras 1 (sous V2)",
                  "second palier de la bague excentrique ; porté par la colonne, brasé avec elle et le bras 1, alésé en "
                  "ligne avec le bras 1", bore=v_bore, layers=lay))
    t.add(PT.make(n, "fusee_1", "bush", (Z["W"][0], Z["pont_1"][0]), "sp", A,
                  [G.shape(G.circle(TM.FUS_R, (A1, 0.0)), [G.circle(v_bore, (A1, 0.0), solid=False)])],
                  "fusée du pont du bras 1", "tournée sous le pont (même pièce) : palier bas de la bague (alésage en "
                  "ligne), W2 tourne dessus", bore=v_bore, layers=lay))
    t.add(PT.make(n, "colonne_1", "arbor", (Z["pont_1"][0], Z["b1"][1]), "sp", A,
                  [G.shape(G.circle(TM.COL_R, (A1, d_col)))], "colonne du pont du bras 1",
                  "brasée dans le bras 1 et dans le pont ; les alésages de la bague sont repris en une passe après "
                  "brasage (alésage en ligne)", layers=lay))
    t.d_col1 = d_col
    # ---- bout du bras 1 : Oldham T → T', arbre B2, bras 2, goupille G
    Tp = A + [A1 + ex, ey]
    t.add(PT.make(n, "oldham_tip", "oldham_disc", Z["old_tip"], "old_tip", A + [A1, 0.0], [PT.oldham_mid_shape(ot)],
                  "disque d'Oldham du bout (T → T')", "W2 → arbre B2, 1:1 exact (décalage ε)", lugs=PT.lugs(ot),
                  layers=lay))
    t.add(PT.make(n, "collier_B2", "bush", Z["col_B2"], "b2c", Tp, [PT.ring_shape(ot["hub_r_min"], TM.B2_R)],
                  "collier de l'arbre B2", "moyeu 2 de l'Oldham du bout", grooves=PT.grooves(ot, "y"), bore=TM.B2_R,
                  layers=lay))
    t.add(PT.tube_part(n, "arbre_B2", (Z["f"][0], Z["b2"][0] + 1.0), "b2", Tp, TM.B2_R, 0.0, "arbre B2 (point planète)",
                       "tourne dans l'alésage excentré de V2 (centre T' = T + ε u(3L − 2ϖ)) ; porte le bras 2 ; "
                       "son pied est la goupille du suiveur F", layers=lay, kind="arbor"))
    t.part("arbre_B2")["pin_r"] = TM.B2_R
    t.add(PT.make(n, "bras2", "arm", Z["b2"], "b2", Tp, [PT.crank_shape(2.0, 0.0, A2, 1.6, TM.G_PIN_R)],
                  "bras 2 (vecteur Terre → Soleil)", "sur l'arbre B2 à φ_C,T + 180° ; A2 = s·a_T", pin_at=[A2, 0.0],
                  layers=lay))
    t.add(PT.pin_part(n, "goupille_G", (Z["b2"][0] + 1.0, Z["o"][1] - 0.3), "g", Tp + [A2, 0.0], "goupille G",
                      "G − O = s·(planète − Terre) ; monte dans le suiveur O posé sur le bras 2", r=TM.G_PIN_R,
                      layers=lay))
    # ---- suiveur O, pont pendu à P1, Oldham O → A au-dessus
    gr = t.geo_r_range()
    ghw = PT.slot_hw(TM.G_PIN_R)
    x0, x1 = PT.slot_extent(s * gr[0], s * gr[1], TM.G_PIN_R)
    t.add(PT.make(n, "suiveur_O", "follower", Z["o"], "fol_o", O,
                  [PT.slotted_arm_shape(TM.O_HUB_R, TM.O_ARB_R, x1, 1.6, (x0, x1), ghw)], "suiveur O (géocentrique)",
                  "pivot O = A + s(C_T − C_p), calé sur son arbre ; lit la goupille G", slots=[PT.slot_record(x0, x1, ghw)],
                  bore=TM.O_ARB_R, layers=lay))
    t.add(PT.tube_part(n, "arbre_O", (Z["o"][0], Z["hub_O"][0]), "fol_o", O, TM.O_ARB_R, 0.0, "arbre du suiveur O",
                       "tourne dans le pont pendu ; porte la collerette (moyeu 1 de l'Oldham O → A)", layers=lay,
                       kind="arbor"))
    d_o = float(np.hypot(*(O - A)))
    oo = PT.oldham_sizes(d_o, 0.5, 0.5, 0.5, lug_len=1.5)
    r_col = d_o + oo["hub_r_min"] + 0.5 + TM.GAP + 1.0
    t.add(PT.make(n, "pont_O", "plate_bush", Z["pont_O"], "fixed", A,
                  [G.shape(G.circle(r_col + 1.0 + PT.WALL), [G.circle(TM.O_ARB_R + PT.FIT, tuple(O - A), solid=False)])],
                  "pont fixe du suiveur O", "pendu à P1 par trois colonnes ; palier de l'arbre du suiveur O (centre O)",
                  layers=lay, bore=TM.O_ARB_R + PT.FIT))
    t.add(PT.make(n, "colonnes_O", "plate_bush", (Z["pont_O"][1], 249.0), "fixed", A,
                  [G.shape(G.circle(1.0, xy)) for xy in PT.tri(r_col)], "trois colonnes (sous P1)",
                  "portent le pont du suiveur O", layers=lay))
    t.add(PT.make(n, "moyeu_O", "bush", Z["hub_O"], "fol_o", O, [PT.ring_shape(oo["hub_r_min"], 0.0)],
                  "collerette de l'arbre du suiveur O", "moyeu 1 de l'Oldham O → A", grooves=PT.grooves(oo, "x"),
                  bore=0.0, layers=lay))
    t.add(PT.make(n, "oldham_O", "oldham_disc", Z["old_O"], "old_o", O, [PT.oldham_mid_shape(oo)],
                  "disque d'Oldham (géocentrique)", "O → A, 1:1 exact", lugs=PT.lugs(oo), layers=lay))
    t.add(PT.make(n, "collerette_geo", "bush", Z["col_geo"], "geo", A, [PT.ring_shape(oo["hub_r_min"], 0.0)],
                  "collerette de geo_mars#z0", "moyeu 2 de l'Oldham O ; calée au pied de l'arbre géocentrique (sur l'axe)",
                  grooves=PT.grooves(oo, "y"), bore=0.0, layers=lay))
    t.add(PT.make(n, "bossage_geo", "plate_bush", Z["boss_geo"], "fixed", A,
                  [PT.ring_shape(TM.GEO_R + PT.FIT + 1.5, TM.GEO_R + PT.FIT)], "bossage fixe sous P1",
                  "palier de geo_mars#z0", layers=lay, bore=TM.GEO_R + PT.FIT))
    t.oldham_f, t.d_f, t.r_boss = of, d_f, r_boss
    t.oldham_tip, t.oldham_o, t.d_o, t.r_col = ot, oo, d_o, r_col
