"""A03 : bureau blanc et son caisson à 5 tiroirs, chaise ergonomique.

Posés dans la pièce d'A01 (repère : règle 17). Premiers objets cliquables et animés :
`mob_bureau` (experience) et ses deux tiroirs du haut (`pf_anim = "tiroir"`),
`mob_chaise` (cv) et son assise qui pivote (`pf_anim = "pivot"`). Les points de caméra
`cam_experience` et `cam_cv` sont des objets vides. L'aperçu montre aussi la pièce d'A01
et le pilier et la fenêtre d'A02, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import pi, radians
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from materiaux import materiau
from outils import (ajouter_objet, aretes_vives, biseauter, cellules, collection, collection_propre,
                    cylindre, doublons, extras, faces_contre, fusionner, objet_maillage,
                    ouvrir_blend, retirer, toutes, triangles_objet, uv_a_plat, uv_bake,
                    verifier_budget)

ETAPE = "A03"
BUDGET = 20000
# Index des matériaux dans chaque maillage : 0 = clé principale, 1 = chrome.
CHROME = 1

# --- Bureau (repère de la pièce, règle 17) ---------------------------------------
ORIGINE_BUREAU = Vector((0.35, 2.3, 0.0))
PLATEAU = ((0.0, 0.7), (1.5, 3.1), (0.72, 0.75))
BISEAU_PLATEAU, SEGMENTS_PLATEAU = 0.01, 2
PIED = ((0.0, 0.66), (1.5, 1.53), (0.0, 0.72))
BISEAU_CAISSON, SEGMENTS_CAISSON = 0.005, 2     # caisson, socle et pied

# Caisson : x de 0 à 0,66 façades comprises ; corps jusqu'à 0,655, façades en relief.
CAISSON_X, CAISSON_Y, CAISSON_Z = (0.0, 0.66), (2.68, 3.1), (0.0, 0.72)
RELIEF = 0.005
CORPS_X = (CAISSON_X[0], CAISSON_X[1] - RELIEF)
HAUT_SOCLE = 0.06
RETRAIT_SOCLE = 0.02                            # en retrait de l'avant et des côtés
TIROIRS = 5
JOINT = 0.004                                   # entre deux façades
MARGE_FACADE = 0.006                            # du bord du corps au bord des façades
BISEAU_FACADE, SEGMENTS_FACADE = 0.003, 1

# Niches des deux tiroirs du haut, et leur bac.
PROF_NICHE = 0.5
RETRAIT_NICHE = 0.012                           # la façade déborde la niche de 0,012 m
PAROI_BAC = 0.012
PROF_BAC = 0.48
JEU_BAC_COTE, JEU_BAC_BAS, JEU_BAC_HAUT = 0.006, 0.004, 0.01
RECOUVREMENT_BAC = 0.08                         # part du bac gardée dans la niche, ouvert
# Course conseillée (règle 21), arrondie au millimètre : le .glb porte 0.4.
COURSE_TIROIR = round(PROF_BAC - RECOUVREMENT_BAC, 3)
BISEAU_BAC, SEGMENTS_BAC = 0.003, 1

POIGNEE = (0.012, 0.12, 0.012)                  # profondeur (x), longueur (y), hauteur (z)
BISEAU_POIGNEE, SEGMENTS_POIGNEE = 0.003, 1

# --- Chaise (repère de `mob_chaise` : avant de l'assise vers x négatif) -------------
ORIGINE_CHAISE = Vector((1.05, 2.1, 0.0))
ROTATION_CHAISE = 20.0                          # degrés autour de Z, non appliquée
BRANCHES = 5
RAYON_ETOILE = 0.33
BRANCHE_DEBUT, BRANCHE_LARGEUR, BRANCHE_Z = 0.03, 0.035, (0.065, 0.095)
BISEAU_BRANCHE, SEGMENTS_BRANCHE = 0.005, 2
MOYEU_RAYON, MOYEU_Z = 0.045, (0.055, 0.11)
COLONNE_RAYON, COLONNE_Z = 0.025, (0.1, 0.42)   # le bas est caché dans le moyeu
SEGMENTS_CYLINDRE = 12
ROULETTE_RAYON, ROULETTE_LARGEUR, ROULETTE_DISTANCE = 0.025, 0.02, 0.30
SEGMENTS_ROULETTE = 8
TIGE_ROULETTE_RAYON, TIGE_ROULETTE_Z = 0.008, (0.04, 0.075)
BISEAU_ROND, SEGMENTS_ROND = 0.003, 1           # bords du moyeu et des roulettes
SOL_TOLERANCE = 1e-6                            # sommet de roulette recalé à z = 0

PIVOT_Z = 0.42                                  # haut de la colonne
MECANISME = ((-0.11, 0.11), (-0.1, 0.1), (0.42, 0.44))
ASSISE = ((-0.25, 0.25), (-0.25, 0.25), (0.44, 0.48))
BISEAU_ASSISE, SEGMENTS_ASSISE = 0.01, 2
BISEAU_CHROME, SEGMENTS_CHROME = 0.003, 1

# Dossier : cadre et panneau (la maille) en retrait, incurvé vers l'avant sur les bords.
DOSSIER_Y, DOSSIER_Z = (-0.22, 0.22), (0.55, 1.1)
DOSSIER_X = 0.235                               # face avant, au milieu
EPAISSEUR_DOSSIER = 0.035
LARGEUR_CADRE = 0.03
RETRAIT_PANNEAU = 0.01                          # panneau en retrait sur les deux faces
COLONNES_PANNEAU = 6                            # découpe pour la courbure
COURBURE = 0.03                                 # avancée des bords du dossier
APPUI_TETE_Y, APPUI_TETE_Z = (-0.13, 0.13), (1.12, 1.2)
COLONNES_APPUI_TETE = 4
BISEAU_DOSSIER, SEGMENTS_DOSSIER = 0.005, 2

# Pièces en chrome de l'assise : boîtes (x, y, z).
TIGE_TETE = ((0.245, 0.26), (-0.02, 0.02), (1.09, 1.13))
EPINE_BASSE = ((0.0, 0.295), (-0.016, 0.016), (0.424, 0.436))
EPINE_HAUTE = ((0.265, 0.29), (-0.014, 0.014), (0.43, 0.575))
BRAS = ((-0.012, 0.012), (0.05, 0.27), (0.424, 0.436))         # côté y positif
MONTANT = ((-0.015, 0.015), (0.255, 0.285), (0.42, 0.665))
MANCHETTE = ((-0.13, 0.11), (0.24, 0.30), (0.66, 0.685))
BISEAU_MANCHETTE, SEGMENTS_MANCHETTE = 0.005, 2

# --- Points de caméra (repère de la pièce) -----------------------------------------
# cam_experience baissée de 1,25 à 0,85 m (décision de Loïc, A04) : plus haut, le chant du
# plateau cache le haut de la façade du tiroir 1 fermé.
CAMERAS = {"cam_experience": (1.7, 2.3, 0.85), "cam_cv": (2.3, 1.0, 1.4)}
# Cibles (règle 20, ajout d'A04) : centre des deux façades mobiles, et assise de la chaise.
CIBLES = {"cible_experience": (0.66, 2.89, 0.5856), "cible_cv": (1.05, 2.1, 0.7)}

# Aperçu : la pièce d'A01, le pilier et la fenêtre d'A02, importés.
CONTEXTE = [ASSETS / "export" / "a01.glb", ASSETS / "export" / "a02.glb"]


# --- Outils du script ------------------------------------------------------------

def nouveau():
    """bmesh vide avec la carte `UVMap`."""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def dans(p, boite):
    """Le point `p` est-il strictement dans la boîte ((x0, x1), (y0, y1), (z0, z1)) ?"""
    return all(a < v < b for v, (a, b) in zip(p, boite))


def dans_une(*boites):
    """Prédicat : le point est dans l'une des boîtes."""
    return lambda p: any(dans(p, b) for b in boites)


