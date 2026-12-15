"""A05 : objets cliquables du bureau, posés sur le plateau d'A03.

Lampe-lanterne `obj_lampe` (section lamp : bascule jour et nuit, sans caméra, règle 23),
mug `obj_mug` (section contact) et carnet de croquis ouvert `obj_carnet` (section
drawing), dont la page `obj_carnet_page` tourne autour de la reliure (`pf_anim = "page"`,
règle 22). Points de caméra `cam_contact`, `cam_drawing` et leurs cibles (règle 20).
L'aperçu montre aussi A01 à A04, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import atan2, cos, pi, radians, sin, sqrt
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (ajouter_objet, assembler, collection, collection_propre, dans_une,
                    doublons, extras, lisser, nouveau, ouvrir_blend, pave, primitives, r6,
                    triangles_objet, uv_bake, verifier_budget)

ETAPE = "A05"
BUDGET = 6000
PRIMITIVES_MAX = 11                             # lampe 3, mug 3, carnet 3, page 2
PRIMITIVES_AVANT = 37                           # A01 à A04
APPELS_MAX = 100                                # pièce entière (règle 18)
# Émission : `led` garde la valeur d'A01 (matériau partagé) ; `ecran` éteint (A14).
EMISSION = {"led": 0.1, "ecran": 0.0}
PLATEAU_Z = 0.75                                # dessus du plateau d'A03

# --- Lampe-lanterne (repère de la pièce, règle 17) -----------------------------------
ORIGINE_LAMPE = Vector((0.15, 3.0, PLATEAU_Z))  # axe vertical de la lanterne
SOCLE_COTE, SOCLE_Z = 0.12, (PLATEAU_Z, 0.765)
MONTANT_COTE, CARRE_MONTANTS, MONTANTS_Z = 0.01, 0.11, (0.765, 0.915)
CORPS_COTE = 0.084                              # corps lumineux, même hauteur
TRAVERSE_COTE, TRAVERSE_Z = 0.006, 0.84         # haut et profondeur ; centre en z
PLAQUE_COTE, PLAQUE_Z = 0.13, (0.915, 0.927)
PYRAMIDE_COTES, PYRAMIDE_Z = (0.09, 0.04), (0.927, 0.950)
BISEAU_LAMPE, SEGMENTS_LAMPE = 0.003, 2         # socle et plaque du toit
BISEAU_MONTANT, SEGMENTS_MONTANT = 0.001, 1     # arêtes verticales des montants
ANSE_SOMMET, ANSE_SECTION = 1.0, 0.005          # anse : demi-anneau dans le plan x = 0,15
ANSE_RAYON = 0.016                              # rayon de l'axe du demi-anneau
ANSE_ARC, ANSE_COTES = 12, 8                    # segments du demi-cercle, côtés de la section

# --- Mug ------------------------------------------------------------------------------
ORIGINE_MUG = Vector((0.50, 2.985, PLATEAU_Z))
MUG_RAYON, MUG_PAROI, MUG_HAUT = 0.04, 0.004, 0.845
MUG_COTES = 24
BORD_SEGMENTS = 4                               # bord adouci : demi-cercle de 4 segments
CAFE_Z = 0.828
# Anse : boucle en C dans le plan x = 0,50, côté y positif.
ANSE_MUG_Z = (0.772, 0.825)                     # bas et haut de l'anse
ANSE_MUG_Y_MAX = 3.057
ANSE_MUG_LARGE, ANSE_MUG_EPAIS = 0.012, 0.008   # section : en x, et dans le plan de la boucle
ANSE_MUG_CHANFREIN = 0.0015                     # coins de la section coupés
ANSE_MUG_ENTREE = 0.002                         # profondeur des bouts dans la paroi
ANSE_MUG_ARC = 12

# --- Carnet de croquis ----------------------------------------------------------------
ORIGINE_CARNET = Vector((0.52, 2.75, PLATEAU_Z))
COUVERTURE = ((0.42, 0.62), (2.61, 2.89), (PLATEAU_Z, 0.753))
BISEAU_COUVERTURE, SEGMENTS_COUVERTURE = 0.001, 1
BLOC_GAUCHE = ((0.424, 0.616), (2.615, 2.7485), (0.753, 0.761))
BLOC_DROIT = ((0.424, 0.616), (2.7515, 2.885), (0.753, 0.761))
PIVOT_PAGE = Vector((0.52, 2.75, 0.763))        # sur la reliure (règle 22)
PAGE = ((0.426, 0.614), (2.7515, 2.883), (0.7625, 0.7635))
RELIEF = 0.0005                                 # dessins en relief
MARGE_DESSIN = 0.01                             # des bords de la page
TRAIT, TRAIT_FORT = 0.002, 0.0025               # largeur des traits (arêtes, contours)
ECHELLE_CDT = 1000.0                            # triangulation calculée en millimètres
SOUDURE = 1e-6                                  # sommets du dessus soudés à 1 µm près

# Dessin 1 (bloc de gauche) : la pièce du Studio en isométrique, unité = côté de la pièce.
ISO_ECHELLE = 0.055                             # mètres par côté de pièce dans le dessin
ISO_MUR, ISO_DALLE, ISO_HAUT = 0.1, 0.08, 0.72  # épaisseurs et hauteur, exagérées
# Dessin 2 (bloc de droite) : raquette de tennis.
RAQUETTE_TAMIS = (0.030, 0.040)                 # demi-axes (largeur, hauteur)
RAQUETTE_CENTRE_V = 0.028
RAQUETTE_SEGMENTS = 32
RAQUETTE_CORDES = (-0.015, 0.0, 0.015)          # cordes verticales (u) et horizontales (v)
RAQUETTE_GORGE = 50.0                           # angle (degrés) du départ de la gorge
RAQUETTE_MANCHE = (0.0045, -0.030, -0.080)      # demi-largeur, haut, bas du manche
# Dessin 3 (recto de la page) : cube en fil de fer (deux carrés décalés).
CUBE_COTE, CUBE_DECALAGE = 0.055, (0.025, 0.020)
# Dessin 4 (verso de la page) : ballon de basket.
BALLON_RAYON, BALLON_SEGMENTS = 0.038, 36
BALLON_COUTURE = (0.065, 0.047)                 # centre (u) et rayon des coutures courbes
COUTURE_SEGMENTS = 10

# --- Places réservées par A04 (x, y) --------------------------------------------------
PLACES = {"lampe": ((0.04, 0.26), (2.92, 3.08)), "mug et carnet": ((0.34, 0.66), (2.60, 3.06))}

# --- Points de caméra (règles 16, 20 et 23 : pas de caméra pour lamp) ----------------
CAMERAS = {"cam_contact": (1.0, 2.75, 1.1), "cible_contact": (0.50, 2.985, 0.7975),
           "cam_drawing": (0.90, 2.75, 1.20), "cible_drawing": (0.52, 2.75, 0.763)}

# Aperçu : la pièce, le pilier et la fenêtre, le bureau et la chaise, le poste.
CONTEXTE = [ASSETS / "export" / n for n in ("a01.glb", "a02.glb", "a03.glb", "a04.glb")]


def boite_centree(cx, cy, cote, z):
    """Boîte carrée ((x0, x1), (y0, y1), (z0, z1)) de côté `cote`, centrée en (cx, cy)."""
    d = cote / 2
    return ((r6(cx - d), r6(cx + d)), (r6(cy - d), r6(cy + d)), z)


# --- Lampe ------------------------------------------------------------------------------

def tube(bm, chemin, section, index_mat, origine):
    """Tube ouvert le long d'un chemin du plan x = constante.

    `chemin` : points (x, y, z) de la pièce (sommets exprimés par rapport à `origine`) ;
    `section` : points (a, b) de la section, dans le sens trigonométrique, a le long de X
    et b le long de la normale du chemin dans le plan YZ.
    Faces tournées vers l'extérieur ; bouts ouverts (posés contre une autre pièce).
    """
    anneaux = []
    for k, p in enumerate(chemin):
        avant = chemin[max(k - 1, 0)]
        apres = chemin[min(k + 1, len(chemin) - 1)]
        t = (Vector(apres) - Vector(avant)).normalized()
        n = Vector((0.0, t.z, -t.y))                # normale du chemin, dans le plan YZ
        anneaux.append([bm.verts.new(Vector(p) + Vector((a, 0.0, 0.0)) + n * b - origine)
                        for a, b in section])
    m = len(section)
    for bas, haut in zip(anneaux, anneaux[1:]):
        for i in range(m):
            j = (i + 1) % m
            bm.faces.new((bas[i], bas[j], haut[j], haut[i])).material_index = index_mat
    return bm


def anse_lampe(o):
    """Demi-anneau chromé posé sur le dessus du toit, sommet à ANSE_SOMMET."""
    r = ANSE_SECTION / 2
    zc = ANSE_SOMMET - r - ANSE_RAYON                # centre du demi-cercle
    x, y = ORIGINE_LAMPE.x, ORIGINE_LAMPE.y
    z0 = PYRAMIDE_Z[1]
    chemin = [(x, y - ANSE_RAYON, z0)]
    for k in range(ANSE_ARC + 1):
        a = pi - pi * k / ANSE_ARC
        chemin.append((x, y + ANSE_RAYON * cos(a), zc + ANSE_RAYON * sin(a)))
    chemin.append((x, y + ANSE_RAYON, z0))
    chemin = [tuple(r6(c) for c in p) for p in chemin]
    # Un sommet de la section vers l'extérieur du demi-anneau : le sommet atteint ANSE_SOMMET.
    section = [(r6(r * cos(2 * pi * i / ANSE_COTES)),
                r6(r * sin(2 * pi * i / ANSE_COTES))) for i in range(ANSE_COTES)]
    bm = tube(nouveau(), chemin, section, 2, o)
    lisser(bm, 50.0)                                 # octogone et arc : lissés
    haut_dessus = PYRAMIDE_COTES[1] / 2
    if ANSE_RAYON + r > haut_dessus:
        raise RuntimeError("ERREUR : les pieds de l'anse sortent du dessus du toit")
    print(f"  anse : pieds en y = {y - ANSE_RAYON:.3f} et {y + ANSE_RAYON:.3f} (section "
          f"{ANSE_SECTION} m) sur le dessus du toit (y de {y - haut_dessus:.3f} à "
          f"{y + haut_dessus:.3f}, z = {z0}), sommet à z = {zc + ANSE_RAYON + r:.4f}")
    return bm


def pyramide(o):
    """Tronc de pyramide du toit ; sa base, posée sur la plaque, n'existe pas."""
    bm = nouveau()
    (b, h), (z0, z1) = PYRAMIDE_COTES, PYRAMIDE_Z

    def carre(cote, z):
        d = cote / 2
        return [bm.verts.new(Vector((r6(ORIGINE_LAMPE.x + sx * d),
                                     r6(ORIGINE_LAMPE.y + sy * d), z)) - o)
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    bas, haut = carre(b, z0), carre(h, z1)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bas[i], bas[j], haut[j], haut[i]))
    bm.faces.new(haut)
    return bm


