"""Contrôles § 6.1–6.3 : exactitude des lois, éphémérides, contraintes des contacts voulus.

- 6.1 : sorties calculées par la géométrie des pièces = formes fermées à 1e-9 rad ; identité G − O = s(X_p − X_T)
  à 1e-9 mm ; goupilles sur l'axe de leur rainure à 1e-9 mm ; Oldham : disque sur les deux rainures à 1e-9.
- 6.2 : 2000–2100 au pas de 1 j (--quick : 2 j) contre tools/ephem.py ; seuil = budget × 1,2 + 0,01°.
- 6.3 : marges des goupilles (≥ 0,3 mm), jeu 0,02 mm, courses d'Oldham (et axial : jeu ≥ 0,3 mm de chaque côté du
  corps, tenons engagés ≥ 1 mm), entraxes m(z₁+z₂)/2 à 1e-9, paliers coaxiaux (rayons déclarés de l'arbre et de
  l'alésage, d'où support.py tire le jeu radial du § 6.7, égaux aux rayons MESURÉS sur les formes des deux pièces à
  GEOM_TOL près : un palier déclaré de précision l'est aussi dans la géométrie), assemblages rigides (bout à bout
  interdit pour une pièce calée, chassée ou brasée : emboîtement ≥ 1 mm), angle de transmission ≤ 60°, butées
  axiales (jeu 0,005 à 0,05 mm, matière des deux pièces sur l'anneau de contact), guidage déclaré par l'architecture
  (`guide_z` dans la pièce d'architecture).
"""
import json
import math
import os

import numpy as np

import arch as AR
import ephem
import frame as F
import geom2d as G
import kparts as PT
import laws as LW
from tower import threshold_deg

TOL_RAD, TOL_MM = 1e-9, 1e-9


def exactness(tower, L, LT):
    m, c = tower.outputs_mech(L, LT), tower.outputs_closed(L, LT)
    err = {k: float(np.abs(F.wrap(m[k] - c[k])).max()) for k in m if k in c}
    res = {"max_rad": err, "ok": all(v <= TOL_RAD for v in err.values()) and bool(err)}
    idt = tower.identity(L, LT)
    if idt is not None:
        e = float(np.abs(idt[0] - idt[1]).max())
        res["identity_G_minus_O_mm"] = e
        res["ok"] = res["ok"] and e <= TOL_MM
    return res


def ephemerides(tower, quick=False):
    step = 2.0 if quick else 1.0
    j0, j1 = ephem.jours_from_date(2000, 1, 1.0), ephem.jours_from_date(2100, 1, 1.0)
    j = np.arange(j0, j1 + 1e-9, step)
    st = F.state_from_jours(tower.name, j)
    out = tower.outputs_mech(st["L"], st["LT"])
    res = {"from": "2000-01-01", "to": "2100-01-01", "step_days": step, "n": int(len(j))}
    if tower.name == "earth":
        refs = {"sun": (ephem.sun_longitude(j), "sun"), "helio": (ephem.helio_longitude("earth", j), "sun")}
    else:
        refs = {"geo": (ephem.geo_longitude(tower.name, j), tower.name),
                "helio": (ephem.helio_longitude(tower.name, j), tower.name)}
    ok = True
    for k, (ref, budget) in refs.items():
        err = np.degrees(np.abs(F.wrap(out[k] - ref)))
        i = int(np.argmax(err))
        lim = threshold_deg(budget)
        res[k] = {"max_deg": round(float(err.max()), 5), "rms_deg": round(float(np.sqrt((err ** 2).mean())), 5),
                  "at_jours": float(j[i]), "limit_deg": round(lim, 5), "ok": bool(err.max() <= lim)}
        ok = ok and res[k]["ok"]
    res["ok"] = ok
    res["diagnostic"] = _diagnostic(tower, j, refs)
    return res


