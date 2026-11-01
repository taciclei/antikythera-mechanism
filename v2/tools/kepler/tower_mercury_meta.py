"""Tour de Mercure (suite) : calages, cinématique (boucle fermée du résolveur), sorties, contrôles propres au RK.

Fonctions importées comme méthodes de MercuryTower (self = la tour). La cinématique part des pièces : nombres de
dents (pièces), pivots (géométrie de la tour), rayon du maneton (R_y), rayon primitif du pignon (ρ_p).
"""
import math

import numpy as np

import frame as F
import laws as LW

TEETH_KEYS = ("roue_L", "s1", "p1", "p2", "s2", "renvoi_E", "fou_P", "roue_PE", "roue_manivelle", "roue_SE",
              "pignon", "roue_T", "fou_T", "roue_ST", "W0", "fou", "W2")


def _beta(p, q):
    v = np.asarray(q, float) - np.asarray(p, float)
    return math.atan2(v[1], v[0])


def _teeth(self):
    try:
        return {k: self.part(k)["gear"]["teeth"] for k in TEETH_KEYS}
    except KeyError:
        import tower_mercury as TM
        return {"roue_L": TM.N, "s1": TM.N, "p1": TM.Z_P, "p2": TM.Z_P, "s2": TM.N, "renvoi_E": TM.Z_Y,
                "fou_P": TM.Z_IP, "roue_PE": TM.Z_Y, "roue_manivelle": TM.N, "roue_SE": TM.N, "pignon": TM.Z_PIN,
                "roue_T": TM.Z_G, "fou_T": TM.Z_IT, "roue_ST": TM.Z_G, "W0": self.z0, "fou": self.zi, "W2": self.z0}


def _s2_from_diff(self, th_s1, th_c, T):
    """Planétaire s2 imposé par le différentiel (satellites par paires) pour s1 et le porte-satellites donnés."""
    th_p1 = LW.mesh_theta(th_s1, T["s1"], th_c + self.alpha1, T["p1"])
    th_p2 = LW.mesh_theta(th_p1, T["p1"], th_c + self.alpha12, T["p2"])
    return LW.mesh_theta(th_p2, T["p2"], th_c + self.alpha2 + math.pi, T["s2"]), th_p1, th_p2


def _carrier_from_yoke(self, th_s2, rho_p, R_y):
    """Porte-satellites imposé par la coulisse : maneton → déplacement x_s (le long de tt) → pignon θ_c = −x_s/ρ_p."""
    pin = self.B + R_y * np.stack([np.cos(th_s2 + self.k_pin), np.sin(th_s2 + self.k_pin)], axis=-1)
    x_s = (pin - self.B) @ self.tt
    return -x_s / rho_p, x_s, pin


def solve(self, L, T=None, rho_p=None, R_y=None):
    """Boucle fermée du résolveur (Newton, laws.newton_loop) : θ_s2 tel que le différentiel et la coulisse
    s'accordent. Retour : dict des angles et positions du résolveur."""
    T = T or _teeth(self)
    rho_p = self.rho_p if rho_p is None else rho_p
    R_y = self.R_y if R_y is None else R_y
    L = np.atleast_1d(np.asarray(L, float))
    th_l = F.theta_of(L)
    th_s1 = LW.mesh_theta(th_l, T["roue_L"], _beta(self.A, self.B), T["s1"])

    def resid(x):
        th_c = _carrier_from_yoke(self, x, rho_p, R_y)[0]
        return x - _s2_from_diff(self, th_s1, th_c, T)[0]

    x0 = _s2_from_diff(self, th_s1, np.zeros_like(L), T)[0]
    th_s2, res = LW.newton_loop(resid, x0)
    th_c, x_s, pin = _carrier_from_yoke(self, th_s2, rho_p, R_y)
    _, th_p1, th_p2 = _s2_from_diff(self, th_s1, th_c, T)
    return {"th_l": th_l, "th_s1": th_s1, "th_s2": th_s2, "th_c": th_c, "x_s": x_s, "pin": pin, "th_p1": th_p1,
            "th_p2": th_p2, "loop_residual_rad": res}


