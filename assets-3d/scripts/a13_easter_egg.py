"""A13 : easter egg QA, cinq bugs cachés dans la pièce (règle 33).

Cinq insectes de la même forme (une coccinelle générique inventée), objets à la racine de
OBJETS/`A13_EASTER_EGG`, chacun d'un seul maillage de 2 primitives (`accent`, `ecran`) :
- `bug_tapis` (1) sur le tapis, `bug_pilier` (2) sur le pilier, `bug_bibliotheque` (3) sur le
  flanc avant de la bibliothèque : visibles en vue isométrique ;
- `bug_ecran` (4) sur le mur gauche, entre l'écran et l'étagère flottante, et `bug_vinyles` (5)
  dans la niche de droite du meuble à vinyles : visibles seulement depuis une section.

Extras : `pf_asset = "A13"`, `pf_bug` (entier), `pf_anim = "insecte"`, `pf_course`. Ni
`pf_section`, ni `pf_vue`, ni point de caméra. Le mouvement est fait par le site : aucune
animation, aucune armature, aucune clé de forme. L'insecte est bâti dans son repère local
(X vers l'avant, Z vers l'extérieur du support, support en z = 0) ; la rotation de l'objet porte
l'orientation du support, son échelle reste à 1.

La place de chaque support est relue dans a01.glb à a12.glb (lancer de rayons) : un écart de
plus de 0,5 mm au tableau arrête le script. Le compte de la règle 32 est relu dans a01.glb à
a13.glb après l'export. L'aperçu montre aussi A01 à A12, importés dans APERCU_CONTEXTE.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, sin
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from apercu import apercu, importer_contexte
from export import exporter_glb
from lire_glb import lire_binaire, lire_json, matrice_locale
from outils import (assembler, collection, collection_propre, doublons, extras, lisser,
                    nouveau, ouvrir_blend, primitives, r6, triangles_objet, uv_bake,
                    verifier_budget)

ETAPE = "A13"
BUDGET = 2000                                   # règle 8 (table des budgets), cinq bugs
PRIMITIVES_PAR_BUG = 2                          # `accent` et `ecran`
PRIMITIVES_MAX = 10
APPELS_MAX = 100                                # pièce entière (règles 18 et 32)
ATTENDU_32 = (130, 77, 13)                      # exportées, cliquables ou animées, décor fixe
EMISSION = {"ecran": 0.0}                       # `ecran` éteint, comme A12
CLES = ["accent", "ecran"]
ACCENT, ECRAN = range(2)
TOLERANCE_SUPPORT = 0.0005                      # écart permis entre le tableau et le .glb
EPS = 1e-6

# --- L'insecte, à l'échelle 1, en mètres (X avant, Y gauche, Z sortant ; support en z = 0) ---
CORPS_CENTRE = (-0.002, 0.0, 0.004)             # demi-ellipsoïde fermé dessous, `accent`
CORPS_RAYONS = (0.0175, 0.0145, 0.0135)
CORPS_COTES, CORPS_ANNEAUX = 16, 4
TETE_CENTRE = (0.0145, 0.0, 0.004)              # demi-ellipsoïde fermé dessous, `ecran`
TETE_RAYONS = (0.0075, 0.0085, 0.0085)
TETE_COTES, TETE_ANNEAUX = 10, 3
# Le fond de la tête serait dans le plan du fond du corps (z = 0,004), triangles confondus : il est
# fermé par un éventail dont le centre est relevé de TETE_FOND_CREUX, dans le corps.
TETE_FOND_CREUX = 0.0004
LISSAGE = 60.0                                  # arêtes vives au-delà (fond du corps et de la tête)
AGRANDI = 1.03                                  # ellipsoïde du corps agrandi : ligne et taches
LIGNE_LARGEUR = 0.0014                          # ligne du dos, `ecran`
LIGNE_X = (-0.0165, 0.012)
LIGNE_SEGMENTS = 7
TACHES = (((0.006, 0.0065), 0.0026),            # ((x ; |y|), rayon), symétriques en y, `ecran`
          ((-0.003, 0.0082), 0.0028),
          ((-0.0115, 0.0052), 0.0024))
TACHE_COTES = 8
PATTE_RAYON, PATTE_COTES = 0.0009, 3            # `ecran`, deux segments
PATTE_Y = (0.011, 0.0165, 0.021)                # |y| de la hanche, du genou, du pied
PATTE_Z = (0.0055, 0.0075, 0.0009)              # z de la hanche, du genou, du pied
PATTES_X = ((0.008, 0.012, 0.015),              # (xa, xb, xc) : avant, milieu, arrière
            (-0.002, -0.002, -0.002),
            (-0.011, -0.015, -0.018))
ANTENNE_RAYON, ANTENNE_COTES = 0.0007, 3        # `ecran`
ANTENNE = ((0.019, 0.003, 0.009), (0.0265, 0.0075, 0.0135))

# --- Les cinq bugs ----------------------------------------------------------------------------
# (nom, pf_bug, origine, avant = X local, sortant = Z local, pf_course, échelle, support attendu)
BUGS = (
    ("bug_tapis", 1, (1.62, 1.12, 0.008), (0, 1, 0), (0, 0, 1), 0.30, 1.6, "deco_tapis"),
    ("bug_pilier", 2, (0.408, 3.40, 1.52), (0, 0, 1), (1, 0, 0), 0.25, 1.6, "mur_pilier"),
    ("bug_bibliotheque", 3, (0.15, 0.75, 1.42), (0, 0, 1), (0, -1, 0), 0.30, 1.6,
     "mob_bibliotheque"),
    ("bug_ecran", 4, (0.0, 1.95, 1.302), (0, 1, 0), (1, 0, 0), 0.22, 1.0, "mur_gauche"),
    ("bug_vinyles", 5, (2.226, 3.30, 0.135), (0, 0, 1), (-1, 0, 0), 0.17, 1.0,
     "mob_meuble_vinyles"),
)
PAS_SUPPORT = 0.01                              # pas du contrôle du support le long du trajet
RECUL_RAYON = 0.01                              # départ des rayons au-dessus du support

PIECE = ((0.0, 3.60), (0.0, 3.60), (0.0, 2.60))
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 13)]
TOUS_GLB = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 14)]


# --- Lecture des .glb d'A01 à A12, sans Blender (reprise d'A12, avec les noms) ------------------

def _accesseur(gl, binaire, i):
    a = gl["accessors"][i]
    vue = gl["bufferViews"][a["bufferView"]]
    debut = vue.get("byteOffset", 0) + a.get("byteOffset", 0)
    types = {5123: np.uint16, 5125: np.uint32, 5126: np.float32, 5121: np.uint8}
    largeur = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    t = np.frombuffer(binaire, types[a["componentType"]], a["count"] * largeur, debut)
    return t.reshape(-1, largeur) if largeur > 1 else t


def triangles_glb(chemin):
    """Triangles de tous les maillages d'un .glb, dans le repère de la pièce (Z haut), et le
    nom du nœud de chaque triangle."""
    gl, binaire = lire_json(chemin), lire_binaire(chemin)
    parents = {c: i for i, n in enumerate(gl["nodes"]) for c in n.get("children", [])}

    def monde(i):
        m = np.array(matrice_locale(gl["nodes"][i]))
        return monde(parents[i]) @ m if i in parents else m

    vers_blender = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    tris, noms = [], []
    for i, n in enumerate(gl["nodes"]):
        if "mesh" not in n:
            continue
        m = monde(i)
        for p in gl["meshes"][n["mesh"]]["primitives"]:
            v = _accesseur(gl, binaire, p["attributes"]["POSITION"]).astype(float)
            v = (v @ m[:3, :3].T + m[:3, 3]) @ vers_blender.T
            t = v[_accesseur(gl, binaire, p["indices"]).reshape(-1, 3)]
            tris.append(t)
            noms += [n["name"]] * len(t)
    return np.concatenate(tris), noms


# --- Géométrie de l'insecte -----------------------------------------------------------------

def _sommet(bm, p, e):
    return bm.verts.new(tuple(r6(c * e) for c in p))


def demi_ellipsoide(bm, centre, rayons, cotes, anneaux, idx, e, creux=0.0):
    """Demi-ellipsoïde au-dessus de z = centre.z, fermé dessous par un disque plat, ou, avec
    `creux`, par un éventail dont le centre est relevé de `creux`.

    `anneaux` cercles de latitude (le premier à l'équateur), puis le pôle. Faces lissées,
    arête du fond vive (`lisser`)."""
    cx, cy, cz = centre
    rx, ry, rz = rayons
    cercles = []
    for k in range(anneaux):
        phi = 0.5 * pi * k / anneaux
        cercles.append([_sommet(bm, (cx + rx * cos(phi) * cos(2 * pi * j / cotes),
                                     cy + ry * cos(phi) * sin(2 * pi * j / cotes),
                                     cz + rz * sin(phi)), e) for j in range(cotes)])
    pole = _sommet(bm, (cx, cy, cz + rz), e)
    faces = []
    for bas, haut in zip(cercles, cercles[1:]):
        for j in range(cotes):
            m = (j + 1) % cotes
            faces.append(bm.faces.new((bas[j], bas[m], haut[m], haut[j])))
    dernier = cercles[-1]
    for j in range(cotes):
        faces.append(bm.faces.new((dernier[j], dernier[(j + 1) % cotes], pole)))
    if creux:                                               # fond en éventail, vers le bas
        fond = _sommet(bm, (cx, cy, cz + creux), e)
        bas = cercles[0]
        faces += [bm.faces.new((fond, bas[(j + 1) % cotes], bas[j])) for j in range(cotes)]
    else:
        faces.append(bm.faces.new(cercles[0][::-1]))       # fond, normale vers le bas
    for f in faces:
        f.material_index = idx
    return faces


def z_agrandi(x, y):
    """Hauteur de l'ellipsoïde du corps agrandi de AGRANDI au-dessus du point (x, y)."""
    cx, cy, cz = CORPS_CENTRE
    rx, ry, rz = (r * AGRANDI for r in CORPS_RAYONS)
    q = 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
    if q <= 0:
        raise RuntimeError(f"ERREUR : point ({x}, {y}) hors du dos de l'insecte")
    return cz + rz * q ** 0.5


def ligne_dos(bm, e):
    """Bande de LIGNE_LARGEUR posée sur l'ellipsoïde agrandi, en LIGNE_SEGMENTS segments."""
    x0, x1 = LIGNE_X
    w = LIGNE_LARGEUR / 2
    xs = [x0 + (x1 - x0) * i / LIGNE_SEGMENTS for i in range(LIGNE_SEGMENTS + 1)]
    droite = [_sommet(bm, (x, -w, z_agrandi(x, -w)), e) for x in xs]
    gauche = [_sommet(bm, (x, w, z_agrandi(x, w)), e) for x in xs]
    faces = []
    for i in range(LIGNE_SEGMENTS):
        faces.append(bm.faces.new((droite[i], droite[i + 1], gauche[i + 1], gauche[i])))
    return faces


def tache(bm, centre, rayon, e):
    """Tache à TACHE_COTES côtés, en éventail autour de son centre, posée sur l'ellipsoïde
    agrandi (projection verticale)."""
    sx, sy = centre
    c = _sommet(bm, (sx, sy, z_agrandi(sx, sy)), e)
    bord = []
    for j in range(TACHE_COTES):
        a = 2 * pi * j / TACHE_COTES
        x, y = sx + rayon * cos(a), sy + rayon * sin(a)
        bord.append(_sommet(bm, (x, y, z_agrandi(x, y)), e))
    return [bm.faces.new((c, bord[j], bord[(j + 1) % TACHE_COTES]))
            for j in range(TACHE_COTES)]


def tube(bm, points, rayon, cotes, e):
    """Tube fermé à `cotes` côtés le long d'une ligne brisée ; anneaux perpendiculaires à la
    direction (moyenne au coude), repère transporté d'un anneau au suivant, sans torsion."""
    pts = [Vector(p) for p in points]
    dirs = [(b - a).normalized() for a, b in zip(pts, pts[1:])]
    tangentes = [dirs[0]] + [(a + b).normalized() for a, b in zip(dirs, dirs[1:])] + [dirs[-1]]
    u = dirs[0].cross(Vector((0.0, 0.0, 1.0))).normalized()
    anneaux = []
    for p, t in zip(pts, tangentes):
        u = (u - u.dot(t) * t).normalized()
        v = t.cross(u)
        anneaux.append([_sommet(bm, p + rayon * (cos(2 * pi * k / cotes) * u +
                                                 sin(2 * pi * k / cotes) * v), e)
                        for k in range(cotes)])
    faces = []
    for a, b in zip(anneaux, anneaux[1:]):
        for k in range(cotes):
            m = (k + 1) % cotes
            faces.append(bm.faces.new((a[k], a[m], b[m], b[k])))
    faces.append(bm.faces.new(anneaux[0][::-1]))
    faces.append(bm.faces.new(anneaux[-1]))
    return faces


def insecte(echelle):
    """Maillage de l'insecte (bmesh), dans son repère local, sommets multipliés par
    `echelle`. Index de matériau : 0 `accent` (corps), 1 `ecran` (le reste)."""
    e = echelle
    pieces = []

    bm = nouveau()
    demi_ellipsoide(bm, CORPS_CENTRE, CORPS_RAYONS, CORPS_COTES, CORPS_ANNEAUX, ACCENT, e)
    lisser(bm, LISSAGE)
    pieces.append(bm)

    bm = nouveau()
    demi_ellipsoide(bm, TETE_CENTRE, TETE_RAYONS, TETE_COTES, TETE_ANNEAUX, ECRAN, e,
                    TETE_FOND_CREUX)
    lisser(bm, LISSAGE)
    pieces.append(bm)

    nettes = nouveau()                          # ligne, taches, pattes et antennes : nettes
    faces = ligne_dos(nettes, e)
    for (x, y), r in TACHES:
        for s in (1, -1):
            faces += tache(nettes, (x, s * y), r, e)
    for xs in PATTES_X:
        for s in (1, -1):
            pts = [(x, s * y, z) for x, y, z in zip(xs, PATTE_Y, PATTE_Z)]
            faces += tube(nettes, pts, PATTE_RAYON, PATTE_COTES, e)
    for s in (1, -1):
        pts = [(x, s * y, z) for x, y, z in ANTENNE]
        faces += tube(nettes, pts, ANTENNE_RAYON, ANTENNE_COTES, e)
    for f in faces:
        f.material_index = ECRAN
        f.smooth = False
    pieces.append(nettes)
    return pieces


def triangles_pieces(pieces):
    return sum(len(f.verts) - 2 for bm in pieces for f in bm.faces)


# --- Les bugs ---------------------------------------------------------------------------------

def rotation(avant, sortant):
    """Matrice de rotation dont les colonnes sont X (avant), Y = Z × X et Z (sortant)."""
    x, z = Vector(avant), Vector(sortant)
    if abs(x.dot(z)) > EPS or abs(x.length - 1) > EPS or abs(z.length - 1) > EPS:
        raise RuntimeError(f"ERREUR : axes {avant} et {sortant} non orthonormés")
    y = z.cross(x)
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def creer_bug(col, nom, numero, origine, avant, sortant, course, echelle):
    pieces = insecte(echelle)
    n = triangles_pieces(pieces)
    mini_z = min(v.co.z for bm in pieces for v in bm.verts)
    if mini_z < -EPS:
        raise RuntimeError(f"ERREUR : {nom} descend sous z = 0 ({mini_z})")
    obj = assembler(nom, pieces, Vector(origine), CLES, col, EMISSION)
    obj.rotation_euler = rotation(avant, sortant).to_euler("XYZ")
    extras(obj, pf_asset=ETAPE, pf_bug=numero, pf_anim="insecte", pf_course=course)
    print(f"{nom} : pf_bug {numero}, origine {origine}, avant {avant}, sortant {sortant}, "
          f"course {course} m, échelle {echelle}, {n} triangles, plus bas z local {mini_z:.6f}")
    return obj


# --- Contrôles ---------------------------------------------------------------------------------

def verifier_supports(tris, noms):
    """Le long de chaque trajet, tous les PAS_SUPPORT, des rayons partent de RECUL_RAYON
    au-dessus de l'empreinte de l'insecte vers le support (-Z local). La surface la plus proche
    doit être à TOLERANCE_SUPPORT au plus du plan du tableau, et appartenir au support attendu."""
    sommets = [Vector(p) for p in tris.reshape(-1, 3)]
    bvh = BVHTree.FromPolygons(sommets, [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(tris))])
    for nom, _, origine, avant, sortant, course, e, attendu in BUGS:
        m = rotation(avant, sortant)
        o, x, y, z = Vector(origine), m.col[0], m.col[1], m.col[2]
        empreinte = [(dx * e, dy * e) for dx in (-0.015, 0.0, 0.015) for dy in (-0.015, 0.0, 0.015)]
        pas = int(round(course / PAS_SUPPORT))
        ecarts, supports = [], set()
        for k in range(pas + 1):
            s = course * k / pas
            proches = []
            for dx, dy in empreinte:
                p = o + x * (s + dx) + y * dy + z * RECUL_RAYON
                lieu, _, index, d = bvh.ray_cast(p, -z, 1.0)
                if lieu is not None:
                    proches.append((d - RECUL_RAYON, noms[index]))
            d, support = min(proches)
            ecarts.append(d)
            supports.add(support)
        pire = max(abs(d) for d in ecarts)
        print(f"Support de {nom} : {', '.join(sorted(supports))} ; écart au plan du tableau, sur "
              f"{pas + 1} pas de {PAS_SUPPORT} m : de {min(ecarts) * 1000 + 0.0:.3f} à "
              f"{max(ecarts) * 1000 + 0.0:.3f} mm")
        if pire > TOLERANCE_SUPPORT or supports != {attendu}:
            raise RuntimeError(f"ERREUR : le support de {nom} n'est pas là où le dit le tableau "
                               f"({pire * 1000:.3f} mm, {sorted(supports)})")