def miroir_y(boite):
    """Boîte symétrique par rapport au plan y = 0."""
    (x, (y0, y1), z) = boite
    return (x, (-y1, -y0), z)


def piece(grille, pleines, origine, index_mat=0, biseau=0.0, segments=1,
          cachees=None, sans_biseau=None):
    """Une pièce taillée à part puis fusionnée dans le maillage de son objet.

    `cachees(point)` : vrai dans un volume voisin ; les faces plaquées contre lui sont
    retirées, et leurs arêtes ne sont pas biseautées. `sans_biseau(point)` : faces gardées
    dont les arêtes ne sont pas biseautées non plus.
    """
    bm = nouveau()
    cellules(bm, grille, pleines, origine, index_mat)
    if biseau:
        exclues = faces_contre(bm, origine, cachees) if cachees else []
        if sans_biseau:
            exclues += faces_contre(bm, origine, sans_biseau)
        biseauter(bm, biseau, segments, aretes_vives(bm, exclues))
    if cachees:
        retirer(bm, faces_contre(bm, origine, cachees))
    return bm


def pave(boite, origine, **options):
    """Une boîte pleine ((x0, x1), (y0, y1), (z0, z1)), voir `piece`."""
    return piece(boite, toutes(boite), origine, **options)


def r6(v):
    """Arrondi au micromètre : mêmes coordonnées à chaque lancement."""
    return round(v, 6)


