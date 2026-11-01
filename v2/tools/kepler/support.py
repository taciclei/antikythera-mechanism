"""Contrôle de tenue mécanique (§ 6.7, dans le verdict) : guidage des corps tournants, butées axiales, porte-à-faux.

Les contrôles § 6.1–6.6 sont nominaux : un palier y est bon s'il est coaxial, ajusté (0 à 0,05 mm) et long d'au
moins 1 mm. Ce module dit si un corps est TENU, de combien il peut basculer dans ses jeux, et ce que ce basculement
déplace aux contacts qui transmettent les longitudes.

Modèle
- Corps rigide (« assemblage ») : pièces reliées par des contacts `fixed` (goupille chassée, roue calée…) ; les pièces
  fixes forment le bâti ; une pièce calée sur une pièce d'architecture est tenue par elle (racine).
- Palier : contact `bearing` (jeu radial c = r_alésage − r_arbre, plus le défaut de coaxialité `coax` déclaré quand
  les alésages d'un corps sont dans deux pièces assemblées puis alésées en ligne ; longueur = recouvrement en z des deux
  pièces), ou palier d'architecture (`guide_z` : bout de l'arbre L, guidé dans le tube Y sur toute sa longueur).
- On part des racines : un corps est tenu par ses paliers avec des corps déjà tenus (ses porteurs) ; portée L =
  étendue en z de ces paliers, D = plus grand diamètre de palier. Basculement possible dans le jeu :
  α_rad = 2c/L. Butées (`thrust`, contrôlées par check_laws : jeu 0,005 à 0,05 mm, matière des deux pièces sur
  l'anneau) des deux côtés sur un porteur ou le bâti : guidage par les faces, α_face = (j₊ + j₋)/(2·r_f·cos(g/2)),
  r_f = rayon extérieur de l'anneau de contact, g = secteur sans lèvre. α_rel = min(α_rad, α_face) ; α_abs = α_rel
  + α_abs du porteur (composition, pour le diagnostic).
- Déport latéral dû au basculement à la hauteur z : α_rel × distance de z à la zone guidée du corps, c'est-à-dire la
  portée de ses paliers ; nul dans la zone. Les faces de butée limitent α (α_face) mais ne retiennent pas la
  translation : elles n'élargissent pas la zone.
- Corps en translation (coulisse de Mercure, guidée par des goujons fixes dans une rainure de direction d) : pas de
  palier, donc pas de C0 ; son déport est calculé au C2, composante par composante, en travers de la rainure du
  contact : rotation dans le plan dans le jeu des goujons (β = 2c/entraxe des goujons, autour de leur milieu) ;
  basculement autour de d (α = 2c/engagement des goujons, déport selon la normale à d) ; basculement autour de la
  normale à d (déport selon d) : rien ne le retient (la rainure des goujons est libre selon d), déport non borné dès
  que le contact est hors du plan des goujons et que d a une composante en travers de sa rainure.

Critères (verdict `ok`), chacun justifié dans study/kepler.md § 9 :
- C0 localisation : tout corps tournant est tenu par des paliers (disques d'Oldham exceptés : flottants par
  construction, l'angle transmis ne dépend pas de leur position, axial et tenons contrôlés au § 6.4 ; corps en
  translation guidés par au moins deux goujons fixes : la coulisse de Mercure, dont le déport compte au C2) ;
- C1 nid tenu par le bâti : un corps tenu par le bâti seul qui en porte d'autres a une portée de paliers fixes
  L ≥ 1,5·D (règle usuelle d'un palier lisse sous moment ; son basculement se transmet à tout ce qu'il porte) ;
- C2 porte-à-faux aux goupilles : à chaque contact goupille/rainure, au milieu de l'engagement, la somme des déports
  dus au basculement (côté goupille et côté rainure, chacun sur la chaîne de ses porteurs jusqu'au nid coaxial ou au
  bâti, le corps lui-même compris) ≤ 0,02 mm, le jeu diamétral déjà admis à ce contact : le basculement ne doit pas
  plus que doubler le jeu de la goupille ;
- C3 plateau en couronne : un corps qui tourne comme ARBRE dans un alésage fixe de rapport L/D < 0,5 (manivelle-
  plateau dans sa couronne) est retenu des deux côtés par des butées sur le bâti (lèvres), jeu ≤ 0,05 mm par face.

Diagnostic (hors verdict) : basculements composés jusqu'au bâti, empilement des jeux et des basculements aux
contacts des suiveurs de sortie et erreur de longitude correspondante (déport / bras de levier minimal), comparée à la
marge du § 6.2 ; règle de portée pour tous les corps.
"""
import math

