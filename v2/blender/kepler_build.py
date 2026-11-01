"""Anticythère 2.0 — tours de Kepler dans la maquette (phase K2) : v2/spec/kepler.json → objets Blender.

INACTIF tant que la spec n'existe pas : build_v2.py, animate.py et check.py font alors exactement ce qu'ils faisaient
(aucun objet, aucune clé de rapport en plus). Contrat de la spec : v2/tools/kepler/CONTRACT.md (§ 3 angles, § 4 API,
§ 5 pièces) ; conventions Blender : CONTRACT.md § 8.

Chemins, dans cet ordre : arguments après « -- » (--kepler-spec F, --kepler-tools D), variables d'environnement
V2_KEPLER_SPEC et V2_KEPLER_TOOLS, chemins enregistrés dans la scène par build_v2 (animate, check), sinon
v2/spec/kepler.json et v2/tools/kepler. Une spec donnée explicitement mais absente est une erreur.
API : motion.pose(part, state) → (x, y, θ) (repère machine, mm, θ trigonométrique autour de +z, pièce au pivot) ;
state_from_jours(tour, jours) → {"L", "LT"} (de motion.py s'il l'expose, sinon de frame.py). Le dossier est importé
par sys.path (paquet `<dossier>.motion` s'il a un __init__.py, sinon modules `motion` et `frame`).

- prepare_scene : retire de scene.json les blocs remplacés (uak_<p>, mod_<p> ; terre_maitre pour la tour de la Terre ;
  ou la liste towers.<p>.replaces ; plus les overrides {"remove": true}), ôte leurs noms des links/meshes_with/engages
  et applique les overrides (champs c, z, p, q, r, r_in, width, axis, phase ; une pièce `synth` coaxiale à sa
  `source` déplacée suit le nouveau centre) ;
- build_kepler : un objet par pièce dans V2_Kepler/V2_Kepler_<tour>, enfant d'un Empty fixe « V2_K_<tour> » posé à
  l'origine de la tour (positions clés petites, donc précises en float32) ; origine au pivot, z au milieu de [z0, z1] ;
  pose de repos = pose au 2026-01-01 ; matériau selon `kind` ;
- roue de la scène engrenée par une roue Kepler à pivot fixe : menée (motion « kepler », kepler_follow = id de la
  menante, angle = follow_ratio · θ_menante + follow_offset ; phase : une dent dans un creux sur la ligne des centres,
  au plus près du calage de scene.json) ; ses pièces coaxiales de même loi suivent (coaxial_followers) ;
- link_output_chains (après les faces) : la chaîne entière de chaque sortie suit la tour (law_followers).
"""
import copy
import importlib
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kepler_geom as KG  # noqa: E402
import parts as P  # noqa: E402

DEFAULT_SPEC = os.path.join(V2, 'spec', 'kepler.json')
DEFAULT_TOOLS = os.path.join(V2, 'tools', 'kepler')
COLL, ROOT_PREFIX, START = 'V2_Kepler', 'V2_K_', (2026, 1, 1)
EARTH = ('earth', 'terre', 'terre_maitre', 'earth_master')
OVERRIDE_KEYS = ('c', 'z', 'p', 'q', 'r', 'r_in', 'width', 'axis', 'phase')
KIND_MATERIAL = {'gear': 'brass', 'slotted_arm': 'brass', 'crank': 'brass', 'arm': 'brass', 'rack': 'brass',
                 'tube': 'brass', 'pin': 'steel', 'arbor': 'steel', 'slider': 'steel', 'follower': 'steel',
                 'oldham_disc': 'bronze', 'bush': 'bronze', 'plate_bush': 'bronze'}
TWO_PI = 2.0 * math.pi


# ------------------------------------------------------------------ chemins, spec, API
def paths(argv=None):
    """{'spec', 'tools'} : chemins explicites (arguments après « -- », puis environnement) ou None."""
    argv = sys.argv if argv is None else argv
    a = argv[argv.index('--') + 1:] if '--' in argv else []

    def arg(flag, env):
        v = a[a.index(flag) + 1] if flag in a and a.index(flag) + 1 < len(a) else os.environ.get(env)
        return os.path.abspath(v) if v else None
    return {'spec': arg('--kepler-spec', 'V2_KEPLER_SPEC'), 'tools': arg('--kepler-tools', 'V2_KEPLER_TOOLS')}