def assembler(nom, pieces, origine, cle, col, chrome=False):
    """Fusionne les pièces en un objet, avec `UVMap` recalculée (et `mat_chrome` en 1)."""
    bm = nouveau()
    for p in pieces:
        fusionner(bm, p)
    uv_a_plat(bm)
    obj = objet_maillage(nom, bm, origine, cle, col)
    if chrome:
        obj.data.materials.append(materiau("chrome"))
    return obj


def rattacher(enfant, parent, position_scene):
    """Rattache `enfant` à `parent` (sans rotation) en gardant sa place dans la pièce."""
    enfant.parent = parent
    enfant.location = Vector(position_scene) - parent.location


# --- Bureau ------------------------------------------------------------------------

MUR = lambda p: p.x < 0.0                                    # noqa: E731
SOL = lambda p: p.z < 0.0                                    # noqa: E731
CORPS = (CORPS_X, CAISSON_Y, (HAUT_SOCLE, CAISSON_Z[1]))
SOCLE = ((CAISSON_X[0], CORPS_X[1] - RETRAIT_SOCLE),
         (CAISSON_Y[0] + RETRAIT_SOCLE, CAISSON_Y[1] - RETRAIT_SOCLE),
         (CAISSON_Z[0], HAUT_SOCLE))


def facades():
    """Les 5 façades, du haut vers le bas : ((y0, y1), (z0, z1))."""
    y = (r6(CAISSON_Y[0] + MARGE_FACADE), r6(CAISSON_Y[1] - MARGE_FACADE))
    bas, haut = HAUT_SOCLE + MARGE_FACADE, CAISSON_Z[1] - MARGE_FACADE
    h = (haut - bas - (TIROIRS - 1) * JOINT) / TIROIRS
    res = []
    for n in range(TIROIRS):
        z1 = haut - n * (h + JOINT)
        res.append((y, (r6(z1 - h), r6(z1))))
    return res


def niche(facade):
    """Creux d'un tiroir mobile dans le corps : ((x0, x1), (y0, y1), (z0, z1))."""
    (y0, y1), (z0, z1) = facade
    return ((r6(CORPS_X[1] - PROF_NICHE), CORPS_X[1]),
            (r6(y0 + RETRAIT_NICHE), r6(y1 - RETRAIT_NICHE)),
            (r6(z0 + RETRAIT_NICHE), r6(z1 - RETRAIT_NICHE)))


