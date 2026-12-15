"""A08 : bibliothèque colonne contre le mur gauche, à gauche du bureau (section education).

Meuble `mob_bibliotheque` en noyer (5 niches), avec ses livres fixes et ses petits objets
réunis dans un seul maillage : dictionnaires en série (langues), vases, réveil à cloches
sur 17 h 30, bougie allumée. Quatre livres-diplômes `mob_bibliotheque_livre_1` à `_4`,
objets enfants du meuble, que le site fait sortir au clic (`pf_anim = "livre"`,
`pf_course`, règle 26) ; chacun porte sur son dos deux filets et un sceau rond, le signe
des diplômes. Aucun mot ni lettre : le vrai texte sera en HTML.
Points de caméra `cam_education` et `cible_education` (règle 20).
L'aperçu montre aussi A01 à A07, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, radians, sin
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
                    collection_propre, cylindre, dans_une, doublons, extras,
                    lisser, nouveau, ordonner, ouvrir_blend, piece, primitives, r6, retirer,
                    triangles_objet, union, uv_bake, verifier_budget)

ETAPE = "A08"
BUDGET = 18000
VISEE = 8000                                    # triangles visés (prompt)
PRIMITIVES_MAX = 13                             # meuble 5, livres 2 chacun
PRIMITIVES_AVANT = 62                           # A01 à A07
APPELS_MAX = 100                                # pièce entière (règle 18)
EMISSION = {"led": 0.1, "ecran": 0.0}           # flamme comme A04 et A05 ; `ecran` éteint
# Index des matériaux du meuble.
CLES_MEUBLE = ["noyer", "blanc_meuble", "accent", "plante", "led"]
NOYER, BLANC, ACCENT, PLANTE, LED = range(5)
INDEX = {"noyer": NOYER, "blanc_meuble": BLANC, "accent": ACCENT, "plante": PLANTE, "led": LED}

# --- Meuble (repère de la pièce, règle 17 ; mur gauche, face intérieure en x = 0) --------
ORIGINE = Vector((0.0, 1.05, 0.0))              # au sol, contre le mur, milieu de la largeur
EXT_X, EXT_Y, EXT_Z = (0.0, 0.30), (0.75, 1.35), (0.0, 1.90)
EP = 0.025                                      # montants et tablettes
FOND = 0.012                                    # fond contre le mur, de z = 0,06 à 1,90
PLINTHE_Z = 0.06
PLINTHE_RETRAIT = 0.02                          # la plinthe est en retrait de l'avant
PLINTHE_X = (r6(EXT_X[1] - PLINTHE_RETRAIT - EP), r6(EXT_X[1] - PLINTHE_RETRAIT))
TABLETTES = (0.060, 0.423, 0.786, 1.149, 1.512, 1.875)          # dessous des 6 tablettes
NICHES = tuple(r6(z + EP) for z in TABLETTES[:5])               # sols des 5 niches
NICHE_HAUT = round(TABLETTES[1] - NICHES[0], 6)                 # 0,338 m
NICHE_Y = (r6(EXT_Y[0] + EP), r6(EXT_Y[1] - EP))                # 0,775 à 1,325
BISEAU, SEGMENTS = 0.005, 2                     # meuble (règle 19)

# --- Livres (repère canonique : x de -profondeur à 0 = dos ; t = épaisseur ; h = hauteur) --
# Fixes : plats et dos de 0,006 m, pages en retrait de 0,005 m en haut, biseau de 0,003 m
# sur la couverture (petite pièce, règle 19), 1 segment.
FIXE_COUV, FIXE_RETRAIT_HAUT, FIXE_RETRAIT_FOND = 0.006, 0.005, 0.0
FIXE_BISEAU = 0.003
JEU_LIVRES = 0.003                              # au moins entre deux livres voisins
# Livre fixe debout : (niche, y0, épaisseur, hauteur, profondeur, x du dos, couleur).
DEBOUT = (
    # Niche 1 : 3 grands livres de 0,29 m, à partir de y = 0,80.
    (1, 0.800, 0.055, 0.29, 0.22, 0.28, "plante"),
    (1, 0.859, 0.048, 0.29, 0.22, 0.27, "accent"),
    (1, 0.911, 0.060, 0.29, 0.22, 0.28, "blanc_meuble"),
    # Niche 2 : 6 livres de 0,21 à 0,26 m, de y = 0,80 à 1,03.
    (2, 0.800, 0.035, 0.24, 0.19, 0.28, "accent"),
    (2, 0.839, 0.042, 0.26, 0.20, 0.27, "plante"),
    (2, 0.885, 0.030, 0.21, 0.17, 0.28, "blanc_meuble"),
    (2, 0.919, 0.045, 0.25, 0.20, 0.28, "accent"),
    (2, 0.968, 0.033, 0.22, 0.18, 0.27, "plante"),
    (2, 1.005, 0.025, 0.23, 0.18, 0.28, "blanc_meuble"),
)
# Niche 3 : 4 dictionnaires identiques, en `plante`, dos en x = 0,28.
DICO_Y0 = (1.037, 1.107, 1.177, 1.247)
DICO_EP, DICO_HAUT, DICO_PROF, DICO_DOS = 0.066, 0.255, 0.19, 0.28
DICO_FILET, DICO_PAS, DICO_DEPART = 0.006, 0.014, 0.040         # 1, 2, 3 puis 4 filets
# Livre couché : (niche, y1 (bord droit), longueur en y, épaisseur, profondeur, x du dos,
# couleur), empilés du bas vers le haut ; la tranche des pages est à gauche (y0).
COUCHES = (
    (1, 1.300, 0.30, 0.050, 0.23, 0.28, "accent"),
    (1, 1.285, 0.27, 0.045, 0.21, 0.27, "plante"),
    (5, 1.300, 0.26, 0.040, 0.20, 0.28, "plante"),
    (5, 1.300, 0.23, 0.035, 0.18, 0.28, "blanc_meuble"),
    (5, 1.300, 0.20, 0.030, 0.16, 0.27, "accent"),
)
DEVANT = 0.0008                                 # filets et sceaux, plats, devant le dos

# Livres-diplômes (mobiles) : plats et dos de 0,004 m biseautés à 0,001 m (exception à la
# règle 19, trop fins pour 0,003 m), pages en retrait de 0,004 m au fond et 0,006 m en haut.
LIVRE_COUV, LIVRE_RETRAIT_HAUT, LIVRE_RETRAIT_FOND = 0.004, 0.006, 0.004
LIVRE_BISEAU = 0.001
LIVRE_DOS, LIVRE_PROF, LIVRE_Z = 0.28, 0.19, 1.175      # 1 mm au-dessus de la tablette
COURSE = 0.12                                   # pf_course (règle 26)
LIVRES = (                                      # (couverture, y0, y1, hauteur)
    ("accent", 0.815, 0.870, 0.27),             # Master Architecte en IA
    ("plante", 0.876, 0.923, 0.25),             # Bachelor Concepteur et Développeur d'Applications
    ("ecran", 0.929, 0.970, 0.24),              # Développeur et Intégrateur Web
    ("accent", 0.976, 1.031, 0.27),             # Master Management et Commerce International
)
FILET, FILET_BAS, FILET_HAUT = 0.006, 0.030, 0.030      # bas des filets depuis le bas / haut
SCEAU_RAYON, SCEAU_HAUTEUR, SCEAU_COTES = 0.014, 0.62, 24

# --- Petits objets (tours de 24 côtés au plus) -------------------------------------------
COTES = 24
# Vase ventru en `accent`, niche 3 : profil (rayon, hauteur), bas ouvert (posé), col et
# intérieur jusqu'au fond creux.
VASE_1 = (3, (0.23, 0.90), ((0.030, 0.0), (0.046, 0.018), (0.057, 0.045), (0.060, 0.068),
                         (0.055, 0.095), (0.040, 0.120), (0.028, 0.135), (0.027, 0.143),
                         (0.031, 0.150), (0.025, 0.150), (0.021, 0.140), (0.020, 0.115),
                         (0.0, 0.115)), ACCENT)
# Petit vase en `blanc_meuble`, niche 2.
VASE_2 = (2, (0.20, 1.20), ((0.026, 0.0), (0.036, 0.025), (0.039, 0.055), (0.033, 0.090),
                         (0.020, 0.120), (0.013, 0.138), (0.012, 0.152), (0.016, 0.160),
                         (0.011, 0.160), (0.008, 0.150), (0.007, 0.130), (0.0, 0.130)), BLANC)
LISSAGE_VASE = 50.0                             # degrés : flancs lissés, lèvre nette

# Réveil à cloches, niche 4 : boîtier rond le long de X, cadran tourné vers x positif.
REVEIL_C = Vector((0.2225, 1.20, 1.242))
REVEIL_R, REVEIL_PROF = 0.055, 0.045
REVEIL_CHANFREIN = 0.003
REVEIL_LUNETTE = 0.006                          # anneau avant du boîtier, en `accent`
REVEIL_CREUX = 0.002                            # cadran en retrait de l'anneau
# Directions des cloches et des pieds (degrés depuis le haut, dans le plan x constant) :
# milieux des faces du boîtier à 24 côtés (7,5° + k x 15°), pour y poser les tiges à plat.
CLOCHES_ANGLE, PIEDS_ANGLE = 37.5, 142.5
TIGE_RAYON, TIGE_COTES, TIGE_BOUT = 0.003, 8, 0.0625    # tige des cloches, jusqu'au pavillon
JEU_FACE = 1e-5                                 # tiges et pieds : 0,01 mm des faces touchées
CLOCHE = ((0.0, 0.0), (0.016, 0.0), (0.0158, 0.003), (0.0148, 0.008), (0.0122, 0.0128),
          (0.0080, 0.0162), (0.0, 0.0180))                   # (rayon, hauteur le long de l'axe)
PIED_RAYON, PIED_COTES = 0.004, 8
# Aiguilles sur 17 h 30 (vu de face, la droite est y positif) : (angle depuis 12 h dans le
# sens des aiguilles d'une montre, longueur, queue, largeur).
GRANDE = (180.0, 0.034, 0.005, 0.0035)
PETITE = (165.0, 0.024, 0.004, 0.0060)
MOYEU = 0.004
REPERES = (0.039, 0.044, 0.003)                 # 12, 3, 6 et 9 h : rayon début, fin, largeur

# Bougie allumée, niche 5.
BOUGIE = ((0.245, 0.895), 0.032, 0.09)          # axe (x, y), rayon, hauteur
BOUGIE_CHANFREIN = 0.0015
MECHE = (0.0015, 0.009, 8)                      # rayon, hauteur, côtés
FLAMME = (0.03, 0.0075, 12, 0.001)              # hauteur, rayon maximal, côtés, jeu à la mèche
FLAMME_PROFIL = (0.0, 0.06, 0.15, 0.30, 0.45, 0.60, 0.75, 0.88, 1.0)

# --- Contrôles ---------------------------------------------------------------------------
BOITE_A08 = (EXT_X, EXT_Y, EXT_Z)

# --- Point de caméra (règles 16 et 20) ------------------------------------------------
CAMERAS = {"cam_education": (1.62, 1.05, 1.30), "cible_education": (0.28, 1.05, 1.155)}

# Aperçu : A01 à A07.
CONTEXTE = [ASSETS / "export" / f"a0{n}.glb" for n in range(1, 8)]

AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# --- Meuble ------------------------------------------------------------------------------

def structure(o):
    """Montants, 6 tablettes, fond et plinthe en `noyer` : une grille de cellules, sans
    face interne. Faces contre le mur, au sol et dans le creux fermé derrière la plinthe
    retirées (leurs arêtes ne sont pas biseautées) ; biseau sur les autres arêtes vives,
    puis ordre fixe."""
    zs = sorted({EXT_Z[0], EXT_Z[1], *TABLETTES, *(r6(z + EP) for z in TABLETTES)})
    grille = ((EXT_X[0], FOND, *PLINTHE_X, EXT_X[1]),
              (EXT_Y[0], *NICHE_Y, EXT_Y[1]), tuple(zs))
    pleines = set()
    xs, ys, _ = grille
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            for k in range(len(zs) - 1):
                xc, yc = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                zc = (zs[k] + zs[k + 1]) / 2
                montant = j != 1
                fond = xc < FOND and zc > PLINTHE_Z
                tablette = any(t < zc < t + EP for t in TABLETTES)
                plinthe = PLINTHE_X[0] < xc < PLINTHE_X[1] and zc < PLINTHE_Z
                if montant or fond or tablette or plinthe:
                    pleines.add((i, j, k))
    creux = ((EXT_X[0], PLINTHE_X[0]), NICHE_Y, (EXT_Z[0], PLINTHE_Z))
    cachees = lambda p: p.x < EXT_X[0] or p.z < EXT_Z[0] or dans_une(creux)(p)  # noqa: E731
    bm = piece(grille, pleines, o, NOYER, biseau=BISEAU, segments=SEGMENTS, cachees=cachees)
    return ordonner(bm)


# --- Livres ------------------------------------------------------------------------------

def livre(position, rotation, prof, T, H, couv, retrait_haut, retrait_fond, biseau,
          idx_couv, idx_pages, interieur, pose, o):
    """Livre en cellules, fermé (repère canonique : x de -prof à 0, dos en x = 0 ; t de 0 à
    T ; h de 0 à H). Deux plats et un dos de `couv`, bloc de pages en retrait de
    `retrait_fond` au fond et `retrait_haut` en haut, en `idx_pages`.

    Biseau de `biseau` (1 segment) sur les arêtes vives entre deux faces de couverture ;
    sans `interieur`, les faces intérieures des plats et du dos (dans le retrait) ne sont
    pas biseautées. `pose` : axe canonique ('h' debout, 't' couché) dont la face basse,
    posée, est retirée avec ses arêtes ; None : livre fermé de tous les côtés.
    `rotation` (3 x 3) envoie (x, t, h) dans la pièce ; `position` : point (dos, t = 0,
    h = 0) dans la pièce. Sommets rendus relatifs à `o`, dans un ordre fixe."""
    c = couv
    xs = sorted({-prof, r6(-prof + retrait_fond), -c, 0.0})
    grille = (tuple(r6(v) for v in xs), (0.0, c, r6(T - c), T), (0.0, r6(H - retrait_haut), H))
    pleines = set()
    for i in range(len(grille[0]) - 1):
        for j in range(3):
            for k in range(2):
                xc = (grille[0][i] + grille[0][i + 1]) / 2
                plat, dos = j != 1, xc > -c
                pages = xc > -prof + retrait_fond and k == 0
                if plat or dos or pages:
                    pleines.add((i, j, k))
    bm = nouveau()
    cellules(bm, grille, pleines, Vector((0.0, 0.0, 0.0)), idx_couv)
    bm.normal_update()
    e = 1e-7
    pages_f, interieures, posees = [], [], []
    for f in bm.faces:
        p, n = f.calc_center_median(), f.normal
        if (c + e < p.y < T - c - e and p.x < -c + e and p.x > -prof + retrait_fond - e
                and p.z < H - retrait_haut + e):
            f.material_index = idx_pages
            pages_f.append(f)
        elif ((abs(p.y - c) < e and n.y > 0.5) or (abs(p.y - (T - c)) < e and n.y < -0.5)
              or (abs(p.x + c) < e and n.x < -0.5)):
            interieures.append(f)
        if pose == "h" and abs(p.z) < e and n.z < -0.5:
            posees.append(f)
        if pose == "t" and abs(p.y) < e and n.y < -0.5:
            posees.append(f)
    exclues = pages_f + posees + ([] if interieur else interieures)
    biseauter(bm, biseau, 1, aretes_vives(bm, exclues))
    if pose:
        axe = 2 if pose == "h" else 1          # h ou t, dans l'ordre (x, t, h) de la grille
        retirer(bm, [f for f in bm.faces if all(abs(v.co[axe]) < e for v in f.verts)])
    m = Matrix.Translation(Vector(position) - o) @ Matrix(rotation).to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return ordonner(bm)


DEBOUT_ROT = ((1, 0, 0), (0, 1, 0), (0, 0, 1))          # (x, t, h) -> (x, y, z)
COUCHE_ROT = ((1, 0, 0), (0, 0, -1), (0, 1, 0))         # (x, t, h) -> (x, -h, t)


def bande(bm, x, y0, y1, z0, z1, idx):
    """Rectangle plat dans le plan x, tourné vers x positif (filet, cadran...)."""
    vs = [bm.verts.new(p) for p in ((x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1))]
    bm.faces.new(vs).material_index = idx


def disque_plat(bm, x, cy, cz, r, n, idx):
    """Disque plat dans le plan x, tourné vers x positif."""
    vs = [bm.verts.new((x, r6(cy + r * cos(2 * pi * k / n)), r6(cz + r * sin(2 * pi * k / n))))
          for k in range(n)]
    bm.faces.new(vs).material_index = idx


def fixes_debout(o):
    """Livres fixes debout (niches 1 et 2) et dictionnaires (niche 3), avec leurs filets."""
    pieces, liste = [], []
    for niche, y0, ep, h, prof, dos, cle in DEBOUT:
        z0 = NICHES[niche - 1]
        pieces.append(livre((dos, y0, z0), DEBOUT_ROT, prof, ep, h, FIXE_COUV,
                            FIXE_RETRAIT_HAUT, FIXE_RETRAIT_FOND, FIXE_BISEAU, INDEX[cle],
                            BLANC, False, "h", o))
        liste.append((niche, y0, r6(y0 + ep), z0, h, dos, prof, cle))
    z0 = NICHES[2]
    for n, y0 in enumerate(DICO_Y0, 1):
        pieces.append(livre((DICO_DOS, y0, z0), DEBOUT_ROT, DICO_PROF, DICO_EP, DICO_HAUT,
                            FIXE_COUV, FIXE_RETRAIT_HAUT, FIXE_RETRAIT_FOND, FIXE_BISEAU,
                            PLANTE, BLANC, False, "h", o))
        liste.append((3, y0, r6(y0 + DICO_EP), z0, DICO_HAUT, DICO_DOS, DICO_PROF, "plante"))
        filets = nouveau()
        x = r6(DICO_DOS + DEVANT - o.x)
        for k in range(n):
            zf = z0 + DICO_DEPART + k * DICO_PAS
            bande(filets, x, r6(y0 + FIXE_BISEAU - o.y), r6(y0 + DICO_EP - FIXE_BISEAU - o.y),
                  r6(zf - o.z), r6(zf + DICO_FILET - o.z), BLANC)
        pieces.append(filets)
    return pieces, liste


def fixes_couches(o):
    """Livres couchés, empilés (niches 1 et 5) ; le dessous de chacun est retiré."""
    pieces, liste = [], []
    hauteur = {}
    for niche, y1, long_, ep, prof, dos, cle in COUCHES:
        z0 = hauteur.get(niche, NICHES[niche - 1])
        pieces.append(livre((dos, y1, z0), COUCHE_ROT, prof, ep, long_, FIXE_COUV,
                            FIXE_RETRAIT_HAUT, FIXE_RETRAIT_FOND, FIXE_BISEAU, INDEX[cle],
                            BLANC, False, "t", o))
        liste.append((niche, r6(y1 - long_), y1, z0, ep, dos, prof, cle))
        hauteur[niche] = r6(z0 + ep)
    return pieces, liste


def verifier_livres(debout, couches):
    """Jeu entre livres voisins, couleurs voisines, tout dans sa niche."""
    jeu_min = 1.0
    for niche in range(1, 6):
        rang = sorted([l for l in debout if l[0] == niche], key=lambda l: l[1])
        for a, b in zip(rang, rang[1:]):
            jeu = r6(b[1] - a[2])
            jeu_min = min(jeu_min, jeu)
            if jeu < JEU_LIVRES - 1e-9:
                raise RuntimeError(f"ERREUR : livres à {jeu} m l'un de l'autre, niche {niche}")
            dicos = a[0] == 3 and b[0] == 3
            if a[7] == b[7] and not dicos:
                raise RuntimeError(f"ERREUR : deux livres voisins en {a[7]}, niche {niche}")
        pile = [l for l in couches if l[0] == niche]
        if rang and pile:
            jeu = r6(min(l[1] for l in pile) - rang[-1][2])
            jeu_min = min(jeu_min, jeu)
            if jeu < JEU_LIVRES - 1e-9 or rang[-1][7] == pile[0][7]:
                raise RuntimeError(f"ERREUR : pile trop proche ou de même couleur, niche {niche}")
        for a, b in zip(pile, pile[1:]):
            if a[7] == b[7]:
                raise RuntimeError(f"ERREUR : deux livres empilés en {a[7]}, niche {niche}")
    for niche, y0, y1, z0, h, dos, prof, cle in debout + couches:
        haut = r6(z0 + h)
        plafond = TABLETTES[niche]
        if not (NICHE_Y[0] < y0 and y1 < NICHE_Y[1] and haut < plafond and dos - prof > FOND):
            raise RuntimeError(f"ERREUR : livre hors de sa niche {niche} ({y0}, {y1}, {haut})")
    print(f"Livres fixes : {len(debout)} debout (dont 4 dictionnaires), {len(couches)} "
          f"couchés ; jeu minimal entre voisins {jeu_min * 1000:.1f} mm ; voisins de couleurs "
          f"différentes (dictionnaires exceptés)")
    for niche in range(1, 6):
        ls = sorted([l for l in debout + couches if l[0] == niche], key=lambda l: (l[1], l[3]))
        if ls:
            print(f"  niche {niche} (sol {NICHES[niche - 1]}) : " + " ; ".join(
                f"{l[7]} y {l[1]:.3f}-{l[2]:.3f} z {l[3]:.3f}-{r6(l[3] + l[4]):.3f}"
                for l in ls))


# --- Tours (objets de révolution) --------------------------------------------------------

def tour(bm, profil, cotes, centre, axe, u, idx, o, angle0=0.0):
    """Surface de révolution : profil [(rayon, hauteur le long de `axe`)], `cotes` côtés,
    angle compté depuis `u` (perpendiculaire à `axe`). Un rayon nul donne un pôle.
    Normales vers l'extérieur de la matière pour un profil parcouru matière à gauche
    (montant à l'extérieur, descendant à l'intérieur). `idx` : index de matériau, un seul
    ou un par segment du profil. Renvoie les anneaux (listes de sommets)."""
    w = axe.cross(u)
    anneaux = []
    for r, h in profil:
        base = centre + axe * h - o
        if r == 0.0:
            anneaux.append([bm.verts.new(base)])
            continue
        anneau = []
        for k in range(cotes):
            a = angle0 + 2 * pi * k / cotes
            p = base + (u * cos(a) + w * sin(a)) * r
            anneau.append(bm.verts.new(tuple(r6(c) for c in p)))
        anneaux.append(anneau)
    idxs = idx if isinstance(idx, (list, tuple)) else [idx] * (len(profil) - 1)
    for s, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
        for k in range(cotes):
            m = (k + 1) % cotes
            if len(a) == 1:
                vs = (a[0], b[m], b[k])
            elif len(b) == 1:
                vs = (a[k], a[m], b[0])
            else:
                vs = (a[k], a[m], b[m], b[k])
            bm.faces.new(vs).material_index = idxs[s]
    return anneaux


def vase(spec, o):
    niche, (cx, cy), profil, idx = spec
    bm = nouveau()
    tour(bm, profil, COTES, Vector((cx, cy, NICHES[niche - 1])), AXE_Z, AXE_X, idx, o)
    lisser(bm, LISSAGE_VASE)
    return bm


def reveil(o):
    """Réveil à cloches : boîtier en `accent` (anneau avant compris), cadran en
    `blanc_meuble` en retrait, aiguilles et repères plats en `noyer`, deux cloches sur leurs
    tiges et deux pieds en `noyer`. Tiges et pieds partent à plat d'une face du boîtier."""
    c, r, x0 = REVEIL_C, REVEIL_R, REVEIL_C.x - REVEIL_PROF / 2
    x1 = REVEIL_C.x + REVEIL_PROF / 2
    ch = REVEIL_CHANFREIN
    rl = r - REVEIL_LUNETTE
    xc = x1 - REVEIL_CREUX
    profil = ((0.0, x0), (r - ch, x0), (r, x0 + ch), (r, x1 - ch), (r - ch, x1), (rl, x1),
              (rl, xc), (0.0, xc))
    idx = [ACCENT] * 6 + [BLANC]
    centre = Vector((0.0, c.y, c.z))
    bm = nouveau()
    tour(bm, profil, COTES, centre, AXE_X, AXE_Z, idx, o)
    lisser(bm, 40.0)
    pieces = [bm]

    # Aiguilles, moyeu et repères : union plate dans le plan x = cadran + DEVANT.
    def direction(deg):          # angle depuis 12 h, sens horaire vu de face (droite = +y)
        return Vector((sin(radians(deg)), cos(radians(deg))))

    polys = []
    for deg, long_, queue, larg in (GRANDE, PETITE):
        d = direction(deg)
        n = Vector((-d.y, d.x)) * (larg / 2)
        a, b = -d * queue, d * long_
        polys.append([(r6(p.x), r6(p.y)) for p in (a - n, b - n, b + n, a + n)])
    polys.append([(r6(MOYEU * cos(2 * pi * k / 12)), r6(MOYEU * sin(2 * pi * k / 12)))
                  for k in range(12)])
    r0, r1, larg = REPERES
    for deg in (0.0, 90.0, 180.0, 270.0):
        d = direction(deg)
        n = Vector((-d.y, d.x)) * (larg / 2)
        polys.append([(r6(p.x), r6(p.y)) for p in (d * r0 - n, d * r1 - n, d * r1 + n,
                                                   d * r0 + n)])
    pieces.append(plat_x(polys, xc + DEVANT, c.y, c.z, NOYER, o))

    # Cloches et pieds : directions dans le plan x constant, depuis le haut (+z) vers ±y.
    s0 = r * cos(pi / COTES) + JEU_FACE         # distance de l'axe au milieu d'une face
    for signe in (-1, 1):
        a = radians(CLOCHES_ANGLE)
        d = Vector((0.0, signe * sin(a), cos(a)))
        tige = nouveau()
        mat = matrice_axe(c + d * s0 - o, d)
        cylindre(tige, TIGE_RAYON, 0.0, TIGE_BOUT - JEU_FACE - s0, TIGE_COTES, mat,
                 bouchons=(False, False),
                 index_mat=NOYER)
        pieces.append(tige)
        cloche = nouveau()
        tour(cloche, CLOCHE, 16, c + d * TIGE_BOUT, d, AXE_X, NOYER, o)
        lisser(cloche, 40.0)
        pieces.append(cloche)
        a = radians(PIEDS_ANGLE)
        d = Vector((0.0, signe * sin(a), cos(a)))
        pieces.append(pied(c + d * s0, d, NICHES[3], o))
    return pieces