def _diagnostic(tower, j, refs):
    """Décomposition (n'entre pas dans le verdict) : mêmes pièces, mais longitudes moyennes de la référence
    d'ephem.py (L₀ + n·T, DE441) au lieu des taux réalisés par les trains → erreur du mécanisme seul ; l'écart de
    taux restant est celui du choix de denture (trains.json contre la référence commune)."""
    p = tower.name
    Lj = ephem.mean_longitude(p, j)
    LTj = ephem.mean_longitude("earth", j)
    out = tower.outputs_mech(Lj, LTj)
    d = {"note": "L moyennes de la référence d'ephem.py (DE441) à la place des taux des trains : erreur du "
                 "mécanisme seul ; rate_* = taux des trains − taux de référence (denture)"}
    for k, (ref, budget) in refs.items():
        err = np.degrees(np.abs(F.wrap(out[k] - ref)))
        d[k + "_max_deg"] = round(float(err.max()), 5)
        d[k + "_ok"] = bool(err.max() <= threshold_deg(budget))
    for b in ({"earth"} | ({p} if p != "earth" else set())):
        rate_ref = ephem._MEAN_L[b][1]
        d["rate_machine_minus_ref_deg_per_cy_" + b] = round(F.RATES_F[b] * 360 * 36525 - rate_ref, 5)
    return d


SPIGOT_MIN = 1.0      # emboîtement minimal d'un assemblage calé, chassé, goupillé ou brasé


def joint_kind(note):
    """Nature d'un assemblage rigide d'après sa note : « un corps » (même pièce usinée : contact bout à bout admis),
    « face » (pièces vissées ou soudées face contre face : contact admis), sinon « emboîté » (calé, chassé,
    goupillé, brasé…) : les deux pièces doivent se recouvrir d'au moins SPIGOT_MIN en z (un bout à bout ne transmet
    pas de couple)."""
    n = note.lower()
    if "même corps" in n:
        return "un corps"
    if "vissé" in n or "soudé" in n:
        return "face"
    return "emboîté"


def _local(pose_part, pt, at=(0.0, 0.0)):
    """Point machine pt (S, 2) dans le repère d'une pièce posée, moins un centre local `at`."""
    x, y, t = pose_part
    dx, dy = pt[..., 0] - x, pt[..., 1] - y
    c, s = np.cos(t), np.sin(t)
    return np.stack([c * dx + s * dy - at[0], -s * dx + c * dy - at[1]], axis=-1)


def _origin(pose, at=(0.0, 0.0)):
    x, y, t = pose
    c, s = np.cos(t), np.sin(t)
    return np.stack([x + c * at[0] - s * at[1], y + s * at[0] + c * at[1]], axis=-1)


def _zov(a, b):
    return min(a["z"][1], b["z"][1]) - max(a["z"][0], b["z"][0])


@__import__("functools").lru_cache(maxsize=1)
def _scene_teeth():
    path = os.path.join(F.V2, "spec", "scene.json")
    with open(path) as f:
        return {p["id"]: (p.get("teeth"), p.get("m")) for p in json.load(f)["parts"] if p.get("teeth")}