def bac(n):
    """Bac d'un tiroir, logé dans sa niche `n` sans la toucher."""
    (_, x1), (y0, y1), (z0, z1) = n
    return ((r6(x1 - PROF_BAC), x1), (r6(y0 + JEU_BAC_COTE), r6(y1 - JEU_BAC_COTE)),
            (r6(z0 + JEU_BAC_BAS), r6(z1 - JEU_BAC_HAUT)))


def boite_facade(facade):
    """Volume d'une façade en relief sur le corps."""
    return ((CORPS_X[1], CAISSON_X[1]), *facade)


def boite_poignee(facade):
    """Barre centrée sur la façade."""
    (y0, y1), (z0, z1) = facade
    yc, zc = (y0 + y1) / 2, (z0 + z1) / 2
    px, py, pz = POIGNEE
    return ((CAISSON_X[1], r6(CAISSON_X[1] + px)), (r6(yc - py / 2), r6(yc + py / 2)),
            (r6(zc - pz / 2), r6(zc + pz / 2)))


def corps(niches, origine):
    """Corps du caisson, creusé des niches des deux tiroirs mobiles."""
    zs = sorted({HAUT_SOCLE, CAISSON_Z[1], *(z for n in niches for z in n[2])})
    xs = (CORPS_X[0], niches[0][0][0], CORPS_X[1])
    ys = (CAISSON_Y[0], *niches[0][1], CAISSON_Y[1])
    grille = (xs, ys, zs)
    creux = {(1, 1, zs.index(n[2][0])) for n in niches}
    return piece(grille, toutes(grille) - creux, origine, biseau=BISEAU_CAISSON,
                 segments=SEGMENTS_CAISSON, cachees=lambda p: MUR(p) or dans(p, PLATEAU))


def bureau(col):
    """`mob_bureau` : plateau, pied-panneau, caisson et les 3 tiroirs fixes."""
    o = ORIGINE_BUREAU
    lesfacades = facades()
    niches = [niche(f) for f in lesfacades[:2]]
    pieces = [
        pave(PLATEAU, o, biseau=BISEAU_PLATEAU, segments=SEGMENTS_PLATEAU, cachees=MUR),
        pave(PIED, o, biseau=BISEAU_CAISSON, segments=SEGMENTS_CAISSON,
             cachees=lambda p: MUR(p) or SOL(p) or dans(p, PLATEAU)),
        corps(niches, o),
        pave(SOCLE, o, biseau=BISEAU_CAISSON, segments=SEGMENTS_CAISSON,
             cachees=lambda p: MUR(p) or SOL(p) or dans(p, CORPS)),
    ]
    for f in lesfacades[2:]:
        pieces.append(pave(boite_facade(f), o, biseau=BISEAU_FACADE,
                           segments=SEGMENTS_FACADE, cachees=dans_une(CORPS)))
        pieces.append(pave(boite_poignee(f), o, index_mat=CHROME, biseau=BISEAU_POIGNEE,
                           segments=SEGMENTS_POIGNEE, cachees=dans_une(boite_facade(f))))
    obj = assembler("mob_bureau", pieces, o, "blanc_meuble", col, chrome=True)
    extras(obj, pf_section="experience")
    return obj, lesfacades, niches


