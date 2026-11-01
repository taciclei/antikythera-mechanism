"""Tour de Mercure : résolveur mécanique de l'équation de Kepler (RK) et ellipse exacte à deux bras.

Conception justifiée dans study/kepler.md § 10. Repère : A = axe de la tour ; B = axe fixe du résolveur, à 20 mm
de A ; n = (B − A)/20 ; tt = −rot90(n) (sens de la coulisse) ; D = fou de la Terre (à l'opposé de B).

E3 « uak » (z 187–204), de bas en haut (plans de 1,5 mm, jeu axial 0,3 mm) :
  a   bras rainuré Terre sur le tube Y (Q_T = A ; Y finit là)
  b   manivelle-plateau Terre (C_T, couronne fixe sur 3 piliers) ; goupille ρ_T = 9 dans la rainure (a)
  b'  roue Terre 48 dents (même corps) → fou Terre 24 dents (D, axe fixe) → roue S_T 48 dents en A (plan c5)
  c   roue L 40 dents en A (bout de l'arbre L, M = L − ϖ) ↔ planétaire s1 40 dents en B
  c1  satellites p1–p2 (14 dents, par paire) ; renvoi_E 30 dents (membre s2, en B) → fou_P 40 → roue_PE 30 en A
  c2  planétaire s2 40 dents (B) ↔ p2
  c3  pignon 48 dents du porte-satellites (B, oscille de ±(e/2) rad) ↔ crémaillère de la coulisse
  c4  roue-manivelle 40 dents (membre s2, B) ↔ roue_SE 40 dents en A ; maneton à R_y = e·ρ_p/2 du centre B
  c5  roue S_T (A) ; plaque de la coulisse écossaise (fente transversale où glisse le maneton) guidée par 2 goujons
      fixes dans son plan (§ 6.7 : guidage au plan du contact du maneton)
Lois : porte-satellites c = (s1 + s2)/2 (satellites par paires, planétaires égaux) ; s1 = −M ; c = x/ρ_p
(crémaillère) ; x = R_y cos(…) = (e/2)·ρ_p·sin E (coulisse) ⇒ s2 = −(M + e sin E) = −E : la boucle impose
M = E − e sin E. Sorties en A : roue_PE (+E, par un fou) et roue_SE (−E, engrènement direct).
E3 T1 : roue de prise 46 dents sur le tube H. E2 : module (tower_mercury_mod.py).
"""
import math

import numpy as np

import frame as F
import geom2d as G
import kparts as PT
from tower import Tower

M5, M4 = 0.5, 0.4
RHO_T, RD_T, COUR_T, PIL_T = 9.0, 14.5, 16.1, 14.6   # plateau Terre élargi (jante sous la lèvre haute, au-delà de roue_T)
TG, LIP_T = PT.THRUST_GAP, 1.0                       # butées axiales : jeu par face, épaisseur des lèvres
LIP_GAP_DEG = 25.0                                   # demi-secteur sans lèvre haute, autour du fou Terre (D)
Z_G, Z_IT = 48, 24                    # roue Terre / roue S_T ; fou Terre
N, Z_P, Z_Y, Z_IP, Z_PIN = 40, 14, 30, 40, 48
AB = M5 * N                           # 20 mm (engrènements directs A ↔ B, 40:40)
ARB_B, STUD = 1.0, 0.75               # axe fixe en B ; goujons des satellites / fous
SLV = 1.9                             # manchon du membre s2 (rayon extérieur)
R_PE, R_SE, R_ST, R_H = 1.0, 1.85, 2.70, 3.55   # nid coaxial en A (rayons extérieurs)
GAP = 0.05
Z = {"a": (187.3, 188.8), "b": (189.1, 190.6), "bp": (190.6, 192.1), "c": (192.4, 193.9), "c1": (194.2, 195.7),
     "c2": (196.0, 197.5), "c3": (197.8, 199.3), "c4": (199.6, 201.1), "c5": (201.4, 202.9),
     "prise": (204.3, 207.3)}