def matrice_axe(position, axe):
    """Matrice qui envoie l'axe Z local sur `axe` (X local sur X de la pièce)."""
    u = AXE_X
    w = axe.cross(u)
    m = Matrix((u, w, axe)).transposed().to_4x4()
    m.translation = position
    return m


def pied(debut, d, z_sol, o):
    """Pied incliné : tube ouvert de section ronde, de la face du boîtier (anneau dans le
    plan perpendiculaire à `d`) jusqu'à la tablette (sommets prolongés le long de `d`
    jusqu'à z_sol). Ni bouchon haut (contre le boîtier) ni dessous (posé)."""
    bm = nouveau()
    u = AXE_X
    w = d.cross(u)
    haut, bas = [], []
    for k in range(PIED_COTES):
        a = 2 * pi * k / PIED_COTES
        p = debut + (u * cos(a) + w * sin(a)) * PIED_RAYON
        t = (z_sol - p.z) / d.z
        haut.append(bm.verts.new(tuple(r6(v) for v in p - o)))
        q = p + d * t
        bas.append(bm.verts.new((r6(q.x - o.x), r6(q.y - o.y), r6(z_sol - o.z))))
    for k in range(PIED_COTES):
        m = (k + 1) % PIED_COTES
        f = bm.faces.new((bas[k], bas[m], haut[m], haut[k]))
        f.material_index = NOYER
    bm.normal_update()
    centre = debut - o
    for f in bm.faces:
        radial = f.calc_center_median() - centre
        radial -= d * radial.dot(d)
        if f.normal.dot(radial) < 0:
            f.normal_flip()
    lisser(bm, 50.0)
    return bm


