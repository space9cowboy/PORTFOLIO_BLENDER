"""A07 : tableau de liège accroché au mur droit, entre le pilier et la fenêtre (section
projects).

Tableau `obj_tableau_liege` (cadre en noyer, liège en `parquet` semé de grains) et deux
fiches punaisées, objets enfants que le site décroche au clic (`pf_anim = "fiche"`,
règle 25) : `obj_tableau_liege_fiche_1` (SoundLab Analytics : barres et courbe) et
`obj_tableau_liege_fiche_2` (ce portfolio : fenêtre de navigateur et pièce en
isométrique). Les fiches ne contiennent ni mot ni lettre : un titre et 3 lignes en
vagues. Leur inclinaison est portée par la rotation de l'objet, pas par les sommets.
Points de caméra `cam_projects` et `cible_projects` (règle 20).
L'aperçu montre aussi A01 à A06, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import random
import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (ajouter_objet, aretes_vives, assembler, biseauter, cellules, collection,
                    collection_propre, dans_une, doublons, extras, faces_contre, lisser,
                    nouveau, ordonner, ouvrir_blend, pave, primitives, r6, retirer, ruban,
                    triangles_objet, union, uv_bake, verifier_budget)

ETAPE = "A07"
BUDGET = 4000
PRIMITIVES_MAX = 8                              # tableau 2, fiches 3 chacune
PRIMITIVES_AVANT = 54                           # A01 à A06
APPELS_MAX = 100                                # pièce entière (règle 18)
EMISSION = {"ecran": 0.0}                       # `ecran` éteint (A14)

# --- Tableau (repère de la pièce, règle 17 ; mur droit, face intérieure en y = 3,6) ----
ORIGINE = Vector((0.914, 3.6, 1.40))            # contre le mur, milieu du bas du cadre
CADRE_X, CADRE_Z, CADRE_Y = (0.514, 1.314), (1.40, 2.05), (3.575, 3.6)
PROFIL = 0.025                                  # largeur du profilé du cadre
BISEAU, SEGMENTS = 0.003, 2                     # cadre : petite pièce (règle 19)
LIEGE_AVANT = 3.585                             # face avant du liège
LIEGE = ((r6(CADRE_X[0] + PROFIL), r6(CADRE_X[1] - PROFIL)), (LIEGE_AVANT, CADRE_Y[1]),
         (r6(CADRE_Z[0] + PROFIL), r6(CADRE_Z[1] - PROFIL)))
CLES_TABLEAU = ["noyer", "parquet"]
# Grains du liège : petits polygones plats en `noyer`, tournés vers y négatif.
GRAINS_N, GRAINS_Y = 60, 3.584
GRAINS_LARGEUR = (0.004, 0.009)                 # plus grande distance entre deux sommets
GRAINS_COTES = (5, 6)
GRAINS_ECART = 0.01                             # jeu au cadre et entre deux grains
GRAINS_RAYON_MIN = 0.82                         # sommets entre 0,82 et 1 fois le rayon
GRAINS_ANGLE = 0.15                             # écart d'angle des sommets (radians)
GRAINE = 7                                      # aléatoire à graine fixe (règle 12)
GRAINS_ESSAIS = 20000

# --- Fiches (repère de la fiche : u vers la droite, v vers le haut, (0, 0) au centre) ---
FICHE_LARGE, FICHE_HAUTE, FICHE_EPAISSEUR = 0.30, 0.44, 0.002
DOS_Y = 3.583                                   # dos des fiches ; face avant en y = 3,581
DESSIN_Y = 3.580                                # plan des dessins, tournés vers y négatif
# Origine (centre du dos) et inclinaison, rotation autour de Y en degrés : vue de face,
# +2 penche dans le sens des aiguilles d'une montre, -3 dans l'autre sens.
FICHES = (("obj_tableau_liege_fiche_1", Vector((0.729, DOS_Y, 1.725)), 2.0),
          ("obj_tableau_liege_fiche_2", Vector((1.099, DOS_Y, 1.725)), -3.0))
CLES_FICHE = ["blanc_meuble", "ecran", "accent"]
MARGE_FICHE = 0.012                             # jeu au bord de la feuille
ECART_COULEURS = 0.002                          # jeu entre deux dessins de couleurs différentes
# Punaise : 12 côtés lissés, sans aiguille ; anneaux (rayon, y) de la feuille au sommet,
# léger tronc de cône puis bord adouci. La face posée sur la feuille n'existe pas.
PUNAISE_UV = (0.0, 0.195)
PUNAISE_COTES = 12
PUNAISE_ANNEAUX = ((0.011, 3.581), (0.0102, 3.5695), (0.0093, 3.5672), (0.0080, 3.566))
PUNAISE_LISSAGE = 50.0                          # degrés : bord adouci lissé, dessus plat net
# Traits plats.
SEG_DEMI_ONDE = 6                               # segments par demi-onde des vagues
RAYON_MIN = 0.005                               # rayon de courbure minimal des vagues
# Fiche 1 : 9 barres (centres espacés de 0,027 m depuis u = -0,108), courbe et flèche.
BARRES_U0, BARRES_PAS, BARRES_LARGE, BARRES_BAS = -0.108, 0.027, 0.014, -0.01
BARRES_HAUT = (0.022, 0.040, 0.030, 0.055, 0.036, 0.062, 0.045, 0.070, 0.056)
COURBE = ((-0.108, 0.075), (-0.040, 0.100), (0.020, 0.088), (0.100, 0.140))
COURBE_TRAIT, COURBE_SEGMENTS = 0.007, 8        # segments par intervalle (Catmull-Rom)
FLECHE_AVANT, FLECHE_ARRIERE, FLECHE_DEMI = 0.012, 0.008, 0.010
# Fiche 2 : fenêtre de navigateur (axes des traits), barre, 3 pastilles, pièce isométrique.
FENETRE_U, FENETRE_V, FENETRE_BARRE, FENETRE_TRAIT = (-0.115, 0.115), (-0.015, 0.150), 0.125, 0.005
PASTILLES_U, PASTILLES_RAYON, PASTILLES_COTES = (-0.101, -0.088, -0.075), 0.0045, 12
ISO_ARETE, ISO_FOND, ISO_MUR, ISO_TRAIT = 0.058, (0.0, 0.0625), 0.042, 0.004
ISO_FENETRE_S, ISO_FENETRE_H = (0.020, 0.040), (0.012, 0.030)   # le long du mur, hauteur
# Texte en vagues, sous chaque dessin : titre puis 3 lignes plus basses.
TEXTE_TRAIT, TEXTE_U0 = 0.005, -0.115
TITRE = (0.030, 6, 0.005, -0.062)               # fin, demi-ondes, amplitude, v
LIGNES_V, LIGNES_AMPLITUDE = (-0.105, -0.140, -0.175), 0.003
LIGNES_FIN = {1: ((0.110, 11), (0.060, 9), (0.085, 10)),
              2: ((0.095, 10), (0.110, 11), (0.040, 8))}

# --- Contrôles de placement ------------------------------------------------------------
BOITE_A07 = (CADRE_X, (3.566, 3.6), CADRE_Z)

# --- Point de caméra (règles 16 et 20) ------------------------------------------------
CAMERAS = {"cam_projects": (0.914, 2.35, 1.725), "cible_projects": (0.914, LIEGE_AVANT, 1.725)}

# Aperçu : A01 à A06.
CONTEXTE = [ASSETS / "export" / f"a0{n}.glb" for n in range(1, 7)]


# --- Tableau ----------------------------------------------------------------------------

def rails():
    """Les 4 montants du cadre, en boîtes ((x0, x1), (y0, y1), (z0, z1))."""
    (x0, x1), (z0, z1) = CADRE_X, CADRE_Z
    y = CADRE_Y
    return ((x0, x0 + PROFIL), y, (z0, z1)), ((x1 - PROFIL, x1), y, (z0, z1)), \
           ((x0, x1), y, (z0, z0 + PROFIL)), ((x0, x1), y, (z1 - PROFIL, z1))


def cadre(o):
    """Cadre en noyer : grille de cellules sans l'ouverture du liège, coupée en y à la face
    avant du liège. Faces contre le mur et contre le liège retirées, et leurs arêtes non
    biseautées ; biseau de BISEAU sur les autres arêtes vives, puis ordre fixe."""
    (x0, x1), (z0, z1) = CADRE_X, CADRE_Z
    grille = ((x0, r6(x0 + PROFIL), r6(x1 - PROFIL), x1), (CADRE_Y[0], LIEGE_AVANT, CADRE_Y[1]),
              (z0, r6(z0 + PROFIL), r6(z1 - PROFIL), z1))
    pleines = {(i, j, k) for i in range(3) for j in range(2) for k in range(3)
               if not (i == 1 and k == 1)}
    cachees = lambda p: p.y > CADRE_Y[1] or dans_une(LIEGE)(p)     # noqa: E731
    bm = nouveau()
    cellules(bm, grille, pleines, o, 0)
    biseauter(bm, BISEAU, SEGMENTS, aretes_vives(bm, faces_contre(bm, o, cachees)))
    retirer(bm, faces_contre(bm, o, cachees))
    return ordonner(bm)


def liege(o):
    """Liège : seule sa face avant (y = LIEGE_AVANT) est visible, d'un seul tenant."""
    cachees = lambda p: p.y > CADRE_Y[1] or dans_une(*rails())(p)  # noqa: E731
    return pave(LIEGE, o, index_mat=1, cachees=cachees)


