# Tours de Kepler — note de conception (phases K1 et K2)

> Anticythère 2.0, machine moderne. Contrat : `v2/tools/kepler/CONTRACT.md`. Code : `v2/tools/kepler/`.
> Produits : `v2/spec/kepler.json` (export), `v2/spec/kepler_report.json` (vérification), tests
> `v2/tests/test_kepler.py`, `test_kepler_mars.py`, `test_kepler_mercury.py`, `test_kepler_support.py`. Les 8 tours
> sont construites : UAK
> maîtresse de la Terre, tour à équant générique (Vénus, Jupiter, Saturne, Uranus, Neptune ; § 2–9), Mars (EQE, § 10)
> et Mercure (résolveur de Kepler, § 11).
> Le rapport commence par les verdicts : `ok`, `complete`, `ok_all_towers`, `conforme_contrat`, `failed_towers`,
> `check_status` (résultat des contrôles, par tour) et `build_status` (la tour se construit-elle, sans plus) ;
> `verify.py` sort avec un code ≠ 0 dès qu'une tour ou un contrôle global échoue. Seule l'exécution complète écrit
> `spec/kepler_report.json` (`--quick` et `--towers` exigent `--out` et ne sont jamais `complete`).

## 1. Résultat en bref

Rapport complet du 2026-10-07 (`verify.py`, 72 × 72 états + 2026 jour par jour, éphémérides au pas de 1 j) :
**les 8 tours passent tous leurs contrôles**, y compris le contrôle de tenue mécanique ajouté le même jour (§ 6.7 du
rapport, `support.py`, § 9). Mars et Mercure y échouaient d'abord (critère C2 : porte-à-faux du point planète et de la
goupille G, porteurs à palier court ; pour Mercure aussi, basculement non retenu de la coulisse au maneton) : le bout
du bras 1 de Mars, les paliers du bras 1 et le guidage de la coulisse de Mercure ont été refaits (§ 9, § 10, § 11).
Une revue du même jour a fait ajouter des contrôles plus stricts (crémaillère de Mercure au C2, volume des tenons
d'Oldham, rainures hors des portées, C1 des descendants du nid) et retoucher Mercure en conséquence (goujons épaulés,
flasque du porte-satellites, Oldham F et O ; § 11.5). **Question ouverte** : ce verdict repose sur une lecture du
« nid » plus large que le texte du contrat ; lu au texte, le C2 échoue encore à la goupille G de sept tours (§ 9,
publié hors verdict). Le verdict global `ok` est **vrai** (`failed_towers` vide, `requested_changes` vide pour les 8 tours). Les contrôles
globaux passent tous, `global.arch_link_sense` compris (ci-dessous).

| Tour | Pièces | Lois (§ 6.1) | Éphémérides 2000–2100 contre ephem.py (§ 6.2) | Contre DE441 (diagnostic, pas 10 j) | § 6.3–6.7 | Verdict |
|---|---|---|---|---|---|---|
| Terre (maîtresse) | 13 | 2,5·10⁻¹⁴ rad | Soleil 0,0099° (seuil 0,022°) | Soleil 0,014° | tous OK | **OK** |
| Mercure | 71 | 5,7·10⁻¹³ rad ; G − O 1,1·10⁻¹¹ mm | géo 0,252° (0,322°), hélio 0,243° | géo 0,249°, hélio 0,244° | tous OK | **OK** |
| Vénus | 36 | 4,7·10⁻¹³ rad ; 5,1·10⁻¹² mm | géo 0,209° (0,262°), hélio 0,054° | géo 0,209°, hélio 0,059° | tous OK | **OK** |
| Mars | 63 | 1,1·10⁻¹³ rad ; 2,9·10⁻¹² mm | géo 0,273° (0,298°), hélio 0,070° | géo 0,247°, hélio 0,099° | tous OK | **OK** |
| Jupiter | 36 | 6,4·10⁻¹⁴ rad ; 6,2·10⁻¹³ mm | géo 0,073° (0,094°), hélio 0,057° | géo **0,163°**, hélio 0,132° | tous OK | **OK** |
| Saturne | 36 | 6,4·10⁻¹⁴ rad ; 3,2·10⁻¹³ mm | géo 0,077° (0,106°), hélio 0,065° | géo **0,256°**, hélio 0,229° | tous OK | **OK** |
| Uranus | 36 | 6,4·10⁻¹⁴ rad ; 2,8·10⁻¹³ mm | géo 0,046° (0,070°), hélio 0,044° | géo 0,058°, hélio 0,054° | tous OK | **OK** |
| Neptune | 36 | 6,4·10⁻¹⁴ rad ; 2,8·10⁻¹³ mm | géo 0,023° (0,034°), hélio 0,022° | géo **0,045°**, hélio 0,044° | tous OK | **OK** |

Marges du § 6.2 (seuil − écart) : la plus petite en valeur absolue est celle de **Neptune, 0,011°** (géo 0,023° pour
0,034°), puis la Terre 0,012° ; la plus petite **relative** est celle de **Mars, 0,025° (8 % du seuil)** (0,273° pour
0,298°). Elles sont inchangées par les retouches de tenue (aucune cinématique touchée : pièces ajoutées, paliers
allongés ou ajustés ; la chaîne 1:1 de Mars passe de 24-53-24 à 28-49-28 dents, même rapport et même bras A1).

**Référence des longitudes moyennes.** La première version du rapport donnait Saturne, Uranus et Neptune en échec
(géo 0,146°, 0,093°, 0,046°) : les trains visent les taux moyens ajustés sur DE441 2000–2100, ephem.py utilisait ceux
de la table 1 (écarts +0,085, +0,082, −0,041 °/siècle). `ephem.py` et les trains partagent désormais une seule
référence (ajustement DE441 2000–2100, `ephem.mean_longitude` ; L₀ de `frame.py` en est tiré ; avenant du § 2 du
contrat), plus proche de DE441 pour les 7 planètes : écart géocentrique max d'ephem.py à DE441 Jupiter 0,177° →
0,140°, Saturne 0,368° → 0,239°, Uranus 0,059° → 0,038°, Neptune 0,026° → 0,023°. Le seuil du § 6.2 n'a pas été
touché. Il ne reste dans le § 6.2 que la denture (écart de taux des trains à la référence : Terre −0,0004, Mercure
−0,008, Vénus −0,0009, Mars +0,0060, Jupiter −0,0022, Saturne +0,0040, Uranus +0,0052, Neptune −0,0089 °/siècle)
et les mécanismes.

**Le § 6.2 ne dit pas l'écart au ciel réel.** Contre DE441, Jupiter, Saturne et Neptune dépassent le seuil du § 6.2
(colonne « contre DE441 », en gras) : perturbations mutuelles et mouvement réflexe du Soleil, absents d'un modèle
képlérien (§ 9). Ces chiffres sont publiés hors verdict (`machine_vs_de441` du rapport).

**Sens de la sortie géocentrique (corrigé le 2026-10-07).** La collerette de la tour (`<p>#collerette_geo`, calée
sur `geo_<p>#z0`) tourne comme `trains.json` `<p>_geo` (phys +1, θ = π/2 − λ). `scene.json` animait `geo_<p>#z0` en
sens inverse (dérive jusqu'à 180° en 2026) : le renvoi con → con → ext n'avait pas reçu le réglage prévu. Le réglage
est fait côté carrousel (montage en U) : l'arbre `car_<p>` descend sous le sommet de la tringle (z 251, pivot sur P1),
et sa conique y engrène, si bien que le renvoi conique inverse. Ainsi z0, la tringle et `#m1q` tournent à +1,
`car_<p>` à −1 et l'aiguille `tube_<p>` à +1. `lunette#z0`, au-dessus de `geo_jupiter#m1p`, tourne désormais à
l'envers ; son sens se règle à l'entrée du bloc de Laplace. Dérive 2026 : Me 0,185°, Vé 0,158°, Ma 0,041°, Ju 0,038°,
Sa 0,020°, Ur 0,004°, Ne 0,001° (tolérance 1°, inchangée). Tours, `trains.json` et Lean inchangés.

**Phase K2 (2026-10-08) : faite.** `blender/build_v2.py` construit les 327 pièces depuis `spec/kepler.json` (15 blocs
remplacés) et les anime par leur loi exacte (`motion.pose`). Les sorties mènent toute leur chaîne : la collerette
`<p>#collerette_geo` mène `geo_<p>#z0`, le renvoi, le carrousel et l'aiguille (10 objets par planète, 16 pour
Jupiter avec la lunette) ; le plateau du Soleil mène `axe_soleil` et les deux aiguilles du Soleil ; la prise mène
`orr_<p>#prise` et l'orrery du couvercle. Écart des aiguilles aux éphémérides d'`ephem.py` sur 2026 (calage pris
sur la sortie de la tour au 2026-01-01) : Mercure 0,198°, Vénus 0,170°, Saturne 0,067°, Mars 0,046°, Jupiter 0,029°,
Neptune 0,013°, Uranus 0,012°, Soleil 0,007° ; bras de l'orrery : 0,225° au plus (Mercure). `blender/check.py` :
781 maillages sans défaut, 162 contacts d'engrenage sans recouvrement (24 instants), 557 paires voisines sans
collision, et pour les tours 61 états (L, LT) (7 × 7 et 12 instants de 2026), 16 324 paires, 0 collision ; une
grille de 20 × 20 états et 52 instants (171 364 tests BVH) ne trouve rien non plus. Relecture des images clés :
1,1·10⁻⁵ mm, 1,9·10⁻⁶ rad. Détails : `blender/README.md`.

## 2. Étude des options

### 2.1 La contrainte qui décide : des arbres emboîtés

Sur l'axe A d'une tour arrivent, par l'arrière, l'arbre L (dedans, r 2) et le tube Y (dehors, r 4). À une cote z
donnée, les arbres présents forment des anneaux emboîtés (éventuellement excentrés de quelques dixièmes de mm). Une
pièce plane (bras, manivelle) calée sur un arbre s'étend radialement : **à sa cote, son arbre doit être le plus
extérieur**, sinon elle traverserait les autres. Une goupille qui descend d'une pièce vers une autre traverse les
plans intermédiaires : à son rayon, rien ne doit balayer ces plans.

Conséquences, vérifiées en énumérant les ordres possibles :

- Y étant dehors, son bras finit **en premier** (plan a), puis celui de L (plan b).
- La première manivelle (plan c) doit être celle de la planète : la manivelle Terre, posée en c, devrait avoir sa
  goupille au-delà du bras planète (possible), mais la goupille planète, en d, traverserait la manivelle Terre ✗.
  D'où **ρ_T > ρ_p** : la goupille Terre (ρ_T = 19) descend du plan d au plan a par-dessus le bras et la manivelle
  de la planète (portée ≤ 14,4 mm).
- Les deux sorties montent donc **S_p (arbre, dedans)** et **S_T (tube, dehors)**. Une sortie vers l'avant ne
  peut pas partir d'un suiveur placé dans ces plans (son tube devrait entourer l'arbre de la manivelle suivante) :
  le suiveur héliocentrique de l'UAK (en O_p) est **impossible à router** ici. La longitude héliocentrique vient
  donc du **suiveur F du module** (§ 2.3 de mechanisms.md), pour toutes les tours, Vénus comprise.