import numpy as np

import frame as F
import kparts as PT

SPAN_RATIO = 1.5          # C1 (et diagnostic) : portée des paliers ≥ 1,5 × diamètre
PLATE_LD = 0.5            # C3 : palier « plateau » (L/D < 0,5)
PIN_DISP_MAX = PT.PIN_PLAY   # C2 : déport dû au basculement ≤ jeu diamétral goupille/rainure (0,02 mm)
THRUST_GAP_MAX = 0.05     # C3 : jeu d'une butée (même borne que check_laws)
ROOT = "bâti"


def _zov(a, b):
    return (max(a[0], b[0]), min(a[1], b[1]))


def _dist(z, zone):
    return max(zone[0] - z, z - zone[1], 0.0)


def assemblies(tower):
    """{id pièce: nom de l'assemblage} : composantes des contacts `fixed` ; pièces fixes → « bâti »."""
    by = {p["id"]: p for p in tower.parts}
    up = {}

    def key(pid):
        b = PT.body_of(by[pid])
        return ROOT if b is None else b

    def find(x):
        while up.get(x, x) != x:
            x = up[x]
        return x
    for p in tower.parts:
        up.setdefault(key(p["id"]), key(p["id"]))
    for c in tower.contacts:
        if c["type"] == "fixed":
            ra, rb = find(key(c["a"])), find(key(c["b"]))
            if ra != rb:
                if rb == ROOT:
                    ra, rb = rb, ra
                up[rb] = ra
    groups = {}
    for p in tower.parts:
        groups.setdefault(find(key(p["id"])), set()).add(key(p["id"]))
    name = {r: (ROOT if r == ROOT else "+".join(sorted(g))) for r, g in groups.items()}
    return {p["id"]: name[find(key(p["id"]))] for p in tower.parts}


def _edges(tower, asm):
    by = {p["id"]: p for p in tower.parts}
    journals, thrusts, pins = [], [], []
    for c in tower.contacts:
        if c["type"] == "bearing":
            s, b = by[c["shaft"]], by[c["bore"]]
            if asm[s["id"]] == asm[b["id"]]:
                continue
            journals.append({"shaft": asm[s["id"]], "bore": asm[b["id"]], "r": c["r_shaft"],
                             "c": c["r_bore"] - c["r_shaft"] + c.get("coax", 0.0), "z": _zov(s["z"], b["z"]),
                             "label": "%s ⊂ %s" % (s["id"], b["id"]),
                             "at": {"shaft": (s["id"], c["shaft_at"]), "bore": (b["id"], c["bore_at"])}})
        elif c["type"] == "thrust":
            a, b = by[c["part"]], by[c["stop"]]
            gap = b["z"][0] - a["z"][1] if c["side"] == "+" else a["z"][0] - b["z"][1]
            cover = 360.0 if not c.get("sector") else math.degrees(np.mod(c["sector"][1] - c["sector"][0],
                                                                            2 * math.pi))
            thrusts.append({"part": asm[a["id"]], "stop": asm[b["id"]], "side": c["side"], "gap": gap,
                            "r_out": c["r_out"], "r_in": c["r_in"], "part_id": a["id"], "stop_id": b["id"],
                            "cover": cover, "z_part": tuple(a["z"]), "z_stop": tuple(b["z"]),
                            "label": "%s %s %s" % (a["id"], "→" if c["side"] == "+" else "←", b["id"])})
        elif c["type"] in ("pin_slot", "rack_mesh"):
            pins.append(c)
    for al in tower.arch_links:
        p = by[al["part"]]
        if al["type"] == "bearing" and asm[p["id"]] != ROOT:
            z = tuple(al.get("guide_z") or p["z"])
            journals.append({"shaft": asm[p["id"]], "bore": "architecture", "r": al["r_shaft"] or 0.0,
                             "at": {"shaft": (p["id"], (0.0, 0.0))},
                             "c": (al["r_bore"] or 0.0) - (al["r_shaft"] or 0.0), "z": z,
                             "label": "%s ⊂ %s%s" % (p["id"], al["item"], " (guidage %.1f–%.1f)" % z
                                                     if al.get("guide_z") else "")})
    return journals, thrusts, pins