def plat_x(polygones, x, cy, cz, idx, o):
    """Union de polygones (u, v) en un dessin plat dans le plan x, u vers y positif,
    v vers z positif, tourné vers x positif (même nettoyage que `plat` d'A07)."""
    pts, tris = union(polygones)
    bm = nouveau()
    table = {}
    for tri in tris:
        vs = []
        for i in tri:
            if i not in table:
                table[i] = bm.verts.new((r6(x - o.x), r6(cy + pts[i].x - o.y),
                                         r6(cz + pts[i].y - o.z)))
            vs.append(table[i])
        if len(set(vs)) == 3 and bm.faces.get(vs) is None:
            bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=list(bm.edges))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for f in bm.faces:
        f.material_index = idx
    return bm


def bougie(o):
    """Bougie en `blanc_meuble`, mèche en `noyer`, flamme en goutte en `led`."""
    (cx, cy), r, h = BOUGIE
    z0 = NICHES[4]
    ch = BOUGIE_CHANFREIN
    pieces = []
    bm = nouveau()
    tour(bm, ((r, 0.0), (r, h - ch), (r - ch, h), (0.0, h)), COTES, Vector((cx, cy, z0)),
         AXE_Z, AXE_X, BLANC, o)
    lisser(bm, 40.0)
    pieces.append(bm)
    rm, hm, nm = MECHE
    meche = nouveau()
    tour(meche, ((rm, 0.0), (rm, hm), (0.0, hm)), nm, Vector((cx, cy, z0 + h)), AXE_Z, AXE_X,
         NOYER, o)
    lisser(meche, 50.0)
    pieces.append(meche)
    hf, rf, nf, jeu = FLAMME
    profil = [(r6(rf * sin(pi * s ** 0.6)) if 0 < s < 1 else 0.0, r6(hf * s))
              for s in FLAMME_PROFIL]
    flamme = nouveau()
    tour(flamme, profil, nf, Vector((cx, cy, z0 + h + hm + jeu)), AXE_Z, AXE_X, LED, o)
    lisser(flamme, 60.0)
    pieces.append(flamme)
    return pieces