def verifier_placement(objets):
    """Aucun sommet hors de la pièce ; échelle 1 ; axes conformes au tableau."""
    bpy.context.view_layer.update()
    attendus = {b[0]: b for b in BUGS}
    for obj in objets:
        _, _, origine, avant, sortant, _, _, _ = attendus[obj.name]
        mw = obj.matrix_world
        pts = [mw @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        # + 0.0 : pas de « -0 » à l'affichage
        ax = Vector(round(c, 6) + 0.0 for c in mw.to_3x3().col[0])
        az = Vector(round(c, 6) + 0.0 for c in mw.to_3x3().col[2])
        print(f"Placement : {obj.name:<17} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} ; origine "
              f"({mw.translation.x:.4f}, {mw.translation.y:.4f}, {mw.translation.z:.4f}) ; "
              f"X local ({ax.x:.0f}, {ax.y:.0f}, {ax.z:.0f}), Z local ({az.x:.0f}, {az.y:.0f}, "
              f"{az.z:.0f})")
        if any(lo < a - EPS or hi > b + EPS for (a, b), lo, hi in zip(PIECE, mini, maxi)):
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")
        if (mw.translation - Vector(origine)).length > EPS or \
                (ax - Vector(avant)).length > EPS or (az - Vector(sortant)).length > EPS:
            raise RuntimeError(f"ERREUR : {obj.name} mal placé ou mal orienté")
        if any(abs(s - 1.0) > EPS for s in obj.scale):
            raise RuntimeError(f"ERREUR : {obj.name} a une échelle")


def compte_regle_32():
    """Primitives exportées, primitives des objets cliquables ou animés, matériaux du décor
    fixe, lus dans a01.glb à a13.glb (règle 32 ; reprise d'A12)."""
    total, anim, mats = 0, 0, set()
    lignes = []
    for chemin in TOUS_GLB:
        gl = lire_json(chemin)
        parents = {c: i for i, n in enumerate(gl["nodes"]) for c in n.get("children", [])}

        def marque(i):
            ex = gl["nodes"][i].get("extras", {})
            if "pf_section" in ex or "pf_anim" in ex:
                return True
            return i in parents and marque(parents[i])

        t, a, m = 0, 0, set()
        for i, n in enumerate(gl["nodes"]):
            if "mesh" not in n:
                continue
            prims = gl["meshes"][n["mesh"]]["primitives"]
            t += len(prims)
            if marque(i):
                a += len(prims)
            else:
                m |= {gl["materials"][p["material"]]["name"] for p in prims}
        total, anim, mats = total + t, anim + a, mats | m
        lignes.append(f"  {chemin.name} : {t} primitives, dont {a} cliquables ou animées ; "
                      f"décor fixe : {', '.join(sorted(m)) or '-'}")
    print("Règle 32 (lue dans a01.glb à a13.glb) :")
    print("\n".join(lignes))
    appels = anim + len(mats)
    print(f"  primitives exportées {total} (attendu {ATTENDU_32[0]}), cliquables ou animées "
          f"{anim} (attendu {ATTENDU_32[1]}), matériaux du décor fixe {len(mats)} (attendu "
          f"{ATTENDU_32[2]}) : {', '.join(sorted(mats))}")
    print(f"Appels de dessin après regroupement : {anim} + {len(mats)} = {appels} / {APPELS_MAX}")
    if appels >= APPELS_MAX:
        raise RuntimeError(f"ERREUR : {appels} appels de dessin (règle 32)")
    return total, anim, len(mats), appels


def main():
    blend = ASSETS / "blend" / "a13_easter_egg.blend"
    ouvrir_blend(blend)

    tris, noms = [], []
    for g in CONTEXTE:
        t, n = triangles_glb(g)
        tris.append(t)
        noms += n
    tris = np.concatenate(tris)
    print(f"Contexte des supports : {len(tris)} triangles lus dans a01.glb à a12.glb")
    verifier_supports(tris, noms)

    objets_col = collection("OBJETS")
    col = collection_propre("A13_EASTER_EGG", objets_col)
    for nom, numero, origine, avant, sortant, course, e, _ in BUGS:
        creer_bug(col, nom, numero, origine, avant, sortant, course, e)

    objets = sorted(col.all_objects, key=lambda o: o.name)
    for obj in objets:
        uv_bake(obj)
    verifier_placement(objets)

    verifier_budget(col, BUDGET, nom=ETAPE)
    total_prim = 0
    for nom, *_ in BUGS:
        obj = col.all_objects[nom]
        p = primitives(obj)
        total_prim += p
        print(f"  {nom:<17} {triangles_objet(obj):>4} triangles, {p} primitive(s)")
        if p > PRIMITIVES_PAR_BUG:
            raise RuntimeError(f"ERREUR : {nom} a {p} primitives (> {PRIMITIVES_PAR_BUG})")
    print(f"Primitives (appels de dessin) A13 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")

    if "--sans-contexte" not in sys.argv:
        contexte = importer_contexte(CONTEXTE)
        for obj in sorted(contexte.all_objects, key=lambda o: o.name):
            if obj.parent or obj.children:
                parent = obj.parent.name if obj.parent else "-"
                p = obj.matrix_world.translation
                print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                      f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
        apercu(ASSETS / "apercus" / "a13.png", [col, contexte])
        n_ctx = f" et {len(contexte.all_objects)} dans {contexte.name}"
    else:
        n_ctx = " (sans contexte)"

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans A13_EASTER_EGG"
          f"{n_ctx})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a13.glb", [objets_col])
    compte_regle_32()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