def lampe(col):
    """`obj_lampe` : lanterne carrée en noyer, corps lumineux en `led`, anse chromée."""
    o = ORIGINE_LAMPE
    cx, cy = o.x, o.y
    socle = boite_centree(cx, cy, SOCLE_COTE, SOCLE_Z)
    plaque = boite_centree(cx, cy, PLAQUE_COTE, PLAQUE_Z)
    corps = boite_centree(cx, cy, CORPS_COTE, MONTANTS_Z)
    d = (CARRE_MONTANTS - MONTANT_COTE) / 2          # de l'axe au centre d'un montant
    montants = [boite_centree(cx + sx * d, cy + sy * d, MONTANT_COTE, MONTANTS_Z)
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    zt = (r6(TRAVERSE_Z - TRAVERSE_COTE / 2), r6(TRAVERSE_Z + TRAVERSE_COTE / 2))
    entre = (r6(-d + MONTANT_COTE / 2), r6(d - MONTANT_COTE / 2))  # entre deux montants
    traverses = []
    for s in (-1, 1):
        pres = (r6(s * d - TRAVERSE_COTE / 2), r6(s * d + TRAVERSE_COTE / 2))
        traverses.append(((r6(cx + entre[0]), r6(cx + entre[1])),
                          (r6(cy + pres[0]), r6(cy + pres[1])), zt))   # faces y
        traverses.append(((r6(cx + pres[0]), r6(cx + pres[1])),
                          (r6(cy + entre[0]), r6(cy + entre[1])), zt))  # faces x
    pieces = [
        pave(socle, o, biseau=BISEAU_LAMPE, segments=SEGMENTS_LAMPE,
             cachees=lambda p: p.z < PLATEAU_Z),
        pave(plaque, o, biseau=BISEAU_LAMPE, segments=SEGMENTS_LAMPE),
        pave(corps, o, index_mat=1, cachees=dans_une(socle, plaque)),
        pyramide(o),
        anse_lampe(o),
    ]
    pieces += [pave(m, o, biseau=BISEAU_MONTANT, segments=SEGMENTS_MONTANT,
                    cachees=dans_une(socle, plaque)) for m in montants]
    pieces += [pave(t, o, cachees=dans_une(*montants)) for t in traverses]
    # Jeux : corps / montants et corps / traverses (aucun contact).
    jeu_montant = (CARRE_MONTANTS / 2 - MONTANT_COTE) - CORPS_COTE / 2
    jeu_traverse = (d - TRAVERSE_COTE / 2) - CORPS_COTE / 2
    if min(jeu_montant, jeu_traverse) <= 0:
        raise RuntimeError("ERREUR : le corps lumineux touche un montant ou une traverse")
    print(f"obj_lampe : socle {SOCLE_COTE} m, montants {MONTANT_COTE} m (carré de "
          f"{CARRE_MONTANTS} m), corps {CORPS_COTE} m ; jeu corps/montants "
          f"{jeu_montant * 1000:.1f} mm, corps/traverses {jeu_traverse * 1000:.1f} mm")
    obj = assembler("obj_lampe", pieces, o, ["noyer", "led", "chrome"], col, EMISSION)
    extras(obj, pf_section="lamp")
    return obj


# --- Mug --------------------------------------------------------------------------------

def profil_mug():
    """Profil (rayon, z, index de matériau de la bande suivante), de l'extérieur du bas
    jusqu'au café ; le bord supérieur est un demi-cercle de BORD_SEGMENTS segments."""
    r_ext, r_int = MUG_RAYON, MUG_RAYON - MUG_PAROI
    rb, zb = MUG_PAROI / 2, MUG_HAUT - MUG_PAROI / 2   # centre et rayon du bord arrondi
    points = [(r_ext, PLATEAU_Z, 0)]
    for k in range(BORD_SEGMENTS + 1):
        a = pi * k / BORD_SEGMENTS
        # Moitié extérieure du bord en `plante`, moitié intérieure en `tapis`.
        points.append((r_ext - rb + rb * cos(a), zb + rb * sin(a),
                       0 if k < BORD_SEGMENTS / 2 else 1))
    points.append((r_int, CAFE_Z, 2))
    return [(r6(r), r6(z), m) for r, z, m in points]


def corps_mug(o):
    """Paroi tournée sur 24 côtés, bord adouci, et café ; ni fond ni dessous."""
    bm = nouveau()
    profil = profil_mug()
    anneaux = []
    for r, z, _ in profil:
        anneaux.append([bm.verts.new((r6(r * cos(2 * pi * n / MUG_COTES)),
                                      r6(r * sin(2 * pi * n / MUG_COTES)), r6(z - o.z)))
                        for n in range(MUG_COTES)])
    for k, (bas, haut) in enumerate(zip(anneaux, anneaux[1:])):
        for n in range(MUG_COTES):
            m = (n + 1) % MUG_COTES
            bm.faces.new((bas[n], bas[m], haut[m], haut[n])).material_index = profil[k][2]
    bm.faces.new(anneaux[-1]).material_index = 2      # café, à la paroi intérieure
    lisser(bm, 50.0)                                   # côtés et bord lissés ; café vif
    return bm


def anse_mug(o):
    """Boucle en C de section rectangulaire aux coins coupés, côté y positif.

    Ses deux bouts entrent de ANSE_MUG_ENTREE dans la paroi (exception voulue : traversée
    au sein du même objet) sans atteindre la paroi intérieure.
    """
    e = ANSE_MUG_EPAIS / 2
    z_haut, z_bas = ANSE_MUG_Z[1] - e, ANSE_MUG_Z[0] + e       # axe de la boucle
    rayon = (z_haut - z_bas) / 2
    zc = (z_haut + z_bas) / 2
    yc = ANSE_MUG_Y_MAX - e - rayon                            # centre du demi-cercle
    y_paroi = ORIGINE_MUG.y + MUG_RAYON                        # sommet du 24-gone en +y
    y_bout = r6(y_paroi - ANSE_MUG_ENTREE)
    if yc < y_paroi:
        raise RuntimeError("ERREUR : le demi-cercle de l'anse entre dans la paroi")
    x = ORIGINE_MUG.x
    chemin = [(x, y_bout, z_haut)]
    for k in range(ANSE_MUG_ARC + 1):
        a = pi / 2 - pi * k / ANSE_MUG_ARC
        chemin.append((x, yc + rayon * cos(a), zc + rayon * sin(a)))
    chemin.append((x, y_bout, z_bas))
    chemin = [tuple(r6(c) for c in p) for p in chemin]
    a, c = ANSE_MUG_LARGE / 2, ANSE_MUG_CHANFREIN
    section = [(a, -e + c), (a, e - c), (a - c, e), (-a + c, e),
               (-a, e - c), (-a, -e + c), (-a + c, -e), (a - c, -e)]
    bm = tube(nouveau(), chemin, [(r6(u), r6(v)) for u, v in section], 0, o)
    lisser(bm, 50.0)                                           # chanfreins à 45° : lissés
    # Paroi aux bords de la section (x = ±a) : le 24-gone a un sommet en +y ; à ±a, on est
    # sur la face voisine, un peu en retrait (corde).
    pas = 2 * pi / MUG_COTES
    r_int = MUG_RAYON - MUG_PAROI
    y_ext_bord = ORIGINE_MUG.y + MUG_RAYON - a / sin(pas) * (1 - cos(pas))
    y_int_axe = ORIGINE_MUG.y + r_int
    if not (y_int_axe < y_bout < y_ext_bord):
        raise RuntimeError("ERREUR : les bouts de l'anse ne sont pas dans la paroi")
    print(f"obj_mug : rayon {MUG_RAYON} m, paroi {MUG_PAROI} m, {MUG_COTES} côtés, café à "
          f"z = {CAFE_Z} ; anse : axe de rayon {rayon:.4f} m centré en y = {yc:.4f}, "
          f"z = {zc:.4f}, y maximal {yc + rayon + e:.4f}, z de {z_bas - e:.4f} à {z_haut + e:.4f}")
    print(f"  bouts de l'anse en y = {y_bout:.4f} : paroi extérieure en y = {y_paroi:.4f} "
          f"(axe) et {y_ext_bord:.5f} (bords x = ±{a}), paroi intérieure en y = "
          f"{y_int_axe:.4f} (axe) ; entrée de {(y_ext_bord - y_bout) * 1000:.2f} à "
          f"{ANSE_MUG_ENTREE * 1000:.1f} mm, {(y_bout - y_int_axe) * 1000:.1f} mm avant "
          "l'intérieur")
    return bm


def mug(col):
    """`obj_mug` : extérieur en `plante`, intérieur en `tapis`, café en `noyer`."""
    o = ORIGINE_MUG
    obj = assembler("obj_mug", [corps_mug(o), anse_mug(o)], o, ["plante", "tapis", "noyer"],
                    col, EMISSION)
    extras(obj, pf_section="contact")
    return obj


# --- Dessins en relief -------------------------------------------------------------------

def segment(a, b, largeur):
    """Rectangle d'un trait droit de a à b (points (u, v))."""
    d = Vector(b) - Vector(a)
    n = Vector((-d.y, d.x)).normalized() * (largeur / 2)
    a, b = Vector(a), Vector(b)
    return [a - n, b - n, b + n, a + n]


def pastille(c, largeur, cotes=8):
    """Bout arrondi d'un trait : octogone de diamètre `largeur`."""
    r = largeur / 2 / cos(pi / cotes)                 # octogone circonscrit au cercle
    return [Vector((c[0] + r * cos(2 * pi * (k + 0.5) / cotes),
                    c[1] + r * sin(2 * pi * (k + 0.5) / cotes))) for k in range(cotes)]


def droites(lignes, largeur):
    """Traits droits à bouts arrondis : une pastille par extrémité distincte."""
    polys, bouts = [], {}
    for a, b in lignes:
        polys.append(segment(a, b, largeur))
        for p in (a, b):
            bouts[(round(p[0], 7), round(p[1], 7))] = p
    polys += [pastille(p, largeur) for _, p in sorted(bouts.items())]
    return polys


def ruban(points, largeur, ferme):
    """Trait le long d'une ligne brisée (raccords en onglet) : un quadrilatère par
    segment, sans recouvrement entre eux."""
    n = len(points)
    h = largeur / 2
    P = [Vector(p) for p in points]
    decal = []
    for k in range(n):
        if not ferme and k == 0:
            t = (P[1] - P[0]).normalized()
            m, l = Vector((-t.y, t.x)), 1.0
        elif not ferme and k == n - 1:
            t = (P[-1] - P[-2]).normalized()
            m, l = Vector((-t.y, t.x)), 1.0
        else:
            t1 = (P[k] - P[k - 1]).normalized()
            t2 = (P[(k + 1) % n] - P[k]).normalized()
            n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
            m = (n1 + n2).normalized()
            l = 1.0 / m.dot(n1)
        decal.append((P[k] - m * h * l, P[k] + m * h * l))
    polys = []
    for k in range(n if ferme else n - 1):
        (a0, a1), (b0, b1) = decal[k], decal[(k + 1) % n]
        polys.append([a0, b0, b1, a1])
    return polys


def union(polygones):
    """Union des polygones (u, v) : triangles sans recouvrement, sens trigonométrique.

    Triangulation de Delaunay contrainte complète (calculée en millimètres), dont on
    garde les triangles contenus dans au moins un polygone : chaque point du dessin n'est
    couvert qu'une fois, même là où deux traits se croisent. Les triangles aplatis sont
    gardés ici (les retirer ouvrirait de faux bords) ; `relief` les nettoie.
    """
    sommets, faces = [], []
    for poly in polygones:
        debut = len(sommets)
        sommets += [Vector((r6(p[0]) * ECHELLE_CDT, r6(p[1]) * ECHELLE_CDT)) for p in poly]
        aire = sum(poly[i][0] * poly[(i + 1) % len(poly)][1]
                   - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        idx = list(range(debut, len(sommets)))
        faces.append(idx if aire > 0 else idx[::-1])
    co, _, tris, _, _, origines = delaunay_2d_cdt(sommets, [], faces, 0, 1e-6)
    pts = [Vector((c.x / ECHELLE_CDT, c.y / ECHELLE_CDT)) for c in co]
    gardes = []
    for tri, orig in zip(tris, origines):
        if orig:
            a, b, c = (pts[i] for i in tri)
            gardes.append(tuple(tri) if (b - a).cross(c - a) >= 0 else (tri[0], tri[2], tri[1]))
    return pts, gardes


def relief(polygones, repere, origine, index_mat):
    """Dessin en relief de RELIEF : dessus et flancs ; le dessous, plaqué sur la page,
    n'existe pas. `repere` (4 x 4) envoie (u, v, w) dans le repère de la pièce, avec un
    déterminant positif (faces tournées vers l'extérieur). Comme dans `cellules`, chaque
    sommet est le point de la pièce moins `origine` : le pied du dessin tombe exactement
    sur la face de la feuille, taillée par `pave`.

    Le dessus est nettoyé avant de tirer les flancs : sommets soudés à SOUDURE près,
    géométrie dégénérée dissoute, puis triangulation « beauty ». Les flancs suivent les
    arêtes du dessus qui n'ont qu'une face : le contour exact de l'union.
    """
    if repere.to_3x3().determinant() <= 0:
        raise RuntimeError("ERREUR : repère de dessin inversé")
    pts, tris = union(polygones)
    bm = nouveau()
    table = {}
    for tri in tris:
        vs = []
        for i in tri:
            if i not in table:
                table[i] = bm.verts.new((pts[i].x, pts[i].y, RELIEF))
            vs.append(table[i])
        if len(set(vs)) == 3 and bm.faces.get(vs) is None:
            bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=SOUDURE)
    bmesh.ops.dissolve_degenerate(bm, dist=SOUDURE, edges=list(bm.edges))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY",
                          ngon_method="BEAUTY")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.verts.index_update()
    bord = []
    for face in list(bm.faces):
        for boucle in face.loops:
            if len(boucle.edge.link_faces) == 1:          # intérieur à gauche de a -> b
                bord.append((boucle.vert, boucle.link_loop_next.vert))
    bas = {}
    for a, b in bord:
        for v in (a, b):
            if v not in bas:
                bas[v] = bm.verts.new((v.co.x, v.co.y, 0.0))
        bm.faces.new((bas[a], bas[b], b, a))
    etendue = []
    for v in bm.verts:
        p = repere @ v.co
        etendue.append(p)
        v.co = p - origine
    for f in bm.faces:
        f.material_index = index_mat
    return bm, etendue