### 2.2 Quel point sur l'axe ?

| Option | Entrées | Sorties vers E2 | Couplages | Retenu |
|---|---|---|---|---|
| Q_p = Q_T = A (équants sur l'axe) | bras calés directement sur L et Y | manivelles en C_p, C_T (excentrées) | 1 Oldham C_T → C_p | **oui** |
| C_p = C_T = A | 2 Oldham (L → Q_p, Y → Q_T) imbriqués autour de L | coaxiales | 2 Oldham à l'entrée, bras excentrés sans appui | non |
| C_p = C_T = P1 (une seule) | 1 Oldham sur une entrée ; bras excentré sans palier possible (§ 2.4) | coaxiales | 1 Oldham | non |
| O (foyer) sur l'axe | Oldham à l'entrée | sorties excentrées | 2 Oldham | non |

Retenu : **Q sur l'axe pour les deux UAK**, **P1 = C_p** (pivot de la manivelle planète = pivot du bras 1), la
manivelle Terre ramenée en P1 par un **accouplement d'Oldham** (exact à tout décalage). Les modules n'utilisent que
des angles ; ρ_p = 12 et ρ_T = 19 sont libres et choisis pour l'imbrication radiale (r ≤ 28).

### 2.3 Couplages 1:1 entre axes décalés

- **Oldham** (disque intermédiaire à deux paires de tenons perpendiculaires) : exact à tout décalage, coaxial,
  compact. Contrôle : le centre du disque reste sur les deux rainures (1e-9 mm), course dans les rainures ≥ 0,3 mm ;
  axialement, le corps du disque (1,5 mm ; 1,0 mm pour Mercure) garde **0,3 mm de jeu de chaque côté** et ses tenons
  s'engagent de **1,0 mm** dans les rainures des moyeux (même règle que goupilles et dentures). Rainure borgne si le
  fond garde ≥ 0,8 mm (moyeux de 2 mm), traversante sinon (moyeux de 1,5 mm), le tenon ne dépassant pas l'autre face.
  Première version : corps de 2,1 mm serré sans jeu entre les moyeux, tenons engagés de 0,3 mm (0,2 mm pour l'Oldham
  O de Mercure) ; le contrôle n'exigeait qu'un recouvrement non nul. L'encombrement en z est le même (2,1 mm entre
  moyeux) sauf pour Mercure (+0,3 mm par Oldham, pris sur les réserves de E2).
- **Bague excentrique** : un palier, pas une transmission. Utilisée comme **bossage fixe** (§ 2.4).
- Paire de roues égales + un fou : exacte aussi, mais trois roues et un plan de plus ; gardée en réserve.
- Goupille-rainure : seulement là où elle est la loi voulue (équants, suiveurs).

Trois Oldham par tour : **C_T → P1** (E3), **F → P1** (E2, longitude héliocentrique ramenée sur le tube H coaxial),
**O → A** (E2, l'arbre `geo_<p>#z0` reste sur l'axe). Le troisième évite de déplacer `geo_<p>#z0` : la phase K2 ne
déplace pas les trous des platines, et P1 n'a qu'un trou r 2,3 sur l'axe pour cet arbre (vérifié dans `scene.json`).

### 2.4 Paliers des pièces excentrées

Rien de fixe n'existe entre les arbres tournants emboîtés. Trois solutions, toutes vérifiées (coaxialité 1e-9,
jeu 0,02 mm) :

- **manivelle-plateau dans une couronne fixe** (palier annulaire r 21,5, couronne portée par trois piliers sur P3,
  hors de portée des bras), **entre deux lèvres vissées** (butées axiales, ébat 0,02 mm par face, § 9) : manivelle
  Terre des tours ; manivelle et suiveur de l'UAK maîtresse ;