def tiroir(nom, facade, n, parent, col):
    """Tiroir mobile : façade fermée à sa place, poignée et bac ouvert vers le haut.

    Origine (pivot) au centre de la face avant de la façade ; il glisse vers x positif.
    """
    (y0, y1), (z0, z1) = facade
    pivot = Vector((CAISSON_X[1], r6((y0 + y1) / 2), r6((z0 + z1) / 2)))
    boite = boite_facade(facade)
    b = bac(n)
    (bx0, bx1), (by0, by1), (bz0, bz1) = b
    t = PAROI_BAC
    grille = ((bx0, r6(bx0 + t), r6(bx1 - t), bx1), (by0, r6(by0 + t), r6(by1 - t), by1),
              (bz0, r6(bz0 + t), bz1))
    pieces = [
        # Face arrière gardée (elle se voit tiroir ouvert) mais sans biseau : 0,005 m
        # d'épaisseur ne laissent pas la place à deux biseaux de 0,003 m.
        pave(boite, pivot, biseau=BISEAU_FACADE, segments=SEGMENTS_FACADE,
             sans_biseau=lambda p: p.x < CORPS_X[1]),
        pave(boite_poignee(facade), pivot, index_mat=CHROME, biseau=BISEAU_POIGNEE,
             segments=SEGMENTS_POIGNEE, cachees=dans_une(boite)),
        piece(grille, toutes(grille) - {(1, 1, 1)}, pivot, biseau=BISEAU_BAC,
              segments=SEGMENTS_BAC, cachees=dans_une(boite)),
    ]
    obj = assembler(nom, pieces, (0, 0, 0), "blanc_meuble", col, chrome=True)
    rattacher(obj, parent, pivot)
    extras(obj, pf_anim="tiroir", pf_course=COURSE_TIROIR)
    print(f"{nom} : façade z de {z0:.4f} à {z1:.4f}, pivot {tuple(round(v, 4) for v in pivot)}, "
          f"bac x de {bx0:.3f} à {bx1:.3f} dans la niche x de {n[0][0]:.3f} à {n[0][1]:.3f}")
    return obj


# --- Chaise ------------------------------------------------------------------------

def rond(bm_cyl, bords, biseau, segments):
    """Biseau des seuls bords d'un cylindre fermé (pas des arêtes entre ses côtés)."""
    if bords and biseau:
        biseauter(bm_cyl, biseau, segments, bords)
    return bm_cyl


def pietement(col):
    """`mob_chaise` : étoile à 5 branches, roulettes, moyeu et colonne, en chrome."""
    o = Vector((0, 0, 0))
    moyeu = lambda p: (p.x * p.x + p.y * p.y < MOYEU_RAYON ** 2      # noqa: E731
                       and MOYEU_Z[0] < p.z < MOYEU_Z[1])
    pieces = []
    for k in range(BRANCHES):
        angle = 2 * pi * k / BRANCHES                    # branche 0 vers l'arrière (+x)
        rot = Matrix.Rotation(angle, 4, "Z")
        branche = ((BRANCHE_DEBUT, RAYON_ETOILE),
                   (-BRANCHE_LARGEUR / 2, BRANCHE_LARGEUR / 2), BRANCHE_Z)
        bm = pave(branche, o, biseau=BISEAU_BRANCHE, segments=SEGMENTS_BRANCHE, cachees=moyeu)
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
        pieces.append(bm)

        # Roulette : axe horizontal, perpendiculaire à la branche ; un sommet touche le sol.
        radial = rot @ Vector((1, 0, 0))
        tangente = rot @ Vector((0, 1, 0))
        centre = radial * ROULETTE_DISTANCE + Vector((0, 0, ROULETTE_RAYON))
        # Repère du cylindre : X local vers le haut, Y local radial, axe Z local tangent.
        # Avec angle0 = pi, le premier sommet est en bas, exactement à z = 0.
        repere = Matrix((
            (0.0, radial.x, tangente.x, centre.x),
            (0.0, radial.y, tangente.y, centre.y),
            (1.0, 0.0, 0.0, centre.z),
            (0.0, 0.0, 0.0, 1.0)))
        bm = nouveau()
        bords = cylindre(bm, ROULETTE_RAYON, -ROULETTE_LARGEUR / 2, ROULETTE_LARGEUR / 2,
                         SEGMENTS_ROULETTE, matrice=repere, angle0=pi)
        rond(bm, bords, BISEAU_ROND, SEGMENTS_ROND)
        # Le biseau, calculé en flottants 32 bits, peut glisser un sommet du bas à
        # -7e-9 m : on le recale exactement au sol.
        for v in bm.verts:
            if abs(v.co.z) < SOL_TOLERANCE:
                v.co.z = 0.0
        pieces.append(bm)

        bm = nouveau()
        cylindre(bm, TIGE_ROULETTE_RAYON, *TIGE_ROULETTE_Z, SEGMENTS_ROULETTE,
                 matrice=Matrix.Translation((centre.x, centre.y, 0.0)),
                 bouchons=(False, False))
        pieces.append(bm)

    bm = nouveau()
    bords = cylindre(bm, MOYEU_RAYON, *MOYEU_Z, SEGMENTS_CYLINDRE)
    pieces.append(rond(bm, bords, BISEAU_ROND, SEGMENTS_ROND))
    # Colonne ouverte : le bas est dans le moyeu, le haut sous le mécanisme de l'assise.
    bm = nouveau()
    cylindre(bm, COLONNE_RAYON, *COLONNE_Z, SEGMENTS_CYLINDRE, bouchons=(False, False))
    pieces.append(bm)

    obj = assembler("mob_chaise", pieces, ORIGINE_CHAISE, "chrome", col)
    obj.rotation_euler = (0.0, 0.0, radians(ROTATION_CHAISE))
    extras(obj, pf_section="cv")
    return obj


