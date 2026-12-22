"""A04 : poste informatique, posé sur le bureau d'A03.

Écran incurvé cliquable `obj_ecran` (section skills), avec ses 5 fenêtres en relief, son
pied et son bandeau LED ; décor : grand tapis de bureau, clavier, souris, horloge, pot à
crayons et pile de livres. Point de caméra `cam_skills` et sa cible `cible_skills`
(règle 20). L'aperçu montre aussi A01, A02 et A03, importés dans APERCU_CONTEXTE, jamais
exportée. Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, radians, sin, sqrt, tan
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (ajouter_objet, assembler, biseauter, cellules, collection,
                    collection_propre, dans_une, doublons, extras, faces_contre, lisser,
                    nouveau, ouvrir_blend, pave, piece, primitives, r6, retirer, toutes,
                    triangles_objet, uv_bake, verifier_budget)

ETAPE = "A04"
BUDGET = 12000                                  # objets et décor additionnés (règle 8)
PRIMITIVES_MAX = 19                             # 18, plus `ecran_allume` (A14, règle 36)
# Émission : `led` garde la valeur d'A01 (matériau partagé) ; `ecran` éteint ;
# `ecran_allume` éclaire la face avant de la dalle (règle 36, A14).
EMISSION = {"led": 0.1, "ecran": 0.0, "ecran_allume": 0.4}
PLATEAU_Z = 0.75                                # dessus du plateau d'A03

# --- Écran (repère de la pièce, règle 17) ------------------------------------------
ORIGINE_ECRAN = Vector((0.17, 2.1, PLATEAU_Z))
# Dalle construite à plat (face avant en x = 0,20), puis courbée.
DALLE_X, DALLE_Y, DALLE_Z = (0.17, 0.20), (1.7, 2.5), (0.90, 1.25)
CENTRE_Y = 2.1                                  # milieu de la dalle
RAYON_COURBURE = 1.5                            # concave vers la chaise (x positif)
COLONNES_DALLE = 12
NORMALE_AVANT = 0.8                             # face avant et premier segment du biseau
BISEAU_DALLE, SEGMENTS_DALLE = 0.005, 2
# Index des matériaux de `obj_ecran`.
ECRAN, BLANC, ACCENT, LED, ALLUME = 0, 1, 2, 3, 4

# Fenêtres en relief : (nombre, largeur, (z0, z1)) par rangée, centrées sur CENTRE_Y.
RANGEES_FENETRES = ((3, 0.22, (1.085, 1.215)), (2, 0.34, (0.935, 1.065)))
ECART_FENETRES = 0.02
RELIEF_FENETRE = 0.002                          # corps, sur la dalle
RELIEF_DETAIL = 0.001                           # barres et lignes, en plus du corps
HAUT_BARRE = 0.02                               # barre de titre, en haut de la fenêtre
HAUT_LIGNE = 0.012
MARGE_LIGNE = 0.015                             # du bord gauche de la fenêtre (y petit)
# Longueur des 3 lignes, en part de la largeur utile, pour chaque fenêtre.
LONGUEURS_LIGNES = ((0.80, 0.55, 0.70), (0.60, 0.85, 0.45), (0.70, 0.40, 0.80),
                    (0.85, 0.60, 0.35), (0.50, 0.75, 0.65))
COLONNE_MAX = 0.07                              # au-delà, la corde s'écarte de la courbe

# Pied, en `ecran`.
SOCLE = ((0.06, 0.28), (1.97, 2.23), (PLATEAU_Z, 0.762))
COLONNE = ((0.10, 0.13), (2.07, 2.13), (0.762, 1.10))
BRAS = ((0.13, 0.17), (2.08, 2.12), (1.04, 1.08))  # jusqu'au dos de la dalle
BISEAU_PIED, SEGMENTS_PIED = 0.003, 1

# Bandeau LED au dos de la dalle (relief de 0,004 m vers le mur).
BANDEAU = ((0.166, 0.17), (1.80, 2.40), (1.17, 1.18))

# --- Décor -------------------------------------------------------------------------
TAPIS = ((0.30, 0.66), (1.65, 2.55), (PLATEAU_Z, 0.754))
COIN_TAPIS = 0.01                               # coins coupés

CLAVIER = ((0.465, 0.595), (1.84, 2.20), (0.754, 0.770))
BISEAU_CLAVIER, SEGMENTS_CLAVIER = 0.003, 1
HAUT_TOUCHE = 0.006
ECART_TOUCHES = 0.003
MARGE_TOUCHES = 0.008                           # du bord du clavier aux touches
RANGEES_TOUCHES, TOUCHES_RANGEE = 4, 13         # puis la rangée du bas
RANGEE_BAS = (3, 3)                             # touches de part et d'autre de l'espace
BISEAU_TOUCHE, SEGMENTS_TOUCHE = 0.003, 1

SOURIS_CENTRE = (0.53, 2.33)
SOURIS_LONG, SOURIS_LARGE, SOURIS_HAUT = 0.11, 0.06, 0.034   # x, y, z
SOURIS_Z = 0.754                                # posée sur le tapis
SOURIS_SEGMENTS, SOURIS_ANNEAUX = 16, 6
SOURIS_BOSSE = 0.012                            # sommet décalé vers la paume (x positif)

HORLOGE = ((0.175, 0.225), (1.54, 1.66), (PLATEAU_Z, 0.82))
RELIEF_CHIFFRES = 0.001                         # le corps s'arrête 0,001 m avant x = 0,225
BISEAU_HORLOGE, SEGMENTS_HORLOGE = 0.005, 2
HEURE = "17:30"
CHIFFRE_LARGEUR, CHIFFRE_HAUTEUR, CHIFFRE_TRAIT = 0.018, 0.036, 0.004
ECART_CHIFFRES = 0.005
DEUX_POINTS = 0.004                             # côté d'un point
DEUX_POINTS_Z = (0.3, 0.7)                      # en part de la hauteur des chiffres

POT_CENTRE = (0.27, 2.62)
POT_RAYON, POT_HAUT, POT_SEGMENTS = 0.035, 0.10, 12
POT_PAROI, POT_FOND = 0.006, 0.006
BISEAU_POT, SEGMENTS_POT = 0.003, 1             # bord extérieur du haut
# Crayons : (direction du pied depuis l'axe en degrés, inclinaison en degrés, z de la pointe).
CRAYONS = ((40.0, 3.0, 0.94), (130.0, 5.0, 0.925), (225.0, 0.0, 0.932), (310.0, 4.0, 0.915))
CRAYON_DECALAGE = 0.014                         # du pied à l'axe du pot
CRAYON_RAYON = 0.0035                           # crayon hexagonal
CRAYON_BOIS, CRAYON_MINE = 0.016, 0.005         # longueurs du cône de bois et de la mine
CRAYON_RAYON_MINE = 0.0012
CRAYON_JEU = 0.0002                             # au-dessus du fond
JEU_PAROI = 0.001                               # jeu minimal entre crayon et paroi

LIVRES_BOITE = ((0.06, 0.205), (2.68, 2.88), (PLATEAU_Z, 0.83))
LIVRES_ORIGINE = Vector((0.1325, 2.78, PLATEAU_Z))
# Du bas vers le haut : (largeur x, longueur y, épaisseur, rotation en degrés, centre, clé).
LIVRES = ((0.140, 0.190, 0.028, 0.0, (0.1325, 2.780), "accent"),
          (0.120, 0.170, 0.024, 4.0, (0.135, 2.775), "plante"),
          (0.095, 0.145, 0.026, -3.0, (0.133, 2.780), "noyer"))
COUVERTURE = 0.003                              # plats et dos
RETRAIT_PAGES = 0.003
CLES_LIVRES = ["accent", "plante", "noyer", "tapis"]

# --- Places réservées à A05 (aucun sommet d'A04 au-dessus du plateau) ----------------
RESERVES = {"lampe": ((0.04, 0.26), (2.92, 3.08)), "mug et carnet": ((0.34, 0.66), (2.60, 3.06))}
PLATEAU_UTILE = ((0.0, 0.69), (1.51, 3.09))     # plateau hors de son biseau

# --- Points de caméra (règles 16 et 20) ---------------------------------------------
CAMERAS = {"cam_skills": (1.0, 2.1, 1.2), "cible_skills": (0.20, 2.1, 1.075)}

# Aperçu : la pièce d'A01, le pilier et la fenêtre d'A02, le bureau et la chaise d'A03.
CONTEXTE = [ASSETS / "export" / n for n in ("a01.glb", "a02.glb", "a03.glb")]


# --- Courbure de l'écran ----------------------------------------------------------------

COUPES = tuple(r6(DALLE_Y[0] + k * (DALLE_Y[1] - DALLE_Y[0]) / COLONNES_DALLE)
               for k in range(COLONNES_DALLE + 1))


def fleche(y):
    """Avancée (vers x positif) de l'arc de rayon RAYON_COURBURE, à la hauteur y."""
    u = y - CENTRE_Y
    return RAYON_COURBURE - sqrt(RAYON_COURBURE ** 2 - u * u)


