"""Contrôles § 6.4–6.6 : interférences sur l'espace d'état, encombrement, architecture, fabricabilité.

Paires examinées : pièces non liées dont les z se recouvrent OU sont à moins de AX_GAP (jeu axial insuffisant) ;
exigence : distance 2D ≥ CLEAR dans tous les états. Les distances < CAP sont exactes (segments), au-delà ce sont des
bornes inférieures (élagage par cercles englobants) ; −1 = recouvrement.
"""
import numpy as np

import arch as AR
import frame as F
import geom2d as G
import kparts as PT

CLEAR = 0.5
CAP = 0.75
LINKED_STRIDE = 7     # contrôle complémentaire des paires liées : un état sur 7 (géométrie exacte déjà vérifiée)


def states(p, quick=False):
    """(L, LT, étiquettes) : grille n × n de [0, 2π)² (n = 72, --quick 24 ; tour « earth » : n² valeurs de LT)
    plus 2026 jour par jour (--quick : tous les 7 jours)."""
    n = 24 if quick else 72
    g = 2 * np.pi * np.arange(n) / n
    if p == "earth":
        lt = 2 * np.pi * np.arange(n * n) / (n * n)
        L, LT = lt.copy(), lt
    else:
        L, LT = (a.ravel() for a in np.meshgrid(g, g, indexing="ij"))
    j = F.jours_2026()[::7 if quick else 1]
    st = F.state_from_jours(p, j)
    return (np.concatenate([L, st["L"]]), np.concatenate([LT, st["LT"]]),
            {"grid": int(len(L)), "traj_2026": int(len(j)), "n": n})


def linked(a, b):
    return b["id"] in a["links"] or a["id"] in b["links"]


def z_gap(za, zb):
    """> 0 : chevauchement ; ≤ 0 : jeu axial (négatif)."""
    return min(za[1], zb[1]) - max(za[0], zb[0])


def prepared(tower):
    return {p["id"]: G.Prepared(p["shapes"]) for p in tower.parts}


def swept(tower, poses, prep):
    """{id: (centre, rayon)} : disque contenant la pièce dans tous les états (autour de l'axe de la tour)."""
    A = np.array(tower.axis)
    out = {}
    for pid, (x, y, _) in poses.items():
        r = float(np.hypot(x - A[0], y - A[1]).max()) + prep[pid].bound
        out[pid] = (A, r)
    return out


def own_interference(tower, poses, prep):
    rows, worst = [], None
    ps = tower.parts
    for i in range(len(ps)):
        for j in range(i + 1, len(ps)):
            a, b = ps[i], ps[j]
            zg = z_gap(a["z"], b["z"])
            if zg <= -PT.AX_GAP + 1e-9 or linked(a, b):
                continue
            d = G.min_distance(prep[a["id"]], prep[b["id"]], poses[a["id"]], poses[b["id"]], cap=CAP)
            k = int(np.argmin(d))
            row = {"a": a["id"], "b": b["id"], "min_mm": round(float(d[k]), 4), "exact": bool(d[k] < CAP),
                   "state": k, "z_overlap_mm": round(zg, 3), "ok": bool(d[k] >= CLEAR)}
            rows.append(row)
            if worst is None or row["min_mm"] < worst["min_mm"]:
                worst = row
    for lug, disc, hubs in lug_volumes(tower):          # tenons des disques d'Oldham : volume réel, hors du corps
        rigid = {c["a"] if c["b"] in hubs else c["b"] for c in tower.contacts
                 if c["type"] == "fixed" and (c["a"] in hubs or c["b"] in hubs)}
        for b in ps:
            if b["id"] in hubs or b["id"] == disc["id"] or linked(disc, b):
                continue
            zg = z_gap(lug["z"], b["z"])
            # pièce solidaire d'un moyeu (fond d'une rainure traversante) : seul un recouvrement en z compte
            if zg <= (1e-9 if b["id"] in rigid else -PT.AX_GAP + 1e-9):
                continue
            d = G.min_distance(G.Prepared(lug["shapes"]), prep[b["id"]], poses[disc["id"]], poses[b["id"]],
                               cap=CAP)
            k = int(np.argmin(d))
            row = {"a": lug["id"], "b": b["id"], "min_mm": round(float(d[k]), 4), "exact": bool(d[k] < CAP),
                   "state": k, "z_overlap_mm": round(zg, 3), "ok": bool(d[k] >= CLEAR), "lugs": True}
            rows.append(row)
            if worst is None or row["min_mm"] < worst["min_mm"]:
                worst = row
    return rows, worst


