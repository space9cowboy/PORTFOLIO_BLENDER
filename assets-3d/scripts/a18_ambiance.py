"""A18 et A18b : ambiance de la pièce, la nuit surtout (règles 41 et 43).

Décor fixe, sans `pf_section` ni `pf_anim` :
- `deco_enseigne` : caisson « ON AIR » au mur droit, au-dessus de la platine ;
- `deco_lisere_vinyles` : un trait lumineux sous le dessus de chaque niche du meuble à vinyles ;
- `deco_guirlande` : vingt ampoules contre le mur gauche, derrière les livres de l'étagère ;
- `deco_cube` : un Rubik's Cube mélangé sur le bureau, dont les cases lisent leur couleur dans
  textures/affiches.png (règle 39) ;
- `deco_horloge_murale` : horloge murale jaune des années 70, sans marque.
Trois objets animés, à la racine : `deco_horloge_murale_heures`, `deco_horloge_murale_minutes` et
`deco_horloge_murale_secondes` (`pf_anim = "aiguille"`, règle 43), au repos sur 1 h 25.

Lettres et chiffres sont des traits tracés par le code, sans police. Les émissions et les
lumières sont réglées dans a14_eclairage.py. Le script vérifie que rien ne traverse la pièce.
L'aperçu montre aussi A01 à A13, A15 et A16. Commandes de lancement : voir assets-3d/README.md.
"""

import random
import sys
from math import atan2, cos, pi, radians, sin
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from affiches import CUBE, dessiner_affiches, point_cube
from apercu import apercu, importer_contexte
from export import exporter_glb
from materiaux import AFFICHES, texturer
from outils import (assembler, collection, collection_propre, doublons, extras, lisser,
                    nouveau, ordonner, ouvrir_blend, pave, piece, primitives, r6, ruban, tour,
                    triangles_objet, union, uv_bake, verifier_budget)
from pochettes import carte_d_image

ETAPE = "A18"
BUDGET = 10000                                  # règle 8 (table des budgets)
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in (*range(1, 14), 15, 16)]
EMISSION = {"led": 0.1}                         # comme A04, A05, A08 et A09 (matériau partagé)
AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
ZERO = Vector((0, 0, 0))

# --- Enseigne (mur droit, face intérieure en y = 3,60) -------------------------------------
CAISSON = ((0.89, 1.39), (3.50, 3.60), (0.61, 0.88))
CADRE = 0.013                                   # largeur du cadre, autour de la face claire
RETRAIT_FACE = 0.006                            # de la face, derrière l'avant du cadre
BISEAU_CAISSON = 0.004
MOT_H, MOT_TRAIT = 0.107, 0.20                  # hauteur ; largeur d'un trait, en part d'elle
MOT_RELIEF = 0.006                              # devant la face claire
MOT_ENTRE, MOT_ESPACE = 0.13, 0.40              # entre deux lettres, entre les deux mots

# --- Liserés des niches (meuble d'A10, après son décalage) ----------------------------------
MONTANT = 0.024
MONTANTS = (0.650, 1.044, 1.438, 1.832, 2.226)  # bords gauches des 5 montants
LISERE_Y = (3.2255, 3.2375)                     # juste derrière le biseau du dessus
LISERE_Z = (0.417, 0.435)                       # le dessus commence en z = 0,435
POCHETTES_HAUT = 0.400                          # haut des pochettes : elles passent dessous

# --- Guirlande (mur gauche, face intérieure en x = 0) ---------------------------------------
GUIRLANDE_Y = (1.735, 2.865)
GUIRLANDE_X = 0.0125                            # axe : entre le mur et le dos des livres (0,025)
FESTONS, AMPOULES = 5, 4                        # ampoules par feston
FIL_HAUT, FIL_BAS = 1.656, 1.5435
FIL_R, FIL_PAS = 0.0014, 8                      # segments par feston
AMPOULE = ((0.0, -0.0225), (0.0085, -0.0140), (0.0065, -0.0035), (0.0, 0.001))
AMPOULE_ANGLES = (-95.0, -32.0, 32.0, 95.0)     # degrés, 0 vers la pièce
CLOU = 0.004                                    # demi-côté

# --- Rubik's Cube (bureau, dessus en z = 0,75) -----------------------------------------------
CUBE_CENTRE, CUBE_ARETE = Vector((0.33, 3.00, 0.75)), 0.07
CUBE_TOURNE = 20.0                              # degrés
CUBE_CASE, CUBE_PAS = 0.0190, 0.0222
CUBE_RELIEF = 0.0005
CUBE_GRAINE = 18