class MotionAPI:
    """Façade de v2/tools/kepler : pose(part, state) → (x, y, θ) en flottants, state_from_jours(tour, jours)."""

    def __init__(self, motion, frame=None, tools=None):
        self.motion, self.frame, self.tools = motion, frame, tools
        self._state = getattr(motion, 'state_from_jours', None) or getattr(frame, 'state_from_jours', None)
        if self._state is None:
            raise ImportError('state_from_jours introuvable dans motion.py et frame.py (%s)' % tools)

    def pose(self, part, state):
        x, y, th = tuple(self.motion.pose(part, state))[:3]
        return float(x), float(y), float(th)

    def state_from_jours(self, tower, jours):
        return self._state(tower, float(jours))


def load_api(tools):
    """Importe motion.py et frame.py du dossier `tools` (sys.path) ; oublie d'éventuels homonymes d'un autre dossier."""
    tools = os.path.abspath(tools)
    if not os.path.isdir(tools):
        raise FileNotFoundError('dossier de l\'API Kepler absent : %s' % tools)
    pkg = os.path.basename(tools) if os.path.isfile(os.path.join(tools, '__init__.py')) else None
    base = os.path.dirname(tools) if pkg else tools
    if base in sys.path:
        sys.path.remove(base)
    sys.path.insert(0, base)
    for n in list(sys.modules):
        f = os.path.abspath(getattr(sys.modules[n], '__file__', None) or os.sep)
        if (n in ('motion', 'frame') or (pkg and n.split('.')[0] == pkg)) and not f.startswith(tools + os.sep):
            del sys.modules[n]
    if not pkg:
        # homonymes : un module de `tools` déjà chargé depuis un autre dossier (ex. blender/parts.py contre un
        # parts.py de l'API) serait pris à sa place par les `import x` absolus de l'API → erreur explicite
        own = {fn[:-3] for fn in os.listdir(tools) if fn.endswith('.py')} - {'motion', 'frame'}
        clash = sorted(n for n in own if n in sys.modules and not os.path.abspath(
            getattr(sys.modules[n], '__file__', None) or os.sep).startswith(tools + os.sep))
        if clash:
            raise ImportError('API Kepler : module(s) %s déjà chargé(s) depuis un autre dossier (homonymes de %s)'
                              % (', '.join(clash), tools))
    names = ['%s.motion' % pkg, '%s.frame' % pkg] if pkg else ['motion', 'frame']
    motion = importlib.import_module(names[0])
    try:
        frame = importlib.import_module(names[1])
    except ImportError:
        frame = None
    return MotionAPI(motion, frame, tools)


def load_spec(path):
    with open(path) as f:
        spec = json.load(f)
    if not isinstance(spec.get('towers'), dict):
        raise ValueError('%s : clé « towers » absente' % path)
    return spec


def kepler_parts(spec):
    """Pièces de toutes les tours (copies superficielles, « tower » rempli), dans l'ordre de la spec."""
    out = []
    for t, tw in spec['towers'].items():
        for p in tw.get('parts', []) or []:
            q = dict(p)
            q.setdefault('tower', t)
            out.append(q)
    return out


def context(spec_path, tools_path):
    """Contexte Kepler : spec, API, index id → pièce, chemins."""
    spec = load_spec(spec_path)
    return {'spec_path': os.path.abspath(spec_path), 'tools_path': os.path.abspath(tools_path), 'spec': spec,
            'api': load_api(tools_path), 'parts': {p['id']: p for p in kepler_parts(spec)}}


def activate(argv=None):
    """Contexte si la spec existe (chemin explicite ou v2/spec/kepler.json), None sinon (chaîne inchangée)."""
    x = paths(argv)
    spec = x['spec'] or DEFAULT_SPEC
    if not os.path.isfile(spec):
        if x['spec']:
            raise FileNotFoundError('spec Kepler absente : %s' % spec)
        return None
    return context(spec, x['tools'] or DEFAULT_TOOLS)


def remember(scene, ctx):
    """Enregistre les chemins dans la scène (relus par animate.py et check.py)."""
    scene['v2_kepler_spec'], scene['v2_kepler_tools'] = ctx['spec_path'], ctx['tools_path']