def _locate(tower, asm, journals, thrusts, pins):
    by = {p["id"]: p for p in tower.parts}
    names = sorted(set(asm.values()))
    info = {ROOT: {"root": True, "alpha_abs": 0.0, "via": ["bâti"]},
            "architecture": {"root": True, "alpha_abs": 0.0, "via": ["architecture"]}}
    for al in tower.arch_links:
        a = asm[al["part"]]
        if al["type"] == "fixed" and a != ROOT:
            info[a] = {"root": True, "alpha_abs": 0.0, "via": ["calé sur %s (architecture)" % al["item"]]}
    kinds = {a: {by[p]["kind"] for p in asm if asm[p] == a} for a in names}
    for a in names:
        if a not in info and kinds[a] == {"oldham_disc"}:
            info[a] = {"exempt": "disque d'Oldham : flottant par construction (angle exact, axial contrôlé au § 6.4)"}
        studs = [c for c in pins if c["type"] == "pin_slot" and asm[c["slot_part"]] == a and asm[c["pin"]] == ROOT]
        if a not in info and len(studs) >= 2 and not any(j for j in journals if a in (j["shaft"], j["bore"])):
            info[a] = {"exempt": "corps en translation guidé par %d goujons fixes" % len(studs), "translation": True,
                       "studs": studs}

    def held(a):
        return [j for j in journals if (j["shaft"] == a and info.get(j["bore"], {}).get("alpha_abs") is not None)
                or (j["bore"] == a and info.get(j["shaft"], {}).get("alpha_abs") is not None)]

    def span(js):
        return max(j["z"][1] for j in js) - min(j["z"][0] for j in js)
    for _ in range(len(names) + 1):
        # un corps à la fois, le mieux tenu d'abord (plus grande portée sur des corps déjà tenus) : deux corps qui
        # tournent l'un dans l'autre (porte-satellites et manchon s2 de Mercure) ne dépendent pas de l'ordre des noms
        cand = [(span(held(a)), a) for a in names if a not in info and held(a)]
        progress = False
        for _span, a in sorted(cand, key=lambda x: (-x[0], x[1]))[:1]:
            js = held(a)
            carriers = sorted({j["bore"] if j["shaft"] == a else j["shaft"] for j in js})
            z0, z1 = min(j["z"][0] for j in js), max(j["z"][1] for j in js)
            L, D, c = z1 - z0, 2 * max(j["r"] for j in js), max(j["c"] for j in js)
            a_rad = 2 * c / L if L > 0 else math.inf
            ok_side = set(carriers) | {ROOT}
            up = [t for t in thrusts if (t["part"] == a and t["stop"] in ok_side and t["side"] == "+")
                  or (t["stop"] == a and t["part"] in ok_side and t["side"] == "-")]
            dn = [t for t in thrusts if (t["part"] == a and t["stop"] in ok_side and t["side"] == "-")
                  or (t["stop"] == a and t["part"] in ok_side and t["side"] == "+")]
            a_face, zone = None, [z0, z1]              # zone guidée : portée des paliers seule (les faces de
            if up and dn:                              # butée limitent α, pas la translation)
                tu, td = min(up, key=lambda t: t["gap"]), min(dn, key=lambda t: t["gap"])
                rf = min(t["r_out"] * math.cos(math.radians(360.0 - t["cover"]) / 2) for t in (tu, td))
                a_face = (tu["gap"] + td["gap"]) / (2 * rf)
            a_rel = a_rad if a_face is None else min(a_rad, a_face)
            parent = max(carriers, key=lambda k: info[k]["alpha_abs"])
            fixed_js = [j for j in js if ROOT in (j["shaft"], j["bore"])]
            j0 = js[0]
            side = "shaft" if j0["shaft"] == a else "bore"
            info[a] = {"axis_ref": j0["at"][side], "carriers": carriers, "parent": parent, "span_mm": round(L, 3),
                       "journal_d_mm": round(D, 3),
                       "fit_mm": round(c, 4), "z": [z0, z1], "zone": zone, "alpha_rad_mrad": round(1e3 * a_rad, 3),
                       "alpha_face_mrad": None if a_face is None else round(1e3 * a_face, 3),
                       "alpha_rel": a_rel, "alpha_abs": a_rel + info[parent]["alpha_abs"],
                       "c_abs": c + info[parent].get("c_abs", 0.0),
                       "stops": {"+": [t["label"] for t in up], "-": [t["label"] for t in dn]},
                       "stop_gaps": {"+": [round(t["gap"], 4) for t in up], "-": [round(t["gap"], 4) for t in dn]},
                       "via": [j["label"] for j in js],
                       "fixed_shaft_ld": None if not fixed_js else round(
                           (max(j["z"][1] for j in fixed_js) - min(j["z"][0] for j in fixed_js))
                           / (2 * max(j["r"] for j in fixed_js)), 4),
                       "shaft_in_fixed_bore": any(j["shaft"] == a and j["bore"] == ROOT for j in js)}
            progress = True
        if not progress:
            break
    return info, names