Z["cour_t"] = (Z["b"][0] - TG, Z["b"][1] + TG)
Z["lip_lo"] = (Z["cour_t"][0] - LIP_T, Z["cour_t"][0])
Z["lip_hi"] = (Z["cour_t"][1], Z["cour_t"][1] + LIP_T)
Z["pal_h"] = (Z["prise"][1] + 0.3, 219.0)
Z["flasque"] = (Z["c"][0] - PT.AX_GAP - 1.0, Z["c"][0] - PT.AX_GAP)   # flasque du porte-satellites (191,1–192,1)
# coulisse (repère local : x = tt, y = n, origine B) : crémaillère (c3), montant, plaque (c5) ; les deux goujons de guidage
# (plantés dans P3) montent jusqu'à la plaque : le guidage est dans le plan du maneton, et les goujons, écartés de 29,3 mm
# selon la glissière, sont de part et d'autre du pignon et de ses satellites, hors de portée des roues en B et du fou P.
# Chaque goujon est épaulé : collet fixe sous la plaque, tête vissée au-dessus, jeu TG par face (butées axiales) : la
# plaque ne peut basculer, ni autour de la normale à la glissière (les deux goujons, écartés selon d, la tiennent), ni
# autour de la glissière (2026-10-07 ; avant, rien ne retenait le premier basculement : la crémaillère, 3,6 mm sous la
# plaque, pouvait reculer sans que le C2 le voie). Le goujon 1 est à 15,6 mm de B : son collet (plan c4) passe hors de
# la roue-manivelle. La plaque déborde de chaque collet de sa course (polygone, r ≤ 42 autour de A).
RACK = {"pitch_y": 12.0, "y0": 11.5, "y1": 16.0, "x": 6.7, "riser_y": (15.6, 17.0), "riser_x": 2.5,
        "studs": ((-14.8, 5.0), (14.5, 11.0)), "plate_y": (-3.2, 17.0)}
STUD_T = 1.0                          # épaisseur des collets et des têtes des goujons de guidage


def unit(v):
    v = np.asarray(v, float)
    return v / np.hypot(*v)


def rot90(v):
    return np.array([-v[1], v[0]], float)


def ang(v):
    return math.atan2(v[1], v[0])


