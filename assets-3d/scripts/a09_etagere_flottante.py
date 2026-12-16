"""A09 : étagère flottante en noyer sur le mur gauche, entre l'écran et le tableau blanc.

Décor sans interaction (ni `pf_section`, ni `pf_anim`, ni point de caméra), en un seul objet
`deco_etagere` pour limiter les appels de dessin : planche en noyer biseautée, trait de LED
dessous, 5 livres debout, 3 livres couchés empilés, vase noir à col étroit, et un pothos
dans un pot blanc, dont les tiges retombent à gauche de l'écran. Les feuilles en cœur sont
de petits volumes fermés, pliés le long de leur nervure : elles se voient des deux côtés
sans matériau double face. Le halo de la LED sur le mur sera fait par le bake (A14).
L'aperçu montre aussi A01 à A08, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, radians, sin, tan
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (COUCHE_ROT, DEBOUT_ROT, assembler, collection, collection_propre, dans,
                    doublons, extras, lisser, livre, nouveau, ordonner, ouvrir_blend, pave,
                    primitives, r6, tour, triangles_objet, uv_bake, verifier_budget)

ETAPE = "A09"
BUDGET = 10000
VISEE = 6000                                    # triangles visés (prompt)
PRIMITIVES_MAX = 5                              # un objet, 5 matériaux
PRIMITIVES_AVANT = 75                           # A01 à A08
APPELS_MAX = 100                                # pièce entière (règle 18)
EMISSION = {"led": 0.1, "ecran": 0.0}           # LED comme A04, A05 et A08 ; `ecran` éteint
CLES = ["noyer", "led", "plante", "blanc_meuble", "ecran"]
NOYER, LED, PLANTE, BLANC, ECRAN = range(5)
INDEX = {cle: n for n, cle in enumerate(CLES)}

# --- Objet (repère de la pièce, règle 17 ; mur gauche, face intérieure en x = 0) ---------
ORIGINE = Vector((0.0, 2.30, 1.36))             # contre le mur, milieu du dessous de la planche
BOITE_A09 = ((0.0, 0.25), (1.60, 2.90), (1.00, 1.66))   # tout A09 y tient

# --- Planche et LED ------------------------------------------------------------------------
PLANCHE = ((0.0, 0.20), (1.70, 2.90), (1.36, 1.395))
DESSUS = PLANCHE[2][1]                          # 1,395 : dessus de la planche
BISEAU, SEGMENTS = 0.005, 2                     # règle 19 ; aucune fixation visible
TRAIT_LED = ((0.180, 0.198), (1.74, 2.86), (1.350, 1.360))      # face du dessus retirée

# --- Livres (fonction `livre` de la librairie) --------------------------------------------
COUV, RETRAIT_HAUT, RETRAIT_FOND = 0.006, 0.005, 0.0    # comme les livres fixes d'A08
LIVRE_BISEAU = 0.003                            # petite pièce (règle 19), 1 segment
JEU_LIVRES = 0.004                              # au moins entre deux livres debout
DEBOUT_DOS, DEBOUT_Y0 = 0.175, 2.02
DEBOUT = (                                      # (couleur, épaisseur, hauteur, profondeur)
    ("plante", 0.036, 0.215, 0.145),
    ("blanc_meuble", 0.028, 0.190, 0.135),
    ("ecran", 0.040, 0.230, 0.150),
    ("plante", 0.030, 0.200, 0.140),
    ("blanc_meuble", 0.034, 0.220, 0.145),
)
DEBOUT_FIN = 2.204                              # bout droit attendu
COUCHE_DOS = 0.180
COUCHES = (                                     # de bas en haut : (couleur, y0, y1, prof., ép.)
    ("ecran", 2.310, 2.530, 0.155, 0.034),
    ("plante", 2.325, 2.515, 0.140, 0.028),
    ("blanc_meuble", 2.335, 2.500, 0.130, 0.022),
)

# --- Vase noir (fonction `tour`) ------------------------------------------------------------
COTES = 24
VASE_AXE = (0.10, 2.71)
VASE_RAYON_MAX = 0.056
# Profil (rayon, hauteur) : extérieur conseillé, puis lèvre et intérieur creux jusqu'à un
# fond à 0,18 m ; le bas est ouvert (posé), comme les vases d'A08.
VASE = ((0.030, 0.0), (0.048, 0.03), (0.056, 0.075), (0.050, 0.12), (0.030, 0.165),
        (0.018, 0.195), (0.017, 0.215), (0.024, 0.235),
        (0.0195, 0.235), (0.0125, 0.213), (0.0125, 0.18), (0.0, 0.18))
LISSAGE = 50.0                                  # degrés : flancs lissés, lèvre nette

# --- Pothos ---------------------------------------------------------------------------------
POT_AXE = (0.10, 1.80)
# Pot légèrement évasé (0,042 m en bas, 0,058 m en haut, 0,105 m), lèvre arrondie, paroi de
# 0,004 m environ ; terre en `noyer` 0,010 m sous le bord. Bas ouvert (posé).
POT = ((0.042, 0.0), (0.0575, 0.101), (0.0565, 0.105), (0.0535, 0.105), (0.0525, 0.095),
       (0.0, 0.095))
POT_MATIERES = [BLANC, BLANC, BLANC, BLANC, NOYER]
TERRE = r6(DESSUS + POT[-1][1])                 # 1,490
# Tiges : points de passage (x, y, z) du prompt ; décalage permis : 0,02 m au plus.
TIGES = (
    ((0.10, 1.775, 1.490), (0.10, 1.735, 1.535), (0.10, 1.685, 1.495), (0.105, 1.655, 1.33),
     (0.10, 1.645, 1.18), (0.105, 1.655, 1.02)),
    ((0.12, 1.780, 1.490), (0.135, 1.742, 1.530), (0.155, 1.690, 1.485), (0.165, 1.662, 1.36),
     (0.165, 1.652, 1.24), (0.160, 1.658, 1.13)),
    ((0.08, 1.780, 1.490), (0.065, 1.742, 1.530), (0.050, 1.688, 1.490), (0.045, 1.655, 1.36),
     (0.048, 1.640, 1.22), (0.050, 1.645, 1.10)),
    ((0.125, 1.80, 1.490), (0.165, 1.79, 1.525), (0.212, 1.78, 1.470), (0.228, 1.775, 1.385),
     (0.226, 1.772, 1.335)),
)
TIGE_DECALAGE = ((0.0, 0.0, 0.0),) * 4          # aucun décalage nécessaire
TIGE_RAYONS = (0.003, 0.002)                    # au départ, au bout
TIGE_COTES = 6
TIGE_PAS = 0.015                                # un anneau tous les 1,5 cm
TIGE_ENFONCE = 0.006                            # la tige entre dans la terre
CR_PAS = 24                                     # points par segment de Catmull-Rom

# Feuilles en cœur : contour d'un côté (u le long de la nervure, de la base à la pointe ;
# v sur le côté), en fraction de la longueur ; échancrure en (0, 0), pointe en (1, 0).
CONTOUR = ((-0.08, 0.17), (0.10, 0.36), (0.42, 0.33), (0.74, 0.17))
NERVURE = (0.0, 0.05, 0.25, 0.58, 0.84, 1.0)    # points de la nervure (u), un de plus
EPAISSEUR = 0.001
PLI = radians(12.0)                             # côtés repliés vers l'arrière
NORMALE = Vector((0.85, -0.40, 0.35)).normalized()      # face tournée vers la pièce
LONGUEUR = (0.052, 0.036)                       # près du pot, au bout des tiges
FEUILLE_PAS = 0.042                             # une feuille tous les 0,042 m
FEUILLE_DEBUT = 0.040                           # première feuille, depuis le départ de la tige
FEUILLE_FIN = 0.012                             # dernière feuille avant le bout
INCLINAISON = (32.0, 38.0, 44.0)                # degrés, côté de la tige (cycle)
VRILLE = (-9.0, -3.0, 3.0, 9.0)                 # rotation de la face autour de la nervure
DEVANT_TIGE = 0.0012                            # jeu entre la tige et la face arrière
COUCHE_COTE = 0.0045                            # feuilles de gauche un peu plus en avant
ATTACHE = 0.015                                 # contact permis avec sa tige (± en abscisse)
# Variantes essayées dans l'ordre si une feuille touche quelque chose : (côté inversé,
# inclinaison ajoutée, facteur de longueur).
# Au-delà de 90°, la feuille remonte (arceau au-dessus du pot).
VARIANTES = ((False, 0.0, 1.0), (False, 18.0, 1.0), (False, 0.0, 0.8), (True, 0.0, 1.0),
             (False, 18.0, 0.75), (True, 18.0, 0.8), (False, 45.0, 0.8), (True, 45.0, 0.8),
             (False, 70.0, 0.75), (True, 70.0, 0.75), (False, 100.0, 0.7), (True, 100.0, 0.7))
# Touffe au-dessus du pot : candidates (azimut, élévation en degrés, distance à l'axe,
# hauteur au-dessus de la terre), en deux couronnes alternées ; les TOUFFE_MAX premières
# qui ne touchent rien sont gardées.
TOUFFE = tuple(c for k in range(8) for c in (
    (10.0 + 45.0 * k, 70.0, 0.008, 0.012), (32.5 + 45.0 * k, 46.0, 0.022, 0.010)))
TOUFFE_MAX, TOUFFE_L = 10, 0.042
TOUFFE_VARIANTES = ((0.0, 1.0), (12.0, 0.9), (-12.0, 0.9), (0.0, 0.8))
# obj_ecran d'A04 (boîte lue dans a04.glb) : aucune feuille n'y entre.
ECRAN_ZONE = ((0.06, 0.28), (1.699, 2.50), (0.75, 1.255))

# Aperçu : A01 à A08.
CONTEXTE = [ASSETS / "export" / f"a0{n}.glb" for n in range(1, 9)]

AXE_X, AXE_Z = Vector((1, 0, 0)), Vector((0, 0, 1))


# --- Géométrie brute : listes de sommets et de faces, avant le bmesh --------------------

def vers_bmesh(sommets, faces, idx, lissage):
    """bmesh à partir de sommets (repère de l'objet) et de faces (indices)."""
    bm = nouveau()
    vs = [bm.verts.new(tuple(r6(c) for c in p)) for p in sommets]
    for f in faces:
        bm.faces.new([vs[i] for i in f]).material_index = idx
    lisser(bm, lissage)
    return bm


def triangles_bm(bm):
    return sum(len(f.verts) - 2 for f in bm.faces)


def arbre(morceaux):
    """BVH d'une liste de morceaux (sommets, faces)."""
    sommets, faces = [], []
    for vs, fs in morceaux:
        n = len(sommets)
        sommets += vs
        faces += [[i + n for i in f] for f in fs]
    return BVHTree.FromPolygons(sommets, faces) if faces else None


def morceau_bm(bm):
    bm.verts.index_update()
    return [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]


# --- Planche, LED, livres, vase, pot -------------------------------------------------------

def planche(o):
    """Planche en `noyer`, face contre le mur retirée, biseau sur les autres arêtes."""
    contre_mur = lambda p: p.x < PLANCHE[0][0]  # noqa: E731
    return ordonner(pave(PLANCHE, o, index_mat=NOYER, biseau=BISEAU, segments=SEGMENTS,
                         cachees=contre_mur))


def trait_led(o):
    """Trait de LED sous la planche ; sa face du dessus, contre la planche, est retirée."""
    return pave(TRAIT_LED, o, index_mat=LED, cachees=lambda p: dans(p, PLANCHE))


def couvrir(bm, idx):
    """Faces du biseau d'un livre : `biseauter` ne passe pas de matériau à
    `bmesh.ops.bevel`, qui leur donne l'index 0 (`noyer` ici) ; elles reprennent la couleur
    de la couverture. Aucun livre n'a de `noyer`."""
    for f in bm.faces:
        if f.material_index == NOYER:
            f.material_index = idx
    return bm


def livres(o):
    """5 livres debout puis 3 couchés empilés."""
    pieces, lignes = [], []
    y = DEBOUT_Y0
    bornes = []
    for cle, ep, h, prof in DEBOUT:
        pieces.append(couvrir(livre((DEBOUT_DOS, y, DESSUS), DEBOUT_ROT, prof, ep, h, COUV,
                                    RETRAIT_HAUT, RETRAIT_FOND, LIVRE_BISEAU, INDEX[cle], BLANC,
                                    False, "h", o), INDEX[cle]))
        bornes.append((y, r6(y + ep)))
        lignes.append(f"{cle} y {y:.3f}-{y + ep:.3f} h {h} p {prof}")
        y = r6(y + ep + JEU_LIVRES)
    fin = bornes[-1][1]
    jeux = [r6(b[0] - a[1]) for a, b in zip(bornes, bornes[1:])]
    if min(jeux) < JEU_LIVRES - 1e-9 or abs(fin - DEBOUT_FIN) > 1e-9:
        raise RuntimeError(f"ERREUR : livres debout mal placés (jeux {jeux}, fin {fin})")
    print(f"Livres debout (dos en x = {DEBOUT_DOS}) : " + " ; ".join(lignes))
    print(f"  jeu minimal {min(jeux) * 1000:.1f} mm ; fin en y = {fin}")
    z = DESSUS
    lignes = []
    for cle, y0, y1, prof, ep in COUCHES:
        pieces.append(couvrir(livre((COUCHE_DOS, y1, z), COUCHE_ROT, prof, ep, r6(y1 - y0),
                                    COUV, RETRAIT_HAUT, RETRAIT_FOND, LIVRE_BISEAU, INDEX[cle],
                                    BLANC, False, "t", o), INDEX[cle]))
        lignes.append(f"{cle} y {y0:.3f}-{y1:.3f} z {z:.3f}-{z + ep:.3f} p {prof}")
        z = r6(z + ep)
    print(f"Livres couchés (dos en x = {COUCHE_DOS}) : " + " ; ".join(lignes))
    return pieces


def vase(o):
    if max(r for r, _ in VASE) > VASE_RAYON_MAX:
        raise RuntimeError("ERREUR : vase trop large")
    bm = nouveau()
    tour(bm, VASE, COTES, Vector((*VASE_AXE, DESSUS)), AXE_Z, AXE_X, ECRAN, o)
    lisser(bm, LISSAGE)
    return bm


def pot(o):
    bm = nouveau()
    tour(bm, POT, COTES, Vector((*POT_AXE, DESSUS)), AXE_Z, AXE_X, POT_MATIERES, o)
    lisser(bm, LISSAGE)
    return bm


# --- Tiges ----------------------------------------------------------------------------------

def catmull_rom(points):
    """Courbe lisse qui passe par les points (Catmull-Rom uniforme, bouts doublés), en
    polyligne dense (CR_PAS points par segment)."""
    P = [Vector(p) for p in points]
    Q = [P[0]] + P + [P[-1]]
    res = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(CR_PAS):
            t = k / CR_PAS
            res.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    res.append(P[-1])
    return res


class Tige:
    """Chemin d'une tige : polyligne dense, abscisse curviligne, points et tangentes."""

    def __init__(self, points, decalage):
        d = Vector(decalage)
        dense = catmull_rom([Vector(p) + d for p in points])
        t0 = (dense[1] - dense[0]).normalized()
        self.dense = [dense[0] - t0 * TIGE_ENFONCE] + dense
        self.s = [0.0]
        for a, b in zip(self.dense, self.dense[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.longueur = self.s[-1]
        self.depart = TIGE_ENFONCE              # abscisse du point posé sur la terre

    def point(self, s):
        s = min(max(s, 0.0), self.longueur)
        for k in range(len(self.s) - 1):
            if self.s[k + 1] >= s:
                f = (s - self.s[k]) / max(self.s[k + 1] - self.s[k], 1e-12)
                a, b = self.dense[k], self.dense[k + 1]
                return a.lerp(b, f), (b - a).normalized()
        return self.dense[-1], (self.dense[-1] - self.dense[-2]).normalized()

    def rayon(self, s):
        r0, r1 = TIGE_RAYONS
        return r0 + (r1 - r0) * s / self.longueur


def tube(tige, o):
    """Tube à TIGE_COTES côtés le long de la tige, rayon décroissant, repères transportés
    le long de la courbe ; bout fermé en pointe, départ ouvert (dans la terre).
    Renvoie (sommets, faces, abscisse de chaque face)."""
    n = max(2, round(tige.longueur / TIGE_PAS))
    abscisses = [tige.longueur * k / n for k in range(n + 1)]
    sommets, faces, s_faces = [], [], []
    u = None
    anneaux = []
    for s in abscisses:
        p, t = tige.point(s)
        if u is None:
            u = NORMALE - t * NORMALE.dot(t)
        else:
            u = u - t * u.dot(t)
        u.normalize()
        w = t.cross(u)
        r = tige.rayon(s)
        anneau = []
        for k in range(TIGE_COTES):
            a = 2 * pi * k / TIGE_COTES
            anneau.append(len(sommets))
            sommets.append(p + (u * cos(a) + w * sin(a)) * r - o)
        anneaux.append(anneau)
    for j, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
        for k in range(TIGE_COTES):
            m = (k + 1) % TIGE_COTES
            faces.append((a[k], a[m], b[m], b[k]))
            s_faces.append((abscisses[j] + abscisses[j + 1]) / 2)
    p, t = tige.point(tige.longueur)
    pointe = len(sommets)
    sommets.append(p + t * tige.rayon(tige.longueur) - o)
    for k in range(TIGE_COTES):
        m = (k + 1) % TIGE_COTES
        faces.append((anneaux[-1][k], anneaux[-1][m], pointe))
        s_faces.append(tige.longueur)
    return [Vector(tuple(r6(c) for c in v)) for v in sommets], faces, s_faces


# --- Feuilles -------------------------------------------------------------------------------

def feuille(base, axe, normale, longueur, o):
    """Feuille en cœur, petit volume fermé de EPAISSEUR, pliée le long de sa nervure.

    `axe` : de la base (échancrure) vers la pointe ; `normale` : face visible. Deux faces
    (avant, arrière) et un chant le long du contour. Renvoie (sommets, faces)."""
    a = axe.normalized()
    n = (normale - a * normale.dot(a)).normalized()
    w = n.cross(a)
    L = longueur

    def pos(u, v, cote):
        pli = -abs(v) * L * tan(PLI)
        return base + a * (u * L) + w * (v * L) + n * (pli + cote * EPAISSEUR / 2) - o

    # Points d'une face : nervure, contour gauche (v > 0), contour droit (v < 0).
    plan = [(u, 0.0) for u in NERVURE] + [(u, v) for u, v in CONTOUR] + \
           [(u, -v) for u, v in CONTOUR]
    sommets = [pos(u, v, 1) for u, v in plan] + [pos(u, v, -1) for u, v in plan]
    nb, m, k = len(plan), len(NERVURE), len(CONTOUR)
    g = list(range(m, m + k))
    d = list(range(m + k, m + 2 * k))
    avant = []
    for c in (g, d):
        tris = [(0, 1, c[0])] + [(i, i + 1, c[i], c[i - 1]) for i in range(1, k)] + \
               [(k, k + 1, c[k - 1])]
        for f in tris:
            f = f if c is g else f[::-1]       # sens trigonométrique vu de la normale
            avant.append(f)
    faces = []
    for f in avant:
        if len(f) == 4:                         # quadrilatère gauche : deux triangles
            faces += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        else:
            faces.append(f)
    faces += [tuple(i + nb for i in f[::-1]) for f in faces]
    # Chant : contour dans le sens trigonométrique, de la pointe vers la gauche.
    tour_ = [m - 1, *g[::-1], 0, *d]
    for p, q in zip(tour_, tour_[1:] + tour_[:1]):
        faces += [(p, p + nb, q + nb), (p, q + nb, q)]
    return [Vector(tuple(r6(c) for c in v)) for v in sommets], faces


def tourner(v, axe, degres):
    return Matrix.Rotation(radians(degres), 3, axe) @ v


def hors_zone(sommets, o):
    """Un sommet hors de la boîte d'A09 (marge 1 mm), contre le mur ou dans l'écran ?"""
    for v in sommets:
        p = v + o
        if not all(a + 0.001 <= c <= b - 0.001 for c, (a, b) in zip(p, BOITE_A09)):
            return True
        if all(a <= c <= b for c, (a, b) in zip(p, ECRAN_ZONE)):
            return True
    return False


def touche(morceau, arbres):
    """La feuille traverse-t-elle l'un des arbres ?"""
    t = arbre([morceau])
    return any(a is not None and t.overlap(a) for a in arbres)


def pothos(o, fixes):
    """Pot, terre, 4 tiges et leurs feuilles, touffe au-dessus du pot.

    `fixes` : morceaux (planche, LED, livres, vase) que rien ne doit traverser."""
    pot_ = pot(o)
    obstacles = fixes + [morceau_bm(pot_)]
    tiges = [Tige(p, d) for p, d in zip(TIGES, TIGE_DECALAGE)]
    tubes = [tube(t, o) for t in tiges]
    feuilles, compte, retirees, changees = [], [], 0, 0
    a_fixes = arbre(obstacles)
    # Touffe d'abord : feuilles dressées au-dessus de la terre, qui cachent le départ des
    # tiges ; les feuilles des tiges se placent ensuite autour d'elles.
    tous_tubes = arbre([(t[0], t[1]) for t in tubes])
    touffe = 0
    for azimut, elevation, rayon, hauteur in TOUFFE:
        if touffe == TOUFFE_MAX:
            break
        centre = Vector((*POT_AXE, TERRE + hauteur))
        for plus, facteur in TOUFFE_VARIANTES:
            az = radians(azimut + plus)
            radial = Vector((cos(az), sin(az), 0.0))
            el = radians(elevation)
            axe = radial * cos(el) + AXE_Z * sin(el)
            normale = NORMALE - axe * NORMALE.dot(axe)
            if normale.length < 0.2:
                normale = radial
            m = feuille(centre + radial * rayon, axe, normale, TOUFFE_L * facteur, o)
            if not hors_zone(m[0], o) and not touche(m, [a_fixes, tous_tubes,
                                                         arbre(feuilles)]):
                feuilles.append(m)
                touffe += 1
                changees += plus != 0.0 or facteur != 1.0
                break
    for n, (tige, (ts, tf, tsf)) in enumerate(zip(tiges, tubes)):
        autres = arbre([(t[0], t[1]) for k, t in enumerate(tubes) if k != n])
        k, s, poses = 0, FEUILLE_DEBUT, 0
        while s <= tige.longueur - FEUILLE_FIN:
            p, t = tige.point(s)
            frac = (s - FEUILLE_DEBUT) / max(tige.longueur - FEUILLE_FIN - FEUILLE_DEBUT, 1e-9)
            longueur0 = LONGUEUR[0] + (LONGUEUR[1] - LONGUEUR[0]) * frac
            bas = Vector((0, 0, -1))
            a0 = (bas - NORMALE * bas.dot(NORMALE)).normalized()
            w0 = NORMALE.cross(a0)
            loin = [f for f, sf in zip(tf, tsf) if abs(sf - s) > ATTACHE]
            propre = arbre([(ts, loin)])
            arbres = [a_fixes, autres, propre, arbre(feuilles)]
            cote0 = 1 if k % 2 == 0 else -1
            for essai, (inverse, plus, facteur) in enumerate(VARIANTES):
                cote = -cote0 if inverse else cote0
                angle = INCLINAISON[k % 3] + plus
                axe = tourner(a0, NORMALE, cote * angle)
                normale = tourner(NORMALE, axe, VRILLE[k % 4])
                ecart = tige.rayon(s) + DEVANT_TIGE + (COUCHE_COTE if cote < 0 else 0.0)
                base = p + NORMALE * ecart + w0 * (cote * 0.002)
                m = feuille(base, axe, normale, longueur0 * facteur, o)
                if not hors_zone(m[0], o) and not touche(m, arbres):
                    feuilles.append(m)
                    poses += 1
                    changees += essai > 0
                    break
            else:
                retirees += 1
            k += 1
            s += FEUILLE_PAS
        compte.append(poses)
    print(f"Pothos : tiges de {', '.join(f'{t.longueur:.3f}' for t in tiges)} m "
          f"(dont {TIGE_ENFONCE} m dans la terre), décalage {TIGE_DECALAGE[0]} ; feuilles "
          f"par tige {compte}, touffe {touffe} (sur {len(TOUFFE)} candidates) ; total "
          f"{len(feuilles)} ; changées {changees}, retirées {retirees}")
    pieces_tubes = [vers_bmesh(t[0], t[1], PLANTE, 70.0) for t in tubes]
    pieces_feuilles = [vers_bmesh(v, f, PLANTE, 60.0) for v, f in feuilles]
    return pot_, pieces_tubes, pieces_feuilles


# --- Objet, contrôles -----------------------------------------------------------------------

def etagere(col):
    """`deco_etagere` : planche, LED, livres, vase et pothos en un seul maillage."""
    o = ORIGINE
    planche_, led_ = planche(o), trait_led(o)
    livres_ = livres(o)
    vase_ = vase(o)
    fixes = [morceau_bm(b) for b in [planche_, led_, *livres_, vase_]]
    pot_, tubes, feuilles = pothos(o, fixes)
    parties = {
        "planche et LED": [planche_, led_],
        "livres": livres_,
        "vase": [vase_],
        "pothos": [pot_, *tubes, *feuilles],
    }
    for nom, pieces in parties.items():
        print(f"  {nom:<16} {sum(triangles_bm(b) for b in pieces):>5} triangles")
    obj = assembler("deco_etagere", [b for p in parties.values() for b in p], o, CLES, col,
                    EMISSION)
    return obj, len(feuilles)


def verifier_placement(obj):
    """Tout tient dans BOITE_A09 ; origine, rotation, extras."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mini = [min(p[i] for p in pts) for i in range(3)]
    maxi = [max(p[i] for p in pts) for i in range(3)]
    dedans = all(a - 1e-6 <= lo and hi <= b + 1e-6
                 for (a, b), lo, hi in zip(BOITE_A09, mini, maxi))
    o = obj.matrix_world.translation
    rot = tuple(round(v, 6) for v in obj.matrix_world.to_euler())
    print(f"Placement : {obj.name} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
          f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : {'dedans' if dedans else 'DEHORS'}"
          f" ; origine ({o.x:.4f}, {o.y:.4f}, {o.z:.4f}), rotation {rot} ; extras "
          f"{ {k: obj[k] for k in obj.keys() if k.startswith('pf_')} }")
    if not dedans:
        raise RuntimeError(f"ERREUR : {obj.name} sort de sa boîte")
    if any(rot) or (o - ORIGINE).length > 1e-9:
        raise RuntimeError(f"ERREUR : {obj.name} est tourné ou mal placé")


def main():
    blend = ASSETS / "blend" / "a09_etagere_flottante.blend"
    ouvrir_blend(blend)

    decor = collection("DECOR")
    col = collection_propre("A09_ETAGERE_FLOTTANTE", decor)

    obj, n_feuilles = etagere(col)
    extras(obj, pf_asset=ETAPE)
    uv_bake(obj)
    verifier_placement(obj)

    n = verifier_budget(col, BUDGET, nom=ETAPE)
    print(f"Triangles visés : moins de {VISEE} : {'oui' if n < VISEE else 'NON'}")
    p = primitives(obj)
    print(f"  {obj.name:<28} {triangles_objet(obj):>5} triangles, {p} primitive(s)")
    print(f"Primitives (appels de dessin) A09 : {p} / {PRIMITIVES_MAX}")
    if p > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {p} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + p
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A08) + {p} (A09) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")
    print(f"Feuilles : {n_feuilles}")

    contexte = importer_contexte(CONTEXTE)
    for o in sorted(contexte.all_objects, key=lambda o: o.name):
        if o.parent or o.children:
            parent = o.parent.name if o.parent else "-"
            q = o.matrix_world.translation
            print(f"  contexte {o.name:<26} {o.type:<5} parent {parent:<18} "
                  f"origine ({q.x:.4f}, {q.y:.4f}, {q.z:.4f})")
    apercu(ASSETS / "apercus" / "a09.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A09_ETAGERE_FLOTTANTE et {len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a09.glb", [decor])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
