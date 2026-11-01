"""Tour de Mars (suite) : pièces de l'étage E3 (couches uak z 187–204 et T1 z 204–219), voir tower_mars.py.

De l'arrière vers l'avant, axe A :
  1 bras_T   bras rainuré Terre, calé sur Y (Y finit là), Q_T = A ;
  2 man_T    manivelle-plateau Terre (C_T) dans la couronne fixe (3 piliers sur P3) ; goupille Terre plans 1–2 ;
  3 Gt       roue de 48 calée sur la manivelle Terre (centre C_T) ; mène B_T (16) ;
  4 bras_p   bras rainuré de Mars + couronne dentée roue_p (48), calés sur L (L finit là), Q_p = A ; mène B_E (16) ;
  5 man_p    manivelle-plateau de Mars (C_p) dans l'alésage du pont fixe (sur les piliers) ; goupille Mars plans 4–5 ;
  6 old_p    Oldham C_p → A ; 7 hub_p : moyeu de l'arbre S_p (φ_C,p) ; paliers de B_T et B_E (6–7) sur le pont ;
  8 roue_E   roue de 32 sur le tube E, menée par B_E (32) : E = 3L + constante ;
  9 roue_ST  roue de 48 sur le tube S_T, menée par B_T (16) : S_T = φ_C,T + constante ;
  T1 prise   roue de prise héliocentrique (46, m 0,5) sur le tube H, en A ; partenaire orr_mars#prise à 23 mm (inchangé).
Nid en A (de l'intérieur vers l'extérieur) : S_p, E, S_T, H ; il traverse P2 dans le trou existant (r 4,3).
"""
import numpy as np

import frame as F
import geom2d as G
import kparts as PT
import tower_mars as TM

Z = TM.Z


