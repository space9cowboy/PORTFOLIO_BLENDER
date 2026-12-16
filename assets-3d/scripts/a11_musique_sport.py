"""A11 : coin musique et sport, à droite du meuble à vinyles.

`obj_guitares` (section music, vue « guitares », règle 31) : porte-guitare au sol contre le mur
du fond, à droite de la raquette, et ses trois instruments face à la pièce, en un seul
maillage (guitare acoustique, guitare électrique, basse 5 cordes).
Seules les cordes de l'acoustique sont un objet à part, `obj_guitares_cordes`, que le site
fait vibrer (`pf_anim = "cordes"`, règle 28) ; leur rotation porte la pose de l'acoustique.
`obj_raquette` (section tennis) : raquette posée au sol, penchée contre le côté droit du
meuble à vinyles, qui bascule au clic (`pf_anim = "bascule"`, règle 29).
`obj_ballon` (section basket) : ballon posé au sol devant le porte-guitare, qui rebondit
(`pf_anim = "rebond"`, `pf_course`, règle 30).
Points de caméra `cam_guitares`, `cam_tennis`, `cam_basket` et leurs cibles (règles 20, 31).
Aucune marque, aucun mot : les instruments n'ont que l'allure générique de leur famille.
L'aperçu montre aussi A01 à A10, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (aretes_vives, assembler, biseauter, catmull_rom, collection,
                    collection_propre, couvrir, cylindre, doublons, extras, lisser, nouveau,
                    ordonner, ouvrir_blend, pave, primitives, r6, tour, triangles_objet,
                    uv_bake, verifier_budget)

ETAPE = "A11"
BUDGET = 15000                                  # règle 8 (table des budgets)
VISEE = 14000                                   # triangles visés (prompt)
PRIMITIVES_MAX = 9                              # guitares 5, cordes 1, raquette 1, ballon 2
PRIMITIVES_AVANT = 87                           # A01 à A10
APPELS_MAX = 100                                # pièce entière (règle 18)
CLES_GUITARES = ["noyer", "parquet", "ecran", "blanc_meuble", "chrome"]
NOYER, PARQUET, ECRAN, BLANC, CHROME = range(5)
CR_PAS = 4                                      # points par segment de Catmull-Rom
EPS = 1e-6

AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# --- Pose des instruments (repère 4.1 du prompt) ------------------------------------------
# Repère d'un instrument : x vers la droite vu de face, y négatif vers l'avant (cordes),
# y = 0 sur le dos du corps, z le long du manche, z = 0 en bas du corps.
INCLINAISON = 10.0                              # vers l'arrière (degrés)
Z0_INSTRUMENTS = 0.041                          # 1 mm au-dessus des berceaux (dessus 0,04)
APPUI = (3.24, 0.70, 0.008)                     # tube d'appui : x, z, rayon
JEU_APPUI = 0.002                               # entre le dos du manche et le tube
# (nom, Y0, y du dos du manche) ; X0 est calculé pour JEU_APPUI
INSTRUMENTS = (("basse", 2.02, -0.022), ("electrique", 2.40, -0.024),
               ("acoustique", 2.78, -0.073))      # 0,38 m entre instruments

# --- obj_guitares ---------------------------------------------------------------------------
# Le porte-guitare et les instruments sont construits dans un repère de travail, où ils
# regardent vers x positif et s'alignent le long de y (cotes ci-dessous). COIN les pose dans
# la pièce (décision de Loïc) : contre le mur du fond, à droite de la raquette, face à la
# pièce. Quart de tour de -90° autour de Z, puis translation : x = y_travail + 0,605,
# y = 6,5964 - x_travail. Les têtes, penchées vers le mur, restent à y ≤ 3,46, devant
# l'appui de fenêtre (y ≥ 3,50 jusqu'à x = 2,98).
COIN = Matrix.Translation(Vector((0.605, 6.5964, 0.0))) @ \
    Euler((0.0, 0.0, radians(-90.0)), "XYZ").to_matrix().to_4x4()
ORIGINE_GUITARES = Vector((3.35, 2.40, 0.0))    # repère de travail

# Porte-guitare (repère de la pièce), en `ecran`
LONGERONS_X = (3.24, 3.47)                      # milieux ; section carrée de 0,02 m
LONGERON_C = 0.02
LONGERONS_Y = (1.815, 2.985)
BERCEAU_X = (3.23, 3.48)                        # z de 0,02 à 0,04, 0,02 m de large en y
BERCEAU_Z = (0.02, 0.04)
BUTOIR = (3.405, 0.006, 0.09)                   # x, rayon, haut (depuis z = 0,04)
MONTANTS = ((3.24, 1.825), (3.24, 2.975))
MONTANT_R = 0.010
APPUI_Y = (1.825, 2.975)
ERGOT = (0.005, 0.035, 0.006)                   # rayon, longueur vers x positif, jeu au manche
STAND_BISEAU = 0.003
COTES_TUBE = 12

# Guitare acoustique : caisse (demi-largeur ; z), demi-contour du bas au haut
ACOU_CONTOUR = ((0.0, 0.0), (0.095, 0.008), (0.160, 0.052), (0.185, 0.130), (0.160, 0.215),
                (0.120, 0.290), (0.126, 0.365), (0.138, 0.410), (0.115, 0.462), (0.060, 0.480),
                (0.0, 0.480))
ACOU_EP = 0.095
ACOU_BISEAU = 0.003
ROSACE = (0.043, 0.335, 0.0005, 24)             # rayon, z, devant la table, côtés
CHEVALET_A = ((-0.085, 0.085), (0.137, 0.160), 0.010)
TOUCHE_A = ((0.385, 0.800), (0.028, 0.025), (-0.101, -0.095))
MANCHE_A = ((0.385, 0.800), (0.026, 0.024), (-0.095, -0.073))
# La touche et le manche forment une seule pièce (section en T), sans face commune ; la
# touche est avancée de 0,5 mm pour que son dessous ne se confonde pas avec la table.
TOUCHE_A_AVANCE = 0.0005
TETE_A = (-0.079, 0.800, 12.0, 0.195, 0.018)    # y, z de l'arête basse du dos, angle, long., ép.
TETE_A_LARGEURS = ((0.0, 0.025), (0.03, 0.036), (0.195, 0.034))
MECA_A = ((0.060, 0.105, 0.150), 0.007, 0.022, 8)  # départs, rayon, dépassement, côtés

# Cordes de l'acoustique (objet enfant)
CORDES_A = ((0.150, 0.797), -0.1065, (0.029, 0.019), 0.0011, 12, 4)  # z, y, x, rayon, segm., côtés
CORDES_ORIGINE_LOCALE = Vector((0.0, -0.1065, 0.4735))

# Guitare électrique
ELEC_CONTOUR = ((0.0, 0.0), (0.100, 0.010), (0.155, 0.060), (0.165, 0.130), (0.140, 0.210),
                (0.130, 0.260), (0.140, 0.310), (0.120, 0.380), (0.090, 0.420), (0.065, 0.400),
                (0.045, 0.350), (0.028, 0.350), (-0.028, 0.370), (-0.045, 0.370),
                (-0.075, 0.440), (-0.105, 0.460), (-0.135, 0.400), (-0.145, 0.320),
                (-0.130, 0.260), (-0.140, 0.210), (-0.165, 0.130), (-0.155, 0.060),
                (-0.100, 0.010))
ELEC_EP, CORPS_BISEAU = 0.045, 0.006
PLAQUE_E = (0.018, 0.090, 0.100, 0.325, 0.002)  # retrait, z bas, x max, z haut, épaisseur
MICROS_E = ((0.150, 10.0), (0.205, 0.0), (0.265, 0.0))   # z, angle (bas à droite)
MICRO_E = (0.070, 0.017, 0.004, 0.002)          # x, z, épaisseur, biseau
CHEVALET_E = (0.075, 0.030, 0.005, 0.110)       # x, z, épaisseur, z du centre
SELLETTES_E = (0.071, 0.010, 0.012)             # x, z, hauteur depuis la plaque (cordes dedans)
BOUTONS_E = (((0.075, 0.105), (0.090, 0.145), (0.100, 0.190)), 0.011, 0.012, 12)
MANCHE_E = ((0.330, 0.800), (0.028, 0.0215), (-0.046, -0.024))
TOUCHE_E = ((0.370, 0.800), (-0.052, -0.046))   # même largeur : une seule pièce avec le manche
DIAPASON_E = 0.648
TETE_E = ((0.800, 0.990), (-0.038, -0.024))
TETE_E_CONTOUR = ((0.022, 0.800), (0.022, 0.970), (0.017, 0.986), (0.005, 0.990),
                  (-0.020, 0.990), (-0.038, 0.984), (-0.045, 0.968), (-0.044, 0.940),
                  (-0.036, 0.890), (-0.028, 0.840), (-0.022, 0.800))
MECA_E = ((0.835, 0.860, 0.885, 0.910, 0.935, 0.960), -0.016)   # z, x des 6 axes
CORDES_E = ((0.110, 0.800), -0.0585, (0.026, 0.018), 0.0006, 6)  # z, y, x bas/haut, r, nombre

# Basse 5 cordes
BASSE_CONTOUR = ((0.0, 0.0), (0.110, 0.015), (0.160, 0.070), (0.170, 0.150), (0.145, 0.240),
                 (0.130, 0.280), (0.150, 0.340), (0.140, 0.390), (0.105, 0.420),
                 (0.080, 0.400), (0.050, 0.360), (0.032, 0.360), (-0.032, 0.390),
                 (-0.050, 0.390), (-0.075, 0.455), (-0.105, 0.480), (-0.140, 0.440),
                 (-0.155, 0.360), (-0.135, 0.290), (-0.150, 0.240), (-0.170, 0.150),
                 (-0.160, 0.070), (-0.110, 0.015))
BASSE_EP = 0.045
PLAQUE_B = ((0.000, 0.060), (0.080, 0.110), (0.105, 0.220), (0.060, 0.330), (-0.030, 0.350),
            (-0.090, 0.250), (-0.080, 0.120))
PLAQUE_B_EP, PLAQUE_B_BISEAU = 0.002, 0.001
MICRO_B = (0.105, 0.040, 0.006, 0.200)          # x, z, épaisseur, z du centre
PLOTS_B = (0.0035, (0.190, 0.210), (-0.040, -0.020, 0.0, 0.020, 0.040), 12)
CHEVALET_B = (0.095, 0.050, 0.008, 0.095)
SELLETTES_B = (0.091, 0.012, 0.016)
BOUTONS_B = (((0.105, 0.120), (0.115, 0.165), (0.120, 0.210)), 0.012, 0.014, 12)
PRISE_B = (0.115, 0.055, 0.008, 0.004, 12)      # x, z, rayon, hauteur, côtés
MANCHE_B = ((0.330, 0.964), (0.034, 0.0245), (-0.047, -0.022))
TOUCHE_B = ((0.390, 0.964), (-0.053, -0.047))   # même largeur : une seule pièce avec le manche
DIAPASON_B = 0.864
TETE_B = ((0.964, 1.170), (-0.038, -0.022))
TETE_B_CONTOUR = ((-0.0245, 0.964), (0.0245, 0.964), (0.038, 0.995), (0.044, 1.060),
                  (0.045, 1.150), (0.036, 1.170), (0.008, 1.170), (-0.012, 1.130),
                  (-0.028, 1.060), (-0.030, 1.020), (-0.028, 0.990))
MECA_B = (((0.030, 1.010), (0.030, 1.050), (0.030, 1.090), (0.030, 1.130), (-0.017, 1.030)),)
CORDES_B = ((0.095, 0.964), -0.060, (0.036, 0.019), 0.0009, 5)

# Mécaniques de l'électrique et de la basse : axe devant la tête, bouton derrière
AXE_MECA = (0.0040, 0.010, 8)                   # rayon, hauteur devant, côtés
FUT_MECA = ((0.005, 0.018), (0.0065, 0.022))    # (rayon, dépassement derrière) : électrique, basse
CLE_MECA = (0.004, 0.012, 0.020)                # x, y, z de la clé plate, au bout du fût
REPERES = ((3, 5, 7, 9, 15, 17, 19), 12, 0.003, 8, 0.010)   # cases, double, r, côtés, écart

# --- obj_raquette ---------------------------------------------------------------------------
RAQ_Y, RAQ_Z0 = 3.41, 0.003
RAQ_ROTATION = (-12.0, 0.0, 90.0)
CADRE = (0.519, 0.126, 0.163, 0.009, 40, 6)     # centre z, demi-axes x et z, rayon, segm., côtés
GORGE = (((0.075, 0.388), (0.012, 0.227)), 0.008, 8)
MANCHE_R = ((-0.016, 0.016), (-0.014, 0.014), (0.0, 0.237), 0.003)
CORDAGE = (0.0015, 0.022, 0.00175, 4)           # rayon, pas, décalage en y, côtés
# Arête du dessus du meuble à vinyles (A10). Décision d'A11 : le meuble est décalé de 0,75 m
# vers la gauche (son côté droit passe de x = 3,00 à 2,25) pour dégager le porte-guitare en
# vue isométrique ; la raquette le suit.
MEUBLE_ARETE = (2.25, 0.465, (3.22, 3.60))
JEU_MEUBLE = 0.002
RAQ_X_DEPART = 2.36

# --- obj_ballon ------------------------------------------------------------------------------
ORIGINE_BALLON = Vector((3.25, 2.72, 0.0))      # devant le porte-guitare, hors de la vue des guitares
BALLON = (0.1185, 0.120, 32, 16)                # rayon, centre z, côtés, rangs
LIGNES = (0.0044, 64, (0.0006, 0.0009, 0.0012), 50.0)   # largeur, segments, écarts, angle
LIGNES_ROTATION = (25.0, -20.0, 35.0)           # X puis Y puis Z, axes fixes
COURSE = 0.45

# --- Points de caméra (règles 20 et 31) ---------------------------------------------------
# Points choisis après le déplacement du porte-guitare contre le mur : chaque cible tient
# entière dans l'image (40°, 16:9), raquette basculée et ballon en haut compris, et rien ne
# la cache (contrôlé au lancer de rayons, hors du dépôt).
CAMERAS = {"cam_guitares": (2.75, 1.55, 1.45), "cible_guitares": (3.005, 3.24, 0.60),
           "cam_tennis": (2.75, 2.75, 1.30), "cible_tennis": (2.29, 3.41, 0.38),
           "cam_basket": (3.50, 1.77, 0.80), "cible_basket": (3.25, 2.72, 0.35)}

# Aperçu : A01 à A10.
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 11)]


def triangles_bm(bm):
    return sum(len(f.verts) - 2 for f in bm.faces)


def biseautee(bm, idx):
    """Pièce biseautée qui n'est pas en `noyer` : couleur rendue au biseau, ordre fixe."""
    return ordonner(couvrir(bm, idx))