FLECHES = tuple(fleche(y) for y in COUPES)


def decalage(y):
    """Avancée de la dalle facettée : exacte aux coupes, linéaire entre deux coupes.

    Dans une colonne, le décalage est affine : une face plane reste plane, et une pièce
    découpée aux mêmes coupes reste plaquée sur la dalle.
    """
    if y <= COUPES[0]:
        return FLECHES[0]
    for k in range(COLONNES_DALLE):
        y0, y1 = COUPES[k], COUPES[k + 1]
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return FLECHES[k] + t * (FLECHES[k + 1] - FLECHES[k])
    return FLECHES[-1]


def courber(bm, origine, filtre=None):
    """Courbe les sommets (tous, ou ceux que `filtre` retient) : x += decalage(y)."""
    for v in bm.verts:
        if filtre is None or filtre(v):
            v.co.x += decalage(v.co.y + origine.y)


def coupes(y0, y1):
    """Coupes d'une pièce en relief : ses bords et les coupes de la dalle entre eux."""
    ys = sorted({r6(y0), r6(y1), *(c for c in COUPES if y0 < c < y1)})
    plus_large = max(b - a for a, b in zip(ys, ys[1:]))
    if plus_large > COLONNE_MAX + 1e-9:
        raise RuntimeError(f"ERREUR : colonne de {plus_large:.4f} m (> {COLONNE_MAX})")
    return tuple(ys)


