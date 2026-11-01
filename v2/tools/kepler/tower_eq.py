"""Tour à équant bissecté générique : Vénus, Jupiter, Saturne, Uranus, Neptune (contrat § 1).

Topologie (justifiée dans study/kepler.md § 2) — de l'arrière vers l'avant, axe A de la tour :
E3 uak (z 187–204) — les deux UAK ont leur point équant Q sur l'axe (bras menés directement par Y et L) :
  a  bras rainuré Terre (sur le tube Y, qui finit là) ;
  b  bras rainuré planète (sur l'arbre L, qui finit là) ;
  c  manivelle planète, pivot P1 = C_p = A + e_p ρ_p u(ϖ_p), calée sur l'arbre S_p qui monte jusqu'au bras 1 ;
  d  manivelle-plateau Terre, pivot C_T = A + e_T ρ_T u(ϖ_T), dans une couronne fixe (3 piliers sur P3) ; sa goupille
     (ρ_T > ρ_p) traverse les plans b et c hors de portée des pièces de la planète ;
  Oldham C_T → P1 (disque intermédiaire, moyeu du tube S_T coaxial à S_p).
E3 T1 : roue de prise héliocentrique (46 dents) sur le tube H, coaxial en P1 ; partenaire à 23 mm de P1.
E2 mod (z 221–249), module vectoriel (§ 2.3 de mechanisms.md), pivot P1 :
  bossage fixe sur P2 (palier de H, centre extérieur F) ; suiveur F (héliocentrique) sur le bossage ;
  Oldham F → P1 (moyeu = collerette de H) ; chaîne W0 (sur S_T) – fou – W2 ; bras 1 (sur S_p, longueur
  A1 = m(z0 + z_fou) = s·a_p) ; bras 2 (sur l'arbre de W2, A2 = s·a_T, à φ_C,T + 180°) et goupille G ;
  suiveur O (géocentrique), pivot O = P1 + s(C_T − C_p), sur un bossage fixe pendu sous P1 ; Oldham O → A :
  collerette au pied de geo_<p>#z0, qui reste sur l'axe (aucun trou de platine ni renvoi à déplacer). F = P1 − s·C_p.
Vénus (planète intérieure) garde le même ordre des vecteurs (bras 1 = planète, bras 2 = Terre→Soleil) : la somme
est la même et la topologie des arbres reste possible (voir kepler.md).
"""
import math

import numpy as np

import arch as AR
import frame as F
import geom2d as G
import laws as LW
import kparts as PT
from tower import Tower

RHO_T, RHO_P, M_CHAIN, Z0_END = 19.0, 12.0, 0.5, 20
ARB_R, ST_R, H_R, W2_ARB_R = 1.25, 2.1, 2.95, 0.75  # arbre S_p, tube S_T, tube H, arbre de W2 (rayons extérieurs)
G_PIN_R, GEO_R = 0.75, 2.0                          # goupille G (Ø 1,5) ; arbre geo_<p>#z0 (architecture)
GAP = 0.05                                          # surplus de jeu au-dessus des 0,5 mm exigés
SEAT_LAND = 1.5                                     # portée du bossage F sur la matière de P2, au-delà du trou
SEAT_LAND_H = 2.0                                   # portée du palier H pendu sous P2, au-delà du trou
LIP_IN, LIP_T = RHO_T + PT.PIN_R + 0.55, 1.0        # lèvres de la couronne Terre : rayon intérieur (goupille à 0,55),
                                                    # épaisseur
COL_R, COL_GAP = 1.0, 0.55                          # colonne du pont de W2 (Ø 2), jeu à la denture de W2
Z = {"a": (187.3, 189.3), "b": (189.6, 191.6), "c": (191.9, 193.9), "d": (194.2, 196.2),
     "prise": (204.0, 207.0), "boss": (221.0, 223.2), "f": (221.3, 223.8), "chain": (231.2, 233.2),
     "b1": (233.5, 235.5), "b2": (235.8, 238.8), "o": (246.2, 248.7), "boss_o": (246.8, 249.0)}


oldham_z = PT.oldham_z      # (corps du disque, moyeu 2) au-dessus d'un moyeu de face haute h1 ; jeu 0,3 + tenons 1,0


