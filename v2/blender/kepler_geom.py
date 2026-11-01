"""Anticythère 2.0 — géométrie des pièces des tours de Kepler (phase K2) : formes 2D locales → maillages Blender.

Schéma des formes (v2/tools/kepler/CONTRACT.md § 5), en mm, dans le REPÈRE LOCAL de la pièce (origine au pivot,
θ = 0) : {"type": "polygon", "outer": [[x, y], ...], "holes": [[[x, y], ...], ...]} ou {"type": "circle",
"c": [x, y], "r": r} (un trou peut aussi être donné comme {"c": [x, y], "r": r}).
- Chaque forme devient un îlot (bord trigonométrique, trous horaires, points quasi confondus ou alignés retirés par
  parts.clean_loop), triangulé par CDT (lib/meshing.triangulate, trous compris) et extrudé entre −h/2 et +h/2
  (Builder.prism : variété fermée, normales sortantes). L'objet est posé au milieu de [z0, z1].
- Îlots qui se recouvrent (bras + moyeu donnés séparément, par exemple) : union 2D avant extrusion (cdt_union : CDT
  de toutes les arêtes, triangles gardés selon leur centre), puis prisme (extrude_tris) ; sinon les coques
  imbriquées fausseraient la parité des rayons de check.py. (L'union booléenne exacte 3D laissait des faces
  d'aire nulle ou en aiguille là où deux contours presque confondus se rejoignent.) Roue pleine : même chemin, avec
  un point de Steiner au centre.
- Pièce « gear » : vraie roue à développante de 30° de parts.gear_loops (dent 0 sur +x local, jeu 0,03 mm, fenêtres
  d'allègement au-delà de r 12) ; ses formes (cercle de tête) ne servent qu'au rayon d'alésage (trou centré).
"""
import math

import numpy as np

import parts as P
from lib.meshing import Builder, MeshError
from lib.outline import ccw, circle, cw
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

CIRCLE_STEP = 0.4        # corde des cercles (mm)
UNION_EPS = 1e-5         # mm : points fusionnés par la CDT de l'union


def circle_loop(cx, cy, r):
    """Cercle polygonal inscrit (corde ~0,4 mm, 32 à 256 côtés)."""
    return circle(float(cx), float(cy), float(r), P.n_circle(float(r), CIRCLE_STEP, 32, 256))


def _loop(pts):
    """Boucle 2D nettoyée (n × 2) depuis [[x, y], ...] ou {"c": [x, y], "r": r}."""
    if isinstance(pts, dict):
        c = pts.get('c', [0.0, 0.0])
        return circle_loop(c[0], c[1], pts['r'])
    lp = P.clean_loop(np.asarray(pts, float)[:, :2])
    if len(lp) < 3:
        raise MeshError('boucle dégénérée (%d points)' % len(lp))
    return lp


def shape_island(sh):
    """Îlot [bord trigonométrique, trous horaires...] d'une forme du schéma."""
    t = sh.get('type')
    if t == 'circle':
        c = sh.get('c', [0.0, 0.0])
        return [ccw(circle_loop(c[0], c[1], sh['r']))]
    if t == 'polygon':
        return [ccw(_loop(sh['outer']))] + [cw(_loop(h)) for h in sh.get('holes', []) or []]
    raise MeshError('forme inconnue %r' % (t,))