def _nest(tower, asm, info, names, poses):
    """Nid coaxial : corps tenus par le bâti seul qui en portent d'autres et dont l'axe ne bouge pas (racines), plus
    leurs descendants coaxiaux (même axe fixe). Le C2 s'arrête à tout corps du nid ; C1 juge les racines (contrat) et
    aussi les descendants (plus strict : portée ≥ 1,5·D). Inclure les descendants est une lecture plus large que la
    définition du § 6.7 (« un corps tenu par le bâti seul ») : le C2 lu au texte (chaîne arrêtée aux racines) est
    publié hors verdict (`nest_reading`, `pins[].disp_text_mm`) en attendant la décision du propriétaire."""
    rep = {a: next(p for p in asm if asm[p] == a) for a in names}
    axis = {}
    for a in names:
        x, y, _ = poses[rep[a]]
        if float(np.ptp(x)) < 1e-9 and float(np.ptp(y)) < 1e-9:
            axis[a] = (float(x[0]), float(y[0]))
    children = {a: [b for b in names if info.get(b, {}).get("parent") == a] for a in names}
    roots = [a for a in names if "carriers" in info.get(a, {}) and info[a]["carriers"] == [ROOT] and children[a]]
    nest = set()
    for r in roots:
        if r not in axis:
            continue
        stack = [r]
        while stack:
            a = stack.pop()
            nest.add(a)
            stack += [b for b in children[a] if b in axis and math.dist(axis[b], axis[r]) < 1e-6]
    return roots, nest, children


def _chain_disp(a, z, info, nest, full=False):
    """Déport latéral dû au basculement à la hauteur z (mm) : le corps a, puis ses porteurs tant qu'ils ne sont ni
    racine ni dans le nid (full : jusqu'au bâti). None si un corps de la chaîne est exempté (translation)."""
    tot, play, first = 0.0, 0.0, True
    while True:
        d = info.get(a, {})
        if d.get("root"):
            return tot, play
        if "exempt" in d:
            return (None, None) if (first or full) else (tot, play)
        if "alpha_rel" not in d:
            return None, None
        if not first and not full and a in nest:
            return tot, play
        tot += d["alpha_rel"] * _dist(z, d["zone"])
        play += d["fit_mm"]
        first = False
        a = d["parent"]