class MercuryTower(Tower):
    kind = "kepler_rk"

    def __init__(self, p="mercury"):
        super().__init__(p)
        self.el, self.elt = F.ELEMENTS[p], F.ELEMENTS["earth"]
        e, a = self.el["e"], self.el["a"]
        self.e = e
        A = np.array(self.axis, float)
        self.A = A
        # Terre : Q_T = A, C_T = A + e_T ρ_T u(ϖ_T) ; fou Terre D sur la médiatrice de A C_T, à m(48+24)/2 = 18 mm
        CT = A + self.elt["e"] * RHO_T * F.u(self.elt["varpi"])
        dT = float(np.hypot(*(CT - A)))
        w = rot90(unit(CT - A))
        rD = M5 * (Z_G + Z_IT) / 2.0
        D = (A + CT) / 2.0 - math.sqrt(rD ** 2 - (dT / 2) ** 2) * w
        n = unit(A - D)
        B = A + AB * n
        t = rot90(n)
        tt = -t
        rI = M5 * (Z_Y + Z_IP) / 2.0
        I = (A + B) / 2.0 + math.sqrt(rI ** 2 - (AB / 2) ** 2) * t
        self.CT, self.dT, self.D, self.B, self.n, self.t, self.tt, self.I = CT, dT, D, B, n, t, tt, I
        # résolveur : satellites autour de +tt, pignon ρ_p, coulisse R_y = e ρ_p / 2
        self.d_sat = M5 * (N + Z_P) / 2.0
        half = math.asin(M5 * Z_P / 2.0 / self.d_sat)
        self.alpha1, self.alpha2 = ang(tt) - half, ang(tt) + half
        self.alpha12 = ang(np.array([math.cos(self.alpha2), math.sin(self.alpha2)])
                           - np.array([math.cos(self.alpha1), math.sin(self.alpha1)]))
        self.rho_p = M5 * Z_PIN / 2.0
        self.R_y = e * self.rho_p / 2.0
        self.th_s = ang(tt)                        # angle de la coulisse (axe local x = tt, y = n)
        # module : chaîne m 0,4 (28 – 10 – 28), A1 = m(z0 + z_fou) = s(a + b)/2
        self.z0, self.zi = 28, 10
        self.A1 = M4 * (self.z0 + self.zi)
        b = a * math.sqrt(1 - e * e)
        self.b_ax = b
        self.s = self.A1 / (0.5 * (a + b))
        self.eps = self.s * 0.5 * (a - b)          # petit bras (excentrique) (a − b)/2
        self.A2 = self.s * self.elt["a"]
        Cp = -a * e * F.u(self.el["varpi"])
        Ct = -self.elt["a"] * self.elt["e"] * F.u(self.elt["varpi"])
        self.Fp = A - self.s * Cp                  # Soleil du module
        self.O = A + self.s * (Ct - Cp)            # pivot du suiveur géocentrique
        self.requested_changes = []
        self.k_st_lon = 0.0
        from tower_mercury_meta import calibrate
        calibrate(self)                            # calages (constantes d'assemblage), voir meta
        self._earth()
        self._resolver()
        from tower_mercury_mod import module
        module(self)
        from tower_mercury_meta import contacts, meta, set_keys
        from tower_mercury_meta2 import k_st
        set_keys(self)
        self.k_st_lon = -k_st(self)
        contacts(self)
        meta(self)

    # ---------------------------------------------------------------- E3 : copie de l'UAK Terre et renvoi S_T
    def _earth(self):
        n, A, CT, D = self.name, self.A, self.CT, self.D
        et = self.elt["e"]
        hw = PT.slot_hw()
        x0, x1 = PT.slot_extent(RHO_T * (1 - et), RHO_T * (1 + et))
        self.add(PT.make(n, "bras_T", "slotted_arm", Z["a"], "arm_t", A,
                         [PT.slotted_arm_shape(5.5, 4.0, x1, PT.ARM_HW, (x0, x1), hw)],
                         "bras rainuré de l'UAK Terre", "calé sur le tube Y : tourne à LT autour de Q_T = A",
                         slots=[PT.slot_record(x0, x1, hw)], bore=4.0))
        self.add(PT.tube_part(n, "arbre_L", (187.0, Z["c"][1]), "l", A, 2.0, 0.0, "bout de l'arbre L",
                              "arbre L (dans le tube Y) prolongé jusqu'à la roue L", kind="arbor"))
        r_free = 2.0 + self.dT + 0.5 + GAP
        self.r_free_T = r_free
        self.add(PT.make(n, "manivelle_T", "crank", Z["b"], "crank_t", CT,
                         [PT.disc_shape(RD_T, [(0.0, 0.0, r_free), (RHO_T, 0.0, PT.PIN_R)])],
                         "manivelle-plateau de l'UAK Terre", "pivot C_T dans une couronne fixe ; angle φ_C,T",
                         pin_at=[RHO_T, 0.0], bore=r_free))
        self.add(PT.pin_part(n, "goupille_T", (Z["a"][0], Z["b"][1]), "pin_t", CT, "goupille de l'UAK Terre",
                             "chassée dans la manivelle, glisse dans la rainure du bras Terre"))
        self.add(PT.make(n, "couronne_T", "plate_bush", Z["cour_t"], "fixed", CT,
                         [PT.ring_shape(COUR_T, RD_T + PT.FIT)], "couronne fixe de la manivelle Terre",
                         "palier annulaire centré en C_T ; ébat de %.2f mm par face entre les lèvres" % TG,
                         bore=RD_T + PT.FIT))
        reach_bras = RHO_T * (1 + et) + PT.SLOT_MARGIN + 1e-3 + PT.ARM_HW
        self.lip_lo_in = reach_bras + 0.5 + self.dT + 0.05            # hors de portée du bras rainuré (plan a)
        self.lip_hi_in = PT.gear_tip_r(Z_G, M5) + 0.55                # hors de la denture de roue_T (même corps)
        self.add(PT.make(n, "levre_T_bas", "plate_bush", Z["lip_lo"], "fixed", CT,
                         [PT.ring_shape(COUR_T, self.lip_lo_in)], "lèvre inférieure de la couronne Terre",
                         "butée basse de la manivelle-plateau", bore=self.lip_lo_in))
        aD = ang(D - CT)                                               # secteur du fou Terre : sans lèvre
        g = math.radians(LIP_GAP_DEG)
        self.lip_sector = (aD + g, aD - g + 2 * math.pi)
        lo, hi = self.lip_sector
        outer = np.concatenate([G.arc((0.0, 0.0), COUR_T + G.TOL, lo, hi), G.arc((0.0, 0.0), self.lip_hi_in, hi, lo)])
        self.add(PT.make(n, "levre_T_haut", "plate_bush", Z["lip_hi"], "fixed", CT, [G.shape(outer)],
                         "lèvre supérieure de la couronne Terre (en arc)", "butée haute de la manivelle-plateau ; "
                         "interrompue sur %.0f° autour du fou Terre" % (2 * LIP_GAP_DEG), bore=self.lip_hi_in))
        pil = [G.shape(G.circle(1.0, xy)) for xy in PT.tri(PIL_T, math.pi / 6)]
        self.add(PT.make(n, "piliers", "plate_bush", (187.0, Z["lip_lo"][0]), "fixed", CT, pil,
                         "trois piliers (sur P3)", "portent la lèvre inférieure et la couronne de la manivelle Terre"))
        self.add(PT.gear_part(n, "roue_T", Z["bp"], "crank_t", CT, Z_G, M5, r_free, "roue de la manivelle Terre",
                              "48 dents, solidaire de la manivelle ; mène le fou Terre", mesh_with=["%s#fou_T" % n],
                              layers=["E3.uak"]))
        self.add(PT.gear_part(n, "fou_T", (Z["cour_t"][1] + 0.3, Z["c5"][1]), "idler_t", D, Z_IT, M5, STUD + PT.FIT,
                              "fou Terre (long pignon)", "renvoie φ_C,T de C_T à A sans changer le sens",
                              mesh_with=["%s#roue_T" % n, "%s#roue_ST" % n], layers=["E3.uak"]))
        self.add(PT.tube_part(n, "axe_fou_T", (187.0, Z["c5"][1]), "fixed", D, STUD, 0.0, "axe fixe du fou Terre",
                              "goujon planté dans P3", kind="arbor"))
        self.add(PT.gear_part(n, "roue_ST", Z["c5"], "st", A, Z_G, M5, R_SE + PT.FIT, "roue S_T (φ_C,T en A)",
                              "48 dents au pied du tube S_T", mesh_with=["%s#fou_T" % n], layers=["E3.uak"]))

    # ---------------------------------------------------------------- E3 : résolveur de Kepler en B
    def _resolver(self):
        n, A, B, I = self.name, self.A, self.B, self.I
        L = lambda k: "%s#%s" % (n, k)  # noqa: E731
        self.add(PT.gear_part(n, "roue_L", Z["c"], "l", A, N, M5, 2.0, "roue L (entrée M = L − ϖ)",
                              "40 dents au bout de l'arbre L", mesh_with=[L("s1")], layers=["E3.uak"]))
        self.add(PT.tube_part(n, "arbre_B", (187.0, Z["c3"][1]), "fixed", B, ARB_B, 0.0, "axe fixe du résolveur (B)",
                              "planté dans P3 ; porte s1 et le membre s2", kind="arbor"))
        self.add(PT.gear_part(n, "s1", Z["c"], "s1", B, N, M5, ARB_B + PT.FIT_FINE, "planétaire s1 (−M)",
                              "40 dents : mené par la roue L, engrène p1", mesh_with=[L("roue_L"), L("p1")],
                              layers=["E3.uak"]))
        d = self.d_sat
        for k, (zz, al) in (("p1", ((Z["c"][0], Z["c1"][1]), self.alpha1)), ("p2", ((Z["c1"][0], Z["c2"][1]),
                                                                                    self.alpha2))):
            c = B + d * np.array([math.cos(al), math.sin(al)])
            self.add(PT.gear_part(n, k, zz, k, c, Z_P, M5, STUD + PT.FIT, "satellite %s" % k,
                                  "14 dents, sur goujon du porte-satellites", layers=["E3.uak"],
                                  mesh_with=[L("s1"), L("p2")] if k == "p1" else [L("p1"), L("s2")]))
            self.add(PT.make(n, "goujon_" + k, "arbor", (Z["flasque"][0], Z["c3"][1]), "carrier", B,
                             [G.shape(G.circle(STUD, tuple(d * np.array([math.cos(al), math.sin(al)]))))],
                             "goujon de %s" % k, "chassé dans le bras du porte-satellites et dans le flasque",
                             layers=["E3.uak"],
                             stud_at=[float(d * math.cos(al)), float(d * math.sin(al))]))
        self.add(PT.tube_part(n, "manchon_s2", (Z["c1"][0], Z["c4"][0]), "s2m", B, SLV, ARB_B + PT.FIT_FINE,
                              "manchon du membre s2", "tourne sur l'axe fixe B ; porte renvoi_E, s2, la roue-manivelle",
                              kind="tube"))
        self.add(PT.gear_part(n, "renvoi_E", Z["c1"], "s2m", B, Z_Y, M5, SLV, "renvoi de E (membre s2)",
                              "30 dents → fou_P → roue_PE", mesh_with=[L("fou_P")], layers=["E3.uak"]))
        self.add(PT.gear_part(n, "s2", Z["c2"], "s2m", B, N, M5, SLV, "planétaire s2 (−E)", "40 dents, engrène p2",
                              mesh_with=[L("p2")], layers=["E3.uak"]))
        cg = PT.make(n, "roue_manivelle", "gear", Z["c4"], "s2m", B, [G.shape(G.circle(PT.gear_tip_r(N, M5)))],
                     "roue-manivelle (membre s2)", "40 dents ↔ roue_SE ; porte le maneton de la coulisse",
                     gear={"teeth": N, "m": M5, "mesh_with": [L("roue_SE")], "bore": 0.0}, bore=0.0)
        self.add(cg)
        kp = self.k_pin
        pin_c = (self.R_y * math.cos(kp), self.R_y * math.sin(kp))
        self.add(PT.pin_part(n, "maneton", (Z["c4"][0], Z["c5"][1]), "crankpin", B + np.array(pin_c),
                             "maneton de la coulisse écossaise", "chassé dans la roue-manivelle, à R_y = e·ρ_p/2 de B"))
        # porte-satellites d'UNE pièce : pignon 48 dents et bras des goujons dans le même plan c3 (le bras déborde
        # du cercle de tête jusqu'aux goujons à d_sat) ; K2 réunit la denture et le bras (gear.extra_shapes)
        al = 0.5 * (self.alpha1 + self.alpha2)
        rr = self.d_sat * math.cos(0.5 * (self.alpha2 - self.alpha1))
        tip_r = M5 * Z_P / 2.0 + STUD + PT.WALL + 0.07
        arm = G.arm_outline(4.0, rr, 2.5, tip_r)
        c, s_ = math.cos(al), math.sin(al)
        arm = arm @ np.array([[c, s_], [-s_, c]])
        pg = PT.gear_part(n, "pignon", Z["c3"], "carrier", B, Z_PIN, M5, SLV + PT.FIT_FINE,
                          "porte-satellites (pignon 48 dents et bras)",
                          "une pièce : 48 dents (tourne de x/ρ_p avec la crémaillère) et bras des goujons de p1, p2",
                          layers=["E3.uak"])
        pg["shapes"].append(PT.arm_shape(arm, [G.circle(SLV + PT.FIT_FINE, solid=False)], rr, al))
        pg["gear"]["extra_shapes"] = True
        self.add(pg)
        # flasque bas du porte-satellites (2026-10-07) : sous s1 et p1, tourne sur l'axe fixe B ; les goujons des
        # satellites y sont chassés aux deux bouts. Flasque, goujons et pignon sont assemblés puis les deux alésages
        # (flasque sur B, pignon sur le manchon s2) repris en ligne : portée 191,1–199,3 au lieu de 1,5 mm (c3 seul)
        fl = G.arm_outline(ARB_B + PT.FIT_FINE + PT.WALL + 0.7, rr, 2.0, tip_r) @ np.array([[c, s_], [-s_, c]])
        self.add(PT.make(n, "flasque", "arm", Z["flasque"], "carrier", B,
                         [PT.arm_shape(fl, [G.circle(ARB_B + PT.FIT_FINE, solid=False)], rr, al)],
                         "flasque du porte-satellites", "second palier du porte-satellites (sur l'axe B) ; porte le "
                         "pied des goujons de p1, p2", bore=ARB_B + PT.FIT_FINE, layers=["E3.uak"]))
        self.add(PT.gear_part(n, "fou_P", Z["c1"], "idler_p", I, Z_IP, M5, STUD + PT.FIT_FINE, "fou de E",
                              "renvoie E de B à A sans changer le sens", mesh_with=[L("renvoi_E"), L("roue_PE")],
                              layers=["E3.uak"]))
        self.add(PT.tube_part(n, "axe_fou_P", (187.0, Z["c1"][1]), "fixed", I, STUD, 0.0, "axe fixe du fou de E",
                              "goujon planté dans P3", kind="arbor"))
        self.add(PT.gear_part(n, "roue_PE", Z["c1"], "pe", A, Z_Y, M5, R_PE, "roue PE (+E en A)",
                              "30 dents au pied de l'arbre PE", mesh_with=[L("fou_P")], layers=["E3.uak"]))
        self.add(PT.gear_part(n, "roue_SE", Z["c4"], "se", A, N, M5, R_PE + PT.FIT, "roue SE (−E en A)",
                              "40 dents au pied du tube SE", mesh_with=[L("roue_manivelle")], layers=["E3.uak"]))
        self._slider()

    def _slider(self):
        """Coulisse écossaise : crémaillère (c3), montant, plaque (c5) à fente transversale (maneton) et deux lumières
        de guidage selon la glissière, où passent deux goujons fixes montés de P3 jusqu'au plan c5."""
        n, B, R = self.name, self.B, RACK
        pitch = math.pi * M5
        self.add(PT.make(n, "cremaillere", "rack", Z["c3"], "slider", B,
                         [G.shape(G.rect(-R["x"], R["x"], R["y0"], R["y1"]))], "crémaillère de la coulisse",
                         "engrène le pignon du porte-satellites ; vissée sous le montant", rack={"m": M5,
                         "pitch_y": R["pitch_y"], "x0": self.rack_x0, "pitch": pitch}, layers=["E3.uak"]))
        self.add(PT.make(n, "montant", "slider", (Z["c3"][1], Z["c5"][1]), "slider", B,
                         [G.shape(G.rect(-R["riser_x"], R["riser_x"], *R["riser_y"]))], "montant de la coulisse",
                         "relie la crémaillère à la plaque", layers=["E3.uak"]))
        hw, hw_g = PT.slot_hw(), PT.slot_hw(STUD)
        ry = self.R_y + PT.SLOT_MARGIN + 1e-3                  # course du maneton (y) et des goujons (x), marges
        slots = [{"a": [0.0, -ry], "b": [0.0, ry], "hw": hw}]
        holes = [G.stadium((0.0, -ry), (0.0, ry), hw)]
        # butées des goujons : anneau de contact hors de la lumière dans toutes les positions de la plaque
        self.guide_ring = (ry + self.R_y + hw_g + 0.05, ry + self.R_y + hw_g + 0.85)
        r_col = self.guide_ring[1] + 0.1
        zc, zt = (Z["c5"][0] - TG - STUD_T, Z["c5"][0] - TG), (Z["c5"][1] + TG, Z["c5"][1] + TG + STUD_T)
        for k, (sx, sy) in enumerate(R["studs"]):
            slots.append({"a": [sx - ry, sy], "b": [sx + ry, sy], "hw": hw_g})
            holes.append(G.stadium((sx - ry, sy), (sx + ry, sy), hw_g))
            c = B + sx * self.tt + sy * self.n
            g = "g%d" % (k + 1)
            self.add(PT.tube_part(n, "goujon_" + g, (187.0, zt[1]), "fixed", c, STUD, 0.0,
                                  "goujon de guidage", "planté dans P3 ; guide la plaque de la coulisse (plan c5) ; "
                                  "porte le collet et la tête", kind="pin"))
            self.part("goujon_" + g)["pin_r"] = STUD
            self.add(PT.make(n, "collet_" + g, "plate_bush", zc, "fixed", c, [PT.ring_shape(r_col, STUD)],
                             "collet du goujon de guidage", "épaulement sous la plaque de la coulisse (butée basse, "
                             "jeu %.2f mm)" % TG, bore=STUD))
            self.add(PT.make(n, "tete_" + g, "plate_bush", zt, "fixed", c, [PT.ring_shape(r_col, STUD)],
                             "tête du goujon de guidage", "vissée sur le goujon au-dessus de la plaque (butée haute, "
                             "jeu %.2f mm)" % TG, bore=STUD))
        # plaque : déborde de chaque anneau de butée de la course R_y selon x ; coins rognés (r ≤ 42 autour de A)
        (x1, y1), (x2, y2) = R["studs"]
        ext = self.guide_ring[1] + self.R_y + 0.3
        top1, top2 = y1 + self.guide_ring[1] + 0.15, y2 + self.guide_ring[1] + 0.15
        ytop, rx = R["plate_y"][1], R["riser_x"] + 1.1
        outline = np.array([(x1 - ext, R["plate_y"][0]), (x2 + ext, R["plate_y"][0]), (x2 + ext, top2), (rx, top2),
                            (rx, ytop), (-rx, ytop), (x1 + ext, top1), (x1 - ext, top1)], float)
        plate = G.shape(outline, holes)
        self.add(PT.make(n, "coulisse", "slider", Z["c5"], "slider", B, [plate], "plaque de la coulisse écossaise",
                         "fente transversale : x = R_y·sin E ; deux lumières de guidage (goujons fixes)", slots=slots,
                         layers=["E3.uak"]))

    from tower_mercury_meta import bodies, solve, outputs_mech, outputs_closed, identity, transmissions, \
        extra_checks  # noqa: E402
    from tower_mercury_meta2 import rack_mesh  # noqa: E402
    from tower_mercury_mod import geo_r_range  # noqa: E402


def build(p="mercury"):
    if p != "mercury":
        raise ValueError("tour RK : mercury")
    return MercuryTower(p)
