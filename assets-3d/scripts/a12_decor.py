"""A12 : décor de la pièce, neuf objets sans interaction.

Ni `pf_section`, ni `pf_anim`, ni `pf_vue`, ni point de caméra : `pf_asset = "A12"` seulement.
- `deco_tapis` : tapis au milieu de la pièce, devant la chaise, cadre plat en `accent` ;
- `deco_plante_sol` : grande plante à larges feuilles ovales, dans l'angle avant gauche ;
- `deco_plante_meuble` : sansevière sur le meuble à vinyles ;
- `deco_lampe` : lampe champignon sur le meuble à vinyles, dessous du chapeau en `led` ;
- `deco_vase_beige` : vase sur la bibliothèque ;
- `deco_vase_orange` : petit vase et tiges sèches sur l'appui de fenêtre ;
- `deco_robot` : petit robot debout sur l'enceinte (forme inventée et générique) ;
- `deco_plante_grasse` : rosette dans un pot orange, sur le bureau ;
- `deco_ampli` : petit ampli au sol devant les guitares, devant la basse
  (ajout demandé par Loïc pendant l'étape ; il cache un peu le porte-guitare depuis
  cam_guitares, exception acceptée par Loïc).

Les feuilles sont de petits volumes fermés, comme dans A09. Une feuille qui traverserait une
autre feuille, une tige, le pot ou un objet de la pièce (lu dans les .glb d'A01 à A11) essaie
une liste fixe de variantes, jamais un tirage au hasard. Le compte de la règle 32 (appels de
dessin après regroupement du décor fixe) est relu dans a01.glb à a12.glb après l'export.
L'aperçu montre aussi A01 à A11, importés dans APERCU_CONTEXTE, jamais exportée.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import atan2, cos, pi, radians, sin, tan
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from apercu import apercu, importer_contexte
from export import exporter_glb
from lire_glb import lire_binaire, lire_json, matrice_locale
from outils import (assembler, biseauter, catmull_rom, cellules, collection,
                    collection_propre, couvrir, cylindre, dans, doublons, extras, lisser, nouveau,
                    ordonner, ouvrir_blend, pave, primitives, r6, retirer, toutes, tour,
                    triangles_objet, uv_bake, verifier_budget)

ETAPE = "A12"
BUDGET = 25000                                  # règle 8 (table des budgets)
VISEE = 12000                                   # triangles visés (prompt)
# Primitives par objet, dans l'ordre du prompt, puis l'ampli (ajout de Loïc).
PRIMITIVES_ATTENDUES = {"deco_tapis": 2, "deco_plante_sol": 3, "deco_plante_meuble": 3,
                        "deco_lampe": 2, "deco_vase_beige": 1, "deco_vase_orange": 3,
                        "deco_robot": 4, "deco_plante_grasse": 3, "deco_ampli": 3}
PRIMITIVES_MAX = 24                             # 21 du prompt + 3 pour l'ampli
APPELS_MAX = 100                                # pièce entière (règles 18 et 32)
ATTENDU_32 = (120, 67, 13)                      # exportées, cliquables ou animées, décor fixe
EMISSION = {"led": 0.1, "ecran": 0.0}           # LED à 0,1 comme A04 à A10 ; `ecran` éteint
EPS = 1e-6
CR_PAS = 8                                      # points par segment de Catmull-Rom

AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# --- Tapis ------------------------------------------------------------------------------------
TAPIS_ORIGINE = Vector((2.17, 1.80, 0.0))
TAPIS = ((1.42, 2.92), (0.90, 2.70), (0.0, 0.008))
TAPIS_BISEAU, TAPIS_SEGMENTS = 0.003, 2         # sur les arêtes du dessus seulement
CADRE_Z = 0.0085                                # 0,5 mm au-dessus du tapis
CADRE_LARGEUR = 0.016
CADRE_RETRAIT = 0.08                            # du bord du tapis au bord extérieur du cadre

# --- Grande plante (angle avant gauche) -------------------------------------------------------
PS_ORIGINE = Vector((0.33, 0.33, 0.0))
PS_POT_COTES = 32
PS_POT = ((0.115, 0.0), (0.150, 0.27), (0.152, 0.285), (0.146, 0.30), (0.136, 0.30),
          (0.130, 0.270), (0.0, 0.270))         # dernier segment : terre en `noyer`
PS_TERRE = 0.270
PS_TIGES = (                                    # (x, y relatifs à l'origine ; z)
    ((0.0, 0.0, 0.265), (0.01, 0.0, 0.55), (0.0, 0.01, 0.85), (0.01, 0.0, 1.15)),
    ((0.04, -0.03, 0.265), (0.07, -0.05, 0.50), (0.085, -0.07, 0.72), (0.08, -0.08, 0.92)),
    ((-0.04, 0.035, 0.265), (-0.06, 0.06, 0.45), (-0.07, 0.07, 0.62), (-0.065, 0.075, 0.78)),
)
PS_TIGE_RAYONS = (0.011, 0.006)
PS_TIGE_COTES = 6
PS_TIGE_PAS = 0.03                              # un anneau tous les 3 cm
# Feuilles par tige : (nombre, z de la première, z de la dernière, azimut de départ en rad).
PS_FEUILLES = ((11, 0.42, 1.15, 0.0), (8, 0.40, 0.92, 2.1), (6, 0.38, 0.78, 4.0))
PS_DIVERGENCE = 137.5                           # degrés entre deux feuilles d'une tige
PS_ELEVATION = (28.0, 42.0)                     # au départ : 28° + 42° × f
PS_RETOMBEE = (55.0, -20.0)                     # 55° - 20° × f
PS_LONGUEUR = (0.235, -0.06)                    # 0,235 - 0,06 × f
PS_LARGEUR = 0.62                               # largeur / longueur
PS_PLI = 10.0
PS_CONTOUR = ((0.0, 0.03), (0.12, 0.50), (0.32, 0.86), (0.55, 1.0), (0.78, 0.74),
              (0.93, 0.34), (1.0, 0.0))         # (fraction de longueur ; de demi-largeur)
PS_BASE_DANS_TIGE = 0.5                         # base de la feuille à mi-rayon de la tige
PS_ATTACHE = 0.04                               # tige ignorée à ± 4 cm de l'attache

# --- Sansevière (meuble à vinyles) -----------------------------------------------------------
SA_ORIGINE = Vector((1.885, 3.395, 0.465))
SA_POT_COTES = 24
SA_POT = ((0.052, 0.0), (0.070, 0.095), (0.0715, 0.105), (0.067, 0.112), (0.061, 0.112),
          (0.058, 0.098), (0.0, 0.098))         # dernier segment : terre
SA_BASE = 0.095
SA_LARGEUR = 0.042
SA_RETOMBEE = 4.0
SA_PLI = 22.0
SA_AZIMUT = (0.4, 137.5)                        # rad, puis degrés par lame
SA_LAMES = ((0.0, 0.34, 88.0), (0.018, 0.31, 84.0), (0.022, 0.28, 82.0), (0.024, 0.30, 80.0),
            (0.030, 0.24, 77.0), (0.032, 0.26, 76.0), (0.034, 0.20, 74.0), (0.036, 0.22, 72.0),
            (0.038, 0.17, 70.0))                # (distance à l'axe ; longueur ; élévation)
LAME_CONTOUR = ((0.0, 0.55), (0.25, 0.85), (0.55, 1.0), (0.80, 0.75), (0.93, 0.36), (1.0, 0.0))
PIED_LIBRE = 0.02                               # croisements permis au pied des feuilles

# --- Lampe champignon (meuble à vinyles) -----------------------------------------------------
LA_ORIGINE = Vector((2.085, 3.40, 0.465))
LA_COTES = 32
LA_PIED = ((0.050, 0.0), (0.050, 0.008), (0.030, 0.022), (0.022, 0.055), (0.020, 0.10),
           (0.024, 0.135))
LA_LED = ((0.024, 0.128), (0.072, 0.134))       # anneau tourné vers le bas
LA_CHAPEAU = ((0.072, 0.134), (0.086, 0.130), (0.088, 0.138), (0.083, 0.165), (0.066, 0.192),
              (0.038, 0.210), (0.0, 0.216))

# --- Vases --------------------------------------------------------------------------------------
VB_ORIGINE = Vector((0.15, 1.16, 1.90))
VB_COTES = 32
VB = ((0.055, 0.0), (0.085, 0.05), (0.102, 0.12), (0.098, 0.19), (0.070, 0.25), (0.040, 0.285),
      (0.034, 0.315), (0.044, 0.345), (0.039, 0.345), (0.028, 0.315), (0.0, 0.30))

VO_ORIGINE = Vector((1.60, 3.552, 0.90))
VO_COTES = 24
VO = ((0.024, 0.0), (0.038, 0.03), (0.042, 0.065), (0.034, 0.10), (0.018, 0.125), (0.016, 0.14),
      (0.021, 0.152), (0.018, 0.152), (0.013, 0.14), (0.0, 0.13))
VO_FOND = 0.13                                  # fond du col, d'où partent les tiges
VO_DEPART = 0.004                               # les tiges partent 4 mm sous le fond
VO_DEPART_RAYON = 0.006                         # 7 places régulières sur un petit cercle,
                                                # dans l'ordre des bouts : aucune ne croise
VO_TIGE_COTES = 4
VO_TIGE_RAYONS = (0.0018, 0.0012)
VO_TIGE_PAS = 0.02
VO_COURBE = (0.45, 0.25)                        # point de passage : hauteur, écart (fractions)
VO_BOUTS = ((-0.075, -0.012, 0.36), (-0.045, 0.010, 0.42), (-0.015, -0.020, 0.45),
            (0.015, 0.012, 0.40), (0.045, -0.015, 0.43), (0.080, 0.004, 0.35),
            (0.0, -0.030, 0.33))                # (x, y relatifs ; hauteur)
VO_EPI_COTES = 8
VO_EPI = ((0.0, 0.0), (0.007, 0.012), (0.0095, 0.030), (0.007, 0.052), (0.0, 0.070))
VO_EPI_ENFONCE = 0.006                          # le bout de la tige entre dans l'épi

# --- Robot (sur l'enceinte), cotes relatives à l'origine, x symétrique -----------------------
RO_ORIGINE = Vector((0.78, 3.44, 0.705))
RO_BISEAU = (0.003, 2)                          # corps et tête
RO_PETIT = (0.001, 1)                           # petites pièces (exception à la règle 19)
RO_PIED = ((0.008, 0.026), (-0.016, 0.014), (0.0, 0.012))
RO_JAMBE = ((0.011, 0.023), (-0.007, 0.007), (0.012, 0.030))
RO_CORPS = ((-0.031, 0.031), (-0.020, 0.020), (0.030, 0.074))
RO_PLASTRON = ((-0.014, 0.014), (0.044, 0.060), 0.0015)        # x, z, relief
RO_BRAS = ((0.033, 0.043), (-0.007, 0.007), (0.035, 0.068))
RO_EPAULE = ((0.031, 0.033), (-0.005, 0.005), (0.058, 0.064))  # entre corps et bras
RO_COU = ((-0.012, 0.012), (-0.012, 0.012), (0.074, 0.079))
RO_TETE = ((-0.036, 0.036), (-0.025, 0.025), (0.079, 0.128))
RO_VISAGE = ((-0.029, 0.029), (0.088, 0.119), 0.0015)
RO_OEIL = ((0.009, 0.019), (0.099, 0.109), 0.001)
RO_ANTENNE = ((-0.002, 0.002), (-0.002, 0.002), (0.128, 0.149))  # entre dans la boule
RO_BOULE = (0.006, 0.153, 12, 8)                # rayon, z du centre, côtés, rangs

# --- Plante grasse (bureau) -------------------------------------------------------------------
PG_ORIGINE = Vector((0.60, 1.575, 0.75))
PG_POT_COTES = 24
PG_POT = ((0.028, 0.0), (0.038, 0.042), (0.039, 0.048), (0.035, 0.048), (0.033, 0.040),
          (0.0, 0.040))                         # dernier segment : terre
PG_BASE = 0.040                                 # 0,042 dans le prompt : voir le rapport
PG_LARGEUR = 0.021
PG_RETOMBEE = -18.0                             # la pointe remonte
PG_PLI = 14.0
PG_COURONNES = ((8, 0.010, 22.0, 0.042, 0.0), (7, 0.007, 46.0, 0.034, 0.35),
                (5, 0.003, 70.0, 0.026, 0.1))  # (nombre ; distance ; élévation ; long. ; az0)

# --- Ampli (au sol, devant la basse, entre le tapis et le porte-guitare) -----------------------
AM_ORIGINE = Vector((2.60, 2.82, 0.0))
AM_CAISSON = ((-0.16, 0.16), (-0.09, 0.09), (0.0, 0.26))        # face avant vers la pièce
AM_BISEAU = (0.005, 2)
AM_GRILLE = ((-0.135, 0.135), (0.022, 0.190), 0.0015)            # x, z, relief
AM_BOUTONS = ((-0.10, -0.065, -0.03, 0.005), 0.225, 0.008, 0.010, 12)  # x, z, rayon, saillie
AM_JEU_FACE = 0.00001                           # boutons à 0,01 mm de la face (comme A10)
AM_VOYANT = ((0.100, 0.110), (0.220, 0.230), 0.002)
AM_PIEDS = (((-0.060, -0.045), (0.045, 0.060)), (-0.010, 0.010), (0.26, 0.278))
AM_BARRE = ((-0.060, 0.060), (-0.010, 0.010), (0.278, 0.290))

# --- Feuilles : variantes essayées dans l'ordre (azimut en degrés, élévation en degrés,
# facteur de longueur), jamais de tirage au hasard.
# Les 7 premières sont celles du prompt ; les suivantes (combinaisons, puis azimuts plus
# grands, comme les variantes d'A09) servent aux feuilles basses tournées vers une autre tige.
VARIANTES = ((0.0, 0.0, 1.0), (15.0, 0.0, 1.0), (-15.0, 0.0, 1.0), (30.0, 0.0, 1.0),
             (-30.0, 0.0, 1.0), (0.0, 10.0, 1.0), (0.0, 0.0, 0.85),
             (15.0, 10.0, 0.85), (-15.0, 10.0, 0.85), (30.0, 10.0, 0.85), (-30.0, 10.0, 0.85),
             (45.0, 0.0, 1.0), (-45.0, 0.0, 1.0), (60.0, 0.0, 1.0), (-60.0, 0.0, 1.0),
             (90.0, 0.0, 1.0), (-90.0, 0.0, 1.0), (45.0, 10.0, 0.85), (-45.0, 10.0, 0.85),
             (60.0, 10.0, 0.85), (-60.0, 10.0, 0.85), (90.0, 10.0, 0.85), (-90.0, 10.0, 0.85))
EPAISSEUR = 0.001
PAS_NERVURE = 24                                # pas d'intégration de la nervure courbe

# --- Pièce : murs (faces intérieures) et objets des étapes précédentes ----------------------
PIECE = ((0.0, 3.60), (0.0, 3.60), (0.0, 2.60))
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 12)]
TOUS_GLB = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 13)]


# --- Lecture des .glb d'A01 à A11 (obstacles des feuilles), sans Blender ----------------------

def _accesseur(gl, binaire, i):
    a = gl["accessors"][i]
    vue = gl["bufferViews"][a["bufferView"]]
    debut = vue.get("byteOffset", 0) + a.get("byteOffset", 0)
    types = {5123: np.uint16, 5125: np.uint32, 5126: np.float32, 5121: np.uint8}
    largeur = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    t = np.frombuffer(binaire, types[a["componentType"]], a["count"] * largeur, debut)
    return t.reshape(-1, largeur) if largeur > 1 else t


def triangles_glb(chemin):
    """Triangles de tous les maillages d'un .glb, dans le repère de la pièce (Z haut)."""
    gl, binaire = lire_json(chemin), lire_binaire(chemin)
    parents = {c: i for i, n in enumerate(gl["nodes"]) for c in n.get("children", [])}

    def monde(i):
        m = np.array(matrice_locale(gl["nodes"][i]))
        return monde(parents[i]) @ m if i in parents else m

    vers_blender = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
    res = []
    for i, n in enumerate(gl["nodes"]):
        if "mesh" not in n:
            continue
        m = monde(i)
        for p in gl["meshes"][n["mesh"]]["primitives"]:
            v = _accesseur(gl, binaire, p["attributes"]["POSITION"]).astype(float)
            v = (v @ m[:3, :3].T + m[:3, 3]) @ vers_blender.T
            res.append(v[_accesseur(gl, binaire, p["indices"]).reshape(-1, 3)])
    return np.concatenate(res)