# --- Horloge (mur gauche) ----------------------------------------------------------------------
HORLOGE = Vector((0.0, 0.89, 2.17))             # contre le mur, sur l'axe
HORLOGE_COTE, HORLOGE_COIN = 0.32, 0.088        # côté, rayon des coins
COIN_PAS = 5                                    # segments par coin
CADRAN_X = 0.070                                # fond du cadran en creux
# Contours successifs, du mur au cadran : (retrait depuis le bord, x).
PROFIL = ((0.0, 0.0), (0.0, 0.074), (0.005, 0.084), (0.015, 0.090), (0.027, 0.090),
          (0.034, 0.090), (0.044, 0.090), (0.048, CADRAN_X))
FILET = 4                                       # le segment noir du profil
CHIFFRE_H, CHIFFRE_TRAIT, CHIFFRE_RELIEF = 0.027, 0.17, 0.0025
CHIFFRE_ENTRE = 0.10
CHIFFRES_R, CHIFFRES_FORME = 0.0885, 3.0        # sur un carré arrondi (superellipse)

# Aiguilles : (nom, clé, demi-largeur au pied, au bout, longueur, queue, x du dos, épaisseur).
AIGUILLES = (
    ("heures", "ecran", 0.0060, 0.0045, 0.050, 0.012, 0.0750, 0.0022),
    ("minutes", "ecran", 0.0046, 0.0032, 0.077, 0.014, 0.0790, 0.0022),
    ("secondes", "accent", 0.0018, 0.0012, 0.084, 0.026, 0.0830, 0.0016),
)
MOYEU = (0.0095, 0.0890, 12)                    # rayon, x du dessus, côtés
REPOS = (1, 25, 0)                              # heure au repos

# --- Traits des lettres et des chiffres ---------------------------------------------------------
PENTE = 0.6                                     # avancée des flancs, en part du relief
# Un signe : sa largeur et ses polygones, pour une hauteur de 1 ; u à droite, v en haut.


def arc(u, v, ru, rv, debut, fin, pas):
    """Points d'un arc, angles en degrés (0 à droite, 90 en haut)."""
    angles = [radians(debut + (fin - debut) * k / pas) for k in range(pas + 1)]
    return [(u + ru * cos(a), v + rv * sin(a)) for a in angles]


def signe(s, e):
    """(largeur, polygones) d'un signe dont les traits ont la largeur `e`."""
    h = e / 2
    boucle = lambda *a: ruban(arc(*a)[:-1], e, True)  # noqa: E731
    trait = lambda *points: ruban(points, e, False)  # noqa: E731
    haut, w = 1 - h, 0.58
    if s == "O":
        return 0.72, boucle(0.36, 0.5, 0.36 - h, 0.5 - h, 0, 360, 14)
    if s == "N":
        return 0.68, (trait((h, 0), (h, 1)) + trait((0.68 - h, 0), (0.68 - h, 1))
                      + [[(0, 1), (0.68 - e, 0), (0.68, 0), (e, 1)]])
    if s == "A":
        return 0.78, [[(0, 0), (e, 0), (0.49, 1), (0.29, 1)],
                      [(0.78 - e, 0), (0.78, 0), (0.49, 1), (0.29, 1)],
                      [(0.12, 0.19), (0.66, 0.19), (0.62, 0.36), (0.16, 0.36)]]
    if s == "I":
        return e, trait((h, 0), (h, 1))
    if s == "R":
        ventre = [(h, haut), *arc(0.36, 0.70, 0.30 - h, 0.30 - h, 90, -90, 6), (h, 0.40 + h)]
        return 0.68, (trait((h, 0), (h, 1)) + trait(*ventre)
                      + [[(0.22, 0.44), (0.44, 0.44), (0.70, 0), (0.46, 0)]])
    if s == "0":
        return w, boucle(w / 2, 0.5, w / 2 - h, 0.5 - h, 0, 360, 10)
    if s == "1":
        return 0.34, trait((0.34 - h, 0), (0.34 - h, 1)) + trait((0.02, 0.72), (0.30, 0.90))
    if s == "2":
        return w, (trait(*arc(0.29, 0.70, 0.29 - h, 0.30 - h, 170, -35, 5), (0.12, h))
                   + trait((0.02, h), (w, h)))
    if s == "3":
        return w, (trait(*arc(0.27, 0.73, 0.27 - h, 0.27 - h, 155, -90, 5))
                   + trait(*arc(0.28, 0.29, 0.30 - h, 0.29 - h, 90, -155, 5)))
    if s == "4":
        return 0.62, (trait((0.44, 0), (0.44, 1)) + trait((0.40, 0.92), (0.08, 0.31))
                      + trait((0, 0.29), (0.62, 0.29)))
    if s == "5":
        return w, (trait((0.08, haut), (0.54, haut)) + trait((0.17, 1), (0.13, 0.46))
                   + trait(*arc(0.27, 0.33, 0.31 - h, 0.33 - h, 125, -150, 6)))
    if s in "69":
        polys = (boucle(0.29, 0.31, 0.29 - h, 0.31 - h, 0, 360, 8)
                 + trait((0.45, 0.93), (0.25, 0.74), (0.13, 0.52), (h, 0.31)))
        return w, polys if s == "6" else [[(w - u, 1 - v) for u, v in p] for p in polys]
    if s == "7":
        return w, trait((0, haut), (w, haut)) + trait((0.50, 0.94), (0.19, 0))
    if s == "8":
        return w, (boucle(0.29, 0.73, 0.27 - h, 0.27 - h, 0, 360, 8)
                   + boucle(0.29, 0.285, 0.29 - h, 0.285 - h, 0, 360, 8))
    raise ValueError(f"signe « {s} » inconnu")


