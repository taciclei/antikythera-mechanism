"""Pièces des tours de Kepler : schéma (contrat § 5) et constructeurs de formes (repère local, origine au pivot).

Une pièce est un dict prêt pour spec/kepler.json, sauf `shapes` gardées en tableaux numpy (geom2d) jusqu'à
l'export. Champs supplémentaires lus par verify.py :
- `slots` : rainures [{"a": [x, y], "b": [x, y], "hw": demi-largeur}] (repère local) ;
- `pin_r` : rayon d'une goupille (centrée à l'origine locale) ;
- `grooves` / `lugs` : rainures borgnes d'un moyeu d'Oldham et tenons du disque intermédiaire ;
- `bore` : rayon d'alésage ; `layers` : couches autorisées ; `fab` : cotes déclarées (largeur de bras…).
"""
import math

import numpy as np

import geom2d as G

PIN_R = 0.6          # goupille Ø 1,2
PIN_PLAY = 0.02      # jeu diamétral goupille/rainure
SLOT_MARGIN = 0.3    # marge aux extrémités des rainures
WALL = 0.8           # paroi minimale
FIT = 0.02           # jeu radial des paliers (alésage − arbre)
FIT_FINE = 0.005     # jeu radial d'un palier de précision (H6/g5 sur Ø 1 à 3 : 1 à 6 µm), là où un porte-à-faux l'exige
COAX_LINE = 0.003    # défaut de coaxialité de deux alésages de pièces assemblées puis alésées en ligne (IT5 sur Ø 1,5 : 4 µm)
THRUST_GAP = 0.02    # jeu d'une butée axiale (lèvre, collet, épaulement) de chaque côté : ébat total 0,04
ARM_HW = 1.5         # demi-largeur des bras (largeur 3 mm)
AX_GAP = 0.3         # jeu axial entre plans


def make(tower, name, kind, z, body, pivot, shapes, label, role="", layers=("E3.uak",), **extra):
    """Pièce du contrat. body : nom du corps rigide dans la tour (loi « <tour>:<corps> ») ou « fixed »."""
    law = "fixed" if body == "fixed" else "%s:%s" % (tower, body)
    d = {"id": "%s#%s" % (tower, name), "tower": tower, "kind": kind, "z": [float(z[0]), float(z[1])],
         "shapes": shapes, "motion": {"law": law, "pivot": [float(pivot[0]), float(pivot[1])]},
         "links": [], "label": label, "role": role, "layers": list(layers)}
    d.update(extra)
    return d


def body_of(part):
    law = part["motion"]["law"]
    return None if law == "fixed" else law.split(":", 1)[1]


# ------------------------------------------------------------------ formes
def ring_shape(r_out, r_in, c_in=(0.0, 0.0)):
    return G.shape(G.circle(r_out), [G.circle(r_in, c_in, solid=False)] if r_in > 0 else [])


def disc_shape(r, holes=()):
    """Disque r avec trous [(cx, cy, r)]."""
    return G.shape(G.circle(r), [G.circle(h[2], (h[0], h[1]), solid=False) for h in holes])


def slotted_arm_shape(r_hub, bore, length, hw, slot, slot_hw, r_tip=None, extra_holes=()):
    """Bras rainuré : moyeu r_hub (alésage bore), barre le long de +x jusqu'à length, rainure (x0, x1)."""
    x0, x1 = slot
    holes = ([G.circle(bore, solid=False)] if bore > 0 else []) + [G.stadium((x0, 0.0), (x1, 0.0), slot_hw)]
    holes += [G.circle(h[2], (h[0], h[1]), solid=False) for h in extra_holes]
    return arm_shape(G.arm_outline(r_hub, length, hw, r_tip), holes, length)


def crank_shape(r_hub, bore, length, hw, hole_r, r_tip=None, extra_holes=()):
    """Manivelle / bras : moyeu, barre, trou de goupille (ou d'arbre) au bout (length, 0)."""
    r_tip = max(hw, hole_r + WALL) if r_tip is None else r_tip
    holes = ([G.circle(bore, solid=False)] if bore > 0 else []) + [G.circle(hole_r, (length, 0.0), solid=False)]
    holes += [G.circle(h[2], (h[0], h[1]), solid=False) for h in extra_holes]
    return arm_shape(G.arm_outline(r_hub, length, hw, r_tip), holes, length)