def meuble(col):
    """`mob_bibliotheque` : structure, livres fixes et petits objets en un seul maillage."""
    o = ORIGINE
    debout, l_debout = fixes_debout(o)
    couches, l_couches = fixes_couches(o)
    verifier_livres(l_debout, l_couches)
    pieces = [structure(o), *debout, *couches, vase(VASE_1, o), vase(VASE_2, o), *reveil(o),
              *bougie(o)]
    print(f"mob_bibliotheque : x {EXT_X}, y {EXT_Y}, z {EXT_Z} ; montants et tablettes "
          f"{EP} m, fond {FOND} m, plinthe x {PLINTHE_X} jusqu'à z = {PLINTHE_Z} ; niches de "
          f"{NICHE_HAUT} m, sols {NICHES}, y {NICHE_Y} ; biseau {BISEAU} m")
    obj = assembler("mob_bibliotheque", pieces, o, CLES_MEUBLE, col, EMISSION)
    extras(obj, pf_section="education")
    return obj


# --- Livres-diplômes ---------------------------------------------------------------------

def livres(parent, col):
    """Les 4 livres-diplômes, enfants du meuble, origine au milieu du bas du dos."""
    res = []
    for n, (cle, y0, y1, h) in enumerate(LIVRES, 1):
        nom = f"mob_bibliotheque_livre_{n}"
        T = r6(y1 - y0)
        pivot = Vector((LIVRE_DOS, r6((y0 + y1) / 2), LIVRE_Z))
        corps = livre((LIVRE_DOS, y0, LIVRE_Z), DEBOUT_ROT, LIVRE_PROF, T, h, LIVRE_COUV,
                      LIVRE_RETRAIT_HAUT, LIVRE_RETRAIT_FOND, LIVRE_BISEAU, 0, 1, True, None,
                      pivot)
        signe = nouveau()
        x = DEVANT
        ya, yb = r6(-T / 2 + LIVRE_BISEAU), r6(T / 2 - LIVRE_BISEAU)
        bande(signe, x, ya, yb, FILET_BAS, r6(FILET_BAS + FILET), 1)
        bande(signe, x, ya, yb, r6(h - FILET_HAUT - FILET), r6(h - FILET_HAUT), 1)
        disque_plat(signe, x, 0.0, r6(SCEAU_HAUTEUR * h), SCEAU_RAYON, SCEAU_COTES, 1)
        obj = assembler(nom, [corps, signe], Vector((0.0, 0.0, 0.0)), [cle, "blanc_meuble"],
                        col, EMISSION)
        obj.parent = parent                     # parent sans rotation
        obj.location = pivot - parent.location
        extras(obj, pf_anim="livre", pf_course=COURSE)
        print(f"{nom} : {cle}, y {y0:.3f} à {y1:.3f} ({T * 1000:.0f} mm), hauteur {h} m, "
              f"origine ({pivot.x:.4f}, {pivot.y:.4f}, {pivot.z:.4f}) ; sceau à "
              f"{r6(LIVRE_Z + SCEAU_HAUTEUR * h):.4f} m")
        res.append(obj)
    for a, b in zip(LIVRES, LIVRES[1:]):
        if r6(b[1] - a[2]) < JEU_LIVRES - 1e-9:
            raise RuntimeError("ERREUR : deux livres-diplômes trop proches")
    return res