def calibrate(self):
    """Calages d'assemblage (constantes) : phase du maneton (E = 0 au périhélie), phase de la crémaillère.

    θ_s2 = K0 − L + 2θ_c (différentiel) ; on pose E = −θ_s2 − ψ0, ψ0 = ϖ − K0, et le maneton à k_pin =
    angle(t) + ψ0 − π/2 : alors 2θ_c = −e·sin E et M = E − e sin E (démonstration dans study/kepler.md § 10)."""
    T = _teeth(self)
    self.k_pin = 0.0
    th_s1 = LW.mesh_theta(F.theta_of(0.0), T["roue_L"], _beta(self.A, self.B), T["s1"])
    K0 = float(_s2_from_diff(self, th_s1, 0.0, T)[0])
    self.K0, self.psi0 = K0, self.el["varpi"] - K0
    t = -self.tt
    self.k_pin = math.atan2(t[1], t[0]) + self.psi0 - math.pi / 2
    pitch = math.pi * 0.5
    th_n = self.th_s + math.pi / 2
    self.rack_x0 = float(-self.rho_p * (0.0 - th_n) - pitch / 2)
    self.k_pe = self.k_se = self.k_b2 = 0.0


def set_keys(self):
    """Calages des moyeux sur leurs arbres : bras 1 à ϖ + E, excentrique à ϖ − E, bras 2 à φ_C,T + 180°."""
    L = np.array([0.3, 1.7, 4.1])
    LT = np.array([2.2, 0.4, 5.0])
    r = _raw(self, L, LT)
    E = LW.kepler_E(L - self.el["varpi"], self.e)
    phit = LW.equant_phi_c(LT, self.elt["e"], self.elt["varpi"])
    w = self.el["varpi"]
    self.k_pe = float(F.wrap(F.theta_of(w + E) - r["th_pe"])[0])
    self.k_se = float(F.wrap(F.theta_of(w - E) - r["th_se"])[0])
    r = _raw(self, L, LT)
    self.k_b2 = float(F.wrap(F.theta_of(phit + math.pi) - r["th_w2"])[0])


def _raw(self, L, LT):
    """Cinématique complète (tableaux (S,)) à partir des pièces."""
    T = _teeth(self)
    L, LT = np.atleast_1d(np.asarray(L, float)), np.atleast_1d(np.asarray(LT, float))
    A, B, I, D, CT = self.A, self.B, self.I, self.D, self.CT
    rk = solve(self, L, T)
    th_s2 = rk["th_s2"]
    th_fp = LW.mesh_theta(th_s2, T["renvoi_E"], _beta(B, I), T["fou_P"])
    th_pe = LW.mesh_theta(th_fp, T["fou_P"], _beta(I, A), T["roue_PE"])
    th_se = LW.mesh_theta(th_s2, T["roue_manivelle"], _beta(B, A), T["roue_SE"])
    # Terre
    th_at = F.theta_of(LT)
    pin_t = LW.ray_circle(A, th_at, CT, self.rho_t)
    th_ct = th_at + F.wrap(LW.angle_to(CT, pin_t) - th_at)   # continu (pas de saut de 2π)
    th_it = LW.mesh_theta(th_ct, T["roue_T"], _beta(CT, D), T["fou_T"])
    th_st = LW.mesh_theta(th_it, T["fou_T"], _beta(D, A), T["roue_ST"])
    # module : excentrique (SE) → pivot P1' ; bras 1 (PE, par Oldham) ; W0 (S_T, par Oldham) ; chaîne
    th_pe_hub = th_pe + self.k_pe
    th_se_e = th_se + self.k_se
    P1p = A + self.eps * np.stack([np.cos(th_se_e), np.sin(th_se_e)], axis=-1)
    th_b1 = th_pe_hub
    u1 = np.stack([np.cos(th_b1), np.sin(th_b1)], axis=-1)
    th_w0 = th_st
    th_fou = LW.mesh_theta(th_w0, T["W0"], th_b1, T["fou"])
    th_w2 = LW.mesh_theta(th_fou, T["fou"], th_b1, T["W2"])
    Pf = P1p + self.r_fou * u1
    T1 = P1p + self.A1 * u1
    th_b2 = th_w2 + self.k_b2
    Gp = T1 + self.A2 * np.stack([np.cos(th_b2), np.sin(th_b2)], axis=-1)
    th_ff = LW.angle_to(self.Fp, T1)
    th_fo = LW.angle_to(self.O, Gp)
    out = dict(rk)
    out.update(th_fp=th_fp, th_pe=th_pe, th_se=th_se, th_at=th_at, pin_t=pin_t, th_ct=th_ct, th_it=th_it,
               th_st=th_st, th_pe_hub=th_pe_hub, th_se_e=th_se_e, P1p=P1p, th_b1=th_b1, th_w0=th_w0, th_fou=th_fou,
               th_w2=th_w2, Pf=Pf, T1=T1, th_b2=th_b2, G=Gp, th_ff=th_ff, th_fo=th_fo)
    return out