def context_from_scene(scene=None, argv=None):
    """Contexte pour animate.py et check.py : chemins explicites, sinon ceux de la scène, sinon par défaut."""
    sc = scene or bpy.context.scene
    x = paths(argv)
    spec = x['spec'] or sc.get('v2_kepler_spec') or DEFAULT_SPEC
    return context(spec, x['tools'] or sc.get('v2_kepler_tools') or DEFAULT_TOOLS)


# ------------------------------------------------------------------ scène : blocs remplacés, overrides
def overrides_of(tw):
    """{id: champs} depuis towers.<p>.overrides (liste de {"id"|"item": ...} ou dictionnaire id → champs)."""
    ov = tw.get('overrides') or {}
    items = ov.items() if isinstance(ov, dict) else [(o.get('id', o.get('item')), o) for o in ov]
    return {str(k): dict(v) for k, v in items if k is not None and isinstance(v, dict)}


def replaced_ids(spec):
    """Ids de scene.json que les tours remplacent (blocs et pièces retirées)."""
    out = set()
    for t, tw in spec['towers'].items():
        if tw.get('replaces') is not None:
            out.update(str(x) for x in tw['replaces'])
        elif str(t).lower() in EARTH:
            out.add('terre_maitre')
        else:
            out.update(('uak_%s' % t, 'mod_%s' % t))
        out.update(k for k, v in overrides_of(tw).items() if v.get('remove') or v.get('replaced_by'))
    return out


def prepare_scene(scene_parts, spec):
    """(pièces de scène à construire, rapport) : blocs remplacés retirés, noms retirés des liens, overrides appliqués."""
    drop = replaced_ids(spec)
    ovs = {}
    for tw in spec['towers'].values():
        ovs.update({k: v for k, v in overrides_of(tw).items() if not (v.get('remove') or v.get('replaced_by'))})
    by_id = {p['id']: p for p in scene_parts}
    out, applied = [], []
    for p in scene_parts:
        if p['id'] in drop:
            continue
        q = copy.deepcopy(p)
        for key in ('links', 'meshes_with', 'engages'):
            if q.get(key):
                q[key] = [x for x in q[key] if x not in drop]
        ov, src = ovs.get(q['id']), ovs.get(str(q.get('source')))
        if ov is not None:
            q.update({k: copy.deepcopy(ov[k]) for k in OVERRIDE_KEYS if k in ov})
            applied.append(q['id'])
        elif q.get('synth') and src is not None and 'c' in src and q.get('c') is not None:
            old = by_id.get(q['source'], {}).get('c')
            if old is not None and math.dist(old[:2], q['c'][:2]) < 1e-6:
                q['c'] = [float(src['c'][0]), float(src['c'][1])]
                applied.append('%s (suit %s)' % (q['id'], q['source']))
        out.append(q)
    return out, {'replaced': sorted(drop & set(by_id)), 'replaced_absent': sorted(drop - set(by_id)),
                 'overrides_applied': applied, 'overrides_unknown': sorted(set(ovs) - set(by_id))}


# ------------------------------------------------------------------ construction
def pivot(part):
    m = part.get('motion') or {}
    pv = m.get('pivot') or [0.0, 0.0]
    return float(pv[0]), float(pv[1])


def law(part):
    return str((part.get('motion') or {}).get('law', 'fixed'))


def tower_origin(spec, tower, index=None):
    """Origine de la tour : towers.<p>.origin|center|c, sinon le centre de axe_<p> (scene.json), sinon (0, 0)."""
    tw = spec['towers'].get(tower, {})
    for k in ('origin', 'center', 'c'):
        v = tw.get(k)
        if isinstance(v, (list, tuple)) and len(v) >= 2 and all(isinstance(x, (int, float)) for x in v[:2]):
            return float(v[0]), float(v[1])
    a = (index or {}).get('axe_%s' % tower)
    return (float(a['c'][0]), float(a['c'][1])) if a and a.get('c') else (0.0, 0.0)


def rest_pose(part, api, j0):
    """Pose (x, y, θ) au 2026-01-01 ; pièce fixe dont la loi n'est pas connue de pose() : (pivot, 0)."""
    try:
        return api.pose(part, api.state_from_jours(part['tower'], j0))
    except Exception:  # noqa: BLE001
        if law(part) != 'fixed':
            raise
        return pivot(part) + (0.0,)