def poser(bm, m):
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def arrondir(bm):
    for v in bm.verts:
        v.co = Vector(tuple(r6(c) for c in v.co))
    return bm


# --- Géométrie de base ------------------------------------------------------------------------

def contour_ferme(points, pas=CR_PAS):
    """Courbe fermée lisse par les points (`catmull_rom` sur la boucle prolongée)."""
    n = len(points)
    boucle = [points[-1], *points, points[0], points[1]]
    dense = catmull_rom([Vector((p[0], p[1], 0.0)) for p in boucle], pas)
    return [(r6(p.x), r6(p.y)) for p in dense[pas:pas * (n + 1)]]


def contour_symetrique(demi):
    """Contour fermé d'une caisse symétrique : demi-contour à droite, puis son miroir."""
    droite = list(demi)
    gauche = [(-x, z) for x, z in reversed(demi[1:-1])]
    return droite + gauche


def aire(contour):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(contour, contour[1:] + contour[:1])) / 2


def sens_direct(contour):
    return list(contour) if aire(contour) > 0 else list(reversed(contour))


def prisme(contour, base, ea, eb, en, t0, t1, idx_t0, idx_t1, idx_cotes, faces=(True, True)):
    """Prisme droit : contour (a, b) dans le plan base + a ea + b eb, de t0 à t1 le long
    de `en`. Renvoie (bm, arêtes du bord t0, arêtes du bord t1). Normales vers l'extérieur."""
    bm = nouveau()
    c = sens_direct(contour)
    boucles = []
    for t in (t0, t1):
        boucles.append([bm.verts.new(base + ea * a + eb * b + en * t) for a, b in c])
    n = len(c)
    f0 = bm.faces.new(boucles[0]) if faces[0] else None
    f1 = bm.faces.new(boucles[1]) if faces[1] else None
    for f, idx in ((f0, idx_t0), (f1, idx_t1)):
        if f is not None:
            f.material_index = idx
    for k in range(n):
        m = (k + 1) % n
        f = bm.faces.new((boucles[0][k], boucles[0][m], boucles[1][m], boucles[1][k]))
        f.material_index = idx_cotes
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.edges.ensure_lookup_table()
    bords = []
    for boucle in boucles:
        bords.append([bm.edges.get((boucle[k], boucle[(k + 1) % n])) for k in range(n)])
    return bm, bords[0], bords[1]


