"""UAK maîtresse de la Terre (au centre, remplace le bloc terre_maitre ; tour « earth »).

Équant bissecté de la Terre, entrée Y sur axe_Y, sortie Soleil vrai sur axe_soleil, prise de l'orrery
(32 dents m 0,5) sur axe_soleil vers orr_earth#prise à 16 mm. Plans de E3 « uak » (z 187–204), de bas en haut :

  a  bras rainuré (pivot Q = centre, calé sur axe_Y qui finit au haut du plan a) : tourne uniformément à LT ;
  b  manivelle-plateau (pivot C = Q + eρ·u(ϖ)), tourne dans une couronne fixe ; goupille à ρ, qui descend dans la
     rainure du bras (a) et monte dans la rainure du suiveur (c) ;
  c  suiveur-plateau (pivot O = Q + 2eρ·u(ϖ), le foyer) dans une seconde couronne fixe : longitude vraie ;
  d  disque intermédiaire d'Oldham (O → centre, décalage 2eρ) ;
  e  plateau du Soleil (moyeu d'Oldham) calé au pied d'axe_soleil, qui commence là.
Couronnes portées par trois piliers fixés sur P3 (r 24,6), hors de portée du bras.
"""
import math

import numpy as np

import frame as F
import geom2d as G
import laws as LW
import kparts as PT
from tower import Tower

RHO = 20.0
TG, LIP_T = PT.THRUST_GAP, 1.0          # butées des plateaux : jeu par face, épaisseur des lèvres
Z = {"a": (187.3, 189.3), "b": (189.6, 191.6), "prise": (204.0, 207.0)}
Z["lip_mid"] = (Z["b"][1] + TG, Z["b"][1] + TG + LIP_T)  # lèvre entre la manivelle et le suiveur
Z["c"] = (Z["lip_mid"][1] + TG, Z["lip_mid"][1] + TG + 2.0)
Z["lip_lo"] = (Z["b"][0] - TG - LIP_T, Z["b"][0] - TG)
Z["lip_hi"] = (Z["c"][1] + TG, Z["c"][1] + TG + LIP_T)
Z["cour_b"] = (Z["b"][0] - TG, Z["b"][1] + TG)          # couronnes : épaisseur du plateau + 2 jeux
Z["cour_c"] = (Z["c"][0] - TG, Z["c"][1] + TG)
Z["mid"], Z["e"] = PT.oldham_z(Z["c"][1], hub2=2.5)      # corps du disque (jeu 0,3 de chaque côté), plateau Soleil
PILLAR_R, PILLAR_AT, RING_OUT, RING_OUT_C = 1.0, 26.0, 27.5, 27.3
DISC_R = 24.0                           # rayon des deux plateaux (jante sous les lèvres)
LIP_LO_IN = 23.0                        # lèvre basse : hors de portée du bras rainuré (plan a, r 22,1)
LIP_IN = 21.2                           # lèvres milieu et haute : hors de portée de la goupille (r ≤ 20,6 de C)