def centrer(polygones):
    """Recentre les polygones sur l'origine (milieu de leur boîte)."""
    tous = [p for poly in polygones for p in poly]
    cu = (min(p[0] for p in tous) + max(p[0] for p in tous)) / 2
    cv = (min(p[1] for p in tous) + max(p[1] for p in tous)) / 2
    return [[Vector((p[0] - cu, p[1] - cv)) for p in poly] for poly in polygones]


def dessin_piece():
    """La pièce du Studio en isométrique : dalle épaisse et deux murs, contour et arêtes."""
    c30 = cos(radians(30))

    def iso(x, y, z):
        return (r6((x + y) * c30 * ISO_ECHELLE), r6(((y - x) * 0.5 + z) * ISO_ECHELLE))

    w, t, h = ISO_MUR, ISO_DALLE, ISO_HAUT
    contour = [((-w, 0, -t), (1, 0, -t)), ((1, 0, -t), (1, 1 + w, -t)),       # dessous
               ((-w, 0, -t), (-w, 0, h)), ((1, 1 + w, -t), (1, 1 + w, h)),    # côtés
               ((-w, 0, h), (-w, 1 + w, h)), ((-w, 1 + w, h), (1, 1 + w, h)),  # dessus
               ((-w, 0, h), (0, 0, h)), ((1, 1, h), (1, 1 + w, h))]           # bouts des murs
    aretes = [((-w, 0, 0), (1, 0, 0)), ((1, 0, 0), (1, 1 + w, 0)),            # bord de la dalle
              ((1, 0, -t), (1, 0, 0)),                                         # coin avant
              ((0, 0, 0), (0, 0, h)), ((1, 1, 0), (1, 1, h)), ((0, 1, 0), (0, 1, h)),
              ((0, 0, 0), (0, 1, 0)), ((0, 1, 0), (1, 1, 0)),                  # pieds des murs
              ((0, 0, h), (0, 1, h)), ((0, 1, h), (1, 1, h))]                  # arêtes du haut
    polys = droites([(iso(*a), iso(*b)) for a, b in contour], TRAIT_FORT)
    polys += droites([(iso(*a), iso(*b)) for a, b in aretes], TRAIT)
    return centrer(polys)