def contacts(tower, poses, L, LT, arch_items):
    rows, ok = [], True
    by = {p["id"]: p for p in tower.parts}
    arch_by = {i["id"]: i for i in arch_items}
    for c in tower.contacts:
        t = c["type"]
        if t == "pin_slot":
            pin, sp = by[c["pin"]], by[c["slot_part"]]
            sl = sp["slots"][c["slot"]]
            q = _local(poses[sp["id"]], _origin(poses[pin["id"]]))
            a, b = np.array(sl["a"]), np.array(sl["b"])
            ab = (b - a) / np.hypot(*(b - a))
            rel = q - a
            along = rel @ ab
            perp = rel[..., 0] * ab[1] - rel[..., 1] * ab[0]
            length = float(np.hypot(*(b - a)))
            margin = np.minimum(along, length - along) - 0.0
            r = pin["pin_r"]
            # marge à l'extrémité : distance du bord de la goupille au bout de la lumière (rayon hw compris)
            end_margin = np.minimum(along + sl["hw"] - r, length - along + sl["hw"] - r) - (sl["hw"] - r) - 0.0
            row = {"type": t, "pin": pin["id"], "slot": sp["id"], "perp_max_mm": float(np.abs(perp).max()),
                   "end_margin_min_mm": round(float(margin.min()), 4), "play_mm": round(2 * (sl["hw"] - r), 6),
                   "z_engagement_mm": round(_zov(pin, sp), 3)}
            row["ok"] = (row["perp_max_mm"] <= TOL_MM and float(end_margin.min()) >= 0.3 - 1e-9
                         and abs(row["play_mm"] - 0.02) <= 1e-9 and row["z_engagement_mm"] >= 1.0 - 1e-9)
        elif t == "mesh":
            ga = by[c["a"]]
            ca = _origin(poses[ga["id"]])
            if c["arch"]:
                it = arch_by[c["b"]]
                cb = np.array(it["c"], float)
                zb, mb = _scene_teeth().get(c["b"], (None, None))
                zb = zb if zb is not None else ga["gear"]["teeth"]
                mb = mb if mb is not None else ga["gear"]["m"]
                zov = min(ga["z"][1], it["z"][1]) - max(ga["z"][0], it["z"][0])
            else:
                gb = by[c["b"]]
                cb = _origin(poses[gb["id"]])
                zb, mb = gb["gear"]["teeth"], gb["gear"]["m"]
                zov = _zov(ga, gb)
            want = ga["gear"]["m"] * (ga["gear"]["teeth"] + zb) / 2.0
            d = np.hypot(*(np.atleast_2d(ca - cb).T))
            err = float(np.abs(d - want).max())
            row = {"type": t, "a": ga["id"], "b": c["b"], "centre_mm": round(want, 6), "err_mm": err,
                   "same_m": abs(mb - ga["gear"]["m"]) < 1e-12, "z_overlap_mm": round(zov, 3)}
            if not c["arch"]:
                beta = np.arctan2(*(np.atleast_2d(cb - ca).T[::-1]))
                ph = LW.mesh_phase_error(poses[ga["id"]][2], ga["gear"]["teeth"], poses[gb["id"]][2], zb, beta)
                row["phase_err_rad"] = float(ph.max())
            else:
                row["phase_note"] = "calage de la roue d'architecture fait par la phase K2 (follow_offset)"
            row["ok"] = (err <= 1e-9 and row["same_m"] and zov >= 1.0 - 1e-9
                         and row.get("phase_err_rad", 0.0) <= 1e-9)
        elif t == "oldham":
            row = _oldham(c, by, poses, tower.contacts)
        elif t == "rack_mesh":
            row = _rack_mesh(c, by, poses)
        elif t == "thrust":
            row = _thrust(c, by, poses)
        elif t == "bearing":
            s, b = by[c["shaft"]], by[c["bore"]]
            cs, cb = _origin(poses[s["id"]], c["shaft_at"]), _origin(poses[b["id"]], c["bore_at"])
            off = float(np.hypot(*(cs - cb).T).max())
            fit = c["r_bore"] - c["r_shaft"]
            row = {"type": t, "shaft": s["id"], "bore": b["id"], "coax_mm": off, "fit_mm": round(fit, 6),
                   "length_mm": round(_zov(s, b), 3)}
            row.update(bearing_geometry(s, c["shaft_at"], c["r_shaft"], b, c["bore_at"], c["r_bore"]))
            row["ok"] = (off <= TOL_MM and 0.0 <= fit <= 0.05 + 1e-12 and row["length_mm"] >= 1.0 - 1e-9
                         and row["radii_ok"])
        elif t == "fixed":
            pa, pb = poses[c["a"]], poses[c["b"]]
            rel = _local(pa, _origin(pb))
            dth = F.wrap(pb[2] - pa[2])
            var = max(float(np.ptp(rel[..., 0])), float(np.ptp(rel[..., 1])), float(np.ptp(F.wrap(dth - dth[0]))))
            row = {"type": t, "a": c["a"], "b": c["b"], "variation": var, "z_contact_mm": round(_zov(by[c["a"]],
                                                                                                  by[c["b"]]), 3)}
            row["joint"] = joint_kind(c.get("note", ""))
            need = SPIGOT_MIN if row["joint"] == "emboîté" else 0.0
            row["ok"] = var <= 1e-9 and row["z_contact_mm"] >= need - 1e-9
        else:
            row = {"type": t, "ok": False, "error": "type de contact inconnu"}
        rows.append(row)
        ok = ok and row["ok"]
    for al in tower.arch_links:
        row = _arch_link(al, by, poses, arch_by)
        rows.append(row)
        ok = ok and row["ok"]
    tr = {k: float(np.degrees(v.max())) for k, v in tower.transmissions(L, LT).items()}
    rows.append({"type": "transmission", "max_deg": tr, "ok": all(v <= 60.0 for v in tr.values())})
    ok = ok and rows[-1]["ok"]
    return {"ok": ok, "n": len(rows), "rows": rows, "transmission_max_deg": max(tr.values()) if tr else None}