def ligne(texte, e, entre, espace=0.0):
    """Polygones d'un texte d'une ligne, centré sur l'origine, pour une hauteur de 1."""
    u, polys = 0.0, []
    for s in texte:
        if s == " ":
            u += espace - entre
            continue
        largeur, traits = signe(s, e)
        polys += [[(u + a, b - 0.5) for a, b in p] for p in traits]
        u += largeur + entre
    milieu = (u - entre) / 2
    return [[(a - milieu, b) for a, b in p] for p in polys], u - entre


def relief(polygones, hauteur, place, idx):
    """Dessin en relief : un dessus et ses flancs, inclinés de PENTE × la hauteur ; le dessous,
    plaqué, n'existe pas. Inclinés, les flancs restent dans le même îlot de carte que le
    dessus : moitié moins de sommets, et le premier chargement est compté (règle 18).
    `place(u, v, w)` : point dans le repère de l'objet, w vers la pièce, faces dehors."""
    pts, tris = union(polygones)
    bm = nouveau()
    table = {}
    for tri in tris:
        vs = []
        for i in tri:
            cle = (r6(pts[i].x), r6(pts[i].y))
            if cle not in table:
                table[cle] = bm.verts.new((*cle, hauteur))
            vs.append(table[cle])
        if len(set(vs)) == 3 and bm.faces.get(vs) is None:
            bm.faces.new(vs)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=list(bm.edges))
    # Les points alignés ou intérieurs, nés des croisements de traits, ne servent à rien.
    bmesh.ops.dissolve_limit(bm, angle_limit=0.002, verts=list(bm.verts), edges=list(bm.edges),
                             use_dissolve_boundaries=False)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bord = [(b.vert, b.link_loop_next.vert) for f in bm.faces for b in f.loops
            if len(b.edge.link_faces) == 1]
    dehors = {}                                 # normales sortantes des deux bords d'un point
    for a, b in bord:
        d = (b.co - a.co).normalized()
        for v in (a, b):
            dehors.setdefault(v, []).append(Vector((d.y, -d.x, 0.0)))
    bas = {}
    for v, normales in dehors.items():
        m = sum(normales, Vector((0, 0, 0))).normalized()
        ecart = PENTE * hauteur / max(m.dot(normales[0]), 0.6)
        bas[v] = bm.verts.new((v.co.x + m.x * ecart, v.co.y + m.y * ecart, 0.0))
    for a, b in bord:
        bm.faces.new((bas[a], bas[b], b, a))
    for v in bm.verts:
        v.co = Vector(tuple(r6(c) for c in place(*v.co)))
    for f in bm.faces:
        f.material_index = idx
    lisser(bm, 180.0)
    return ordonner(bm)


# --- Objets ---------------------------------------------------------------------------------------