def arbre_contexte(tris, boite, marge=0.05):
    """BVH des triangles du contexte qui touchent la boîte (élargie de `marge`)."""
    lo = np.array([b[0] - marge for b in boite])
    hi = np.array([b[1] + marge for b in boite])
    garde = np.all((tris.max(axis=1) >= lo) & (tris.min(axis=1) <= hi), axis=1)
    t = tris[garde]
    if not len(t):
        return None
    sommets = [Vector(p) for p in t.reshape(-1, 3)]
    return BVHTree.FromPolygons(sommets, [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(t))])


# --- Géométrie brute (listes de sommets et de faces) ------------------------------------------

def vers_bmesh(sommets, faces, idx, lissage):
    bm = nouveau()
    vs = [bm.verts.new(tuple(r6(c) for c in p)) for p in sommets]
    for f in faces:
        bm.faces.new([vs[i] for i in f]).material_index = idx
    lisser(bm, lissage)
    return bm


def morceau_bm(bm):
    bm.verts.index_update()
    return [v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]


def arbre(morceaux):
    sommets, faces = [], []
    for vs, fs in morceaux:
        n = len(sommets)
        sommets += list(vs)
        faces += [[i + n for i in f] for f in fs]
    return BVHTree.FromPolygons(sommets, faces) if faces else None


