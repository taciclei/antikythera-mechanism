"""Tour de Mars : équant + épicyclet correcteur (EQE, mechanisms.md § 1.2 c et § 2.3) — géométrie des pièces.

Position du modèle : X = C + a(1 − e²/4)·u(φ_C) + (a e²/4)·u(3L − 2ϖ) (laws.eqe_pos ; vérifiée contre Kepler exact :
4,9e-4·a en position, 0,019° en angle). Choix (justifiés dans study/kepler.md § 10) :

- **Nid coaxial sur l'axe A de la tour** (P1 = A, pivot du bras 1) : le trou de P2 (r 4,3) est centré en A et doit
  laisser passer QUATRE arbres (S_p, E = 3L − 2ϖ, S_T, H) ; décalé de e_p ρ_p (base : P1 = C_p) il n'en passe que trois.
  Conséquence : la roue de prise est en A, sa partenaire orr_mars#prise reste où l'architecture l'a mise (23 mm).
- **E3 en trois groupes** (de l'arrière vers l'avant) : (1) UAK Terre compacte en bas — bras rainuré sur Y, manivelle-
  plateau en couronne, roue Gt calée dessus, ramenée sur l'axe par un **train réverté fixe** (Gt 48 → 16 | 16 → 48,
  arbre B_T équidistant de C_T et de A : rapport 1 exact, sans Oldham) ; ainsi la goupille Terre ne traverse aucun
  plan de Mars et les pièces fixes peuvent monter jusqu'au milieu de l'étage ; (2) UAK Mars : bras rainuré sur L
  avec couronne dentée (48), manivelle-plateau à C_p dans le pont fixe, Oldham C_p → A (arbre S_p) ; (3) couple 3:1
  (arbre mars_epicyclet de trains.json, mêmes dentures : `epicyclet_train` le contrôle) : 48 → 16 | 32 → 32 sur
  l'arbre fixe B_E (deux engrènements : sens conservé, phys +1), tube E en A, angle absolu 3L − 2ϖ au calage près.
  Un étage unique 60:20 ne convient pas : sortie à 20 mm de l'axe et en sens inverse (−3L) ; le ramener sur l'axe à
  rapport 1 demande un couple 40:40 dont la roue sur B_E atteint r 30,5 > 28 (et la roue de 60, r 15,5, touche
  l'arbre B_T à 16 mm).
- **Module** (E2) : chaîne W (W0 sur S_T – fou – W2, angle absolu φ_C,T) et chaîne V (V0 sur E – fou – V2, angle
  absolu 3L − 2ϖ), fous sur le même goujon du bras 1 ; bras 1 = A1 = m(z0 + z_fou) = s·a(1 − e²/4) ; V2 est calée
  sur la **bague excentrique** (alésage décalé de ε = s·a e²/4 ≈ 0,084 mm) qui porte l'arbre B2 en T' = T + ε u(3L − 2ϖ) ;
  W2 (centre T) mène B2 (centre T') par un Oldham de décalage ε. Le pied de B2 est la goupille du suiveur F (vraie
  longitude héliocentrique EQE) ; G − O = s(X_p − X_T) exactement.
- **Bout du bras 1** (tenue § 6.7, C2 au pied de B2 et à G) : la bague est tenue sur toute la hauteur de la chaîne,
  de la face basse de W2 au-dessus du bras 1 (7,9 mm), par trois alésages repris en ligne (FIT_FINE + COAX_LINE) :
  fusée (dans l'alésage de W2, qui tourne dessus), pont (plan propre entre W et V) et bras 1 ; le pont est porté par
  une colonne à côté de V2, perpendiculaire au bras, brasée avec lui et le bras 1. Tenue seulement dans le bras 1
  (2 mm), la bague basculait de 20 mrad : 0,21 mm au pied de B2. Le pont coûte 1,3 mm de hauteur, repris sur le
  moyeu H et la collerette geo (1,5 au lieu de 2) et sur le jeu sous le bossage geo.
- **Sortie géocentrique** : |G − O| descend à 9,5 mm (opposition) et un Oldham O → A sous le suiveur serait traversé
  par G ; le suiveur O est donc posé directement sur le bras 2, porté par son arbre (palier dans un pont fixe pendu
  à P1 par trois colonnes) ; l'Oldham O → A (décalage ≈ 3,9 mm) est AU-DESSUS, hors de portée de G.
"""
import math