def largeur(sommets):
    """Plus grande distance entre deux sommets d'un grain."""
    return max(sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) for a in sommets for b in sommets)


def grains():
    """Grains du liège : [(centre (x, z), rayon, sommets [(x, z)] dans le sens
    trigonométrique)], tirés avec une graine fixe, à GRAINS_ECART au moins du cadre et
    les uns des autres (cercles des sommets)."""
    rng = random.Random(GRAINE)
    (x0, x1), _, (z0, z1) = LIEGE
    res = []
    for _ in range(GRAINS_ESSAIS):
        if len(res) == GRAINS_N:
            break
        r = rng.uniform(*GRAINS_LARGEUR) / 2
        cx = rng.uniform(x0 + GRAINS_ECART + r, x1 - GRAINS_ECART - r)
        cz = rng.uniform(z0 + GRAINS_ECART + r, z1 - GRAINS_ECART - r)
        n = rng.choice(GRAINS_COTES)
        a0 = rng.uniform(0.0, 2 * pi)
        sommets = []
        for k in range(n):
            a = a0 + 2 * pi * k / n + rng.uniform(-GRAINS_ANGLE, GRAINS_ANGLE)
            rk = r * rng.uniform(GRAINS_RAYON_MIN, 1.0)
            sommets.append((r6(cx + rk * cos(a)), r6(cz + rk * sin(a))))
        if not GRAINS_LARGEUR[0] <= largeur(sommets) <= GRAINS_LARGEUR[1]:
            continue                                  # sommets rentrés : grain trop petit
        if all(sqrt((cx - c[0]) ** 2 + (cz - c[1]) ** 2) >= r + rr + GRAINS_ECART
               for c, rr, _ in res):
            res.append(((cx, cz), r, sommets))
    if len(res) < GRAINS_N:
        raise RuntimeError(f"ERREUR : {len(res)} grains placés sur {GRAINS_N}")
    return res