# --- Points de caméra et contrôles ---------------------------------------------------------

def points_camera(col):
    """Objets vides `cam_education` et `cible_education` (règle 20), sans rotation."""
    for nom, position in CAMERAS.items():
        vide = ajouter_objet(nom, None, position, col)
        vide.empty_display_size = 0.15


def verifier_placement(*objets):
    """Tout tient dans BOITE_A08 ; origines et rotations."""
    bpy.context.view_layer.update()
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        dedans = all(a - 1e-6 <= lo and hi <= b + 1e-6
                     for (a, b), lo, hi in zip(BOITE_A08, mini, maxi))
        o = obj.matrix_world.translation
        rot = tuple(round(v, 6) for v in obj.matrix_world.to_euler())
        print(f"Placement : {obj.name:<26} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} : {'dedans' if dedans else 'DEHORS'}"
              f" ; origine ({o.x:.4f}, {o.y:.4f}, {o.z:.4f}), rotation {rot}")
        if not dedans:
            raise RuntimeError(f"ERREUR : {obj.name} sort de sa boîte")
        if any(rot):
            raise RuntimeError(f"ERREUR : {obj.name} est tourné")


def main():
    blend = ASSETS / "blend" / "a08_bibliotheque.blend"
    ouvrir_blend(blend)

    mobilier = collection("MOBILIER")
    cameras = collection("CAMERAS")
    col = collection_propre("A08_BIBLIOTHEQUE", mobilier)
    col_cam = collection_propre("A08_BIBLIOTHEQUE_CAMERAS", cameras)

    meuble_ = meuble(col)
    livres_ = livres(meuble_, col)
    points_camera(col_cam)

    maillages = sorted(col.all_objects, key=lambda o: o.name)
    for obj in maillages + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_placement(meuble_, *livres_)

    n = verifier_budget(col, BUDGET, nom=ETAPE)
    print(f"Triangles visés : moins de {VISEE} : {'oui' if n < VISEE else 'NON'}")
    total_prim = 0
    for obj in maillages:
        p = primitives(obj)
        total_prim += p
        print(f"  {obj.name:<28} {triangles_objet(obj):>5} triangles, {p} primitive(s)")
    print(f"Primitives (appels de dessin) A08 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A07) + {total_prim} (A08) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")

    contexte = importer_contexte(CONTEXTE)
    for obj in sorted(contexte.all_objects, key=lambda o: o.name):
        if obj.parent or obj.children:
            parent = obj.parent.name if obj.parent else "-"
            p = obj.matrix_world.translation
            print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                  f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
    apercu(ASSETS / "apercus" / "a08.png", [col, contexte])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A08_BIBLIOTHEQUE, {len(col_cam.all_objects)} dans A08_BIBLIOTHEQUE_CAMERAS et "
          f"{len(contexte.all_objects)} dans {contexte.name})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a08.glb", [mobilier, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