def analyse(tower, poses, L=None, LT=None, margins=None):
    """Contrôle `support` d'une tour. poses : {id: (x, y, θ)} sur les états de verify ; L, LT : ces états (pour
    reconnaître les suiveurs de sortie) ; margins : {sortie: marge du § 6.2 en degrés} (diagnostic)."""
    by = {p["id"]: p for p in tower.parts}
    asm = assemblies(tower)
    journals, thrusts, pins = _edges(tower, asm)
    info, names = _locate(tower, asm, journals, thrusts, pins)
    roots, nest, children = _nest(tower, asm, info, names, poses)
    rows, fails = [], []
    for a in names:
        if a == ROOT:
            continue
        d = info.get(a)
        row = {"body": a, "parts": sorted(p for p in asm if asm[p] == a)}
        if d is None:
            row.update(ok=False, criterion="C0", note="aucun palier avec un corps tenu")
            fails.append("C0 %s : non tenu" % a)
        elif d.get("root"):
            row.update(ok=True, via=d["via"], root=True)
        elif "exempt" in d:
            row.update(ok=True, exempt=d["exempt"])
        else:
            row.update({k: v for k, v in d.items() if k not in ("alpha_rel", "alpha_abs", "c_abs", "parent",
                                                                  "axis_ref")})
            row["rim_mm"] = round(d["alpha_rel"] * _reach(tower, asm, a, d["axis_ref"], poses), 4)
            row["parent"] = d["parent"]
            row["alpha_rel_mrad"] = round(1e3 * d["alpha_rel"], 3)
            row["alpha_abs_mrad"] = round(1e3 * d["alpha_abs"], 3)
            lim = 2 * d["fit_mm"] / (SPAN_RATIO * d["journal_d_mm"]) if d["journal_d_mm"] else 0.0
            row["span_rule"] = bool(d["span_mm"] >= SPAN_RATIO * d["journal_d_mm"] - 1e-9 or d["alpha_rel"] <= lim)
            row["nest"] = a in nest
            row["ok"] = True
            if a in nest:                         # C1 : racine du nid, et (plus strict) ses descendants coaxiaux
                row["c1_span_ratio"] = round(d["span_mm"] / d["journal_d_mm"], 3)
                if d["span_mm"] < SPAN_RATIO * d["journal_d_mm"] - 1e-9:
                    row["ok"] = False
                    fails.append("C1 %s : %s sur %.2f mm (Ø %.2f) < %.1f·D"
                                 % (a, "nid tenu par le bâti" if a in roots else "corps du nid coaxial (descendant)",
                                    d["span_mm"], d["journal_d_mm"], SPAN_RATIO))
            ld = d["fixed_shaft_ld"]
            if d["shaft_in_fixed_bore"] and ld is not None and ld < PLATE_LD:      # C3
                okp = (bool(d["stops"]["+"]) and bool(d["stops"]["-"])
                       and all(0 < g <= THRUST_GAP_MAX + 1e-9 for s in "+-" for g in d["stop_gaps"][s])
                       )
                row["c3_plate_ld"] = ld
                if not okp:
                    row["ok"] = False
                    fails.append("C3 %s : plateau L/D %.3f sans butées des deux côtés (+ %s, − %s)"
                                 % (a, ld, d["stops"]["+"] or "aucune", d["stops"]["-"] or "aucune"))
        rows.append(row)
    # C2 : porte-à-faux aux contacts goupille/rainure, et à tout contact d'un corps en translation (crémaillère) ;
    # diagnostic : empilement complet, et lecture du nid restreinte aux racines (texte du contrat, hors verdict)
    prow, outs, text_fails = [], [], []
    out_of = _output_bodies(tower, asm, poses, L, LT) if L is not None else {}
    nest_text = set(roots)
    for c in pins:
        a_id, b_id, ze, P, nw = _contact(c, by, poses)
        rack = c["type"] == "rack_mesh"
        if rack and not any(info.get(asm[x], {}).get("translation") for x in (a_id, b_id)):
            continue                                   # engrènement ordinaire : hors du C2 (contrat § 6.7)
        pin, sp = by[a_id], by[b_id]
        dp, _ = _chain_disp(asm[pin["id"]], ze, info, nest)
        ds, _ = _chain_disp(asm[sp["id"]], ze, info, nest)
        tp, _ = _chain_disp(asm[pin["id"]], ze, info, nest_text)
        ts, _ = _chain_disp(asm[sp["id"]], ze, info, nest_text)
        fp, pp = _chain_disp(asm[pin["id"]], ze, info, nest, full=True)
        fs, ps = _chain_disp(asm[sp["id"]], ze, info, nest, full=True)
        row = {"pin": pin["id"], "slot_part": sp["id"], "driver": c.get("driver", "pignon"),
               "z_engagement": round(ze, 3)}
        if rack:
            row["type"] = "rack_mesh"
            row["direction"] = "le long de la crémaillère (roulement : angle du pignon)"
        notes, unbounded = [], False
        for side, pid in (("rainure" if not rack else "crémaillère", sp["id"]),
                          ("goupille" if not rack else "pignon", pin["id"])):
            dd = info.get(asm[pid], {})
            if not dd.get("translation"):
                continue
            v, nt, unb = _slider_disp(tower, by, dd, P, nw, ze, thrusts, asm[pid], poses, c)
            notes.append("côté %s (corps en translation) : %s" % (side, nt))
            unbounded |= unb
            if pid == sp["id"]:
                ds = ts = v
            else:
                dp = tp = v
        row["disp_pin_mm"] = None if dp is None else round(dp, 4)
        row["disp_slot_mm"] = None if ds is None else round(ds, 4)
        if notes:
            row["note"] = " ; ".join(notes)
        if dp is None or ds is None:                   # un côté non calculé : un contrôle non fait est un échec
            unbounded = True
        tot = None if unbounded else dp + ds
        row["disp_mm"] = None if tot is None else round(tot, 4)
        row["unbounded"] = unbounded
        row["ok"] = bool(tot is not None and tot <= PIN_DISP_MAX + 1e-12)
        if not row["ok"]:
            fails.append("C2 %s / %s : déport %s > %.3f" % (pin["id"], sp["id"], "non borné" if tot is None
                                                              else "%.4f mm" % tot, PIN_DISP_MAX))
        tt_ = None if (unbounded or tp is None or ts is None) else tp + ts
        row["disp_text_mm"] = None if tt_ is None else round(tt_, 4)
        if tt_ is None or tt_ > PIN_DISP_MAX + 1e-12:
            text_fails.append("%s / %s : %s" % (pin["id"], sp["id"], "non borné" if tt_ is None else "%.4f mm" % tt_))
        if fp is not None and fs is not None:
            row["stack_tilt_mm"] = round(fp + fs, 4)
            row["stack_play_mm"] = round(pp + ps + PT.PIN_PLAY / 2, 4)
        prow.append(row)
        key = out_of.get(asm[sp["id"]])
        if not rack and key and c["driver"] == "pin" and fp is not None and fs is not None:
            px, py, _ = poses[pin["id"]]
            sx, sy, _ = poses[sp["id"]]
            lever = float(np.hypot(px - sx, py - sy).min())
            for k in key:
                o = {"output": k, "pin": pin["id"], "follower": sp["id"], "lever_min_mm": round(lever, 3),
                     "err_tilt_deg": round(math.degrees((fp + fs) / lever), 4),
                     "err_tilt_play_deg": round(math.degrees((fp + fs + pp + ps + PT.PIN_PLAY / 2) / lever), 4)}
                if margins and k in margins:
                    o["margin_6_2_deg"] = round(margins[k], 4)
                outs.append(o)
    ok = not fails
    return {"ok": ok, "gating": True, "fails": fails,
            "criteria": {"C1_span_ratio": SPAN_RATIO, "C2_disp_max_mm": PIN_DISP_MAX, "C3_plate_ld": PLATE_LD,
                         "C3_thrust_gap_max_mm": THRUST_GAP_MAX, "fit_mm": PT.FIT, "fit_fine_mm": PT.FIT_FINE},
            "nest_roots": roots, "nest": sorted(nest), "bodies": rows, "pins": prow,
            "nest_reading": {
                "note": "hors verdict, décision du propriétaire attendue : le C2 s'arrête au nid coaxial, pris ici "
                        "comme le corps tenu par le bâti seul ET ses descendants coaxiaux (lecture plus large que la "
                        "définition du § 6.7, « un corps tenu par le bâti seul ») ; leurs basculements relatifs ne "
                        "comptent qu'au C1 (portée ≥ 1,5·D, étendu aux descendants) et au diagnostic. `disp_text_mm` "
                        "et ces chiffres : C2 avec la chaîne arrêtée aux seules racines (texte du contrat)",
                "descendants": sorted(nest - set(roots)),
                "ok_text": not text_fails, "fails_text": text_fails},
            "poorly_held": sorted(r["body"] for r in rows if r.get("span_rule") is False),
            "outputs_diagnostic": {
                "note": "hors verdict : empilement des basculements (et des jeux) de toute la chaîne jusqu'au bâti au "
                        "contact du suiveur de sortie, rapporté au bras de levier minimal ; le § 6.2 est nominal",
                "rows": outs}}