import numpy as np

import frame as F
import geom2d as G
import laws as LW
import kparts as PT
from tower import Tower

RHO_T, RHO_P = 19.0, 8.0
M = 0.5                                    # module des roues (mm)
Z_GT, Z_BT = 48, 16                        # train réverté Terre : C_T → B_T → A
Z_A, Z_B, Z_C, Z_D = 48, 16, 32, 32        # couple 3:1 : L (couronne du bras de Mars) → B_E → E ; (48/16)(32/32) = 3
Z_END = 28                                 # roues d'about des chaînes W et V (r de pied 6,375 : rainures d'Oldham
                                           # du bout dans W2 hors de la fusée, paroi ≥ 0,8 sous le pied)
L_R, Y_R = 2.0, 4.0                        # arbre L, tube Y (axe_mars#haut)
SP_R = 0.9                                 # arbre S_p (φ_C,p)
E_R = (SP_R + PT.FIT, 1.74)                # tube E (3L − 2ϖ) ; parois 0,82 (≥ 0,8 après polygonisation)
ST_R = (E_R[1] + PT.FIT, 2.58)             # tube S_T (φ_C,T)
H_R = (ST_R[1] + PT.FIT, 3.42)             # tube H (héliocentrique), dans le trou de P2 (r 4,3)
AXB_R = 0.75                               # arbres B_T, B_E, goujon des fous
B2_R, V_R, G_PIN_R, GEO_R, O_ARB_R = 0.75, 1.7, 0.75, 2.0, 2.5
FUS_R = 2.55                               # fusée du pont du bras 1 (alésage V_R + FIT_FINE, paroi 0,845)
O_HUB_R = 6.0                              # moyeu du suiveur O : anneau des butées sous le pont pendu (α par les faces)
COL_R, COL_GAP = 1.0, 0.55                 # colonne du pont du bras 1 (Ø 2), jeu à la denture de V2
GAP = 0.05
ENVELOPE_MARGIN = 0.5                      # marge visée sous le rayon du bloc mod_mars

Z = {"bras_T": (187.3, 188.8), "man_T": (189.1, 190.6), "Gt": (190.9, 192.1), "bras_p": (192.4, 193.9),
     "man_p": (194.2, 195.7), "roue_E": (200.1, 201.3), "roue_ST": (201.6, 202.8), "prise": (204.0, 207.0),
     "boss_F": (221.0, 223.2), "f": (221.3, 223.8), "col_B2": (224.1, 225.6), "W": (227.7, 229.7),
     "pont_1": (230.0, 231.0), "V": (231.3, 233.3), "b1": (233.6, 235.6), "b2": (235.9, 237.9),
     "o": (238.2, 240.4), "boss_geo": (247.6, 249.0)}
TG = PT.THRUST_GAP                         # jeu des butées axiales (par face)
# suiveur O guidé par les faces du pont pendu : son moyeu dessous, la collerette de son arbre dessus (jeu TG)
Z["pont_O"] = (Z["o"][1] + TG, Z["o"][1] + TG + 1.5)
Z["hub_O"] = (Z["pont_O"][1] + TG, Z["pont_O"][1] + TG + 1.5)
# manivelle Terre : couronne entre deux lèvres ; manivelle de Mars : collet posé sur le pont, lèvre sur entretoise
LIP_T = 1.0
Z["cour_T"] = (Z["man_T"][0] - TG, Z["man_T"][1] + TG)
Z["lip_T_lo"] = (Z["cour_T"][0] - LIP_T, Z["cour_T"][0])
Z["lip_T_hi"] = (Z["cour_T"][1], Z["cour_T"][1] + LIP_T)
Z["pont"] = (Z["man_p"][0], Z["man_p"][1] - TG)
Z["collet_p"] = (Z["man_p"][1], Z["man_p"][1] + 1.0)
Z["entretoise_p"] = (Z["pont"][1], Z["collet_p"][1] + TG)
Z["lip_p"] = (Z["entretoise_p"][1], Z["entretoise_p"][1] + LIP_T)
Z["pal_h"] = (Z["prise"][1] + 0.3, 219.0)