def gear_bore(part, kindex, sindex):
    """Alésage d'une roue : gear.bore, sinon trou rond centré de ses formes, sinon plus gros support coaxial lié
    (cercle centré d'une pièce Kepler de même pivot, ou pièce de scene.json de même centre) + 0,05 ; sinon None."""
    g = part.get('gear') or {}
    if g.get('bore') is not None and float(g['bore']) > 0.0:     # 0 ou négatif : roue pleine (pas de trou)
        return float(g['bore'])
    if g.get('bore') is not None:
        return None
    r = KG.centered_hole_radius(part.get('shapes'))
    if r is not None:
        return r
    best, pv = None, pivot(part)
    for lid in part.get('links', []) or []:
        o, s = kindex.get(lid), (sindex or {}).get(lid)
        if o is not None and math.dist(pivot(o), pv) < 1e-6:
            rs = [float(sh['r']) for sh in o.get('shapes', []) if sh.get('type') == 'circle'
                  and math.hypot(*sh.get('c', [0.0, 0.0])) < 1e-6]
            best = max([best or 0.0] + rs)
        if s is not None and s.get('c') is not None and s.get('r') and math.dist(s['c'][:2], pv) < 1e-3:
            best = max(best or 0.0, float(s['r']))
    return best + P.BORE_CLEAR if best else None


def _root(tower, origin, coll):
    ob = bpy.data.objects.new(ROOT_PREFIX + tower, None)
    ob.empty_display_type, ob.empty_display_size = 'PLAIN_AXES', 6.0
    ob.location = (origin[0], origin[1], 0.0)
    ob['kepler_tower'], ob['kepler_origin'] = tower, [origin[0], origin[1]]
    coll.objects.link(ob)
    return ob


def build_one(part, coll, mats, api, j0, kindex, sindex, root):
    """Objet Blender d'une pièce Kepler (voir le docstring du module)."""
    z0, z1 = (float(v) for v in part['z'])
    name = P.obj_name(part['id'])
    if bpy.data.objects.get(name) is not None:
        raise ValueError('nom d\'objet déjà pris : %s' % name)
    g = part.get('gear') if part.get('kind') == 'gear' else None
    if g:
        extra = (part.get('shapes') or [])[1:] if g.get('extra_shapes') else []   # bras d'une roue d'une pièce
        me, info = KG.gear_mesh('K_' + name, g, z1 - z0, gear_bore(part, kindex, sindex), extra)
    else:
        me, info = KG.shapes_mesh('K_' + name, part.get('shapes'), z1 - z0)
    ob = bpy.data.objects.new(name, me)
    x, y, th = rest_pose(part, api, j0)
    th = (th + math.pi) % TWO_PI - math.pi          # angle de repos ramené dans [−π, π) (float32)
    ox, oy = root['kepler_origin']
    ob.parent = root
    ob.location = (x - ox, y - oy, (z0 + z1) / 2.0)
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = (0.0, 0.0, th)
    mat = (mats or {}).get(part.get('material') or KIND_MATERIAL.get(part.get('kind'), 'steel'))
    if mat is not None:
        me.materials.append(mat)
    ob['part_id'], ob['kind'], ob['tower'], ob['kepler'] = str(part['id']), str(part.get('kind')), part['tower'], 1
    ob['law'], ob['pivot'], ob['z'] = law(part), list(pivot(part)), [z0, z1]
    ob['motion'] = 'fixed' if law(part) == 'fixed' else 'kepler'
    ob['links'] = [P.obj_name(i) for i in part.get('links', []) or []]
    ob['meshes_with'] = [P.obj_name(i) for i in (g or {}).get('mesh_with', []) or []]
    ob['axis'], ob['source'], ob['collection'] = [0.0, 0.0, 1.0], str(part['id']), coll.name
    for k in ('label', 'role'):
        if part.get(k) is not None:
            ob[k] = str(part[k])
    for k in ('teeth', 'm', 'r', 'ra', 'bore', 'n_windows', 'union'):
        if info.get(k) is not None:
            ob['r_pitch' if k == 'r' else k] = info[k]
    coll.objects.link(ob)
    return ob