def bloc(z, demi, y, idx):
    """Pavé effilé : z (bas, haut), demi-largeurs en x (bas, haut), y (avant, arrière)."""
    bm = nouveau()
    vs = {}
    for i, zz in enumerate(z):
        for j, yy in enumerate(y):
            for k, s in enumerate((-1, 1)):
                vs[(i, j, k)] = bm.verts.new((s * demi[i], yy, zz))
    quads = (((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
             ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
             ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
             ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
             ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)))
    for q in quads:
        bm.faces.new([vs[c] for c in q]).material_index = idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def loft(bas, haut, z0, z1, idx):
    """Pièce droite entre deux sections (x, y) de même forme, en z0 et z1 ; chaque face
    latérale relie deux arêtes correspondantes (planes si x ne varie qu'avec z)."""
    bm = nouveau()
    n = len(bas)
    vb = [bm.verts.new((x, y, z0)) for x, y in bas]
    vh = [bm.verts.new((x, y, z1)) for x, y in haut]
    bm.faces.new(vb).material_index = idx
    bm.faces.new(vh).material_index = idx
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((vb[k], vb[m], vh[m], vh[k])).material_index = idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def matrice_ligne(p0, p1):
    """Matrice qui envoie l'axe Z local sur le segment p0 → p1 (origine en p0)."""
    d = (Vector(p1) - Vector(p0)).normalized()
    ref = AXE_Z if abs(d.z) < 0.9 else AXE_X
    u = ref.cross(d).normalized()
    w = d.cross(u)
    m = Matrix((u, w, d)).transposed().to_4x4()
    m.translation = Vector(p0)
    return m


def tige(p0, p1, rayon, cotes, idx, angle0=0.0, bouchons=(True, True)):
    """Cylindre de p0 à p1."""
    bm = nouveau()
    longueur = (Vector(p1) - Vector(p0)).length
    cylindre(bm, rayon, 0.0, longueur, cotes, matrice_ligne(p0, p1), angle0=angle0,
             bouchons=bouchons, index_mat=idx)
    return bm


def disque_plat(centre, rayon, cotes, normale, u, idx):
    """Disque plat (une face), tourné vers `normale`."""
    bm = nouveau()
    w = normale.cross(u)
    vs = [bm.verts.new(centre + (u * cos(2 * pi * k / cotes) + w * sin(2 * pi * k / cotes))
                       * rayon) for k in range(cotes)]
    f = bm.faces.new(vs)
    f.material_index = idx
    f.normal_update()
    if f.normal.dot(normale) < 0:
        f.normal_flip()
    return bm