def lug_volumes(tower):
    """Tenons des disques d'Oldham, modélisés comme pièces : la pièce `oldham_disc` ne porte que le CORPS du disque
    (z), ses tenons dépassent de chaque face de `lugs.reach` (jeu axial + engagement) et entrent dans les rainures du
    moyeu de ce côté (tenons « x » : moyeu 1, tenons « y » : moyeu 2). Renvoie [(pseudo-pièce, disque, moyeux)] ;
    la pseudo-pièce suit la pose du disque. Les moyeux (rainures voulues) sont exclus du contrôle, pas le reste : un
    tenon qui balaie une pièce fixe ou un autre corps est une interférence comme une autre (§ 6.4)."""
    by = {p["id"]: p for p in tower.parts}
    out = []
    for c in tower.contacts:
        if c["type"] != "oldham":
            continue
        md = by[c["mid"]]
        lug = md.get("lugs")
        if not lug or lug.get("reach") is None:
            continue
        hubs = (c["hub1"], c["hub2"])
        for hid, key in ((c["hub1"], "x"), (c["hub2"], "y")):
            h = by[hid]
            li, lo = lug[key]
            hw = lug["w"] / 2.0
            if key == "x":
                shs = [G.shape(G.rect(li, lo, -hw, hw)), G.shape(G.rect(-lo, -li, -hw, hw))]
            else:
                shs = [G.shape(G.rect(-hw, hw, li, lo)), G.shape(G.rect(-hw, hw, -lo, -li))]
            if h["z"][0] >= md["z"][1] - 1e-9:
                z = (md["z"][1], md["z"][1] + lug["reach"])
            else:
                z = (md["z"][0] - lug["reach"], md["z"][0])
            out.append(({"id": "%s/tenons→%s" % (md["id"], hid.split("#")[-1]), "z": [z[0], z[1]], "shapes": shs},
                        md, hubs))
    return out


def linked_clearance(tower, poses, prep):
    """Paires liées par une goupille/rainure ou un palier : aucune interpénétration des formes (distance > 0 dans
    tous les états ; le jeu nominal est 0,01 mm pour une goupille, 0,02 mm pour un palier)."""
    rows = []
    for c in tower.contacts:
        if c["type"] == "pin_slot":
            a, b = c["pin"], c["slot_part"]
        elif c["type"] == "bearing":
            a, b = c["shaft"], c["bore"]
        else:
            continue
        k = np.arange(0, len(poses[a][0]), LINKED_STRIDE)
        sub = lambda p: tuple(v[k] for v in p)  # noqa: E731
        d = G.min_distance(prep[a], prep[b], sub(poses[a]), sub(poses[b]), cap=CAP)
        rows.append({"type": c["type"], "a": a, "b": b, "min_mm": round(float(d.min()), 5), "ok": bool(d.min() > 0),
                     "states": int(len(k))})
    return {"ok": all(r["ok"] for r in rows), "n": len(rows), "rows": rows,
            "min_mm": min((r["min_mm"] for r in rows), default=None)}


def _scene_plates():
    return AR.scene_plates()


PLATE_CLEAR = 0.3     # convention de architecture.py : trou de platine = rayon de la pièce + 0,3 mm


def plates_check(tower, poses):
    """Pièces qui traversent une platine (z strictement recouvrants) : elles doivent passer dans un trou existant de
    la platine (scene.json), avec un jeu radial ≥ 0,3 mm dans tous les états, sauf lien déclaré avec la platine."""
    rows = []
    for pl in _scene_plates():
        for p in tower.parts:
            if z_gap(p["z"], pl["z"]) <= 1e-9 or pl["id"] in p["links"]:
                continue
            pts = np.concatenate([sh["outer"] for sh in p["shapes"]])
            w = G.apply(pts, poses[p["id"]])
            best = None
            for h in pl.get("holes", []):
                m = h["r"] - float(np.hypot(w[..., 0] - h["c"][0], w[..., 1] - h["c"][1]).max())
                if best is None or m > best[0]:
                    best = (m, h["ids"])
            m = best[0] if best else -1e9
            rows.append({"plate": pl["id"], "part": p["id"], "hole": best[1] if best else None,
                         "margin_mm": round(m, 4), "ok": m >= PLATE_CLEAR - 1e-6})
    return {"ok": all(r["ok"] for r in rows), "rows": rows}


SEAT_MIN_MM2 = 20.0      # assise minimale d'une pièce fixe posée sur une platine (matière sous la pièce)
SEAT_MIN_FRAC = 0.5      # et au moins la moitié de son empreinte sur de la matière
SEAT_SMALL_FRAC = 0.75   # petite pièce (empreinte < 20 mm²/0,75) : 75 % de l'empreinte sur de la matière
SEAT_STEP = 0.025        # pas de la grille d'échantillonnage (mm)