oldham_z = PT.oldham_z      # (corps du disque, moyeu 2) ; jeu axial 0,3 de chaque côté, tenons engagés de 1,0


Z["old_p"], Z["hub_p"] = oldham_z(Z["man_p"][1])
Z["paliers"] = (Z["man_p"][1] - TG, Z["hub_p"][1])
Z["old_F"], Z["hub_H"] = oldham_z(Z["f"][1], hub2=1.5)      # moyeu 2 de 1,5 (tenons engagés de 1,0) : W0 en 227,7
Z["old_tip"], _w = oldham_z(Z["col_B2"][1])
assert abs(_w[0] - Z["W"][0]) < 1e-9 and abs(_w[1] - Z["W"][1]) < 1e-9
Z["old_O"], Z["col_geo"] = oldham_z(Z["hub_O"][1], hub2=1.5)  # collerette de 1,5 : jeu 0,56 sous le bossage geo


def epicyclet_train():
    """Arbre mars_epicyclet de spec/trains.json ; ValueError s'il ne décrit pas le couple réalisé par la tour
    (dentures, engrènements extérieurs, module, entraxes, sens physique +1, rapport 3)."""
    sh = {s["id"]: s for s in F._load(F.TRAINS_JSON)["shafts"]}["mars_epicyclet"]
    want = [[Z_A, Z_B, "external"], [Z_C, Z_D, "external"]]
    cd = [M * (Z_A + Z_B) / 2, M * (Z_C + Z_D) / 2]
    got_cd = [g["centre_distance_mm"] for g in sh.get("geometry", [])]
    ok = (sh["stages"] == want and sh.get("modules_mm") == ["1/2", "1/2"] and sh.get("phys") == 1
          and sh.get("ratio") == "3" and len(got_cd) == 2 and all(abs(a - b) < 1e-12 for a, b in zip(got_cd, cd)))
    if not ok:
        raise ValueError("trains.json mars_epicyclet ne décrit pas le couple de la tour (%s, m 0,5, phys +1) : %s, %s, "
                         "phys %s" % (want, sh["stages"], sh.get("modules_mm"), sh.get("phys")))
    return sh