def decaler(contour, retrait):
    """Contour (sens direct) rentré de `retrait` (onglets aux sommets)."""
    c = sens_direct(contour)
    n = len(c)
    res = []
    for k in range(n):
        a, b, d = Vector(c[k - 1]), Vector(c[k]), Vector(c[(k + 1) % n])
        t1, t2 = (b - a).normalized(), (d - b).normalized()
        n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
        m = (n1 + n2).normalized()
        res.append(tuple(b + m * (retrait / max(m.dot(n1), 0.2))))
    return res


def couper(contour, garder):
    """Sutherland-Hodgman : garde la partie où `garder(p) >= 0` (fonction affine)."""
    res = []
    n = len(contour)
    for k in range(n):
        a, b = contour[k], contour[(k + 1) % n]
        fa, fb = garder(a), garder(b)
        if fa >= 0:
            res.append(a)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb)
            res.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return [(r6(x), r6(z)) for x, z in res]


# --- Instruments --------------------------------------------------------------------------------

def matrice_pose(x0, y0, z0=Z0_INSTRUMENTS):
    """Repère de l'instrument → pièce : penché de INCLINAISON vers l'arrière, tourné de 90°."""
    return (Matrix.Translation(Vector((x0, y0, z0)))
            @ Matrix.Rotation(radians(90.0), 4, "Z")
            @ Matrix.Rotation(radians(-INCLINAISON), 4, "X"))


def x0_instrument(y_dos, z0=Z0_INSTRUMENTS):
    """X0 pour que le dos du manche (plan y = y_dos) passe à JEU_APPUI du tube d'appui."""
    c, s = cos(radians(INCLINAISON)), sin(radians(INCLINAISON))
    xa, za, ra = APPUI
    return xa + c * y_dos + (ra + JEU_APPUI + s * (za - z0 + s * y_dos)) / c


def corps(contour, ep, idx_corps, biseau, segments, idx_avant=None):
    """Corps plein (prisme) de y = 0 (dos) à y = -ep, biseau autour des deux faces."""
    idx_avant = idx_corps if idx_avant is None else idx_avant
    bm, dos, avant = prisme(contour, Vector((0, 0, 0)), AXE_X, AXE_Z, -AXE_Y, 0.0, ep,
                            idx_corps, idx_avant, idx_corps)
    biseauter(bm, biseau, segments, dos + avant)
    lisser(bm, 30.0)
    return bm


def reperes(touche_z, y_avant, diapason, sillet):
    """Repères ronds sur la touche (cases), à mi-chemin entre deux frettes."""
    cases, double, r, cotes, ecart = REPERES
    bm = nouveau()
    pieces = []
    for case in sorted(cases + (double,)):
        za = sillet - diapason * (1 - 2 ** (-(case - 1) / 12))
        zb = sillet - diapason * (1 - 2 ** (-case / 12))
        zc = (za + zb) / 2
        if zc - r < touche_z[0] + EPS:
            raise RuntimeError(f"ERREUR : repère de la case {case} hors de la touche")
        xs = (-ecart, ecart) if case == double else (0.0,)
        for x in xs:
            pieces.append(disque_plat(Vector((x, y_avant - 0.0005, zc)), r, cotes, -AXE_Y,
                                      AXE_X, ECRAN))
    bm.free()
    return pieces


def cordes_fixes(z, y, x, rayon, nombre):
    """Cordes de l'électrique ou de la basse : section carrée, 1 segment, bouts fermés."""
    pieces = []
    for k in range(nombre):
        f = k / (nombre - 1)
        xb = -x[0] + 2 * x[0] * f
        xh = -x[1] + 2 * x[1] * f
        pieces.append(tige((xb, y, z[0]), (xh, y, z[1]), rayon, 4, CHROME, angle0=pi / 4))
    return pieces


def mecanique(x, z, y_avant, y_dos, fut):
    """Mécanique d'électrique ou de basse : axe devant la tête, fût et clé plate derrière."""
    ra, ha, ca = AXE_MECA
    rf, df = fut
    cx, cy, cz = CLE_MECA
    pieces = [tige((x, y_avant + 0.001, z), (x, y_avant - ha, z), ra, ca, CHROME),
              tige((x, y_dos - 0.001, z), (x, y_dos + df, z), rf, ca, CHROME)]
    yb = y_dos + df
    pieces.append(pave(((x - cx / 2, x + cx / 2), (yb - 0.002, yb - 0.002 + cy),
                        (z - cz / 2, z + cz / 2)), Vector((0, 0, 0)), index_mat=CHROME))
    return pieces


def acoustique():
    """Guitare acoustique dans son repère : caisse, rosace, chevalet, touche, manche, tête,
    6 mécaniques."""
    contour = contour_symetrique(contour_ferme_demi(ACOU_CONTOUR))
    caisse = ordonner(corps(contour, ACOU_EP, NOYER, ACOU_BISEAU, 1, idx_avant=PARQUET))
    pieces = [caisse]
    r, zr, dev, n = ROSACE
    pieces.append(disque_plat(Vector((0.0, -ACOU_EP - dev, zr)), r, n, -AXE_Y, AXE_X, NOYER))
    (x0, x1), (z0, z1), ep = CHEVALET_A
    pieces.append(pave(((x0, x1), (-ACOU_EP - ep, -ACOU_EP), (z0, z1)), Vector((0, 0, 0)),
                       index_mat=NOYER, cachees=lambda p: p.y > -ACOU_EP - EPS))
    (tz, td, ty) = TOUCHE_A
    (mz, md, my) = MANCHE_A
    av = TOUCHE_A_AVANCE
    sections = []
    for k in range(2):
        wt, wm = td[k], md[k]
        sections.append(((-wt, ty[0] - av), (wt, ty[0] - av), (wt, ty[1] - av), (wm, ty[1] - av),
                         (wm, my[1]), (-wm, my[1]), (-wm, ty[1] - av), (-wt, ty[1] - av)))
    pieces.append(loft(sections[0], sections[1], tz[0], tz[1], NOYER))
    # Tête penchée de 12° vers l'arrière : axe s le long de d, épaisseur le long de -n.
    yb, zb, angle, long_, ep_t = TETE_A
    a = radians(angle)
    d = Vector((0.0, sin(a), cos(a)))
    vers_avant = Vector((0.0, -cos(a), sin(a)))
    base = Vector((0.0, yb, zb))
    larg = TETE_A_LARGEURS
    tete_c = [(w, s) for s, w in larg] + [(-w, s) for s, w in reversed(larg)]
    bm, _, _ = prisme(tete_c, base, AXE_X, d, vers_avant, 0.0, ep_t, NOYER, NOYER, NOYER)
    pieces.append(bm)
    departs, rm, dep, cm = MECA_A

    def demi_largeur(s):
        for (s0, w0), (s1, w1) in zip(larg, larg[1:]):
            if s <= s1:
                return w0 + (w1 - w0) * (s - s0) / (s1 - s0)
        return larg[-1][1]

    for s in departs:
        w = demi_largeur(s)
        centre = base + d * s + vers_avant * (ep_t / 2)
        for signe in (-1, 1):
            p0 = centre + AXE_X * signe * (w - 0.004)
            p1 = centre + AXE_X * signe * (w + dep)
            pieces.append(tige(p0, p1, rm, cm, NOYER))
    return pieces