DALLE_PLATE = (DALLE_X, DALLE_Y, DALLE_Z)


def relief(boite, origine, index_mat, cachees):
    """Pièce mince sans biseau (trop fine), découpée aux coupes de la dalle, courbée."""
    (x0, x1), (y0, y1), z = boite
    grille = ((x0, x1), coupes(y0, y1), z)
    bm = piece(grille, toutes(grille), origine, index_mat=index_mat, cachees=cachees)
    courber(bm, origine)
    lisser(bm)
    return bm


def fenetres():
    """Les 5 fenêtres : ((y0, y1), (z0, z1)), rangée du haut puis rangée du bas."""
    res = []
    for nombre, largeur, z in RANGEES_FENETRES:
        total = nombre * largeur + (nombre - 1) * ECART_FENETRES
        debut = CENTRE_Y - total / 2
        for i in range(nombre):
            y0 = debut + i * (largeur + ECART_FENETRES)
            res.append(((r6(y0), r6(y0 + largeur)), z))
    return res


def fenetre(n, y, z, origine):
    """Corps blanc, barre de titre et 3 lignes de contenu, en relief sur la dalle."""
    (y0, y1), (z0, z1) = y, z
    xf = DALLE_X[1]
    xc = r6(xf + RELIEF_FENETRE)
    xd = r6(xc + RELIEF_DETAIL)
    corps = ((xf, xc), y, z)
    pieces = [
        relief(corps, origine, BLANC, cachees=lambda p: p.x < xf),
        relief(((xc, xd), y, (r6(z1 - HAUT_BARRE), z1)), origine, ACCENT,
               cachees=dans_une(corps)),
    ]
    utile = (y1 - y0) - 2 * MARGE_LIGNE
    haut = z1 - HAUT_BARRE
    espace = (z1 - z0 - HAUT_BARRE - 3 * HAUT_LIGNE) / 4
    for i, part in enumerate(LONGUEURS_LIGNES[n]):
        dessus = haut - espace * (i + 1) - HAUT_LIGNE * i
        ligne = ((xc, xd), (r6(y0 + MARGE_LIGNE), r6(y0 + MARGE_LIGNE + part * utile)),
                 (r6(dessus - HAUT_LIGNE), r6(dessus)))
        pieces.append(relief(ligne, origine, ECRAN, cachees=dans_une(corps)))
    return pieces