def seat_check(tower):
    """Pièces fixes déclarées posées sur une platine (lien « platine_* ») : face au contact de la platine (z) et
    empreinte (formes moins leurs trous) sur la MATIÈRE de la platine (contour moins les trous de scene.json) :
    aire ≥ min(20 mm², 75 % de l'empreinte) et fraction ≥ 50 %. Une pièce posée au-dessus d'un trou flotte."""
    rows = []
    plates = {p["id"]: p for p in _scene_plates()}
    for p in tower.parts:
        for pid in [x for x in p["links"] if x in plates]:
            pl = plates[pid]
            touch = min(abs(p["z"][0] - pl["z"][1]), abs(p["z"][1] - pl["z"][0]))
            pv = np.array(p["motion"]["pivot"], float)
            a_fp = a_on = 0.0
            for sh in p["shapes"]:                     # forme par forme (grilles bornées)
                lo, hi = sh["outer"].min(axis=0) + pv, sh["outer"].max(axis=0) + pv
                gx, gy = np.meshgrid(np.arange(lo[0], hi[0], SEAT_STEP), np.arange(lo[1], hi[1], SEAT_STEP))
                q = np.stack([gx.ravel(), gy.ravel()], axis=-1)
                inside = G.point_in_solid(q - pv, [sh])
                q = q[inside]
                mat = (G.point_in_loop(q, np.asarray(pl["outline"], float)) if pl.get("outline")
                       else np.ones(len(q), bool))
                for h in pl.get("holes", []):
                    mat &= np.hypot(q[:, 0] - h["c"][0], q[:, 1] - h["c"][1]) >= h["r"]
                a_fp += float(len(q)) * SEAT_STEP ** 2
                a_on += float(mat.sum()) * SEAT_STEP ** 2
            ok = (p["motion"]["law"] == "fixed" and touch <= 1e-6 and a_fp > 0
                  and a_on >= min(SEAT_MIN_MM2, SEAT_SMALL_FRAC * a_fp) - 1e-9 and a_on >= SEAT_MIN_FRAC * a_fp)
            rows.append({"part": p["id"], "plate": pid, "contact_gap_mm": round(touch, 4),
                         "footprint_mm2": round(a_fp, 2), "on_material_mm2": round(a_on, 2), "ok": bool(ok)})
    return {"ok": all(r["ok"] for r in rows) and bool(rows), "rows": rows,
            "rule": "aire sur matière ≥ min(20 mm², 0,75 × empreinte) et ≥ 50 % de l'empreinte ; face au contact"}


def layers_check(tower):
    bad, rows = [], []
    for p in tower.parts:
        lay = p.get("layers") or []
        spans = [F.LAYERS[x] for x in lay]
        idx = sorted(F.LAYER_ORDER.index(x) for x in lay)
        lo, hi = min(s[0] for s in spans), max(s[1] for s in spans)
        ok = (p["z"][0] >= lo - 1e-9 and p["z"][1] <= hi + 1e-9 and idx == list(range(idx[0], idx[-1] + 1))
              and (len(lay) == 1 or p["kind"] in ("tube", "arbor", "pin")))
        rows.append({"id": p["id"], "z": p["z"], "layers": lay, "ok": ok})
        if not ok:
            bad.append(p["id"])
    return {"ok": not bad, "bad": bad, "n": len(rows)}


def radial_check(tower, poses):
    """Encombrement : pièces de E3 uak dans r ≤ 28 (Mercure 42) ; pièces de E2 mod dans r ≤ R + 5 (bloc mod_<p>)."""
    A = np.array(tower.axis)
    lim_uak = F.RK_MERCURY_R if tower.name == "mercury" else F.UAK_R
    lim_mod = F.module_block_radius(tower.name) if tower.name != "earth" else None
    res = {"uak_limit": lim_uak, "mod_limit": lim_mod, "uak_max": 0.0, "mod_max": 0.0, "bad": []}
    for p in tower.parts:
        pts = np.concatenate([sh["outer"] for sh in p["shapes"]])
        w = G.apply(pts, poses[p["id"]])
        r = float(np.hypot(w[..., 0] - A[0], w[..., 1] - A[1]).max())
        for lay, key, lim in (("E3.uak", "uak", lim_uak), ("E2.mod", "mod", lim_mod)):
            if z_gap(p["z"], F.LAYERS[lay]) > 0 and lim is not None:
                res[key + "_max"] = max(res[key + "_max"], r)
                if r > lim + 1e-9:
                    res["bad"].append({"id": p["id"], "layer": lay, "r": round(r, 4), "limit": lim})
    res["uak_max"], res["mod_max"] = round(res["uak_max"], 4), round(res["mod_max"], 4)
    res["ok"] = not res["bad"]
    return res