Z["old_t"], Z["hub_t"] = oldham_z(Z["d"][1])
# couronne Terre entre deux lèvres (butées de la manivelle-plateau, jeu PT.THRUST_GAP par face) ; piliers sous la lèvre
Z["cour_t"] = (Z["d"][0] - PT.THRUST_GAP, Z["d"][1] + PT.THRUST_GAP)
Z["lip_lo"] = (Z["cour_t"][0] - LIP_T, Z["cour_t"][0])
Z["lip_hi"] = (Z["cour_t"][1], Z["cour_t"][1] + LIP_T)
Z["pal_h"] = (Z["prise"][1] + 0.3, 219.0)          # palier H pendu sous P2 (z 219–221)
Z["pont_w2"] = (Z["f"][1] + 0.3, Z["f"][1] + 2.3)   # pont de W2 (sous la chaîne), porté par le bras 1
Z["old_f"], Z["hub_h"] = oldham_z(Z["f"][1])
# Oldham O → A sous le suiveur O (moyeu du dessus = suiveur, face basse o0) : symétrique de oldham_z
Z["old_o"], Z["fl_o"] = PT.oldham_z_down(Z["o"][0])


def module_teeth(p):
    """(z0, z_fou, A1) : chaîne 1:1 à un fou, A1 = m(z0 + z_fou) ≤ s_réf·a_p (modules_results.json)."""
    ref = F._load(F.MODULES_JSON)["modules"][p]
    total = int(math.floor(ref["scale_mm_per_AU"] * F.ELEMENTS[p]["a"] / M_CHAIN + 1e-9))
    return Z0_END, total - Z0_END, M_CHAIN * total