def build_e3(t):
    n, A, CT, CP, BT, BE = t.name, t.A, t.CT, t.CP, t.BT, t.BE
    et, ep = t.elt["e"], t.el["e"]
    hw = PT.slot_hw()
    d_t = float(np.hypot(*(CT - A)))
    d_p = float(np.hypot(*(CP - A)))
    # ---- 1–3 : UAK Terre compacte
    x0, x1 = PT.slot_extent(TM.RHO_T * (1 - et), TM.RHO_T * (1 + et))
    t.add(PT.make(n, "bras_T", "slotted_arm", Z["bras_T"], "arm_t", A,
                  [PT.slotted_arm_shape(5.5, TM.Y_R, x1, PT.ARM_HW, (x0, x1), hw)],
                  "bras rainuré de l'UAK Terre", "calé sur le tube Y (qui finit là) : tourne à LT autour de Q_T = A",
                  slots=[PT.slot_record(x0, x1, hw)], bore=TM.Y_R))
    t.add(PT.pin_part(n, "goupille_T", (Z["bras_T"][0], Z["man_T"][1]), "pin_t", CT, "goupille de l'UAK Terre",
                      "chassée dans la manivelle Terre, glisse dans la rainure du bras Terre (plans 1–2 seulement)"))
    r_free_t = TM.L_R + d_t + 0.5 + TM.GAP
    Rd = TM.RHO_T + 4.0                      # jante sous les lèvres (bras Terre r 21,1 ; pignon B_T r 20,5)
    t.add(PT.make(n, "manivelle_T", "crank", Z["man_T"], "crank_t", CT,
                  [PT.disc_shape(Rd, [(0.0, 0.0, r_free_t), (TM.RHO_T, 0.0, PT.PIN_R)])],
                  "manivelle-plateau de l'UAK Terre", "pivot C_T, palier annulaire dans la couronne fixe",
                  pin_at=[TM.RHO_T, 0.0], bore=r_free_t))
    R_out = 27.0
    t.add(PT.make(n, "couronne_T", "plate_bush", Z["cour_T"], "fixed", CT, [PT.ring_shape(R_out, Rd + PT.FIT)],
                  "couronne fixe de la manivelle Terre", "palier annulaire centré en C_T ; ébat de %.2f mm par face "
                  "entre les lèvres" % TM.TG, bore=Rd + PT.FIT))
    reach_bras = TM.RHO_T * (1 + et) + PT.SLOT_MARGIN + 1e-3 + PT.ARM_HW          # bout du bras rainuré Terre
    reach_bt = float(np.hypot(*(BT - A))) + PT.gear_tip_r(TM.Z_BT, TM.M)         # pignon B_T bas (plan Gt)
    lips = {"bas": (Z["lip_T_lo"], reach_bras + 0.5 + d_t + 0.05), "haut": (Z["lip_T_hi"], reach_bt + 0.5 + d_t + 0.05)}
    for k, (zz, r_in) in lips.items():
        t.add(PT.make(n, "levre_T_" + k, "plate_bush", zz, "fixed", CT, [PT.ring_shape(R_out, r_in)],
                      "lèvre %s de la couronne Terre" % ("inférieure" if k == "bas" else "supérieure"),
                      "butée axiale de la manivelle-plateau (recouvre sa jante de %.2f mm)" % (Rd - r_in), bore=r_in))
    r_pil = 25.5
    pil = [G.shape(G.circle(1.0, xy)) for xy in PT.tri(r_pil)]
    t.add(PT.make(n, "piliers", "plate_bush", (187.0, Z["man_p"][0]), "fixed", A, pil, "trois piliers (sur P3)",
                  "portent la couronne Terre (plan 2) et le pont (plan 5)"))
    t.add(PT.gear_part(n, "Gt", (Z["man_T"][1], Z["Gt"][1]), "crank_t", CT, TM.Z_GT, TM.M, r_free_t,
                       "roue Gt (manivelle Terre)", "48 dents vissées sur la manivelle Terre (centre C_T) : φ_C,T",
                       mesh_with=["%s#BT_bas" % n], layers=["E3.uak"]))
    t.add(PT.tube_part(n, "BT_arbre", (Z["Gt"][0], Z["roue_ST"][1]), "bt", BT, TM.AXB_R, 0.0, "arbre fixe B_T",
                       "train réverté Terre : équidistant de C_T et de A (16 mm), tourne dans le pont et les paliers",
                       kind="arbor"))
    t.add(PT.gear_part(n, "BT_bas", Z["Gt"], "bt", BT, TM.Z_BT, TM.M, TM.AXB_R, "pignon B_T bas (16)",
                       "mené par Gt", mesh_with=["%s#Gt" % n], layers=["E3.uak"]))
    t.add(PT.gear_part(n, "BT_haut", Z["roue_ST"], "bt", BT, TM.Z_BT, TM.M, TM.AXB_R, "pignon B_T haut (16)",
                       "mène la roue de S_T (48) : (48/16)(16/48) = 1, deux engrènements", mesh_with=["%s#roue_ST" % n],
                       layers=["E3.uak"]))
    t.add(PT.gear_part(n, "roue_ST", Z["roue_ST"], "st", A, TM.Z_GT, TM.M, TM.ST_R[1], "roue de S_T (48)",
                       "sur le tube S_T en A : angle absolu φ_C,T (au calage près)", mesh_with=["%s#BT_haut" % n],
                       layers=["E3.uak"]))
    # ---- 4–7 : UAK Mars
    t.add(PT.tube_part(n, "arbre_L", (187.0, Z["bras_p"][1]), "arm_p", A, TM.L_R, 0.0, "bout de l'arbre L",
                       "arbre L (dans le tube Y) prolongé jusqu'au bras denté de Mars", kind="arbor"))
    x0, x1 = PT.slot_extent(TM.RHO_P * (1 - ep), TM.RHO_P * (1 + ep))
    root = TM.M * (TM.Z_A / 2.0 - 1.25)
    r_ring = root - PT.WALL - TM.GAP                         # alésage de la couronne dentée
    l_arm = root - 0.5 - PT.ARM_HW                           # bout du bras sous le pied (pas dans les dents)
    assert x1 <= l_arm and l_arm + PT.ARM_HW > r_ring + 0.3  # rainure dans le bras ; bras soudé à la couronne
    t.add(PT.make(n, "bras_p", "slotted_arm", Z["bras_p"], "arm_p", A,
                  [PT.slotted_arm_shape(3.5, TM.L_R, l_arm, PT.ARM_HW, (x0, x1), hw)], "bras rainuré de l'UAK Mars",
                  "calé sur L : tourne à L autour de Q_p = A ; soudé à la couronne dentée",
                  slots=[PT.slot_record(x0, x1, hw)], bore=TM.L_R))
    t.add(PT.gear_part(n, "roue_p", Z["bras_p"], "arm_p", A, TM.Z_A, TM.M, r_ring, "couronne dentée du bras de Mars",
                       "48 dents, tourne avec L ; mène B_E (couple 3:1 de l'épicyclet)", mesh_with=["%s#BE_bas" % n],
                       layers=["E3.uak"]))
    t.add(PT.pin_part(n, "goupille_p", (Z["bras_p"][0], Z["man_p"][1]), "pin_p", CP, "goupille de l'UAK Mars",
                      "chassée dans la manivelle de Mars, glisse dans la rainure du bras denté"))
    Rp = TM.RHO_P + 2.0
    op = PT.oldham_sizes(d_p, 0.5, 0.5, 0.5)
    t.add(PT.make(n, "manivelle_p", "crank", Z["man_p"], "crank_p", CP,
                  [PT.disc_shape(Rp, [(TM.RHO_P, 0.0, PT.PIN_R)])], "manivelle-plateau de l'UAK Mars",
                  "pivot C_p, palier annulaire dans le pont fixe ; moyeu 1 de l'Oldham C_p → A",
                  pin_at=[TM.RHO_P, 0.0], grooves=PT.grooves(op, "x"), bore=0.0))
    pont_holes = [G.circle(Rp + PT.FIT, tuple(CP - A), solid=False),
                  G.circle(TM.AXB_R + PT.FIT, tuple(BT - A), solid=False),
                  G.circle(TM.AXB_R + PT.FIT, tuple(BE - A), solid=False)]
    t.add(PT.make(n, "pont", "plate_bush", Z["pont"], "fixed", A, [G.shape(G.circle(R_out), pont_holes)],
                  "pont fixe (sur les piliers)", "palier annulaire de la manivelle de Mars (C_p), paliers de B_T et B_E ; "
                  "sa face haute porte le collet de la manivelle", bore=Rp + PT.FIT))
    # butées de la manivelle de Mars : collet (même corps) posé sur le pont, lèvre sur une entretoise vissée au pont
    r_col_in = TM.RHO_P + PT.PIN_R + 0.6                     # hors de la tête de la goupille
    t.add(PT.make(n, "collet_p", "bush", Z["collet_p"], "crank_p", CP, [PT.ring_shape(Rp + 1.0, r_col_in)],
                  "collet de la manivelle de Mars", "tourné sur la manivelle : repose sur le pont (butée basse)",
                  bore=r_col_in))
    r_ent = Rp + 1.0 + 0.5 + 0.02
    t.add(PT.make(n, "entretoise_p", "plate_bush", Z["entretoise_p"], "fixed", CP, [PT.ring_shape(Rp + 2.5, r_ent)],
                  "entretoise de la lèvre (Mars)", "vissée sur le pont, autour du collet", bore=r_ent))
    t.add(PT.make(n, "levre_p", "plate_bush", Z["lip_p"], "fixed", CP, [PT.ring_shape(Rp + 2.5, Rp + 0.3)],
                  "lèvre de la manivelle de Mars", "butée haute du collet (recouvre de 0,7 mm)", bore=Rp + 0.3))
    pal = [G.shape(G.circle(2.0, tuple(c - A)), [G.circle(TM.AXB_R + PT.FIT, tuple(c - A), solid=False)])
           for c in (BT, BE)]
    t.add(PT.make(n, "paliers", "plate_bush", Z["paliers"], "fixed", A, pal, "paliers hauts de B_T et B_E",
                  "bossages vissés sur le pont"))
    t.add(PT.make(n, "oldham_p", "oldham_disc", Z["old_p"], "old_p", CP, [PT.oldham_mid_shape(op)],
                  "disque d'Oldham (Mars)", "C_p → A, 1:1 exact", lugs=PT.lugs(op)))
    t.add(PT.make(n, "moyeu_p", "bush", Z["hub_p"], "sp", A, [PT.ring_shape(op["hub_r_min"], 0.0)],
                  "moyeu de l'arbre S_p (Oldham)", "moyeu 2 de l'Oldham de Mars ; l'arbre S_p y est chassé (trou borgne)",
                  grooves=PT.grooves(op, "y"), bore=0.0))
    lay4 = ["E3.uak", "E3.T1", "P2", "E2.mod"]
    t.add(PT.tube_part(n, "arbre_p", (Z["old_p"][1] + 0.3, Z["b1"][1]), "sp", A, TM.SP_R, 0.0, "arbre S_p (φ_C,p)",
                       "du moyeu de l'Oldham de Mars au bras 1 ; le plus intérieur du nid", layers=lay4, kind="arbor"))
    # ---- 3:1 (arbre mars_epicyclet) et sorties du nid
    t.add(PT.tube_part(n, "BE_arbre", (Z["bras_p"][0], Z["roue_E"][1]), "be", BE, TM.AXB_R, 0.0, "arbre fixe B_E",
                       "couple 3:1 de l'épicyclet (48 → 16 | 32 → 32), tourne dans le pont et les paliers",
                       kind="arbor"))
    t.add(PT.gear_part(n, "BE_bas", Z["bras_p"], "be", BE, TM.Z_B, TM.M, TM.AXB_R, "pignon B_E bas (16)",
                       "mené par la couronne du bras de Mars (48)", mesh_with=["%s#roue_p" % n], layers=["E3.uak"]))
    t.add(PT.gear_part(n, "BE_haut", Z["roue_E"], "be", BE, TM.Z_C, TM.M, TM.AXB_R, "roue B_E haute (32)",
                       "mène la roue du tube E (32)", mesh_with=["%s#roue_E" % n], layers=["E3.uak"]))
    t.add(PT.gear_part(n, "roue_E", Z["roue_E"], "e", A, TM.Z_D, TM.M, TM.E_R[1], "roue du tube E (32)",
                       "angle absolu 3L + constante ; le calage de la bague excentrique donne 3L − 2ϖ",
                       mesh_with=["%s#BE_haut" % n], layers=["E3.uak"]))
    t.add(PT.tube_part(n, "tube_E", (Z["roue_E"][0], Z["V"][1]), "e", A, TM.E_R[1], TM.E_R[0], "tube E (3L − 2ϖ)",
                       "porte V0 (chaîne de l'épicyclet) ; tourne sur S_p", layers=lay4))
    t.add(PT.tube_part(n, "tube_T", (Z["roue_ST"][0], Z["W"][1]), "st", A, TM.ST_R[1], TM.ST_R[0], "tube S_T (φ_C,T)",
                       "porte W0 ; tourne sur E", layers=lay4))
    t.add(PT.gear_part(n, "prise", Z["prise"], "h", A, 46, 0.5, TM.H_R[1], "roue de prise héliocentrique",
                       "46 dents m 0,5 sur le tube H en A, mène orr_mars#prise à 23 mm (position d'architecture)",
                       mesh_with=["orr_%s#prise" % n], layers=["E3.T1"]))
    t.add(PT.tube_part(n, "tube_H", (Z["prise"][0], Z["hub_H"][1]), "h", A, TM.H_R[1], TM.H_R[0],
                       "tube H (longitude héliocentrique)", "du suiveur F (Oldham F → A) à la roue de prise",
                       layers=["E3.T1", "P2", "E2.mod"]))
    import arch as AR
    hole = AR.plate_hole_around("platine_P2", A)
    r_ph = TM.H_R[1] + PT.FIT + PT.WALL + TM.GAP
    if hole is not None:
        r_ph = max(r_ph, hole["r"] + float(np.hypot(*(A - np.asarray(hole["c"], float)))) + 2.0)
    t.add(PT.make(n, "palier_H", "plate_bush", Z["pal_h"], "fixed", A, [PT.ring_shape(r_ph, TM.H_R[1] + PT.FIT)],
                  "palier du tube H pendu sous P2", "second palier fixe du nid (avec le bossage F) : portée %.1f mm"
                  % (Z["boss_F"][1] - Z["pal_h"][0]), layers=["E3.T1"], bore=TM.H_R[1] + PT.FIT))
    t.d_t, t.d_p, t.Rd, t.Rp, t.oldham_p, t.r_free_t = d_t, d_p, Rd, Rp, op, r_free_t
