"""Géométrie 2D des tours de Kepler (numpy seul).

Forme = boucle extérieure + trous (tableaux (n, 2), sens trigonométrique), dans le repère LOCAL de la pièce.
Une pièce = liste de formes (union). Distances exactes entre bords (segments), avec élagage par cercles
englobants de paquets d'arêtes ; recouvrement détecté par croisement d'arêtes ou point dans la matière.
"""
import math

import numpy as np

TOL = 0.002        # écart maximal polygone / cercle (mm)
CHORD = 0.35        # corde maximale des arcs (mm)
NMIN = 32
CHUNK = 8           # arêtes par paquet


# ------------------------------------------------------------------ constructeurs (repère local)
def ncirc(r):
    """Nombre de côtés pour un écart ≤ TOL au cercle de rayon r (et une corde ≤ CHORD)."""
    a = math.acos(max(-1.0, 1.0 - TOL / r)) if r > TOL else math.pi / 4
    return max(NMIN, int(math.ceil(math.pi / a)), int(math.ceil(2 * math.pi * r / CHORD)))


def arc(c, r, a0, a1, n=None):
    """Points d'un arc de a0 à a1 (radians, sens de a0 vers a1), extrémités comprises (sur le cercle)."""
    n = n or max(4, int(math.ceil(abs(a1 - a0) / (2 * math.pi) * ncirc(r))) + 1)
    t = np.linspace(a0, a1, n)
    return np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], axis=1)


def circle(r, c=(0.0, 0.0), solid=True):
    """Cercle polygonisé. solid=True : polygone circonscrit (contient le disque) ; False (trou) : inscrit
    (contenu dans le trou). Les deux choix sont du côté sûr pour les jeux (écart ≤ TOL)."""
    n = ncirc(r)
    t = 2 * math.pi * np.arange(n) / n
    rr = r / math.cos(math.pi / n) if solid else r
    return np.stack([c[0] + rr * np.cos(t), c[1] + rr * np.sin(t)], axis=1)


def stadium(a, b, hw):
    """Oblong (capsule) de a à b, demi-largeur hw (contour fermé, sens trigonométrique)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    ang = math.atan2(d[1], d[0])
    p1 = arc(b, hw, ang - math.pi / 2, ang + math.pi / 2)
    p2 = arc(a, hw, ang + math.pi / 2, ang + 3 * math.pi / 2)
    return np.vstack([p1, p2])


def arm_outline(r0, length, hw, r1=None):
    """Union d'un moyeu (disque r0 en 0), d'une barre [0, length] de demi-largeur hw le long de +x et d'un bout
    (disque r1 ≥ hw en (length, 0) ; r1 = hw : bout rond). Contour fermé."""
    r1 = hw if r1 is None else r1
    assert hw < r0 and hw <= r1 + 1e-12 and length > r0
    a0 = math.asin(hw / r0)
    hub = arc((0.0, 0.0), r0, a0, 2 * math.pi - a0)
    a1 = math.asin(min(1.0, hw / r1))
    tip = arc((length, 0.0), r1, -(math.pi - a1), math.pi - a1)
    return np.vstack([hub, tip])


def rect(x0, x1, y0, y1):
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)


def shape(outer, holes=()):
    return {"outer": np.asarray(outer, float), "holes": [np.asarray(h, float) for h in holes]}


def to_json(sh):
    """Forme → dict du contrat (§ 5) : polygone (coordonnées arrondies à 1e-6 mm)."""
    r = lambda a: [[round(float(x), 6), round(float(y), 6)] for x, y in a]  # noqa: E731
    return {"type": "polygon", "outer": r(sh["outer"]), "holes": [r(h) for h in sh["holes"]]}


def from_json(d):
    if d["type"] == "circle":
        return shape(circle(d["r"], d["c"]))
    return shape(d["outer"], d.get("holes", []))


# ------------------------------------------------------------------ transformations
def apply(pts, pose):
    """Pose (x, y, θ) appliquée à des points locaux (n, 2) → (n, 2) ; pose en tableaux (S,) → (S, n, 2)."""
    x, y, th = (np.asarray(v, float) for v in pose)
    c, s = np.cos(th), np.sin(th)
    px, py = pts[..., 0], pts[..., 1]
    if np.ndim(th) == 0:
        return np.stack([x + c * px - s * py, y + s * px + c * py], axis=-1)
    c, s, x, y = c[:, None], s[:, None], x[:, None], y[:, None]
    return np.stack([x + c * px[None] - s * py[None], y + s * px[None] + c * py[None]], axis=-1)


def relative(pose_a, pose_b):
    """Pose de B exprimée dans le repère de A (tableaux (S,))."""
    xa, ya, ta = (np.asarray(v, float) for v in pose_a)
    xb, yb, tb = (np.asarray(v, float) for v in pose_b)
    dx, dy = xb - xa, yb - ya
    c, s = np.cos(ta), np.sin(ta)
    return c * dx + s * dy, -s * dx + c * dy, tb - ta


def loops(shapes):
    for sh in shapes:
        yield sh["outer"]
        for h in sh["holes"]:
            yield h


def edges_of(shapes):
    """(E, 2, 2) arêtes de toutes les boucles."""
    out = [np.stack([lp, np.roll(lp, -1, axis=0)], axis=1) for lp in loops(shapes)]
    return np.concatenate(out, axis=0)


def chunks(edges, k=CHUNK):
    """Paquets d'arêtes : (indices (nc, k) avec répétition du dernier), centres (nc, 2), rayons (nc,)."""
    n = len(edges)
    nc = (n + k - 1) // k
    idx = np.minimum(np.arange(nc * k).reshape(nc, k), n - 1)
    pts = edges[idx].reshape(nc, 2 * k, 2)
    cen = pts.mean(axis=1)
    rad = np.sqrt(((pts - cen[:, None]) ** 2).sum(-1)).max(axis=1)
    return idx, cen, rad