def enseigne(col):
    """Caisson ouvert devant, face claire en retrait, « ON AIR » en relief. Origine contre le
    mur, au milieu du bas."""
    (x0, x1), (y0, y1), (z0, z1) = CAISSON
    o = Vector(((x0 + x1) / 2, y1, z0))
    c, fond = CADRE, r6(y0 + RETRAIT_FACE)
    grille = ((x0, r6(x0 + c), r6(x1 - c), x1), (y0, fond, y1), (z0, r6(z0 + c), r6(z1 - c), z1))
    pleines = {(i, j, k) for i in range(3) for j in range(2) for k in range(3)} - {(1, 0, 1)}
    boite = piece(grille, pleines, o, biseau=BISEAU_CAISSON, segments=1,
                  cachees=lambda p: p.y > y1,
                  sans_biseau=lambda p: (x0 + c < p.x < x1 - c and z0 + c < p.z < z1 - c
                                         and p.y < fond))
    boite.normal_update()
    faces = [f for f in boite.faces if f.normal.y < -0.999
             and abs(f.calc_center_median().y - (fond - o.y)) < 1e-5]
    if len(faces) != 1:
        raise RuntimeError(f"ERREUR : {len(faces)} faces claires sur l'enseigne")
    faces[0].material_index = 1
    polys, largeur = ligne("ON AIR", MOT_TRAIT, MOT_ENTRE, MOT_ESPACE)
    milieu = Vector((0.0, fond - o.y, (z1 - z0) / 2))
    mot = relief([[(u * MOT_H, v * MOT_H) for u, v in p] for p in polys], MOT_RELIEF,
                 lambda u, v, w: milieu + Vector((u, -w, v)), 2)
    marge = (x1 - x0) / 2 - c - largeur * MOT_H / 2
    print(f"  « ON AIR » : {largeur * MOT_H:.3f} m de large, à {marge:.3f} m du cadre")
    if marge < 0.02:
        raise RuntimeError("ERREUR : « ON AIR » touche presque le cadre")
    return monter("deco_enseigne", [(ordonner(boite), None), (mot, de_face_y)], o,
                  ["ecran", "papier", "neon"], col)


def liseres(col):
    """Quatre traits lumineux, un par niche, d'un montant à l'autre ; dessus et bouts, plaqués,
    retirés."""
    if LISERE_Z[0] <= POCHETTES_HAUT:
        raise RuntimeError("ERREUR : un liseré gêne la sortie des pochettes")
    o = Vector(((MONTANTS[0] + MONTANTS[-1] + MONTANT) / 2, 3.60, LISERE_Z[0]))
    traits = [pave(((r6(a + MONTANT), b), LISERE_Y, LISERE_Z), o,
                   cachees=lambda p, x0=a + MONTANT, x1=b: (p.z > LISERE_Z[1] or p.x < x0
                                                             or p.x > x1))
              for a, b in zip(MONTANTS, MONTANTS[1:])]
    return monter("deco_lisere_vinyles", [(t, None) for t in traits], o, ["neon"], col)


def ampoule(p):
    """Moitié d'ampoule tournée vers la pièce : l'autre, à 4 mm du mur, ne se voit jamais."""
    bm = nouveau()
    colonnes = []
    for a in AMPOULE_ANGLES:
        colonnes.append([bm.verts.new(tuple(r6(c) for c in p + Vector(
            (r * cos(radians(a)), r * sin(radians(a)), z)))) for r, z in AMPOULE[1:-1]])
    bas, haut = (bm.verts.new(tuple(r6(c) for c in p + Vector((0, 0, AMPOULE[k][1]))))
                 for k in (0, -1))
    for a, b in zip(colonnes, colonnes[1:]):
        chaine = zip(([bas] + a + [haut]), ([bas] + a + [haut])[1:],
                     ([bas] + b + [haut])[1:], ([bas] + b + [haut]))
        for coins in chaine:                    # deux coins confondus aux pôles
            vs = [coins[0], coins[3], coins[2], coins[1]]
            bm.faces.new([v for k, v in enumerate(vs) if v is not vs[k - 1]]).material_index = 1
    lisser(bm, 180.0)

    def deroulee(q):
        """La surface, déroulée autour de l'axe de l'ampoule."""
        dx, dy = q.x - p.x, q.y - p.y
        return p.y + (atan2(dy, dx) * AMPOULE[1][0] if abs(dx) + abs(dy) > 1e-5 else 0.0), q.z

    return bm, deroulee