def setup_followers(kparts, kindex, api, j0, sindex=None):
    """Roues de scene.json menées par une roue Kepler à pivot fixe (gear.mesh_with) : motion « kepler » dérivé."""
    out, warn = [], []
    for part in kparts:
        g = part.get('gear') or {}
        for mid in (g.get('mesh_with') or []) if part.get('kind') == 'gear' else []:
            ob = bpy.data.objects.get(P.obj_name(mid))
            if mid in kindex or ob is None or ob.get('kepler'):
                if ob is None and mid not in kindex:
                    warn.append('%s : partenaire %s introuvable' % (part['id'], mid))
                continue
            tw = part['tower']
            cs = [api.pose(part, api.state_from_jours(tw, j0 + d))[:2] for d in range(-36500, 36501, 3650)]
            drift = max(math.dist(c, cs[0]) for c in cs)
            if ob.get('kind') != 'gear' or 'internal' in (str(ob.get('mesh')), str(g.get('mesh'))) or drift > 1e-6:
                warn.append('%s ~ %s : engrènement non pris en charge (roue intérieure, ou pivot mobile de %.3g mm)'
                            % (part['id'], mid, drift))
                continue
            zg, zs, m = int(g['teeth']), int(ob['teeth']), float(g['m'])
            sc = (sindex or {}).get(mid, {}).get('c')
            sx, sy = (float(sc[0]), float(sc[1])) if sc is not None else tuple(ob.location[:2])
            gamma = math.atan2(sy - cs[0][1], sx - cs[0][0])
            k, ps = zg / zs, TWO_PI / zs
            off = (gamma + math.pi + k * gamma - ps / 2.0) % ps
            # calage : parmi les positions qui engrènent (off + n·pas de la menée), celle qui est la plus proche
            # de l'angle que scene.json donnait à la menée au 2026-01-01 (écart ≤ un demi-pas)
            import animate
            want = animate.expected_angle_props(animate.motion_props(ob), j0)
            if want is not None:
                d = (want - (-k * rest_pose(part, api, j0)[2] + off) + math.pi) % TWO_PI - math.pi
                off += round(d / ps) * ps
            ob['law_motion'] = str(ob.get('motion', ''))
            _make_follower(ob, part['id'], -k, off, rest_pose(part, api, j0)[2])
            out.append({'id': mid, 'leader': part['id'], 'ratio': -k, 'offset': off,
                        'center_distance_err_mm': abs(math.dist((sx, sy), cs[0]) - m * (zg + zs) / 2.0)})
            out += coaxial_followers(mid, part['id'], -k, off, sindex, warn, rest_pose(part, api, j0)[2])
    return out, warn


def _set_rest_angle(ob, angle):
    """Pose de repos d'une pièce menée : angle autour de son axe, sur son canal (animate.drive_channel, sans créer
    de pivot ; un objet qui en aura un reçoit sa pose aux images clés)."""
    import animate
    tgt, sign, idx = animate.drive_channel(ob, create=False)
    if tgt is not None:
        tgt.rotation_euler[idx] = (sign * angle + math.pi) % TWO_PI - math.pi


def _make_follower(ob, leader, ratio, off, th_rest):
    """Pièce menée par une pièce Kepler : angle autour de son axe = ratio · θ_menante + off (convention de
    « ephem: » : animate.bake_kepler l'applique sur le canal de drive_channel, signe compris)."""
    ob['motion'], ob['kepler_follow'] = 'kepler', str(leader)
    ob['follow_ratio'], ob['follow_offset'] = float(ratio), float(off)
    _set_rest_angle(ob, ratio * th_rest + off)


def coaxial_followers(mid, leader, ratio, off, sindex, warn, th_rest=0.0):
    """Pièces de scene.json calées sur le même arbre que la roue menée `mid` (même centre, même loi « ephem: » ;
    liées à `mid` ou synthétisées sur elle, d'axe +z ou couchées comme la conique d'onglet sur sa tringle) : elles
    suivent la même loi Kepler, sinon deux pièces solidaires dériveraient l'une par rapport à l'autre (jusqu'à
    0,45° sur 2026 pour Mercure) et la paire d'onglet se recouvrirait.

    Loi de scene.json : angle = scale·v + phase autour de l'axe ; avec la valeur v déduite de la roue menée (axe
    +z) : angle_s = (scale_s/scale_m)·(angle_m − phase_m) + phase_s."""
    sm = (sindex or {}).get(mid)
    if not sm:
        return []
    if [float(a) for a in (sm.get('axis') or [0, 0, 1])] != [0.0, 0.0, 1.0]:
        warn.append('%s : roue menée d\'axe non +z, pièces coaxiales laissées sur leur loi éphémérides' % mid)
        return []
    out = []
    for sid, s in sindex.items():
        if sid == mid or s.get('motion') != sm.get('motion') or not str(s.get('motion', '')).startswith('ephem:'):
            continue
        tied = s.get('support') == mid or sid in (sm.get('links') or []) or mid in (s.get('links') or [])
        same_c = s.get('c') is not None and math.dist(s['c'][:2], sm['c'][:2]) < 1e-6
        if not (tied and same_c):
            continue
        ob = bpy.data.objects.get(P.obj_name(sid))
        if ob is None or ob.get('kepler'):
            continue
        ob['law_motion'] = str(s.get('motion'))
        k = float(s.get('scale', 1.0)) / float(sm.get('scale', 1.0))
        r_s, o_s = ratio * k, k * (off - float(sm.get('phase', 0.0))) + float(s.get('phase', 0.0))
        _make_follower(ob, leader, r_s, o_s, th_rest)
        out.append({'id': sid, 'leader': leader, 'ratio': r_s, 'offset': o_s, 'coaxial_with': mid})
    return out