def ellipse(cu, cv, au, av, n):
    """Points d'une ellipse (sens trigonométrique), le premier en bas."""
    return [(r6(cu + au * cos(-pi / 2 + 2 * pi * k / n)),
             r6(cv + av * sin(-pi / 2 + 2 * pi * k / n))) for k in range(n)]


def dessin_raquette():
    """Raquette de tennis : tamis, 3 + 3 cordes, gorge et manche."""
    au, av = RAQUETTE_TAMIS
    cv = RAQUETTE_CENTRE_V
    polys = ruban(ellipse(0.0, cv, au, av, RAQUETTE_SEGMENTS), TRAIT_FORT, True)
    cordes = []
    for d in RAQUETTE_CORDES:
        # Cordes arrêtées sur l'axe du tamis : elles se raccordent à son trait.
        dv = av * sqrt(1 - (d / au) ** 2)
        cordes.append(((d, r6(cv - dv)), (d, r6(cv + dv))))
        du = au * sqrt(1 - (d / av) ** 2)
        cordes.append(((r6(-du), r6(cv + d)), (r6(du), r6(cv + d))))
    polys += [segment(a, b, TRAIT) for a, b in cordes]
    g = radians(RAQUETTE_GORGE)
    hm, haut, bas = RAQUETTE_MANCHE
    for s in (-1, 1):
        depart = (r6(s * au * sin(g)), r6(cv - av * cos(g)))
        polys += droites([(depart, (s * hm, haut))], TRAIT)
    manche = [(-hm, haut), (hm, haut), (hm, bas), (-hm, bas)]
    polys += droites([(manche[k], manche[(k + 1) % 4]) for k in range(4)], TRAIT)
    return centrer(polys)