def _rot(t, v):
    """Vecteur local v (2,) tourné de t (tableau) : (S, 2)."""
    c, s_ = np.cos(t), np.sin(t)
    return np.stack([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1]], axis=-1)


def _contact(c, by, poses):
    """(pièce A, pièce B, z milieu de l'engagement, point de contact (S, 2), direction jugée (S, 2) unitaire).
    Goupille/rainure : A = goupille, B = pièce rainurée, direction = normale à la rainure. Crémaillère : A = pignon,
    B = crémaillère, point primitif, direction = le long de la crémaillère (un déport y fait tourner le pignon)."""
    if c["type"] == "rack_mesh":
        a, b = by[c["pinion"]], by[c["rack"]]
        zo = _zov(a["z"], b["z"])
        rx, ry, rt = (np.asarray(v, float) for v in poses[b["id"]])
        gx, gy = (np.asarray(v, float) for v in poses[a["id"]][:2])
        rel = np.stack(np.broadcast_arrays(gx - rx, gy - ry), axis=-1)
        qx = np.cos(rt) * rel[..., 0] + np.sin(rt) * rel[..., 1]            # centre du pignon, repère crémaillère
        py_ = b["rack"]["pitch_y"]                                            # point primitif (qx, pitch_y)
        P = np.stack([rx + np.cos(rt) * qx - np.sin(rt) * py_, ry + np.sin(rt) * qx + np.cos(rt) * py_], axis=-1)
        return a["id"], b["id"], 0.5 * (zo[0] + zo[1]), P, _rot(rt, (1.0, 0.0))
    pin, sp = by[c["pin"]], by[c["slot_part"]]
    zo = _zov(pin["z"], sp["z"])
    _, _, pt = (np.asarray(v, float) for v in poses[sp["id"]])
    s2 = sp["slots"][c.get("slot", 0)]
    v = np.subtract(s2["b"], s2["a"]) / math.dist(s2["a"], s2["b"])
    sw = _rot(pt, v)
    gx, gy = (np.asarray(w, float) for w in poses[pin["id"]][:2])
    P = np.stack(np.broadcast_arrays(gx, gy), axis=-1)
    return pin["id"], sp["id"], 0.5 * (zo[0] + zo[1]), P, np.stack([-sw[..., 1], sw[..., 0]], axis=-1)