def law_followers(spec, kparts, api, j0, followers, warn, sindex=None, days=366):
    """Toute la chaîne d'une sortie de tour suit la tour (sortie géocentrique → geo_<p>, carrousel, aiguille ;
    Soleil ; orrery héliocentrique → tringle et bras du couvercle).

    Référence d'une loi « ephem:K » : une pièce de scène de loi K liée à une pièce Kepler P, soit par une liaison
    « fixed » (arch_links : la pièce tourne avec P, calage pris au 2026-01-01 sur l'éphéméride), soit menée par P
    (roue ou pièce coaxiale déjà suiveuse). Son angle vaut a·θ_P + b, d'où v(j) = (a·θ_P + b − phase_i)/scale_i, et
    tout objet de loi K (pièces de scène et faces : aiguilles, cadrans, bras de l'orrery) prend
    angle = scale·v + phase. Les écarts relatifs entre pièces d'une même loi sont ceux de scene.json : les
    engrènements restent calés. Renvoie, par loi, l'écart de v à l'éphéméride sur `days` jours (degrés)."""
    import animate
    import numpy as np
    eph = animate.ephem_module()
    kindex = {p['id']: p for p in kparts}
    refs = {}                                      # loi K → (pièce P, objet i, a, b, origine)
    links = [al for tw in spec['towers'].values() for al in (tw.get('arch_links') or [])]
    for al in links:
        part = kindex.get(al.get('part'))
        if part is None or al.get('type') != 'fixed':
            continue
        ob = bpy.data.objects.get(P.obj_name(al['item']))
        m = str(ob.get('motion', '')) if ob is not None else ''
        if not m.startswith('ephem:') or m in refs:
            continue
        ax = animate.motion_props(ob)['axis']
        if abs(ax[0]) > 1e-9 or abs(ax[1]) > 1e-9:
            warn.append('%s : liaison fixe avec %s d\'axe non ±z, ignorée' % (part['id'], al['item']))
            continue
        sgn = 1.0 if ax[2] > 0 else -1.0
        th0 = rest_pose(part, api, j0)[2]
        b = animate.expected_angle_props(animate.motion_props(ob), j0) - sgn * th0
        refs[m] = (part, ob, sgn, b, 'fixed')
    for f in followers:
        ob = bpy.data.objects.get(P.obj_name(f['id']))
        lead = kindex.get(f['leader'])
        if ob is None or lead is None:
            continue
        m = str(ob.get('law_motion', ''))
        if m.startswith('ephem:') and m not in refs:
            refs[m] = (lead, ob, float(f['ratio']), float(f['offset']), 'menée')
    out = {}
    jj = j0 + np.arange(days, dtype=float)
    outputs = getattr(api.motion, 'outputs', None)
    scene_names = {P.obj_name(i) for i in (sindex or {})}
    for m, (part, ref, a, b, how) in sorted(refs.items(), key=lambda kv: kv[0]):
        key = m[6:]
        pi_ = animate.motion_props(ref)
        si, phi = pi_['scale'], pi_['phase']
        tw = str(part['tower'])
        states = [api.state_from_jours(tw, float(j)) for j in jj]
        th = np.unwrap([api.pose(part, st)[2] for st in states])
        v_mech = (a * th + b - phi) / si                    # valeur portée par la chaîne mécanique
        v_e = np.unwrap(np.asarray(eph.values(key, jj), float))
        okey = 'geo' if key.startswith('lambda_geo_') else 'sun' if key == 'lambda_sun' else (
            'helio' if key.startswith('helio_') else None)
        u = None
        if outputs is not None and okey is not None:
            try:
                u = np.unwrap([outputs(tw, st)[okey] for st in states])   # longitude de la machine (rad)
            except Exception as e:  # noqa: BLE001
                warn.append('%s : sortie %s de la tour %s illisible (%r)' % (key, okey, tw, e))
        # calage d'un objet libre de l'être (liaison « fixed » : toute la chaîne ; chaîne menée : seuls les objets
        # hors scene.json, aiguilles et bras de l'orrery, serrés sur leur arbre) : sur la sortie de la machine au
        # 2026-01-01 (sinon sur l'éphéméride)
        cal = float((u if u is not None else v_e)[0] - v_mech[0])
        th0 = rest_pose(part, api, j0)[2]
        objs, freed = [], []
        for ob in bpy.data.objects:
            if str(ob.get('motion', '')) != m or ob.get('kepler'):
                continue
            po = animate.motion_props(ob)
            k = po['scale'] / si
            free = how == 'fixed' or ob.name not in scene_names
            c = cal if free else 0.0
            _make_follower(ob, part['id'], k * a, k * (b - phi) + po['scale'] * c + po['phase'], th0)
            ob['law_motion'] = m
            (freed if free and how != 'fixed' else objs).append(ob.name)
        v_show = v_mech + cal
        dev = np.degrees((v_show - v_e + np.pi) % (2 * np.pi) - np.pi)
        row = {'leader': part['id'], 'reference': ref.name, 'via': how, 'objects': sorted(objs),
               'max_abs_dev_deg_2026': round(float(np.abs(dev).max()), 5),
               'drift_deg_2026': round(float(dev.max() - dev.min()), 5)}
        if freed:
            row['calibrated_objects'] = sorted(freed)
        if how != 'fixed':
            row['mech_offset_deg'] = round(float(np.degrees(-cal)), 4)
        if u is not None:
            du = np.degrees((v_mech + cal - u + np.pi) % (2 * np.pi) - np.pi)
            row['vs_machine_output_max_deg'] = round(float(np.abs(du).max()), 6)
        out[key] = row
    return out


