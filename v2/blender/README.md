# Anticythère 2.0 — la maquette 3D et les preuves Lean

> ⚠️ **Ce n'est pas une reconstruction historique.** C'est la machine moderne de `v2/`, construite dans Blender
> à partir de l'architecture vérifiée (`v2/spec/architecture.json`, version 4).

Les conventions communes sont dans [`CONTRACT.md`](CONTRACT.md) :
- repère et unités ;
- temps, compté en jours depuis J2000 ;
- sens de rotation, comme dans la v1 ;
- schéma de `scene.json` et découpage en modules.

## Construire et vérifier

```
PY=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
BL=/Applications/Blender.app/Contents/MacOS/Blender
cd ~/antikythera/v2
$PY tools/architecture.py                    # → spec/architecture.json (placement déterministe, ~1 min)
$PY tools/scene_model.py                     # architecture.json → spec/scene.json (taux, sens, phases)
python3 tools/make_lean_v2.py && (cd lean && lake build)   # 256 théorèmes, dont les entraxes réellement placés
$PY -m unittest discover -s tests            # 139 tests (scène, éphémérides, tours de Kepler)
$PY tools/kepler/verify.py                   # tours de Kepler → spec/kepler_report.json (≈ 4 à 6 min)
$BL -b --factory-startup --python-exit-code 1 -P blender/build_v2.py          # → out/v2.blend
$BL -b out/v2.blend --python-exit-code 1 -P blender/check.py -- --samples 24   # → out/check.json
$BL -b out/v2.blend --python-exit-code 1 -P blender/render_v2.py [-- --quick]  # → out/renders/
```

## Ce que contient la maquette

Mesuré sur la maquette du 2026-10-08 (phase K2 : tours de Kepler intégrées, architecture actuelle avec le montage en
U des renvois `geo_<p>`) ; `out/build_report.json`, `out/check.json`.

- **392 pièces de la mécanique hors tours.**
  - 145 roues droites à développante de 30°, avec dents vraies, jeu de 0,03 mm et fenêtres d'allègement ;
  - 19 couronnes de moyeu et 72 coniques ;
  - 72 arbres, 14 tubes et 8 axes de tour ;
  - 40 tringles et 6 platines percées.
- **327 pièces des 8 tours de Kepler** (`spec/kepler.json`), à la place de 15 blocs (`uak_<p>`, `mod_<p>`,
  `terre_maitre`) et des 8 roues `orr_<p>#prise_axe` : 54 roues, 14 bras rainurés, 14 manivelles, 15 suiveurs,
  24 disques d'Oldham, 24 goupilles, 43 arbres, 18 tubes, 22 bras, 96 paliers et bagues, une crémaillère et deux
  coulisseaux.
- **13 blocs translucides étiquetés.** Ce sont les mécanismes encore « à dessiner » : cascade de la Lune, temps,
  calendrier, Laplace, horloge, équation du temps…
- **135 objets de faces :**
  - le cadran avant, avec ses 10 aiguilles, la boule de phase, l'anneau tropique, l'horloge 24 h, l'équation du
    temps et le cadran de Jupiter ;
  - les cadrans arrière : calendrier grégorien, éclipses, Saros et Exeligmos ;
  - l'orrery du couvercle, avec le tellurion, le bras de la Lune et l'aiguille d'ombre ;
  - la caisse en chêne et la manivelle.
- **L'animation** (889 objets).
  - Un contrôleur `V2_Controleur` porte `jours`, compté depuis J2000. L'animation couvre 2026, à raison d'une image
    par jour.
  - 238 pièces linéaires sont pilotées par l'expression `−2π · phys · |taux| · jours + phase`, avec les taux exacts
    de `trains.json`.
  - 377 objets suivent les tours (motion « kepler ») : 257 pièces mobiles des tours, cuites jour par jour depuis
    `tools/kepler/motion.py` (plus grand pas 0,29 rad), et 120 pièces menées. Ce sont les roues `orr_<p>#prise` et
    leurs coniques d'onglet, puis la chaîne entière de chaque sortie (`kepler_build.law_followers`) : collerette →
    `geo_<p>#z0` → renvoi → carrousel → aiguille ; plateau du Soleil → `axe_soleil` → aiguilles du Soleil ; prise →
    tringle → bras de l'orrery.
  - Restent cuites depuis `tools/ephem.py` (49 objets) : la Lune et le Dragon, les cadrans du temps, du calendrier,
    des éclipses et de Jupiter, la boule de phase, l'anneau tropique, l'équation du temps.