def courber(bm):
    """Avance les bords du dossier : x diminue de COURBURE * (y / demi-largeur)²."""
    demi = DOSSIER_Y[1]
    for v in bm.verts:
        v.co.x -= COURBURE * (v.co.y / demi) ** 2


def grille_dossier(ys, colonnes):
    """Coupes en y : les bords du cadre, puis l'intérieur découpé en `colonnes`."""
    y0, y1 = ys
    interieur = (y0 + LARGEUR_CADRE, y1 - LARGEUR_CADRE)
    pas = (interieur[1] - interieur[0]) / colonnes
    return [y0] + [r6(interieur[0] + n * pas) for n in range(colonnes + 1)] + [y1]


def dossier(origine):
    """Cadre et panneau en retrait de RETRAIT_PANNEAU, d'un seul volume, incurvé."""
    ys = grille_dossier(DOSSIER_Y, COLONNES_PANNEAU)
    zs = (DOSSIER_Z[0], DOSSIER_Z[0] + LARGEUR_CADRE, DOSSIER_Z[1] - LARGEUR_CADRE,
          DOSSIER_Z[1])
    x0 = DOSSIER_X
    xs = (x0, r6(x0 + RETRAIT_PANNEAU), r6(x0 + EPAISSEUR_DOSSIER - RETRAIT_PANNEAU),
          r6(x0 + EPAISSEUR_DOSSIER))
    grille = (xs, tuple(r6(y) for y in ys), tuple(r6(z) for z in zs))
    dernier = len(ys) - 2
    pleines = {(i, j, k) for i, j, k in toutes(grille)
               if j in (0, dernier) or k in (0, 2) or i == 1}
    bm = piece(grille, pleines, origine, biseau=BISEAU_DOSSIER, segments=SEGMENTS_DOSSIER)
    courber(bm)
    return bm


def appui_tete(origine):
    """Coussin d'appui-tête, incurvé comme le dossier."""
    pas = (APPUI_TETE_Y[1] - APPUI_TETE_Y[0]) / COLONNES_APPUI_TETE
    ys = tuple(r6(APPUI_TETE_Y[0] + n * pas) for n in range(COLONNES_APPUI_TETE + 1))
    grille = ((DOSSIER_X, r6(DOSSIER_X + EPAISSEUR_DOSSIER)), ys, APPUI_TETE_Z)
    bm = piece(grille, toutes(grille), origine, biseau=BISEAU_DOSSIER,
               segments=SEGMENTS_DOSSIER)
    courber(bm)
    return bm