def touche(morceau, arbres):
    t = arbre([morceau])
    return any(a is not None and t.overlap(a) for a in arbres)


def triangles_bm(bm):
    return sum(len(f.verts) - 2 for f in bm.faces)


def decaler(morceau, o):
    """Morceau exprimé par rapport à `o` -> repère de la pièce (pour le BVH du contexte)."""
    vs, fs = morceau
    return [v + o for v in vs], fs


# --- Feuille et lame ------------------------------------------------------------------------

def _contour_en(contour, u):
    for (u0, v0), (u1, v1) in zip(contour, contour[1:]):
        if u0 - 1e-12 <= u <= u1 + 1e-12:
            return v0 + (v1 - v0) * (u - u0) / max(u1 - u0, 1e-12)
    return contour[-1][1]


def feuille(base, azimut, elev0, retombee, longueur, demi_largeur, pli, contour, o,
            u_debut=0.0):
    """Feuille ou lame : petit volume fermé de EPAISSEUR, pliée de `pli` degrés le long de
    sa nervure. La nervure part de `base` dans la direction `azimut` (rad), avec l'élévation
    `elev0` (degrés) qui baisse linéairement de `retombee` jusqu'à la pointe. `contour` :
    (fraction de longueur ; fraction de demi-largeur). Avec `u_debut`, seule la partie au-delà
    de cette fraction est construite (contrôle des croisements hors du pied).
    Renvoie (sommets relatifs à `o`, faces)."""
    rad = Vector((cos(azimut), sin(azimut), 0.0))
    w = AXE_Z.cross(rad).normalized()
    L = longueur
    # Nervure : intégration de la direction le long de la longueur.
    pos, us = [base.copy()], [0.0]
    for k in range(PAS_NERVURE):
        u = (k + 0.5) / PAS_NERVURE
        th = radians(elev0 - retombee * u)
        pos.append(pos[-1] + (rad * cos(th) + AXE_Z * sin(th)) * (L / PAS_NERVURE))
        us.append((k + 1) / PAS_NERVURE)

    def nervure(u):
        x = u * PAS_NERVURE
        k = min(int(x), PAS_NERVURE - 1)
        return pos[k].lerp(pos[k + 1], x - k)

    stations = sorted({u_debut} | {u for u, _ in contour if u > u_debut + 1e-9})
    sommets, avant, arriere = [], [], []

    def ajoute(p):
        sommets.append(p - o)
        return len(sommets) - 1

    for u in stations:
        th = radians(elev0 - retombee * u)
        t = rad * cos(th) + AXE_Z * sin(th)
        n = t.cross(w)
        p, v = nervure(u), _contour_en(contour, u) * demi_largeur
        chute = -v * tan(radians(pli))
        rang = []
        for cote in (1, -1):                    # avant (+n), arrière (-n)
            e = n * (cote * EPAISSEUR / 2)
            if v < 1e-9:
                rang.append((ajoute(p + e),) * 3)
            else:
                rang.append((ajoute(p + w * v + n * chute + e), ajoute(p + e),
                             ajoute(p - w * v + n * chute + e)))
        avant.append(rang[0])
        arriere.append(rang[1])
    faces = []

    def tri(a, b, c, sens):
        if len({a, b, c}) == 3:
            faces.append((a, b, c) if sens else (a, c, b))

    for rangs, sens in ((avant, True), (arriere, False)):
        for (g0, m0, d0), (g1, m1, d1) in zip(rangs, rangs[1:]):
            # Gauche (+w) : (m0, m1, g1, g0) ; droite (-w) : (m0, d0, d1, m1).
            tri(m0, m1, g1, sens)
            tri(m0, g1, g0, sens)
            tri(m0, d0, d1, sens)
            tri(m0, d1, m1, sens)
    # Chant : contour parcouru dans le sens trigonométrique vu de +n (nervure au départ,
    # côté droit jusqu'à la pointe, côté gauche en revenant).
    def boucle(rangs):
        b = [rangs[0][1]] + [r[2] for r in rangs] + [r[0] for r in reversed(rangs)]
        uniques = []
        for i in b:
            if not uniques or uniques[-1] != i:
                uniques.append(i)
        if uniques[0] == uniques[-1]:
            uniques.pop()
        return uniques

    fa, fb = boucle(avant), boucle(arriere)
    for k in range(len(fa)):
        p, q = k, (k + 1) % len(fa)
        tri(fb[p], fb[q], fa[q], True)
        tri(fb[p], fa[q], fa[p], True)
    return [Vector(tuple(r6(c) for c in v)) for v in sommets], faces