class EarthMaster(Tower):
    kind = "earth_master"

    def __init__(self):
        super().__init__("earth")
        el = F.ELEMENTS["earth"]
        self.el = el
        e, w = el["e"], el["varpi"]
        A = np.array(self.axis, float)
        Q, C, O = LW.uak_points(A, RHO, e, w)
        self.Q, self.C, self.O, self.A = Q, C, O, A
        hw = PT.slot_hw()
        n = "earth"
        # a — bras rainuré sur axe_Y
        x0, x1 = PT.slot_extent(RHO * (1 - e), RHO * (1 + e))
        arm = PT.make(n, "bras_rainure", "slotted_arm", Z["a"], "arm", Q,
                      [PT.slotted_arm_shape(4.0, 2.0, x1, PT.ARM_HW, (x0, x1), hw)],
                      "bras rainuré de l'équant (Terre)", "tourne à LT autour de Q (axe_Y)",
                      slots=[PT.slot_record(x0, x1, hw)], bore=2.0)
        self.add(arm)
        # b — manivelle-plateau et sa couronne
        Rc = DISC_R
        crank = PT.make(n, "manivelle", "crank", Z["b"], "crank", C, [PT.disc_shape(Rc, [(RHO, 0.0, PT.PIN_R)])],
                        "manivelle-plateau de l'équant", "tourne autour de C ; porte la goupille à ρ",
                        pin_at=[RHO, 0.0], fab={})
        self.add(crank)
        self.add(PT.make(n, "couronne_manivelle", "plate_bush", Z["cour_b"], "fixed", C,
                         [PT.ring_shape(RING_OUT, Rc + PT.FIT)], "couronne fixe de la manivelle",
                         "palier annulaire (centre C) ; ébat de %.2f mm par face entre les lèvres" % TG,
                         bore=Rc + PT.FIT))
        for k, r_in, lab in (("bas", LIP_LO_IN, "sous la manivelle"), ("milieu", LIP_IN, "entre manivelle et suiveur"),
                             ("haut", LIP_IN, "sur le suiveur")):
            zz = Z["lip_" + {"bas": "lo", "milieu": "mid", "haut": "hi"}[k]]
            self.add(PT.make(n, "levre_" + k, "plate_bush", zz, "fixed", C, [PT.ring_shape(RING_OUT, r_in)],
                             "lèvre %s" % lab, "butée axiale des plateaux (vissée dans la pile des couronnes)",
                             bore=r_in))
        # goupille
        self.add(PT.pin_part(n, "goupille", (Z["a"][0], Z["c"][1]), "pin", C + np.array([RHO, 0.0]),
                             "goupille de l'équant", "dans la rainure du bras (a) et du suiveur (c)"))
        # c — suiveur-plateau (foyer O) et sa couronne
        s0, s1 = PT.slot_extent(RHO * (1 - e), RHO * (1 + e))
        Rf = DISC_R
        d = float(np.hypot(*(O - A)))
        o = PT.oldham_sizes(d, r_free_mid=1.0, r_wall_hub1=0.0)
        self.oldham_dims = o
        fol = PT.make(n, "suiveur", "follower", Z["c"], "follower", O,
                      [G.shape(G.circle(Rf), [G.stadium((s0, 0.0), (s1, 0.0), hw)])],
                      "suiveur-plateau au foyer O", "longitude vraie de la Terre ; moyeu 1 de l'Oldham",
                      slots=[PT.slot_record(s0, s1, hw)], grooves=PT.grooves(o, "x"))
        self.add(fol)
        self.add(PT.make(n, "couronne_suiveur", "plate_bush", Z["cour_c"], "fixed", O,
                         [PT.ring_shape(RING_OUT_C, Rf + PT.FIT)], "couronne fixe du suiveur",
                         "palier annulaire (centre O) ; ébat de %.2f mm par face entre les lèvres" % TG,
                         bore=Rf + PT.FIT))
        pil = [G.shape(G.circle(PILLAR_R, (PILLAR_AT * math.cos(a), PILLAR_AT * math.sin(a))))
               for a in (math.pi / 2, math.pi / 2 + 2 * math.pi / 3, math.pi / 2 + 4 * math.pi / 3)]
        self.add(PT.make(n, "piliers", "plate_bush", (187.0, Z["lip_lo"][0]), "fixed", A, pil,
                         "trois piliers (sur P3)", "portent la pile lèvres–couronnes", layers=["E3.uak"]))
        # d — disque intermédiaire d'Oldham ; e — plateau du Soleil
        self.add(PT.make(n, "oldham", "oldham_disc", Z["mid"], "oldham", O, [PT.oldham_mid_shape(o)],
                         "disque intermédiaire d'Oldham", "suiveur (O) → axe_soleil (centre), 1:1 exact",
                         lugs=PT.lugs(o)))
        Rs = o["hub_r_min"]
        self.add(PT.make(n, "plateau_soleil", "bush", Z["e"], "sun", A, [PT.ring_shape(Rs, 2.0)],
                         "plateau du Soleil (moyeu 2 de l'Oldham)", "calé au pied d'axe_soleil",
                         grooves=PT.grooves(o, "y"), bore=2.0))
        # T1 — prise de l'orrery (remplace orr_earth#prise_axe)
        self.add(PT.gear_part(n, "prise", Z["prise"], "sun", A, 32, 0.5, 2.0, "roue de prise de l'orrery (Terre)",
                              "32 dents m 0,5 sur axe_soleil, mène orr_earth#prise à 16 mm",
                              mesh_with=["orr_earth#prise"], layers=["E3.T1"]))
        self._contacts()
        self._meta(Rc, Rf, d)

    def _contacts(self):
        self.pin_slot("goupille", "bras_rainure", driver="slot")
        self.pin_slot("goupille", "suiveur", driver="pin")
        self.fixed("goupille", "manivelle", "goupille chassée dans la manivelle")
        self.bearing("manivelle", "couronne_manivelle", self.part("manivelle")["shapes"][0]["outer"][:, 0].max(),
                     self.part("couronne_manivelle")["bore"])
        self.bearing("suiveur", "couronne_suiveur", self.part("suiveur")["shapes"][0]["outer"][:, 0].max(),
                     self.part("couronne_suiveur")["bore"])
        self.fixed("piliers", "levre_bas", "vissés")
        for a, b in (("levre_bas", "couronne_manivelle"), ("couronne_manivelle", "levre_milieu"),
                     ("levre_milieu", "couronne_suiveur"), ("couronne_suiveur", "levre_haut")):
            self.fixed(a, b, "vissées (pile)")
        self.thrust("manivelle", "levre_milieu", "+", LIP_IN + 0.05, DISC_R, "lèvre entre les plateaux")
        self.thrust("manivelle", "levre_bas", "-", LIP_LO_IN, DISC_R, "lèvre sous la manivelle")
        off = float(np.hypot(*(self.O - self.C)))       # suiveur centré en O, lèvres en C : anneau réduit de l'écart
        self.thrust("suiveur", "levre_haut", "+", LIP_IN + off + 0.05, DISC_R, "lèvre sur le suiveur")
        self.thrust("suiveur", "levre_milieu", "-", LIP_IN + off + 0.05, DISC_R, "lèvre entre les plateaux")
        self.oldham("suiveur", "oldham", "plateau_soleil")
        self.link_arch("bras_rainure", "axe_Y", "fixed", r_shaft=2.0, r_bore=2.0)
        self.link_arch("plateau_soleil", "axe_soleil", "fixed", r_shaft=2.0, r_bore=2.0)
        self.link_arch("prise", "axe_soleil", "fixed", r_shaft=2.0, r_bore=2.0)
        self.mesh("prise", "orr_earth#prise")
        self.part("piliers")["links"].append("platine_P3")        # posés sur P3 (id de scene.json)
        self.override("axe_Y", z=[9.0, Z["a"][1]])
        self.override("axe_soleil", z=[Z["mid"][1] + 0.3, 338.0])
        self.override("orr_earth#prise_axe", remove=True, replaced_by="earth#prise")

    def _meta(self, Rc, Rf, d):
        e, w = self.el["e"], self.el["varpi"]
        self.params = {"rho_mm": RHO, "e": e, "varpi_deg": math.degrees(w), "Q": self.Q.tolist(),
                       "C": self.C.tolist(), "O": self.O.tolist(), "oldham_offset_mm": d,
                       "crank_disc_r": Rc, "follower_disc_r": Rf, "oldham": self.oldham_dims}
        self.inputs = [{"shaft": "Y", "item": "axe_Y", "xy": list(self.A), "z": [187.0, Z["a"][1]],
                        "law": "LT (longitude moyenne de la Terre) ; bras calé à θ = π/2 − LT"}]
        self.outputs = [{"name": "soleil", "shaft": "sun_geo", "item": "axe_soleil", "part": "earth#plateau_soleil",
                         "xy": list(self.A), "z": [Z["mid"][1] + 0.3, 338.0], "law": "λ☉ = λ_T,vraie + 180°"},
                        {"name": "orrery_terre", "shaft": "orrery_earth", "part": "earth#prise", "xy": list(self.A),
                         "z": list(Z["prise"]), "law": "λ_T héliocentrique (32:32 vers orr_earth#prise)"}]
        self.budget_z = [{"plan": k, "z": list(v)} for k, v in Z.items()]

    # ---------------------------------------------------------------- lois
    def bodies(self, L, LT):
        LT = np.atleast_1d(np.asarray(LT, float))
        arm, crank, fol = self.part("bras_rainure"), self.part("manivelle"), self.part("suiveur")
        Q, C, O = (np.array(p["motion"]["pivot"]) for p in (arm, crank, fol))
        A = np.array(self.part("plateau_soleil")["motion"]["pivot"])
        th_a = F.theta_of(LT)
        P = LW.ray_circle(Q, th_a, C, crank["pin_at"][0])
        th_c = LW.angle_to(C, P)
        th_f = LW.angle_to(O, P)
        M, _ = LW.oldham_middle(O, th_f, A)
        z = np.zeros_like(LT)
        return {"arm": (z + Q[0], z + Q[1], th_a), "pin": (P[:, 0], P[:, 1], th_c), "crank": (z + C[0], z + C[1], th_c),
                "follower": (z + O[0], z + O[1], th_f), "oldham": (M[:, 0], M[:, 1], th_f),
                "sun": (z + A[0], z + A[1], th_f)}

    def outputs_mech(self, L, LT):
        b = self.bodies(L, LT)
        helio = F.lon_of_theta(b["sun"][2])
        return {"helio": helio, "sun": helio + math.pi, "phi_t": F.lon_of_theta(b["crank"][2])}

    def outputs_closed(self, L, LT):
        e, w = self.el["e"], self.el["varpi"]
        helio = LW.equant_true_lon(LT, e, w)
        return {"helio": helio, "sun": helio + math.pi, "phi_t": LW.equant_phi_c(LT, e, w)}

    def transmissions(self, L, LT):
        b = self.bodies(L, LT)
        P = np.stack(b["pin"][:2], axis=-1)
        return {"goupille←bras_rainure": LW.transmission_angle(b["arm"][2], P, self.C),
                "goupille→suiveur": LW.transmission_angle(b["follower"][2], P, self.O)}


def build(p="earth"):
    return EarthMaster()
