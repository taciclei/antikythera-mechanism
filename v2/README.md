# Anticythère 2.0 : la machine refaite avec la science de 2026

> ⚠️ **Ce n'est pas une reconstruction historique.** Ce dossier contient une **évolution moderne** de la machine
> d'Anticythère. Elle garde l'esprit antique : une boîte de bronze, une manivelle, des cadrans. Mais tout ce qu'elle
> calcule repose sur l'astronomie d'aujourd'hui.
>
> La reconstruction historique (la « v1 ») est à la racine du dépôt, figée par le repère
> [`v1-historique`](https://github.com/taciclei/antikythera-mechanism/releases/tag/v1-historique).

**État : étude de conception terminée.** [Lire l'étude](https://taciclei.github.io/antikythera-mechanism/v2/) (page
illustrée), ou le dossier [`study/`](study/). L'architecture (version 4) est vérifiée pièce par pièce, sans collision, et
a été relue par trois revues adversariales. **La maquette 3D** (Blender, 392 pièces de mécanique et les 327 pièces des tours de
Kepler, contrôle d'interférence sans recouvrement ni collision) et **256 preuves Lean 4** sont faites : voir
[`blender/README.md`](blender/README.md).

**En cours : l'intérieur des blocs pièce par pièce, en commençant par les tours de Kepler** ([`study/kepler.md`](study/kepler.md),
[`tools/kepler/`](tools/kepler/CONTRACT.md)). Les 8 tours sont dessinées (327 pièces, `spec/kepler.json`) et passent
tous les contrôles de `tools/kepler/verify.py`, tenue mécanique des paliers comprise : Mars a reçu un pont au bout
du bras 1, qui tient la bague excentrique de V2 sur trois alésages en ligne ; Mercure, un bras 1 qui tourne sur
l'excentrique par un long manchon, un arbre de W2 sur trois alésages en ligne, une coulisse guidée dans le plan de
son maneton et tenue entre les collets et les têtes de ses goujons, et un porte-satellites sur deux paliers. Le
contrôle traite le « nid » coaxial central comme référence rigide (décision du 2026-10-08) ; lu au texte strict, il
dépasserait encore à la goupille G de sept tours, valeurs publiées hors verdict (`study/kepler.md` § 9). Simulées par leur cinématique exacte, les tours
restent à 0,26° au plus du ciel réel (JPL DE441, 2000–2100). Fait (phase K2, 2026-10-08) : elles sont reconstruites
dans la maquette Blender, sans collision sur une grille de positions planète × Terre, et mènent les aiguilles des
planètes et du Soleil par la vraie chaîne `geo_<p>` (sur 2026, à 0,20° au plus des éphémérides de `ephem.py`). La
Lune suit encore les éphémérides (0,352° au plus de la formule de l'Almanach).

## Ce qui change par rapport à l'original

| | Machine antique (v1) | Anticythère 2.0 |
|---|---|---|
| Planètes | 5 (Mercure à Saturne), sur des cercles (Hipparque) | **8** : Uranus et Neptune en plus, orbites **képlériennes** |
| Lune | anomalie d'Hipparque (±6,6°) | anomalie, **évection** et **variation** : 0,26° d'erreur au plus |
| Rapports d'engrenages | relations babyloniennes | **périodes modernes** : moins de 0,01° de dérive par siècle |
| Calendrier | égyptien de 365 jours, cycle de Méton | **grégorien** (bissextiles 4/100/400), jour de la semaine |
| Temps | — | **heure sidérale**, **équation du temps**, **précession** des équinoxes |
| Éclipses | spirale du Saros, signes Σ / Η | Saros, plus distance au nœud : **magnitude** et indication de l'hémisphère |
| Affichage | ciel vu depuis la Terre | ciel vu depuis la Terre (face avant) **et** système solaire vu d'en haut (planétaire sur le dessus) |
| En plus | — | les **lunes galiléennes** de Jupiter (résonance 1:2:4) |

## Organisation

```
v2/
  research/   constantes modernes, mécanismes, précédents historiques (horloges de Strasbourg, de Jens Olsen…)
  spec/       trains d'engrenages (trains.json), architecture vérifiée (architecture.json), tours de Kepler (kepler.json)
  tools/      scripts qui calculent, placent, vérifient et dessinent tout
  study/      trains.md, architecture.md, kepler.md, les revues, la page etude.html, ses figures et ses rendus
  blender/    la maquette 3D (construction, contrôles, rendus) et son contrat
  lean/       les preuves Lean 4 de la v2
```

Les principes de la v1 restent valables :
- une source de vérité unique ;
- des rapports vérifiés en fractions exactes, puis prouvés en Lean 4 ;
- des limites dites clairement.

---

# Anticythère 2.0 (English)

> ⚠️ **Not a historical reconstruction.** This folder is a **modern evolution** of the Antikythera Mechanism. It keeps
> the ancient spirit (a bronze box, a crank, dials) but computes with 2026 astronomy:
> - 8 planets on Kepler orbits;
> - a modern Moon with evection and variation;
> - the Gregorian calendar, sidereal time, the equation of time and precession;
> - eclipse magnitude;
> - Jupiter's Galilean moons;
> - a geocentric front dial plus a heliocentric orrery on top.
>
> The historical reconstruction (v1) is the rest of this repository, frozen at the
> [`v1-historique`](https://github.com/taciclei/antikythera-mechanism/releases/tag/v1-historique) tag.

**Status:** the design study is complete. [Read it](https://taciclei.github.io/antikythera-mechanism/v2/) (illustrated
page, in French) or browse [`study/`](study/). The architecture (version 4) is checked part by part with no collision
and was reviewed by three adversarial reviews. **The 3D model** (Blender, 392 mechanism parts plus the 327 parts of the Kepler
towers, interference check with no overlap and no collision) and **256 Lean 4 proofs** are done: see
[`blender/README.md`](blender/README.md).

**In progress: the inside of the blocks, part by part, starting with the Kepler towers** ([`study/kepler.md`](study/kepler.md),
[`tools/kepler/`](tools/kepler/CONTRACT.md)). All 8 towers are designed (327 parts, `spec/kepler.json`) and pass
every check of `tools/kepler/verify.py`, including the mechanical support of the bearings: Mars got a bridge at the
tip of arm 1 that holds the eccentric bush of V2 in three line-bored bores; Mercury got an arm 1 that turns on the
eccentric through a long sleeve, a W2 arbor in three line-bored bores, a slider guided in the plane of its crank pin
and held between the collars and heads of its studs, and a planet carrier on two bearings. The check treats the central
coaxial "nest" as a rigid reference (owner decision, 2026-10-08); read strictly, pin G of seven towers would still
exceed the limit, and those values are published outside the verdict (`study/kepler.md` § 9). Simulated with their exact kinematics, the towers stay within
0.26° of the real sky (JPL DE441, 2000–2100). Done (phase K2, 2026-10-08): they are rebuilt in the Blender model,
with no collision over a grid of planet × Earth positions, and they drive the hands of the planets and the Sun through
the real `geo_<p>` chain (over 2026, within 0.20° of the `ephem.py` ephemerides). The Moon still follows the
ephemerides (within 0.352° of the Almanac formula).