def arm_shape(outer, holes, length, angle=0.0):
    """Forme d'un bras (contour de G.arm_outline) : `arm_axis` = (0, length), segment le long duquel verify.py
    MESURE la largeur de la barre sur le polygone (contrôle § 6.6 ; aucune largeur déclarée)."""
    sh = G.shape(outer, holes)
    sh["arm_axis"] = (0.0, float(length), float(angle))
    return sh


def place(sh, dx, dy, angle=0.0):
    """Forme tournée de `angle` puis déplacée de (dx, dy) dans le repère local de la pièce ; l'axe de mesure de la
    barre (`arm_axis`) suit (contrôle § 6.6 inchangé : largeur mesurée sur le polygone déplacé)."""
    c, s_ = math.cos(angle), math.sin(angle)
    R = np.array([[c, s_], [-s_, c]])
    out = G.shape(np.asarray(sh["outer"], float) @ R + [dx, dy], [np.asarray(h, float) @ R + [dx, dy]
                                                                 for h in sh["holes"]])
    ax = sh.get("arm_axis")
    if ax is not None:
        a0 = ax[2] if len(ax) > 2 else 0.0
        out["arm_axis"] = (float(ax[0]), float(ax[1]), float(a0 + angle), float(dx), float(dy))
    return out


def arm_width(sh, n=400):
    """Largeur minimale de la barre d'un bras, mesurée sur le contour extérieur : longueur de la corde
    perpendiculaire à l'axe local x qui contient l'axe (y = 0), pour x dans `arm_axis` (moyeu et bout compris :
    leurs cordes sont plus longues que la barre). None si la forme n'est pas un bras."""
    ax = sh.get("arm_axis")
    if ax is None:
        return None
    P = np.asarray(sh["outer"], float)
    if len(ax) > 3:                         # barre déplacée (place) : origine de son axe en (ax[3], ax[4])
        P = P - np.array([ax[3], ax[4]], float)
    a = ax[2] if len(ax) > 2 else 0.0
    P = P @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])   # repère de la barre
    Q = np.roll(P, -1, axis=0)
    best = np.inf
    for c in np.linspace(ax[0], ax[1], n):
        m = (P[:, 0] - c) * (Q[:, 0] - c) < 0
        if not m.any():
            continue
        t = (c - P[m, 0]) / (Q[m, 0] - P[m, 0])
        ys = np.sort(P[m, 1] + t * (Q[m, 1] - P[m, 1]))
        k = np.searchsorted(ys, 0.0)
        if k % 2 == 1:                      # y = 0 dans la matière : corde [ys[k−1], ys[k]]
            best = min(best, float(ys[k] - ys[k - 1]))
        else:                               # l'axe sort de la matière : largeur nulle
            best = 0.0
    return best


def is_disc(sh, tol=1e-3):
    """Contour extérieur circulaire (manivelle-plateau, disque) : pas de barre à mesurer."""
    P = np.asarray(sh["outer"], float)
    c = P.mean(axis=0)
    r = np.hypot(*(P - c).T)
    return float(np.ptp(r)) <= tol * max(1.0, float(r.max()))


ARM_KINDS = ("slotted_arm", "arm", "follower", "crank")


def gear_tip_r(teeth, m):
    return m * (teeth / 2.0 + 1.0)


def gear_part(tower, name, z, body, pivot, teeth, m, bore, label, role="", mesh_with=(), layers=("E2.mod",),
              holes=()):
    sh = disc_shape(gear_tip_r(teeth, m), [(0.0, 0.0, bore)] + list(holes))
    return make(tower, name, "gear", z, body, pivot, [sh], label, role, layers,
                gear={"teeth": int(teeth), "m": float(m), "mesh_with": list(mesh_with), "bore": float(bore)},
                bore=float(bore))


def pin_part(tower, name, z, body, pivot, label, role="", r=PIN_R, layers=("E3.uak",), kind="pin"):
    return make(tower, name, kind, z, body, pivot, [G.shape(G.circle(r))], label, role, layers, pin_r=float(r),
                fab={"pin_d": 2 * r})


def tube_part(tower, name, z, body, pivot, r_out, r_in, label, role="", layers=("E3.uak",), kind="tube"):
    sh = ring_shape(r_out, r_in) if r_in > 0 else G.shape(G.circle(r_out))
    return make(tower, name, kind, z, body, pivot, [sh], label, role, layers, bore=float(r_in),
                shaft_r=float(r_out))


def slot_record(x0, x1, hw):
    return {"a": [float(x0), 0.0], "b": [float(x1), 0.0], "hw": float(hw)}