GEOM_TOL = G.TOL + 0.0005     # rayon mesuré sur le polygone contre rayon déclaré (écart polygone/cercle ≤ G.TOL)


def _edge_min(lp, c):
    return float(G.point_seg(np.asarray(c, float)[None, :], lp, np.roll(lp, -1, axis=0)).min())


def shaft_radius(part, at):
    """Rayon de l'arbre MESURÉ sur les formes : distance de `at` (repère local) au contour extérieur qui le contient
    (cercle plein = polygone circonscrit : ses côtés sont tangents au cercle) ; None si aucun contour ne le contient."""
    a = np.asarray(at, float)
    rs = [_edge_min(sh["outer"], a) for sh in part["shapes"] if G.point_in_loop(a[None], sh["outer"])[0]]
    return min(rs) if rs else None


def bore_radius(part, at):
    """Rayon de l'alésage MESURÉ : plus grande distance de `at` aux sommets des trous qui le contiennent (trou =
    polygone inscrit : sommets sur le cercle) ; None si aucun trou ne contient `at`."""
    a = np.asarray(at, float)
    rb = [float(np.hypot(*(h - a).T).max()) for sh in part["shapes"] for h in sh["holes"]
          if G.point_in_loop(a[None], h)[0]]
    return max(rb) if rb else None


def bearing_geometry(s, s_at, r_s, b, b_at, r_b):
    """Rayons d'un palier mesurés sur les deux pièces contre les rayons déclarés à tower.bearing (support.py en tire
    le jeu radial du § 6.7) : écart ≤ GEOM_TOL de chaque côté, sinon échec (alésage ou arbre introuvable compris)."""
    ms, mb = shaft_radius(s, s_at), bore_radius(b, b_at)
    ok = ms is not None and mb is not None and abs(ms - r_s) <= GEOM_TOL and abs(mb - r_b) <= GEOM_TOL
    return {"r_shaft_geom_mm": None if ms is None else round(ms, 5),
            "r_bore_geom_mm": None if mb is None else round(mb, 5), "radii_ok": bool(ok)}


def _rack_mesh(c, by, poses):
    """Crémaillère (pièce `rack` : m, ligne primitive y = pitch_y, dents en x0 + k·π·m, repère local) et pignon :
    distance centre–ligne primitive = ρ_p (1e-9 mm), crémaillère parallèle à elle-même (1e-9 rad), roulement sans
    glissement et calage dent/creux (1e-9 mm le long de la ligne), même module, recouvrement en z ≥ 1 mm."""
    gp, rk = by[c["pinion"]], by[c["rack"]]
    g, r = gp["gear"], rk["rack"]
    rho = g["m"] * g["teeth"] / 2.0
    q = _local(poses[rk["id"]], _origin(poses[gp["id"]]))               # centre du pignon, repère de la crémaillère
    cx, cy = q[..., 0], q[..., 1]
    side = np.sign(r["pitch_y"] - cy)
    line_err = float(np.abs(np.abs(r["pitch_y"] - cy) - rho).max())
    th_r = poses[rk["id"]][2]
    par = float(np.ptp(F.wrap(th_r - th_r[0])))
    th_n = th_r + np.where(side > 0, np.pi / 2, -np.pi / 2)            # direction pignon → contact
    pitch = np.pi * g["m"]
    # une dent du pignon à l'angle φ (compté depuis th_n) a son point primitif en x = cx − side·ρ·φ ; le calage
    # dent/creux demande x ≡ x0 + p/2 (mod p) (creux de la crémaillère) ; φ pris modulo 2π (≡ z pas de p)
    x_tooth = cx - side * rho * F.wrap(poses[gp["id"]][2] - th_n)
    ph = np.mod(x_tooth - r["x0"] - pitch / 2 + pitch / 2, pitch) - pitch / 2
    row = {"type": "rack_mesh", "pinion": gp["id"], "rack": rk["id"], "rho_p_mm": rho, "line_err_mm": line_err,
           "parallel_rad": par, "phase_err_mm": float(np.abs(ph).max()), "same_m": abs(g["m"] - r["m"]) < 1e-12,
           "z_overlap_mm": round(_zov(gp, rk), 3)}
    row["ok"] = (line_err <= TOL_MM and par <= TOL_RAD and row["phase_err_mm"] <= TOL_MM and row["same_m"]
                 and row["z_overlap_mm"] >= 1.0 - 1e-9)
    return row