def arch_check(tower, poses, prep, items, sw):
    """Pièces de la tour contre les pièces d'architecture (overrides appliqués), non liées."""
    rows, worst = [], None
    for it in items:
        c, r = AR.xy_bound(it)
        sh = None
        for p in tower.parts:
            if z_gap(p["z"], it["z"]) <= -PT.AX_GAP + 1e-9 or it["id"] in p["links"]:
                continue
            A, R = sw[p["id"]]
            if np.hypot(*(c - A)) - r - R > CLEAR + 1e-6:
                continue
            sh = sh or G.Prepared([AR.shape_of(it)])
            S = len(poses[p["id"]][0])
            zero = np.zeros(S)
            d = G.min_distance(prep[p["id"]], sh, poses[p["id"]], (zero, zero, zero), cap=CAP)
            k = int(np.argmin(d))
            row = {"part": p["id"], "item": it["id"], "min_mm": round(float(d[k]), 4), "exact": bool(d[k] < CAP),
                   "state": k, "ok": bool(d[k] >= CLEAR)}
            rows.append(row)
            if worst is None or row["min_mm"] < worst["min_mm"]:
                worst = row
    return rows, worst


def arch_internal_check(items, moved):
    """Pièces d'architecture déplacées par les overrides contre les autres pièces d'architecture.

    Liens et « dans le trou » selon arch_geom (mêmes règles que architecture.py). Une proximité déjà présente avant
    l'override (distance d'origine ≤ distance après) est rapportée « préexistante » et n'est pas imputée aux tours."""
    import arch_geom as AG
    rows = []
    by = {i["id"]: i for i in items}
    orig = {i["id"]: i for i in AR.items()}
    z1 = np.zeros(1)
    dist = lambda a, b: float(G.min_distance(G.Prepared([AR.shape_of(a)]), G.Prepared([AR.shape_of(b)]),  # noqa
                                             (z1, z1, z1), (z1, z1, z1), cap=CAP)[0])
    for mid in moved:
        if mid not in by:
            continue
        a = by[mid]
        ca, ra = AR.xy_bound(a)
        for b in items:
            if b["id"] == mid or z_gap(a["z"], b["z"]) <= 0 or AG.linked(a, b) or AG.in_hole(a, b, CLEAR) \
                    or AG.in_hole(b, a, CLEAR):
                continue
            cb, rb = AR.xy_bound(b)
            if np.hypot(*(ca - cb)) - ra - rb > CLEAR:
                continue
            d = dist(a, b)
            if d >= CLEAR:
                continue
            d0 = dist(orig[mid], orig.get(b["id"], b))
            rows.append({"moved": mid, "item": b["id"], "min_mm": round(d, 4), "before_mm": round(d0, 4),
                         "preexisting": d0 <= d + 1e-9, "ok": d0 <= d + 1e-9})
    return rows


def _hole_r_at_origin(p):
    """Rayon de l'alésage centré à l'origine locale (plus grande distance aux sommets des trous qui la contiennent ;
    trou = polygone inscrit) ; 0 si la pièce est pleine au centre."""
    o = np.zeros((1, 2))
    rb = [float(np.hypot(*h.T).max()) for sh in p["shapes"] for h in sh["holes"] if G.point_in_loop(o, h)[0]]
    return max(rb) if rb else 0.0


def _outer_r_min(p, root=None):
    """Rayon de matière extérieur au-dessus des rainures : pied de denture pour une roue, sinon distance minimale de
    l'origine au contour extérieur (moyeu ; la barre d'un bras est plus loin)."""
    if root is not None:
        return root
    rs = []
    for sh in p["shapes"]:
        q = np.asarray(sh["outer"], float)
        if G.point_in_loop(np.zeros((1, 2)), q)[0]:
            rs.append(float(G.point_seg(np.zeros((1, 2)), q, np.roll(q, -1, axis=0)).min()))
    return min(rs) if rs else 0.0