- **bossage excentrique fixe** : sur P2 (bore centré en P1 pour H, extérieur centré en F pour le suiveur F) ; sous P1
  (bore centré en A pour `geo_<p>#z0`, extérieur centré en O pour le suiveur O). Le bossage F doit trouver de la
  matière sur P2, qui garde le trou r 4,3 de `axe_<p>#haut` à l'axe : son rayon est au moins
  r_trou + |F − centre du trou| + 1,5 mm (Vénus 4,02 → 6,08 mm ; Neptune 4,24 → 6,30 mm). Dans la première version,
  le bossage de Vénus (r 4,02 autour de F, à 0,28 mm de A) était entièrement au-dessus du trou (0 mm² d'assise) et
  celui de Neptune n'avait qu'un croissant de 3,6 mm² : le palier de H et le pivot du suiveur F flottaient. Le
  contrôle `seating` (§ 5) l'aurait vu ; il n'existait pas ;
- **nid coaxial en P1** : S_p (Ø 2,5) dans S_T (r 2,1) dans H (r 2,95) ; H traverse le trou existant de P2
  (r 4,3 sur l'axe) avec ≥ 0,70 mm de jeu radial ; il est tenu par le bossage F et par un **palier pendu sous P2**
  (z 207,3–219 ; portée 15,9 mm, § 9).

### 2.5 Module vectoriel et chaîne 1:1 à un fou

Bras 1 = vecteur planète (A1 = s·a_p, angle φ_C,p), bras 2 = vecteur Terre → Soleil (A2 = s·a_T, φ_C,T + 180°),
G − O = s·(X_p − X_T) **exactement** avec O = P1 + s(C_T − C_p) et F = P1 − s·C_p. La chaîne W0 (sur S_T) – fou – W2
(z0 = z2 = 20, m 0,5) garde l'angle absolu (nombre impair de fous) ; le bras 1 vaut m·(z0 + z_fou) **exactement** et
l'échelle s s'en déduit : s = A1/a_p. Les dentures sont **calées dent/creux** sur la ligne des centres (erreur de
calage 10⁻¹⁵ rad) pour que les roues à développante de la phase K2 ne se chevauchent pas.

**Vénus (planète intérieure)** : la piste « bras 1 = Soleil » n'est pas retenue. La somme vectorielle est la même
dans les deux ordres ; garder « bras 1 = planète » permet le même empilement (le suiveur F lit le bout du bras 1) sans
bras ni suiveur supplémentaires. Le bras 2 (40,1 mm) balaie alors le centre de son plan, qui est libre (S_p s'arrête
au bras 1, l'arbre géocentrique commence plus haut).

### 2.6 Empilement en z (tour à équant ; Jupiter, identique pour les quatre autres)

```
 z (mm)   plan                       pièce (corps)                               centre
 249,0 ── P1 ─────────────────────────────────────────────────────────────────────────────
 246,8    bossage_O (fixe, sous P1)  palier de geo_z0 (A), porte le suiveur O (O)
 246,2    suiveur O (rainure G)      Oldham O → A, moyeu 1                       O
 244,4    disque d'Oldham O          corps 1,5, jeu 0,3, tenons engagés 1,0      M_O
 242,1    collerette de geo_z0       moyeu 2 ; geo_<p>#z0 monte vers E1          A
 235,8    bras 2 + goupille G        φ_C,T + 180°, A2 = s·a_T                    bout du bras 1
 233,5    bras 1 (sur S_p)           A1 = s·a_p, porte l'axe du fou et W2         P1
 231,2    W0 – fou – W2              chaîne 1:1, m 0,5                            P1 / bras 1
 225,9    collerette de H            moyeu 2 de l'Oldham F                        P1
 224,1    disque d'Oldham F          corps 1,5, jeu 0,3, tenons engagés 1,0      M_F
 224,1    pont de l'arbre de W2      2ᵉ palier de l'arbre de W2 ; colonne Ø 2     bout du bras 1
 221,3    suiveur F (sur bossage_F)  lit l'arbre de W2 (bout du bras 1)          F
 221,0 ── P2 ── (bossage_F posé sur P2, palier H pendu dessous) ───────────────────────────
 207,3    palier H (fixe, sous P2)   second palier du nid                          P1
 204,0    roue de prise 46 dents     sur H, mène orr_<p>#prise à 23 mm de P1      P1
 198,3    moyeu de S_T               Oldham C_T → P1, moyeu 2                     P1
 196,5    disque d'Oldham T          corps 1,5, jeu 0,3, tenons engagés 1,0      M_T
 196,2    lèvre haute                butée de la manivelle Terre                  C_T
 194,2    manivelle-plateau Terre    dans sa couronne fixe (3 piliers)            C_T
 193,2    lèvre basse                butée ; les piliers s'arrêtent dessous       C_T
 191,9    manivelle planète          sur S_p                                      P1 = C_p
 189,6    bras rainuré planète       sur L (fin de L)                             A
 187,3    bras rainuré Terre         sur Y (fin de Y)                             A
 187,0 ── P3 ─────────────────────────────────────────────────────────────────────────────
```

E3 « uak » (17 mm) : 6 plans + Oldham, 187,3 → 200,3 (13,0 mm, 3,7 mm de réserve). T1 : la roue de prise
(204–207) et le passage du nid S_p/S_T/H. E2 (28 mm) : 12 pièces, 221,0 → 249,0 ; les jeux axiaux sont tous ≥ 0,3 mm
entre pièces non liées (sinon le contrôle 2D s'applique).

### 2.7 Vue de dessus (schéma, Jupiter ; échelles déformées)

```
  E3 (UAK) :                                  E2 (module) :
        goupille T (ρ_T = 19)                        G ●──────── suiveur O (pivot O)
          ●  ← bras Terre (pivot A)                   │ bras 2 (A2 = 7,7)
         /                                            ● W2 / arbre de W2 → suiveur F (pivot F)
   C_T ○  A ○──●  goupille p (ρ_p = 12)              ═╪═══════ bras 1 (A1 = 40) ═══ fou ═══ P1 ○ W0
        P1 = C_p ○  (manivelle planète)                O ·  F ·   (à 1,9–2,9 mm de P1)
   couronne fixe r 21,5–25,5 autour de C_T
```

## 3. Paramètres par tour

| Tour | e (2050) | ρ_p / ρ_T | P1 − A | s (mm/ua) | A1 = m(z0+z_fou) | A2 | dents | Oldham T / F / O (décalages, mm) | O − A | bloc mod (R+5) | rayon max module |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Vénus | 0,00676 | 12 / 19 | 0,081 | 40,092 | 29,0 | 40,092 | 20-38-20 | 0,249 / 0,196 / 0,446 | 0,446 | 75 | 72,01 |
| Jupiter | 0,04832 | 12 / 19 | 0,580 | 7,688 | 40,0 | 7,688 | 20-60-20 | 0,652 / 1,933 / 2,512 | 2,512 | 55 | 54,08 |
| Saturne | 0,05361 | 12 / 19 | 0,643 | 4,509 | 43,0 | 4,509 | 20-66-20 | 0,337 / 2,305 / 2,874 | 2,874 | 55 | 54,57 |
| Uranus | 0,04724 | 12 / 19 | 0,567 | 2,345 | 45,0 | 2,345 | 20-70-20 | 0,536 / 2,126 / 2,678 | 2,678 | 55 | 54,09 |
| Neptune | 0,00862 | 12 / 19 | 0,103 | 1,596 | 48,0 | 1,596 | 20-76-20 | 0,277 / 0,414 / 0,503 | 0,503 | 55 | 53,61 |

UAK maîtresse de la Terre : ρ = 20, C − Q = 0,334 mm, O − Q = 0,668 mm (= décalage de l'Oldham O → axe_soleil),
manivelle- et suiveur-plateau r 24,0 entre trois lèvres (basse r 23,0, hors du bras rainuré ; milieu et haute
r 21,2, hors de la goupille), couronnes jusqu'à r 27,5 et 27,3, piliers à r 26 (rayon max 27,97 ≤ 28), prise 32 dents
sur axe_soleil (orr_earth#prise inchangée à 16 mm).

Goupilles Ø 1,2 (UAK) et Ø 1,5 (G, arbre de W2), jeu 0,02 mm ; bras de 3 à 4 mm de large ; parois ≥ 0,83 mm.

## 4. Overrides d'architecture

- `axe_<p>#haut` : z → [155, 189,3] pour les tours à équant (le tube Y finit au plan a ; le bout de L est la pièce
  `<p>#arbre_L`) ; Mars et Mercure : [155, 188,8].
- `orr_<p>#prise_axe` : retirée, remplacée par `<p>#prise` (centre P1).
- `orr_<p>#prise`, `orr_<p>#m0p` (+ axe), `orr_<p>#r0` (p, axe) : déplacés de P1 − A (≤ 0,65 mm), partenaire à
  23 mm de P1. Rien ne traverse de platine à cet endroit.
- `geo_<p>#z0` : z → [242,1, 258,5] pour les tours à équant (descend jusqu'à sa collerette) ; **centre inchangé** ;
  `geo_mars#z0` [245,54, 258,5], `geo_mercury#z0` [239,9, 258,5].
- Terre : `axe_Y` z → [9, 189,3] ; `axe_soleil` z → [196,74, 338] (plan du suiveur remonté de 0,74 mm, § 9) ;
  `orr_earth#prise_axe` retirée (→ `earth#prise`).
- Blocs remplacés : `uak_<p>`, `mod_<p>` ; `terre_maitre` pour la tour « earth ».

## 5. Contrôles (`verify.py`) et leur sévérité

- **§ 6.1** : sorties calculées par la géométrie des pièces (intersection rainure/cercle de la goupille, suiveurs,
  Oldham, chaîne par nombres de dents, résolveur de Mercure) contre les formes fermées (φ_C = L + asin(e sin(L − ϖ)),
  positions d'équant, EQE, Kepler, module), sur la grille + 20 000 états aléatoires : écart max 5,7·10⁻¹³ rad (8 tours ;
  ≤ 4,7·10⁻¹³ pour les tours à équant) ; G − O contre s(X_p − X_T) : ≤ 1,1·10⁻¹¹ mm (Mercure ; ≤ 5,1·10⁻¹² ailleurs).
- **§ 6.2** : 36 525 jours (pas 1 j) contre `ephem.py` ; seuils budget × 1,2 + 0,01°. Diagnostic joint (hors verdict) :
  même calcul avec les longitudes moyennes de la référence commune d'ephem.py (ajustement DE441 2000–2100) au lieu
  des taux des trains, d'où l'erreur du mécanisme seul et l'écart de taux dû à la denture. Second diagnostic hors
  verdict : la machine contre DE441 (Horizons, pas de 10 j ; `de441.py`).
- **§ 6.3** : goupilles sur l'axe de leur rainure (≤ 1e-9 mm), marges ≥ 0,3 mm (mini 0,301), jeu 0,02 mm, engagement
  ≥ 1 mm ; Oldham : écart aux rainures ≤ 1e-9, courses ≥ 0,3 mm (mini 0,301), jeu des tenons 0,02, **jeu axial du
  corps ≥ 0,3 mm de chaque côté et tenons engagés ≥ 1 mm** ; entraxes m(z₁+z₂)/2 à 1e-9 (partenaires 1,1·10⁻¹⁰ mm,
  arrondi des overrides) et **calage des dentures** ; paliers coaxiaux (1e-9) avec jeu ∈ [0 ; 0,05] et portée ≥ 1 mm ;
  assemblages rigides (variation 1e-9) **emboîtés ≥ 1 mm** s'ils sont calés, chassés, goupillés ou brasés (bout à bout
  admis seulement pour des pièces vissées ou soudées face contre face, ou d'un même corps) ; angle de transmission
  max 5,36° (Mars ; seuil 60°). Liaisons rigides avec l'architecture : coaxialité et **même sens de rotation que
  scene.json** (`arch_sense.py`, contrôle global).
- **§ 6.4** : grille 72 × 72 de (L, LT) (Terre : 5 184 valeurs de LT, puisque L = LT) + 365 jours de 2026 ; toutes
  les paires non liées dont les z se recouvrent **ou sont à moins de 0,3 mm** : distance 2D ≥ 0,5 mm. Distances
  exactes sous 0,75 mm (segments), bornes inférieures au-delà ; recouvrement détecté par croisement d'arêtes ET
  inclusion. Paires liées goupille/palier : non-interpénétration (un état sur 7).
- **§ 6.5** : couches, rayon r ≤ 28 (E3 uak ; Mercure 42) et ≤ R + 5 (E2), collisions avec `architecture.json` après
  overrides (bornes sûres par disques balayés), pièces déplacées contre l'architecture (règles de liens d'`arch_geom`),
  **passages dans les platines de `scene.json`** (jeu ≥ 0,3 mm), **assise des pièces fixes posées sur une platine**
  (`seating` : face au contact, aire sur la matière, trous de scene.json déduits, ≥ min(20 mm², 75 % de l'empreinte)
  et ≥ 50 %), tours entre elles.
- **§ 6.6** : épaisseur ≥ 1, **largeur de bras ≥ 1,5 mesurée sur le polygone** (corde de la barre perpendiculaire à son
  axe ; un bras non mesurable est un échec ; la première version lisait une largeur tapée à la main), paroi ≥ 0,8
  (mesurée sur les polygones, moins 2·0,002 mm), goupilles ≥ Ø 1, roues (z ∈ [10, 220], m ≥ 0,4, tête ≥ m(z/2 + 1),
  paroi sous la denture, paroi du bras d'une roue d'une pièce).
- Polygones des cercles **du côté sûr** : disques circonscrits, trous inscrits, écart ≤ 0,002 mm.
- Les tests (`test_kepler*.py`) injectent des fautes (intrus, pivot décalé d'un micron, 21 dents au lieu de 20,
  partenaire décalé de 0,01 mm, lien voulu retiré…) : chaque contrôle échoue comme il doit. `TestK2Interface`
  vérifie la continuité des angles et l'import de l'API à côté de `blender/parts.py`.
- **§ 6.7 (tenue mécanique, `support.py`, dans le verdict depuis le 2026-10-07)** : corps rigides (contacts `fixed`),
  paliers (jeu c, portée L), butées axiales `thrust` (contrôlées au § 6.4 comme contacts voulus : jeu 0,005 à 0,05 mm
  par face, matière des deux pièces sur tout l'anneau de contact, lèvre en arc ≥ 180°) ; critères C0 (tout corps
  tournant tenu par des paliers), C1 (nid tenu par le bâti : L ≥ 1,5·D), C2 (déport dû au basculement à chaque
  goupille ≤ 0,02 mm), C3 (plateau en couronne retenu des deux côtés). Détails, justifications et chiffres : § 9.
  Diagnostic joint (hors verdict) : basculements composés jusqu'au bâti, erreur de longitude correspondante aux
  suiveurs de sortie, battement axial des corps.

Durées : `verify.py --quick --out …` ≈ 30 s ; complet ≈ 4 à 6 min selon la charge de la machine (les tours passent
l'une après l'autre ; somme des `summary.seconds` du rapport du 2026-10-07 : 263 s, puis les contrôles globaux).

## 6. Résultats chiffrés (rapport complet)

| Tour | Interférence mini (paire) | Architecture mini | Enveloppe E3 / E2 | Paroi mini | Assise sur P2 (bossage F ; palier H) |
|---|---|---|---|---|---|
| Terre | 0,533 (bras rainuré / lèvre basse) | 0,750 | 27,97 / — | 0,884 | — |
| Mercure | 0,546 (arbre L / manivelle T) | 0,546 | 41,54 / 62,17 | 0,826 | 122 mm² sur 141 ; palier H 67 sur 85 |
| Vénus | 0,546 (manivelle T / S_p) | 0,546 | 25,82 / 72,01 | 0,826 | 58 mm² sur 88 (r 6,08) ; palier H 70 sur 100 |
| Mars | 0,517 (collet / entretoise de la manivelle de Mars) | 0,751 | 27,32 / 73,62 | 0,816 | 138 mm² sur 159 ; palier H 67 sur 88 |
| Jupiter | 0,546 | 0,547 | 25,82 / 54,08 | 0,826 | 159 mm² sur 189 (r 8,31) ; palier H 91 sur 121 |
| Saturne | 0,546 | 0,547 | 25,82 / 54,57 | 0,826 | 182 mm² sur 213 (r 8,75) ; palier H 93 sur 124 |
| Uranus | 0,546 | 0,547 | 25,82 / 54,09 | 0,826 | 169 mm² sur 199 (r 8,49) ; palier H 90 sur 120 |
| Neptune | 0,546 | 0,546 | 25,82 / 53,61 | 0,826 | 67 mm² sur 98 (r 6,32) ; palier H 71 sur 101 |

Bras : largeur mesurée ≥ 3,0 mm partout. Le bossage F des tours à équant déborde désormais du trou de P2 de 1,5 mm
tout autour (r = 4,3 + |F − A| + 1,5) ; avant : Vénus 4,02, Jupiter 5,75, Saturne 6,13, Uranus 5,95, Neptune 4,24.

Éphémérides : voir § 1. Décomposition (mécanisme seul, longitudes moyennes de la référence commune d'ephem.py) :
Mercure géo 0,252°, Vénus 0,209°, Mars 0,247°, Jupiter 0,073°, Saturne 0,077°, Uranus 0,047°, Neptune 0,017°,
Soleil 0,0099°.

## 7. Changements demandés (hors tours de Kepler)

1. Fait : sens de la sortie géocentrique (§ 1), renvois geo_<p> montés en U (conique du carrousel sous le sommet) ;
   `architecture.json` et `scene.json` régénérés ; `global.arch_link_sense` passe. Ce sens est contrôlé en Python :
   `arch_sense.py` (tour contre scène, sur 2026), `scene_model.check_geo_sources` (aiguille contre trains.json, z0
   contre la chaîne déclarée « con → con → ext » avec le montage en U) et `add_synth` (côté de chaque conique). Lean
   ajoute `sens_geo_<p>` (7 théorèmes, 256 en tout), qui composent les signes déclarés dans architecture.json ; le côté
   du sommet des coniques y reste une hypothèse de montage.
2. Fait : référence commune des longitudes moyennes (ephem.py = ajustement DE441 2000–2100, L₀ de frame.py tiré de
   lui ; avenant daté du § 2 du contrat, approuvé par le propriétaire le 2026-10-07). Plus aucune demande d'éphémérides
   ni d'architecture : `requested_changes` est vide pour les 8 tours (la tenue de Mars et de Mercure, point 4, est
   faite).
3. Phase K2 : les roues partenaires `orr_<p>#prise` sont déplacées (≤ 0,65 mm) ; leur calage de denture est fait par
   K2 (follow_offset, choisi parmi les positions qui engrènent au plus près du calage de scene.json), et les pièces
   de scene.json calées sur le même arbre suivent la même loi (`kepler_build.coaxial_followers`) : la conique
   `orr_<p>#m0p~z` et, depuis la passe K2 du 2026-10-08, la conique couchée `orr_<p>#m0p` (pilotée sur son propre
   canal de rotation), puis la tringle `orr_<p>#r0` et le bras de l'orrery (`kepler_build.law_followers`). Le couple
   conique ne dérive plus. Le calage de la chaîne héliocentrique tombe juste pour les 7 planètes ; pour la Terre
   (prise de 32 dents), la denture impose un demi-pas, 5,625°, rattrapé au serrage du bras de l'orrery. Les pièces `piliers`, `bossage_F`, `bossage_O` sont posées sur P3,
   P2, P1 (liens déclarés vers `platine_P3/P2/P1`).
4. Tenue mécanique (§ 9) : faite pour les 8 tours. Mars (bout du bras 1 : pont, fusée et colonne brasés, bague
   excentrique de V2 sur trois alésages en ligne ; § 10) et Mercure (bras 1 sur l'excentrique par un long manchon,
   arbre de W2 sur trois alésages en ligne, goujons de la coulisse au plan du maneton, épaulés ; flasque du
   porte-satellites ; Oldham F et O redimensionnés ; § 11) ont été refaits dans
   leur module, sans demande d'architecture. Fait en phase K2 (2026-10-08) : la scène est reconstruite avec ces
   pièces (nouvelles pièces : paliers H, lèvres,
   ponts et colonnes de W2, collet, entretoise et lèvre de la manivelle de Mars ; pont, fusée et colonne du bras 1 de
   Mars, roues d'about de ses chaînes à 28 dents et fou de 49 ; manchon du bras 1, moyeu de W0, pont, colonne et
   bossage de l'arbre de W2 de Mercure, dont le manchon de W0 disparaît, goujons de sa coulisse allongés jusqu'au
   plan c5, avec collets et têtes ; flasque du porte-satellites ; suiveur F épaissi, pile du module de Mercure
   remontée de 0,7 mm, Oldham O, W et B élargis ; `geo_mars#z0` commence à 245,54, `geo_mercury#z0` à 239,9).

## 8. Architecture commune des tours

- Registre : `motion.TOWER_MODULES` (tour → module exposant `build(p)`) ; une tour dont le module manque ou lève
  `NotImplementedError` serait « à faire » dans le rapport (`verify.py --all` les exige) ; aucune ne l'est.
- Classe de base `tower.Tower` : pièces (`kparts.make`, constructeurs de `kparts.py`), contacts (`pin_slot`, `mesh`,
  `oldham`, `bearing`, `fixed`, `thrust` (butée axiale), `link_arch` (`guide_z` : guidage par un arbre
  d'architecture)), `override`, et les méthodes `bodies`, `outputs_mech`,
  `outputs_closed`, `identity`, `transmissions` (et `extra_checks` pour Mercure). Les contrôles de `verify.py` sont
  génériques. Mars et Mercure (§ 10, § 11) réutilisent la copie de l'UAK Terre, les Oldham et le module.
- `kparts.py` s'appelait `parts.py` : la phase K2 importe déjà `blender/parts.py` sous ce nom, et les `import parts`
  absolus des tours prenaient le module de Blender (échec de toutes les poses). Renommé ; `kepler_build.load_api`
  refuse désormais tout homonyme, et un test (`TestK2Interface`) le vérifie.
- Angles continus : les angles d'entrée des manivelles sont déroulés sur l'entrée (L, LT) avant d'alimenter les
  calages de dentures ; un fou ne saute plus d'un nombre non entier de pas de dents quand une entrée repasse par
  ±π (pas journalier max sur 2026 : 0,29 rad, fou de Mercure, au lieu de 3,0 rad ; test `test_daily_angles_are_continuous`).

## 9. Limites assumées

- Goupille G (Ø 1,5, 11,6 mm) et pied de l'arbre de W2 (Ø 1,5, 10 mm sous W2) sont longs ; depuis le 2026-10-07
  l'arbre de W2 des tours à équant est tenu par deux paliers de précision (bras 1 et pont, brasés et alésés en ligne),
  voir ci-dessous.
- **Ciel réel.** Le contrôle § 6.2 compare au modèle képlérien d'`ephem.py`, dont les longitudes moyennes sont
  l'ajustement DE441 2000–2100 mais dont les autres éléments (a, e, i, ϖ, Ω) restent ceux de la table 1 ; ce modèle
  est lui-même à 0,14° (Jupiter) et 0,24° (Saturne ; 0,17° jusqu'en 2050) de DE441, 0,038° pour Uranus et 0,023°
  pour Neptune (géocentrique, `tests/test_ephem.py`). Les écarts de la machine elle-même à DE441 (diagnostic hors
  verdict `machine_vs_de441` du rapport, positions tirées des éléments osculateurs de Horizons par une conversion
  indépendante, 2000–2100 au pas de **10 j**) sont donnés au § 1 : **jusqu'à 0,26° (Saturne)**. Jupiter (0,163°),
  Saturne (0,256°) et Neptune (0,045°) dépassent le seuil du § 6.2 contre le vrai ciel ; Uranus (0,058°) reste dessous.
  Pour Neptune, l'essentiel vient du mouvement réflexe du Soleil autour du barycentre, qu'une orbite képlérienne
  héliocentrique à longitude moyenne barycentrique ne représente pas : la colonne « physique hors Kepler » de
  mechanisms.md § 2.5 (50″ pour Uranus, 10″ pour Neptune, valeurs JPL pour 1800–2050) est trop optimiste d'un facteur
  3 à 8 sur 2000–2100. Les perturbations de Jupiter et Saturne restent hors du périmètre, comme le prévoit
  mechanisms.md § 2.5.
- **Tenue mécanique (contrôle `support`, § 6.7 du rapport, dans le verdict depuis le 2026-10-07).** Les contrôles
  § 6.1–6.6 sont nominaux (paliers parfaits). Le diagnostic de la première version (hors verdict) avait relevé trois
  défauts : nid coaxial tenu au bâti par un seul palier court (tube H dans le bossage F : 2,2 mm, Mercure 1,2 mm),
  arbre du point planète pendu à un seul palier court (pied déporté de 0,22 mm, Mercure 0,24), manivelles-plateaux dans
  des couronnes de même épaisseur sans retenue axiale. Il ignorait deux choses que le contrôle prend maintenant en
  compte : les pièces d'un même corps rigide (bras 2 et goupille G sont calés sur l'arbre de W2 : G pend à 12 mm de son
  palier) et les porteurs (un corps tenu dans un corps qui bascule bascule avec lui).

  *Modèle.* Corps rigide = pièces reliées par des contacts `fixed`. Jeu radial c = alésage − arbre : 0,02 mm
  (`kparts.FIT`), 0,005 mm pour un palier de précision déclaré (`FIT_FINE`, H6/g5 sur Ø 1 à 3 mm : 1 à 6 µm).
  Basculement dans les paliers α = 2c/L (L = portée) ; avec des butées des deux côtés, α = ébat/(2 r_f) (ébat 0,04 mm :
  0,02 par face ; r_f rayon extérieur de l'anneau de contact, réduit par cos(g/2) pour une lèvre en arc de secteur
  vide g). Déport latéral à la hauteur z : α × distance de z à la portée des paliers (les faces de butée limitent α
  mais ne retiennent pas la translation : elles n'élargissent pas la zone guidée ; jusqu'au 2026-10-07 elles
  l'élargissaient, ce qui mettait à zéro le déport du suiveur O de Mars à la goupille G, 0,0064 mm en réalité). Deux
  alésages d'un même arbre dans deux pièces assemblées puis alésées en ligne : le défaut de coaxialité déclaré
  (`kparts.COAX_LINE` = 0,003 mm, IT5 sur Ø 1,5) s'ajoute au jeu c.

  *Critères (justification).* C0 : tout corps tournant est tenu par des paliers ; exceptions : disques d'Oldham
  (flottants par construction, l'angle transmis ne dépend pas de leur position ; axial et tenons au § 6.4) et la
  coulisse de Mercure (translation guidée par deux goujons fixes). La coulisse n'a pas de palier, mais son déport
  compte au C2 (depuis le 2026-10-07 ; avant, ce côté du contact comptait pour zéro) : en travers de la rainure du
  contact, rotation dans le jeu des goujons (β = 2c/entraxe, autour de leur milieu), basculement autour de la
  glissière (α = 2c/engagement des goujons, déport proportionnel à la distance du contact au plan des goujons) et
  basculement autour de la normale à la glissière, que les goujons ne retiennent pas (leur rainure est libre dans le
  sens de la glissière) : déport non borné dès que le contact est hors du plan des goujons. Première version : goujons
  dans une lumière de la crémaillère (entraxe 7 mm, β = 2,9 mrad, 0,044 mm à la fente), maneton 2,85 mm au-dessus :
  non borné. Depuis la refonte (§ 11.1), les goujons montent jusqu'au plan c5 et guident la plaque même, à 28 mm l'un
  de l'autre : β = 0,71 mrad (0,0066 mm au maneton), le maneton est à 0 mm du plan des goujons, son déport est borné
  (0,0122 mm). C1 : un corps tenu par le bâti seul qui en porte d'autres (le nid) a L ≥ 1,5·D, règle usuelle d'un palier
  lisse chargé en moment, déjà celle du diagnostic ; son basculement se reporte sur tout ce qu'il porte. C2 : à chaque
  goupille/rainure, au milieu de l'engagement, la somme des déports dus au basculement (côté goupille et côté rainure,
  chacun en remontant les porteurs jusqu'au nid ou au bâti, le corps lui-même compris) ≤ 0,02 mm, le jeu diamétral déjà
  admis à ce contact (§ 6.3) : le basculement ne doit pas plus que doubler le jeu de la goupille. Depuis le 2026-10-07,
  tout contact d'un corps en translation compte aussi au C2 (crémaillère de Mercure, § 11.5), et son basculement
  autour de la normale à la glissière n'est borné que par des butées déclarées.

  *Lecture du nid (tranchée par le propriétaire le 2026-10-08 : lecture large, avenant du § 6.7 du contrat).* `support.py` range dans le nid la racine tenue par
  le bâti seul (H ; pour Mercure aussi le membre s2, sur l'axe B) **et ses descendants coaxiaux** (S_T et S_p des tours
  à équant ; E, S_p et S_T de Mars ; S_T, SE, PE et le porte-satellites de Mercure), et le C2 s'arrête à tout corps du
  nid. C'est plus large que la définition du contrat (« un corps tenu par le bâti seul ») : le basculement relatif
  de ces descendants (S_T dans H : 1,7 à 1,9 mrad ; SE dans S_T : 1,5 mrad) n'entre dans aucun déport du C2. Jusqu'au
  2026-10-07, il n'entrait non plus dans aucun critère (C1 ne jugeait que les racines, contrairement à ce qu'en disait
  cette note). Depuis : C1 juge aussi les descendants (portée ≥ 1,5·D ; tous passent, le porte-satellites de Mercure à 2,2·D au moins), et le C2
  lu au texte (chaîne arrêtée à la racine) est publié hors verdict (`support.nest_reading`, `pins[].disp_text_mm`). Lu
  ainsi, il échoue : goupille G 0,0703 mm (Mercure), 0,0565 (Mars), 0,0658 (tours à équant), goupille de la planète
  0,035 mm (tours à équant) ; la Terre passe. Même avec des ajustements de précision dans tout le nid (5 µm au lieu de
  20), G resterait vers 0,026 à 0,031 mm (estimation) : tenir le texte demande en plus de rapprocher G des paliers
  (suiveur O plus bas, comme pour Mars). Le verdict (8 tours OK) repose sur la lecture large, retenue par le propriétaire
  le 2026-10-08 ; les valeurs lues au texte restent publiées hors verdict. Le nid est publié dans le diagnostic (ci-dessous). C3 : un plateau qui tourne comme arbre dans un alésage fixe
  de L/D < 0,5 est retenu des deux côtés par des butées sur le bâti (ébat ≤ 0,05 mm par face), qui le guident aussi
  contre le basculement.

  *Retouches.* Tours à équant (5) : palier H pendu sous P2 (z 207,3–219, sur P2 comme le bossage F) : portée du nid
  15,9 mm (2,7·D) au lieu de 2,2 ; pont de l'arbre de W2 (z 224,1–226,1, sous la chaîne) porté par une colonne Ø 2
  dans un ergot du bras 1, à côté de W2 : deux paliers de précision sur 11,4 mm ; bras 1, colonne et pont sont brasés
  ensemble puis les deux alésages repris en une passe (alésage en ligne), coaxialité 0,003 mm comptée dans le jeu :
  α = 2·(0,005 + 0,003)/11,4 = 1,40 mrad ; pied déporté de 0,0022 mm (était 0,219), G de 0,0168 mm (était 0,239 ; 0,0105
  avec des alésages supposés parfaitement coaxiaux, ce qu'une colonne Ø 2 chassée de 2 mm dans deux pièces usinées à
  part ne garantit pas) ; couronne Terre entre deux lèvres vissées (r 20,15 →
  25,5 ; piliers raccourcis sous la lèvre basse), α = 0,93 mrad, goupille Terre 0,0055 mm (était 0,118) ; bout de
  l'arbre L déclaré guidé dans le tube Y de z 155 au bout de Y (`guide_z`). Terre : lèvres basse, milieu et haute
  (plan du suiveur remonté de 0,74 mm pour loger la lèvre du milieu), plateaux portés à r 24, piliers à r 26 :
  goupille 0,0011 / 0,0017 mm (était 0,025). Mars : palier H ; couronne Terre entre deux lèvres (plateau r 23) ;
  manivelle de Mars : collet (même corps) posé sur le pont, lèvre sur entretoise ; suiveur O guidé par les faces du
  pont pendu (son moyeu dessous, la collerette de son arbre dessus, jeu 0,02 ; pile au-dessus abaissée de 0,56 mm) ;
  B2 dans un alésage de précision ; goupille G raccourcie de 0,3 mm (jeu au pont). Mercure : palier H (portée 14,6 mm
  au lieu de 1,2) ; plateau Terre r 14,5 entre une lèvre basse et une lèvre haute en arc (310°, interrompue autour
  du fou Terre, remonté de 0,02 mm) ; manchon du membre s2 sur l'axe B en ajustement de précision (maneton 0,0056 mm,
  était 0,022).

  *Refontes de Mars et de Mercure (C2).* Après ces retouches, deux tours échouaient encore au C2, faute de place pour
  un second palier. **Mars** : la bague excentrique de V2 (porteur de B2) ne tenait que par 2 mm dans le bras 1
  (α = 20 mrad) : pied de B2 déporté de 0,214 mm, G de 0,083 mm ; elle ne pouvait ni descendre (W2 tournait dessus,
  l'Oldham du bout et le collier de B2 sont dessous) ni recevoir un palier au-dessus (le bras 2 balaie). Refonte du
  bout du bras 1 (§ 10.3) : un pont (plan de 1 mm entre les chaînes W et V) et une fusée tournée sous lui, qui descend
  dans l'alésage de W2 (W2 tourne désormais sur la fusée, plus sur la bague), brasés avec une colonne Ø 2 (à 9,05 mm
  de V2, engagée ≥ 1 mm aux deux bouts) dans un ergot du bras 1 ; fusée, pont et bras 1 sont alésés en ligne après
  brasage (ajustement de précision + `COAX_LINE`) : la bague est tenue sur 7,9 mm (227,7–235,6), α = 2·(0,005 +
  0,003)/7,9 = 2,03 mrad ; pied de B2 0,0169 mm, G 0,0159 mm (0,0117 côté goupille, 0,0042 côté suiveur O, dont le
  moyeu et l'anneau de butée passent de r 4 à r 6 : α_face 5,0 → 3,33 mrad). Les roues d'about des chaînes passent de
  24 à 28 dents (fou 53 → 49 ; A1, s et les entraxes inchangés), pour que les rainures de l'Oldham du bout, creusées
  dans W2 autour de la fusée, gardent 1,03 mm sous le pied des dents (0,03 mm sinon). **Mercure** : W0 tournait sur
  l'excentrique par 1,2 mm et le bras 1 sur le manchon de W0 par 1,5 mm ; l'arbre de W2 dans le bout du bras 1 par
  1,5 mm (α 33 + 27 + 27 mrad) : pied déporté de 0,729 mm, G de 1,361 mm ; et la coulisse pouvait basculer autour de
  la normale à sa glissière : déport non borné au maneton. Refonte (§ 11.3) : l'excentrique (bout du tube SE) couvre
  228,0–235,4 ; le bras 1 y tourne par un manchon brasé (7,1 mm, ajustement de précision), α = 1,41 mrad, et W0
  (avec son moyeu, qui porte les rainures de l'Oldham W) tourne sur ce manchon, hors de la chaîne des basculements ;
  l'arbre de W2 tourne dans trois alésages en ligne (pont dans le plan de l'Oldham F porté par une colonne, bras 1,
  bossage du bout montant sous le bras 2) sur 14,1 mm, α = 1,14 mrad ; pied 0,0101 mm, G 0,0172 mm ; les goujons de
  la coulisse guident sa plaque dans le plan du maneton (ci-dessus) : maneton 0,0122 mm. Seconde retouche de Mercure
  (revue du 2026-10-07, § 11.5) : goujons épaulés (collet et tête, butées à 0,02 mm), crémaillère comptée au C2
  (0,0059 mm), flasque du porte-satellites (portée 8,2 mm au lieu de 1,5), tenons des Oldham F et O hors des
  bossages ; le suiveur F, épaissi, porte l'arbre de W2 plus haut : pied 0,0170 mm, maneton 0,0119 mm, G 0,0172 mm.

  *Diagnostic (hors verdict) : empilement complet et erreur de longitude.* En remontant toute la chaîne jusqu'au bâti
  (nid compris), le déport dû aux basculements au contact du suiveur de sortie, rapporté au bras de levier minimal,
  donne (degrés ; « + jeux » ajoute les jeux radiaux de la chaîne et le demi-jeu de la goupille ; marge du § 6.2) :

  | Tour | géo : basculements / + jeux / marge | hélio : basculements / + jeux / marge |
  |---|---|---|
  | Terre | — | 0,005 / 0,147 / 0,012 (Soleil) |
  | Mercure | 0,340 / 0,611 / 0,070 | 0,082 / 0,565 / 0,079 |
  | Vénus | 0,686 / 1,217 / 0,053 | 0,004 / 0,199 / 0,208 |
  | Mars | 0,590 / 1,340 / 0,025 | 0,028 / 0,229 / 0,228 |
  | Jupiter | 0,239 / 0,424 / 0,021 | 0,003 / 0,151 / 0,037 |
  | Saturne | 0,200 / 0,355 / 0,029 | 0,003 / 0,141 / 0,041 |
  | Uranus | 0,179 / 0,318 / 0,024 | 0,003 / 0,134 / 0,026 |
  | Neptune | 0,158 / 0,280 / 0,011 | 0,003 / 0,121 / 0,012 |

  Côté géocentrique, G est à 24 mm au-dessus des paliers du nid (z 207–223) : le basculement du nid (α 2,5 mrad pour
  le tube H, 5,3 mrad cumulés pour S_p) y déporte G de 0,11 mm. **Un critère « erreur due au basculement très sous la
  marge du § 6.2 » est hors d'atteinte avec les jeux du contrat** : même sans aucun basculement, les seuls jeux radiaux
  avec le demi-jeu de la goupille (0,098 mm cumulés à G, `stack_play_mm`) donnent 0,53° pour Vénus, 0,18° pour Jupiter,
  0,12° pour Neptune, contre des marges de 0,01 à
  0,05° ; le § 6.2 est nominal. Tenir les budgets dans le métal demande une décision du propriétaire : ajustements de
  précision dans tout le nid et le module (quelques µm) et/ou rattrapage de jeu (suiveurs rappelés par ressort), et,
  pour la sortie géocentrique, un suiveur O plus bas (montage de Mars : G court) ; c'est hors du contrôle actuel.
  Autres points relevés (`bodies[].span_rule` faux, liste `support.poorly_held`, `rim_mm`, hors verdict) : suiveurs F
  et O sur bossage (portée 1 à 1,9 mm, battement axial possible de leur bras 0,65 à 1,7 mm, limité en pratique par P2
  ou P1 à 0,3 mm) ; manivelles-plateaux Terre, et de Mars (1,48 mm sur Ø 20), guidées par leurs butées ; fous des
  chaînes (1,5 à 2 mm sur Ø 1,5 ; 0,2 à 0,39 mm au bout des dents) ; roue W2 de Mars sur la fusée (2 mm sur Ø 5,1,
  α 20 mrad ; sans butée axiale, § 10.6) ; W0 de Mercure sur le manchon du bras 1 (3 mm sur Ø 5,8, α 13,3 mrad :
  hors de la chaîne des goupilles, mais pas bien tenu) ; petits mobiles de Mercure (s1 et fou de E, 1,5 mm, ajustement
  de précision depuis le 2026-10-07). Le porte-satellites de Mercure n'y figure plus (flasque, § 11.5).

## 10. Tour de Mars : équant + épicyclet correcteur (EQE)

Fichiers : `tower_mars.py` (choix, échelle), `tower_mars_e3.py` (E3), `tower_mars_mod.py` (module E2),
`tower_mars_meta.py` (calages, contacts, lois) ; lois ajoutées à `laws.py` (`eqe_pos`, `eqe_true_lon`,
`eqe_epicyclet_lon`, `kepler_pos`) ; tests `tests/test_kepler_mars.py` (18 tests, dont 9 fautes volontaires).

### 10.1 La formule, vérifiée d'abord

X = C + a(1 − e²/4)·u(φ_C) + (a e²/4)·u(3L − 2ϖ), C = −a e u(ϖ), φ_C = L + asin(e sin(L − ϖ)).
Contre Kepler exact (Newton, éléments 2050 figés, 200 001 points sur un tour) :

| Modèle | Position max (·a) | Angle héliocentrique max |
|---|---|---|
| équant bissecté | 4,39e-3 | 0,149° |
| **EQE (3L − 2ϖ)** | **4,87e-4** | **0,0192°** |
| EQE, épicyclet retourné (+180°) | 4,50e-3 | 0,272° |
| variante 3φ_C − 2ϖ (non retenue, § 10.6) | 2,73e-4 | 0,0155° |

Le sens de l'épicyclet est donc tranché numériquement (le signe opposé est pire que l'équant).

### 10.2 Pourquoi la topologie de la tour à équant ne suffit pas

1. **Quatre arbres dans le trou de P2.** Le module EQE a besoin de φ_C,p, de φ_C,T, de l'angle d'épicyclet 3L − 2ϖ, et
   renvoie la longitude héliocentrique : quatre arbres coaxiaux traversent P2, dont le trou (r 4,3) est centré sur
   l'axe A. Avec le nid en C_p (décalé de e_p ρ_p = 1,12 mm pour ρ_p = 12), même trois tubes ne passent pas (jeu
   0,23 mm < 0,3). → **Nid sur l'axe : P1 = A.** La roue de prise est alors en A, comme dans l'architecture, et
   orr_mars#prise, m0p et r0 ne bougent pas.
2. **Le couple 3:1 exige un arbre fixe.** 3L se tire de L par un train à arbre fixe. Or dans la tour à équant, la
   goupille Terre (ρ_T = 19) traverse tous les plans de la planète : aucune pièce fixe ne peut exister à l'intérieur
   de son cercle. → **UAK Terre compacte en bas.** Bras Terre et manivelle Terre sont adjacents (goupille sur deux plans
   seulement). φ_C,T remonte au nid par un **train réverté** Gt 48 → B_T 16 | B_T 16 → 48 (arbre B_T équidistant de C_T
   et de A, 16 mm). Le rapport vaut exactement 1, sans Oldham. Au-dessus, des piliers sur P3 portent un pont fixe à
   mi-étage.
3. **La goupille G passe près de l'axe.** Avec P1 = A, |G − A| ≥ A1 − A2 − ε = 13,1 mm. Un Oldham O → A de décalage
   3,87 mm placé sous le suiveur (comme dans la tour à équant) mesurerait r ≈ 18,7 et serait traversé par G.
   → **Suiveur O posé directement sur le bras 2**, calé sur son arbre (palier dans un pont fixe pendu à P1 par trois
   colonnes, r 17,1). **L'Oldham O → A est au-dessus**, hors de portée de G. geo_mars#z0 reste sur l'axe.

### 10.3 Empilement (z, mm)

| Plan | z | Pièces |
|---|---|---|
| 1 | 187,3–188,8 | bras rainuré Terre sur Y (Y finit : override axe_mars#haut z 155–188,8), Q_T = A |
| 2 | 189,1–190,6 | manivelle-plateau Terre (C_T, r 23) dans la couronne fixe, entre deux lèvres (188,1 et 190,6) ; goupille Terre 187,3–190,6 |
| 3 | 190,6–192,1 | roue Gt (48) vissée sur la manivelle Terre ; pignon B_T bas (16) |
| 4 | 192,4–193,9 | bras rainuré de Mars sur L (L finit), couronne dentée 48 soudée ; pignon B_E bas (16) |
| 5 | 194,2–195,7 | manivelle-plateau de Mars (C_p, r 10) dans le pont fixe ; collet (195,7–196,7) posé sur le pont, lèvre sur entretoise (196,7–197,7) ; goupille de Mars 192,4–195,7 |
| 6–7 | 196,0–199,8 | Oldham C_p → A (décalage 0,747 ; corps 196,0–197,5), moyeu de S_p ; paliers hauts de B_T et B_E |
| 8 | 200,1–201,3 | roue E (32) ← B_E (32) : E = 3L + k_E |
| 9 | 201,6–202,8 | roue S_T (48) ← B_T (16) : S_T = φ_C,T + k_T |
| T1 | 204–207 | roue de prise 46 sur H, en A ; partenaire orr_mars#prise à 23 mm (inchangé) |
| P2 | 219–221 | nid S_p (r 0,9) ⊂ E (0,92–1,74) ⊂ S_T (1,76–2,58) ⊂ H (2,60–3,42) : jeu 0,878 dans le trou r 4,3 |
| E2 | 221–227,4 | bossage F (sur P2), suiveur F (F à 3,61 de A), Oldham F → A, collerette de H (1,5 mm) ; au bout du bras 1 : collier de B2 (224,1–225,6) et Oldham T → T' (ε) |
| E2 | 227,7–229,7 | chaîne W (28–49–28, sur S_T) ; W2 tourne sur la fusée du pont du bras 1 (227,7–230,0), qui loge la bague excentrique |
| E2 | 230,0–231,0 | pont du bras 1 (même corps que la fusée) ; colonne Ø 2 à 9,05 mm de V2, du pont au bras 1 ; brasés, alésages de la bague repris en ligne |
| E2 | 231,3–233,3 | chaîne V (28–49–28, sur E) ; fous sur un même goujon |
| E2 | 233,6–237,9 | bras 1 (A1 = 38,5 ; 233,6–235,6) ; bras 2 (A2 = 25,32 ; 235,9–237,9) sur l'arbre B2 ; bague excentrique de V2 227,7–235,6 (fusée, pont, bras 1) |
| E2 | 236,9–249 | goupille G (jusqu'à 240,1), suiveur O 238,2–240,4 (O à 3,87 de A ; moyeu et anneau de butée r 6) calé sur son arbre et guidé par les faces du pont pendu (240,42–241,92, jeu 0,02 de chaque côté), Oldham O → A (décalage 3,87), collerette de geo_mars#z0 (1,5 mm ; override z 245,54–258,5), bossage sous P1 (247,6 ; jeu 0,56) |

### 10.4 L'épicyclet

- Échelle : chaîne 1:1 à un fou, A1 = m(z0 + z_fou) = 0,5·(28 + 49) = 38,5 mm = s·a(1 − e²/4), d'où s = 25,32 mm/ua.
  On prend le plus grand bras tel que le suiveur O tienne dans le bloc mod_mars (r 75, marge 0,5) : rayon atteint
  73,62. Bras 2 : A2 = s·a_T = 25,32 mm. Roues d'about de 28 dents (24 dans la première version, fou de 53) : les
  rainures de l'Oldham du bout, creusées dans W2 autour de la fusée du pont, gardent ainsi 1,03 mm sous le pied.
- **Bague excentrique** au bout du bras 1 : elle tourne dans le bras 1 autour de T. Son alésage, décalé de
  **ε = s·a·e²/4 = 0,0842 mm**, porte l'arbre B2 en T' = T + ε·u(3L − 2ϖ). V2 (28 dents) y est calée, menée par la
  chaîne V depuis V0 sur le tube E : l'angle absolu est conservé. Le calage α de l'excentrique absorbe exactement
  les constantes des dentures (k_E, w2) et le terme −2ϖ.
- W2 (centre T, angle absolu φ_C,T) mène B2 (centre T') par un **Oldham de décalage ε** : exact à tout décalage.
  Le bras 2 est calé sur B2 à φ_C,T + 180°. Le pied de B2 est la goupille du suiveur F. Ainsi T' − F = s·X_p,EQE
  (vérifié à 1e-9 mm) et G − O = s(X_p,EQE − X_T).
- Le couple 3:1 (`mars_epicyclet` de trains.json, rapport 3, taux 3 × mars_L) est 48 → 16 | 32 → 32 sur l'arbre
  fixe B_E, m 0,5, entraxes 16 et 16 : deux engrènements, donc +3L (phys +1, le sens de mars_L), sortie coaxiale à L.
  trains.json décrivait d'abord un étage unique 60:20 ; il ne convient pas. Il sort à 20 mm de l'axe et en sens
  inverse (−3L), alors que l'épicyclet est un angle absolu (§ 10.1 : le signe opposé est pire que l'équant seul).
  Pour le ramener sur l'axe à rapport 1, il faudrait un couple 40:40 dont la roue sur B_E atteint r 30,5 > 28 (bloc
  uak) ; la roue de 60 (r 15,5) toucherait en outre l'arbre B_T à 16 mm. `tools/trains.py` décrit donc désormais le
  couple réalisé (avec `longitude=True`, qui impose phys +1). Ont été régénérés : trains.json et trains.md,
  architecture.json et architecture.md (0 collision ; roues ≈ 513 au lieu de 511), étude (etude.html), preuves Lean
  (`ratio_mars_epicyclet`, `sens_mars_epicyclet` : phys +1 ; `lake build` vert, 249 théorèmes). scene.json est
  inchangé : dans la maquette, le couple n'existe que par les pièces de la tour (kepler.json). La tour relit
  trains.json à la construction (`tower_mars.epicyclet_train`) : tout écart lève une erreur, et un test le vérifie.

### 10.5 Résultats (verify.py, rapport complet ; audit séparé à 20 000 états aléatoires)

| Contrôle | Résultat |
|---|---|
| exactitude des lois | ≤ 1,1e-13 rad (angle du bras 2), épicyclet 5,7e-14, géo 4,6e-14, hélio 9,8e-15 ; G − O : 2,9e-12 mm |
| éphémérides 2000–2100 (pas 1 j) | géo **0,273°**, hélio **0,070°** (seuil 0,298°, marge 0,025°, la plus faible des 8 tours relativement au seuil : 8 % ; en valeur absolue, Neptune 0,011°) ; mécanisme seul (référence commune DE441) : 0,247° et 0,067° ; écart de taux de mars_L +0,0060°/siècle |
| contre DE441 (diagnostic, pas 10 j) | géo 0,247°, hélio 0,099° |
| décomposition géo | modèle EQE seul 0,065° (équant seul : 0,601°) ; Kepler exact à éléments figés contre ephem (mêmes L moyennes) : 0,201° (inclinaison, séculaire) |
| interférences (72 × 72 + 2026) | 203 paires, minimum 0,517 mm (collet / entretoise de la manivelle de Mars) ; paires liées : jeu mini 0,00102 mm |
| goupilles, Oldham | marges ≥ 0,301 mm ; Oldham : jeu axial 0,3 mm, tenons engagés 1,0 mm ; transmission ≤ 5,36° |
| architecture | 31 paires, minimum 0,75 mm (prise / orr_mars#r0) ; P2 : jeu 0,878 mm (tube H) |
| encombrement | E3 r ≤ 27,32 (limite 28) ; module r ≤ 73,62 (limite 75) |
| fabrication | paroi minimale 0,816 mm (tubes du nid) ; épaisseurs ≥ 1,0 mm (lèvres, collet, pont du bras 1) |
| tenue (§ 6.7) | C0–C3 passent ; C2 (≤ 0,02 mm) : goupille Terre 0,0009, goupille de Mars 0,0148, pied de B2 0,0169, G 0,0159 mm ; bague excentrique tenue sur 7,9 mm (α 2,03 mrad) ; nid : portée 15,9 mm (2,3·D) |

L'erreur géocentrique (0,273°) dépasse le budget de 0,24° de mechanisms.md § 2.5, mais reste sous le seuil du contrat
(0,298°), avec la plus petite marge relative des 8 tours (0,025°, 8 % du seuil ; en valeur absolue, celle de Neptune
est plus petite : 0,011°). Le modèle EQE lui-même ne coûte que 0,065°. Le reste vient
du plan figé et des éléments figés en 2050 (0,201°), et de la denture de mars_L (+0,0060°/siècle contre la référence
commune, ×3,7 à l'opposition : de 0,247° pour le mécanisme seul à 0,273°).

### 10.6 Variante non retenue et limites

- **3φ_C − 2ϖ au lieu de 3L − 2ϖ** : la position est meilleure (2,7e-4·a), de même que l'angle héliocentrique
  (0,0155°) et l'erreur géo sur 2000–2100 (mécanisme seul, référence commune : 0,206° au lieu de 0,247°). Elle se réaliserait sans couple 3:1, par une roue
  solaire **fixe** au pivot du bras 1 menant V2 (z_solaire = 2 z_V2, entraînement direct). Mais il n'existe aucune
  pièce fixe coaxiale au pivot du bras 1 au-dessus de P2 : le nid tourne et le bossage F est sous le suiveur F. La
  spécification (couple 3:1 sur L, arbre mars_epicyclet) est donc gardée. À reconsidérer si une roue solaire fixe
  devient possible.
- Pièces minces : arbre B2 Ø 1,5 sur 15,6 mm (du suiveur F au bras 2), arbres B_T et B_E Ø 1,5 sur 11,9 et 8,9 mm,
  paliers de la manivelle de Mars et de B_T/B_E dans un pont de 1,5 mm prolongé par des paliers de 4,1 mm.
- Assemblages : la collerette de l'arbre du suiveur O (moyeu 1 de l'Oldham O → A) est tournée au bout de l'arbre
  (« même corps ») : calée bout à bout, elle ne transmettait aucun couple. La goupille G entre de 1,0 mm dans le
  bras 2 (0,7 mm avant).
- E3 est plein (dernier plan à 202,8 sur 204). Les plans font 1,2 à 1,5 mm ; lèvres de la couronne Terre, collet,
  entretoise et lèvre de la manivelle de Mars : 1,0 à 1,04 mm (≥ 1).
- **Pile du bout du bras 1 sans butée axiale.** W2 (227,7–229,7), la fusée (227,7–230,0 ; faces basses affleurantes),
  la bague de V2 et le corps de B2 ne sont tenus en z que par les jeux de 0,3 mm entre plans : collier de B2
  224,1–225,6, disque de l'Oldham du bout 225,9–227,4 (flottant), W2 au-dessus. W2 peut descendre de 0,3 mm (0,6 si
  le disque descend aussi sur le collier) et ne garder que 1,7 mm (1,4) de sa portée de 2 mm sur la fusée, déjà
  signalée (`span_rule` faux). Aucun critère du § 6.7 ne porte sur la position axiale (C3 n'exige des butées que
  pour un plateau dans un alésage fixe ; W2 tourne sur le bras 1) et le basculement de W2 n'atteint aucune goupille
  (l'Oldham est entre deux) : le verdict n'en dépend pas. À reprendre en K2 ou à la prochaine retouche : épaulement
  (ou circlip) sur la fusée sous W2, et butées déclarées de V2 entre le pont du bras 1 et le bras 1 (jeux de 0,3 mm
  ramenés à 0,02).
- Pour K2 : les roues sont toutes concentriques (`gear.bore`). La rainure de Mars est portée par un bras rainuré
  soudé à une couronne dentée, et l'excentrique par la bague V2 : la roue à développante dessinée par K2 ne cache
  donc aucun trou.

## 11. Tour de Mercure : résolveur de Kepler (RK) et ellipse exacte à deux bras

Code : `tower_mercury.py` (géométrie, E3), `tower_mercury_mod.py` (nid coaxial, prise, module E2),
`tower_mercury_meta.py` (calages, boucle fermée, sorties, contrôles propres), `tower_mercury_meta2.py` (contacts,
overrides, paramètres) ; lois ajoutées à `laws.py` (`newton_loop`, `ellipse_arms`, `kepler_true_lon`) ; contact
`rack_mesh` ajouté à `check_laws.py` ; crochet `extra_checks` dans `verify.py` ; tests `tests/test_kepler_mercury.py`.

### 11.1 Le résolveur : ce qui impose M = E − e sin E

Trois membres coaxiaux sur un **axe fixe B** (à 20 mm de A, planté dans P3), différentiel à engrenages droits à
**satellites par paires** (3 plans : s1–p1, p1–p2, p2–s2 ; planétaires égaux 40 dents, satellites 14 dents) :
le porte-satellites vaut la demi-somme, c = (s1 + s2)/2 (vérifié pièce à pièce : dθ_s2/dθ_c = 2, dθ_s2/dθ_s1 = −1).

- s1 est mené par la roue L (40:40, engrènement direct) : s1 = −M + cte (M = L − ϖ, ϖ figé en 2050).
- Le membre s2 porte la roue-manivelle et son **maneton à R_y** du centre B ; la **coulisse écossaise** (plaque à
  fente transversale) se déplace de x = R_y·sin E le long de sa direction, guidée par deux goujons fixes plantés
  dans P3, qui montent jusqu'au plan c5 et passent dans deux lumières de la plaque même (dans le plan du maneton), à
  29,3 mm l'un de l'autre le long de la glissière, de part et d'autre du pignon, des satellites et du fou P ; la
  crémaillère, sans lumière, est vissée à la plaque par le montant. Chaque goujon est épaulé : un collet fixe sous la
  plaque (plan c4, hors de la roue-manivelle : goujon 1 à 15,6 mm de B) et une tête vissée au-dessus (202,92–203,92),
  à 0,02 mm de chaque face (butées déclarées, anneau de contact r 3,58–4,38 autour du goujon, hors de la lumière
  dans toutes les positions de la plaque). La plaque, en polygone, déborde de chaque anneau de sa course.
- La **crémaillère** de la coulisse fait tourner le **pignon du porte-satellites** (48 dents, ρ_p = 12 mm) de x/ρ_p.
- Donc 2c = (2R_y/ρ_p)·sin E et s2 = 2c − s1 : avec **R_y/ρ_p = e/2** (et non e : le porte-satellites ne prend que
  la demi-somme), s2 = −(M + e sin E) = −E. La boucle est fermée : le différentiel impose E. R_y = 1,234 mm.
- dM/dE = 1 − e cos E ∈ [0,794 ; 1,206] mesuré sur le mécanisme (différences finies de L, 20 000 états) : **jamais
  de point mort** ; n'importe quel membre peut mener. Le porte-satellites oscille de ±5,89° (= e/2 rad).
- `laws.newton_loop` résout la boucle **à partir des pièces** (nombres de dents, pivots, R_y, ρ_p) : résidu
  ≤ 2,3·10⁻¹³ rad ; E mécanique contre `kepler_E` : 3,4·10⁻¹³ rad.
- Calages (constantes d'assemblage, `calibrate`) : phase du maneton k_pin = angle(t) + ψ0 − π/2 (E = 0 au
  périhélie), phase des dents de la crémaillère (dent/creux), clavetages des moyeux du module (`set_keys`).
  Démonstration : θ_s2 = K0 − L + 2θ_c ; avec E = −θ_s2 − ψ0, ψ0 = ϖ − K0 : 2θ_c = e·cos(E + π/2) = −e sin E ⇒
  E − e sin E = L − ϖ.

**Sorties en A** : +E par renvoi_E (30 dents, membre s2) → fou_P (40) → roue_PE (30) ; −E par roue-manivelle (40) →
roue_SE (40) en prise directe. L'**inverseur 1:1** de `mercury_counter_arm` (conique dans `trains.json`) est
réalisé par cette différence de parité (un fou contre zéro) : même loi exacte, sans roue conique.

### 11.2 Le nid coaxial et l'ordre des plans

À une cote donnée, un membre ne porte une pièce que s'il est le plus extérieur ; le membre qui commence le plus bas
en E3 est donc le plus intérieur et finit le plus haut en E2. Le module impose l'ordre des têtes (du bas vers le
haut) H, S_T, SE, PE ; d'où en E3 l'ordre des pieds PE (c1), SE (c4), S_T (c5), H (T1) — d'où aussi la place des
renvois (PE par un fou au plan c1, où le planétaire s2 n'est pas ; SE en direct au plan c4). Rayons extérieurs :
PE 1,00 · SE 1,85 · S_T 2,70 · H 3,55 ; H passe le trou existant de P2 (r 4,3) avec 0,75 mm de jeu.
La copie de l'UAK Terre (Q_T = A sur Y, ρ_T = 9, C_T dans une couronne fixe) ramène φ_C,T en A par un **fou de
24 dents** (roue 48 sur la manivelle, roue 48 sur S_T) : un Oldham C_T → A était impossible car l'arbre L doit
encore traverser vers le résolveur.

```
 z (mm)   plan   en A (axe de la tour)              en B (résolveur) / ailleurs
 207,3    T1     roue de prise 46 dents (tube H)     partenaire orr_mercury#prise inchangé à 23 mm (P1 = A)
 201,4    c5     roue S_T 48                         plaque de la coulisse (fente transversale, lumières des goujons) ; fou Terre (D)
 199,6    c4     roue SE 40 (−E)                     roue-manivelle 40 + maneton (R_y) ; montant de la coulisse
 197,8    c3     —                                   pignon 48 du porte-satellites + bras ; crémaillère ; goujons (jusqu'à c5)
 196,0    c2     —                                   planétaire s2 40 ; p2
 194,2    c1     roue PE 30 (+E)                     renvoi_E 30 → fou_P 40 (I) ; p1–p2
 192,4    c      roue L 40 (fin de l'arbre L)        planétaire s1 40 ; p1
 190,6    b'     roue Terre 48 (C_T)                 fou Terre 24 (D, de b' à c5)
 189,1    b      manivelle-plateau Terre (C_T, r 14,5)  couronne fixe entre deux lèvres (haute en arc), 3 piliers
 187,3    a      bras rainuré Terre (fin de Y)
```

### 11.3 Le module à ellipse exacte (E2, R = 60, s = 39,69 mm/ua)

X_p = −ae·u(ϖ) + ((a+b)/2)·u(ϖ + E) + ((a−b)/2)·u(ϖ − E) exactement. Pivot du module en A ; le **petit bras**
(a−b)/2 = 0,164 mm est l'**excentrique** au sommet de SE (centre P1' tournant à ϖ − E) ; le **grand bras**
(a+b)/2 = 15,2 mm (bras 1) tourne sur l'excentrique, centré en P1', par un manchon brasé (228,3–235,4, ajustement de
précision), et reçoit ϖ + E de PE par un **Oldham à décalage tournant** (exact quel que soit le décalage, même
variable) ; W0 tourne sur ce manchon et reçoit φ_C,T de S_T par un second Oldham, dont les rainures sont dans le moyeu
de W0 ;
chaîne 1:1 m 0,4 (28 – 10 – 28), A1 = m(z0 + z_fou) = 15,2 mm ⇒ s = A1/((a+b)/2). L'arbre de W2 au bout du bras 1
est le **point planète** : T1 − F = s·X_p avec F = A − s·C_p (à 3,16 mm de A) ; le suiveur F (héliocentrique, Kepler
exact) revient en A par l'Oldham F et le tube H vers la roue de prise. Bras 2 = s·a_T à φ_C,T + 180° ; goupille G ;
suiveur O (O = A + s(C_T − C_p), à 2,58 mm de A) ; Oldham O → A ; geo_mercury#z0 reste sur l'axe.
Identité G − O = s(X_p − X_T) : 1,1·10⁻¹¹ mm. Rayon balayé maximal 62,17 mm (bloc r 65). Les quatre Oldham du module
ont un corps de 1,0 mm, 0,3 mm de jeu de chaque côté et des tenons engagés de 1,0 mm (rainures traversantes dans les
moyeux). L'arbre de W2 tourne dans trois alésages repris en ligne après brasage (pont dans le plan de l'Oldham F, hors
de portée du disque, porté par une colonne ; bras 1 ; bossage du bout, jusque sous le bras 2) sur 14,1 mm
(223,8–237,9). Pile de E2 (remontée de 0,7 mm le 2026-10-07, § 11.5) : bossage F 221,0–222,2 ; suiveur F
221,2–223,5 (portée 221,2–222,2, rainures de l'Oldham F 222,5–223,5) ; Oldham F et pont 223,8–224,8 ; excentrique
228,7–236,1 ; W0 231,2–233,0 ; bras 1 233,3–234,8 ; Oldham B 235,1–236,1 ; moyeu de PE 236,4–237,9 ; bras 2
238,2–239,6 ; collerette de geo_mercury#z0 239,9–241,4 ; Oldham O 241,7–242,7 ; suiveur O 243,0–244,7 sur un bossage
pendu à P1 (243,5–249), où G s'engage de 1,3 mm.

### 11.4 Résultats (verify.py complet, tour de Mercure)

| Contrôle | Résultat |
|---|---|
| § 6.1 lois (5 184 + 365 + 20 000 états) | géo 4,2·10⁻¹³, hélio 4,8·10⁻¹³, E 4,5·10⁻¹³, excentrique 5,7·10⁻¹³ rad ; G − O 1,1·10⁻¹¹ mm |
| Résolveur (`mechanism`) | résidu 2,3·10⁻¹³ rad ; dM/dE ∈ [0,7944 ; 1,2056] ; R_y/ρ_p = e/2 ; porte-satellites = −(e/2) sin E à 2·10⁻¹⁵ |
| § 6.2 éphémérides 2000–2100 (pas 1 j) | **géo 0,252°**, hélio 0,243° (seuil 0,322°) ; mécanisme seul (référence commune DE441) : 0,252° / 0,256° ; écart de taux −0,008°/siècle ; contre DE441 (pas 10 j) : 0,249° / 0,244° |
| § 6.3 contacts (102 lignes : 96 contacts de kepler.json, 5 liaisons d'architecture, angle de transmission) | engrènements 1e-9, crémaillère : ligne 1·10⁻¹⁴ mm, calage 2·10⁻¹⁴ mm ; 4 Oldham exacts à 2·10⁻¹⁴, course ≥ 0,301 mm, rainures hors des portées (paroi ≥ 0,8 mm) ; goupilles ≥ 0,301 mm ; butées des goujons : jeu 0,02 mm, anneau sur la matière de la plaque ; transmission ≤ 0,96° |
| § 6.4 interférences (448 paires, tenons des Oldham compris) | min 0,546 mm (arbre L / manivelle T) ; tenons ≥ 0,5 mm (bossage O compris) ; paires liées : jeu mini 0,00104 mm |
| § 6.5 encombrement | E3 r ≤ 41,60 (≤ 42 ; goujons écartés de 29,3 mm, plaque en polygone) ; E2 r ≤ 62,17 (≤ 65) ; architecture 66 paires, min 0,546 ; P2 : jeu 0,748 |
| § 6.6 fabrication | paroi min 0,8 mm (rainures des Oldham W, B, O ; tubes du nid 0,826) ; rainures de l'Oldham F débouchant dans l'alésage du suiveur F, au-dessus du bossage ; dents 10–48, m 0,4–0,5 |
| § 6.7 tenue | C0–C3 passent ; C2 (≤ 0,02 mm) : goupille Terre 0,0016, maneton 0,0119 (0,0056 côté maneton, 0,0063 côté coulisse), crémaillère 0,0059 (coulisse retenue par 4 butées : α 1,10 mrad autour de la normale à la glissière, 3,04 mrad autour d'elle), pied de l'arbre de W2 0,0170, G 0,0172 mm (0,0703 au texte du contrat, hors verdict, § 9) ; bras 1 sur 7,1 mm (α 1,41 mrad), arbre de W2 sur 14,1 mm (α 1,14 mrad), porte-satellites sur 8,2 mm (α 1,95 mrad) |

L'erreur géocentrique restante (0,25°) est l'inclinaison de Mercure (7°), hors du modèle plan : c'est le budget
§ 2.5 de mechanisms.md (0,26°). L'erreur héliocentrique 0,24° est la réduction à l'écliptique (tan²(i/2)).

### 11.5 Limites et points laissés à K2

- Volume : tout tient dans E3 (r 41,60 sur 42, 187,3 → 203,92 avec les têtes des goujons) et E2 ; aucune demande
  de place.
- La crémaillère est exportée comme un polygone plein (kind `rack`, champs `rack.m`, `pitch_y`, `x0`, `pitch`) :
  K2 ne taille que des roues ; à K2 de denter la crémaillère s'il veut la montrer (le pignon et la crémaillère
  sont liés, donc exclus des contrôles d'interférence).
- Pièces fines : maneton Ø 1,2 excentré de 1,234 mm ; petit bras 0,164 mm (excentrique) ; goupille G 6,1 mm de long
  (11 mm avant l'abaissement du suiveur O) ; arbre de W2 17,7 mm (du suiveur F au bras 2). Sensibilité : une erreur
  de 0,02 mm sur G donne 0,05° au plus près.
- Satellites : une seule paire (cinématiquement suffisante ; le porte-satellites ne fait qu'osciller de ±5,9°) ;
  une deuxième paire d'équilibrage n'a pas été étudiée. Porte-satellites sur deux paliers (2026-10-07) : un flasque
  (191,1–192,1, sous s1 et p1) tourne sur l'axe fixe B et reçoit le pied des goujons de p1 et p2, chassés aux deux
  bouts ; flasque, goujons et pignon assemblés, les deux alésages (flasque sur B, pignon sur le manchon s2) sont
  repris en ligne, ajustements de précision : portée 8,2 mm (2,2·D) au lieu de 1,5 mm sur le seul manchon (α 26,7 →
  1,95 mrad) ; les goujons ne pendent plus de 5,4 mm sous leur seul appui. s1 et le fou de E passent aussi en
  ajustement de précision (α 26,7 → 6,7 mrad ; leur engrènement est dans le plan de leur palier).
- Porte-satellites d'**une pièce** : pignon 48 dents et bras des goujons dans le plan c3 (`pignon`, avec
  `gear.extra_shapes` : K2 réunit la denture et le bras). Il était exporté en deux pièces « vissées » occupant le même
  volume (92 mm² de recouvrement, invisibles aux contrôles car liées).
- Membres d'une pièce (« même corps ») : roue-manivelle taillée au bout du manchon s2, excentrique tourné au bout du
  tube SE, W0 et son moyeu (roue à collerette ; le manchon de W0 de la première version a disparu) ; ils étaient
  déclarés calés ou brasés bout à bout, ce qui ne transmet pas de couple. Le tube S_T entre de 1,0 mm dans son moyeu
  (0,9 avant).
- **Crémaillère au C2 (2026-10-07).** La crémaillère (plan c3, 3,6 mm sous la plaque) n'est pas guidée dans son
  plan. Avant, rien ne retenait le basculement de la coulisse autour de la normale à la glissière (les goujons sont
  libres le long de leurs lumières) et le C2 ne jugeait que les goupilles : la crémaillère pouvait reculer sans
  qu'aucun contrôle le voie (1 mrad de basculement ≈ 0,034° sur E). Depuis : collets et têtes des goujons (ci-dessus),
  et `support.py` compte au C2 tout contact d'un corps en translation, crémaillère comprise (déport le long de la
  crémaillère au milieu de l'engagement ; sans butées, non borné, donc échec ; test `test_rack_counts_in_c2`).
- **Tenons des Oldham F et O (2026-10-07).** Dimensionnés par `oldham_dims`, ils tombaient dans les alésages des
  suiveurs F et O, entamaient les bossages fixes (0,4 et 0,5 mm en z) et leurs rainures coupaient les portées des
  suiveurs ; aucun contrôle ne le voyait. Oldham O : tenons portés au-delà du bossage O (rainures du suiveur O à
  0,8 mm de son alésage ; disque r 10,7, collerette et moyeu du suiveur r 14,0, hors de portée de G).
  Oldham F : le même dimensionnement porterait le moyeu H vers r 17, dans le passage de l'arbre de W2 ; le suiveur F
  est donc épaissi (221,2–223,5) : portée de 1,0 mm sur le bossage, 0,3 mm de jeu, puis la bande des rainures, au-
  dessus du bossage ; la pile du module monte de 0,7 mm (le bossage O, pendu à P1, raccourcit). Les rainures des
  Oldham W (moyeu de W0) et B (bras 1) gardent aussi 0,8 mm de paroi. Contrôles ajoutés : volume des tenons au
  § 6.4 (`check_space.lug_volumes`) et paroi rainure/portée au § 6.3 (`groove_journal` des contacts Oldham).
- La roue-manivelle est pleine (alésage 0 : l'axe B s'arrête au plan c3) ; K2 traite un alésage ≤ 0 comme une roue
  pleine.