def assise(parent, col):
    """`mob_chaise_assise` : tout ce qui tourne, pivot en haut de la colonne."""
    o = Vector((0.0, 0.0, PIVOT_Z))
    dossier_plein = ((DOSSIER_X, DOSSIER_X + EPAISSEUR_DOSSIER), DOSSIER_Y, DOSSIER_Z)
    tete = ((DOSSIER_X, DOSSIER_X + EPAISSEUR_DOSSIER), APPUI_TETE_Y, APPUI_TETE_Z)
    chrome = dict(index_mat=CHROME, biseau=BISEAU_CHROME, segments=SEGMENTS_CHROME)
    pieces = [
        pave(MECANISME, o, cachees=dans_une(ASSISE), **chrome),
        pave(ASSISE, o, biseau=BISEAU_ASSISE, segments=SEGMENTS_ASSISE),
        dossier(o),
        appui_tete(o),
        pave(TIGE_TETE, o, cachees=dans_une(dossier_plein, tete), **chrome),
        pave(EPINE_BASSE, o, cachees=dans_une(MECANISME, EPINE_HAUTE), **chrome),
        pave(EPINE_HAUTE, o, cachees=dans_une(EPINE_BASSE), **chrome),
    ]
    for cote in (lambda b: b, miroir_y):
        bras, montant, manchette = cote(BRAS), cote(MONTANT), cote(MANCHETTE)
        pieces += [
            pave(bras, o, cachees=dans_une(MECANISME, montant), **chrome),
            pave(montant, o, cachees=dans_une(manchette), **chrome),
            pave(manchette, o, biseau=BISEAU_MANCHETTE, segments=SEGMENTS_MANCHETTE),
        ]
    obj = assembler("mob_chaise_assise", pieces, o, "chaise", col, chrome=True)
    obj.parent = parent                 # rotation locale nulle : l'avant regarde x négatif
    extras(obj, pf_anim="pivot")
    return obj


# --- Points de caméra ----------------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_<section>` et `cible_<section>` (règle 20), sans rotation."""
    for nom, position in {**CAMERAS, **CIBLES}.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def main():
    blend = ASSETS / "blend" / "a03_bureau_chaise.blend"
    ouvrir_blend(blend)

    mobilier = collection("MOBILIER")
    cameras = collection("CAMERAS")
    col = collection_propre("A03_BUREAU_CHAISE", mobilier)
    col_cam = collection_propre("A03_BUREAU_CHAISE_CAMERAS", cameras)

    obj_bureau, lesfacades, niches = bureau(col)
    tiroir("mob_bureau_tiroir_1", lesfacades[0], niches[0], obj_bureau, col)
    tiroir("mob_bureau_tiroir_2", lesfacades[1], niches[1], obj_bureau, col)
    h = lesfacades[0][1][1] - lesfacades[0][1][0]
    course = PROF_BAC - RECOUVREMENT_BAC
    print(f"Façades : 5 de {h:.4f} m de haut, joints de {JOINT} m ; niches de "
          f"{PROF_NICHE} m ; course des tiroirs : {course:.2f} m conseillée (bac engagé de "
          f"{RECOUVREMENT_BAC} m), {PROF_BAC:.2f} m au plus avant que le bac quitte la niche")

    obj_chaise = pietement(col)
    assise(obj_chaise, col)
    points_camera(col_cam)

    for obj in list(col.all_objects) + list(col_cam.all_objects):
        extras(obj, pf_asset=ETAPE)
    for obj in col.all_objects:
        uv_bake(obj)

    verifier_budget(col, BUDGET)
    for obj in sorted(col.all_objects, key=lambda o: o.name):
        print(f"  {obj.name:<22} {triangles_objet(obj):>5} triangles")

    contexte = importer_contexte(CONTEXTE)
    apercu(ASSETS / "apercus" / "a03.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A03_BUREAU_CHAISE, {len(col_cam.all_objects)} dans A03_BUREAU_CHAISE_CAMERAS "
          f"et {len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a03.glb", [mobilier, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