class EquantTower(Tower):
    kind = "equant"

    def __init__(self, p):
        super().__init__(p)
        self.el, self.elt = F.ELEMENTS[p], F.ELEMENTS["earth"]
        A = np.array(self.axis, float)
        _, P1, _ = LW.uak_points(A, RHO_P, self.el["e"], self.el["varpi"])
        _, CT, _ = LW.uak_points(A, RHO_T, self.elt["e"], self.elt["varpi"])
        z0, zi, A1 = module_teeth(p)
        s = A1 / self.el["a"]
        A2 = s * self.elt["a"]
        O, Fp = LW.module_points(P1, s, self.el, self.elt)
        self.A, self.P1, self.CT, self.O, self.F = A, P1, CT, O, Fp
        self.dims = {"ARB_R": ARB_R, "ST_R": ST_R, "H_R": H_R, "W2_ARB_R": W2_ARB_R, "G_PIN_R": G_PIN_R, "GEO_R": GEO_R}
        self.s, self.A1, self.A2, self.teeth = s, A1, A2, (z0, zi, z0)
        from tower_eq_meta import w2_phase
        self.w2_phase = w2_phase(z0, zi, z0)          # calage W2/bras 2 fixé à la construction
        self._uak()
        self._module()
        self._contacts()
        self._meta()

    # ---------------------------------------------------------------- E3 : les deux UAK, Oldham, prise
    def _uak(self):
        n, A, P1, CT = self.name, self.A, self.P1, self.CT
        ep, et = self.el["e"], self.elt["e"]
        hw = PT.slot_hw()
        x0, x1 = PT.slot_extent(RHO_T * (1 - et), RHO_T * (1 + et))
        self.add(PT.make(n, "bras_T", "slotted_arm", Z["a"], "arm_t", A,
                         [PT.slotted_arm_shape(5.5, 4.0, x1, PT.ARM_HW, (x0, x1), hw)],
                         "bras rainuré de l'UAK Terre", "calé sur le tube Y : tourne à LT autour de Q_T = A",
                         slots=[PT.slot_record(x0, x1, hw)], bore=4.0))
        x0, x1 = PT.slot_extent(RHO_P * (1 - ep), RHO_P * (1 + ep))
        self.add(PT.make(n, "bras_p", "slotted_arm", Z["b"], "arm_p", A,
                         [PT.slotted_arm_shape(3.5, 2.0, x1, PT.ARM_HW, (x0, x1), hw)],
                         "bras rainuré de l'UAK planète", "calé sur l'arbre L : tourne à L autour de Q_p = A",
                         slots=[PT.slot_record(x0, x1, hw)], bore=2.0))
        self.add(PT.tube_part(n, "arbre_L", (187.0, Z["b"][1]), "arm_p", A, 2.0, 0.0, "bout de l'arbre L",
                              "arbre L (dans le tube Y) prolongé jusqu'au bras de la planète", kind="arbor"))
        self.add(PT.make(n, "manivelle_p", "crank", Z["c"], "crank_p", P1,
                         [PT.crank_shape(3.0, ARB_R, RHO_P, PT.ARM_HW, PT.PIN_R)],
                         "manivelle de l'UAK planète", "pivot P1 = C_p ; sortie φ_C,p sur l'arbre S_p",
                         pin_at=[RHO_P, 0.0], bore=ARB_R))
        self.add(PT.pin_part(n, "goupille_p", (Z["b"][0], Z["c"][1]), "pin_p", P1, "goupille de l'UAK planète",
                             "chassée dans la manivelle, glisse dans la rainure du bras planète"))
        d_t = float(np.hypot(*(P1 - CT)))
        r_free = ARB_R + d_t + 0.5 + GAP
        ot = PT.oldham_sizes(d_t, r_free, r_free, PT.FIT + ARB_R)
        Rd = RHO_T + 2.5
        self.add(PT.make(n, "manivelle_T", "crank", Z["d"], "crank_t", CT,
                         [PT.disc_shape(Rd, [(0.0, 0.0, r_free), (RHO_T, 0.0, PT.PIN_R)])],
                         "manivelle-plateau de l'UAK Terre", "pivot C_T, couronne fixe ; moyeu 1 de l'Oldham",
                         pin_at=[RHO_T, 0.0], grooves=PT.grooves(ot, "x"), bore=r_free))
        self.add(PT.pin_part(n, "goupille_T", (Z["a"][0], Z["d"][1]), "pin_t", CT, "goupille de l'UAK Terre",
                             "traverse les plans b et c (hors de portée), glisse dans la rainure du bras Terre"))
        self.add(PT.make(n, "couronne_T", "plate_bush", Z["cour_t"], "fixed", CT, [PT.ring_shape(25.5, Rd + PT.FIT)],
                         "couronne fixe de la manivelle Terre", "palier annulaire centré en C_T ; plus épaisse que la "
                         "manivelle de 2 × %.2f mm (ébat entre les lèvres)" % PT.THRUST_GAP, bore=Rd + PT.FIT))
        for k, lab in (("lo", "inférieure"), ("hi", "supérieure")):
            self.add(PT.make(n, "levre_T_" + ("bas" if k == "lo" else "haut"), "plate_bush", Z["lip_" + k], "fixed",
                             CT, [PT.ring_shape(25.5, LIP_IN)], "lèvre %s de la couronne Terre" % lab,
                             "butée axiale de la manivelle-plateau (recouvre sa jante de %.2f mm)" % (Rd - LIP_IN),
                             bore=LIP_IN))
        pil = [G.shape(G.circle(1.0, xy)) for xy in PT.tri(23.5)]
        self.add(PT.make(n, "piliers", "plate_bush", (187.0, Z["lip_lo"][0]), "fixed", CT, pil,
                         "trois piliers (sur P3)", "portent la lèvre inférieure et la couronne de la manivelle Terre"))
        self.add(PT.make(n, "oldham_T", "oldham_disc", Z["old_t"], "old_t", P1, [PT.oldham_mid_shape(ot)],
                         "disque d'Oldham (Terre)", "C_T → P1, 1:1 exact", lugs=PT.lugs(ot)))
        self.add(PT.make(n, "moyeu_T", "bush", Z["hub_t"], "st", P1, [PT.ring_shape(ot["hub_r_min"], ARB_R + PT.FIT)],
                         "moyeu du tube S_T (Oldham)", "moyeu 2 de l'Oldham Terre", grooves=PT.grooves(ot, "y"),
                         bore=ARB_R + PT.FIT))
        self.add(PT.tube_part(n, "tube_T", (Z["old_t"][1] + 0.3, Z["chain"][1]), "st", P1, ST_R, ARB_R + PT.FIT,
                              "tube S_T (φ_C,T)", "porte W0 ; tourne sur S_p",
                              layers=["E3.uak", "E3.T1", "P2", "E2.mod"]))
        self.add(PT.tube_part(n, "arbre_p", (Z["c"][0], Z["b1"][1]), "crank_p", P1, ARB_R, 0.0, "arbre S_p (φ_C,p)",
                              "de la manivelle planète au bras 1", layers=["E3.uak", "E3.T1", "P2", "E2.mod"],
                              kind="arbor"))
        self.add(PT.gear_part(n, "prise", Z["prise"], "h", P1, 46, 0.5, H_R, "roue de prise héliocentrique",
                              "46 dents m 0,5 sur le tube H (P1), mène orr_%s#prise à 23 mm" % n,
                              mesh_with=["orr_%s#prise" % n], layers=["E3.T1"]))
        self.add(PT.tube_part(n, "tube_H", (Z["prise"][0], Z["hub_h"][1]), "h", P1, H_R, ST_R + PT.FIT,
                              "tube H (longitude héliocentrique)", "du suiveur F (par l'Oldham) à la roue de prise",
                              layers=["E3.T1", "P2", "E2.mod"]))
        hole = AR.plate_hole_around("platine_P2", P1)
        r_ph = H_R + PT.FIT + PT.WALL + GAP
        if hole is not None:
            r_ph = max(r_ph, hole["r"] + float(np.hypot(*(P1 - np.asarray(hole["c"], float)))) + SEAT_LAND_H)
        self.add(PT.make(n, "palier_H", "plate_bush", Z["pal_h"], "fixed", P1, [PT.ring_shape(r_ph, H_R + PT.FIT)],
                         "palier du tube H pendu sous P2", "second palier fixe du nid (avec le bossage F) : portée "
                         "%.1f mm" % (Z["boss"][1] - Z["pal_h"][0]), layers=["E3.T1"], bore=H_R + PT.FIT))
        self.r_ph = r_ph
        self.oldham_t, self.d_t, self.Rd = ot, d_t, Rd

    # ---------------------------------------------------------------- E2 : module vectoriel
    def _module(self):
        n, P1, Fp, O = self.name, self.P1, self.F, self.O
        z0, zi, _ = self.teeth
        s, A1, A2 = self.s, self.A1, self.A2
        d_f = float(np.hypot(*(Fp - P1)))
        r_boss = H_R + PT.FIT + d_f + PT.WALL + GAP
        hole = AR.plate_hole_around("platine_P2", Fp)          # trou de P2 sous le bossage (axe de la tour)
        if hole is not None:                                   # assise : le bossage déborde du trou de SEAT_LAND
            r_boss = max(r_boss, hole["r"] + float(np.hypot(*(Fp - np.asarray(hole["c"], float)))) + SEAT_LAND)
        of = PT.oldham_sizes(d_f, H_R + d_f + 0.5 + GAP, r_boss + PT.FIT, ST_R + PT.FIT)
        self.add(PT.make(n, "bossage_F", "plate_bush", Z["boss"], "fixed", Fp,
                         [PT.ring_shape(r_boss, H_R + PT.FIT, tuple(P1 - Fp))],
                         "bossage excentrique fixe (sur P2)", "palier de H (centre P1) ; porte le suiveur F (centre F)",
                         layers=["E2.mod"], bore=H_R + PT.FIT))
        rp = self._planet_r_range()
        fhw = PT.slot_hw(W2_ARB_R)
        x0, x1 = PT.slot_extent(s * rp[0], s * rp[1], W2_ARB_R)
        Rh = of["hub_r_min"]
        self.add(PT.make(n, "suiveur_F", "follower", Z["f"], "fol_f", Fp,
                         [PT.slotted_arm_shape(Rh, r_boss + PT.FIT, x1, 1.6, (x0, x1), fhw)],
                         "suiveur F (héliocentrique)", "pivot F = P1 − s·C_p ; lit l'arbre de W2 (bout du bras 1)",
                         slots=[PT.slot_record(x0, x1, fhw)], grooves=PT.grooves(of, "x"), bore=r_boss + PT.FIT,
                         layers=["E2.mod"]))
        self.add(PT.make(n, "oldham_F", "oldham_disc", Z["old_f"], "old_f", P1, [PT.oldham_mid_shape(of)],
                         "disque d'Oldham (héliocentrique)", "F → P1, 1:1 exact", lugs=PT.lugs(of), layers=["E2.mod"]))
        self.add(PT.make(n, "moyeu_H", "bush", Z["hub_h"], "h", P1, [PT.ring_shape(of["hub_r_min"], ST_R + PT.FIT)],
                         "collerette du tube H", "moyeu 2 de l'Oldham F", grooves=PT.grooves(of, "y"),
                         bore=ST_R + PT.FIT, layers=["E2.mod"]))
        self.add(PT.gear_part(n, "W0", Z["chain"], "st", P1, z0, M_CHAIN, ST_R, "roue W0 (au pivot du bras 1)",
                              "calée sur S_T : angle absolu φ_C,T", mesh_with=["%s#fou" % n]))
        ci = M_CHAIN * (z0 + zi) / 2.0
        self.add(PT.gear_part(n, "fou", Z["chain"], "idler", P1 + [ci, 0.0], zi, M_CHAIN, W2_ARB_R + PT.FIT,
                              "pignon fou de la chaîne 1:1", "tourne sur l'axe porté par le bras 1",
                              mesh_with=["%s#W0" % n, "%s#W2" % n]))
        self.add(PT.gear_part(n, "W2", Z["chain"], "w2", P1 + [A1, 0.0], z0, M_CHAIN, W2_ARB_R, "roue W2 (bout du bras 1)",
                              "même nombre de dents que W0 : garde l'angle absolu φ_C,T", mesh_with=["%s#fou" % n]))
        self.add(PT.make(n, "axe_fou", "arbor", (Z["chain"][0], Z["b1"][1]), "crank_p", P1,
                         [G.shape(G.circle(W2_ARB_R, (ci, 0.0)))], "axe du fou (sur le bras 1)", "goujon chassé",
                         layers=["E2.mod"]))
        w2_bore = W2_ARB_R + PT.FIT_FINE                     # paliers de précision de l'arbre de W2 (porte-à-faux)
        d_col = PT.gear_tip_r(z0, M_CHAIN) + COL_GAP + COL_R  # colonne du pont, à côté de W2, perpendiculaire au bras
        stub = PT.place(PT.crank_shape(2.2, w2_bore, d_col, 1.6, COL_R, r_tip=2.2), A1, 0.0, math.pi / 2)
        self.add(PT.make(n, "bras1", "arm", Z["b1"], "crank_p", P1,
                         [PT.crank_shape(3.0, ARB_R, A1, 2.0, w2_bore, r_tip=2.2, extra_holes=[(ci, 0.0, W2_ARB_R)]),
                          stub],
                         "bras 1 (vecteur planète)", "calé sur S_p : longueur A1 = s·a_p à φ_C,p ; ergot portant la "
                         "colonne du pont de W2", stud_at=[ci, 0.0], tip_at=[A1, 0.0], col_at=[A1, d_col], bore=ARB_R,
                         layers=["E2.mod"]))
        self.add(PT.make(n, "pont_W2", "arm", Z["pont_w2"], "crank_p", P1,
                         [PT.place(PT.crank_shape(2.2, w2_bore, d_col, 1.6, COL_R, r_tip=2.2), A1, 0.0, math.pi / 2)],
                         "pont de l'arbre de W2", "second palier de l'arbre de W2 (portée %.1f mm avec le bras 1), "
                         "sous la chaîne ; porté par la colonne, brasé avec elle et le bras 1, alésé en ligne avec le bras 1"
                         % (Z["b1"][1] - Z["pont_w2"][0]), bore=w2_bore,
                         layers=["E2.mod"]))
        self.add(PT.make(n, "colonne_W2", "arbor", (Z["pont_w2"][0], Z["b1"][1]), "crank_p", P1,
                         [G.shape(G.circle(COL_R, (A1, d_col)))], "colonne du pont de W2",
                         "brasée dans le bras 1 et dans le pont ; les deux alésages de l'arbre de W2 sont repris en "
                         "une passe après brasage (alésage en ligne)", layers=["E2.mod"]))
        self.w2_bore, self.d_col = w2_bore, d_col
        self.add(PT.tube_part(n, "arbre_W2", (Z["f"][0], Z["b2"][0] + 1.0), "w2", P1 + [A1, 0.0], W2_ARB_R, 0.0,
                              "arbre de W2", "porte W2 et le bras 2 ; son pied est la goupille du suiveur F",
                              layers=["E2.mod"], kind="arbor"))
        b2 = (PT.crank_shape(2.0, 0.0, A2, 1.6, G_PIN_R) if A2 > 2.0 + G_PIN_R
              else PT.disc_shape(A2 + G_PIN_R + PT.WALL + 0.1, [(A2, 0.0, G_PIN_R)]))
        self.add(PT.make(n, "bras2", "arm", Z["b2"], "b2", P1 + [A1, 0.0], [b2], "bras 2 (vecteur Terre → Soleil)",
                         "sur l'arbre de W2 à φ_C,T + 180° ; A2 = s·a_T", pin_at=[A2, 0.0], layers=["E2.mod"]))
        self.add(PT.pin_part(n, "goupille_G", (Z["b2"][0] + 1.3, Z["o"][1]), "g", P1 + [A1 + A2, 0.0], "goupille G",
                             "G − O = s·(planète − Terre) ; monte jusqu'au suiveur O", r=G_PIN_R, layers=["E2.mod"]))
        # suiveur O sur bossage pendu sous P1 ; Oldham O → A ; collerette au pied de geo_<p>#z0 (axe A)
        A = self.A
        d_o = float(np.hypot(*(O - A)))
        r_bo = GEO_R + PT.FIT + d_o + PT.WALL + GAP
        oo = PT.oldham_sizes(d_o, GEO_R + d_o + 0.5 + GAP, r_bo + PT.FIT, GEO_R)
        self.add(PT.make(n, "bossage_O", "plate_bush", Z["boss_o"], "fixed", A,
                         [PT.ring_shape(r_bo, GEO_R + PT.FIT, (0.0, 0.0)) if d_o < 1e-12 else
                          G.shape(G.circle(r_bo, tuple(O - A)), [G.circle(GEO_R + PT.FIT, solid=False)])],
                         "bossage excentrique fixe (sous P1)", "palier de geo_%s#z0 (centre A) ; porte le suiveur O "
                         "(centre O)" % n, layers=["E2.mod"], bore=GEO_R + PT.FIT))
        gr = self._geo_r_range()
        ghw = PT.slot_hw(G_PIN_R)
        x0, x1 = PT.slot_extent(s * gr[0], s * gr[1], G_PIN_R)
        self.add(PT.make(n, "suiveur_O", "follower", Z["o"], "fol_o", O,
                         [PT.slotted_arm_shape(oo["hub_r_min"], r_bo + PT.FIT, x1, 1.6, (x0, x1), ghw)],
                         "suiveur O (géocentrique)", "pivot O = P1 + s(C_T − C_p) ; moyeu 1 de l'Oldham O → A",
                         slots=[PT.slot_record(x0, x1, ghw)], grooves=PT.grooves(oo, "x"), bore=r_bo + PT.FIT,
                         layers=["E2.mod"]))
        self.add(PT.make(n, "oldham_O", "oldham_disc", Z["old_o"], "old_o", O, [PT.oldham_mid_shape(oo)],
                         "disque d'Oldham (géocentrique)", "O → A, 1:1 exact", lugs=PT.lugs(oo), layers=["E2.mod"]))
        self.add(PT.make(n, "collerette_geo", "bush", Z["fl_o"], "geo", A, [PT.ring_shape(oo["hub_r_min"], GEO_R)],
                         "collerette de geo_%s#z0" % n, "moyeu 2 de l'Oldham O ; calée au pied de l'arbre géocentrique",
                         grooves=PT.grooves(oo, "y"), bore=GEO_R, layers=["E2.mod"]))
        self.oldham_o, self.d_o, self.r_bo = oo, d_o, r_bo
        self.oldham_f, self.d_f, self.r_boss = of, d_f, r_boss

    def _planet_r_range(self):
        """|X_p| (u.a.) du modèle d'équant sur un tour (échantillonné finement, plus une marge relative 1e-4)."""
        L = np.linspace(0, 2 * np.pi, 20001)
        x = LW.equant_pos(LW.equant_phi_c(L, self.el["e"], self.el["varpi"]), self.el["a"], self.el["e"],
                          self.el["varpi"])
        r = np.hypot(x[:, 0], x[:, 1])
        return r.min() * (1 - 1e-4), r.max() * (1 + 1e-4)

    def _geo_r_range(self):
        """|X_p − X_T| (u.a.) sur l'espace d'état (grille 721 × 721), marge relative 1e-3."""
        L = np.linspace(0, 2 * np.pi, 721)
        xp = LW.equant_pos(LW.equant_phi_c(L, self.el["e"], self.el["varpi"]), self.el["a"], self.el["e"],
                           self.el["varpi"])
        xt = LW.equant_pos(LW.equant_phi_c(L, self.elt["e"], self.elt["varpi"]), self.elt["a"], self.elt["e"],
                           self.elt["varpi"])
        d = np.hypot(xp[:, None, 0] - xt[None, :, 0], xp[:, None, 1] - xt[None, :, 1])
        return d.min() * (1 - 1e-3), d.max() * (1 + 1e-3)

    from tower_eq_meta import contacts as _contacts, meta as _meta, bodies, outputs_mech, outputs_closed, \
        identity, transmissions  # noqa: E402


def build(p):
    if p not in ("venus", "jupiter", "saturn", "uranus", "neptune"):
        raise ValueError("tour à équant : %s" % p)
    return EquantTower(p)