def _face_tilt(rings, u):
    """Basculement maximal (rad, gradient de z selon u ≥ 0) d'un corps plan retenu par des butées : rings =
    [(centre (2,), r_in, jeu, sens)] (sens « + » : butée au-dessus du corps, « − » : au-dessous). Pour toute paire
    (i au-dessus, k au-dessous), θ·((c_i − c_k)·u + r_in,i + r_in,k) ≤ j_i + j_k (bras de levier pris au rayon
    intérieur des anneaux : borne par excès de θ). inf si aucune paire ne retient ce sens."""
    best = math.inf
    for ci, ri, ji, si in rings:
        if si != "+":
            continue
        for ck, rk, jk, sk in rings:
            if sk != "-":
                continue
            lever = float(np.dot(np.subtract(ci, ck), u)) + ri + rk
            if lever > 1e-9:
                best = min(best, (ji + jk) / lever)
    return best


def _slider_disp(tower, by, d, P, nw, ze, thrusts, body, poses, c=None):
    """Déport (mm) selon la direction nw (S, 2) au point P (S, 2), à la hauteur ze, d'un corps en translation guidé
    par des goujons fixes (d : son entrée de _locate ; thrusts : butées du § 6.7). Renvoie (déport ou None si non
    borné, note, non borné ?). Composantes : rotation dans le plan dans le jeu des goujons (β = 2c/entraxe, autour
    de leur milieu) ; basculement autour de la glissière d (α_d = min(2c/engagement, butées)) : déport selon sa
    normale n ; basculement autour de n (α_n, butées seules : la rainure des goujons est libre selon d) : déport
    selon d. Le bras de levier des basculements est la distance de ze au plan des goujons (zone guidée : les faces
    de butée limitent α, pas la translation). Sans butées qui le retiennent, α_n est non borné."""
    studs = d["studs"]
    if c is not None and c in studs:
        return 0.0, "goujon de guidage : son engagement est la zone guidée", False
    st = studs[0]
    rack = by[st["slot_part"]]
    rx, ry, rt = (np.asarray(v, float) for v in poses[rack["id"]])
    sl = rack["slots"][st.get("slot", 0)]
    u = np.subtract(sl["b"], sl["a"]) / math.dist(sl["a"], sl["b"])          # direction d (repère local)
    t0 = float(rt.flat[0])
    dw = np.array([math.cos(t0) * u[0] - math.sin(t0) * u[1], math.sin(t0) * u[0] + math.cos(t0) * u[1]])
    dn = np.array([-dw[1], dw[0]])
    pts = np.array([[float(np.asarray(poses[s["pin"]][0]).flat[0]), float(np.asarray(poses[s["pin"]][1]).flat[0])]
                    for s in studs])
    gaps = [rack["slots"][s.get("slot", 0)]["hw"] - by[s["pin"]]["pin_r"] for s in studs]
    cr = max(gaps)                                                            # jeu radial des goujons
    span = float(max(abs((p - q) @ dw) for p in pts for q in pts))
    zs = [_zov(by[s["pin"]]["z"], rack["z"]) for s in studs]
    zg = (min(z[0] for z in zs), max(z[1] for z in zs))
    eng = min(z[1] - z[0] for z in zs)
    beta = 2 * cr / span if span > 0 else math.inf                           # rotation dans le plan
    rings = []                                                                # butées corps ↔ bâti
    for t in thrusts:
        if t["part"] == body and t["stop"] == ROOT:
            sense, owner = t["side"], t["part_id"]
        elif t["stop"] == body and t["part"] == ROOT:
            sense, owner = ("-" if t["side"] == "+" else "+"), t["part_id"]
        else:
            continue
        ox, oy, _ = poses[owner]
        rings.append(((float(np.asarray(ox).flat[0]), float(np.asarray(oy).flat[0])), t["r_in"], t["gap"], sense))
    a_n = max(_face_tilt(rings, dw), _face_tilt(rings, -dw))                  # autour de n (gradient selon d)
    a_dn = max(_face_tilt(rings, dn), _face_tilt(rings, -dn))                 # autour de d (gradient selon n)
    a_d = min(2 * cr / eng if eng > 0 else math.inf, a_dn)
    C = pts.mean(axis=0)
    h = _dist(ze, zg)
    sw = np.stack([nw[..., 1], -nw[..., 0]], axis=-1)                         # ⟂ nw
    rot = float(np.max(beta * np.abs(np.sum((P - C) * sw, axis=-1))))         # β × bras de levier
    tilt_d = float(np.max(a_d * h * np.abs(nw @ dn)))
    across_d = float(np.max(np.abs(nw @ dw)))
    note = ("rotation dans le jeu des goujons β = %.3f mrad (entraxe %.2f mm) : %.4f mm ; basculement autour de la "
            "glissière α = %.2f mrad (engagement %.2f mm%s), à %.2f mm du plan des goujons : %.4f mm"
            % (1e3 * beta, span, rot, 1e3 * a_d, eng, ", butées" if a_dn < 2 * cr / eng else "", h, tilt_d))
    if h > 1e-9 and across_d > 1e-9:
        if not math.isfinite(a_n):
            return None, note + (" ; basculement autour de la normale à la glissière non retenu (aucune butée ; "
                                 "rainure des goujons libre selon d), déport non borné"), True
        tilt_n = float(np.max(a_n * h * np.abs(nw @ dw)))
        return rot + tilt_d + tilt_n, note + (" ; basculement autour de la normale à la glissière retenu par %d "
                                             "butées α = %.3f mrad : %.4f mm" % (len(rings), 1e3 * a_n, tilt_n)), False
    return rot + tilt_d, note, False