def dessin_cube():
    """Cube en fil de fer : carré avant, carré arrière décalé, 4 arêtes de profondeur."""
    a = CUBE_COTE
    du, dv = CUBE_DECALAGE
    avant = [(0, 0), (a, 0), (a, a), (0, a)]
    arriere = [(r6(u + du), r6(v + dv)) for u, v in avant]
    lignes = [(avant[k], avant[(k + 1) % 4]) for k in range(4)]
    lignes += [(arriere[k], arriere[(k + 1) % 4]) for k in range(4)]
    lignes += [(avant[k], arriere[k]) for k in range(4)]
    return centrer(droites(lignes, TRAIT))


def dessin_ballon():
    """Ballon de basket : cercle, deux lignes en croix, deux coutures courbes."""
    R = BALLON_RAYON
    polys = ruban(ellipse(0.0, 0.0, R, R, BALLON_SEGMENTS), TRAIT_FORT, True)
    polys += [segment((0.0, -R), (0.0, R), TRAIT), segment((-R, 0.0), (R, 0.0), TRAIT)]
    d, r = BALLON_COUTURE
    x = (d * d + R * R - r * r) / (2 * d)             # croisement couture / cercle
    a0 = atan2(sqrt(R * R - x * x), x - d)            # vu du centre de la couture
    for s in (-1, 1):
        pts = []
        for k in range(COUTURE_SEGMENTS + 1):
            a = a0 + (2 * pi - 2 * a0) * k / COUTURE_SEGMENTS
            pts.append((r6(s * (d + r * cos(a))), r6(r * sin(a))))
        polys += ruban(pts, TRAIT, False)
    return polys