# --- Tiges (tubes le long d'une courbe) -------------------------------------------------------

class Tige:
    """Polyligne dense d'une courbe de Catmull-Rom, abscisse curviligne, rayon décroissant."""

    def __init__(self, points, rayons):
        self.dense = catmull_rom([Vector(p) for p in points], CR_PAS)
        self.s = [0.0]
        for a, b in zip(self.dense, self.dense[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.longueur = self.s[-1]
        self.rayons = rayons

    def point(self, s):
        s = min(max(s, 0.0), self.longueur)
        for k in range(len(self.s) - 1):
            if self.s[k + 1] >= s:
                f = (s - self.s[k]) / max(self.s[k + 1] - self.s[k], 1e-12)
                a, b = self.dense[k], self.dense[k + 1]
                return a.lerp(b, f), (b - a).normalized()
        return self.dense[-1], (self.dense[-1] - self.dense[-2]).normalized()

    def rayon(self, s):
        r0, r1 = self.rayons
        return r0 + (r1 - r0) * s / self.longueur

    def abscisse_z(self, z):
        """Abscisse du point de la tige à la hauteur z (la tige monte toujours)."""
        if z >= self.dense[-1].z - 1e-12:
            return self.longueur
        for k in range(len(self.dense) - 1):
            a, b = self.dense[k], self.dense[k + 1]
            if a.z <= z <= b.z:
                return self.s[k] + (self.s[k + 1] - self.s[k]) * (z - a.z) / max(b.z - a.z, 1e-12)
        raise RuntimeError(f"ERREUR : hauteur {z} hors de la tige")


def tube(tige, cotes, pas, o, normale0=AXE_X):
    """Tube le long de la tige, repères transportés ; départ ouvert, bout fermé en pointe.
    Renvoie (sommets, faces, abscisse de chaque face)."""
    n = max(2, round(tige.longueur / pas))
    abscisses = [tige.longueur * k / n for k in range(n + 1)]
    sommets, faces, s_faces, anneaux = [], [], [], []
    u = None
    for s in abscisses:
        p, t = tige.point(s)
        u = (normale0 if u is None else u)
        u = (u - t * u.dot(t)).normalized()
        w = t.cross(u)
        r = tige.rayon(s)
        anneau = []
        for k in range(cotes):
            a = 2 * pi * k / cotes
            anneau.append(len(sommets))
            sommets.append(p + (u * cos(a) + w * sin(a)) * r - o)
        anneaux.append(anneau)
    for j, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
        for k in range(cotes):
            m = (k + 1) % cotes
            faces.append((a[k], a[m], b[m], b[k]))
            s_faces.append((abscisses[j] + abscisses[j + 1]) / 2)
    p, t = tige.point(tige.longueur)
    pointe = len(sommets)
    sommets.append(p + t * tige.rayon(tige.longueur) - o)
    for k in range(cotes):
        faces.append((anneaux[-1][k], anneaux[-1][(k + 1) % cotes], pointe))
        s_faces.append(tige.longueur)
    return [Vector(tuple(r6(c) for c in v)) for v in sommets], faces, s_faces


# --- Placement des feuilles avec variantes ---------------------------------------------------

def placer(construire, obstacles, contexte, o, pied=None, terre=None):
    """Essaie les VARIANTES dans l'ordre ; `construire(daz, delev, facteur, u_debut)` rend une
    feuille. `obstacles` : arbres (repère de l'objet) ; `contexte` : arbre de la pièce.
    Avec `pied`, les croisements avec `pied[0]` (pieds des autres feuilles) sont permis sur
    `pied[1]` premiers mètres : la feuille sans son pied ne doit pas les toucher, et la
    feuille entière ne doit pas toucher les feuilles sans leur pied (`pied[2]`).
    `terre` : la feuille sans son pied ne doit pas la toucher (le pied y entre).
    Renvoie (feuille, numéro de variante) ou (None, None)."""
    for k, (daz, delev, facteur) in enumerate(VARIANTES):
        m = construire(radians(daz), delev, facteur, 0.0)
        arbres = list(obstacles)
        if pied is None:
            ok = not touche(m, arbres)
        else:
            feuilles_entieres, longueur, queues = pied
            queue = construire(radians(daz), delev, facteur, None)
            ok = (not touche(m, arbres + [queues])
                  and (queue is None or not touche(queue, [feuilles_entieres, terre])))
        if ok and contexte is not None and touche(decaler(m, o), [contexte]):
            ok = False
        if ok:
            return m, k
    return None, None


# --- Objets ------------------------------------------------------------------------------------

def tapis(col):
    """Plaque biseautée sur les arêtes du dessus, dessous retiré ; cadre plat en `accent`."""
    o = TAPIS_ORIGINE
    bm = nouveau()
    cellules(bm, TAPIS, toutes(TAPIS), o, 0)
    bm.normal_update()
    dessus = [e for e in bm.edges if all(abs(v.co.z + o.z - TAPIS[2][1]) < EPS for v in e.verts)]
    biseauter(bm, TAPIS_BISEAU, TAPIS_SEGMENTS, dessus)
    retirer(bm, [f for f in bm.faces if all(abs(v.co.z) < EPS for v in f.verts)])
    plaque = ordonner(bm)
    (x0, x1), (y0, y1) = TAPIS[0], TAPIS[1]
    a, l = CADRE_RETRAIT, CADRE_LARGEUR
    ext = (r6(x0 + a), r6(x1 - a), r6(y0 + a), r6(y1 - a))
    bandes = (((ext[0], ext[1]), (ext[2], r6(ext[2] + l))),
              ((ext[0], ext[1]), (r6(ext[3] - l), ext[3])),
              ((ext[0], r6(ext[0] + l)), (r6(ext[2] + l), r6(ext[3] - l))),
              ((r6(ext[1] - l), ext[1]), (r6(ext[2] + l), r6(ext[3] - l))))
    cadre = nouveau()
    for (bx0, bx1), (by0, by1) in bandes:
        vs = [cadre.verts.new(Vector((x, y, CADRE_Z)) - o)
              for x, y in ((bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1))]
        cadre.faces.new(vs).material_index = 1
    print(f"deco_tapis : plaque x {x0}-{x1}, y {y0}-{y1}, z 0-{TAPIS[2][1]} ; cadre extérieur "
          f"x {ext[0]}-{ext[1]}, y {ext[2]}-{ext[3]}, largeur {l}, z {CADRE_Z}")
    return assembler("deco_tapis", [plaque, ordonner(cadre)], o, ["tapis", "accent"], col)


def pot(profil, cotes, origine, idx_pot, idx_terre, lissage=50.0):
    """Pot (profil sauf le dernier point) et terre (disque du dernier segment), à part."""
    parois, terre = nouveau(), nouveau()
    tour(parois, profil[:-1], cotes, origine, AXE_Z, AXE_X, idx_pot, origine)
    tour(terre, profil[-2:], cotes, origine, AXE_Z, AXE_X, idx_terre, origine)
    lisser(parois, lissage)
    lisser(terre, lissage)
    return parois, terre


def plante_sol(col, ctx):
    o = PS_ORIGINE
    BLANC, NOYER, PLANTE = range(3)
    pot_, terre = pot(PS_POT, PS_POT_COTES, o, BLANC, NOYER)
    tiges = [Tige([o + Vector(p) - Vector((0, 0, o.z)) for p in pts], PS_TIGE_RAYONS)
             for pts in PS_TIGES]
    tubes = [tube(t, PS_TIGE_COTES, PS_TIGE_PAS, o) for t in tiges]
    a_pot = arbre([morceau_bm(pot_), morceau_bm(terre)])
    boite = ((0.0, 0.70), (0.0, 0.70), (0.0, 1.50))
    contexte = arbre_contexte(ctx, boite)
    feuilles, changees, lignes = [], [], []
    for n_t, (tige, (ts, tf, tsf), (n, z0, z1, a0)) in enumerate(zip(tiges, tubes, PS_FEUILLES)):
        autres = arbre([(t[0], t[1]) for k, t in enumerate(tubes) if k != n_t])
        for k in range(n):
            f = k / (n - 1)
            z = z0 + (z1 - z0) * f
            s = tige.abscisse_z(z)
            p, _ = tige.point(s)
            az = a0 + radians(PS_DIVERGENCE) * k
            elev = PS_ELEVATION[0] + PS_ELEVATION[1] * f
            ret = PS_RETOMBEE[0] + PS_RETOMBEE[1] * f
            L = PS_LONGUEUR[0] + PS_LONGUEUR[1] * f
            loin = [fc for fc, sf in zip(tf, tsf) if abs(sf - s) > PS_ATTACHE]
            propre = arbre([(ts, loin)]) if loin else None
            r = tige.rayon(s) * PS_BASE_DANS_TIGE

            def construire(daz, delev, facteur, u_debut, az=az, elev=elev, ret=ret, L=L, p=p,
                           r=r):
                a = az + daz
                base = p + Vector((cos(a), sin(a), 0.0)) * r
                return feuille(base, a, elev + delev, ret, L * facteur,
                               PS_LARGEUR * L * facteur / 2, PS_PLI, PS_CONTOUR, o)

            m, var = placer(construire, [a_pot, autres, propre, arbre(feuilles)], contexte, o)
            if m is None:
                raise RuntimeError(f"ERREUR : feuille {k} de la tige T{n_t + 1} sans place")
            feuilles.append(m)
            if var:
                changees.append(f"T{n_t + 1}-{k} variante {var} {VARIANTES[var]}")
        lignes.append(f"T{n_t + 1} {tige.longueur:.3f} m, {n} feuilles")
    print(f"deco_plante_sol : {' ; '.join(lignes)} ; feuilles {len(feuilles)} ; changées "
          f"{len(changees)}" + (f" : {', '.join(changees)}" if changees else ""))
    pieces = [pot_, terre] + [vers_bmesh(t[0], t[1], NOYER, 70.0) for t in tubes] + \
             [vers_bmesh(v, fc, PLANTE, 60.0) for v, fc in feuilles]
    obj = assembler("deco_plante_sol", pieces, o, ["blanc_meuble", "noyer", "plante"], col)
    return obj, len(feuilles), changees


def rosette(nom, o, lames, largeur, retombee, pli, cles, pot_profil, cotes, base_z, col, ctx,
            boite):
    """Pot, terre et feuilles nées au même endroit (sansevière, plante grasse).
    `lames` : liste de (azimut rad, distance à l'axe, élévation, longueur)."""
    POT, NOYER, PLANTE = range(3)
    pot_, terre = pot(pot_profil, cotes, o, POT, NOYER)
    a_pot, a_terre = arbre([morceau_bm(pot_)]), arbre([morceau_bm(terre)])
    contexte = arbre_contexte(ctx, boite)
    entieres, queues, changees = [], [], []
    for k, (az, d, elev, L) in enumerate(lames):
        def construire(daz, delev, facteur, u_debut, az=az, d=d, elev=elev, L=L):
            a = az + daz
            base = o + Vector((cos(a) * d, sin(a) * d, base_z))
            Lf = L * facteur
            if u_debut is None:                 # feuille sans son pied
                if Lf <= PIED_LIBRE:
                    return None
                u_debut = PIED_LIBRE / Lf
            return feuille(base, a, elev + delev, retombee, Lf, largeur / 2, pli,
                           LAME_CONTOUR, o, u_debut)

        m, var = placer(construire, [a_pot], contexte, o,
                        pied=(arbre(entieres), PIED_LIBRE, arbre(queues)), terre=a_terre)
        if m is None:
            raise RuntimeError(f"ERREUR : {nom}, feuille {k} sans place")
        daz, delev, facteur = VARIANTES[var]
        entieres.append(m)
        q = construire(radians(daz), delev, facteur, None)
        if q is not None:
            queues.append(q)
        if var:
            changees.append(f"{k} variante {var} {VARIANTES[var]}")
    print(f"{nom} : {len(entieres)} feuilles ; changées {len(changees)}"
          + (f" : {', '.join(changees)}" if changees else ""))
    pieces = [pot_, terre] + [vers_bmesh(v, f, PLANTE, 60.0) for v, f in entieres]
    return assembler(nom, pieces, o, cles, col), len(entieres), changees


def plante_meuble(col, ctx):
    lames = [(SA_AZIMUT[0] + radians(SA_AZIMUT[1]) * k, d, e, L)
             for k, (d, L, e) in enumerate(SA_LAMES)]
    return rosette("deco_plante_meuble", SA_ORIGINE, lames, SA_LARGEUR, SA_RETOMBEE, SA_PLI,
                   ["tapis", "noyer", "plante"], SA_POT, SA_POT_COTES, SA_BASE, col, ctx,
                   ((1.70, 2.10), (3.20, 3.60), (0.46, 0.95)))


def plante_grasse(col, ctx):
    lames = []
    for nombre, d, e, L, a0 in PG_COURONNES:
        lames += [(a0 + 2 * pi * j / nombre, d, e, L) for j in range(nombre)]
    return rosette("deco_plante_grasse", PG_ORIGINE, lames, PG_LARGEUR, PG_RETOMBEE, PG_PLI,
                   ["accent", "noyer", "plante"], PG_POT, PG_POT_COTES, PG_BASE, col, ctx,
                   ((0.50, 0.70), (1.47, 1.68), (0.74, 0.85)))


def lampe(col):
    o = LA_ORIGINE
    ACCENT, LED = range(2)
    bm = nouveau()
    tour(bm, LA_PIED, LA_COTES, o, AXE_Z, AXE_X, ACCENT, o)
    tour(bm, LA_LED, LA_COTES, o, AXE_Z, AXE_X, LED, o)
    tour(bm, LA_CHAPEAU, LA_COTES, o, AXE_Z, AXE_X, ACCENT, o)
    lisser(bm, 50.0)
    return assembler("deco_lampe", [bm], o, ["accent", "led"], col, EMISSION)


def vase_beige(col):
    o = VB_ORIGINE
    bm = nouveau()
    tour(bm, VB, VB_COTES, o, AXE_Z, AXE_X, 0, o)
    lisser(bm, 50.0)
    return assembler("deco_vase_beige", [bm], o, ["tapis"], col)


def vase_orange(col):
    """Vase, 7 tiges sèches qui partent du fond du col, un épi au bout de chacune."""
    o = VO_ORIGINE
    ACCENT, PARQUET, TAPIS_ = range(3)
    vase = nouveau()
    tour(vase, VO, VO_COTES, o, AXE_Z, AXE_X, ACCENT, o)
    lisser(vase, 50.0)
    pieces, ecarts, tubes = [vase], [], []
    azimut = [atan2(by, bx) % (2 * pi) for bx, by, _ in VO_BOUTS]
    ordre = sorted(range(len(VO_BOUTS)), key=lambda k: azimut[k])
    azimuts = [azimut[k] for k in ordre]
    pas_a = 2 * pi / len(VO_BOUTS)
    # Premier angle : moyenne des écarts entre le bout et sa place (places régulières).
    a0 = sum(a - pas_a * r for r, a in enumerate(azimuts)) / len(azimuts)
    places = {k: a0 + pas_a * r for r, k in enumerate(ordre)}
    for k, (bx, by, h) in enumerate(VO_BOUTS):
        bout = o + Vector((bx, by, h))
        depart = o + Vector((cos(places[k]) * VO_DEPART_RAYON, sin(places[k]) * VO_DEPART_RAYON,
                             VO_FOND - VO_DEPART))
        hm, em = VO_COURBE
        milieu = depart + Vector(((bout.x - depart.x) * em, (bout.y - depart.y) * em,
                                  (bout.z - depart.z) * hm))
        tige = Tige([depart, milieu, bout], VO_TIGE_RAYONS)
        # Jeu au bord intérieur du col, au plus étroit (0,013 à 0,14) et à la lèvre.
        for r_col, h_col in (VO[8], VO[7]):
            s = tige.abscisse_z(o.z + h_col)
            p, _ = tige.point(s)
            ecarts.append(r_col - (p - o).xy.length - tige.rayon(s))
        vs, fs, _ = tube(tige, VO_TIGE_COTES, VO_TIGE_PAS, o)
        tubes.append((vs, fs))
        pieces.append(vers_bmesh(vs, fs, PARQUET, 70.0))
        _, t = tige.point(tige.longueur)
        epi = nouveau()
        u = (AXE_X - t * AXE_X.dot(t)).normalized()
        tour(epi, VO_EPI, VO_EPI_COTES, bout - t * VO_EPI_ENFONCE, t, u,
             PARQUET if k % 2 == 0 else TAPIS_, o)
        lisser(epi, 60.0)
        pieces.append(epi)
    print(f"deco_vase_orange : 7 tiges, départs sur un cercle de {VO_DEPART_RAYON} m (places "
          f"{', '.join(f'{places[k] * 180 / pi:.1f}' for k in range(len(VO_BOUTS)))} degrés), "
          f"aucune ne touche une autre ; jeu minimal au bord intérieur du col (r {VO[8][0]} à "
          f"{VO[8][1]}, r {VO[7][0]} à {VO[7][1]}) : {min(ecarts) * 1000:.2f} mm")
    if min(ecarts) <= 0:
        raise RuntimeError("ERREUR : une tige sèche touche le bord du vase")
    for i in range(len(tubes)):
        for j in range(i + 1, len(tubes)):
            if touche(tubes[i], [arbre([tubes[j]])]):
                raise RuntimeError(f"ERREUR : les tiges sèches {i} et {j} se touchent")
    return assembler("deco_vase_orange", pieces, o, ["accent", "parquet", "tapis"], col)


def miroir(boite):
    (x0, x1), y, z = boite
    return ((-x1, -x0), y, z)


def robot(col):
    """Petit robot debout sur l'enceinte, face vers y négatif."""
    o = RO_ORIGINE
    BLANC, ACCENT, ECRAN, LED = range(4)
    rel = lambda b: tuple((r6(o[i] + b[i][0]), r6(o[i] + b[i][1])) for i in range(3))  # noqa: E731
    corps, tete = rel(RO_CORPS), rel(RO_TETE)
    pieces = []

    def bloc(boite, idx, biseau, cachees=None):
        bm = pave(rel(boite), o, index_mat=idx, biseau=biseau[0], segments=biseau[1],
                  cachees=cachees)
        return couvrir(bm, idx) if idx else bm

    for cote in (1, -1):
        b = (lambda x: x) if cote > 0 else miroir
        pied, jambe = rel(b(RO_PIED)), rel(b(RO_JAMBE))
        bras = rel(b(RO_BRAS))
        pieces.append(bloc(b(RO_PIED), ECRAN, RO_PETIT,
                           lambda p, z=pied[2][0]: p.z < z))
        pieces.append(bloc(b(RO_JAMBE), BLANC, RO_PETIT,
                           lambda p, a=pied, c=corps: dans(p, a) or dans(p, c)))
        pieces.append(bloc(b(RO_BRAS), BLANC, RO_PETIT))
        pieces.append(bloc(b(RO_EPAULE), ECRAN, RO_PETIT,
                           lambda p, c=corps, a=bras: dans(p, c) or dans(p, a)))
    pieces.append(bloc(RO_CORPS, BLANC, RO_BISEAU))
    y_av = RO_CORPS[1][0]
    plastron = (RO_PLASTRON[0], (r6(y_av - RO_PLASTRON[2]), y_av), RO_PLASTRON[1])
    pieces.append(bloc(plastron, ACCENT, RO_PETIT, lambda p, c=corps: dans(p, c)))
    pieces.append(bloc(RO_COU, ECRAN, RO_PETIT,
                       lambda p, c=corps, t=tete: dans(p, c) or dans(p, t)))
    pieces.append(bloc(RO_TETE, BLANC, RO_BISEAU))
    y_t = RO_TETE[1][0]
    visage = (RO_VISAGE[0], (r6(y_t - RO_VISAGE[2]), y_t), RO_VISAGE[1])
    pieces.append(bloc(visage, ECRAN, RO_PETIT, lambda p, t=tete: dans(p, t)))
    y_v = visage[1][0]
    vis = rel(visage)
    for cote in (1, -1):
        oeil = (RO_OEIL[0], (r6(y_v - RO_OEIL[2]), y_v), RO_OEIL[1])
        oeil = oeil if cote > 0 else miroir(oeil)
        # Yeux sans biseau : relief de 1 mm, plus fin qu'un biseau de 1 mm.
        pieces.append(pave(rel(oeil), o, index_mat=LED, cachees=lambda p, v=vis: dans(p, v)))
    boule_r, boule_z, cotes, rangs = RO_BOULE
    pieces.append(bloc(RO_ANTENNE, ECRAN, RO_PETIT, lambda p, t=tete: dans(p, t)))
    boule = nouveau()
    profil = [(r6(boule_r * sin(pi * k / rangs)), r6(boule_z - boule_r * cos(pi * k / rangs)))
              for k in range(rangs + 1)]
    tour(boule, profil, cotes, o, AXE_Z, AXE_X, ACCENT, o)
    lisser(boule, 60.0)
    pieces.append(boule)
    pieces = [ordonner(p) for p in pieces]
    return assembler("deco_robot", pieces, o, ["blanc_meuble", "accent", "ecran", "led"], col,
                     EMISSION)


def ampli(col):
    """Petit ampli générique : caisson, grille en relief, 4 boutons, voyant, poignée."""
    o = AM_ORIGINE
    ECRAN, TAPIS_, LED = range(3)
    rel = lambda b: tuple((r6(o[i] + b[i][0]), r6(o[i] + b[i][1])) for i in range(3))  # noqa: E731
    caisson = rel(AM_CAISSON)
    pieces = [ordonner(pave(caisson, o, index_mat=ECRAN, biseau=AM_BISEAU[0],
                            segments=AM_BISEAU[1], cachees=lambda p: p.z < 0))]
    y_av = AM_CAISSON[1][0]
    grille = (AM_GRILLE[0], (r6(y_av - AM_GRILLE[2]), y_av), AM_GRILLE[1])
    pieces.append(ordonner(couvrir(pave(rel(grille), o, index_mat=TAPIS_, biseau=0.001,
                                        segments=1,
                                        cachees=lambda p: dans(p, caisson)), TAPIS_)))
    xs, z, r, saillie, cotes = AM_BOUTONS
    for x in xs:
        bm = nouveau()
        m = Matrix.Translation(Vector((x, r6(y_av - AM_JEU_FACE), z))) @ \
            Matrix.Rotation(radians(90.0), 4, "X")
        cylindre(bm, r, 0.0, saillie, cotes, m, bouchons=(False, True), index_mat=TAPIS_)
        pieces.append(ordonner(bm))
    voyant = (AM_VOYANT[0], (r6(y_av - AM_VOYANT[2]), y_av), AM_VOYANT[1])
    pieces.append(ordonner(couvrir(pave(rel(voyant), o, index_mat=LED, biseau=0.0005, segments=1,
                                        cachees=lambda p: dans(p, caisson)), LED)))
    barre = rel(AM_BARRE)
    for px in AM_PIEDS[0]:
        pied = (px, AM_PIEDS[1], AM_PIEDS[2])
        pieces.append(ordonner(pave(rel(pied), o, index_mat=ECRAN, biseau=0.001, segments=1,
                                    cachees=lambda p: dans(p, caisson) or dans(p, barre))))
    pieces.append(ordonner(pave(barre, o, index_mat=ECRAN, biseau=0.001, segments=1)))
    print(f"deco_ampli : caisson x {caisson[0]}, y {caisson[1]}, z {caisson[2]} ; "
          f"grille, {len(xs)} boutons, voyant, poignée")
    return assembler("deco_ampli", pieces, o, ["ecran", "tapis", "led"], col, EMISSION)


# --- Contrôles ---------------------------------------------------------------------------------

def verifier_placement(objets):
    """Aucun sommet hors de la pièce (y > 3,60, x < 0, z < 0, x > 3,60) ; aucune rotation."""
    bpy.context.view_layer.update()
    for obj in objets:
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        mini = [min(p[i] for p in pts) for i in range(3)]
        maxi = [max(p[i] for p in pts) for i in range(3)]
        o = obj.matrix_world.translation
        rot = tuple(round(v, 6) for v in obj.matrix_world.to_euler())
        print(f"Placement : {obj.name:<20} x {mini[0]:.4f}..{maxi[0]:.4f}, y {mini[1]:.4f}.."
              f"{maxi[1]:.4f}, z {mini[2]:.4f}..{maxi[2]:.4f} ; origine ({o.x:.4f}, {o.y:.4f}, "
              f"{o.z:.4f})")
        dehors = any(lo < a - EPS or hi > b + EPS for (a, b), lo, hi in zip(PIECE, mini, maxi))
        if dehors:
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")
        if any(rot):
            raise RuntimeError(f"ERREUR : {obj.name} est tourné")


def compte_regle_32():
    """Primitives exportées, primitives des objets cliquables ou animés, matériaux du décor
    fixe, lus dans a01.glb à a12.glb (règle 32)."""
    total, anim, mats = 0, 0, set()
    lignes = []
    for chemin in TOUS_GLB:
        gl = lire_json(chemin)
        parents = {c: i for i, n in enumerate(gl["nodes"]) for c in n.get("children", [])}

        def marque(i):
            ex = gl["nodes"][i].get("extras", {})
            if "pf_section" in ex or "pf_anim" in ex:
                return True
            return i in parents and marque(parents[i])

        t, a, m = 0, 0, set()
        for i, n in enumerate(gl["nodes"]):
            if "mesh" not in n:
                continue
            prims = gl["meshes"][n["mesh"]]["primitives"]
            t += len(prims)
            if marque(i):
                a += len(prims)
            else:
                m |= {gl["materials"][p["material"]]["name"] for p in prims}
        total, anim, mats = total + t, anim + a, mats | m
        lignes.append(f"  {chemin.name} : {t} primitives, dont {a} cliquables ou animées ; "
                      f"décor fixe : {', '.join(sorted(m)) or '-'}")
    print("Règle 32 (lue dans a01.glb à a12.glb) :")
    print("\n".join(lignes))
    appels = anim + len(mats)
    print(f"  primitives exportées {total} (attendu {ATTENDU_32[0]}), cliquables ou animées "
          f"{anim} (attendu {ATTENDU_32[1]}), matériaux du décor fixe {len(mats)} (attendu "
          f"{ATTENDU_32[2]}) : {', '.join(sorted(mats))}")
    print(f"Appels de dessin après regroupement : {anim} + {len(mats)} = {appels} / {APPELS_MAX}")
    if appels >= APPELS_MAX:
        raise RuntimeError(f"ERREUR : {appels} appels de dessin (règle 32)")
    return total, anim, len(mats), appels


def main():
    blend = ASSETS / "blend" / "a12_decor.blend"
    ouvrir_blend(blend)

    decor = collection("DECOR")
    col = collection_propre("A12_DECOR", decor)

    ctx = np.concatenate([triangles_glb(g) for g in CONTEXTE])
    print(f"Contexte des feuilles : {len(ctx)} triangles lus dans a01.glb à a11.glb")
    tapis(col)
    _, n_ps, ch_ps = plante_sol(col, ctx)
    _, n_sa, ch_sa = plante_meuble(col, ctx)
    lampe(col)
    vase_beige(col)
    vase_orange(col)
    robot(col)
    _, n_pg, ch_pg = plante_grasse(col, ctx)
    ampli(col)

    objets = sorted(col.all_objects, key=lambda o: o.name)
    for obj in objets:
        extras(obj, pf_asset=ETAPE)
    for obj in objets:
        uv_bake(obj)
    verifier_placement(objets)

    n = verifier_budget(col, BUDGET, nom=ETAPE)
    print(f"Triangles visés : moins de {VISEE} : {'oui' if n < VISEE else 'NON'}")
    total_prim = 0
    for nom in PRIMITIVES_ATTENDUES:
        obj = col.all_objects[nom]
        p = primitives(obj)
        total_prim += p
        print(f"  {nom:<20} {triangles_objet(obj):>5} triangles, {p} primitive(s)")
        if p > PRIMITIVES_ATTENDUES[nom]:
            raise RuntimeError(f"ERREUR : {nom} a {p} primitives (> {PRIMITIVES_ATTENDUES[nom]})")
    print(f"Primitives (appels de dessin) A12 : {total_prim} / {PRIMITIVES_MAX}")
    if total_prim > PRIMITIVES_MAX:
        raise RuntimeError(f"ERREUR : {total_prim} primitives (> {PRIMITIVES_MAX})")
    print(f"Feuilles : grande plante {n_ps} (changées {len(ch_ps)}), sansevière {n_sa} "
          f"(changées {len(ch_sa)}), plante grasse {n_pg} (changées {len(ch_pg)})")

    if "--sans-contexte" not in sys.argv:
        contexte = importer_contexte(CONTEXTE)
        for obj in sorted(contexte.all_objects, key=lambda o: o.name):
            if obj.parent or obj.children:
                parent = obj.parent.name if obj.parent else "-"
                p = obj.matrix_world.translation
                print(f"  contexte {obj.name:<26} {obj.type:<5} parent {parent:<18} "
                      f"origine ({p.x:.4f}, {p.y:.4f}, {p.z:.4f})")
        apercu(ASSETS / "apercus" / "a12.png", [col, contexte])
        n_ctx = f" et {len(contexte.all_objects)} dans {contexte.name}"
    else:
        n_ctx = " (sans contexte)"

    print(f"Objets : {len(bpy.data.objects)} (dont {len(col.all_objects)} dans A12_DECOR{n_ctx})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a12.glb", [decor])
    compte_regle_32()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