## Ce qui a été vérifié (`out/check.json`)

| Contrôle | Résultat |
|---|---|
| Maillages (variétés, sans face d'aire nulle ni en aiguille, volume positif) | 781 objets, 0 défaut (dont les 327 pièces des tours, contrôle strict) |
| Couples engrenés, BVH sur 24 instants répartis sur un tour | **162 contacts** (96 couples droits, dont 37 avec une roue des tours, 66 contacts couronne/conique), **0 recouvrement** ; jeu minimal 0,004 mm |
| Recouvrements statiques entre pièces non liées | 557 paires testées, 0 collision |
| Tours de Kepler : interférences sur la grille d'états (L, LT) | 61 états (grille 7 × 7 et 12 instants de 2026), 16 324 paires (9 437 entre pièces des tours, 6 887 avec la scène), 23 121 tests BVH, **0 collision** ; grille de contrôle plus fine (20 × 20 et 52 instants, `--kepler-states 400 --kepler-traj 52`) : 171 364 tests, 0 collision |
| Angles relus contre la formule du contrat | écart max 4,8·10⁻⁷ rad |
| Tours : images clés relues contre `motion.pose` | 1,1·10⁻⁵ mm, 1,9·10⁻⁶ rad (float32) |
| Taux des trains recalculés depuis la sortie | égaux à ceux de Y ou J (`trains.json`) à 10⁻¹² près |

**Aiguilles menées par les tours.** Chaque aiguille montre la sortie de sa tour, calée au 2026-01-01 sur la longitude
de la machine (`motion.outputs`). Écart maximal à `ephem.py` sur 2026, jour par jour (`law_followers` de
`out/build_report.json`) :

| Sortie | Mercure | Vénus | Mars | Jupiter | Saturne | Uranus | Neptune | Soleil |
|---|---|---|---|---|---|---|---|---|
| Aiguille (géocentrique) | 0,198° | 0,170° | 0,046° | 0,029° | 0,067° | 0,012° | 0,013° | 0,007° |
| Bras de l'orrery (héliocentrique) | 0,225° | 0,052° | 0,044° | 0,032° | 0,053° | 0,011° | 0,012° | 0,007° (Terre) |

La chaîne mécanique transmet la sortie sans écart (calage constant, vérifié à 10⁻⁶ °). Côté orrery, la roue
`orr_<p>#prise` est calée par sa denture : le calage tombe juste pour les 7 planètes, avec un demi-pas (5,625°) pour
la Terre, rattrapé au serrage du bras sur son arbre.

## Éphémérides (`tools/ephem.py`)

Depuis le 2026-10-07, `ephem.py` prend pour longitudes moyennes le même ajustement DE441 2000–2100 que les trains
(décision du propriétaire) ; les autres éléments restent ceux de la table 1 de JPL. Écart maximal sur 2000–2100,
contre JPL Horizons (DE441, `research/sources/horizons/`, pas de 10 j), mesuré par `tests/test_ephem.py` :

| Corps | Géocentrique | dont jusqu'en 2050 | Héliocentrique | Avant (longitudes de la table 1, géocentrique) |
|---|---|---|---|---|
| Soleil | 0,006° | — | — | 0,007° |
| Mercure | 0,012° | 0,011° | 0,009° | 0,013° |
| Vénus | 0,015° | 0,015° | 0,008° | 0,020° |
| Mars | 0,053° | 0,053° | 0,030° | 0,053° |
| Jupiter | 0,14° | 0,14° | 0,11° | 0,18° |
| Saturne | 0,24° | 0,17° | 0,21° | 0,37° |
| Uranus | 0,038° | 0,038° | 0,036° | 0,059° |
| Neptune | 0,023° | 0,022° | 0,022° | 0,026° |

Ce qui reste (Jupiter, Saturne surtout) vient des perturbations mutuelles et du mouvement réflexe du Soleil, absents
d'un modèle képlérien. **Les aiguilles des planètes et du Soleil sont menées par les tours** (ci-dessus) : leur
écart au ciel est celui des tours, simulées par leur cinématique exacte, à 0,26° au plus de DE441 (Saturne ;
`machine_vs_de441` de `spec/kepler_report.json`, `study/kepler.md` § 1). Les autres sorties sont cuites depuis ces
éphémérides.

**Les autres sorties :**
- **Lune** : termes principaux de Meeus. L'écart reste sous 0,36° (0,352° au plus) contre la formule de l'Almanach,
  à toutes les phases.
- **Calendrier** : exact.
- **Lunes de Jupiter** : longitudes moyennes, à environ 1° près.

## Preuves Lean 4 (`v2/lean/`)

`python3 tools/make_lean_v2.py` génère **208 théorèmes** depuis `trains.json` et `architecture.json`.
`Mechanisms.lean`, écrit à la main, en ajoute **48** : **256 théorèmes** en tout.

| Fichier | Théorèmes |
|---|---|
| Kinematics | 4 |
| Ratios | 57 |
| Rates | 46 |
| Identities | 23 |
| Architecture | 78 |
| Mechanisms (écrit à la main) | 48 |
| **Total** | **256** |

`Architecture` couvre les bus 1:1, les reprises par pignon fou, les entrées du bloc Lune, la précession, le sens
signé des renvois geo_<p> (`sens_geo_*`) et les entraxes des modules changés. `Mechanisms` prouve les identités exactes des mécanismes non linéaires : module
vectoriel (G − O = s·(planète − Terre)), ellipse à deux bras, équation de Kepler (solution unique et continue, sans
point mort), équant bissecté, accouplement d'Oldham et joint de Hooke (= réduction à l'équateur).