def bodies(self, L, LT):
    r = _raw(self, L, LT)
    L = np.atleast_1d(np.asarray(L, float))
    z = np.zeros_like(L)
    A, B = self.A, self.B
    c = lambda p, th: (z + p[0], z + p[1], th)  # noqa: E731
    xy = lambda q, th: (q[..., 0] + z, q[..., 1] + z, th)  # noqa: E731
    d = self.d_sat
    p1 = B + d * np.stack([np.cos(r["th_c"] + self.alpha1), np.sin(r["th_c"] + self.alpha1)], axis=-1)
    p2 = B + d * np.stack([np.cos(r["th_c"] + self.alpha2), np.sin(r["th_c"] + self.alpha2)], axis=-1)
    so = B + r["x_s"][..., None] * self.tt
    Mw, _ = LW.oldham_middle(A, r["th_st"], r["P1p"])
    Mb, _ = LW.oldham_middle(A, r["th_pe_hub"], r["P1p"])
    Mf, _ = LW.oldham_middle(A, r["th_ff"], self.Fp)
    Mo, _ = LW.oldham_middle(A, r["th_fo"], self.O)
    return {"arm_t": c(A, r["th_at"]), "pin_t": xy(r["pin_t"], r["th_ct"]), "crank_t": c(self.CT, r["th_ct"]),
            "idler_t": c(self.D, r["th_it"]), "st": c(A, r["th_st"]), "l": c(A, r["th_l"]),
            "s1": c(B, r["th_s1"]), "p1": xy(p1, r["th_p1"]), "p2": xy(p2, r["th_p2"]), "carrier": c(B, r["th_c"]),
            "s2m": c(B, r["th_s2"]), "crankpin": xy(r["pin"], r["th_s2"]), "idler_p": c(self.I, r["th_fp"]), "pe": c(A, r["th_pe"]),
            "se": c(A, r["th_se"]), "slider": xy(so, z + self.th_s), "pe_hub": c(A, r["th_pe_hub"]),
            "se_e": c(A, r["th_se_e"]), "old_w": xy(Mw, r["th_st"]), "w0": xy(r["P1p"], r["th_w0"]),
            "b1": xy(r["P1p"], r["th_b1"]), "old_b": xy(Mb, r["th_pe_hub"]), "fou": xy(r["Pf"], r["th_fou"]),
            "w2": xy(r["T1"], r["th_w2"]), "b2": xy(r["T1"], r["th_b2"]), "g": xy(r["G"], r["th_b2"]),
            "h": c(A, r["th_ff"]), "fol_f": c(self.Fp, r["th_ff"]), "old_f": xy(Mf, r["th_ff"]),
            "fol_o": c(self.O, r["th_fo"]), "old_o": xy(Mo, r["th_fo"]), "geo": c(A, r["th_fo"])}


def outputs_mech(self, L, LT):
    r = _raw(self, L, LT)
    lon = F.lon_of_theta
    return {"geo": lon(r["th_fo"]), "helio": lon(r["th_ff"]), "phi_t": lon(r["th_st"] + self.k_st_lon),
            "E": -r["th_s2"] - self.psi0, "bras_planete": lon(r["th_b1"]), "excentrique": lon(r["th_se_e"]),
            "bras_soleil": lon(r["th_b2"])}