def _reach(tower, asm, a, ref, poses):
    """Plus grande distance des pièces du corps a à son axe de palier (état 0, mm) : × α_rel = battement axial."""
    pid, at = ref
    x, y, t = (float(np.asarray(v)[0]) for v in poses[pid])
    ax = (x + math.cos(t) * at[0] - math.sin(t) * at[1], y + math.sin(t) * at[0] + math.cos(t) * at[1])
    r = 0.0
    for p in tower.parts:
        if asm[p["id"]] != a:
            continue
        px, py, pt = (float(np.asarray(v)[0]) for v in poses[p["id"]])
        for sh in p["shapes"]:
            q = np.asarray(sh["outer"], float)
            wx = px + math.cos(pt) * q[:, 0] - math.sin(pt) * q[:, 1]
            wy = py + math.sin(pt) * q[:, 0] + math.cos(pt) * q[:, 1]
            r = max(r, float(np.hypot(wx - ax[0], wy - ax[1]).max()))
    return r


def _output_bodies(tower, asm, poses, L, LT):
    """{assemblage: [sorties]} : corps dont l'angle EST une sortie (à 1e-6 rad près sur tous les états)."""
    out = tower.outputs_mech(L, LT)
    res = {}
    seen = set()
    for pid, a in asm.items():
        if a in seen or a == ROOT:
            continue
        seen.add(a)
        th = poses[pid][2]
        for k, v in out.items():
            if k.startswith("phi"):
                continue
            if float(np.abs(F.wrap(F.lon_of_theta(th) - v)).max()) < 1e-6:
                res.setdefault(a, []).append(k)
    return res