def ecran(col):
    """`obj_ecran` : dalle incurvée, 5 fenêtres, pied et bandeau LED."""
    o = ORIGINE_ECRAN
    grille = (DALLE_X, COUPES, DALLE_Z)
    dalle = piece(grille, toutes(grille), o, index_mat=ECRAN, biseau=BISEAU_DALLE,
                  segments=SEGMENTS_DALLE)
    courber(dalle, o)
    lisser(dalle)
    # Face avant allumée (règle 36). Le premier segment du biseau, lissé avec elle, la suit :
    # sinon leurs sommets communs seraient dédoublés dans le .glb.
    for f in dalle.faces:
        if f.normal.x > NORMALE_AVANT:
            f.material_index = ALLUME
    pieces = [dalle]
    for n, (y, z) in enumerate(fenetres()):
        pieces += fenetre(n, y, z, o)

    pied = dict(index_mat=ECRAN, biseau=BISEAU_PIED, segments=SEGMENTS_PIED)
    pieces.append(pave(SOCLE, o, cachees=lambda p: p.z < PLATEAU_Z, **pied))
    pieces.append(pave(COLONNE, o, cachees=dans_une(SOCLE), **pied))
    grille_bras = (BRAS[0], coupes(*BRAS[1]), BRAS[2])
    bras = piece(grille_bras, toutes(grille_bras), o,
                 cachees=dans_une(COLONNE, DALLE_PLATE), **pied)
    # Seul le bout du bras, contre le dos de la dalle, suit la courbure.
    courber(bras, o, filtre=lambda v: v.co.x + o.x > BRAS[0][1] - 1e-6)
    pieces.append(bras)

    pieces.append(relief(BANDEAU, o, LED, cachees=dans_une(DALLE_PLATE)))

    obj = assembler("obj_ecran", pieces, o, ["ecran", "blanc_meuble", "accent", "led",
                                              "ecran_allume"], col, EMISSION)
    extras(obj, pf_section="skills")
    bord = DALLE_X[1] + fleche(DALLE_Y[1])
    print(f"obj_ecran : face avant en x = {DALLE_X[1]:.3f} au milieu, {bord:.4f} aux bords "
          f"(y = {DALLE_Y[0]} et {DALLE_Y[1]}) ; {COLONNES_DALLE} colonnes de "
          f"{(DALLE_Y[1] - DALLE_Y[0]) / COLONNES_DALLE:.4f} m")
    for n, (y, z) in enumerate(fenetres()):
        print(f"  fenêtre {n + 1} : y de {y[0]:.3f} à {y[1]:.3f}, z de {z[0]:.3f} à {z[1]:.3f}, "
              f"{len(coupes(*y)) - 1} colonnes")
    return obj


# --- Décor ----------------------------------------------------------------------------

def centre_base(boite):
    """Centre de la base d'une boîte, à la hauteur où elle est posée."""
    (x0, x1), (y0, y1), (z0, _) = boite
    return Vector((r6((x0 + x1) / 2), r6((y0 + y1) / 2), z0))


