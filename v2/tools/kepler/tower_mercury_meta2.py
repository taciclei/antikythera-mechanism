"""Tour de Mercure (fin) : contacts voulus, overrides d'architecture, paramètres, entrées/sorties, poses de repos."""
import math

import numpy as np

import frame as F
import kparts as PT
import tower_mercury as TM
import tower_mercury_mod as MD


def contacts(self):
    n, A = self.name, self.A
    FIT = PT.FIT
    # E3 : copie de l'UAK Terre, renvoi S_T
    self.pin_slot("goupille_T", "bras_T", driver="slot")
    self.fixed("goupille_T", "manivelle_T", "goupille chassée")
    self.fixed("goupille_T", "roue_T", "même corps (la goupille affleure sous la roue)")
    self.fixed("manivelle_T", "roue_T", "roue vissée sur la manivelle")
    self.bearing("manivelle_T", "couronne_T", TM.RD_T, TM.RD_T + FIT)
    self.fixed("piliers", "levre_T_bas", "vissés")
    self.fixed("levre_T_bas", "couronne_T", "vissée")
    self.fixed("levre_T_haut", "couronne_T", "vissée")
    self.thrust("manivelle_T", "levre_T_bas", "-", self.lip_lo_in, TM.RD_T, "lèvre vissée sous la couronne")
    self.thrust("manivelle_T", "levre_T_haut", "+", self.lip_hi_in, TM.RD_T, "lèvre en arc vissée sur la couronne",
                sector=self.lip_sector)
    self.mesh("roue_T", "fou_T")
    self.mesh("fou_T", "roue_ST")
    self.bearing("axe_fou_T", "fou_T", TM.STUD, TM.STUD + FIT)
    self.link_arch("bras_T", "axe_%s#haut" % n, "fixed", r_shaft=4.0, r_bore=4.0)
    self.link_arch("arbre_L", "axe_%s#haut" % n, "bearing", r_shaft=2.0, r_bore=2.05,
                   guide_z=(155.0, TM.Z["a"][1]))                          # L guidé dans Y jusqu'au bout de Y
    self.fixed("arbre_L", "roue_L", "calée")
    # résolveur
    self.mesh("roue_L", "s1")
    self.bearing("arbre_B", "s1", TM.ARB_B, TM.ARB_B + PT.FIT_FINE)
    self.mesh("s1", "p1")
    self.mesh("p1", "p2")
    self.mesh("p2", "s2")
    for k in ("p1", "p2"):
        self.bearing("goujon_" + k, k, TM.STUD, TM.STUD + FIT, shaft_at=self.part("goujon_" + k)["stud_at"])
        self.fixed("goujon_" + k, "pignon", "goujon chassé dans le bras du porte-satellites")
        self.fixed("goujon_" + k, "flasque", "goujon chassé dans le flasque")
    # porte-satellites sur deux paliers : flasque sur l'axe fixe B, pignon sur le manchon s2 ; alésages repris en ligne
    # après assemblage (COAX_LINE), ajustements de précision
    self.bearing("arbre_B", "flasque", TM.ARB_B, TM.ARB_B + PT.FIT_FINE, coax=PT.COAX_LINE)
    self.bearing("arbre_B", "manchon_s2", TM.ARB_B, TM.ARB_B + PT.FIT_FINE)    # précision : porte-à-faux du maneton
    for k in ("renvoi_E", "s2"):
        self.fixed("manchon_s2", k, "calée sur le manchon")
    self.fixed("manchon_s2", "roue_manivelle", "même corps (roue taillée au bout du manchon)")
    self.fixed("maneton", "roue_manivelle", "maneton chassé")
    self.fixed("maneton", "manchon_s2", "même corps (membre s2)")
    self.bearing("manchon_s2", "pignon", TM.SLV, TM.SLV + PT.FIT_FINE, coax=PT.COAX_LINE)
    self.mesh("renvoi_E", "fou_P")
    self.mesh("fou_P", "roue_PE")
    self.bearing("axe_fou_P", "fou_P", TM.STUD, TM.STUD + PT.FIT_FINE)
    self.mesh("roue_manivelle", "roue_SE")
    self.rack_mesh("pignon", "cremaillere")
    self.pin_slot("goujon_g1", "coulisse", slot=1, driver="slot")      # guidage de la coulisse (plan c5)
    self.pin_slot("goujon_g2", "coulisse", slot=2, driver="slot")
    r_in, r_out = self.guide_ring
    for g in ("g1", "g2"):                                             # goujons épaulés : la plaque entre collet et tête
        self.fixed("goujon_" + g, "collet_" + g, "même corps (épaulement tourné sur le goujon)")
        self.fixed("goujon_" + g, "tete_" + g, "tête vissée sur le goujon")
        self.thrust("collet_" + g, "coulisse", "+", r_in, r_out, "collet sous la plaque de la coulisse")
        self.thrust("tete_" + g, "coulisse", "-", r_in, r_out, "tête au-dessus de la plaque de la coulisse")
    self.fixed("cremaillere", "montant", "vissés")
    self.fixed("montant", "coulisse", "vissés")
    self.pin_slot("maneton", "coulisse", slot=0, driver="pin")
    # nid coaxial en A
    self.fixed("roue_PE", "tube_PE", "calée")
    self.fixed("roue_SE", "tube_SE", "calée")
    self.fixed("roue_ST", "tube_ST", "calée")
    self.fixed("prise", "tube_H", "calée")
    self.bearing("tube_PE", "tube_SE", TM.R_PE, TM.R_PE + FIT)
    self.bearing("tube_PE", "roue_SE", TM.R_PE, TM.R_PE + FIT)
    self.bearing("tube_SE", "tube_ST", TM.R_SE, TM.R_SE + FIT)
    self.bearing("tube_SE", "roue_ST", TM.R_SE, TM.R_SE + FIT)
    self.bearing("tube_ST", "tube_H", TM.R_ST, TM.R_ST + FIT)
    self.bearing("tube_ST", "moyeu_H", TM.R_ST, TM.R_ST + FIT)
    # module
    self.bearing("tube_H", "bossage_F", TM.R_H, TM.R_H + FIT, bore_at=tuple(A - self.Fp))
    self.bearing("tube_H", "palier_H", TM.R_H, TM.R_H + FIT)
    self.bearing("bossage_F", "suiveur_F", self.r_boss, self.r_boss + FIT)
    self.oldham("moyeu_H", "oldham_F", "suiveur_F")
    self.fixed("moyeu_H", "tube_H", "brasé")
    self.fixed("moyeu_ST", "tube_ST", "brasé")
    self.bearing("tube_SE", "moyeu_ST", TM.R_SE, TM.R_SE + FIT)
    self.oldham("moyeu_ST", "oldham_W", "moyeu_W0")
    self.fixed("excentrique", "tube_SE", "même corps (excentrique tourné au bout du tube SE)")
    self.bearing("tube_PE", "excentrique", TM.R_PE, TM.R_PE + FIT)
    # bras 1 porté par le corps SE (nid) : manchon sur l'excentrique, sur toute sa longueur, palier de précision
    self.bearing("excentrique", "manchon_b1", MD.R_E, MD.SLV_B1[0], shaft_at=(self.eps, 0.0))
    self.fixed("manchon_b1", "bras1", "manchon brasé dans le bras 1 (alésé après brasage)")
    self.bearing("manchon_b1", "W0", MD.SLV_B1[1], MD.SLV_B1[1] + FIT)
    self.bearing("manchon_b1", "moyeu_W0", MD.SLV_B1[1], MD.SLV_B1[1] + FIT)
    self.fixed("moyeu_W0", "W0", "même corps (roue à collerette)")
    self.oldham("moyeu_PE", "oldham_B", "bras1")
    self.fixed("moyeu_PE", "tube_PE", "calé")
    self.mesh("W0", "fou")
    self.mesh("fou", "W2")
    self.bearing("goujon_fou", "fou", MD.FOU_STUD, MD.FOU_STUD + FIT, shaft_at=(self.r_fou, 0.0))
    self.fixed("goujon_fou", "bras1", "goujon chassé")
    self.fixed("W2", "arbre_W2", "calée")
    # bras 1, colonne, pont et bossage de bout brasés ensemble, puis les trois alésages de l'arbre de W2 repris en une
    # passe (alésage en ligne) : coaxialité de l'usinage (COAX_LINE), comptée dans le jeu par support.py
    for k in ("pont_W2", "bras1", "bossage_b1"):
        self.bearing("arbre_W2", k, MD.W2_ARB_R, MD.W2_BORE, bore_at=(self.A1, 0.0), coax=PT.COAX_LINE)
    self.fixed("colonne_b1", "bras1", "colonne brasée (alésages de W2 repris en ligne après brasage)")
    self.fixed("colonne_b1", "pont_W2", "colonne brasée (alésages de W2 repris en ligne après brasage)")
    self.fixed("bossage_b1", "bras1", "bossage brasé dans le bras 1 (alésages de W2 repris en ligne après brasage)")
    self.fixed("bras2", "arbre_W2", "calé (φ_C,T + 180°)")
    self.pin_slot("arbre_W2", "suiveur_F", driver="pin")
    self.fixed("goupille_G", "bras2", "goupille chassée")
    self.pin_slot("goupille_G", "suiveur_O", driver="pin")
    self.bearing("bossage_O", "suiveur_O", self.r_bo, self.r_bo + FIT, shaft_at=tuple(self.O - A))
    self.oldham("collerette_geo", "oldham_O", "suiveur_O")
    self.link_arch("collerette_geo", "geo_%s#z0" % n, "fixed", r_shaft=MD.GEO_R, r_bore=MD.GEO_R)
    self.link_arch("bossage_O", "geo_%s#z0" % n, "bearing", r_shaft=MD.GEO_R, r_bore=MD.GEO_R + FIT)
    self.mesh("prise", "orr_%s#prise" % n)
    for pid, plate in (("piliers", "platine_P3"), ("arbre_B", "platine_P3"), ("axe_fou_T", "platine_P3"),
                       ("axe_fou_P", "platine_P3"), ("goujon_g1", "platine_P3"), ("goujon_g2", "platine_P3"),
                       ("bossage_F", "platine_P2"), ("bossage_O", "platine_P1"), ("palier_H", "platine_P2")):
        self.part(pid)["links"].append(plate)
    # overrides : Y finit au plan a ; roue de prise remplacée (même centre A : partenaire inchangé à 23 mm) ;
    # geo_mercury#z0 commence à la collerette
    self.override("axe_%s#haut" % n, z=[155.0, TM.Z["a"][1]])
    self.override("orr_%s#prise_axe" % n, remove=True, replaced_by="%s#prise" % n)
    self.override("geo_%s#z0" % n, z=[self.part("collerette_geo")["z"][0], 258.5])