def piece_grains(liste, o):
    """Les grains, plats dans le plan y = GRAINS_Y ; matériau `noyer` (index 0)."""
    bm = nouveau()
    for _, _, sommets in liste:
        vs = [bm.verts.new(Vector((x, GRAINS_Y, z)) - o) for x, z in sommets]
        bm.faces.new(vs).material_index = 0          # (x, z) trigonométrique : normale -y
    return bm


def verifier_grains(liste):
    """Taille, jeu au cadre et jeu entre grains (sommets réels)."""
    (x0, x1), _, (z0, z1) = LIEGE
    largeurs, jeu_cadre, jeu = [], 1.0, 1.0
    for i, (_, _, s) in enumerate(liste):
        largeurs.append(largeur(s))
        for x, z in s:
            jeu_cadre = min(jeu_cadre, x - x0, x1 - x, z - z0, z1 - z)
        for _, _, t in liste[i + 1:]:
            jeu = min(jeu, distance_polygones(s, t))
    print(f"Grains : {len(liste)} ({sum(len(s) == 5 for *_, s in liste)} à 5 côtés, "
          f"{sum(len(s) == 6 for *_, s in liste)} à 6) ; largeur {min(largeurs) * 1000:.1f} à "
          f"{max(largeurs) * 1000:.1f} mm ; jeu au cadre {jeu_cadre * 1000:.1f} mm ; jeu entre "
          f"grains {jeu * 1000:.1f} mm")
    if min(largeurs) < GRAINS_LARGEUR[0] - 1e-9 or max(largeurs) > GRAINS_LARGEUR[1] + 1e-9:
        raise RuntimeError("ERREUR : grain hors des tailles voulues")
    if jeu_cadre < GRAINS_ECART - 1e-9 or jeu < GRAINS_ECART - 1e-9:
        raise RuntimeError(f"ERREUR : grains à moins de {GRAINS_ECART} m du cadre ou entre eux")


