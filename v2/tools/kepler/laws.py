"""Lois exactes des tours de Kepler (numpy, vectorisées sur des tableaux d'états).

Deux familles :
- **lois mécaniques** (à partir de la géométrie des pièces : pivots, rayons, nombres de dents) : intersection de la
  rainure avec le cercle de la goupille, suiveurs, Oldham, chaîne de roues sur un bras ;
- **formes fermées de référence** (à partir des éléments astronomiques) : équant bissecté, positions, module.
Le contrôle § 6.1 compare les unes aux autres (1e-9 rad, 1e-9 mm).

Repère des longitudes : u(λ) = (sin λ, cos λ) (frame.u) ; un angle de pièce θ montre λ = π/2 − θ.
"""
import numpy as np

import frame as F


# ------------------------------------------------------------------ primitives mécaniques
def ray_circle(q, th, c, r):
    """Point P = q + t·(cos θ, sin θ), t > 0, sur le cercle (c, r) ; q, c (2,) ; θ (S,) → (S, 2).

    La rainure d'un bras pivoté en q (axe local +x) et la goupille d'une manivelle de rayon r pivotée en c :
    la goupille est le point de la rainure à distance r de c (racine positive, q intérieur au cercle)."""
    q, c = np.asarray(q, float), np.asarray(c, float)
    d = np.stack([np.cos(th), np.sin(th)], axis=-1)
    w = q - c
    b = (d * w).sum(-1)
    disc = b * b - ((w * w).sum() - r * r)
    if np.any(disc < 0):
        raise ValueError("la rainure ne rencontre pas le cercle de la goupille")
    t = -b + np.sqrt(disc)
    return q + t[..., None] * d


def angle_to(p, pin):
    """θ d'un suiveur pivoté en p dont la rainure (axe local +x) passe par la goupille pin (S, 2)."""
    v = np.asarray(pin, float) - np.asarray(p, float)
    return np.arctan2(v[..., 1], v[..., 0])


def oldham_middle(c1, th1, c2):
    """Centre du disque intermédiaire d'un Oldham : sur la rainure de l'arbre 1 (direction θ1 par c1) et sur la
    rainure perpendiculaire de l'arbre 2 (par c2) : M = c1 + ((c2 − c1)·u1) u1 ; son angle vaut θ1."""
    c1, c2 = np.asarray(c1, float), np.asarray(c2, float)
    u1 = np.stack([np.cos(th1), np.sin(th1)], axis=-1)
    t = ((c2 - c1) * u1).sum(-1)
    return c1 + t[..., None] * u1, t


def chain_end_angle(th_arm, th_first, teeth):
    """Angle absolu de la dernière roue d'une chaîne de roues extérieures portée par un bras.

    teeth = [z0 (roue au pivot du bras, angle absolu th_first), z1 (fou), …, zn (roue du bout)].
    Relativement au bras, chaque engrènement extérieur inverse le sens et multiplie par z_k/z_{k+1}."""
    rel = np.asarray(th_first, float) - np.asarray(th_arm, float)
    for a, b in zip(teeth[:-1], teeth[1:]):
        rel = -rel * a / b
    return np.asarray(th_arm, float) + rel


def chain_angles(th_arm, th_first, teeth):
    """Angles absolus de toutes les roues de la chaîne (liste)."""
    rel = np.asarray(th_first, float) - np.asarray(th_arm, float)
    out = [np.asarray(th_first, float)]
    for a, b in zip(teeth[:-1], teeth[1:]):
        rel = -rel * a / b
        out.append(np.asarray(th_arm, float) + rel)
    return out


def mesh_theta(th_a, za, beta, zb):
    """Angle de la roue B (zb dents) engrenée extérieurement sur A (za dents, angle th_a), β = direction A → B.

    Dent 0 de chaque roue sur son axe local +x. Roulement sans glissement et calage « dent de A dans un creux de B »
    sur la ligne des centres : θ_B = β + π − π/zb − (za/zb)(θ_A − β) (modulo le pas 2π/zb)."""
    return beta + np.pi - np.pi / zb - (za / zb) * (np.asarray(th_a, float) - beta)


def mesh_phase_error(th_a, za, th_b, zb, beta):
    """Écart (rad, au pas de B près) au calage dent/creux : 0 si les dentures s'engrènent."""
    pitch = 2 * np.pi / zb
    d = np.asarray(th_b, float) - mesh_theta(th_a, za, beta, zb)
    return np.abs((d + pitch / 2) % pitch - pitch / 2)


def rot(v, th):
    """Vecteur local v (2,) tourné de θ (S,) → (S, 2)."""
    c, s = np.cos(th), np.sin(th)
    return np.stack([c * v[0] - s * v[1], s * v[0] + c * v[1]], axis=-1)


# ------------------------------------------------------------------ formes fermées (éléments astronomiques)
def equant_phi_c(L, e, varpi):
    """Équant bissecté : angle autour du centre C de la goupille, φ_C = L + asin(e·sin(L − ϖ))."""
    L = np.asarray(L, float)
    return L + np.arcsin(e * np.sin(L - varpi))


def equant_pos(phi_c, a, e, varpi):
    """Position héliocentrique (u.a., repère machine miroir) du modèle d'équant : a·(−e·u(ϖ) + u(φ_C))."""
    return a * (-e * F.u(varpi) + F.u(phi_c))


def equant_true_lon(L, e, varpi):
    """Longitude vue du foyer (Soleil) du modèle d'équant (forme fermée)."""
    return F.lon_of_vec(equant_pos(equant_phi_c(L, e, varpi), 1.0, e, varpi))


def centre_offset(a, e, varpi):
    """C − Soleil = −a·e·u(ϖ) (centre de l'orbite excentrique, côté aphélie)."""
    return -a * e * F.u(varpi)


