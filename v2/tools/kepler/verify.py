"""Vérification des tours de Kepler (contrat § 6) → spec/kepler_report.json.

Usage (depuis v2/) : $PY tools/kepler/verify.py [--quick] [--towers earth,venus,…] [--all] [--out FICHIER]
(--quick et --towers exigent --out : seul le contrôle complet écrit spec/kepler_report.json)
Code de sortie ≠ 0 si un contrôle d'une tour construite échoue (ou, avec --all, si une tour est « à faire »).
Les tours « à faire » (module absent ou build() non écrit) sont rapportées comme telles ; elles ne font pas échouer
les autres, mais le champ global `complete` est faux et `ok_all_towers` aussi.

Bloc de tête du rapport : `build_status` dit seulement si la tour se construit (« construite » ou « à faire : … ») ;
`check_status` donne le verdict des contrôles (« ok », « échec », « à faire : … ») et `failed_towers` la liste des
tours en échec. Le verdict global est `ok` (tours construites et contrôles globaux).
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import arch as AR  # noqa: E402
import arch_sense as AS  # noqa: E402
import check_laws as CK  # noqa: E402
import check_space as CS  # noqa: E402
import de441 as DE  # noqa: E402
import frame as F  # noqa: E402
import geom2d as G  # noqa: E402
import motion as MO  # noqa: E402
import support as SU  # noqa: E402


def log(*a):
    print(*a, flush=True)


def check_tower(t, items, quick):
    t0 = time.time()
    L, LT, info = CS.states(t.name, quick)
    rng = np.random.default_rng(12345)
    n_rand = 5000 if quick else 20000
    Lr, LTr = rng.uniform(-20, 20, n_rand), rng.uniform(-20, 20, n_rand)
    if t.name == "earth":
        Lr = LTr
    res = {"states": info}
    res["exactness"] = CK.exactness(t, np.concatenate([L, Lr]), np.concatenate([LT, LTr]))
    res["ephemerides"] = CK.ephemerides(t, quick)
    poses = t.pose_all(L, LT)
    res["contacts"] = CK.contacts(t, poses, L, LT, items)
    prep = CS.prepared(t)
    rows, worst = CS.own_interference(t, poses, prep)
    res["interference"] = {"ok": all(r["ok"] for r in rows), "pairs": len(rows), "worst": worst,
                           "fails": [r for r in rows if not r["ok"]], "clear_mm": CS.CLEAR}
    res["linked_clearance"] = CS.linked_clearance(t, poses, prep)
    res["layers"] = CS.layers_check(t)
    res["plates"] = CS.plates_check(t, poses)
    res["seating"] = CS.seat_check(t)
    res["envelope"] = CS.radial_check(t, poses)
    sw = CS.swept(t, poses, prep)
    arows, aworst = CS.arch_check(t, poses, prep, items, sw)
    res["architecture"] = {"ok": all(r["ok"] for r in arows), "pairs": len(arows), "worst": aworst,
                           "fails": [r for r in arows if not r["ok"]]}
    res["fabrication"] = CS.fab_check(t)
    eph = res["ephemerides"]
    margins = {k: eph[k]["limit_deg"] - eph[k]["max_deg"] for k in ("geo", "helio", "sun") if k in eph}
    res["support"] = SU.analyse(t, poses, L, LT, margins)    # tenue : guidage, butées, porte-à-faux (§ 6.7)
    keys = ["exactness", "ephemerides", "contacts", "interference", "linked_clearance", "layers", "plates",
            "seating", "envelope", "architecture", "fabrication", "support"]
    if hasattr(t, "extra_checks"):                    # contrôles propres à une tour (résolveur de Mercure…)
        res["mechanism"] = t.extra_checks(np.concatenate([L, Lr]), np.concatenate([LT, LTr]))
        keys.append("mechanism")
    ok = all(res[k]["ok"] for k in keys)
    res["de441"] = DE.machine_vs_de441(t)              # diagnostic hors verdict : la machine contre le vrai ciel
    for k in ("geo", "sun", "helio"):
        if k in res["de441"]:
            lim = res["ephemerides"][k]["limit_deg"]
            res["de441"][k]["seuil_6_2_deg"] = lim
            res["de441"][k]["au_dela_du_seuil_6_2"] = bool(res["de441"][k]["machine_max_deg"] > lim)
    rc = list(getattr(t, "requested_changes", []) or [])
    for f in res["support"]["fails"]:
        rc.append("tenue mécanique (§ 6.7) : " + f)
    if not eph["ok"]:
        dg = eph["diagnostic"]
        bad = [k for k in ("geo", "helio", "sun") if k in eph and not eph[k]["ok"]]
        txt = ", ".join("%s %.4f° > %.4f°" % (k, eph[k]["max_deg"], eph[k]["limit_deg"]) for k in bad)
        rates = ", ".join("%s %+.4f°/siècle" % (k.split("_")[-1], v) for k, v in dg.items() if k.startswith("rate_"))
        mech = ", ".join("%s %.4f°" % (k, dg[k + "_max_deg"]) for k in bad)
        own = all(dg[k + "_ok"] for k in bad)
        rc.append("éphémérides 2000–2100 hors budget (%s). Décomposition : avec les longitudes moyennes de la "
                  "référence d'ephem.py (DE441) au lieu des taux des trains, le mécanisme seul donne %s (%s) ; "
                  "écart de taux dû à la denture : %s."
                  % (txt, mech, "dans le budget : l'excès vient du choix de denture" if own
                     else "HORS budget : le mécanisme lui-même", rates))
    for r in res["interference"]["fails"]:
        rc.append("interférence %s / %s : %.3f mm < %.1f" % (r["a"], r["b"], r["min_mm"], CS.CLEAR))
    for r in res["architecture"]["fails"]:
        rc.append("collision avec l'architecture %s / %s : %.3f mm" % (r["part"], r["item"], r["min_mm"]))
    for b in res["envelope"]["bad"]:
        rc.append("encombrement %s (%s) : r = %.3f > %.1f" % (b["id"], b["layer"], b["r"], b["limit"]))
    res["summary"] = {"ok": ok, "failed": [k for k in keys if not res[k]["ok"]], "seconds": round(time.time() - t0, 1),
                      "n_parts": len(t.parts), "params": t.params}
    return ok, res, rc, poses, prep, sw


def inter_tower(built, cache):
    """Pièces de tours différentes dont les z se recouvrent : disques balayés (borne sûre) ; si la borne ne suffit pas,
    distance sur un produit d'états sous-échantillonné (signalé)."""
    rows = []
    for i in range(len(built)):
        for j in range(i + 1, len(built)):
            ta, tb = built[i], built[j]
            for pa in ta.parts:
                for pb in tb.parts:
                    if CS.z_gap(pa["z"], pb["z"]) <= -0.3 + 1e-9:
                        continue
                    (ca, ra), (cb, rb) = cache[ta.name][2][pa["id"]], cache[tb.name][2][pb["id"]]
                    gap = float(np.hypot(*(ca - cb)) - ra - rb)
                    if gap >= CS.CLEAR:
                        continue
                    xa, xb = cache[ta.name][0][pa["id"]], cache[tb.name][0][pb["id"]]
                    ia, ib = np.meshgrid(np.arange(0, len(xa[0]), 97), np.arange(0, len(xb[0]), 89))
                    pose_a = tuple(v[ia.ravel()] for v in xa)
                    pose_b = tuple(v[ib.ravel()] for v in xb)
                    d = G.min_distance(cache[ta.name][1][pa["id"]], cache[tb.name][1][pb["id"]], pose_a, pose_b)
                    rows.append({"a": pa["id"], "b": pb["id"], "swept_gap_mm": round(gap, 3),
                                 "sampled_min_mm": round(float(d.min()), 4), "ok": False,
                                 "note": "disques balayés trop proches : contrôle par produit d'états échantillonné"})
    return {"ok": not rows, "rows": rows}