def repere_dessus(centre, z):
    """(u, v, w) -> repère de la pièce : dessin posé sur une face tournée vers le haut, lu
    depuis la chaise (haut du dessin vers x négatif, droite vers y positif)."""
    return Matrix(((0.0, -1.0, 0.0, centre[0]),
                   (1.0, 0.0, 0.0, centre[1]),
                   (0.0, 0.0, 1.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def repere_dessous(centre, z):
    """(u, v, w) -> repère de la pièce : dessin sous la page posée à droite, qui se lit à
    l'endroit depuis la chaise une fois la page tournée de 180° autour de la reliure."""
    return Matrix(((0.0, -1.0, 0.0, centre[0]),
                   (-1.0, 0.0, 0.0, centre[1]),
                   (0.0, 0.0, -1.0, z),
                   (0.0, 0.0, 0.0, 1.0)))


def centre_dessus(boite):
    (x0, x1), (y0, y1), _ = boite
    return (r6((x0 + x1) / 2), r6((y0 + y1) / 2))


def verifier_marges(nom, etendue, boite):
    """Le dessin reste à MARGE_DESSIN au moins des bords de sa page."""
    (x0, x1), (y0, y1), _ = boite
    xs = [p.x for p in etendue]
    ys = [p.y for p in etendue]
    marges = (min(xs) - x0, x1 - max(xs), min(ys) - y0, y1 - max(ys))
    print(f"  {nom} : x {min(xs):.4f}..{max(xs):.4f}, y {min(ys):.4f}..{max(ys):.4f} ; "
          f"marge la plus faible {min(marges) * 1000:.1f} mm")
    if min(marges) < MARGE_DESSIN - 1e-9:
        raise RuntimeError(f"ERREUR : {nom} à moins de {MARGE_DESSIN} m du bord de sa page")


def carnet(col):
    """`obj_carnet` : couverture en noyer, deux blocs de pages, deux dessins en relief."""
    o = ORIGINE_CARNET
    pieces = [pave(COUVERTURE, o, biseau=BISEAU_COUVERTURE, segments=SEGMENTS_COUVERTURE,
                   cachees=lambda p: p.z < PLATEAU_Z)]
    for bloc in (BLOC_GAUCHE, BLOC_DROIT):
        pieces.append(pave(bloc, o, index_mat=1, cachees=dans_une(COUVERTURE)))
    z = BLOC_GAUCHE[2][1]
    print("obj_carnet : dessins (repère de la pièce)")
    for nom, polys, bloc in (("la pièce du Studio", dessin_piece(), BLOC_GAUCHE),
                             ("la raquette", dessin_raquette(), BLOC_DROIT)):
        bm, etendue = relief(polys, repere_dessus(centre_dessus(bloc), z), o, 2)
        verifier_marges(nom, etendue, bloc)
        pieces.append(bm)
    obj = assembler("obj_carnet", pieces, o, ["noyer", "blanc_meuble", "ecran"], col, EMISSION)
    extras(obj, pf_section="drawing")
    return obj


def page(parent, col):
    """`obj_carnet_page` : feuille posée à droite, cube au recto, ballon au verso.

    Origine sur la reliure ; elle tourne autour de son axe X local (règle 22).
    """
    o = PIVOT_PAGE
    (_, _), (_, _), (z0, z1) = PAGE
    centre = centre_dessus(PAGE)
    pieces = [pave(PAGE, o)]
    print("obj_carnet_page : dessins, page posée à droite (repère de la pièce)")
    for nom, polys, repere in (("le cube (recto)", dessin_cube(), repere_dessus(centre, z1)),
                               ("le ballon (verso)", dessin_ballon(),
                                repere_dessous(centre, z0))):
        bm, etendue = relief(polys, repere, o, 1)
        verifier_marges(nom, etendue, PAGE)
        pieces.append(bm)
    obj = assembler("obj_carnet_page", pieces, Vector((0.0, 0.0, 0.0)),
                    ["blanc_meuble", "ecran"], col, EMISSION)
    obj.parent = parent                    # parent sans rotation : axe X local = axe X
    obj.location = o - parent.location
    extras(obj, pf_anim="page")
    jeu = (z0 - RELIEF) - (BLOC_DROIT[2][1] + RELIEF)
    print(f"  pivot {tuple(round(v, 4) for v in o)} ; feuille z de {z0} à {z1} ; jeu entre "
          f"les dessins de la page et ceux des blocs : {jeu * 1000:.2f} mm")
    if jeu < RELIEF - 1e-9:
        raise RuntimeError("ERREUR : la page est trop près des dessins des blocs")
    return obj


# --- Points de caméra et contrôles ---------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_<section>` et `cible_<section>` (règle 20), sans rotation."""
    for nom, position in CAMERAS.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def sommets_monde(obj, angle_page=0.0):
    """Sommets de l'objet dans la pièce ; la page peut être tournée de `angle_page`."""
    m = obj.matrix_world
    if angle_page:
        pivot = m.translation.copy()
        m = (Matrix.Translation(pivot) @ Matrix.Rotation(radians(angle_page), 4, "X")
             @ Matrix.Translation(-pivot) @ m)
    return [m @ v.co for v in obj.data.vertices]


def verifier_places(lampe_, mug_, carnet_, page_):
    """Chaque objet tient dans sa place réservée ; aucun sommet sous le plateau."""
    bpy.context.view_layer.update()                       # matrices monde à jour
    cas = (("lampe", "lampe", sommets_monde(lampe_)),
           ("mug", "mug et carnet", sommets_monde(mug_)),
           ("carnet", "mug et carnet", sommets_monde(carnet_)),
           ("page à 0°", "mug et carnet", sommets_monde(page_)),
           ("page à 90°", "mug et carnet", sommets_monde(page_, 90.0)),
           ("page à 180°", "mug et carnet", sommets_monde(page_, 180.0)))
    for nom, place, pts in cas:
        (x0, x1), (y0, y1) = PLACES[place]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        dedans = x0 <= mini[0] and maxi[0] <= x1 and y0 <= mini[1] and maxi[1] <= y1
        print(f"Place « {place} » : {nom:<12} x {mini[0]:.4f}..{maxi[0]:.4f}, "
              f"y {mini[1]:.4f}..{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : "
              f"{'dedans' if dedans else 'DEHORS'}")
        if not dedans or mini[2] < PLATEAU_Z - 1e-6:
            raise RuntimeError(f"ERREUR : {nom} sort de sa place ou passe sous le plateau")


def main():
    blend = ASSETS / "blend" / "a05_objets_bureau.blend"
    ouvrir_blend(blend)

    objets = collection("OBJETS")
    cameras = collection("CAMERAS")
    col = collection_propre("A05_OBJETS_BUREAU", objets)
    col_cam = collection_propre("A05_OBJETS_BUREAU_CAMERAS", cameras)

    lampe_ = lampe(col)
    mug_ = mug(col)
    carnet_ = carnet(col)
    page_ = page(carnet_, col)
    points_camera(col_cam)

    maillages = sorted(col.all_objects, key=lambda o: o.name)
    for obj in maillages + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_places(lampe_, mug_, carnet_, page_)

    verifier_budget(col, BUDGET, nom=ETAPE)
    total_prim = 0
    for obj in maillages:
        n = primitives(obj)
        total_prim += n
        print(f"  {obj.name:<18} {triangles_objet(obj):>5} triangles, {n} primitive(s)")
    print(f"Primitives (appels de dessin) A05 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A04) + {total_prim} (A05) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children:
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<22} {obj.type:<5} parent {parent:<12} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a05.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A05_OBJETS_BUREAU, {len(col_cam.all_objects)} dans A05_OBJETS_BUREAU_CAMERAS et "
          f"{len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a05.glb", [objets, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