def uak_points(Q, rho, e, varpi):
    """UAK à équant bissecté, Q donné : C = Q + eρ·u(ϖ), O = Q + 2eρ·u(ϖ) (O = foyer, vers le périhélie)."""
    Q = np.asarray(Q, float)
    w = e * rho * F.u(varpi)
    return Q, Q + w, Q + 2 * w


def module_G_minus_O(phi_p, phi_t, s, el_p, el_t):
    """Forme fermée du module : G − O = s·(X_p − X_T) (mm, repère machine)."""
    xp = equant_pos(phi_p, el_p["a"], el_p["e"], el_p["varpi"])
    xt = equant_pos(phi_t, el_t["a"], el_t["e"], el_t["varpi"])
    return s * (xp - xt)


def module_points(P1, s, el_p, el_t):
    """Points fixes du module (pivot P1 du bras 1) : O = P1 + s(C_T − C_p), F = P1 − s·C_p."""
    P1 = np.asarray(P1, float)
    cp = centre_offset(el_p["a"], el_p["e"], el_p["varpi"])
    ct = centre_offset(el_t["a"], el_t["e"], el_t["varpi"])
    return P1 + s * (ct - cp), P1 - s * cp


def kepler_E(M, e, iterations=30):
    """Anomalie excentrique (Newton), vectorisée ; pour les tours RK."""
    M = np.asarray(M, float)
    E = M + e * np.sin(M)
    for _ in range(iterations):
        E = E - (E - e * np.sin(E) - M) / (1.0 - e * np.cos(E))
    return E


def transmission_angle(slot_dir_th, pin, driven_pivot):
    """Angle de transmission (rad) d'une goupille menée par une rainure : angle entre la direction de la rainure
    et le rayon (goupille − pivot de la pièce menée) ; 0 = idéal, 90° = point mort."""
    v = np.asarray(pin, float) - np.asarray(driven_pivot, float)
    a = np.arctan2(v[..., 1], v[..., 0]) - slot_dir_th
    a = np.abs(F.wrap(a))
    return np.minimum(a, np.pi - a)


# ------------------------------------------------------------------ équant + épicyclet (EQE, Mars ; ajout tour_mars)
def eqe_epicyclet_lon(L, varpi):
    """Angle absolu (longitude) de l'épicyclet correcteur : 3L − 2ϖ (couple 3:1 sur l'arbre de L, ϖ figé)."""
    return 3.0 * np.asarray(L, float) - 2.0 * varpi


def eqe_pos(L, a, e, varpi):
    """Position héliocentrique (u.a., repère machine miroir) du modèle EQE (mechanisms.md § 1.2 c) :
    X = C + a(1 − e²/4)·u(φ_C) + (a e²/4)·u(3L − 2ϖ), C = −a e u(ϖ), φ_C = angle d'équant bissecté."""
    phi = equant_phi_c(L, e, varpi)
    k = e * e / 4.0
    return centre_offset(a, e, varpi) + a * (1.0 - k) * F.u(phi) + a * k * F.u(eqe_epicyclet_lon(L, varpi))


def eqe_true_lon(L, e, varpi):
    """Longitude héliocentrique (vue du foyer) du modèle EQE (forme fermée)."""
    return F.lon_of_vec(eqe_pos(L, 1.0, e, varpi))


def kepler_pos(L, a, e, varpi):
    """Position képlérienne exacte (u.a., repère machine miroir), M = L − ϖ (référence des tests EQE)."""
    E = kepler_E(np.asarray(L, float) - varpi, e)
    xp, yp = a * (np.cos(E) - e), a * np.sqrt(1.0 - e * e) * np.sin(E)
    return np.hypot(xp, yp)[..., None] * F.u(np.arctan2(yp, xp) + varpi)


# ------------------------------------------------------------------ résolveur de Kepler (tour de Mercure, RK)
def newton_loop(resid, x0, tol=1e-14, iterations=60, h=1e-6):
    """Boucle fermée résolue par Newton, vectorisée : x tel que resid(x) = 0 (tableaux (S,)).

    La dérivée est prise par différence centrée (pas h) ; la boucle s'arrête quand |resid| ≤ tol partout.
    Retour : (x, |resid| max). Une boucle mécanique bien posée (pas de point mort) converge en 3 à 6 pas."""
    x = np.array(x0, float, copy=True)
    for _ in range(iterations):
        r = resid(x)
        if float(np.abs(r).max()) <= tol:
            break
        d = (resid(x + h) - resid(x - h)) / (2 * h)
        if np.any(np.abs(d) < 1e-6):
            raise ValueError("boucle fermée : point mort (dérivée nulle)")
        x = x - r / d
    return x, float(np.abs(resid(x)).max())


def ellipse_arms(E, a, e, varpi):
    """Position képlérienne (u.a., repère machine miroir) par les deux bras contrarotatifs, à partir de E :
    X = −a·e·u(ϖ) + ((a + b)/2)·u(ϖ + E) + ((a − b)/2)·u(ϖ − E), b = a√(1 − e²)."""
    E = np.asarray(E, float)
    b = a * np.sqrt(1.0 - e * e)
    return -a * e * F.u(varpi) + 0.5 * (a + b) * F.u(varpi + E) + 0.5 * (a - b) * F.u(varpi - E)


def kepler_true_lon(L, e, varpi):
    """Longitude héliocentrique exacte (forme fermée) : ϖ + ν, tan(ν/2) = √((1+e)/(1−e))·tan(E/2)."""
    E = kepler_E(np.asarray(L, float) - varpi, e)
    nu = 2.0 * np.arctan2(np.sqrt(1.0 + e) * np.sin(E / 2.0), np.sqrt(1.0 - e) * np.cos(E / 2.0))
    return varpi + nu