def _oldham(c, by, poses, contacts=()):
    h1, md, h2 = by[c["hub1"]], by[c["mid"]], by[c["hub2"]]
    pm = poses[md["id"]]
    lug = md["lugs"]
    out = {"type": "oldham", "hub1": h1["id"], "mid": md["id"], "hub2": h2["id"]}
    ok, worst = True, np.inf
    for hub, axis in ((h1, 0), (h2, 1)):
        g = hub["grooves"][0]
        q = _local(poses[hub["id"]], _origin(pm))
        along, perp = q[..., axis], q[..., 1 - axis]
        dth = np.abs(F.wrap(pm[2] - poses[hub["id"]][2]))
        dth = np.minimum(dth, np.pi - dth)
        li, lo = lug["x"] if axis == 0 else lug["y"]
        m = np.minimum(li - np.abs(along) - g["g_in"], g["g_out"] - lo - np.abs(along))
        worst = min(worst, float(m.min()))
        e = max(float(np.abs(perp).max()), float(dth.max()))
        out["exact_%s" % ("hub1" if axis == 0 else "hub2")] = e
        ok = ok and e <= TOL_MM and float(m.min()) >= 0.3 - 1e-9
        ok = ok and abs(g["w"] - lug["w"] - 0.02) <= 1e-9
        ax = _oldham_axial(md, hub)
        out["axial_%s" % ("hub1" if axis == 0 else "hub2")] = ax
        ok = ok and ax["ok"]
        gj = _groove_journal(md, hub, g, contacts, by)
        out["groove_journal_%s" % ("hub1" if axis == 0 else "hub2")] = gj
        ok = ok and gj["ok"]
    out["travel_margin_min_mm"] = round(worst, 4)
    out["ok"] = ok
    return out


OLD_FACE_GAP_MIN, LUG_ENGAGE_MIN, GROOVE_FLOOR_MIN = 0.3, 1.0, 0.8


def _oldham_axial(md, hub):
    """Axial d'un Oldham, côté d'un moyeu : `md.z` = corps du disque, tenons en saillie de `lugs.reach` sur chaque
    face. Exigé : jeu entre le corps et la face du moyeu ≥ 0,3 mm (le corps ne doit pas être serré entre les
    moyeux), engagement des tenons dans la rainure ≥ 1,0 mm (règle des goupilles et des dentures) et ≤ épaisseur du
    moyeu ; rainure borgne si le fond garde ≥ 0,8 mm, sinon traversante (le tenon ne dépasse pas l'autre face)."""
    reach = md["lugs"].get("reach")
    if reach is None:
        return {"ok": False, "error": "saillie des tenons (lugs.reach) non déclarée"}
    if hub["z"][0] >= md["z"][1] - 1e-9:
        gap = hub["z"][0] - md["z"][1]
    elif hub["z"][1] <= md["z"][0] + 1e-9:
        gap = md["z"][0] - hub["z"][1]
    else:
        return {"ok": False, "error": "corps du disque et moyeu se recouvrent en z", "z_overlap_mm": _zov(md, hub)}
    t = hub["z"][1] - hub["z"][0]
    eng = reach - gap
    floor = t - eng
    row = {"face_gap_mm": round(gap, 4), "engagement_mm": round(eng, 4), "hub_t_mm": round(t, 4),
           "groove": "borgne" if floor >= GROOVE_FLOOR_MIN - 1e-9 else "traversante"}
    row["ok"] = bool(gap >= OLD_FACE_GAP_MIN - 1e-9 and eng >= LUG_ENGAGE_MIN - 1e-9 and floor >= -1e-9)
    return row