def tableau(col):
    """`obj_tableau_liege` : cadre et grains en `noyer`, liège en `parquet`."""
    o = ORIGINE
    liste = grains()
    verifier_grains(liste)
    pieces = [cadre(o), liege(o), piece_grains(liste, o)]
    print(f"obj_tableau_liege : cadre x {CADRE_X}, z {CADRE_Z}, y {CADRE_Y}, profilé "
          f"{PROFIL} m, biseau {BISEAU} m ; liège x {LIEGE[0]}, z {LIEGE[2]}, face avant en "
          f"y = {LIEGE_AVANT} ; grains en y = {GRAINS_Y}")
    obj = assembler("obj_tableau_liege", pieces, o, CLES_TABLEAU, col, EMISSION)
    extras(obj, pf_section="projects")
    return obj


# --- Géométrie 2D des dessins ------------------------------------------------------------

def dist_point_segment(p, a, b):
    ab = (b[0] - a[0], b[1] - a[1])
    l2 = ab[0] ** 2 + ab[1] ** 2
    t = 0.0 if l2 == 0 else min(1.0, max(0.0, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / l2))
    return sqrt((a[0] + t * ab[0] - p[0]) ** 2 + (a[1] + t * ab[1] - p[1]) ** 2)


def cote(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def dans_polygone(p, poly):
    """Point dans un polygone convexe (sens quelconque), bord compris."""
    signes = [cote(poly[i], poly[(i + 1) % len(poly)], p) for i in range(len(poly))]
    return all(s >= 0 for s in signes) or all(s <= 0 for s in signes)


def se_coupent(a, b, c, d):
    return (cote(a, b, c) > 0) != (cote(a, b, d) > 0) and (cote(c, d, a) > 0) != (cote(c, d, b) > 0)


def distance_polygones(p1, p2):
    """Distance entre deux polygones convexes (u, v) ; 0 s'ils se touchent."""
    if any(dans_polygone(p, p2) for p in p1) or any(dans_polygone(p, p1) for p in p2):
        return 0.0
    for i in range(len(p1)):
        for j in range(len(p2)):
            if se_coupent(p1[i], p1[(i + 1) % len(p1)], p2[j], p2[(j + 1) % len(p2)]):
                return 0.0
    return min([dist_point_segment(p, p2[j], p2[(j + 1) % len(p2)])
                for p in p1 for j in range(len(p2))]
               + [dist_point_segment(p, p1[j], p1[(j + 1) % len(p1)])
                  for p in p2 for j in range(len(p1))])


def boite2(polys):
    us = [p[0] for q in polys for p in q]
    vs = [p[1] for q in polys for p in q]
    return min(us), max(us), min(vs), max(vs)


def distance_ensembles(t1, t2):
    """Distance entre deux ensembles de triangles (u, v)."""
    b1 = [boite2([t]) for t in t1]
    b2 = [boite2([t]) for t in t2]
    meilleure = 1.0
    for i, t in enumerate(t1):
        for j, s in enumerate(t2):
            # Seules les paires assez proches peuvent faire baisser le minimum.
            if b1[i][0] - meilleure > b2[j][1] or b2[j][0] - meilleure > b1[i][1] or \
               b1[i][2] - meilleure > b2[j][3] or b2[j][2] - meilleure > b1[i][3]:
                continue
            meilleure = min(meilleure, distance_polygones(t, s))
    return meilleure


# --- Dessins des fiches (u, v) --------------------------------------------------------------

def rectangle(u0, u1, v0, v1):
    return [(r6(u0), r6(v0)), (r6(u1), r6(v0)), (r6(u1), r6(v1)), (r6(u0), r6(v1))]


def disque(cu, cv, r, n):
    return [(r6(cu + r * cos(2 * pi * k / n)), r6(cv + r * sin(2 * pi * k / n))) for k in range(n)]


def vague(u0, u1, demi_ondes, amplitude, v):
    """Ligne en vague adoucie (sinus) de u0 à u1, centrée sur v."""
    w = (u1 - u0) / demi_ondes
    if (w / pi) ** 2 / amplitude < RAYON_MIN:
        raise RuntimeError("ERREUR : vague trop serrée, le trait se replierait")
    n = demi_ondes * SEG_DEMI_ONDE
    return [(r6(u0 + (u1 - u0) * k / n), r6(v + amplitude * sin(pi * demi_ondes * k / n)))
            for k in range(n + 1)]


def texte(fiche):
    """Titre puis 3 lignes en vagues, sous le dessin."""
    fin, demi, amplitude, v = TITRE
    polys = ruban(vague(TEXTE_U0, fin, demi, amplitude, v), TEXTE_TRAIT, False)
    for v, (fin, demi) in zip(LIGNES_V, LIGNES_FIN[fiche]):
        polys += ruban(vague(TEXTE_U0, fin, demi, LIGNES_AMPLITUDE, v), TEXTE_TRAIT, False)
    return polys


def catmull_rom(points, n):
    """Courbe lisse qui passe par les points (Catmull-Rom uniforme, bouts doublés) ;
    renvoie les points et la tangente au dernier point."""
    P = [Vector(p) for p in points]
    Q = [P[0]] + P + [P[-1]]
    res = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(n):
            t = k / n
            c = 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                       + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t)
            res.append((r6(c.x), r6(c.y)))
    res.append((r6(P[-1].x), r6(P[-1].y)))
    return res, (P[-1] - P[-2]).normalized()