def tapis(col):
    """`deco_tapis_bureau` : plaque mince aux coins coupés ; le dessous est retiré."""
    o = centre_base(TAPIS)
    (x0, x1), (y0, y1), (z0, z1) = TAPIS
    c = COIN_TAPIS
    contour = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c),
               (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    bm = nouveau()
    bas = [bm.verts.new((r6(x) - o.x, r6(y) - o.y, 0.0)) for x, y in contour]
    haut = [bm.verts.new((r6(x) - o.x, r6(y) - o.y, r6(z1 - z0))) for x, y in contour]
    bm.faces.new(haut)                                    # sens trigonométrique : vers +z
    for n in range(len(contour)):
        m = (n + 1) % len(contour)
        bm.faces.new((bas[n], bas[m], haut[m], haut[n]))
    return assembler("deco_tapis_bureau", [bm], o, ["ecran"], col, EMISSION)


def clavier(col):
    """`deco_clavier` : corps biseauté et 59 touches en `chaise`, dessous retirés."""
    o = centre_base(CLAVIER)
    (x0, x1), (y0, y1), (z0, z1) = CLAVIER
    pieces = [pave(CLAVIER, o, biseau=BISEAU_CLAVIER, segments=SEGMENTS_CLAVIER,
                   cachees=lambda p: p.z < z0)]
    rangees = RANGEES_TOUCHES + 1
    ux0, uy0 = x0 + MARGE_TOUCHES, y0 + MARGE_TOUCHES
    profondeur = (x1 - x0 - 2 * MARGE_TOUCHES - (rangees - 1) * ECART_TOUCHES) / rangees
    largeur = (y1 - y0 - 2 * MARGE_TOUCHES - (TOUCHES_RANGEE - 1) * ECART_TOUCHES) / TOUCHES_RANGEE
    # Barre d'espace : le reste de la rangée du bas, avec un écart de chaque côté.
    espace = (y1 - y0 - 2 * MARGE_TOUCHES - sum(RANGEE_BAS) * (largeur + ECART_TOUCHES))
    touches = []
    for r in range(rangees):
        xa = ux0 + r * (profondeur + ECART_TOUCHES)
        if r < RANGEES_TOUCHES:
            largeurs = [largeur] * TOUCHES_RANGEE
        else:
            largeurs = [largeur] * RANGEE_BAS[0] + [espace] + [largeur] * RANGEE_BAS[1]
        ya = uy0
        for w in largeurs:
            touches.append(((r6(xa), r6(xa + profondeur)), (r6(ya), r6(ya + w)),
                            (z1, r6(z1 + HAUT_TOUCHE))))
            ya += w + ECART_TOUCHES
    for t in touches:
        pieces.append(pave(t, o, index_mat=1, biseau=BISEAU_TOUCHE, segments=SEGMENTS_TOUCHE,
                           cachees=lambda p: p.z < z1))
    print(f"deco_clavier : {len(touches)} touches de {profondeur:.4f} x {largeur:.4f} m, "
          f"barre d'espace de {espace:.4f} m ; touches de x = {touches[0][0][0]:.4f} à "
          f"{touches[-1][0][1]:.4f}, y = {touches[0][1][0]:.4f} à {touches[-1][1][1]:.4f}")
    return assembler("deco_clavier", pieces, o, ["blanc_meuble", "chaise"], col, EMISSION)


def souris(col):
    """`deco_souris` : demi-ellipsoïde bombé, sommet décalé vers la paume, lissé."""
    o = Vector((*SOURIS_CENTRE, SOURIS_Z))
    ax, ay, h = SOURIS_LONG / 2, SOURIS_LARGE / 2, SOURIS_HAUT
    bm = nouveau()
    anneaux = []
    for k in range(SOURIS_ANNEAUX):
        theta = (pi / 2) * k / SOURIS_ANNEAUX
        rho, z = cos(theta), h * sin(theta)
        anneau = []
        for n in range(SOURIS_SEGMENTS):
            phi = 2 * pi * n / SOURIS_SEGMENTS
            anneau.append(bm.verts.new((r6(ax * rho * cos(phi) + SOURIS_BOSSE * sin(theta)),
                                        r6(ay * rho * sin(phi)), r6(z))))
        anneaux.append(anneau)
    sommet = bm.verts.new((r6(SOURIS_BOSSE), 0.0, r6(h)))
    for bas, haut in zip(anneaux, anneaux[1:]):
        for n in range(SOURIS_SEGMENTS):
            m = (n + 1) % SOURIS_SEGMENTS
            bm.faces.new((bas[n], bas[m], haut[m], haut[n]))
    dernier = anneaux[-1]
    for n in range(SOURIS_SEGMENTS):
        bm.faces.new((dernier[n], dernier[(n + 1) % SOURIS_SEGMENTS], sommet))
    lisser(bm)
    return assembler("deco_souris", [bm], o, ["blanc_meuble"], col, EMISSION)


SEGMENTS_7 = {"0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg",
              "5": "acdfg", "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg"}
# Cellules (colonne en y, rangée en z) de chaque segment, sur une grille de 3 x 5.
CELLULES_7 = {"a": ((0, 4), (1, 4), (2, 4)), "b": ((2, 2), (2, 3), (2, 4)),
              "c": ((2, 0), (2, 1), (2, 2)), "d": ((0, 0), (1, 0), (2, 0)),
              "e": ((0, 0), (0, 1), (0, 2)), "f": ((0, 2), (0, 3), (0, 4)),
              "g": ((0, 2), (1, 2), (2, 2))}


def chiffre(caractere, y0, z0, xs, origine):
    """Un chiffre à 7 segments, d'un seul volume (sans face interne), en `led`.

    Lu depuis la chaise (x positif) : la gauche du lecteur est du côté y petit.
    """
    w, h, t = CHIFFRE_LARGEUR, CHIFFRE_HAUTEUR, CHIFFRE_TRAIT
    ys = tuple(r6(v) for v in (y0, y0 + t, y0 + w - t, y0 + w))
    zs = tuple(r6(v) for v in (z0, z0 + t, z0 + h / 2 - t / 2, z0 + h / 2 + t / 2,
                               z0 + h - t, z0 + h))
    pleines = {(0, j, k) for s in SEGMENTS_7[caractere] for j, k in CELLULES_7[s]}
    return piece((xs, ys, zs), pleines, origine, index_mat=2,
                 cachees=lambda p: p.x < xs[0])


def horloge(col):
    """`deco_horloge` : corps en noyer, face avant en `ecran`, 17:30 en relief en `led`."""
    o = centre_base(HORLOGE)
    (x0, x1), y, z = HORLOGE
    xc = r6(x1 - RELIEF_CHIFFRES)
    corps = ((x0, xc), y, z)
    bm = pave(corps, o, biseau=BISEAU_HORLOGE, segments=SEGMENTS_HORLOGE,
              cachees=lambda p: p.z < PLATEAU_Z)
    bm.normal_update()
    faces_avant = [f for f in bm.faces if f.normal.x > 0.99]
    for f in faces_avant:
        f.material_index = 1                              # face avant en `ecran`
    pieces = [bm]

    w = CHIFFRE_LARGEUR
    largeur = 4 * w + 4 * ECART_CHIFFRES + DEUX_POINTS
    y0 = (y[0] + y[1]) / 2 - largeur / 2
    z0 = (z[0] + z[1]) / 2 - CHIFFRE_HAUTEUR / 2
    xs = (xc, x1)
    ya = y0
    for caractere in HEURE:
        if caractere == ":":
            for part in DEUX_POINTS_Z:
                zc = z0 + part * CHIFFRE_HAUTEUR
                pieces.append(pave((xs, (r6(ya), r6(ya + DEUX_POINTS)),
                                    (r6(zc - DEUX_POINTS / 2), r6(zc + DEUX_POINTS / 2))), o,
                                   index_mat=2, cachees=lambda p: p.x < xc))
            ya += DEUX_POINTS + ECART_CHIFFRES
        else:
            pieces.append(chiffre(caractere, ya, z0, xs, o))
            ya += w + ECART_CHIFFRES
    plat_y = (y[0] + BISEAU_HORLOGE, y[1] - BISEAU_HORLOGE)
    plat_z = (z[0] + BISEAU_HORLOGE, z[1] - BISEAU_HORLOGE)
    fin = ya - ECART_CHIFFRES
    if not (plat_y[0] < y0 and fin < plat_y[1] and plat_z[0] < z0
            and z0 + CHIFFRE_HAUTEUR < plat_z[1]):
        raise RuntimeError("ERREUR : les chiffres de l'horloge sortent de sa face avant")
    print(f"deco_horloge : « {HEURE} » de y = {y0:.4f} à {fin:.4f}, z = {z0:.4f} à "
          f"{z0 + CHIFFRE_HAUTEUR:.4f}, sur la face plate y {plat_y[0]:.3f}..{plat_y[1]:.3f}, "
          f"z {plat_z[0]:.3f}..{plat_z[1]:.3f} ({len(faces_avant)} face avant en ecran)")
    return assembler("deco_horloge", pieces, o, ["noyer", "ecran", "led"], col, EMISSION)


def pot(origine):
    """Pot creux à 12 côtés, avec un fond ; le dessous (contre le plateau) n'existe pas."""
    bm = nouveau()
    cx, cy = POT_CENTRE[0] - origine.x, POT_CENTRE[1] - origine.y
    r_in = POT_RAYON - POT_PAROI

    def cercle(r, z):
        return [bm.verts.new((r6(cx + r * cos(2 * pi * n / POT_SEGMENTS)),
                              r6(cy + r * sin(2 * pi * n / POT_SEGMENTS)), r6(z)))
                for n in range(POT_SEGMENTS)]

    ext_bas, ext_haut = cercle(POT_RAYON, 0.0), cercle(POT_RAYON, POT_HAUT)
    int_haut, int_bas = cercle(r_in, POT_HAUT), cercle(r_in, POT_FOND)
    for n in range(POT_SEGMENTS):
        m = (n + 1) % POT_SEGMENTS
        bm.faces.new((ext_bas[n], ext_bas[m], ext_haut[m], ext_haut[n]))    # extérieur
        bm.faces.new((ext_haut[n], ext_haut[m], int_haut[m], int_haut[n]))  # bord
        bm.faces.new((int_bas[m], int_bas[n], int_haut[n], int_haut[m]))    # intérieur
    bm.faces.new(int_bas)                                                    # fond
    bord = [bm.edges.get((ext_haut[n], ext_haut[(n + 1) % POT_SEGMENTS]))
            for n in range(POT_SEGMENTS)]
    biseauter(bm, BISEAU_POT, SEGMENTS_POT, bord)
    lisser(bm, 35.0)                       # côtés à 30° : lissés ; bords et biseau : vifs
    return bm


def crayon(direction, inclinaison, z_pointe, origine):
    """Crayon hexagonal penché vers l'extérieur : corps et bois en `parquet`, mine en `ecran`.

    Renvoie le bmesh et le jeu minimal avec la paroi intérieure du pot (en mètres).
    """
    phi, alpha = radians(direction), radians(inclinaison)
    r = CRAYON_RAYON
    pied = Vector((POT_CENTRE[0] + CRAYON_DECALAGE * cos(phi),
                   POT_CENTRE[1] + CRAYON_DECALAGE * sin(phi),
                   PLATEAU_Z + POT_FOND + r * sin(alpha) + CRAYON_JEU))
    longueur = (z_pointe - pied.z) / cos(alpha)
    z_corps = longueur - CRAYON_BOIS - CRAYON_MINE
    bm = nouveau()

    def cercle(rayon, z):
        return [bm.verts.new((rayon * cos(pi * n / 3), rayon * sin(pi * n / 3), z))
                for n in range(6)]

    bas, haut = cercle(r, 0.0), cercle(r, z_corps)
    mine = cercle(CRAYON_RAYON_MINE, z_corps + CRAYON_BOIS)
    pointe = bm.verts.new((0.0, 0.0, longueur))
    bm.faces.new(bas[::-1]).material_index = 1
    for n in range(6):
        m = (n + 1) % 6
        bm.faces.new((bas[n], bas[m], haut[m], haut[n])).material_index = 1
        bm.faces.new((haut[n], haut[m], mine[m], mine[n])).material_index = 1
        bm.faces.new((mine[n], mine[m], pointe)).material_index = 2
    axe = Vector((-sin(phi), cos(phi), 0.0))
    matrice = Matrix.Translation(pied - origine) @ Matrix.Rotation(alpha, 4, axe)
    bmesh.ops.transform(bm, matrix=matrice, verts=bm.verts)
    lisser(bm, 35.0)                       # hexagone à 60° : faces vives

    # Jeu avec la paroi : apothème du 12-gone intérieur, à la hauteur du bord du pot.
    apotheme = (POT_RAYON - POT_PAROI) * cos(pi / POT_SEGMENTS)
    z_bord = POT_HAUT - (pied.z - origine.z)
    d_bord = CRAYON_DECALAGE + z_bord * tan(alpha)
    jeu = apotheme - d_bord - r / cos(alpha)
    return bm, jeu


def pot_crayons(col):
    """`deco_pot_crayons` : pot en `accent` et 4 crayons qui ne touchent pas la paroi."""
    o = Vector((*POT_CENTRE, PLATEAU_Z))
    pieces = [pot(o)]
    jeux = []
    for direction, inclinaison, z_pointe in CRAYONS:
        bm, jeu = crayon(direction, inclinaison, z_pointe, o)
        if jeu < JEU_PAROI:
            raise RuntimeError(f"ERREUR : crayon à {jeu:.4f} m de la paroi (< {JEU_PAROI})")
        jeux.append(jeu)
        pieces.append(bm)
    print("deco_pot_crayons : jeu entre crayons et paroi, au bord du pot : "
          + ", ".join(f"{j * 1000:.1f} mm" for j in jeux))
    return assembler("deco_pot_crayons", pieces, o, ["accent", "parquet", "ecran"], col,
                     EMISSION)


def repere_livre(livre, z_bas):
    """Matrice du livre (repère local centré sur sa base) dans le repère de la pièce."""
    _, _, _, angle, (cx, cy), _ = livre
    return Matrix.Translation((cx, cy, z_bas)) @ Matrix.Rotation(radians(angle), 4, "Z")


def dans_livre(livre, z_bas):
    """Prédicat : le point est strictement dans le volume du livre posé à `z_bas`."""
    largeur, longueur, epaisseur = livre[:3]
    inverse = repere_livre(livre, z_bas).inverted()

    def test(p):
        q = inverse @ Vector(p)
        return (abs(q.x) < largeur / 2 and abs(q.y) < longueur / 2
                and 0 < q.z < epaisseur)
    return test


def livre(n, livre_, z_bas, support, origine):
    """Un livre couché : plats et dos en couleur, pages en `tapis` en retrait."""
    largeur, longueur, epaisseur, _, _, cle = livre_
    c, rp = COUVERTURE, RETRAIT_PAGES
    xs = (-largeur / 2, -largeur / 2 + rp, largeur / 2 - c, largeur / 2)   # dos en x positif
    ys = (-longueur / 2, -longueur / 2 + rp, longueur / 2 - rp, longueur / 2)
    zs = (0.0, c, epaisseur - c, epaisseur)
    grille = tuple(tuple(r6(v) for v in g) for g in (xs, ys, zs))
    vides = {(i, j, 1) for i in (0, 1) for j in range(3) if i == 0 or j != 1}
    bm = nouveau()
    cellules(bm, grille, toutes(grille) - vides, Vector((0, 0, 0)),
             CLES_LIVRES.index(cle))
    e = 1e-7
    for f in bm.faces:
        p = f.calc_center_median()
        if (xs[1] - e <= p.x <= xs[2] + e and ys[1] - e <= p.y <= ys[2] + e
                and zs[1] + e < p.z < zs[2] - e):
            f.material_index = CLES_LIVRES.index("tapis")
    repere = Matrix.Translation(-origine) @ repere_livre(livre_, z_bas)
    bmesh.ops.transform(bm, matrix=repere, verts=bm.verts)
    dessous = faces_contre(bm, origine, support)
    if len(dessous) != 9:
        raise RuntimeError(f"ERREUR : livre {n + 1} : {len(dessous)} faces du dessous "
                           "posées sur leur support, au lieu de 9")
    retirer(bm, dessous)
    return bm


def livres(col):
    """`deco_livres` : 3 livres couchés, empilés, tournés de quelques degrés."""
    o = LIVRES_ORIGINE
    pieces = []
    z = PLATEAU_Z
    support = lambda p: p.z < PLATEAU_Z                   # noqa: E731
    for n, l in enumerate(LIVRES):
        pieces.append(livre(n, l, z, support, o))
        support = dans_livre(l, z)
        z += l[2]
    obj = assembler("deco_livres", pieces, o, CLES_LIVRES, col, EMISSION)
    points = [o + v.co for v in obj.data.vertices]        # objet sans rotation
    mini = [min(p[i] for p in points) for i in range(3)]
    maxi = [max(p[i] for p in points) for i in range(3)]
    if not all(a - 1e-6 <= lo and hi <= b + 1e-6
               for (a, b), lo, hi in zip(LIVRES_BOITE, mini, maxi)):
        raise RuntimeError(f"ERREUR : les livres sortent de leur boîte ({mini}, {maxi})")
    print(f"deco_livres : x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}..{maxi[1]:.4f}, "
          f"z {mini[2]:.4f}..{maxi[2]:.4f} (boîte x 0,06..0,205, y 2,68..2,88, z 0,75..0,83)")
    return obj


# --- Points de caméra ---------------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_skills` et `cible_skills` (règle 20), sans rotation."""
    for nom, position in CAMERAS.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def verifier_reserves(objets):
    """Aucun sommet d'A04 au-dessus du plateau dans les places réservées à A05."""
    bpy.context.view_layer.update()                       # matrices monde à jour
    for nom, ((x0, x1), (y0, y1)) in RESERVES.items():
        dedans = [o.name for o in objets for v in o.data.vertices
                  for p in [o.matrix_world @ v.co]
                  if x0 <= p.x <= x1 and y0 <= p.y <= y1 and p.z > PLATEAU_Z]
        if dedans:
            raise RuntimeError(f"ERREUR : place réservée ({nom}) occupée par {set(dedans)}")
        print(f"Place réservée à A05 ({nom}) : vide")


def main():
    blend = ASSETS / "blend" / "a04_poste_informatique.blend"
    ouvrir_blend(blend)

    objets = collection("OBJETS")
    decor = collection("DECOR")
    cameras = collection("CAMERAS")
    col = collection_propre("A04_POSTE_INFORMATIQUE", objets)
    col_deco = collection_propre("A04_POSTE_INFORMATIQUE_DECOR", decor)
    col_cam = collection_propre("A04_POSTE_INFORMATIQUE_CAMERAS", cameras)

    ecran(col)
    tapis(col_deco)
    clavier(col_deco)
    souris(col_deco)
    horloge(col_deco)
    pot_crayons(col_deco)
    livres(col_deco)
    points_camera(col_cam)

    maillages = sorted(list(col.all_objects) + list(col_deco.all_objects),
                       key=lambda o: o.name)
    for obj in maillages + list(col_cam.all_objects):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_reserves(maillages)

    verifier_budget([col, col_deco], BUDGET, nom=ETAPE)
    total_prim = 0
    for obj in maillages:
        n = primitives(obj)
        total_prim += n
        print(f"  {obj.name:<20} {triangles_objet(obj):>5} triangles, {n} primitive(s)")
    print(f"Primitives (appels de dessin) A04 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children or obj.type == "EMPTY":
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<22} {obj.type:<5} parent {parent:<12} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a04.png", [col, col_deco, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A04_POSTE_INFORMATIQUE, {len(col_deco.all_objects)} dans "
          f"A04_POSTE_INFORMATIQUE_DECOR, {len(col_cam.all_objects)} dans "
          f"A04_POSTE_INFORMATIQUE_CAMERAS et {len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a04.glb", [objets, decor, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
