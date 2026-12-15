"""A06 : tableau blanc accroché au mur gauche, au-dessus du bureau (section about).

Tableau `obj_tableau_blanc` (cadre chromé, surface blanche, rebord à lèvre, 3 feutres et
une brosse) et son écriture `obj_tableau_blanc_ecriture`, objet enfant fait d'une seule
primitive dont les triangles sont rangés dans l'ordre du tracé (`pf_anim = "ecriture"`,
règle 24) : le site la fait apparaître trait après trait. L'écriture ne contient ni mot
ni lettre : titre et lignes en vagues, cases cochées, pyramide à 3 étages.
Points de caméra `cam_about` et `cible_about` (règle 20).
L'aperçu montre aussi A01 à A05, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, sin, sqrt
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (ajouter_objet, aretes_vives, assembler, biseauter, cellules, collection,
                    collection_propre, dans_une, doublons, extras, faces_contre, lisser,
                    nouveau, ouvrir_blend, pave, primitives, r6, retirer, triangles_objet,
                    uv_bake, verifier_budget)

ETAPE = "A06"
BUDGET = 3000
PRIMITIVES_MAX = 6                              # tableau 5, écriture 1
PRIMITIVES_AVANT = 48                           # A01 à A05
APPELS_MAX = 100                                # pièce entière (règle 18)
EMISSION = {"ecran": 0.0}                       # `ecran` éteint (A14)

# --- Tableau (repère de la pièce, règle 17 ; mur gauche en x = 0) ---------------------
ORIGINE = Vector((0.0, 2.3, 1.785))             # milieu du bas du rebord, contre le mur
CADRE_Y, CADRE_Z, CADRE_X = (1.70, 2.90), (1.80, 2.46), 0.02
PROFIL = 0.02                                   # largeur du profilé du cadre
BISEAU, SEGMENTS = 0.003, 2                     # petite pièce (règle 19)
SURFACE_X = 0.012                               # face avant de la surface blanche
SURFACE = ((0.0, SURFACE_X), (CADRE_Y[0] + PROFIL, CADRE_Y[1] - PROFIL),
           (CADRE_Z[0] + PROFIL, CADRE_Z[1] - PROFIL))
# Rebord : plaque sous le cadre, lèvre à l'avant.
REBORD = ((0.0, 0.065), (2.0, 2.6), (1.785, CADRE_Z[0]))
LEVRE_X, LEVRE_HAUT = 0.060, 1.808
# Lèvre de 0,005 m : deux biseaux de 0,003 m s'y chevaucheraient. Son contour reçoit un
# biseau plus fin, taillé dans une seconde passe.
BISEAU_LEVRE = 0.0015
# Feutres couchés sur le rebord, parallèles au mur ; capuchon côté y le plus petit.
FEUTRE_AXE_X, FEUTRE_RAYON, FEUTRE_COTES = 0.040, 0.007, 12
CAPUCHON_RAYON, CAPUCHON_LONG = 0.0078, 0.035   # le feutre repose sur son capuchon
FEUTRES = (((2.06, 2.18), 2), ((2.20, 2.32), 3), ((2.34, 2.46), 4))  # index de matériau
# Brosse : semelle en `blanc_meuble` posée sur le rebord, dos en `ecran`.
BROSSE = ((0.024, 0.054), (2.48, 2.57), (CADRE_Z[0], 1.828))
SEMELLE_HAUT = 0.004
CLES = ["chrome", "blanc_meuble", "ecran", "accent", "plante"]

# --- Écriture (plan x = ECRITURE_X, tournée vers x positif) ---------------------------
ECRITURE_X = 0.013                              # 0,001 m devant la surface
TRAIT = 0.008                                   # largeur des rubans
SEG_DEMI_ONDE = 8                               # segments par demi-onde des vagues
RAYON_MIN = 0.006                               # rayon de courbure minimal des vagues
ECART_MIN = 0.003                               # jeu minimal entre deux traits
MARGE_CADRE = 0.03                              # jeu minimal entre l'écriture et le cadre
# Titre : 3 mots (largeur, demi-ondes), centrés en z = TITRE_Z.
TITRE_Z, TITRE_DEBUT, TITRE_ESPACE, TITRE_AMPLITUDE = 2.355, 1.79, 0.035, 0.010
TITRE_MOTS = ((0.140, 5), (0.085, 3), (0.095, 3))
# Soulignement : légère courbe vers le haut.
SOULIGNE_Z, SOULIGNE_Y, SOULIGNE_BOMBE, SOULIGNE_SEGMENTS = 2.314, (1.785, 2.185), 0.002, 24
# Lignes de la liste : case, coche, puis 2 ou 3 mots à partir de MOTS_DEBUT.
LIGNES_Z = (2.225, 2.115, 2.005)
CASE_Y = (1.79, 1.84)                           # case carrée de 0,05 m (axe du trait)
COCHE = ((0.013, 0.002), (0.021, -0.008), (0.036, 0.012))  # depuis (CASE_Y[0], ligne)
MOTS_DEBUT, MOTS_ESPACE, MOTS_AMPLITUDE = 1.875, 0.03, 0.0055
LIGNES_MOTS = (((0.12, 6), (0.07, 3), (0.15, 7)),
               ((0.16, 8), (0.13, 6)),
               ((0.09, 4), (0.14, 7), (0.08, 4)))
# Pyramide à 3 étages : contour, puis séparations de haut en bas.
PYRAMIDE_BASE_Y, PYRAMIDE_BASE_Z, PYRAMIDE_SOMMET = (2.46, 2.82), 1.94, (2.64, 2.34)
SEPARATIONS_Z = (2.20, 2.07)
ECART_SEPARATION = 0.006                        # jeu au contour (0,004 m au moins)

# --- Contrôles de placement ------------------------------------------------------------
BOITE_A06 = ((0.0, 0.065), (1.70, 2.90), (1.785, 2.46))
ETAGERE = ((1.5, 3.1), (1.28, 1.74))            # bande (y, z) réservée à A09

# --- Point de caméra (règles 16 et 20) ------------------------------------------------
CAMERAS = {"cam_about": (1.45, 2.3, 2.12), "cible_about": (SURFACE_X, 2.3, 2.12)}

# Aperçu : A01 à A05.
CONTEXTE = [ASSETS / "export" / f"a0{n}.glb" for n in range(1, 6)]


# --- Tableau ----------------------------------------------------------------------------

def cle_point(co):
    return (round(co.x, 6), round(co.y, 6), round(co.z, 6))


def ordonner(bm):
    """Recopie la pièce avec ses sommets et ses faces dans un ordre fixe (coordonnées).

    `bmesh.ops.bevel` ne rend pas toujours ses faces dans le même ordre (constaté sur les
    coins de la lèvre, après la seconde passe) : sans ce tri, le .glb change d'un
    lancement à l'autre. Les UV sont refaites par `assembler`.
    """
    neuf = nouveau()
    sommets = {v: neuf.verts.new(v.co) for v in sorted(bm.verts, key=lambda v: cle_point(v.co))}

    def cle_face(f):
        cles = sorted(cle_point(v.co) for v in f.verts)
        return (f.material_index, cles)

    for f in sorted(bm.faces, key=cle_face):
        vs = list(f.verts)
        k = min(range(len(vs)), key=lambda i: cle_point(vs[i].co))
        neuve = neuf.faces.new([sommets[v] for v in vs[k:] + vs[:k]])
        neuve.material_index = f.material_index
        neuve.smooth = f.smooth
    for arete in bm.edges:
        if not arete.smooth:
            commune = neuf.edges.get([sommets[v] for v in arete.verts])
            if commune is not None:
                commune.smooth = False
    bm.free()
    return neuf


def cadre(o):
    """Cadre chromé : grille de cellules sans la fenêtre de la surface ; faces contre le
    mur, la surface et le rebord retirées. Les arêtes des faces contre le mur et la
    surface ne sont pas biseautées ; l'arête avant du bas l'est sur toute sa longueur,
    rebord compris : un biseau qui s'arrêterait au-dessus du rebord y ouvrirait une fente.
    """
    (y0, y1), (z0, z1) = CADRE_Y, CADRE_Z
    grille = ((0.0, SURFACE_X, CADRE_X),
              (y0, y0 + PROFIL, REBORD[1][0], REBORD[1][1], y1 - PROFIL, y1),
              (z0, z0 + PROFIL, z1 - PROFIL, z1))
    pleines = {(i, j, k) for i in range(2) for j in range(5) for k in range(3)
               if not (1 <= j <= 3 and k == 1)}
    sans_biseau = lambda p: p.x < 0 or dans_une(SURFACE)(p)        # noqa: E731
    cachees = lambda p: p.x < 0 or dans_une(SURFACE, REBORD)(p)    # noqa: E731
    bm = nouveau()
    cellules(bm, grille, pleines, o, 0)
    biseauter(bm, BISEAU, SEGMENTS, aretes_vives(bm, faces_contre(bm, o, sans_biseau)))
    retirer(bm, faces_contre(bm, o, cachees))
    return ordonner(bm)


def appui_cadre():
    """Boîte où le dessous plat du cadre (biseau déduit) repose sur le rebord."""
    return ((0.0, r6(CADRE_X - BISEAU)), CADRE_Y, (CADRE_Z[0], CADRE_Z[0] + PROFIL))


def rails():
    """Les 4 montants du cadre, en boîtes ((x0, x1), (y0, y1), (z0, z1))."""
    (y0, y1), (z0, z1) = CADRE_Y, CADRE_Z
    x = (0.0, CADRE_X)
    return (x, (y0, y0 + PROFIL), (z0, z1)), (x, (y1 - PROFIL, y1), (z0, z1)), \
           (x, (y0, y1), (z0, z0 + PROFIL)), (x, (y0, y1), (z1 - PROFIL, z1))


def surface(o):
    """Surface blanche : seule sa face avant (x = SURFACE_X) est visible."""
    cachees = lambda p: p.x < 0 or dans_une(*rails())(p)            # noqa: E731
    return pave(SURFACE, o, index_mat=1, cachees=cachees)


def rebord(o):
    """Rebord chromé en L : plaque sous le cadre et lèvre avant.

    Passe 1 (BISEAU) : arêtes de la plaque (avant du bas, bas des bouts) et arêtes
    verticales avant des bouts, sur toute leur hauteur. Passe 2 (BISEAU_LEVRE) : contour
    du dessus de la lèvre et arêtes verticales arrière de la lèvre ; à 0,003 m, leurs
    biseaux chevaucheraient ceux de la passe 1 sur la lèvre de 0,005 m. Le haut des bouts
    n'est pas biseauté : ce biseau s'arrêterait sous le cadre, au-dessus d'une face
    retirée, et y ouvrirait une fente. Le dessus n'est retiré que sous l'appui du cadre
    (x < 0,017) : la bande sous le biseau du cadre reste pleine.
    """
    (x0, x1), (y0, y1), (z0, z1) = REBORD
    grille = ((x0, r6(CADRE_X - BISEAU), LEVRE_X, x1), (y0, y1), (z0, z1, LEVRE_HAUT))
    pleines = {(0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 0, 1)}
    cachees = lambda p: p.x < 0 or dans_une(appui_cadre())(p)       # noqa: E731
    bm = nouveau()
    cellules(bm, grille, pleines, o, 0)

    def ext(arete):
        return [v.co + o for v in arete.verts]

    def passe_1(arete):
        p, q = ext(arete)
        verticale_avant = (abs(p.x - x1) < 1e-6 and abs(q.x - x1) < 1e-6
                           and abs(p.y - q.y) < 1e-6 and abs(p.z - q.z) > 1e-6)
        return min(p.z, q.z) < z1 - 1e-6 or verticale_avant

    def passe_2(arete):
        p, q = ext(arete)
        if abs(p.z - LEVRE_HAUT) < 1e-6 and abs(q.z - LEVRE_HAUT) < 1e-6:
            return True                                    # contour du dessus de la lèvre
        bout = abs(p.y - q.y) < 1e-6 and min(abs(p.y - y0), abs(p.y - y1)) < 1e-6
        arriere = abs(p.x - LEVRE_X) < 1e-6 and abs(q.x - LEVRE_X) < 1e-6
        return bout and arriere

    biseauter(bm, BISEAU, SEGMENTS,
              [a for a in aretes_vives(bm, faces_contre(bm, o, cachees)) if passe_1(a)])
    biseauter(bm, BISEAU_LEVRE, SEGMENTS,
              [a for a in aretes_vives(bm, faces_contre(bm, o, cachees)) if passe_2(a)])
    retirer(bm, faces_contre(bm, o, cachees))
    return ordonner(bm)


def feutre(y0, y1, index_mat, o):
    """Feutre couché le long de Y : corps de FEUTRE_RAYON, capuchon un peu plus large du
    côté y0 (marche plate entre les deux) ; un sommet de chaque cercle en bas, posé sur
    le rebord. Côtés lissés, bouts plats."""
    zc = REBORD[2][1] + CAPUCHON_RAYON
    anneaux_def = ((y0, CAPUCHON_RAYON), (y0 + CAPUCHON_LONG, CAPUCHON_RAYON),
                   (y0 + CAPUCHON_LONG, FEUTRE_RAYON), (y1, FEUTRE_RAYON))
    bm = nouveau()
    n = FEUTRE_COTES
    anneaux = []
    for y, r in anneaux_def:
        anneau = []
        for k in range(n):
            a = -pi / 2 + 2 * pi * k / n
            p = Vector((r6(FEUTRE_AXE_X + r * cos(a)), r6(y),
                        r6(zc + r * sin(a))))
            anneau.append(bm.verts.new(p - o))
        anneaux.append(anneau)
    for bas, haut in zip(anneaux, anneaux[1:]):
        for k in range(n):
            m = (k + 1) % n
            bm.faces.new((bas[k], haut[k], haut[m], bas[m])).material_index = index_mat
    bm.faces.new(anneaux[0]).material_index = index_mat                 # bout y0 (-y)
    bm.faces.new(anneaux[-1][::-1]).material_index = index_mat          # bout y1 (+y)
    lisser(bm, 40.0)
    return bm


def brosse(o):
    """Brosse : semelle en `blanc_meuble` et dos en `ecran`, biseau de 0,003 m."""
    (x0, x1), (y0, y1), (z0, z1) = BROSSE
    zs = r6(z0 + SEMELLE_HAUT)
    semelle = ((x0, x1), (y0, y1), (z0, zs))
    dos = ((x0, x1), (y0, y1), (zs, z1))
    pieces = [pave(semelle, o, index_mat=1, biseau=BISEAU, segments=SEGMENTS,
                   cachees=dans_une(REBORD, dos)),
              pave(dos, o, index_mat=2, biseau=BISEAU, segments=SEGMENTS,
                   cachees=dans_une(semelle))]
    # `bmesh.ops.bevel` donne aux faces du biseau l'index de matériau 0 : on remet celui
    # de la pièce (semelle 1, dos 2).
    for bm, index_mat in zip(pieces, (1, 2)):
        for face in bm.faces:
            face.material_index = index_mat
    return [ordonner(bm) for bm in pieces]


def tableau(col):
    """`obj_tableau_blanc` : cadre, surface, rebord, 3 feutres, brosse (5 matériaux)."""
    o = ORIGINE
    pieces = [cadre(o), surface(o), rebord(o)]
    pieces += [feutre(y0, y1, m, o) for (y0, y1), m in FEUTRES]
    pieces += brosse(o)
    zc = REBORD[2][1] + CAPUCHON_RAYON
    print(f"obj_tableau_blanc : cadre y {CADRE_Y}, z {CADRE_Z}, x de 0 à {CADRE_X} ; surface "
          f"y {SURFACE[1]}, z {SURFACE[2]}, face avant en x = {SURFACE_X}")
    print(f"  feutres : axe x = {FEUTRE_AXE_X}, z = {zc:.4f} ; rayon {FEUTRE_RAYON} m, capuchon "
          f"{CAPUCHON_RAYON} m sur {CAPUCHON_LONG} m ; bas du capuchon à z = "
          f"{zc - CAPUCHON_RAYON:.4f}, bas du corps à z = {zc - FEUTRE_RAYON:.4f}")
    obj = assembler("obj_tableau_blanc", pieces, o, CLES, col, EMISSION)
    extras(obj, pf_section="about")
    return obj


# --- Écriture ----------------------------------------------------------------------------

def vague(y0, largeur, demi_ondes, amplitude, zc):
    """Mot en vague : z = zc + A sin(pi m t), de y0 à y0 + largeur ; adoucie (sinus)."""
    n = demi_ondes * SEG_DEMI_ONDE
    return [(r6(y0 + largeur * k / n), r6(zc + amplitude * sin(pi * demi_ondes * k / n)))
            for k in range(n + 1)]


def rayon_vague(largeur, demi_ondes, amplitude):
    """Plus petit rayon de courbure de la vague (au sommet d'une demi-onde)."""
    w = largeur / demi_ondes
    return (w / pi) ** 2 / amplitude


def mots(y0, defs, espace, amplitude, zc):
    """Suite de mots en vagues sur une ligne ; renvoie [(points, fin)]."""
    res, y = [], y0
    for largeur, demi_ondes in defs:
        if rayon_vague(largeur, demi_ondes, amplitude) < RAYON_MIN:
            raise RuntimeError("ERREUR : vague trop serrée, le ruban se replierait")
        res.append(vague(y, largeur, demi_ondes, amplitude, zc))
        y = r6(y + largeur + espace)
    return res


def bout_separation(z, cote):
    """y de l'extrémité d'une séparation : le coin du ruban le plus proche du côté de la
    pyramide reste à TRAIT / 2 + ECART_SEPARATION de l'axe de ce côté."""
    (b0, b1), bz, (sy, sz) = PYRAMIDE_BASE_Y, PYRAMIDE_BASE_Z, PYRAMIDE_SOMMET
    h = TRAIT / 2
    a = Vector((b0 if cote < 0 else b1, bz))
    d = (Vector((sy, sz)) - a).normalized()
    n = Vector((d.y, -d.x)) if cote < 0 else Vector((-d.y, d.x))     # vers l'intérieur
    # Coin (y, z + h) : (y - a.y) n.x + (z + h - a.z) n.y = h + écart.
    return r6(a.x + (h + ECART_SEPARATION - (z + h - a.y) * n.y) / n.x)


def traits():
    """Les traits dans l'ordre du tracé : [(nom, points (y, z), fermé)]."""
    res = []
    for k, pts in enumerate(mots(TITRE_DEBUT, TITRE_MOTS, TITRE_ESPACE, TITRE_AMPLITUDE,
                                 TITRE_Z), 1):
        res.append((f"titre, mot {k}", pts, False))
    (u0, u1), n = SOULIGNE_Y, SOULIGNE_SEGMENTS
    res.append(("soulignement",
                [(r6(u0 + (u1 - u0) * k / n), r6(SOULIGNE_Z + SOULIGNE_BOMBE * sin(pi * k / n)))
                 for k in range(n + 1)], False))
    for ligne, (zc, defs) in enumerate(zip(LIGNES_Z, LIGNES_MOTS), 1):
        c0, c1 = CASE_Y
        d = (c1 - c0) / 2
        # Case : départ en haut à gauche, comme une main (gauche, bas, droite, haut).
        case = [(c0, r6(zc + d)), (c0, r6(zc - d)), (c1, r6(zc - d)), (c1, r6(zc + d))]
        res.append((f"ligne {ligne}, case", case, True))
        res.append((f"ligne {ligne}, coche",
                    [(r6(c0 + u), r6(zc + v)) for u, v in COCHE], False))
        for k, pts in enumerate(mots(MOTS_DEBUT, defs, MOTS_ESPACE, MOTS_AMPLITUDE, zc), 1):
            res.append((f"ligne {ligne}, mot {k}", pts, False))
    (b0, b1), bz = PYRAMIDE_BASE_Y, PYRAMIDE_BASE_Z
    res.append(("pyramide, contour", [PYRAMIDE_SOMMET, (b0, bz), (b1, bz)], True))
    for z in SEPARATIONS_Z:
        res.append((f"pyramide, séparation z = {z}",
                    [(bout_separation(z, -1), z), (bout_separation(z, 1), z)], False))
    return res


def decalages(points, ferme):
    """Points du ruban de chaque côté de la ligne (droite, gauche), raccords en onglet."""
    n, h = len(points), TRAIT / 2
    P = [Vector(p) for p in points]
    res = []
    for k in range(n):
        if not ferme and k in (0, n - 1):
            t = (P[1] - P[0]) if k == 0 else (P[-1] - P[-2])
            t.normalize()
            m, longueur = Vector((-t.y, t.x)), 1.0
        else:
            t1 = (P[k] - P[k - 1]).normalized()
            t2 = (P[(k + 1) % n] - P[k]).normalized()
            n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
            m = (n1 + n2).normalized()
            longueur = 1.0 / m.dot(n1)
        res.append(((r6(P[k].x - m.x * h * longueur), r6(P[k].y - m.y * h * longueur)),
                    (r6(P[k].x + m.x * h * longueur), r6(P[k].y + m.y * h * longueur))))
    return res


def triangles_ruban(points, ferme):
    """Triangles (y, z) du ruban, dans l'ordre du tracé, sens trigonométrique (normale
    vers x positif). Par segment : (d0, d1, g0) puis (g0, d1, g1) ; chaque triangle a
    une arête commune avec le précédent."""
    dec = decalages(points, ferme)
    n = len(dec)
    res = []
    for k in range(n if ferme else n - 1):
        (d0, g0), (d1, g1) = dec[k], dec[(k + 1) % n]
        res += [(d0, d1, g0), (g0, d1, g1)]
    return res


def aire2(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def couper(poly, a, b):
    """Garde la partie de `poly` à gauche de a -> b (Sutherland-Hodgman)."""
    res = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        cp, cq = aire2(a, b, p), aire2(a, b, q)
        if cp >= 0:
            res.append(p)
        if (cp >= 0) != (cq >= 0):
            t = cp / (cp - cq)
            res.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return res


def aire_commune(t1, t2):
    """Aire commune de deux triangles (y, z) dans le sens trigonométrique."""
    poly = list(t1)
    for i in range(3):
        poly = couper(poly, t2[i], t2[(i + 1) % 3])
        if len(poly) < 3:
            return 0.0
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1]
                   - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2


def dist_point_segment(p, a, b):
    ab = (b[0] - a[0], b[1] - a[1])
    t = ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / (ab[0] ** 2 + ab[1] ** 2)
    t = min(1.0, max(0.0, t))
    return sqrt((a[0] + t * ab[0] - p[0]) ** 2 + (a[1] + t * ab[1] - p[1]) ** 2)


def distance_triangles(t1, t2):
    """Distance entre deux triangles (y, z) ; 0 s'ils se touchent ou se recouvrent."""
    if aire_commune(t1, t2) > 0.0:
        return 0.0
    for i in range(3):
        a, b = t1[i], t1[(i + 1) % 3]
        for j in range(3):
            c, d = t2[j], t2[(j + 1) % 3]
            if (aire2(a, b, c) > 0) != (aire2(a, b, d) > 0) and \
               (aire2(c, d, a) > 0) != (aire2(c, d, b) > 0):
                return 0.0
    return min([dist_point_segment(p, t2[j], t2[(j + 1) % 3]) for p in t1 for j in range(3)]
               + [dist_point_segment(p, t1[j], t1[(j + 1) % 3]) for p in t2 for j in range(3)])


def boite2(tris):
    ys = [p[0] for t in tris for p in t]
    zs = [p[1] for t in tris for p in t]
    return min(ys), max(ys), min(zs), max(zs)


def proches(b1, b2, marge):
    return b1[0] - marge <= b2[1] and b2[0] - marge <= b1[1] and \
        b1[2] - marge <= b2[3] and b2[2] - marge <= b1[3]


def verifier_ecriture(liste):
    """Contrôles 2D de l'écriture : marges au cadre, triangles valides et sans
    recouvrement, jeu entre les traits ; affiche les traits et leurs triangles."""
    tous = [t for _, tris in liste for t in tris]
    y0, y1, z0, z1 = boite2(tous)
    marges = (y0 - SURFACE[1][0], SURFACE[1][1] - y1, z0 - SURFACE[2][0], SURFACE[2][1] - z1)
    print(f"Écriture : y {y0:.4f}..{y1:.4f}, z {z0:.4f}..{z1:.4f} ; jeu au cadre le plus faible "
          f"{min(marges) * 1000:.1f} mm")
    if min(marges) < MARGE_CADRE - 1e-9:
        raise RuntimeError(f"ERREUR : écriture à moins de {MARGE_CADRE} m du cadre")
    if min(aire2(*t) for t in tous) <= 1e-10:
        raise RuntimeError("ERREUR : triangle d'écriture retourné ou aplati")
    recouvre = 0
    for _, tris in liste:
        bs = [boite2([t]) for t in tris]
        for i in range(len(tris)):
            for j in range(i + 1, len(tris)):
                if proches(bs[i], bs[j], 0.0) and aire_commune(tris[i], tris[j]) > 1e-12:
                    recouvre += 1
    print(f"  triangles qui se recouvrent au sein d'un trait : {recouvre}")
    if recouvre:
        raise RuntimeError("ERREUR : des triangles de l'écriture se recouvrent")
    jeu, paire = 1.0, None
    boites = [boite2(tris) for _, tris in liste]
    for a in range(len(liste)):
        for b in range(a + 1, len(liste)):
            if not proches(boites[a], boites[b], 0.01):
                continue
            ba = [boite2([t]) for t in liste[a][1]]
            bb = [boite2([t]) for t in liste[b][1]]
            for i, ti in enumerate(liste[a][1]):
                for j, tj in enumerate(liste[b][1]):
                    if proches(ba[i], bb[j], 0.01):
                        d = distance_triangles(ti, tj)
                        if d < jeu:
                            jeu, paire = d, (liste[a][0], liste[b][0])
    print(f"  jeu le plus faible entre deux traits : {jeu * 1000:.2f} mm ({paire[0]} / {paire[1]})")
    if jeu < ECART_MIN - 1e-9:
        raise RuntimeError(f"ERREUR : deux traits à moins de {ECART_MIN} m l'un de l'autre")
    # La coche reste dans sa case, les séparations à 0,004 m au moins du contour.
    for nom_a, nom_b in [(f"ligne {k}, case", f"ligne {k}, coche") for k in (1, 2, 3)] + \
            [("pyramide, contour", f"pyramide, séparation z = {z}") for z in SEPARATIONS_Z]:
        ta, tb = dict(liste)[nom_a], dict(liste)[nom_b]
        d = min(distance_triangles(p, q) for p in ta for q in tb)
        print(f"  {nom_b} / {nom_a} : jeu {d * 1000:.2f} mm")
        if d < 0.004 - 1e-9:
            raise RuntimeError(f"ERREUR : {nom_b} à moins de 0,004 m de {nom_a}")
    hauts = {nom: boite2(tris) for nom, tris in liste}
    titre = max(b[3] - b[2] for n, b in hauts.items() if n.startswith("titre"))
    ligne = max(b[3] - b[2] for n, b in hauts.items() if ", mot" in n and n.startswith("ligne"))
    print(f"  hauteur des mots : titre {titre * 1000:.1f} mm, lignes {ligne * 1000:.1f} mm")
    if titre <= ligne:
        raise RuntimeError("ERREUR : le titre n'est pas plus haut que les lignes")


def ecriture(parent, col):
    """`obj_tableau_blanc_ecriture` : rubans plats, triangles dans l'ordre du tracé."""
    o = ORIGINE
    liste = [(nom, triangles_ruban(pts, ferme)) for nom, pts, ferme in traits()]
    verifier_ecriture(liste)
    bm = nouveau()
    sommets = {}
    premier = 0
    print("  traits, dans l'ordre du tracé (premier et dernier triangle) :")
    for nom, tris in liste:
        sommets.clear()                    # chaque trait a ses propres sommets
        for t in tris:
            vs = []
            for y, z in t:
                if (y, z) not in sommets:
                    sommets[(y, z)] = bm.verts.new(Vector((ECRITURE_X, y, z)) - o)
                vs.append(sommets[(y, z)])
            bm.faces.new(vs)
        print(f"    {nom:<30} {premier:>4} .. {premier + len(tris) - 1:>4} ({len(tris)})")
        premier += len(tris)
    obj = assembler("obj_tableau_blanc_ecriture", [bm], Vector((0.0, 0.0, 0.0)), ["ecran"],
                    col, EMISSION)
    obj.parent = parent                    # parent sans rotation
    obj.location = o - parent.location     # position locale nulle
    extras(obj, pf_anim="ecriture")
    return obj


# --- Points de caméra et contrôles ---------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_about` et `cible_about` (règle 20), sans rotation."""
    for nom, position in CAMERAS.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def verifier_placement(*objets):
    """Tout tient dans BOITE_A06 ; la bande de l'étagère reste vide."""
    bpy.context.view_layer.update()
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        dedans = all(a - 1e-6 <= lo and hi <= b + 1e-6
                     for (a, b), lo, hi in zip(BOITE_A06, mini, maxi))
        etagere = sum(1 for p in pts if ETAGERE[0][0] < p.y < ETAGERE[0][1]
                      and ETAGERE[1][0] < p.z < ETAGERE[1][1])
        print(f"Placement : {obj.name:<28} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : "
              f"{'dedans' if dedans else 'DEHORS'} ; sommets dans la bande de l'étagère : "
              f"{etagere}")
        if not dedans or etagere:
            raise RuntimeError(f"ERREUR : {obj.name} sort de sa boîte ou entre dans l'étagère")


def main():
    blend = ASSETS / "blend" / "a06_tableau_blanc.blend"
    ouvrir_blend(blend)

    objets = collection("OBJETS")
    cameras = collection("CAMERAS")
    col = collection_propre("A06_TABLEAU_BLANC", objets)
    col_cam = collection_propre("A06_TABLEAU_BLANC_CAMERAS", cameras)

    tableau_ = tableau(col)
    ecriture_ = ecriture(tableau_, col)
    points_camera(col_cam)

    maillages = sorted(col.all_objects, key=lambda o: o.name)
    for obj in maillages + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_placement(tableau_, ecriture_)

    verifier_budget(col, BUDGET, nom=ETAPE)
    total_prim = 0
    for obj in maillages:
        n = primitives(obj)
        total_prim += n
        print(f"  {obj.name:<28} {triangles_objet(obj):>5} triangles, {n} primitive(s)")
    print(f"Primitives (appels de dessin) A06 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX or primitives(ecriture_) != 1:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX}) ou "
                           "écriture en plusieurs primitives")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A05) + {total_prim} (A06) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children:
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<22} {obj.type:<5} parent {parent:<12} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a06.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A06_TABLEAU_BLANC, {len(col_cam.all_objects)} dans A06_TABLEAU_BLANC_CAMERAS et "
          f"{len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a06.glb", [objets, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