def _groove_journal(md, hub, g, contacts, by):
    """Rainures d'un moyeu d'Oldham et paliers de ce moyeu : la rainure est creusée depuis la face tournée vers le
    disque sur la profondeur d'engagement des tenons. Si cette bande coupe en z la portée d'un palier dont le moyeu
    est l'ALÉSAGE, la rainure doit garder la paroi WALL jusqu'à l'alésage (distance de l'alésage, centré en `bore_at`, aux rainures) ; sinon la rainure débouche dans la portée et
    l'entame (§ 6.6, paroi ≥ 0,8 mm)."""
    reach = md["lugs"].get("reach") or 0.0
    if hub["z"][0] >= md["z"][1] - 1e-9:
        band = (hub["z"][0], md["z"][1] + reach)
    else:
        band = (md["z"][0] - reach, hub["z"][1])
    rows = []
    for c in contacts:
        if c["type"] != "bearing" or c["bore"] != hub["id"]:
            continue
        s = by[c["shaft"]]
        jz = (max(s["z"][0], hub["z"][0]), min(s["z"][1], hub["z"][1]))
        cut = min(jz[1], band[1]) - max(jz[0], band[0])
        bx, by_ = (float(v) for v in c["bore_at"])
        if g.get("dir", "x") == "y":
            bx, by_ = by_, bx
        hw = g["w"] / 2.0                      # rainures |x| ∈ [g_in, g_out], |y| ≤ w/2 (repère de la rainure)
        dx = max(g["g_in"] - abs(bx), abs(bx) - g["g_out"], 0.0)
        dy = max(abs(by_) - hw, 0.0)
        wall = float(np.hypot(dx, dy)) - c["r_bore"]          # matière entre l'alésage et la rainure la plus proche
        rows.append({"shaft": s["id"], "journal_z": [round(jz[0], 4), round(jz[1], 4)],
                     "groove_z": [round(band[0], 4), round(band[1], 4)], "g_in_mm": round(g["g_in"], 4),
                     "wall_mm": round(wall, 4), "ok": bool(cut <= 1e-9 or wall >= PT.WALL - 1e-9)})
    return {"ok": all(r["ok"] for r in rows), "journals": rows}


THRUST_GAP_MIN, THRUST_GAP_MAX = 0.005, 0.05     # jeu d'une butée axiale (une face) : ni serrée, ni lâche
THRUST_COVER_MIN = 180.0                        # secteur couvert par une lèvre en arc (degrés) : retient le basculement