def contour_ferme_demi(demi):
    """Demi-contour lissé par `catmull_rom` (bouts sur l'axe)."""
    dense = catmull_rom([Vector((x, z, 0.0)) for x, z in demi], CR_PAS)
    return [(r6(p.x), r6(p.y)) for p in dense]


def electrique():
    """Guitare électrique dans son repère."""
    contour = contour_ferme(ELEC_CONTOUR)
    pieces = [biseautee(corps(contour, ELEC_EP, PARQUET, CORPS_BISEAU, 2), PARQUET)]
    retrait, zb, xm, zh, ep = PLAQUE_E
    plaque = decaler(contour, retrait)
    for garder in (lambda p: p[1] - zb, lambda p: xm - p[0], lambda p: zh - p[1]):
        plaque = couper(plaque, garder)
    bm, _, _ = prisme(plaque, Vector((0, -ELEC_EP, 0)), AXE_X, AXE_Z, -AXE_Y, 0.0, ep,
                      ECRAN, ECRAN, ECRAN, faces=(False, True))
    pieces.append(bm)
    y_plaque = -ELEC_EP - ep
    lx, lz, em, bz = MICRO_E
    for zc, angle in MICROS_E:
        micro = pave(((-lx / 2, lx / 2), (y_plaque - em, y_plaque), (-lz / 2, lz / 2)),
                     Vector((0, 0, 0)), index_mat=BLANC, biseau=bz, segments=1,
                     cachees=lambda p: p.y > y_plaque - EPS)
        poser(micro, Matrix.Translation((0.0, 0.0, zc)) @ Matrix.Rotation(radians(angle), 4, "Y"))
        pieces.append(biseautee(micro, BLANC))
    cxl, czl, cep, czc = CHEVALET_E
    pieces.append(pave(((-cxl / 2, cxl / 2), (y_plaque - cep, y_plaque),
                        (czc - czl / 2, czc + czl / 2)), Vector((0, 0, 0)), index_mat=CHROME,
                       cachees=lambda p: p.y > y_plaque - EPS))
    sx, sz, sh = SELLETTES_E
    pieces.append(pave(((-sx / 2, sx / 2), (y_plaque - sh, y_plaque - cep),
                        (czc - sz / 2, czc + sz / 2)), Vector((0, 0, 0)), index_mat=CHROME,
                       cachees=lambda p: p.y > y_plaque - cep - EPS))
    positions, rb, hb, cb = BOUTONS_E
    for x, z in positions:
        bm = nouveau()
        tour(bm, ((rb, 0.0), (rb, hb), (0.0, hb)), cb, Vector((x, -ELEC_EP, z)), -AXE_Y, AXE_X,
             BLANC, Vector((0, 0, 0)))
        lisser(bm, 40.0)
        pieces.append(bm)
    mz, md, my = MANCHE_E
    tz, ty = TOUCHE_E
    pieces.append(bloc(mz, md, (ty[0], my[1]), PARQUET))
    pieces += reperes(tz, ty[0], DIAPASON_E, mz[1])
    (hz0, hz1), (hy0, hy1) = TETE_E
    bm, _, _ = prisme(TETE_E_CONTOUR, Vector((0, hy1, 0)), AXE_X, AXE_Z, -AXE_Y, 0.0,
                      hy1 - hy0, PARQUET, PARQUET, PARQUET)
    pieces.append(bm)
    zs, xm_ = MECA_E
    for z in zs:
        pieces += mecanique(xm_, z, hy0, hy1, FUT_MECA[0])
    pieces += cordes_fixes(*CORDES_E)
    return pieces


def basse():
    """Basse 5 cordes dans son repère."""
    contour = contour_ferme(BASSE_CONTOUR)
    pieces = [biseautee(corps(contour, BASSE_EP, ECRAN, CORPS_BISEAU, 2), ECRAN)]
    plaque = contour_ferme(PLAQUE_B)
    bm, _, avant = prisme(plaque, Vector((0, -BASSE_EP, 0)), AXE_X, AXE_Z, -AXE_Y, 0.0,
                          PLAQUE_B_EP, ECRAN, ECRAN, ECRAN, faces=(False, True))
    biseauter(bm, PLAQUE_B_BISEAU, 1, avant)
    pieces.append(biseautee(bm, ECRAN))
    y_plaque = -BASSE_EP - PLAQUE_B_EP
    mx, mzl, mep, mzc = MICRO_B
    pieces.append(pave(((-mx / 2, mx / 2), (y_plaque - mep, y_plaque),
                        (mzc - mzl / 2, mzc + mzl / 2)), Vector((0, 0, 0)), index_mat=ECRAN,
                       cachees=lambda p: p.y > y_plaque - EPS))
    rp, rangs, xs, cp = PLOTS_B
    for z in rangs:
        for x in xs:
            pieces.append(disque_plat(Vector((x, y_plaque - mep - 0.0005, z)), rp, cp, -AXE_Y,
                                      AXE_X, CHROME))
    cxl, czl, cep, czc = CHEVALET_B
    pieces.append(pave(((-cxl / 2, cxl / 2), (-BASSE_EP - cep, -BASSE_EP),
                        (czc - czl / 2, czc + czl / 2)), Vector((0, 0, 0)), index_mat=CHROME,
                       cachees=lambda p: p.y > -BASSE_EP - EPS))
    sx, sz, sh = SELLETTES_B
    pieces.append(pave(((-sx / 2, sx / 2), (-BASSE_EP - sh, -BASSE_EP - cep),
                        (czc - sz / 2, czc + sz / 2)), Vector((0, 0, 0)), index_mat=CHROME,
                       cachees=lambda p: p.y > -BASSE_EP - cep - EPS))
    positions, rb, hb, cb = BOUTONS_B
    for x, z in positions:
        bm = nouveau()
        tour(bm, ((rb, 0.0), (rb, hb), (0.0, hb)), cb, Vector((x, -BASSE_EP, z)), -AXE_Y,
             AXE_X, ECRAN, Vector((0, 0, 0)))
        lisser(bm, 40.0)
        pieces.append(bm)
    px, pz, pr, ph, pc = PRISE_B
    bm = nouveau()
    tour(bm, ((pr, 0.0), (pr, ph), (0.0, ph)), pc, Vector((px, -BASSE_EP, pz)), -AXE_Y, AXE_X,
         CHROME, Vector((0, 0, 0)))
    lisser(bm, 40.0)
    pieces.append(bm)
    mz, md, my = MANCHE_B
    tz, ty = TOUCHE_B
    pieces.append(bloc(mz, md, (ty[0], my[1]), PARQUET))
    pieces += reperes(tz, ty[0], DIAPASON_B, mz[1])
    (hz0, hz1), (hy0, hy1) = TETE_B
    bm, _, _ = prisme(TETE_B_CONTOUR, Vector((0, hy1, 0)), AXE_X, AXE_Z, -AXE_Y, 0.0,
                      hy1 - hy0, PARQUET, PARQUET, PARQUET)
    pieces.append(bm)
    for x, z in MECA_B[0]:
        pieces += mecanique(x, z, hy0, hy1, FUT_MECA[1])
    pieces += cordes_fixes(*CORDES_B)
    return pieces