# ------------------------------------------------------------------ distances élémentaires
def point_seg(p, a, b):
    """Distance point-segment, diffusion numpy (… , 2)."""
    ab = b - a
    t = ((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-300)
    t = np.clip(t, 0.0, 1.0)
    q = a + t[..., None] * ab
    return np.sqrt(((p - q) ** 2).sum(-1))


def _cross(o, a, b):
    return (a[..., 0] - o[..., 0]) * (b[..., 1] - o[..., 1]) - (a[..., 1] - o[..., 1]) * (b[..., 0] - o[..., 0])


def seg_seg(a0, a1, b0, b1):
    """Distance segment-segment (0 si croisement), diffusion numpy."""
    d = np.minimum(np.minimum(point_seg(a0, b0, b1), point_seg(a1, b0, b1)),
                   np.minimum(point_seg(b0, a0, a1), point_seg(b1, a0, a1)))
    d1, d2 = _cross(b0, b1, a0), _cross(b0, b1, a1)
    d3, d4 = _cross(a0, a1, b0), _cross(a0, a1, b1)
    hit = (d1 * d2 < 0) & (d3 * d4 < 0)
    return np.where(hit, 0.0, d)


def point_in_loop(pts, lp):
    """Pair-impair : pts (..., 2) dans la boucle lp (n, 2)."""
    a, b = lp, np.roll(lp, -1, axis=0)
    px, py = pts[..., 0][..., None], pts[..., 1][..., None]
    cond = (a[:, 1] > py) != (b[:, 1] > py)
    xint = a[:, 0] + (py - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] == a[:, 1], 1e-300, b[:, 1] - a[:, 1])
    return (cond & (px < xint)).sum(-1) % 2 == 1


def point_in_solid(pts, shapes):
    """Point dans la matière de l'union des formes (extérieur moins trous)."""
    out = np.zeros(np.shape(pts)[:-1], bool)
    for sh in shapes:
        ins = point_in_loop(pts, sh["outer"])
        for h in sh["holes"]:
            ins &= ~point_in_loop(pts, h)
        out |= ins
    return out


# ------------------------------------------------------------------ distance entre deux pièces sur des états
class Prepared:
    """Formes locales d'une pièce, arêtes et paquets précalculés."""

    def __init__(self, shapes):
        self.shapes = shapes
        self.edges = edges_of(shapes)
        self.idx, self.cen, self.rad = chunks(self.edges)
        self.probe = np.array([sh["outer"][0] for sh in shapes])   # un point de bord par forme
        allp = np.concatenate([sh["outer"] for sh in shapes])
        self.bound = float(np.sqrt((allp ** 2).sum(1)).max())        # rayon englobant autour de l'origine locale