def _thrust(c, by, poses, stride=29):
    """Butée axiale (tower.thrust) : jeu des faces en z dans [0,005 ; 0,05] mm, et MATIÈRE des deux pièces sur tout
    l'anneau de contact [r_in, r_out] autour de l'axe de la pièce (secteur de la lèvre s'il est en arc), dans un état
    sur `stride` (4 rayons × 180 angles). Un anneau qui tomberait dans un trou (goupille, alésage) est un échec."""
    a, b = by[c["part"]], by[c["stop"]]
    gap = b["z"][0] - a["z"][1] if c["side"] == "+" else a["z"][0] - b["z"][1]
    phi = np.linspace(0.0, 2 * np.pi, 180, endpoint=False)
    cover = 360.0
    if c.get("sector"):
        a0, a1 = c["sector"]
        span = np.mod(a1 - a0, 2 * np.pi)
        cover = float(np.degrees(span))
        phi = a0 + span * (np.arange(180) + 0.5) / 180          # bords du secteur exclus (arêtes de la lèvre)
    rad = np.linspace(c["r_in"] + 0.01, c["r_out"] - 0.01, 4)
    R, P = np.meshgrid(rad, phi, indexing="ij")
    ring = np.stack([R.ravel() * np.cos(P.ravel()), R.ravel() * np.sin(P.ravel())], axis=-1)     # (n, 2)
    k = np.arange(0, len(poses[a["id"]][0]), stride)
    xa, ya, _ = (np.asarray(v, float)[k] for v in poses[a["id"]])
    pts = np.stack([xa[:, None] + ring[None, :, 0], ya[:, None] + ring[None, :, 1]], axis=-1)    # (S', n, 2)

    def inside(part):
        x, y, t = (np.asarray(v, float)[k][:, None] for v in poses[part["id"]])
        dx, dy = pts[..., 0] - x, pts[..., 1] - y
        q = np.stack([np.cos(t) * dx + np.sin(t) * dy, -np.sin(t) * dx + np.cos(t) * dy], axis=-1)
        return G.point_in_solid(q, part["shapes"])
    ina, inb = inside(a), inside(b)
    row = {"type": "thrust", "part": a["id"], "stop": b["id"], "side": c["side"], "gap_mm": round(gap, 4),
           "r_in_mm": c["r_in"], "r_out_mm": c["r_out"], "cover_deg": round(cover, 2),
           "matter_part": bool(ina.all()), "matter_stop": bool(inb.all()), "states": int(len(k))}
    row["ok"] = bool(THRUST_GAP_MIN - 1e-9 <= gap <= THRUST_GAP_MAX + 1e-9 and ina.all() and inb.all()
                     and c["r_out"] > c["r_in"] and cover >= THRUST_COVER_MIN - 1e-9)
    return row


def _arch_link(al, by, poses, arch_by):
    p = by[al["part"]]
    row = {"type": "arch_" + al["type"], "part": p["id"], "item": al["item"]}
    it = arch_by.get(al["item"])
    if it is None:
        row.update(ok=False, error="pièce d'architecture absente (retirée ?)")
        return row
    zov = min(p["z"][1], it["z"][1]) - max(p["z"][0], it["z"][0])
    row["z_overlap_mm"] = round(zov, 3)
    if al["type"] == "mesh":
        row["ok"] = True
        row["note"] = "contrôlé par le contact « mesh »"
        return row
    cpos = _origin(poses[p["id"]])
    off = float(np.hypot(*(cpos - np.array(it["c"], float)).T).max())
    row["coax_mm"] = off
    row["ok"] = off <= 1e-6 and zov > 0
    if al["type"] == "bearing":        # rayons déclarés (jeu du § 6.7) contre la géométrie : côté tour mesuré ; côté
        ms, mb = shaft_radius(p, (0.0, 0.0)), bore_radius(p, (0.0, 0.0))     # architecture : rayon de l'arbre
        as_shaft = ms is not None and al["r_shaft"] is not None and abs(ms - al["r_shaft"]) <= GEOM_TOL
        as_bore = mb is not None and al["r_bore"] is not None and abs(mb - al["r_bore"]) <= GEOM_TOL
        if as_bore and not as_shaft:   # la pièce est l'alésage : l'arbre d'architecture doit avoir r_shaft
            as_bore = it.get("kind") == "cyl" and abs(float(it["r"]) - al["r_shaft"]) <= GEOM_TOL
        row.update(r_shaft_geom_mm=None if ms is None else round(ms, 5),
                   r_bore_geom_mm=None if mb is None else round(mb, 5),
                   radii_ok=bool(as_shaft or as_bore), side="arbre" if as_shaft else "alésage")
        row["ok"] = row["ok"] and row["radii_ok"]
    gz = al.get("guide_z")
    if gz is not None:                 # guidage déclaré par l'architecture : dans la pièce d'architecture, et
        row["guide_z"] = gz            # jointif avec la pièce de la tour (qui prolonge l'arbre)
        row["ok"] = bool(row["ok"] and it["z"][0] - 1e-9 <= gz[0] < gz[1] <= it["z"][1] + 1e-9
                         and gz[0] <= p["z"][1] and gz[1] >= p["z"][0] - 1e-9)
    return row