`lake build` compile sans avertissement. Mathlib vient par chemin de `lean/`, sans téléchargement. L'audit vérifie que
les 256 théorèmes ne dépendent que des axiomes `propext`, `Classical.choice` et `Quot.sound`.

`tools/lean_v2_mutation_test.py` change un nombre de dents ; la compilation doit alors échouer. L'intégration
continue est dans `.github/workflows/lean-v2.yml`.

## Tours de Kepler (phase K2)

`v2/spec/kepler.json` existe depuis la phase K1 (`study/kepler.md`) : 8 tours, 327 pièces. `build_v2.py` remplace
les blocs `uak_<p>`, `mod_<p>` et `terre_maitre` (15 blocs) et les roues `orr_<p>#prise_axe` par les pièces dessinées
(`kepler_build.py`), les anime avec leur vraie loi (motion « kepler », clés tirées de `tools/kepler/motion.py`), mène
par elles la chaîne de chaque sortie, et `check.py` cherche leurs interférences sur une grille de l'espace d'état
(L, LT) (section `kepler` de `out/check.json`). Détails : [`CONTRACT.md`](CONTRACT.md) § 8.

**Fait le 2026-10-08** : scène reconstruite avec la spec actuelle, contrôlée et rendue (chiffres ci-dessus). Deux
corrections du côté Blender en chemin : les pièces des tours faites de plusieurs îlots qui se recouvrent (bras 1,
porte-satellites de Mercure) sont réunies en 2D avant extrusion, car l'union booléenne 3D laissait des faces
dégénérées ; la roue-manivelle pleine de Mercure reçoit un point de Steiner au centre pour la même raison. Les pièces
couchées solidaires d'une roue menée (coniques d'onglet `orr_<p>#m0p`) suivent la tour sur leur propre canal.

```
$BL -b --factory-startup --python-exit-code 1 -P blender/test_kepler_build.py [-- --full]   # 11 tests (fausse tour ; 2 sur la vraie API ; 1 avec --full)
V2_KEPLER_SPEC=f.json V2_KEPLER_TOOLS=dossier V2_OUT=sortie $BL -b --factory-startup -P blender/build_v2.py
```

## Limites connues

- **Blocs non dessinés.** Les tours de Kepler sont construites ; les autres blocs restent des enveloppes : cascade
  lunaire, bloc du temps, calendrier, boîte de Laplace, différentiels. Leurs sorties (Lune, Dragon, cadrans du temps,
  du calendrier et des éclipses) montrent donc la valeur calculée par `ephem.py`, et non le mouvement des engrenages
  internes.
- **Couronnes et coniques simplifiées.** Elles sont dessinées comme des roues de champ et des troncs de cône dentés.
  Elles sont contrôlées par BVH, mais leurs profils ne sont pas exacts.
- **Planètes de l'orrery.** Leurs boules tournent sur leur rayon moyen et ne suivent pas les rainures elliptiques.
- **Éléments décoratifs absents :** la coulisse γ, les perles de la lunette et le voyant « bissextile ».