def min_distance(pa, pb, pose_a, pose_b, cap=2.0, batch=20000):
    """Distance minimale (mm) entre bords de deux pièces, état par état.

    pa, pb : Prepared ; pose_a, pose_b : (x, y, θ) tableaux (S,) en repère machine.
    Retour : tableau (S,) — distance exacte quand elle est < cap, sinon une borne inférieure ≥ cap ;
    −1 en cas de recouvrement (croisement d'arêtes ou pièce dans la matière de l'autre)."""
    rx, ry, rt = relative(pose_a, pose_b)
    # états de même pose relative (à 1e-9 près) : calculés une seule fois
    key = np.round(np.stack([rx, ry, np.mod(rt, 2 * np.pi)], axis=1), 9)
    key[:, 2] = np.where(key[:, 2] >= np.round(2 * np.pi, 9), 0.0, key[:, 2])
    uk, inv = np.unique(key, axis=0, return_index=False, return_inverse=True)
    if len(uk) < len(rx):
        first = np.zeros(len(uk), int)
        first[inv[::-1]] = np.arange(len(rx))[::-1]
        sub = lambda p: tuple(np.asarray(v, float)[first] for v in p)  # noqa: E731
        return min_distance(pa, pb, sub(pose_a), sub(pose_b), cap, batch)[inv.ravel()]
    S = len(rx)
    cb = apply(pb.cen, (rx, ry, rt))                                   # (S, nb, 2) dans le repère de A
    lb = np.sqrt(((cb[:, None, :, :] - pa.cen[None, :, None, :]) ** 2).sum(-1)) \
        - pa.rad[None, :, None] - pb.rad[None, None, :]
    cand = lb < cap
    best = np.where(cand, np.inf, lb).reshape(S, -1).min(axis=1)     # bornes ≥ cap hors candidats
    s_i, i_i, j_i = np.nonzero(cand)
    for k in range(0, len(s_i), batch):
        s, i, j = s_i[k:k + batch], i_i[k:k + batch], j_i[k:k + batch]
        ea = pa.edges[pa.idx[i]]                                       # (C, K, 2, 2)
        eb_loc = pb.edges[pb.idx[j]]                                   # (C, K, 2, 2)
        c, sn = np.cos(rt[s])[:, None, None], np.sin(rt[s])[:, None, None]
        ex = rx[s][:, None, None] + c * eb_loc[..., 0] - sn * eb_loc[..., 1]
        ey = ry[s][:, None, None] + sn * eb_loc[..., 0] + c * eb_loc[..., 1]
        eb = np.stack([ex, ey], axis=-1)
        d = seg_seg(ea[:, :, None, 0], ea[:, :, None, 1], eb[:, None, :, 0], eb[:, None, :, 1])
        dm = d.reshape(len(s), -1).min(axis=1)
        np.minimum.at(best, s, dm)
    # recouvrement sans croisement d'arêtes : une pièce entière dans la matière de l'autre
    pb_in_a = apply(pb.probe, (rx, ry, rt))                            # (S, m, 2)
    ins = point_in_solid(pb_in_a, pa.shapes).any(axis=1)
    ax, ay, at = relative(pose_b, pose_a)
    pa_in_b = apply(pa.probe, (ax, ay, at))
    ins |= point_in_solid(pa_in_b, pb.shapes).any(axis=1)
    best = np.where(ins | (best <= 1e-12), -1.0, best)
    return best


def wall_min(sh):
    """Paroi minimale d'une forme : distance entre boucles (trous / extérieur) ; −1 si un trou sort ou croise."""
    lps = [sh["outer"]] + sh["holes"]
    if len(lps) == 1:
        return float("inf")
    best = float("inf")
    for i in range(len(lps)):
        for j in range(i + 1, len(lps)):
            ea = np.stack([lps[i], np.roll(lps[i], -1, 0)], 1)
            eb = np.stack([lps[j], np.roll(lps[j], -1, 0)], 1)
            d = seg_seg(ea[:, None, 0], ea[:, None, 1], eb[None, :, 0], eb[None, :, 1]).min()
            best = min(best, float(d))
    for h in sh["holes"]:
        if not point_in_loop(h[:1], sh["outer"])[0]:
            return -1.0
    return best