def dessin_fiche_1():
    """SoundLab Analytics : 9 barres en `ecran`, courbe et pointe de flèche en `accent`."""
    ecran = [rectangle(BARRES_U0 + k * BARRES_PAS - BARRES_LARGE / 2,
                       BARRES_U0 + k * BARRES_PAS + BARRES_LARGE / 2, BARRES_BAS, BARRES_BAS + h)
             for k, h in enumerate(BARRES_HAUT)]
    pts, t = catmull_rom(COURBE, COURBE_SEGMENTS)
    accent = ruban(pts, COURBE_TRAIT, False)
    fin = Vector(pts[-1])
    n = Vector((-t.y, t.x))
    pointe = fin + t * FLECHE_AVANT
    base = fin - t * FLECHE_ARRIERE
    accent.append([(r6(p.x), r6(p.y)) for p in (base - n * FLECHE_DEMI, pointe,
                                                base + n * FLECHE_DEMI)])
    return ecran + texte(1), accent


def dessin_fiche_2():
    """Ce portfolio : fenêtre de navigateur et pièce isométrique en `ecran`, pastilles et
    fenêtre de la pièce en `accent`."""
    (u0, u1), (v0, v1) = FENETRE_U, FENETRE_V
    ecran = ruban([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], FENETRE_TRAIT, True)
    ecran += ruban([(u0, FENETRE_BARRE), (u1, FENETRE_BARRE)], FENETRE_TRAIT, False)
    vp = (FENETRE_BARRE + v1) / 2
    accent = [disque(u, vp, PASTILLES_RAYON, PASTILLES_COTES) for u in PASTILLES_U]
    # Pièce : losange du sol (coin du fond en haut), murs gauche et droit, montant du fond.
    c, s = cos(radians(30)), sin(radians(30))
    fond = Vector(ISO_FOND)
    d_gauche, d_droite = Vector((-c, -s)), Vector((c, -s))
    g, d = fond + d_gauche * ISO_ARETE, fond + d_droite * ISO_ARETE
    avant = g + d_droite * ISO_ARETE
    h = Vector((0.0, ISO_MUR))

    def pts(*ps):
        return [(r6(p.x), r6(p.y)) for p in ps]

    ecran += ruban(pts(fond, g, avant, d), ISO_TRAIT, True)
    ecran += ruban(pts(g, g + h, fond + h, d + h, d), ISO_TRAIT, False)
    ecran += ruban(pts(fond, fond + h), ISO_TRAIT, False)
    (s0, s1), (h0, h1) = ISO_FENETRE_S, ISO_FENETRE_H
    accent.append(pts(fond + d_droite * s0 + Vector((0, h0)), fond + d_droite * s1 + Vector((0, h0)),
                      fond + d_droite * s1 + Vector((0, h1)), fond + d_droite * s0 + Vector((0, h1))))
    return ecran + texte(2), accent