def outputs_closed(self, L, LT):
    el, elt = self.el, self.elt
    L, LT = np.atleast_1d(np.asarray(L, float)), np.atleast_1d(np.asarray(LT, float))
    E = LW.kepler_E(L - el["varpi"], el["e"])
    pt = LW.equant_phi_c(LT, elt["e"], elt["varpi"])
    xp = LW.ellipse_arms(E, el["a"], el["e"], el["varpi"])
    xt = LW.equant_pos(pt, elt["a"], elt["e"], elt["varpi"])
    return {"geo": F.lon_of_vec(xp - xt), "helio": LW.kepler_true_lon(L, el["e"], el["varpi"]), "phi_t": pt,
            "E": E, "bras_planete": el["varpi"] + E, "excentrique": el["varpi"] - E, "bras_soleil": pt + math.pi}


def identity(self, L, LT):
    """(G − O) des pièces et s·(X_p − X_T) en forme fermée (Kepler exact pour Mercure, équant pour la Terre)."""
    r = _raw(self, L, LT)
    c = outputs_closed(self, L, LT)
    el, elt = self.el, self.elt
    xp = LW.ellipse_arms(c["E"], el["a"], el["e"], el["varpi"])
    xt = LW.equant_pos(c["phi_t"], elt["a"], elt["e"], elt["varpi"])
    return r["G"] - self.O, self.s * (xp - xt)


def transmissions(self, L, LT):
    r = _raw(self, L, LT)
    return {"goupille_T←bras_T": LW.transmission_angle(r["th_at"], r["pin_t"], self.CT)}


def extra_checks(self, L, LT):
    """Contrôles propres au résolveur (tous les états donnés) :
    - résidu de la boucle fermée (Newton) ;
    - dM/dE mesuré sur le mécanisme (différences finies de L autour de chaque état, M = L − ϖ, E = sortie
      mécanique) contre 1 − e cos E : minimum > 0 (pas de point mort) et écart ;
    - rapport R_y/ρ_p = e/2 des pièces (le porte-satellites vaut la demi-somme) ;
    - porte-satellites : angle = −(e/2)·sin E (forme fermée) ;
    - course de la coulisse (|x_s| ≤ R_y) et du pignon (±e/2 rad)."""
    L = np.atleast_1d(np.asarray(L, float))
    T = _teeth(self)
    rk = solve(self, L, T)
    h = 1e-6
    Ep = -solve(self, L + h, T)["th_s2"]
    Em = -solve(self, L - h, T)["th_s2"]
    dEdM = (Ep - Em) / (2 * h)
    E = -rk["th_s2"] - self.psi0
    dMdE = 1.0 / dEdM
    e = self.e
    ratio = self.R_y / self.rho_p
    car_err = float(np.abs(F.wrap(rk["th_c"] + 0.5 * e * np.sin(E))).max())
    res = {"loop_residual_rad": rk["loop_residual_rad"], "dMdE_min": float(dMdE.min()), "dMdE_max": float(dMdE.max()),
           "dMdE_vs_1_minus_ecosE": float(np.abs(dMdE - (1 - e * np.cos(E))).max()),
           "Ry_over_rho_p": ratio, "e_over_2": e / 2, "carrier_vs_closed_rad": car_err,
           "slider_travel_mm": float(np.abs(rk["x_s"]).max()), "R_y_mm": self.R_y,
           "carrier_swing_deg": float(np.degrees(np.abs(rk["th_c"]).max()))}
    res["ok"] = (res["loop_residual_rad"] <= 1e-12 and res["dMdE_min"] > 0.5
                 and res["dMdE_vs_1_minus_ecosE"] <= 1e-6 and abs(ratio - e / 2) <= 1e-12 and car_err <= 1e-9
                 and res["slider_travel_mm"] <= self.R_y + 1e-12)
    return res


from tower_mercury_meta2 import contacts, meta  # noqa: E402,F401