def slot_extent(rmin, rmax, pin_r=PIN_R):
    """Rainure couvrant la course [rmin, rmax] de la goupille, marges SLOT_MARGIN comprises (centres x0, x1)."""
    return rmin - SLOT_MARGIN - 1e-3, rmax + SLOT_MARGIN + 1e-3


def slot_hw(pin_r=PIN_R):
    return pin_r + PIN_PLAY / 2.0


# ------------------------------------------------------------------ Oldham
def oldham_sizes(d, r_free_mid, r_wall_hub1, r_wall_hub2=None, lug_len=2.0, w=1.2):
    """Cotes d'un accouplement d'Oldham pour un décalage d (mm).

    r_free_mid : rayon libre exigé au centre du disque intermédiaire (arbre traversant + course + jeu) ;
    r_wall_hub1/2 : rayon intérieur de matière des moyeux (les rainures commencent une paroi WALL plus loin, § 6.6).
    Rainures g_in ≤ l_in − d − marge, g_out ≥ l_out + d + marge (marge SLOT_MARGIN)."""
    r_wall_hub2 = r_wall_hub1 if r_wall_hub2 is None else r_wall_hub2
    g_in = max(r_wall_hub1, r_wall_hub2) + WALL
    l_in = max(g_in + d + SLOT_MARGIN + 1e-3, r_free_mid + 0.3)
    l_out = l_in + lug_len
    g_out = l_out + d + SLOT_MARGIN + 1e-3
    return {"d": d, "g_in": g_in, "g_out": g_out, "l_in": l_in, "l_out": l_out, "w": w,
            "mid_r_in": r_free_mid, "mid_r_out": l_out + 0.3, "hub_r_min": g_out + WALL}


def oldham_mid_shape(o):
    return ring_shape(o["mid_r_out"], o["mid_r_in"])


def grooves(o, direction):
    """Rainures borgnes d'un moyeu (direction « x » ou « y » du repère local), des deux côtés du centre."""
    return [{"dir": direction, "g_in": o["g_in"], "g_out": o["g_out"], "w": o["w"] + PIN_PLAY}]


OLD_FACE_GAP = AX_GAP   # jeu axial entre le corps du disque et chaque moyeu
LUG_ENGAGE = 1.0        # engagement des tenons dans les rainures des moyeux (même règle que goupilles et dentures)
OLD_BODY = 1.5          # épaisseur du corps du disque intermédiaire
HUB_T = 2.0             # épaisseur du second moyeu


def oldham_z(h1, body=OLD_BODY, hub2=HUB_T):
    """Disque intermédiaire au-dessus d'un moyeu dont la face haute est h1 : (z du CORPS du disque, z du moyeu 2).
    Jeu axial OLD_FACE_GAP de chaque côté du corps ; les tenons dépassent des deux faces de OLD_FACE_GAP + LUG_ENGAGE
    (ils restent dans les rainures des moyeux, donc dans leur empreinte)."""
    b0 = h1 + OLD_FACE_GAP
    m0 = b0 + body + OLD_FACE_GAP
    return (b0, b0 + body), (m0, m0 + hub2)


def oldham_z_down(h2, body=OLD_BODY, hub1=HUB_T):
    """Symétrique de oldham_z : disque SOUS un moyeu dont la face basse est h2 → (z du corps, z du moyeu du dessous)."""
    b1 = h2 - OLD_FACE_GAP
    m1 = b1 - body - OLD_FACE_GAP
    return (b1 - body, b1), (m1 - hub1, m1)


def lugs(o):
    """Tenons du disque : étendue radiale (x, y), largeur, et `reach` = saillie au-delà de chaque face du corps."""
    return {"x": [o["l_in"], o["l_out"]], "y": [o["l_in"], o["l_out"]], "w": o["w"],
            "reach": OLD_FACE_GAP + LUG_ENGAGE}


# ------------------------------------------------------------------ cercles d'encombrement
def bound_r(part):
    """Rayon englobant des formes autour de l'origine locale."""
    pts = np.concatenate([sh["outer"] for sh in part["shapes"]])
    return float(np.sqrt((pts ** 2).sum(1)).max())


def tri(r, a0=math.pi / 2):
    """Trois points à 120° sur un cercle de rayon r."""
    return [(r * math.cos(a0 + k * 2 * math.pi / 3), r * math.sin(a0 + k * 2 * math.pi / 3)) for k in range(3)]