def plat(polygones, y, index_mat):
    """Traits plats dans le plan y local, tournés vers y négatif, sans flancs.

    `union` (triangulation de Delaunay contrainte) réunit les traits sans qu'aucun
    triangle n'en recouvre un autre ; le résultat est nettoyé comme le dessus d'un
    relief d'A05 (sommets soudés, géométrie dégénérée dissoute, triangulation « beauty »).
    (u, v) trigonométrique devient (x, z) : la normale est y négatif.
    """
    pts, tris = union(polygones)
    bm = nouveau()
    table = {}
    for tri in tris:
        vs = []
        for i in tri:
            if i not in table:
                table[i] = bm.verts.new((pts[i].x, y, pts[i].y))
            vs.append(table[i])
        if len(set(vs)) == 3 and bm.faces.get(vs) is None:
            bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=list(bm.edges))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for f in bm.faces:
        f.material_index = index_mat
    return bm


def triangles_uv(bm):
    return [[(v.co.x, v.co.z) for v in f.verts] for f in bm.faces]


def punaise(y_dos):
    """Punaise en `accent` (index 2) : anneaux de PUNAISE_ANNEAUX, dessus plat, sans la face
    posée sur la feuille. Sommets dans le repère de la fiche (dos en y = 0)."""
    bm = nouveau()
    cu, cv = PUNAISE_UV
    anneaux = []
    for r, y in PUNAISE_ANNEAUX:
        anneaux.append([bm.verts.new((r6(cu + r * cos(2 * pi * k / PUNAISE_COTES)), r6(y - y_dos),
                                      r6(cv + r * sin(2 * pi * k / PUNAISE_COTES))))
                        for k in range(PUNAISE_COTES)])
    n = PUNAISE_COTES
    for a, b in zip(anneaux, anneaux[1:]):
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((a[k], a[m], b[m], b[k])).material_index = 2     # normale vers dehors
    bm.faces.new(anneaux[-1]).material_index = 2                            # dessus, normale -y
    lisser(bm, PUNAISE_LISSAGE)
    return bm


def verifier_fiche(nom, t_ecran, t_accent):
    """Marges à la feuille, jeu entre couleurs, rien sous la punaise."""
    tous = t_ecran + t_accent
    u0, u1, v0, v1 = boite2(tous)
    demi_u, demi_v = FICHE_LARGE / 2, FICHE_HAUTE / 2
    marge = min(u0 + demi_u, demi_u - u1, v0 + demi_v, demi_v - v1)
    cu, cv = PUNAISE_UV
    r = PUNAISE_ANNEAUX[0][0]
    marge_punaise = min(cu - r + demi_u, demi_u - cu - r, demi_v - cv - r)
    sous = min(distance_polygones(t, disque(cu, cv, r, PUNAISE_COTES)) for t in tous)
    couleurs = distance_ensembles(t_ecran, t_accent)
    print(f"  {nom} : dessins u {u0:.4f}..{u1:.4f}, v {v0:.4f}..{v1:.4f} ; marge à la feuille "
          f"{marge * 1000:.1f} mm (punaise {marge_punaise * 1000:.1f} mm) ; jeu ecran / accent "
          f"{couleurs * 1000:.2f} mm ; jeu des dessins à la punaise {sous * 1000:.1f} mm ; "
          f"triangles : ecran {len(t_ecran)}, accent {len(t_accent)}")
    if min(marge, marge_punaise) < MARGE_FICHE - 1e-9:
        raise RuntimeError(f"ERREUR : {nom} : dessin à moins de {MARGE_FICHE} m du bord")
    if couleurs < ECART_COULEURS - 1e-9:
        raise RuntimeError(f"ERREUR : {nom} : deux dessins de couleurs différentes se touchent")
    if sous <= 0.0:
        raise RuntimeError(f"ERREUR : {nom} : un dessin passe sous la punaise")