# --- Porte-guitare --------------------------------------------------------------------------------

def porte_guitare(o, poses):
    """Longerons, berceaux, butoirs, montants, tube d'appui et ergots, en `ecran`."""
    pieces = []
    c = LONGERON_C / 2
    for xl in LONGERONS_X:
        pieces.append(biseautee(pave(((xl - c, xl + c), LONGERONS_Y, (0.0, LONGERON_C)), o,
                                     index_mat=ECRAN, biseau=STAND_BISEAU, segments=1,
                                     cachees=lambda p: p.z < -o.z + EPS), ECRAN))
    xb, rb, hb = BUTOIR
    xa, za, ra = APPUI
    re, le, je = ERGOT
    for nom, y0, _, _, demi_manche in poses:
        pieces.append(biseautee(pave((BERCEAU_X, (y0 - c, y0 + c), BERCEAU_Z), o,
                                     index_mat=ECRAN, biseau=STAND_BISEAU, segments=1,
                                     cachees=lambda p: p.z < BERCEAU_Z[0] + EPS), ECRAN))
        pieces.append(tige(Vector((xb, y0, BERCEAU_Z[1] - 0.001)) - o,
                           Vector((xb, y0, hb)) - o, rb, 8, ECRAN, bouchons=(False, True)))
        for signe in (-1, 1):
            yy = y0 + signe * (demi_manche + je + re)
            pieces.append(tige(Vector((xa, yy, za)) - o, Vector((xa + ra + le, yy, za)) - o,
                               re, 8, ECRAN, bouchons=(False, True)))
    for x, y in MONTANTS:
        pieces.append(tige(Vector((x, y, LONGERON_C)) - o, Vector((x, y, za)) - o, MONTANT_R,
                           COTES_TUBE, ECRAN, bouchons=(False, True)))
    pieces.append(tige(Vector((xa, APPUI_Y[0] - MONTANT_R, za)) - o,
                       Vector((xa, APPUI_Y[1] + MONTANT_R, za)) - o, ra, COTES_TUBE, ECRAN))
    return pieces


def demi_largeur_manche(nom, z_local):
    """Plus grande demi-largeur (manche ou touche) à la hauteur z du repère de l'instrument."""
    tables = {"acoustique": (MANCHE_A[0], TOUCHE_A[1]),
              "electrique": (MANCHE_E[0], MANCHE_E[1]),
              "basse": (MANCHE_B[0], MANCHE_B[1])}
    (z0, z1), (w0, w1) = tables[nom]
    return w0 + (w1 - w0) * (z_local - z0) / (z1 - z0)


def guitares(col):
    """`obj_guitares` : porte-guitare et trois instruments en un seul maillage."""
    o = ORIGINE_GUITARES
    fabriques = {"acoustique": acoustique, "electrique": electrique, "basse": basse}
    poses, parties, matrices = [], {}, {}
    c, s = cos(radians(INCLINAISON)), sin(radians(INCLINAISON))
    o_piece = COIN @ o                          # origine de l'objet dans la pièce
    vers_piece = Matrix.Translation(-o_piece) @ COIN
    for nom, y0, y_dos in INSTRUMENTS:
        pieces = fabriques[nom]()
        # Le biseau relève le bas du corps : Z0 est abaissé d'autant, pour que le point le
        # plus bas soit à Z0_INSTRUMENTS (1 mm au-dessus du berceau).
        m = matrice_pose(0.0, 0.0, 0.0)
        bas = min((m @ v.co).z for b in pieces for v in b.verts)
        z0 = r6(Z0_INSTRUMENTS - bas)
        x0 = r6(x0_instrument(y_dos, z0))
        m = matrice_pose(x0, y0, z0)
        matrices[nom] = COIN @ m
        # hauteur (repère de l'instrument) où le dos du manche passe devant le tube
        z_contact = (APPUI[1] - z0 + s * y_dos) / c
        poses.append((nom, y0, x0, z_contact, demi_largeur_manche(nom, z_contact)))
        parties[nom] = [arrondir(poser(b, vers_piece @ m)) for b in pieces]
        print(f"  {nom:<11} X0 = {x0:.4f}, Y0 = {y0}, Z0 = {z0:.6f} (bas relevé de "
              f"{bas * 1000:.3f} mm par le biseau) ; dos du manche (y = {y_dos}) devant le tube "
              f"à z = {z_contact:.4f} (repère de l'instrument)")
    parties["porte-guitare"] = [arrondir(poser(b, vers_piece @ Matrix.Translation(o)))
                                for b in porte_guitare(o, poses)]
    tris = {nom: sum(triangles_bm(b) for b in p) for nom, p in parties.items()}
    obj = assembler("obj_guitares", [b for p in parties.values() for b in p], o_piece,
                    CLES_GUITARES, col, emission={"ecran": 0.0})
    extras(obj, pf_section="music", pf_vue="guitares")
    return obj, tris, matrices, poses