def bisector_point(p, q, d, sign=1.0):
    """Point à la distance d de p et de q (médiatrice), côté `sign`."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    mid, v = (p + q) / 2, q - p
    h = math.sqrt(d * d - (v @ v) / 4)
    n = np.array([-v[1], v[0]]) / math.hypot(*v)
    return mid + sign * h * n


class MarsTower(Tower):
    kind = "eqe"

    def __init__(self, p="mars"):
        super().__init__(p)
        self.el, self.elt = F.ELEMENTS[p], F.ELEMENTS["earth"]
        A = np.array(self.axis, float)
        _, CT, _ = LW.uak_points(A, RHO_T, self.elt["e"], self.elt["varpi"])
        _, CP, _ = LW.uak_points(A, RHO_P, self.el["e"], self.el["varpi"])
        self.A, self.CT, self.CP = A, CT, CP
        # train réverté Terre : B_T sur la médiatrice de A C_T (côté −ϖ_T + 90°), entraxe m(48 + 16)/2 = 16
        self.dBT = M * (Z_GT + Z_BT) / 2
        self.BT = bisector_point(A, CT, self.dBT, 1.0)
        # couple 3:1 : B_E à m(48 + 16)/2 = m(32 + 32)/2 = 16 de A, à l'opposé de B_T
        self.dBE = M * (Z_A + Z_B) / 2
        assert abs(self.dBE - M * (Z_C + Z_D) / 2) < 1e-12 and Z_A * Z_C == 3 * Z_B * Z_D
        u_bt = (self.BT - A) / np.hypot(*(self.BT - A))
        self.BE = A - self.dBE * u_bt
        self.epicyclet_shaft = epicyclet_train()          # même couple que trains.json (sinon ValueError)
        self._module_scale()
        self.dims = {"L_R": L_R, "SP_R": SP_R, "E_R": E_R, "ST_R": ST_R, "H_R": H_R, "AXB_R": AXB_R, "B2_R": B2_R,
                     "V_R": V_R, "G_PIN_R": G_PIN_R, "GEO_R": GEO_R, "O_ARB_R": O_ARB_R, "FUS_R": FUS_R,
                     "COL_R": COL_R}
        from tower_mars_meta import phases
        phases(self)
        from tower_mars_e3 import build_e3
        build_e3(self)
        from tower_mars_mod import build_module
        build_module(self)
        from tower_mars_meta import contacts, meta
        contacts(self)
        meta(self)

    # ---------------------------------------------------------------- échelle du module
    def _module_scale(self):
        """Plus grand fou (chaîne 1:1, A1 = m(z0 + z_fou) = s·a(1 − e²/4)) tel que le suiveur O tienne dans le bloc
        mod_mars (R + 5) avec ENVELOPE_MARGIN ; s_réf (modules_results.json) est le point de départ."""
        el, elt = self.el, self.elt
        k = 1.0 - el["e"] ** 2 / 4.0
        lim = F.module_block_radius(self.name) - ENVELOPE_MARGIN
        ref = F._load(F.MODULES_JSON)["modules"][self.name]["scale_mm_per_AU"]
        zi = int(math.floor(ref * el["a"] * k / M + 1e-9)) - Z_END
        while True:
            A1 = M * (Z_END + zi)
            s = A1 / (el["a"] * k)
            O, Fp = LW.module_points(self.A, s, el, elt)
            reach_o = np.hypot(*(O - self.A)) + s * self.geo_r_range(1.0)[1] + PT.SLOT_MARGIN + 1e-3 + 1.6
            reach_f = np.hypot(*(Fp - self.A)) + s * self.planet_r_range()[1] + PT.SLOT_MARGIN + 1e-3 + 1.6
            if max(reach_o, reach_f) <= lim:
                break
            zi -= 1
        self.teeth = (Z_END, zi, Z_END)
        self.A1, self.s = A1, s
        self.A2 = s * elt["a"]
        self.eps = s * el["a"] * el["e"] ** 2 / 4.0
        self.O, self.F = O, Fp
        self.ci = M * (Z_END + zi) / 2.0

    def planet_r_range(self):
        """|X_p| (u.a.) du modèle EQE sur un tour (20001 points), marge relative 1e-4."""
        L = np.linspace(0, 2 * np.pi, 20001)
        x = LW.eqe_pos(L, self.el["a"], self.el["e"], self.el["varpi"])
        r = np.hypot(x[:, 0], x[:, 1])
        return r.min() * (1 - 1e-4), r.max() * (1 + 1e-4)

    def geo_r_range(self, s=None):
        """|X_p − X_T| (u.a.) sur l'espace d'état (721 × 721), marge relative 1e-3."""
        L = np.linspace(0, 2 * np.pi, 721)
        xp = LW.eqe_pos(L, self.el["a"], self.el["e"], self.el["varpi"])
        et = self.elt
        xt = LW.equant_pos(LW.equant_phi_c(L, et["e"], et["varpi"]), et["a"], et["e"], et["varpi"])
        d = np.hypot(xp[:, None, 0] - xt[None, :, 0], xp[:, None, 1] - xt[None, :, 1])
        return d.min() * (1 - 1e-3), d.max() * (1 + 1e-3)

    from tower_mars_meta import bodies, outputs_mech, outputs_closed, identity, transmissions  # noqa: E402


def build(p="mars"):
    if p != "mars":
        raise ValueError("tour EQE : mars seulement (%s)" % p)
    return MarsTower(p)