def _crossing(A, B):
    """Vrai si une arête du polygone fermé A coupe proprement une arête de B (vectorisé)."""
    a0, a1 = A[:, None, :], np.roll(A, -1, 0)[:, None, :]
    b0, b1 = B[None, :, :], np.roll(B, -1, 0)[None, :, :]

    def orient(p, q, r):
        return (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    d1, d2 = orient(a0, a1, b0), orient(a0, a1, b1)
    d3, d4 = orient(b0, b1, a0), orient(b0, b1, a1)
    return bool(np.any((d1 * d2 < 0) & (d3 * d4 < 0)))


def islands_overlap(islands):
    """Vrai si deux îlots (bords extérieurs) se recouvrent : boîtes qui se coupent, puis sommet de l'un dans l'autre
    ou arêtes sécantes. Prudent : un îlot logé dans le trou d'un autre compte aussi (l'union le traite bien)."""
    outs = [isl[0] for isl in islands]
    for i in range(len(outs)):
        for k in range(i + 1, len(outs)):
            A, B = outs[i], outs[k]
            if np.any(A.max(0) < B.min(0)) or np.any(B.max(0) < A.min(0)):
                continue
            if P._inside(A[0], B) or P._inside(B[0], A) or _crossing(A, B):
                return True
    return False


def _inside(pt, loop):
    """Point dans un polygone fermé (parité, float64)."""
    x, y = pt
    X, Y = loop[:, 0], loop[:, 1]
    X2, Y2 = np.roll(X, -1), np.roll(Y, -1)
    dy = np.where(Y2 != Y, Y2 - Y, 1e-300)
    return bool(np.count_nonzero(((Y > y) != (Y2 > y)) & (x < (X2 - X) * (y - Y) / dy + X)) % 2)


def cdt_union(islands, steiner=(), eps=UNION_EPS):
    """Union 2D d'îlots qui se recouvrent, triangulée : CDT de toutes leurs arêtes (intersections insérées, points à
    moins de eps fusionnés), triangles gardés si leur centre de gravité est dans un îlot (dans son bord, hors de ses
    trous). `steiner` : points intérieurs ajoutés (centre d'une roue pleine : sans lui, les sommets cocycliques de la
    denture donnent des triangles en aiguille, dégénérés en float32). Renvoie (sommets n × 2, triangles
    trigonométriques)."""
    loops = [np.asarray(lp, float) for isl in islands for lp in isl]
    pts = np.vstack(loops + ([np.asarray(steiner, float).reshape(-1, 2)] if len(steiner) else []))
    edges, off = [], 0
    for lp in loops:
        L = len(lp)
        edges += [(off + i, off + (i + 1) % L) for i in range(L)]
        off += L
    r = delaunay_2d_cdt([Vector((float(x), float(y))) for x, y in pts], edges, [], 0, eps)
    V = np.array([[v.x, v.y] for v in r[0]], float)
    keep = []
    for f in r[2]:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        ar = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(ar) < 1e-14:
            continue
        g = (a + b + c) / 3.0
        if any(_inside(g, isl[0]) and not any(_inside(g, h) for h in isl[1:]) for isl in islands):
            keep.append([f[0], f[1], f[2]] if ar > 0 else [f[0], f[2], f[1]])
    if not keep:
        raise MeshError('union vide')
    return V, np.array(keep, np.int64)


def extrude_tris(name, V, T, h):
    """Prisme d'une triangulation 2D (calottes + murs sur les arêtes de bord, prises une fois) entre −h/2 et +h/2 :
    variété fermée, normales sortantes. Renvoie (maillage, aire)."""
    used = np.unique(T)
    remap = -np.ones(len(V), np.int64)
    remap[used] = np.arange(len(used))
    V, T = V[used], remap[T]
    n = len(V)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    _, inv, cnt = np.unique(np.sort(e, axis=1), axis=0, return_inverse=True, return_counts=True)
    bnd = e[cnt[inv.ravel()] == 1]
    B = Builder()
    base = B.add_verts(np.vstack([np.column_stack([V, np.full(n, -h / 2.0)]),
                                  np.column_stack([V, np.full(n, h / 2.0)])]))
    B.add_polys((T + n).tolist(), base)
    B.add_polys(T[:, ::-1].tolist(), base)
    B.add_polys([(a, b, b + n, a + n) for a, b in bnd], base)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    area = 0.5 * float(np.sum((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])))
    return B.to_mesh(name), area


def shapes_mesh(name, shapes, h):
    """Maillage d'une pièce à formes : îlots extrudés sur l'épaisseur h (centrée en z = 0). Renvoie (maillage, info)."""
    if not shapes:
        raise MeshError('pièce sans forme')
    islands = [shape_island(s) for s in shapes]
    merged = len(islands) > 1 and islands_overlap(islands)
    if merged:
        me, area = extrude_tris(name, *cdt_union(islands), h)
    else:
        B = Builder()
        area = B.prism(islands, -h / 2.0, h / 2.0)
        me = B.to_mesh(name)
    return me, {'islands': len(islands), 'union': merged, 'area': float(area)}


def centered_hole_radius(shapes, tol=0.05):
    """Rayon moyen du plus grand trou rond centré sur l'origine locale parmi les formes (None sinon)."""
    best = None
    for sh in shapes or []:
        holes = (sh.get('holes') or []) if sh.get('type') == 'polygon' else []
        for h in holes:
            if isinstance(h, dict):
                c, r = h.get('c', [0.0, 0.0]), float(h['r'])
                ok = math.hypot(c[0], c[1]) < tol
            else:
                p = np.asarray(h, float)[:, :2]
                d = np.hypot(p[:, 0], p[:, 1])
                ok, r = float(np.hypot(*p.mean(0))) < tol and float(d.max() - d.min()) < tol, float(d.mean())
            if ok and (best is None or r > best):
                best = r
    return best


def gear_mesh(name, gear, h, bore, extra=()):
    """Roue à développante (parts.gear_loops) d'épaisseur h, dent 0 sur +x local. Renvoie (maillage, info).

    `extra` : formes pleines de la même pièce dans le même plan (roue d'une pièce avec un bras, gear.extra_shapes de
    spec/kepler.json : porte-satellites de Mercure) ; elles sont extrudées avec la denture puis réunies (union exacte)."""
    teeth, m = int(gear['teeth']), float(gear['m'])
    mk = gear.get('mesh') or ('internal' if gear.get('internal') else 'external')
    loops, info = P.gear_loops(teeth, m, bore, mk, gear.get('r_out'), float(gear.get('j', P.J_BACKLASH)))
    islands = [loops] + [shape_island(s) for s in extra]
    merged = len(islands) > 1 and islands_overlap(islands)
    solid = len(loops) == 1 and mk != 'internal'           # roue pleine : point de Steiner au centre
    if merged or solid:
        me, _a = extrude_tris(name, *cdt_union(islands, steiner=[(0.0, 0.0)] if solid else ()), h)
    else:
        B = Builder()
        B.prism(islands, -h / 2.0, h / 2.0)
        me = B.to_mesh(name)
    return me, dict(info, teeth=teeth, m=m, mesh=mk, union=merged)