def cordes_acoustique(parent, m_acoustique, col):
    """`obj_guitares_cordes` : 6 cordes de 12 segments, section carrée ; enfant de
    `obj_guitares`, rotation (-10° ; 0 ; 0), origine au milieu des cordes."""
    (z0, z1), y, (xb, xh), r, segments, cotes = CORDES_A
    o_loc = CORDES_ORIGINE_LOCALE
    bm = nouveau()
    for k in range(6):
        f = k / 5
        bas = Vector((-xb + 2 * xb * f, y, z0)) - o_loc
        haut = Vector((-xh + 2 * xh * f, y, z1)) - o_loc
        d = haut - bas
        anneaux = []
        for i in range(segments + 1):
            centre = bas + d * (i / segments)
            m = matrice_ligne(centre, centre + d)
            anneau = []
            for j in range(cotes):
                a = pi / 4 + 2 * pi * j / cotes
                p = m @ Vector((r * cos(a), r * sin(a), 0.0))
                anneau.append(bm.verts.new(tuple(r6(v) for v in p)))
            anneaux.append(anneau)
        for i in range(segments):
            for j in range(cotes):
                jj = (j + 1) % cotes
                bm.faces.new((anneaux[i][j], anneaux[i][jj], anneaux[i + 1][jj],
                              anneaux[i + 1][j]))
        bm.faces.new(anneaux[0][::-1])
        bm.faces.new(anneaux[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lisser(bm, 30.0)
    obj = assembler("obj_guitares_cordes", [bm], Vector((0, 0, 0)), ["chrome"], col)
    obj.parent = parent                         # parent sans rotation
    monde = m_acoustique @ o_loc
    obj.location = monde - parent.location
    obj.rotation_euler = m_acoustique.to_euler("XYZ")     # (-10° ; 0 ; 0) après COIN
    extras(obj, pf_anim="cordes")
    print(f"obj_guitares_cordes : 6 cordes de {segments} segments, z {z0}-{z1}, y = {y}, "
          f"x ±{xb} au chevalet et ±{xh} en haut, rayon {r} ; origine ({monde.x:.4f}, "
          f"{monde.y:.4f}, {monde.z:.4f})")
    return obj


# --- Raquette --------------------------------------------------------------------------------------

def raquette_maillage():
    """Raquette dans son repère : cadre, gorge, manche, cordage, en `ecran`."""
    zc, ax, az, rc, n, cotes = CADRE
    bm = nouveau()
    anneaux = []
    for k in range(n):
        t = 2 * pi * k / n
        centre = Vector((ax * cos(t), 0.0, zc + az * sin(t)))
        nor = Vector((cos(t) / ax, 0.0, sin(t) / az)).normalized()
        anneau = []
        for j in range(cotes):
            a = pi / 2 + 2 * pi * j / cotes
            p = centre + (nor * cos(a) + AXE_Y * sin(a)) * rc
            anneau.append(bm.verts.new(tuple(r6(v) for v in p)))
        anneaux.append(anneau)
    for k in range(n):
        kk = (k + 1) % n
        for j in range(cotes):
            jj = (j + 1) % cotes
            bm.faces.new((anneaux[k][j], anneaux[k][jj], anneaux[kk][jj], anneaux[kk][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lisser(bm, 70.0)
    pieces = [bm]
    ((xh, zh), (xb, zb)), rg, cg = GORGE
    for signe in (-1, 1):
        g = tige((signe * xh, 0.0, zh), (signe * xb, 0.0, zb), rg, cg, 0)
        lisser(g, 50.0)
        pieces.append(g)
    (x0, x1), (y0, y1), (z0, z1), bz = MANCHE_R
    manche = pave(((x0, x1), (y0, y1), (z0, z1)), Vector((0, 0, 0)), index_mat=0, biseau=bz,
                  segments=1)
    pieces.append(ordonner(manche))
    rf, pas, dy, cf = CORDAGE
    limite_x = ax - rc
    verticaux, horizontaux = [], []
    k = 0
    while True:
        x = pas / 2 + k * pas
        if x >= limite_x - 1e-9:
            break
        for xx in (-x, x):
            hz = az * sqrt(1 - (xx / ax) ** 2)
            pieces.append(tige((xx, -dy, zc - hz), (xx, -dy, zc + hz), rf, cf, 0, angle0=pi / 4))
            verticaux.append(r6(xx))
        k += 1
    k = 0
    while True:
        dz = k * pas
        if dz >= az - rc - 1e-9:
            break
        for zz in sorted({zc - dz, zc + dz}):
            hx = ax * sqrt(1 - ((zz - zc) / az) ** 2)
            pieces.append(tige((-hx, dy, zz), (hx, dy, zz), rf, cf, 0, angle0=pi / 4))
            horizontaux.append(r6(zz))
        k += 1
    print(f"Cordage : {len(verticaux)} fils verticaux (x = {sorted(verticaux)}), "
          f"{len(horizontaux)} horizontaux (z de {min(horizontaux)} à {max(horizontaux)})")
    return pieces


def matrice_raquette(x):
    rx, ry, rz = RAQ_ROTATION
    return Matrix.Translation((x, RAQ_Y, RAQ_Z0)) @ \
        Euler((radians(rx), radians(ry), radians(rz)), "XYZ").to_matrix().to_4x4()


def distance_meuble(points):
    """Plus petite distance des points au volume du meuble sous son arête (x ≤ 2,25,
    z ≤ 0,465, y dans 3,22–3,60)."""
    xm, zm, (ya, yb) = MEUBLE_ARETE
    best = 1e9
    for p in points:
        dx = max(p.x - xm, 0.0)
        dz = max(p.z - zm, 0.0)
        dy = max(ya - p.y, 0.0, p.y - yb)
        best = min(best, sqrt(dx * dx + dy * dy + dz * dz))
    return best


def raquette(col):
    """`obj_raquette` : posée au sol contre le côté droit du meuble, rotation (-12 ; 0 ; 90)."""
    pieces = raquette_maillage()
    tris = sum(triangles_bm(b) for b in pieces)
    local = [v.co.copy() for b in pieces for v in b.verts]
    x = RAQ_X_DEPART
    for _ in range(6):                          # la distance varie comme x : 2 tours suffisent
        m = matrice_raquette(x)
        x = x + JEU_MEUBLE - distance_meuble([m @ p for p in local])
    x = r6(x)
    m = matrice_raquette(x)
    jeu = distance_meuble([m @ p for p in local])
    obj = assembler("obj_raquette", pieces, Vector((x, RAQ_Y, RAQ_Z0)), ["ecran"], col,
                    emission={"ecran": 0.0})
    obj.rotation_euler = Euler(tuple(radians(a) for a in RAQ_ROTATION), "XYZ")
    extras(obj, pf_section="tennis", pf_anim="bascule")
    print(f"obj_raquette : origine ({x:.4f}, {RAQ_Y}, {RAQ_Z0}), rotation {RAQ_ROTATION} ; "
          f"jeu au meuble {jeu * 1000:.2f} mm ; {tris} triangles")
    return obj


# --- Ballon ----------------------------------------------------------------------------------------

def ballon(col):
    """`obj_ballon` : sphère en `accent` et 4 lignes plates en `ecran` (2 grands cercles,
    2 petits cercles), tournées ensemble dans la géométrie."""
    R, zc, cotes, rangs = BALLON
    o = ORIGINE_BALLON
    bm = nouveau()
    profil = [(r6(R * sin(pi * k / rangs)), r6(-R * cos(pi * k / rangs))) for k in range(rangs + 1)]
    profil[0] = (0.0, profil[0][1])
    profil[-1] = (0.0, profil[-1][1])
    tour(bm, profil, cotes, Vector((0.0, 0.0, zc)), AXE_Z, AXE_X, 0, Vector((0, 0, 0)))
    lisser(bm, 60.0)
    pieces = [bm]
    largeur, segments, ecarts, angle = LIGNES
    rx, ry, rz = (radians(a) for a in LIGNES_ROTATION)
    rot = Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X")
    centre = Vector((0.0, 0.0, zc))
    a_petit = radians(angle)
    # (axe, demi-angle d'ouverture, écart) ; axe commun des grands cercles : Z
    cercles = ((AXE_X, pi / 2, ecarts[0]), (AXE_Y, pi / 2, ecarts[1]),
               (AXE_Z, a_petit, ecarts[2]), (-AXE_Z, a_petit, ecarts[2]))
    for axe, alpha, ecart in cercles:
        rb = R + ecart
        da = largeur / 2 / rb
        u = AXE_Z if abs(axe.z) < 0.5 else AXE_X
        u = (u - axe * u.dot(axe)).normalized()
        w = axe.cross(u)
        lb = nouveau()
        bords = []
        for al in (alpha - da, alpha + da):
            anneau = []
            for k in range(segments):
                phi = 2 * pi * k / segments
                p = axe * cos(al) + (u * cos(phi) + w * sin(phi)) * sin(al)
                anneau.append(lb.verts.new(tuple(r6(v) for v in centre + rot @ (p * rb))))
            bords.append(anneau)
        for k in range(segments):
            kk = (k + 1) % segments
            f = lb.faces.new((bords[0][k], bords[0][kk], bords[1][kk], bords[1][k]))
            f.material_index = 1
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - centre) < 0:
                f.normal_flip()
        lisser(lb, 30.0)
        pieces.append(lb)
    tris = sum(triangles_bm(b) for b in pieces)
    obj = assembler("obj_ballon", pieces, o, ["accent", "ecran"], col, emission={"ecran": 0.0})
    extras(obj, pf_section="basket", pf_anim="rebond", pf_course=COURSE)
    print(f"obj_ballon : rayon {R}, centre à z = {zc}, {cotes} côtés et {rangs} rangs ; 4 lignes "
          f"de {largeur} m, {segments} segments ; origine ({o.x:.4f}, {o.y:.4f}, {o.z:.4f}) ; "
          f"{tris} triangles")
    return obj


# --- Points de caméra et contrôles -------------------------------------------------------------

def points_camera(col):
    for nom, position in CAMERAS.items():
        vide = bpy.data.objects.new(nom, None)
        if vide.name != nom:
            raise RuntimeError(f"ERREUR : le nom « {nom} » est déjà pris ({vide.name})")
        vide.location = position
        vide.empty_display_size = 0.15
        col.objects.link(vide)


def verifier_placement(objets):
    """Aucun sommet en y > 3,60, en z < 0 ni en x > 3,60 ; bas des instruments et appui."""
    bpy.context.view_layer.update()
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        o = obj.matrix_world.translation
        rot = tuple(round(v, 4) for v in obj.matrix_world.to_euler())
        print(f"Placement : {obj.name:<22} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.5f}..{maxi[2]:.4f} ; origine ({o.x:.4f}, {o.y:.4f}, "
              f"{o.z:.4f}), rotation {rot}")
        if maxi[1] > 3.60 + EPS or mini[2] < -EPS or maxi[0] > 3.60 + EPS:
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")


def main():
    blend = ASSETS / "blend" / "a11_musique_sport.blend"
    ouvrir_blend(blend)

    objets_col = collection("OBJETS")
    cameras = collection("CAMERAS")
    col = collection_propre("A11_MUSIQUE_SPORT", objets_col)
    col_cam = collection_propre("A11_MUSIQUE_SPORT_CAMERAS", cameras)

    print("Instruments :")
    guitares_, tris, matrices, poses = guitares(col)
    cordes = cordes_acoustique(guitares_, matrices["acoustique"], col)
    raquette_ = raquette(col)
    ballon_ = ballon(col)
    points_camera(col_cam)

    maillages = sorted(col.all_objects, key=lambda o: o.name)
    for obj in maillages + sorted(col_cam.all_objects, key=lambda o: o.name):
        extras(obj, pf_asset=ETAPE)
    for obj in maillages:
        uv_bake(obj)
    verifier_placement(maillages)

    n = verifier_budget(col, BUDGET, nom=ETAPE)
    print(f"Triangles visés : moins de {VISEE} : {'oui' if n < VISEE else 'NON'}")
    print("Triangles de obj_guitares par partie : "
          + " ; ".join(f"{k} {v}" for k, v in tris.items()))
    total_prim = 0
    for obj in maillages:
        p = primitives(obj)
        total_prim += p
        print(f"  {obj.name:<22} {triangles_objet(obj):>5} triangles, {p} primitive(s)")
    print(f"Primitives (appels de dessin) A11 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    cumul = PRIMITIVES_AVANT + total_prim
    print(f"Primitives cumulées : {PRIMITIVES_AVANT} (A01 à A10) + {total_prim} (A11) = "
          f"{cumul}, moins de {APPELS_MAX} (règle 18) : {'oui' if cumul < APPELS_MAX else 'NON'}")
    if cumul >= APPELS_MAX:
        raise RuntimeError("ERREUR : règle 18 dépassée")

    if "--sans-contexte" not in sys.argv:
        contexte = importer_contexte(CONTEXTE)
        for obj in sorted(contexte.all_objects, key=lambda o: o.name):
            if obj.parent or obj.children:
                parent = obj.parent.name if obj.parent else "-"
                p = obj.matrix_world.translation
                print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                      f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
        apercu(ASSETS / "apercus" / "a11.png", [col, contexte])
        n_ctx = f" et {len(contexte.all_objects)} dans {contexte.name}"
    else:
        n_ctx = " (sans contexte)"

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans "
          f"A11_MUSIQUE_SPORT, {len(col_cam.all_objects)} dans A11_MUSIQUE_SPORT_CAMERAS{n_ctx})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a11.glb", [objets_col, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