def groove_walls(p):
    """Parois d'un moyeu d'Oldham (§ 6.6) : entre l'alésage et le fond intérieur des rainures (g_in − alésage ≥ 0,8,
    ou rainure débouchante dans l'alésage : g_in ≤ alésage, pas de paroi mince) et entre le bout extérieur des
    rainures et le contour (pied de denture pour une roue) : ≥ 0,8."""
    out = []
    g = p.get("grooves")
    if not g:
        return out
    gin, gout = g[0]["g_in"], g[0]["g_out"]
    bore = _hole_r_at_origin(p)
    w_in = gin - bore
    out.append({"side": "alésage", "mm": round(w_in, 4), "ok": bool(w_in >= PT.WALL - 1e-9 or w_in <= 1e-9)})
    gr = p.get("gear")
    root = gr["m"] * (gr["teeth"] / 2.0 - 1.25) if gr else None
    w_out = _outer_r_min(p, root) - gout
    out.append({"side": "contour", "mm": round(w_out, 4), "ok": bool(w_out >= PT.WALL - 1e-9 - G.TOL)})
    return out


def fab_check(tower):
    bad, walls, arms = [], [], []
    for p in tower.parts:
        t = p["z"][1] - p["z"][0]
        if t < 1.0 - 1e-9:
            bad.append("%s : épaisseur %.2f < 1" % (p["id"], t))
        ws = [w for w in (PT.arm_width(sh) for sh in p["shapes"]) if w is not None]
        if ws:                                   # largeur de bras MESURÉE sur le polygone (rien de déclaré)
            arms.append((p["id"], min(ws)))
            if min(ws) < 1.5 - 1e-9:
                bad.append("%s : bras %.3f < 1,5 (mesuré)" % (p["id"], min(ws)))
        elif p["kind"] in PT.ARM_KINDS and not all(PT.is_disc(sh) for sh in p["shapes"]):
            bad.append("%s : largeur de bras non mesurable (forme sans axe de barre)" % p["id"])
        if p.get("pin_r") is not None and 2 * p["pin_r"] < 1.0:
            bad.append("%s : goupille Ø %.2f < 1" % (p["id"], 2 * p["pin_r"]))
        g = p.get("gear")
        if g:
            tip = PT.bound_r(p)
            root = g["m"] * (g["teeth"] / 2.0 - 1.25)
            w = root - g["bore"]
            walls.append((p["id"], w))
            if tip < g["m"] * (g["teeth"] / 2.0 + 1.0) - 1e-6 or not (10 <= g["teeth"] <= 220) or g["m"] < 0.4:
                bad.append("%s : roue hors règles (z %d, m %.2f, r %.3f)" % (p["id"], g["teeth"], g["m"], tip))
            if w < PT.WALL:
                bad.append("%s : paroi sous la denture %.2f < 0,8" % (p["id"], w))
            # roue percée hors du centre (rainure, alésage excentré ; ajout tour_mars) : paroi entre les trous et
            # le cercle de pied (polygone inscrit), et entre les trous
            off = [h for sh in p["shapes"] for h in sh["holes"]
                   if float(np.hypot(*h.mean(axis=0))) > 1e-9 or len(sh["holes"]) > 1]
            if off:
                rsh = G.shape(G.circle(root, solid=False), [h for sh in p["shapes"] for h in sh["holes"]])
                wr = G.wall_min(rsh) - 2 * G.TOL
                walls.append((p["id"] + " (pied)", wr))
                if wr < PT.WALL - 1e-9:
                    bad.append("%s : paroi trou/pied de denture %.3f < 0,8" % (p["id"], wr))
            for sh in (p["shapes"][1:] if g.get("extra_shapes") else []):   # bras d'une roue d'une pièce
                w = G.wall_min(sh) - 2 * G.TOL
                walls.append((p["id"] + " (bras)", w))
                if w < PT.WALL - 1e-9:
                    bad.append("%s : paroi du bras %.3f < 0,8" % (p["id"], w))
            continue
        for sh in p["shapes"]:
            w = G.wall_min(sh) - 2 * G.TOL        # polygones : la paroi peut être surestimée de 2·TOL au plus
            walls.append((p["id"], w))
            if w < PT.WALL - 1e-9:
                bad.append("%s : paroi %.3f < 0,8" % (p["id"], w))
    for p in tower.parts:                        # rainures d'Oldham des moyeux (ajout du 2026-10-07)
        for gw in groove_walls(p):
            walls.append((p["id"] + " (rainure, %s)" % gw["side"], gw["mm"]))
            if not gw["ok"]:
                bad.append("%s : paroi rainure d'Oldham/%s %.3f < 0,8" % (p["id"], gw["side"], gw["mm"]))
    wmin = min(walls, key=lambda x: x[1]) if walls else (None, None)
    amin = min(arms, key=lambda x: x[1]) if arms else (None, None)
    return {"ok": not bad, "bad": bad, "min_wall": {"id": wmin[0], "mm": round(float(wmin[1]), 4)},
            "min_arm_width": {"id": amin[0], "mm": None if amin[1] is None else round(float(amin[1]), 4),
                              "n_arms": len(arms)}}
