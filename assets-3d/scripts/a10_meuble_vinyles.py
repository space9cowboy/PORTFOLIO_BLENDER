"""A10 : meuble bas à vinyles contre le mur droit, sous la fenêtre (section music).
Depuis A11, le meuble entier est décalé de DECALAGE_X (0,75 m vers la gauche) pour laisser
la place au porte-guitare : il sort en partie de sous la fenêtre.

Meuble `mob_meuble_vinyles` en noyer à 4 niches (pochettes de vinyles dans les niches 1, 2
et 4, livres dans la niche 3), avec, posés dessus, une enceinte, une platine (pieds,
caisson, plateau, axe, bras, bouton) et un support vide en noyer (A18), réunis en un
seul maillage : un clic sur n'importe lequel ouvre la section. Trois des 59 pochettes sont des
objets enfants, une par morceau, que le site pourra sortir (`pf_anim = "pochette"`, règle 42) ;
`mob_meuble_vinyles_pose` (`pf_pose = "platine"`) dit où en poser une sur le support. Le disque posé sur la
platine, `mob_meuble_vinyles_disque`, est un objet enfant que le site fait tourner
(`pf_anim = "rotation"`, règle 27) ; il est exporté à l'arrêt. Le bras ne bouge pas.
Aucun mot ni lettre, aucune marque : les autres pochettes sont des aplats de couleur. Les
scènes sont dessinées par lib/affiches.py, qui refait ici textures/affiches.png (règle 39).
Points de caméra `cam_music` et `cible_music` (règle 20).
L'aperçu montre aussi A01 à A09, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import asin, atan2, cos, pi, radians, sin
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector

from affiches import dessiner_affiches
from apercu import apercu, importer_contexte
from export import exporter_glb
from materiaux import AFFICHES
from outils import (COUCHE_ROT, DEBOUT_ROT, ajouter_objet, assembler, collection,
                    collection_propre, couvrir, cylindre, dans, doublons, extras, livre,
                    lisser, nouveau, ordonner, ouvrir_blend, pave, piece, primitives, r6,
                    tour, triangles_objet, uv_bake, verifier_budget)
from pochettes import BAS_DE_TRANCHE, COTE as POCHETTE, pochette

ETAPE = "A10"
BUDGET = 15000
VISEE = 9000                                    # triangles visés (prompt)
PRIMITIVES_MAX = 10                             # meuble 5, disque 2, pochettes 3
PRIMITIVES_AVANT = 80                           # A01 à A09
APPELS_MAX = 100                                # pièce entière (règle 18)
CLES_MEUBLE = ["noyer", "blanc_meuble", "accent", "plante", "ecran"]
NOYER, BLANC, ACCENT, PLANTE, ECRAN = range(5)
INDEX = {cle: n for n, cle in enumerate(CLES_MEUBLE)}
CLES_DISQUE = ["ecran", "accent"]
D_ECRAN, D_ACCENT = range(2)

# --- Meuble (repère de la pièce, règle 17 ; mur droit, face intérieure en y = 3,60) ------
# Les cotes de ce fichier sont celles du meuble construit sous la fenêtre (A10). Décision
# d'A11 : le meuble, son disque, ses caméras et ses zones de contrôle sont ensuite décalés de
# DECALAGE_X le long du mur ; la géométrie, construite autour d'ORIGINE, ne change pas.
DECALAGE_X = -0.75
ORIGINE = Vector((2.20, 3.60, 0.0))             # au sol, contre le mur, milieu de la largeur
EXT_X, EXT_Y, EXT_Z = (1.40, 3.00), (3.22, 3.60), (0.0, 0.465)
MONTANT = 0.024
MONTANTS = (1.400, 1.794, 2.188, 2.582, 2.976)  # bords gauches des 5 montants
NICHES_X = tuple((r6(a + MONTANT), b) for a, b in zip(MONTANTS, MONTANTS[1:]))
TABLETTE = (0.060, 0.085)                       # tablette basse
DESSUS = (0.435, 0.465)
SOL_NICHE = TABLETTE[1]                         # 0,085
FOND = 0.012                                    # contre le mur, de z = 0,06 à 0,465
FOND_Y = r6(EXT_Y[1] - FOND)                    # 3,588
PLINTHE_RETRAIT, PLINTHE_EP = 0.02, MONTANT     # plinthe de z = 0 à 0,06
PLINTHE_Y = (r6(EXT_Y[0] + PLINTHE_RETRAIT), r6(EXT_Y[0] + PLINTHE_RETRAIT + PLINTHE_EP))
BISEAU, SEGMENTS = 0.005, 2                     # meuble (règle 19)
# Creux fermé derrière la plinthe (montants, plinthe, tablette, sol et mur) : ses faces
# ne se voient pas.
CREUX = ((NICHES_X[0][0], NICHES_X[-1][1]), (PLINTHE_Y[1], EXT_Y[1]), (EXT_Z[0], TABLETTE[0]))

# --- Pochettes de vinyles (niches 1, 2 et 4) ---------------------------------------------
POCHETTE_BISEAU = 0.001                         # trop fines pour la règle 19 (exception)
EPAISSEURS = (0.012, 0.009, 0.014, 0.010, 0.016, 0.008, 0.011)
COULEURS = ("accent", "blanc_meuble", "plante", "ecran", "blanc_meuble", "accent", "ecran",
            "plante", "blanc_meuble", "plante", "accent", "ecran", "blanc_meuble", "plante",
            "ecran", "accent", "plante", "blanc_meuble", "ecran")
RETRAITS = (0.0, 0.004, 0.002, 0.008, 0.0, 0.005, 0.001, 0.007, 0.003)
TRANCHE_Y = 3.255                               # tranche avant, avant retrait
JEU_POCHETTES = 0.0015
# Une pochette doit finir avant la limite (exclue). Avec la limite incluse, la niche 2 en
# aurait 19, la 19e finissant juste en x = 2,065 : le prompt en annonce 18.
AVANCEE = 0.030                                 # pochette tirée, comme si on allait la prendre
# (niche, x de départ, x limite, premier rang, rangs avancés, nombre attendu)
RANGEES = ((1, 1.430, 1.790, 0, (9,), 27), (2, 1.824, 2.065, 5, (), 18),
           (4, 2.612, 2.800, 11, (15,), 14))
# Pochettes qui sont des objets : (niche, rang de la plaque) → morceau du catalogue. Celle de la niche 1
# est la pochette avancée ; les deux autres finissent leur rangée et montrent leur scène.
MORCEAUX = {(1, 9): "rainy-forest", (2, 22): "cat-caffe", (4, 24): "morning-rain"}
COURSE = 0.33                                   # sortie entière, vers l'avant (m)

# --- Livres (niche 3), fonction `livre` de la librairie -----------------------------------
COUV, RETRAIT_HAUT, RETRAIT_FOND = 0.006, 0.005, 0.0     # comme A08 et A09
LIVRE_BISEAU = 0.003                            # petite pièce (règle 19), 1 segment
ROT_DEBOUT = ((0, 1, 0), (-1, 0, 0), (0, 0, 1))         # (x, t, h) -> (t, -x, h)
ROT_COUCHE = ((0, 0, -1), (-1, 0, 0), (0, 1, 0))        # (x, t, h) -> (-h, -x, t)
DEBOUT_DOS, DEBOUT_X0, JEU_LIVRES = 3.25, 2.220, 0.004
DEBOUT = (                                      # (couleur, épaisseur, hauteur, profondeur)
    ("plante", 0.038, 0.26, 0.20),
    ("blanc_meuble", 0.028, 0.23, 0.18),
    ("accent", 0.042, 0.28, 0.21),
    ("ecran", 0.030, 0.24, 0.19),
)
COUCHE_DOS, COUCHE_X1, COUCHE_PROF = 3.255, 2.572, 0.15
COUCHES = (("ecran", 0.190, 0.036), ("plante", 0.175, 0.030), ("blanc_meuble", 0.160, 0.026))

# --- Enceinte, posée sur le meuble ---------------------------------------------------------
ENCEINTE = ((1.45, 1.61), (3.36, 3.54), (DESSUS[1], 0.705))
ENCEINTE_BISEAU = 0.005
HP_COTES = 24
# Haut-parleurs sur la face avant (y = 3,36), axe le long de Y, profil (rayon, avancée) :
# bord en relief, membrane légèrement creuse, dôme au centre du grand. 0,008 m au plus.
GRAND_HP = ((1.53, 0.540), ((0.060, 0.0), (0.060, 0.006), (0.055, 0.006), (0.016, 0.002),
                            (0.012, 0.0055), (0.007, 0.0072), (0.0, 0.0078)),
            [ECRAN, ECRAN, ECRAN, ACCENT, ACCENT, ACCENT])
PETIT_HP = ((1.53, 0.650), ((0.026, 0.0), (0.026, 0.005), (0.022, 0.005), (0.0, 0.002)),
            [ECRAN, ECRAN, ECRAN])
DEPASSE_MAX = 0.008
JEU_FACE = 1e-5                                 # 0,01 mm devant la face, comme A08 : la face
                                                # du caisson, en flottants 32 bits, n'est pas
                                                # exactement en y = 3,36

# --- Platine ---------------------------------------------------------------------------------
PIED_R, PIED_H, PIED_COTES = 0.018, 0.012, 12
PIEDS = ((1.715, 3.265), (2.085, 3.265), (1.715, 3.545), (2.085, 3.545))
CAISSON = ((1.68, 2.12), (3.235, 3.575), (r6(DESSUS[1] + PIED_H), 0.527))
CAISSON_BISEAU = 0.005
AXE_DISQUE = (1.855, 3.405)
PLATEAU = (0.142, CAISSON[2][1], 0.537, 48)     # rayon, bas, haut, côtés
AXE_CENTRAL = (0.0035, 0.552, 12)               # rayon, haut, côtés
COLONNE_XY = (2.070, 3.520)
SOCLE = (0.024, 0.018, 24)                      # base de la colonne : rayon, hauteur, côtés
COLONNE = (0.012, 0.563, 16)                    # rayon, haut, côtés
BRAS_FIN = (1.945, 3.325)                       # au-dessus du disque
BRAS_R, BRAS_Z, BRAS_COTES = 0.0035, 0.553, 8
CONTREPOIDS = (0.009, 0.034, 0.056, 16)         # rayon, début et fin derrière la colonne
TETE = (0.020, 0.012, 0.012)                    # longueur (le long du bras), largeur, hauteur
TETE_BISEAU = 0.001
TETE_JEU = 0.0015                               # sous la tête, au-dessus du disque
BOUTON = (2.085, 3.270, 0.012, 0.008, 24)       # x, y, rayon, hauteur, côtés

# --- Support vide, près de la platine (A18) ----------------------------------------------------
SUPPORT_X = (2.2125, 2.4525)                    # 0,24 m, centré sous la pochette à venir
SOCLE_Y, SOCLE_H = (3.480, 3.560), 0.014        # socle posé sur le meuble
REBORD_Y, REBORD_H = 3.488, 0.026               # rebord avant, de SOCLE_Y[0] à REBORD_Y
DOSSIER = (0.030, 0.012, 0.215)                 # largeur, épaisseur, longueur d'un montant
DOSSIERS_X = (2.2525, 2.3825)                   # bords gauches des deux montants
TRAVERSE_Z = (0.165, 0.190)                     # le long des montants, qu'elle relie
SUPPORT_BISEAU = 0.003
INCLINAISON = 7.0                               # penchée vers l'arrière (degrés)
APPUI_Y = 3.508                                 # bas du dos de la pochette, sur le socle

# --- Disque (objet enfant) -------------------------------------------------------------------
DISQUE_ORIGINE = Vector((*AXE_DISQUE, 0.538))   # sur l'axe, au niveau du dessous
DISQUE_R, DISQUE_TROU, DISQUE_EP, DISQUE_COTES = 0.150, 0.0045, 0.003, 48
ETIQUETTE_R, ETIQUETTE_DEVANT = 0.050, 0.0005
BANDE_VIDE = (0.021, 0.010)                     # centre (côté y négatif), largeur

# --- Contrôles -------------------------------------------------------------------------------
BOITE_A10 = (EXT_X, EXT_Y, (0.0, 0.79))
LIBRE = ((2.52, 2.98), DESSUS[1])               # rien au-dessus du meuble ici (A12)


def decale(x):
    """Abscisse (ou intervalle d'abscisses) après le décalage d'A11."""
    if isinstance(x, tuple):
        return tuple(r6(v + DECALAGE_X) for v in x)
    return r6(x + DECALAGE_X)

# --- Point de caméra (règles 16 et 20) ----------------------------------------------------
# Cotes d'avant le décalage d'A11 (points_camera les décale). cam_music est en plus poussée de
# 0,15 m vers x positif : décalée seule, le dossier de la chaise (A03) cachait le bout gauche
# du meuble.
CAMERAS = {"cam_music": (2.35, 2.00, 1.22), "cible_music": (2.20, 3.40, 0.43)}

# Aperçu : A01 à A09.
CONTEXTE = [ASSETS / "export" / f"a0{n}.glb" for n in range(1, 10)]

AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def triangles_bm(bm):
    return sum(len(f.verts) - 2 for f in bm.faces)


def biseautee(bm, idx):
    """Pièce biseautée qui n'est pas en `noyer` : couleur rendue au biseau, ordre fixe."""
    return ordonner(couvrir(bm, idx))


# --- Structure -------------------------------------------------------------------------------

def structure(o):
    """5 montants, tablette basse, dessus, fond et plinthe en `noyer`, en cellules. Faces
    contre le mur, au sol et dans le creux derrière la plinthe retirées (sans biseau) ;
    biseau sur les autres arêtes vives, puis ordre fixe."""
    xs = sorted({EXT_X[0], EXT_X[1], *MONTANTS, *(r6(m + MONTANT) for m in MONTANTS)})
    ys = (EXT_Y[0], *PLINTHE_Y, FOND_Y, EXT_Y[1])
    zs = (EXT_Z[0], *TABLETTE, *DESSUS)
    grille = (tuple(xs), ys, zs)
    pleines = set()
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            for k in range(len(zs) - 1):
                xc, yc = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                zc = (zs[k] + zs[k + 1]) / 2
                montant = any(m < xc < m + MONTANT for m in MONTANTS)
                tablette = TABLETTE[0] < zc < TABLETTE[1] or DESSUS[0] < zc < DESSUS[1]
                fond = yc > FOND_Y and zc > TABLETTE[0]
                plinthe = PLINTHE_Y[0] < yc < PLINTHE_Y[1] and zc < TABLETTE[0]
                if montant or tablette or fond or plinthe:
                    pleines.add((i, j, k))
    cachees = lambda p: p.y > EXT_Y[1] or p.z < EXT_Z[0] or dans(p, CREUX)  # noqa: E731
    return ordonner(piece(grille, pleines, o, NOYER, biseau=BISEAU, segments=SEGMENTS,
                          cachees=cachees))


# --- Pochettes ---------------------------------------------------------------------------------

def pochettes(o):
    """Plaques debout dans les niches 1, 2 et 4, tranche vers y négatif ; dessous retiré.
    Renvoie aussi la place (x0, x1, y de la tranche) de celles qui sont des objets."""
    pieces, compte, lignes, places = [], {}, [], {}
    pose = lambda p: p.z < SOL_NICHE  # noqa: E731
    for niche, x, limite, k, avancees, attendu in RANGEES:
        n = 0
        rangs = []
        while True:
            ep = EPAISSEURS[k % len(EPAISSEURS)]
            if r6(x + ep) >= limite - 1e-9:      # limite exclue : 27, 18 et 14 (écart noté)
                break
            cle = COULEURS[k % len(COULEURS)]
            avance = AVANCEE if k in avancees else 0.0
            y0 = r6(TRANCHE_Y + RETRAITS[k % len(RETRAITS)] - avance)
            boite = ((x, r6(x + ep)), (y0, r6(y0 + POCHETTE)),
                     (SOL_NICHE, r6(SOL_NICHE + POCHETTE)))
            if (niche, k) in MORCEAUX:           # un objet à part, voir pochettes_mobiles
                places[niche, k] = (x, r6(x + ep), y0)
            else:
                pieces.append(biseautee(pave(boite, o, index_mat=INDEX[cle],
                                             biseau=POCHETTE_BISEAU, segments=1, cachees=pose),
                                        INDEX[cle]))
            rangs.append((k, x, r6(x + ep), y0, cle))
            n += 1
            x = r6(x + ep + JEU_POCHETTES)
            k += 1
        if n != attendu:
            raise RuntimeError(f"ERREUR : niche {niche} : {n} pochettes, {attendu} attendues")
        compte[niche] = n
        lignes.append(f"  niche {niche} : {n} pochettes, rangs {rangs[0][0]} à {rangs[-1][0]}, "
                      f"x {rangs[0][1]:.4f} à {rangs[-1][2]:.4f} (limite {limite}) ; avancées "
                      + (", ".join(f"rang {r[0]} (tranche y = {r[3]})" for r in rangs
                                   if r[0] in avancees) or "aucune"))
    print(f"Pochettes : {compte} ; {sum(compte.values())} en tout, dont {len(places)} mobiles")
    print("\n".join(lignes))
    if set(places) != set(MORCEAUX):
        raise RuntimeError("ERREUR : une pochette de MORCEAUX n'a pas de place")
    return pieces, compte, places


# --- Livres (niche 3) --------------------------------------------------------------------------

def livres(o):
    """4 livres debout (dos en y = 3,25) puis 3 couchés empilés (dos en y = 3,255)."""
    pieces, lignes = [], []
    x = DEBOUT_X0
    for cle, ep, h, prof in DEBOUT:
        pieces.append(couvrir(livre((x, DEBOUT_DOS, SOL_NICHE), ROT_DEBOUT, prof, ep, h, COUV,
                                    RETRAIT_HAUT, RETRAIT_FOND, LIVRE_BISEAU, INDEX[cle], BLANC,
                                    False, "h", o), INDEX[cle]))
        lignes.append(f"{cle} x {x:.3f}-{x + ep:.3f} h {h} p {prof}")
        fin = r6(x + ep)
        x = r6(x + ep + JEU_LIVRES)
    print(f"Livres debout (dos en y = {DEBOUT_DOS}) : " + " ; ".join(lignes))
    z = SOL_NICHE
    lignes = []
    for cle, long_, ep in COUCHES:
        pieces.append(couvrir(livre((COUCHE_X1, COUCHE_DOS, z), ROT_COUCHE, COUCHE_PROF, ep, long_,
                                    COUV, RETRAIT_HAUT, RETRAIT_FOND, LIVRE_BISEAU, INDEX[cle],
                                    BLANC, False, "t", o), INDEX[cle]))
        lignes.append(f"{cle} x {COUCHE_X1 - long_:.3f}-{COUCHE_X1} z {z:.3f}-{z + ep:.3f}")
        z = r6(z + ep)
    jeu = r6(COUCHE_X1 - COUCHES[0][1] - fin)
    print(f"Livres couchés (dos en y = {COUCHE_DOS}) : " + " ; ".join(lignes)
          + f" ; jeu avec le dernier livre debout {jeu * 1000:.1f} mm")
    if jeu < JEU_LIVRES - 1e-9 or COUCHE_X1 > NICHES_X[2][1] - 1e-9:
        raise RuntimeError("ERREUR : livres de la niche 3 mal placés")
    return pieces


# --- Enceinte --------------------------------------------------------------------------------

def enceinte(o):
    """Caisson en `blanc_meuble` (dessous posé retiré) et deux haut-parleurs sur sa face
    avant, ouverts derrière (contre la face, qui reste complète)."""
    caisson = biseautee(pave(ENCEINTE, o, index_mat=BLANC, biseau=ENCEINTE_BISEAU, segments=2,
                             cachees=lambda p: p.z < ENCEINTE[2][0]), BLANC)
    pieces = [caisson]
    face = ENCEINTE[1][0] - JEU_FACE
    for (cx, cz), profil, idx in (GRAND_HP, PETIT_HP):
        if max(h for _, h in profil) + JEU_FACE > DEPASSE_MAX:
            raise RuntimeError("ERREUR : un haut-parleur dépasse de plus de 0,008 m")
        bm = nouveau()
        tour(bm, profil, HP_COTES, Vector((cx, face, cz)), -AXE_Y, AXE_X, idx, o)
        lisser(bm, 40.0)
        pieces.append(bm)
    return pieces


# --- Platine ---------------------------------------------------------------------------------

def matrice_axe(position, axe):
    """Matrice qui envoie l'axe Z local sur `axe` (horizontal), X local sur la verticale."""
    axe = axe.normalized()
    u = AXE_Z
    w = axe.cross(u)
    m = Matrix((u, w, axe)).transposed().to_4x4()
    m.translation = position
    return m


def rond(profil, cotes, centre, idx, o, lissage=40.0):
    """Petite pièce de révolution autour de la verticale (dessous ouvert : posée)."""
    bm = nouveau()
    tour(bm, profil, cotes, centre, AXE_Z, AXE_X, idx, o)
    lisser(bm, lissage)
    return bm


def platine(o):
    """Pieds, caisson, plateau, axe central, colonne et sa base, bras, contrepoids, tête de
    lecture et bouton. Renvoie les pièces et la hauteur du bas de la tête."""
    pieces = []
    for x, y in PIEDS:                          # tubes ouverts : sol et caisson les ferment
        bm = nouveau()
        cylindre(bm, PIED_R, 0.0, PIED_H, PIED_COTES,
                 Matrix.Translation(Vector((x, y, DESSUS[1])) - o), bouchons=(False, False),
                 index_mat=ECRAN)
        pieces.append(bm)
    pieces.append(biseautee(pave(CAISSON, o, index_mat=BLANC, biseau=CAISSON_BISEAU,
                                 segments=2), BLANC))
    r, z0, z1, n = PLATEAU
    pieces.append(rond(((r, 0.0), (r, r6(z1 - z0)), (0.0, r6(z1 - z0))), n,
                       Vector((*AXE_DISQUE, z0)), ECRAN, o))
    ra, za, na = AXE_CENTRAL
    bm = nouveau()
    cylindre(bm, ra, z1, za, na, Matrix.Translation(Vector((*AXE_DISQUE, 0.0)) - o),
             bouchons=(False, True), index_mat=BLANC)
    pieces.append(bm)
    rs, hs, ns = SOCLE
    zc = CAISSON[2][1]
    pieces.append(rond(((rs, 0.0), (rs, hs), (0.0, hs)), ns, Vector((*COLONNE_XY, zc)), ECRAN, o))
    rc, zh, nc = COLONNE
    h = r6(zh - zc - hs)
    pieces.append(rond(((rc, 0.0), (rc, h), (0.0, h)), nc, Vector((*COLONNE_XY, zc + hs)),
                       BLANC, o))
    # Bras : tube horizontal, de l'intérieur du contrepoids jusqu'au centre de la tête.
    pivot = Vector((*COLONNE_XY, BRAS_Z))
    fin = Vector((*BRAS_FIN, BRAS_Z))
    d = (fin - pivot).normalized()
    rp, p0, p1, npo = CONTREPOIDS
    debut = pivot - d * ((p0 + p1) / 2)
    bm = nouveau()
    cylindre(bm, BRAS_R, 0.0, (fin - debut).length, BRAS_COTES, matrice_axe(debut - o, d),
             index_mat=BLANC)
    pieces.append(bm)
    bm = nouveau()
    tour(bm, ((0.0, 0.0), (rp, 0.0), (rp, p1 - p0), (0.0, p1 - p0)), npo, pivot - d * p1, d,
         AXE_Z, ECRAN, o)
    lisser(bm, 40.0)
    pieces.append(bm)
    # Tête : petite boîte le long du bras, biseau de 0,001 m, bas à TETE_JEU du disque.
    lt, lg, ht = TETE
    bas = r6(DISQUE_ORIGINE.z + DISQUE_EP + TETE_JEU)
    tete = pave(((-lt / 2, lt / 2), (-lg / 2, lg / 2), (bas, r6(bas + ht))), Vector((0, 0, 0)),
                index_mat=ECRAN, biseau=TETE_BISEAU, segments=1)
    angle = atan2(d.y, d.x)
    m = Matrix.Translation(Vector((fin.x - o.x, fin.y - o.y, -o.z))) @ \
        Matrix.Rotation(angle, 4, "Z")
    bmesh.ops.transform(tete, matrix=m, verts=tete.verts)
    pieces.append(biseautee(tete, ECRAN))
    xb, yb, rb, hb, nb = BOUTON
    pieces.append(rond(((rb, 0.0), (rb, hb), (0.0, hb)), nb, Vector((xb, yb, zc)), ACCENT, o))
    print(f"Platine : caisson z {CAISSON[2]}, plateau z {z0}-{z1}, axe jusqu'à {za}, bras à "
          f"z = {BRAS_Z} (dessous {r6(BRAS_Z - BRAS_R)}), longueur {(fin - pivot).length:.4f} m, "
          f"direction ({d.x:.4f} ; {d.y:.4f}) ; tête de z = {bas} à {r6(bas + ht)}")
    return pieces, bas


# --- Support -----------------------------------------------------------------------------------

def repere_dos():
    """Repère du bas du dos de la pochette posée : x au milieu, y vers l'arrière, penché."""
    x = (SUPPORT_X[0] + SUPPORT_X[1]) / 2
    return Matrix.Translation(Vector((x, APPUI_Y, r6(DESSUS[1] + SOCLE_H)))) @ \
        Matrix.Rotation(radians(-INCLINAISON), 4, "X")


def support(o):
    """Socle à rebord et dossier penché (deux montants et une traverse), en `noyer`."""
    bas, haut = DESSUS[1], r6(DESSUS[1] + SOCLE_H)
    grille = (SUPPORT_X, (SOCLE_Y[0], REBORD_Y, SOCLE_Y[1]), (bas, haut, r6(bas + REBORD_H)))
    pieces = [ordonner(piece(grille, {(0, 0, 0), (0, 1, 0), (0, 0, 1)}, o, NOYER,
                             biseau=SUPPORT_BISEAU, segments=1, cachees=lambda p: p.z < bas))]
    m = repere_dos()
    xm = m.translation.x
    l, ep, h = DOSSIER
    barres = [((r6(x - xm), r6(x - xm + l)), (0.0, ep), (-0.004, h)) for x in DOSSIERS_X]
    barres.append(((barres[0][0][1], barres[1][0][0]), (0.002, r6(ep - 0.002)), TRAVERSE_Z))
    for boite in barres:
        barre = pave(boite, Vector((0, 0, 0)), index_mat=NOYER, biseau=SUPPORT_BISEAU
                     if boite[2] != TRAVERSE_Z else 0.0, segments=1)
        bmesh.ops.transform(barre, matrix=Matrix.Translation(-o) @ m, verts=barre.verts)
        pieces.append(ordonner(barre))
    return pieces


def pose_platine(parent, col):
    """Objet vide à la place de la future pochette posée : centre de son dos (règle 42)."""
    vide = ajouter_objet("mob_meuble_vinyles_pose", None, (0, 0, 0), col)
    vide.empty_display_size = 0.1
    vide.parent = parent
    vide.location = repere_dos() @ Vector((0, 0, POCHETTE / 2)) - parent.location
    vide.rotation_euler = (radians(-INCLINAISON), 0, 0)
    extras(vide, pf_pose="platine")
    return vide


def pochettes_mobiles(parent, places, col):
    """Les trois pochettes de MORCEAUX, enfants du meuble : tranche vers l'avant, scène vers
    la droite. Elles sortent vers x local négatif, de `pf_course`."""
    objets = []
    for (niche, rang), morceau in MORCEAUX.items():
        x0, x1, y0 = places[niche, rang]
        obj = pochette(f"mob_meuble_vinyles_pochette_{morceau.replace('-', '_')}", morceau,
                       r6(x1 - x0), BAS_DE_TRANCHE, col, pf_course=COURSE)
        obj.parent = parent
        obj.location = Vector((r6((x0 + x1) / 2), y0, SOL_NICHE)) - parent.location
        obj.rotation_euler = (0, 0, pi / 2)
        objets.append(obj)
        print(f"  {obj.name} : niche {niche}, rang {rang}, x {x0:.4f} à {x1:.4f}, tranche y = {y0}")
    return objets


# --- Meuble et disque ----------------------------------------------------------------------------

def meuble(col):
    """`mob_meuble_vinyles` : structure, pochettes, livres, enceinte, platine et support
    en un seul maillage."""
    o = ORIGINE
    pochettes_, compte, places = pochettes(o)
    platine_, bas_tete = platine(o)
    parties = {
        "structure": [structure(o)],
        "pochettes": pochettes_,
        "livres": livres(o),
        "enceinte": enceinte(o),
        "platine": platine_,
        "support": support(o),
    }
    tris = {nom: sum(triangles_bm(b) for b in p) for nom, p in parties.items()}
    print(f"mob_meuble_vinyles : x {EXT_X}, y {EXT_Y}, z {EXT_Z} ; montants {MONTANT} m, "
          f"niches x {NICHES_X}, de z = {SOL_NICHE} à {DESSUS[0]} ; fond {FOND} m ; plinthe y "
          f"{PLINTHE_Y} jusqu'à z = {TABLETTE[0]} ; biseau {BISEAU} m")
    obj = assembler("mob_meuble_vinyles", [b for p in parties.values() for b in p], o,
                    CLES_MEUBLE, col)
    extras(obj, pf_section="music")
    return obj, tris, compte, bas_tete, places


def etiquette(bm, z, o):
    """Étiquette plate en `accent`, percée du trou du disque et coupée par une bande vide
    droite, côté y négatif. Partie haute : anneau entre le trou (48 côtés, comme le disque)
    et le bord, coupé en y = -(centre - largeur/2) ; partie basse : segment de disque."""
    c = DISQUE_ORIGINE
    r, (yb, lb) = ETIQUETTE_R, BANDE_VIDE
    y_haut, y_bas = -(yb - lb / 2), -(yb + lb / 2)          # -0,016 et -0,026
    a_h = asin(y_haut / r)                                  # coins de la partie haute
    angles = sorted({*(2 * pi * k / DISQUE_COTES for k in range(DISQUE_COTES)),
                     a_h % (2 * pi), (pi - a_h) % (2 * pi)})
    pas = 2 * pi / DISQUE_COTES

    def trou(a):            # point du bord du trou à 48 côtés, dans la direction a
        k = int(a // pas)
        milieu = (k + 0.5) * pas
        return DISQUE_TROU * cos(pas / 2) / cos(a - milieu)

    def bord(a):            # bord de la partie haute : cercle, ou droite y = y_haut
        s = sin(a)
        return r if s >= y_haut / r - 1e-12 else y_haut / s

    def point(a, rr):
        return bm.verts.new((r6(c.x + rr * cos(a) - o.x), r6(c.y + rr * sin(a) - o.y),
                             r6(z - o.z)))

    dedans = [point(a, trou(a)) for a in angles]
    dehors = [point(a, bord(a)) for a in angles]
    n = len(angles)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((dedans[k], dehors[k], dehors[m], dedans[m])).material_index = D_ACCENT
    a_b = asin(y_bas / r)                                   # coins de la partie basse
    a0, a1 = (pi - a_b), (2 * pi + a_b)                     # de 211° à 329°
    arc = sorted({a0, a1, *(2 * pi * k / DISQUE_COTES for k in range(2 * DISQUE_COTES)
                            if a0 + 1e-9 < 2 * pi * k / DISQUE_COTES < a1 - 1e-9)})
    bm.faces.new([point(a, r) for a in arc]).material_index = D_ACCENT
    return n, len(arc)


def disque(parent, col):
    """Disque fermé (anneau percé pour l'axe) et son étiquette ; enfant du meuble, sans
    rotation, origine sur l'axe au niveau du dessous."""
    o = DISQUE_ORIGINE
    bm = nouveau()
    profil = ((DISQUE_R, 0.0), (DISQUE_R, DISQUE_EP), (DISQUE_TROU, DISQUE_EP),
              (DISQUE_TROU, 0.0), (DISQUE_R, 0.0))
    tour(bm, profil, DISQUE_COTES, o, AXE_Z, AXE_X, D_ECRAN, o)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-7)   # profil refermé
    lisser(bm, 40.0)
    n_haut, n_bas = etiquette(bm, o.z + DISQUE_EP + ETIQUETTE_DEVANT, o)
    obj = assembler("mob_meuble_vinyles_disque", [bm], Vector((0, 0, 0)), CLES_DISQUE, col)
    obj.parent = parent                         # parent sans rotation
    obj.location = o - parent.location
    extras(obj, pf_anim="rotation")
    print(f"mob_meuble_vinyles_disque : rayon {DISQUE_R}, trou {DISQUE_TROU}, z {o.z:.4f}-"
          f"{o.z + DISQUE_EP:.4f}, {DISQUE_COTES} côtés ; étiquette r {ETIQUETTE_R} à z = "
          f"{o.z + DISQUE_EP + ETIQUETTE_DEVANT:.4f} ({n_haut} quadrilatères et un segment de "
          f"{n_bas} côtés), bande vide y de {-(BANDE_VIDE[0] + BANDE_VIDE[1] / 2):.3f} à "
          f"{-(BANDE_VIDE[0] - BANDE_VIDE[1] / 2):.3f} depuis l'axe ; origine ({o.x:.4f}, "
          f"{o.y:.4f}, {o.z:.4f})")
    return obj


# --- Points de caméra et contrôles -----------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_music` et `cible_music` (règle 20), sans rotation."""
    for nom, (x, y, z) in CAMERAS.items():
        vide = ajouter_objet(nom, None, (decale(x), y, z), col)
        vide.empty_display_size = 0.15


def ferme(obj):
    """Chaque arête du maillage (étiquette exceptée) est dans exactement 2 faces."""
    m = obj.data
    compte = {}
    for p in m.polygons:
        if p.material_index != D_ECRAN:
            continue
        for a, b in p.edge_keys:
            compte[(a, b)] = compte.get((a, b), 0) + 1
    return all(n == 2 for n in compte.values()), len(compte)


def verifier_placement(meuble_, disque_):
    """Tout tient dans BOITE_A10, rien au-dessus du dessus dans la zone libre ; origines,
    rotations ; disque fermé."""
    bpy.context.view_layer.update()
    boite = (decale(BOITE_A10[0]), *BOITE_A10[1:])
    for obj in (meuble_, disque_):
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        dedans = all(a - 1e-6 <= lo and hi <= b + 1e-6
                     for (a, b), lo, hi in zip(boite, mini, maxi))
        (x0, x1), z_max = decale(LIBRE[0]), LIBRE[1]
        libre = sum(1 for p in pts if x0 < p.x < x1 and p.z > z_max + 1e-6)
        o = obj.matrix_world.translation
        rot = tuple(round(v, 6) for v in obj.matrix_world.to_euler())
        print(f"Placement : {obj.name:<26} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : {'dedans' if dedans else 'DEHORS'}"
              f" ; sommets au-dessus de la zone libre : {libre} ; origine ({o.x:.4f}, {o.y:.4f},"
              f" {o.z:.4f}), rotation {rot}")
        if not dedans or libre:
            raise RuntimeError(f"ERREUR : {obj.name} sort de sa boîte ou de la zone permise")
        if any(rot):
            raise RuntimeError(f"ERREUR : {obj.name} est tourné")
    attendue = Vector((decale(DISQUE_ORIGINE.x), DISQUE_ORIGINE.y, DISQUE_ORIGINE.z))
    if (disque_.matrix_world.translation - attendue).length > 1e-6:
        raise RuntimeError("ERREUR : origine du disque mal placée")
    ok, n = ferme(disque_)
    print(f"Disque fermé (chaque arête de l'anneau dans 2 faces) : {'oui' if ok else 'NON'} "
          f"({n} arêtes)")
    if not ok:
        raise RuntimeError("ERREUR : le disque n'est pas fermé")


def main():
    blend = ASSETS / "blend" / "a10_meuble_vinyles.blend"
    ouvrir_blend(blend)

    mobilier = collection("MOBILIER")
    cameras = collection("CAMERAS")
    col = collection_propre("A10_MEUBLE_VINYLES", mobilier)
    col_cam = collection_propre("A10_MEUBLE_VINYLES_CAMERAS", cameras)

    dessiner_affiches(AFFICHES)
    meuble_, tris, compte, bas_tete, places = meuble(col)
    disque_ = disque(meuble_, col)
    mobiles = pochettes_mobiles(meuble_, places, col)
    pose_platine(meuble_, col)
    meuble_.location.x = decale(meuble_.location.x)     # ses enfants suivent
    print(f"Décalage d'A11 : meuble et disque déplacés de {DECALAGE_X} m en x ; meuble de "
          f"x = {decale(EXT_X[0])} à {decale(EXT_X[1])}")
    points_camera(col_cam)

    maillages = sorted((o for o in col.all_objects if o.type == "MESH"), key=lambda o: o.name)
    for obj in sorted(col.all_objects, key=lambda o: o.name) + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_placement(meuble_, disque_)
    jeu_tete = r6(bas_tete - (DISQUE_ORIGINE.z + DISQUE_EP))
    print(f"Tête de lecture : {jeu_tete * 1000:.1f} mm au-dessus du disque")

    n = verifier_budget(col, BUDGET, nom=ETAPE)
    print(f"Triangles visés : moins de {VISEE} : {'oui' if n < VISEE else 'NON'}")
    tris["disque"] = triangles_objet(disque_)
    tris["pochettes mobiles"] = sum(triangles_objet(obj) for obj in mobiles)
    print("Triangles par partie : " + " ; ".join(f"{k} {v}" for k, v in tris.items()))
    total_prim = 0
    for obj in maillages:
        p = primitives(obj)
        total_prim += p
        print(f"  {obj.name:<28} {triangles_objet(obj):>5} triangles, {p} primitive(s)")
    print(f"Primitives (appels de dessin) A10 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A09) + {total_prim} (A10) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")
    print(f"Pochettes par niche : {compte}")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children:
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a10.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A10_MEUBLE_VINYLES, {len(col_cam.all_objects)} dans A10_MEUBLE_VINYLES_CAMERAS et "
          f"{len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a10.glb", [mobilier, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