def link_output_chains(spec, motion_api, krep, sindex=None, j0=None):
    """Après les faces (aiguilles, orrery) : chaînes des sorties menées par les tours (law_followers) ; complète
    le rapport de build_kepler (clés « law_followers », « warnings »)."""
    if j0 is None:
        import animate
        j0 = animate.jours_from_date(*START)
    krep['law_followers'] = law_followers(spec, kepler_parts(spec), motion_api, j0, krep['followers'],
                                          krep['warnings'], sindex)
    return krep['law_followers']


def build_kepler(spec, colls, mats, motion_api, scene_index=None, j0=None):
    """Objets des pièces Kepler (collections V2_Kepler/V2_Kepler_<tour>) et roues menées. Renvoie (objets, rapport)."""
    if j0 is None:
        import animate
        j0 = animate.jours_from_date(*START)
    top = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(top)
    colls[COLL] = top
    kp = kepler_parts(spec)
    kindex = {p['id']: p for p in kp}
    objs, fails, towers, roots = [], [], {}, {}
    for part in kp:
        t = str(part['tower'])
        if t not in roots:
            c = bpy.data.collections.new('%s_%s' % (COLL, t))
            top.children.link(c)
            colls[c.name] = c
            roots[t] = (_root(t, tower_origin(spec, t, scene_index), c), c)
        try:
            objs.append(build_one(part, roots[t][1], mats, motion_api, j0, kindex, scene_index, roots[t][0]))
            towers[t] = towers.get(t, 0) + 1
        except Exception as e:  # noqa: BLE001
            fails.append((str(part.get('id')), repr(e)))
    followers, warns = setup_followers(kp, kindex, motion_api, j0, scene_index)
    kinds = {}
    for o in objs:
        kinds[o['kind']] = kinds.get(o['kind'], 0) + 1
    return objs, {'parts': len(objs), 'towers': towers, 'kinds': kinds, 'failures': fails,
                  'unions': sum(1 for o in objs if o.get('union')), 'followers': followers,
                  'warnings': warns}