def rack_mesh(self, pinion, rack):
    """Crémaillère et pignon : ligne primitive de la crémaillère à ρ_p du centre du pignon, roulement sans glissement
    et calage dent/creux (contrôlés par check_laws, contact « rack_mesh »)."""
    self.contacts.append({"type": "rack_mesh", "pinion": self._full(pinion), "rack": self._full(rack)})
    self._link(pinion, rack)


def meta(self):
    n, el, elt = self.name, self.el, self.elt
    v = lambda a: [round(float(x), 9) for x in a]  # noqa: E731
    self.params = {
        "e": self.e, "a_au": el["a"], "b_au": self.b_ax, "varpi_deg": math.degrees(el["varpi"]),
        "e_T": elt["e"], "varpi_T_deg": math.degrees(elt["varpi"]), "rho_T_mm": TM.RHO_T,
        "A": v(self.A), "B_resolver": v(self.B), "D_idler_T": v(self.D), "I_idler_E": v(self.I), "C_T_uak": v(self.CT),
        "teeth_m05": {"roue_L": TM.N, "s1": TM.N, "s2": TM.N, "satellites": TM.Z_P, "renvoi_E/roue_PE": TM.Z_Y,
                      "fou_P": TM.Z_IP, "roue_manivelle/roue_SE": TM.N, "pignon": TM.Z_PIN,
                      "roue_T/roue_ST": TM.Z_G, "fou_T": TM.Z_IT, "prise": 46},
        "rho_p_mm": self.rho_p, "R_y_mm": self.R_y, "R_y_over_rho_p": self.R_y / self.rho_p,
        "carrier_law": "c = (s1 + s2)/2 ; s1 = −M ; s2 = −E ; c = −(e/2) sin E = x_s/ρ_p (signe du repère)",
        "k_pin_rad": self.k_pin, "psi0_rad": self.psi0, "rack_x0_mm": self.rack_x0,
        "s_mm_per_au": self.s, "A1_mm": self.A1, "eps_mm": self.eps, "A2_mm": self.A2, "chain_teeth_m04":
            [self.z0, self.zi, self.z0], "F": v(self.Fp), "O": v(self.O), "oldham_F_offset_mm": self.d_f,
        "oldham_O_offset_mm": self.d_o, "oldhams": self.oldhams, "keys_rad": {"k_pe": self.k_pe, "k_se": self.k_se,
                                                                             "k_b2": self.k_b2},
        "module_block_r_mm": F.module_block_radius(n)}
    self.inputs = [{"shaft": "%s_L" % n, "item": "axe_%s#haut" % n, "xy": v(self.A), "law": "L (arbre intérieur)"},
                   {"shaft": "Y", "item": "axe_%s#haut" % n, "xy": v(self.A), "law": "LT (tube extérieur)"}]
    self.outputs = [
        {"name": "geo", "shaft": "%s_geo" % n, "item": "geo_%s#z0" % n, "part": "%s#collerette_geo" % n,
         "xy": v(self.A), "z": [self.part("collerette_geo")["z"][0], 258.5],
         "law": "λ_géo = longitude de G − O (suiveur O, Oldham O → A)"},
        {"name": "helio", "shaft": "orrery_%s" % n, "part": "%s#prise" % n, "xy": v(self.A),
         "z": list(self.part("prise")["z"]), "law": "λ_hélio exacte (suiveur F, Oldham, tube H) → orr_%s#prise" % n},
        {"name": "E", "shaft": "%s_E" % n, "part": "%s#roue_manivelle" % n, "xy": v(self.B),
         "law": "anomalie excentrique (membre s2 du résolveur, θ = −E − ψ0)"},
        {"name": "counter_arm", "shaft": "%s_counter_arm" % n, "part": "%s#tube_SE" % n, "xy": v(self.A),
         "law": "−E (engrènement direct 40:40, au lieu de l'inverseur conique de trains.json)"},
        {"name": "phi_t", "part": "%s#tube_ST" % n, "xy": v(self.A), "law": "φ_C,T (manivelle Terre, fou 1:1)"}]
    self.budget_z = [{"plan": p["id"].split("#")[1], "z": p["z"], "kind": p["kind"]}
                     for p in sorted(self.parts, key=lambda q: (q["z"][0], q["z"][1]))]
    st = F.state_from_jours(n, F.jours_2026()[0])
    poses = self.pose_all(st["L"], st["LT"])
    for p in self.parts:
        if p["motion"]["law"] != "fixed":
            x, y, _ = poses[p["id"]]
            p["motion"]["pivot"] = [float(x[0]), float(y[0])]


def k_st(self):
    """Constante φ_C,T − λ(roue S_T) (le renvoi 48–24–48 garde l'angle à une constante près)."""
    r = __import__("tower_mercury_meta")._raw(self, np.array([0.0]), np.array([0.0]))
    return float(F.wrap(r["th_st"] - r["th_ct"])[0])