def guirlande(col):
    """Un fil en festons, tenu par des clous, et ses ampoules pendues."""
    y0, y1 = GUIRLANDE_Y
    o = Vector((0.0, (y0 + y1) / 2, FIL_BAS))
    pas = (y1 - y0) / FESTONS

    def fil(t):
        """Point du fil, t de 0 à FESTONS ; chaque feston est une parabole."""
        s = 2 * (t % 1.0) - 1
        return Vector((GUIRLANDE_X, y0 + pas * t, FIL_BAS + (FIL_HAUT - FIL_BAS) * s * s))

    # Le fil : deux faces en V, l'arête vers la pièce ; contre le mur, son dos ne se voit pas.
    bm = nouveau()
    points = [fil(k / FIL_PAS) for k in range(FESTONS * FIL_PAS + 1)]
    lignes = []
    for k, p in enumerate(points):
        t = (points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]).normalized()
        travers = t.cross(AXE_X)
        lignes.append([bm.verts.new(tuple(r6(c) for c in p - o + AXE_X * avant + travers * cote))
                       for avant, cote in ((0.0, FIL_R), (FIL_R, 0.0), (0.0, -FIL_R))])
    for a, b in zip(lignes, lignes[1:]):
        for k in (0, 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    lisser(bm, 130.0)
    pieces = [(bm, de_face_x)]
    for k in range(FESTONS + 1):
        y = y0 + pas * k
        clou = pave(((0.0, r6(GUIRLANDE_X + 0.003)), (r6(y - CLOU), r6(y + CLOU)),
                     (r6(FIL_HAUT - CLOU), r6(FIL_HAUT + CLOU))), o, cachees=lambda p: p.x < 0)
        pieces.append((clou, None))
    for f in range(FESTONS):
        for k in range(AMPOULES):
            p = fil(f + (k + 0.5) / AMPOULES)
            pieces.append(ampoule(p - o))
    print(f"  Guirlande : {FESTONS} festons, {FESTONS * AMPOULES} ampoules")
    return monter("deco_guirlande", pieces, o, ["ecran", "led"], col, EMISSION)


def cube(col):
    """Corps sombre et neuf cases sur chacune des trois faces qu'une vue du site montre."""
    a = CUBE_ARETE
    corps = ordonner(pave(((-a / 2, a / 2), (-a / 2, a / 2), (0.0, a)), ZERO, biseau=0.003,
                          segments=1, cachees=lambda p: p.z < 0))
    milieu = Vector((0, 0, a / 2))
    # Vers l'extérieur, droite et haut de chaque face, vue de dehors.
    faces = ((AXE_Z, AXE_X, AXE_Y), (AXE_X, AXE_Y, AXE_Z), (-AXE_Y, AXE_X, AXE_Z))
    teintes = list(CUBE)
    # Mélangé : neuf cases de chaque couleur sur les six faces, dont une au centre.
    reste = [t for t in teintes for _ in range(8)]
    random.Random(CUBE_GRAINE).shuffle(reste)
    cases, couleurs = nouveau(), []
    d = CUBE_CASE / 2
    for n, (dehors, droite, haut) in enumerate(faces):
        for k in range(9):
            c = milieu + dehors * (a / 2 + CUBE_RELIEF) + (droite * (k % 3 - 1)
                                                           + haut * (k // 3 - 1)) * CUBE_PAS
            coins = [cases.verts.new(tuple(r6(v) for v in c + droite * i + haut * j))
                     for i, j in ((-d, -d), (d, -d), (d, d), (-d, d))]
            cases.faces.new(coins).material_index = 1
            couleurs.append(teintes[n] if k == 4 else reste.pop())
    tourne = Matrix.Rotation(radians(CUBE_TOURNE), 4, "Z")
    for bm in (corps, cases):
        for v in bm.verts:
            v.co = Vector(tuple(r6(c) for c in tourne @ v.co))
    obj, par_face = monter("deco_cube", [(corps, None), (cases, None)], CUBE_CENTRE,
                           ["ecran", "affiches"], col)
    texturer(bpy.data.materials["mat_affiches"], AFFICHES)
    file = iter(couleurs)                       # `assembler` garde l'ordre des faces
    carte_d_image(obj, lambda f: point_cube(next(file)) if f.material_index == 1 else None,
                  AXE_X, (0, 0), (1, 1))
    if next(file, None) is not None:
        raise RuntimeError("ERREUR : des cases du cube n'ont pas reçu leur couleur")
    return obj, par_face


def contour(retrait):
    """Carré aux coins arrondis (y, z), rétréci de `retrait` ; sens direct vu de la pièce."""
    demi, r = HORLOGE_COTE / 2 - retrait, max(HORLOGE_COIN - retrait, 0.004)
    points = []
    for quart, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        points += arc(sy * (demi - r), sz * (demi - r), r, r, 90 * quart, 90 * quart + 90, COIN_PAS)
    return points


def horloge(col):
    """Boîtier jaune, filet noir, cadran en creux et ses douze chiffres. Origine contre le mur,
    sur l'axe des aiguilles."""
    bm = nouveau()
    anneaux = [[bm.verts.new((x, r6(y), r6(z))) for y, z in contour(retrait)]
               for retrait, x in PROFIL]
    n = len(anneaux[0])
    for s, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((a[k], a[m], b[m], b[k])).material_index = 1 if s == FILET else 0
    bm.faces.new(anneaux[-1])
    lisser(bm, 40.0)
    pieces = [(bm, None)]
    for heure in range(1, 13):
        a = heure * pi / 6
        r = CHIFFRES_R / (abs(sin(a)) ** CHIFFRES_FORME + abs(cos(a)) ** CHIFFRES_FORME) ** \
            (1 / CHIFFRES_FORME)
        y, z = r * sin(a), r * cos(a)
        polys, _ = ligne(str(heure), CHIFFRE_TRAIT, CHIFFRE_ENTRE)
        chiffre = relief([[(u * CHIFFRE_H, v * CHIFFRE_H) for u, v in p] for p in polys],
                         CHIFFRE_RELIEF,
                         lambda u, v, w, y=y, z=z: (CADRAN_X + w, y + u, z + v), 1)
        pieces.append((chiffre, de_face_x))
    return monter("deco_horloge_murale", pieces, HORLOGE, ["jaune", "ecran"], col)


def angles(h, m, s):
    """Angles (degrés, sens des aiguilles d'une montre) des trois aiguilles."""
    return {"heures": 30 * (h % 12 + m / 60 + s / 3600), "minutes": 6 * (m + s / 60),
            "secondes": 6 * s}


def aiguilles(col):
    """Trois objets à la racine, dessinés vers midi : leur rotation porte l'heure (règle 43)."""
    objets = []
    for nom, cle, pied, bout, longueur, queue, x, ep in AIGUILLES:
        o = Vector((x, 0, 0))
        contour_ = ((-pied * 0.8, -queue), (pied * 0.8, -queue), (pied, 0.0), (bout, longueur),
                    (-bout, longueur), (-pied, 0.0))
        bm = nouveau()
        dos, face = ([bm.verts.new((r6(o.x - CADRAN_X + d), r6(y), r6(z))) for y, z in contour_]
                     for d in (0.0, ep))
        bm.faces.new(face)
        bm.faces.new(dos[::-1])
        for k in range(6):
            m = (k + 1) % 6
            bm.faces.new((dos[k], dos[m], face[m], face[k]))
        pieces = [(bm, None)]
        if nom == "secondes":
            r, dessus, cotes = MOYEU
            rond = nouveau()
            tour(rond, ((r, x + ep / 2), (r, dessus - 0.001), (r - 0.001, dessus), (0.0, dessus)),
                 cotes, ZERO, AXE_X, AXE_Z, 0, Vector((CADRAN_X, 0, 0)))
            lisser(rond, 50.0)
            pieces.append((rond, None))
        obj, par_face = monter(f"deco_horloge_murale_{nom}", pieces,
                        HORLOGE + Vector((CADRAN_X, 0, 0)), [cle], col)
        # Vu de la pièce, le sens des aiguilles d'une montre est négatif autour de +X.
        obj.rotation_euler = (radians(-angles(*REPOS)[nom]), 0, 0)
        extras(obj, pf_anim="aiguille", pf_aiguille=nom)
        objets.append((obj, par_face))
    return objets


def monter(nom, pieces, o, cles, col, emission=None):
    """`assembler`, pour des pièces (bmesh, projection) : `projection(point)` place un sommet de
    la pièce dans la carte du bake, d'un seul tenant ; None laisse faire `uv_bake`. Renvoie
    l'objet et, face par face, sa projection."""
    par_face = [projection for bm, projection in pieces for _ in range(len(bm.faces))]
    obj = assembler(nom, [bm for bm, _ in pieces], o, cles, col, emission)
    if len(par_face) != len(obj.data.polygons):
        raise RuntimeError(f"ERREUR : {nom} n'a pas gardé toutes ses faces")
    return obj, par_face


def carte_bake(obj, par_face):
    """`uv_bake`, puis les pièces projetées d'un seul tenant et le tout rangé de nouveau, sans
    chevauchement : moins de coutures, donc moins de sommets dans room.glb."""
    uv_bake(obj)
    if not any(par_face):
        return
    me = obj.data
    me.uv_layers.active = me.uv_layers["uv_bake"]
    carte = me.uv_layers["uv_bake"].uv
    for face, projection in zip(me.polygons, par_face):
        if projection:
            for i in face.loop_indices:
                carte[i].vector = projection(me.vertices[me.loops[i].vertex_index].co)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=False, margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers.active = me.uv_layers["UVMap"]


def de_face_x(p):
    """Projection d'une pièce vue du mur gauche vers la pièce."""
    return p.y, p.z


def de_face_y(p):
    return p.x, p.z


def alleger(obj):
    """Réduit `UVMap` à un point, sauf pour les cases du cube : cette carte est retirée par
    `npm run piece` (règle 39), mais ses coutures doubleraient des sommets dans room.glb."""
    me = obj.data
    affiches = [m.name == "mat_affiches" for m in me.materials]
    carte = me.uv_layers["UVMap"]
    for face in me.polygons:
        if not affiches[face.material_index]:
            for i in face.loop_indices:
                carte.uv[i].vector = (0.0, 0.0)


# --- Contrôles ------------------------------------------------------------------------------------

# Ce que chaque objet touche exprès : le contact n'est pas une traversée.
APPUIS = {"deco_enseigne": {"mur_droit"}, "deco_lisere_vinyles": {"mob_meuble_vinyles"},
          "deco_guirlande": {"mur_gauche"}, "deco_cube": {"mob_bureau"},
          "deco_horloge_murale": {"mur_gauche"}}


def arbre(obj):
    m = obj.matrix_world
    return BVHTree.FromPolygons([m @ v.co for v in obj.data.vertices],
                                [tuple(p.vertices) for p in obj.data.polygons])


def verifier(objets, contexte):
    """Dimensions, nombre de triangles, et rien ne traverse un objet de la pièce ou un autre."""
    bpy.context.view_layer.update()
    pieces = [(o.name, arbre(o)) for o in contexte.all_objects if o.type == "MESH"]
    arbres = {o.name: arbre(o) for o in objets}
    fautes = []
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        boite = [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]
        print(f"  {obj.name} : {triangles_objet(obj)} triangles, {primitives(obj)} primitive(s) ; "
              + ", ".join(f"{a} {lo:.4f}..{hi:.4f}" for a, (lo, hi) in zip("xyz", boite)))
        if any(lo < -1e-6 or hi > m + 1e-6 for (lo, hi), m in zip(boite, (3.6, 3.6, 2.6))):
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")
        voisins = pieces + [(n, a) for n, a in arbres.items() if n != obj.name]
        for nom, autre in voisins:
            if nom in APPUIS.get(obj.name, ()):
                continue
            if arbres[obj.name].overlap(autre):
                fautes.append(f"{obj.name} et {nom}")
    print(f"Traversées : {', '.join(fautes) or 'aucune'}")
    if fautes:
        raise RuntimeError("ERREUR : des objets se traversent")


def main():
    blend = ASSETS / "blend" / "a18_ambiance.blend"
    ouvrir_blend(blend)
    dessiner_affiches(AFFICHES)
    decor = collection("DECOR")
    col = collection_propre("A18_AMBIANCE", decor)
    montes = [enseigne(col), liseres(col), guirlande(col), cube(col), horloge(col),
              *aiguilles(col)]
    for obj, par_face in montes:
        extras(obj, pf_asset=ETAPE)
        alleger(obj)
        carte_bake(obj, par_face)
    objets = [obj for obj, _ in montes]
    contexte = importer_contexte(CONTEXTE)
    verifier(objets, contexte)
    verifier_budget(col, BUDGET, nom=ETAPE)

    apercu(ASSETS / "apercus" / "a18.png", [col, contexte])
    print(f"Doublons .001 : {doublons() or 'aucun'}")
    exporter_glb(ASSETS / "export" / "a18.glb", [decor])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