def arch_link_sense(built):
    """Liaisons « fixed » tour → architecture : même sens de rotation que la pièce de scene.json (arch_sense.py)."""
    rows = [r for t in built for r in AS.check(t)]
    bad = [r for r in rows if not r["ok"]]
    res = {"ok": not bad, "n": len(rows), "tol_deg": AS.TOL_DEG, "rows": rows}
    if any(r["item"].startswith("geo_") for r in bad):
        res["cause"] = ("la sortie géocentrique des tours tourne comme trains.json <p>_geo (phys +1, −λ autour de +z) ; "
                        "scene.json doit animer geo_<p>#z0 de même : renvoi geo_<p> monté en U (conique du carrousel "
                        "sous le sommet, architecture.carousel ; scene_model.check_geo_sources) ; régénérer "
                        "architecture.json et scene.json")
    return res


def export_sync(built):
    """spec/kepler.json à jour : mêmes tours, mêmes pièces (ids, z, lois, pivots, formes) que l'export recalculé."""
    import export as EX
    if not os.path.isfile(F.KEPLER_JSON):
        return {"ok": False, "error": "spec/kepler.json absent : lancer tools/kepler/export.py"}
    with open(F.KEPLER_JSON) as f:
        disk = json.load(f)["towers"]
    fresh = {t.name: EX.tower_json(t) for t in built}
    bad = [p for p in fresh if p not in disk or json.loads(json.dumps(fresh[p])) != disk[p]]
    return {"ok": not bad, "stale_towers": bad,
            "note": "relancer tools/kepler/export.py" if bad else "spec/kepler.json conforme aux outils"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--towers", default="")
    ap.add_argument("--all", action="store_true", help="échoue si une tour est « à faire »")
    ap.add_argument("--out", default=None, help="défaut : spec/kepler_report.json (exécution complète seulement)")
    a = ap.parse_args(argv)
    names = [x for x in a.towers.split(",") if x] or MO.ORDER
    if a.out is None:
        if a.quick or names != MO.ORDER:
            # une exécution partielle ou --quick ne remplace pas le rapport complet publié
            ap.error("--quick ou --towers : donner --out FICHIER (spec/kepler_report.json est réservé à "
                     "l'exécution complète)")
        else:
            a.out = F.REPORT_JSON
    status = {p: s for p, s in MO.status().items() if p in names}       # construction seulement (pas les contrôles)
    built = MO.built_towers(names)
    all_built = MO.built_towers()
    items, arep = AR.apply_overrides(all_built)
    report = {"meta": {"generated_by": "v2/tools/kepler/verify.py", "date": datetime.date.today().isoformat(),
                       "quick": a.quick, "contract": "v2/tools/kepler/CONTRACT.md § 6"},
              "build_status": build_status(status), "arch_overrides": arep, "towers": {}}
    ok_built, cache = True, {}
    for t in built:
        log("· %s …" % t.name)
        ok, res, rc, poses, prep, sw = check_tower(t, items, a.quick)
        cache[t.name] = (poses, prep, sw)
        report["towers"][t.name] = {"ok": ok, "status": "ok" if ok else "échec", "requested_changes": rc,
                                    "checks": res}
        ok_built = ok_built and ok
        log("  %s : %s (%s s) %s" % (t.name, "OK" if ok else "ÉCHEC", res["summary"]["seconds"],
                                     ", ".join(res["summary"]["failed"])))
    for p, s in status.items():
        if s != "ok":
            report["towers"][p] = {"ok": None, "status": s, "requested_changes": [], "checks": {}}
            log("  %s : %s" % (p, s))
    moved = arep["overridden"]
    ai = CS.arch_internal_check(items, moved)
    report["global"] = {"arch_moved_vs_arch": {"ok": all(r["ok"] for r in ai), "rows": ai},
                        "inter_tower": inter_tower(built, cache),
                        "unknown_override_ids": {"ok": not arep["unknown"], "ids": arep["unknown"]}}
    report["global"]["export_sync"] = export_sync(built)
    report["global"]["arch_link_sense"] = arch_link_sense(built)
    report["machine_vs_de441"] = {
        "note": "diagnostic hors verdict (n'entre pas dans ok) : écart max de la machine au ciel réel (DE441, pas de "
                "10 j), à comparer au seuil § 6.2, qui est mesuré contre le modèle képlérien d'ephem.py",
        "towers": {t: {k: v for k, v in r["checks"]["de441"].items() if k in ("geo", "sun", "helio")}
                   for t, r in report["towers"].items() if r.get("checks", {}).get("de441")}}
    summarize(report, status, ok_built, names=names, quick=a.quick)
    report = _ordered(report)
    with open(a.out, "w") as f:
        json.dump(report, f, indent=1, ensure_ascii=False, default=_js)
    log("rapport : %s — ok = %s, tours en échec : %s, à faire : %s"
        % (a.out, report["ok"], ", ".join(report["failed_towers"]) or "aucune", ", ".join(report["todo"]) or "aucune"))
    return exit_code(report, a.all)


def build_status(status):
    """MO.status() → {tour: "construite" | "à faire : …"} (sans ambiguïté avec le verdict des contrôles)."""
    return {p: ("construite" if s == "ok" else s) for p, s in status.items()}


def summarize(report, status, ok_built, names=None, quick=False):
    """Verdicts du rapport à partir des résultats par tour (`towers.<p>.ok`) et des contrôles globaux :
    `check_status` {tour: "ok" | "échec" | "à faire : …"}, `failed_towers`, `ok`, `complete`, `ok_all_towers`, `todo`,
    `conforme_contrat`.

    `complete`, `ok_all_towers` et `conforme_contrat` portent sur les 8 tours du contrat : une exécution partielle
    (--towers) ou allégée (--quick : grille 24 × 24 < 72 × 72 exigés, pas de 2 j) ne peut pas les rendre vrais ; les
    tours non examinées sont listées dans `not_checked`."""
    towers = report["towers"]
    check = {}
    for p, s in status.items():
        if s != "ok":
            check[p] = s
        elif p not in towers or towers[p]["ok"] is not True:      # tour construite mais non vérifiée : échec
            check[p] = "échec"
        else:
            check[p] = "ok"
    failed = [p for p, v in check.items() if v == "échec"]
    todo = [p for p, s in status.items() if s != "ok"]
    gok = all(v["ok"] for v in report.get("global", {}).values())
    report["check_status"] = check
    report["failed_towers"] = failed
    report["ok"] = bool(ok_built and gok and not failed)
    skipped = [p for p in MO.ORDER if p not in (names if names is not None else MO.ORDER)]
    report["not_checked"] = skipped
    report["complete"] = not todo and not skipped
    report["ok_all_towers"] = bool(report["ok"] and report["complete"])
    report["conforme_contrat"] = bool(report["ok_all_towers"] and not quick)
    report["todo"] = todo
    return report


def exit_code(report, require_all=False):
    """0 si tout est vert ; 1 si une tour construite ou un contrôle global échoue (ou, avec --all, une tour à faire)."""
    return 1 if (not report["ok"]) or report["failed_towers"] or (require_all and report["todo"]) else 0


def _ordered(report):
    """Verdicts en tête du fichier (lisibles sans parcourir les chiffres)."""
    head = ["meta", "ok", "complete", "ok_all_towers", "conforme_contrat", "failed_towers", "todo", "not_checked",
            "check_status", "build_status", "machine_vs_de441"]
    out = {k: report[k] for k in head if k in report}
    out.update((k, v) for k, v in report.items() if k not in out)
    return out


def _js(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


if __name__ == "__main__":
    sys.exit(main())