def fiches(parent, col):
    """Les deux fiches, enfants du tableau, inclinées par la rotation de l'objet."""
    res = []
    y_dessin = r6(DESSIN_Y - DOS_Y)
    feuille = ((-FICHE_LARGE / 2, FICHE_LARGE / 2), (-FICHE_EPAISSEUR, 0.0),
               (-FICHE_HAUTE / 2, FICHE_HAUTE / 2))
    print(f"Fiches : feuille {FICHE_LARGE} x {FICHE_HAUTE} x {FICHE_EPAISSEUR} m, dos en "
          f"y = {DOS_Y}, dessins en y = {DESSIN_Y}, punaise en (u, v) = {PUNAISE_UV}, "
          f"jusqu'à y = {PUNAISE_ANNEAUX[-1][1]}")
    for (nom, origine, angle), dessin in zip(FICHES, (dessin_fiche_1, dessin_fiche_2)):
        ecran, accent = dessin()
        bm_ecran, bm_accent = plat(ecran, y_dessin, 1), plat(accent, y_dessin, 2)
        verifier_fiche(nom, triangles_uv(bm_ecran), triangles_uv(bm_accent))
        pieces = [pave(feuille, Vector((0.0, 0.0, 0.0))), bm_ecran, bm_accent, punaise(DOS_Y)]
        obj = assembler(nom, pieces, Vector((0.0, 0.0, 0.0)), CLES_FICHE, col, EMISSION)
        obj.parent = parent                    # parent sans rotation
        obj.location = origine - parent.location
        obj.rotation_euler = (0.0, radians(angle), 0.0)
        extras(obj, pf_anim="fiche")
        res.append(obj)
    return res


# --- Points de caméra et contrôles ---------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_projects` et `cible_projects` (règle 20), sans rotation."""
    for nom, position in CAMERAS.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def verifier_placement(*objets):
    """Tout tient dans BOITE_A07 ; origines et rotations des fiches."""
    bpy.context.view_layer.update()
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        dedans = all(a - 1e-6 <= lo and hi <= b + 1e-6
                     for (a, b), lo, hi in zip(BOITE_A07, mini, maxi))
        o = obj.matrix_world.translation
        print(f"Placement : {obj.name:<26} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : {'dedans' if dedans else 'DEHORS'}"
              f" ; origine ({o.x:.4f}, {o.y:.4f}, {o.z:.4f}), rotation Y "
              f"{obj.rotation_euler.y * 180 / pi:+.1f}°")
        if not dedans:
            raise RuntimeError(f"ERREUR : {obj.name} sort de sa boîte")


def main():
    blend = ASSETS / "blend" / "a07_tableau_liege.blend"
    ouvrir_blend(blend)

    objets = collection("OBJETS")
    cameras = collection("CAMERAS")
    col = collection_propre("A07_TABLEAU_LIEGE", objets)
    col_cam = collection_propre("A07_TABLEAU_LIEGE_CAMERAS", cameras)

    tableau_ = tableau(col)
    fiches_ = fiches(tableau_, col)
    points_camera(col_cam)

    maillages = sorted(col.all_objects, key=lambda o: o.name)
    for obj in maillages + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_placement(tableau_, *fiches_)

    verifier_budget(col, BUDGET, nom=ETAPE)
    total_prim = 0
    for obj in maillages:
        n = primitives(obj)
        total_prim += n
        print(f"  {obj.name:<28} {triangles_objet(obj):>5} triangles, {n} primitive(s)")
    print(f"Primitives (appels de dessin) A07 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A06) + {total_prim} (A07) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children:
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a07.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A07_TABLEAU_LIEGE, {len(col_cam.all_objects)} dans A07_TABLEAU_LIEGE_CAMERAS et "
          f"{len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a07.glb", [objets, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
