"""A02 : pilier en briques dans l'angle du fond, fenêtre à carreaux et son appui.

Posés dans la pièce d'A01 (repère : règle 17). L'aperçu montre aussi la pièce, importée
depuis export/a01.glb dans APERCU, jamais exportée (règle 4).
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Vector

from apercu import apercu
from export import exporter_glb
from materiaux import materiau
from outils import (aretes_vives, biseauter, collection, collection_propre, extras,
                    objet_maillage, ouvrir_blend, uv_a_plat, uv_bake, verifier_budget)

ETAPE = "A02"
BUDGET = 8000
CLES = ("brique", "brique_joint", "blanc_meuble", "fenetre")  # aucune clé d'A01
# Mesurée dans l'aperçu (rapport A02) : #FFF8CB, la plus proche de #FFF0D2 ; à 0,5 le vert sature.
EMISSION_VITRE = 0.4

# Mur droit d'A01 (règle 17 : face intérieure en y = 3,6) et son ouverture.
MUR_Y = (3.6, 3.7)
OUVERTURE_X, OUVERTURE_Z = (1.5, 2.9), (0.9, 2.2)

# Pilier : noyau couleur joint, briques en saillie sur les deux faces visibles, chapeau.
NOYAU_X, NOYAU_Y, NOYAU_Z = (0.0, 0.4), (3.2, 3.6), (0.0, 2.59)
SAILLIE = 0.008
HAUT_PILIER = 2.60
ASSISES = 34                    # assise de 2,59 / 34 = 0,0762 m
JOINT = 0.01                    # joints horizontaux et verticaux
LONG_BRIQUE = 0.19
PAS_BRIQUE = LONG_BRIQUE + JOINT
RETOUR_ANGLE = 0.045            # part de la brique d'angle sur la face y = 3,192 (assises paires)
TRONCON_MINI = 0.02             # garde-fou : pas d'éclat de brique plus court

# Fenêtre, dans l'ouverture d'A01.
CADRE_LARGEUR = 0.05
CADRE_Y = (3.615, 3.685)        # 0,07 m, centré dans l'épaisseur du mur
CROISILLON_LARGEUR = 0.03
CROISILLON_Y = (3.63, 3.67)     # 0,04 m, centré en y = 3,65
CARREAUX = 3                    # 3 x 3 carreaux égaux
VITRE_Y = 3.65
BISEAU_CADRE, SEGMENTS_CADRE = 0.003, 1
APPUI_X, APPUI_Y, APPUI_Z = (1.42, 2.98), (3.5, 3.6), (0.86, 0.9)
BISEAU_APPUI, SEGMENTS_APPUI = 0.005, 2

# Aperçu : la pièce d'A01, importée.
GLB_A01 = ASSETS / "export" / "a01.glb"
APERCU_A01 = "APERCU_A01"

EPS = 1e-4


def dans(p, xs, ys, zs):
    """Le point `p` est-il strictement dans la boîte ?"""
    return xs[0] < p.x < xs[1] and ys[0] < p.y < ys[1] and zs[0] < p.z < zs[1]


def dans_mur_droit(p):
    """Le point est-il dans la maçonnerie du mur droit (hors ouverture) ?"""
    return (MUR_Y[0] < p.y < MUR_Y[1]
            and not (OUVERTURE_X[0] < p.x < OUVERTURE_X[1]
                     and OUVERTURE_Z[0] < p.z < OUVERTURE_Z[1]))


def cellules(bm, grille, pleines, origine, index_mat=0):
    """Ajoute les faces d'un volume fait de cellules pleines de la grille (xs, ys, zs).

    Méthode de `volume` dans a01_piece.py : pas de face entre deux cellules pleines,
    donc pas de face interne ; normales vers l'extérieur.
    """
    sommets = {}

    def sommet(indices):
        if indices not in sommets:
            point = Vector(g[n] for g, n in zip(grille, indices))
            sommets[indices] = bm.verts.new(point - origine)
        return sommets[indices]

    for case in sorted(pleines):
        for axe in range(3):
            b, c = (axe + 1) % 3, (axe + 2) % 3
            for cote in (0, 1):
                voisine = list(case)
                voisine[axe] += 1 if cote else -1
                if tuple(voisine) in pleines:
                    continue
                coins = []
                for db, dc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    coin = list(case)
                    coin[axe] += cote
                    coin[b] += db
                    coin[c] += dc
                    coins.append(sommet(tuple(coin)))
                face = bm.faces.new(coins if cote else coins[::-1])
                face.material_index = index_mat


def faces_contre(bm, origine, solide):
    """Faces plaquées contre un volume voisin (mur, sol, noyau) : invisibles."""
    bm.normal_update()
    return [f for f in bm.faces
            if solide(f.calc_center_median() + origine + f.normal * EPS)]


def retirer(bm, faces):
    """Supprime les faces, et leurs arêtes et sommets devenus inutiles."""
    bmesh.ops.delete(bm, geom=list(faces), context="FACES")


def toutes(grille):
    """Toutes les cellules d'une grille."""
    xs, ys, zs = grille
    return {(i, j, k) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
            for k in range(len(zs) - 1)}


# --- Pilier ---------------------------------------------------------------------

# Les deux faces visibles sont dépliées en une bande : abscisse s de 0 (mur gauche,
# face y = 3,192) à S_ANGLE (angle saillant), puis jusqu'au mur droit (face x = 0,408).
X_ANGLE = NOYAU_X[1]                    # 0,4
S_ANGLE = NOYAU_X[1] + SAILLIE          # 0,408 : face y = 3,192, angle compris
LONG_BANDE = S_ANGLE + (NOYAU_Y[1] - NOYAU_Y[0])
Y_FACE_SUD = (NOYAU_Y[0] - SAILLIE, NOYAU_Y[0])
X_FACE_EST = (NOYAU_X[1], NOYAU_X[1] + SAILLIE)
CHAPEAU = ((NOYAU_X[0], X_FACE_EST[1]), (Y_FACE_SUD[0], NOYAU_Y[1]), (NOYAU_Z[1], HAUT_PILIER))


def troncons(assise):
    """Briques d'une assise sur la bande dépliée, coupées aux bords : [(s0, s1)].

    Une brique est à cheval sur l'angle à chaque assise ; d'une assise à l'autre, le
    motif est décalé d'une demi-brique, et l'angle change de face dominante.
    """
    depart = S_ANGLE - RETOUR_ANGLE - (PAS_BRIQUE / 2 if assise % 2 else 0.0)
    res = []
    for n in range(-6, 7):
        s0 = depart + n * PAS_BRIQUE
        a, b = round(max(s0, 0.0), 6), round(min(s0 + LONG_BRIQUE, LONG_BANDE), 6)
        if b <= a:
            continue
        if b - a < TRONCON_MINI:
            raise RuntimeError(f"ERREUR : éclat de brique de {b - a:.3f} m (assise {assise})")
        if X_ANGLE - EPS < a < S_ANGLE + EPS or X_ANGLE - EPS < b < S_ANGLE + EPS:
            raise RuntimeError(f"ERREUR : joint dans l'angle du pilier (assise {assise})")
        res.append((a, b))
    return res


def brique(bm, s0, s1, zs, origine):
    """Une brique de la bande ; à cheval sur l'angle, elle forme un L d'un seul tenant."""
    if s1 <= S_ANGLE:                   # face y = 3,192 seulement
        xs = [s0, X_ANGLE, s1] if s0 < X_ANGLE < s1 else [s0, s1]
        grille = (xs, Y_FACE_SUD, zs)
        pleines = toutes(grille)
    elif s0 >= S_ANGLE:                 # face x = 0,408 seulement
        ys = (NOYAU_Y[0] + s0 - S_ANGLE, NOYAU_Y[0] + s1 - S_ANGLE)
        grille = (X_FACE_EST, ys, zs)
        pleines = toutes(grille)
    else:                               # en L autour de l'angle
        xs = [s0, X_ANGLE, S_ANGLE]
        ys = (*Y_FACE_SUD, NOYAU_Y[0] + s1 - S_ANGLE)
        grille = (xs, ys, zs)
        pleines = {(0, 0, 0), (1, 0, 0), (1, 1, 0)}  # (0, 1) : c'est le noyau
    cellules(bm, grille, pleines, origine, index_mat=1)


def solide_pilier(p):
    """Murs, sol, noyau et chapeau : une face plaquée contre eux est retirée."""
    return (p.x < NOYAU_X[0] or p.y > NOYAU_Y[1] or p.z < NOYAU_Z[0]
            or dans(p, NOYAU_X, NOYAU_Y, NOYAU_Z) or dans(p, *CHAPEAU))


def pilier(col):
    """`mur_pilier` : noyau (joints), 34 assises de briques en saillie, chapeau."""
    origine = Vector(((CHAPEAU[0][0] + CHAPEAU[0][1]) / 2,
                      (CHAPEAU[1][0] + CHAPEAU[1][1]) / 2, NOYAU_Z[0]))
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")

    noyau = (NOYAU_X, NOYAU_Y, NOYAU_Z)
    cellules(bm, noyau, toutes(noyau), origine, index_mat=0)
    chapeau = ((CHAPEAU[0][0], X_ANGLE, CHAPEAU[0][1]),
               (CHAPEAU[1][0], NOYAU_Y[0], CHAPEAU[1][1]), CHAPEAU[2])
    cellules(bm, chapeau, toutes(chapeau), origine, index_mat=1)

    hauteur = (NOYAU_Z[1] - NOYAU_Z[0]) / ASSISES
    briques = 0
    for assise in range(ASSISES):
        z0 = NOYAU_Z[0] + assise * hauteur
        zs = (round(z0, 6), round(z0 + hauteur - JOINT, 6))
        for s0, s1 in troncons(assise):
            brique(bm, s0, s1, zs, origine)
            briques += 1

    retirer(bm, faces_contre(bm, origine, solide_pilier))
    uv_a_plat(bm)
    obj = objet_maillage("mur_pilier", bm, origine, "brique_joint", col)
    obj.data.materials.append(materiau("brique"))
    print(f"Pilier : {ASSISES} assises, {briques} briques "
          f"(assise {hauteur:.4f} m, brique {hauteur - JOINT:.4f} m)")
    return obj


# --- Fenêtre --------------------------------------------------------------------

def coupes(a, b):
    """Coupes du cadre et des croisillons sur un axe : [a, a + cadre, ..., b]."""
    vide = (b - a) - 2 * CADRE_LARGEUR
    carreau = (vide - (CARREAUX - 1) * CROISILLON_LARGEUR) / CARREAUX
    res = [a, a + CADRE_LARGEUR]
    for n in range(1, CARREAUX):
        debut = a + CADRE_LARGEUR + n * carreau + (n - 1) * CROISILLON_LARGEUR
        res += [debut, debut + CROISILLON_LARGEUR]
    res += [b - CADRE_LARGEUR, b]
    return [round(v, 6) for v in res]


def biseau_contre_mur(bm, origine, largeur, segments):
    """Biseau des arêtes vives, sauf contre le mur, puis retrait des faces contre lui."""
    contre = faces_contre(bm, origine, dans_mur_droit)
    biseauter(bm, largeur, segments, aretes_vives(bm, contre))
    retirer(bm, faces_contre(bm, origine, dans_mur_droit))
    uv_a_plat(bm)


def cadre(col):
    """`mur_fenetre_cadre` : cadre et croisillons d'un seul tenant (3 x 3 carreaux)."""
    xs, zs = coupes(*OUVERTURE_X), coupes(*OUVERTURE_Z)
    ys = (CADRE_Y[0], CROISILLON_Y[0], CROISILLON_Y[1], CADRE_Y[1])
    # 2 x CARREAUX + 1 cellules par axe : bord, carreau, croisillon, ..., carreau, bord.
    bord, croisillons = (0, 2 * CARREAUX), set(range(2, 2 * CARREAUX, 2))
    pleines = {(i, j, k) for i, j, k in toutes((xs, ys, zs))
               if i in bord or k in bord or (j == 1 and (i in croisillons or k in croisillons))}
    origine = Vector((sum(OUVERTURE_X) / 2, sum(CADRE_Y) / 2, OUVERTURE_Z[0]))
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    cellules(bm, (xs, ys, zs), pleines, origine)
    biseau_contre_mur(bm, origine, BISEAU_CADRE, SEGMENTS_CADRE)
    return objet_maillage("mur_fenetre_cadre", bm, origine, "blanc_meuble", col)


def vitre(col):
    """`mur_fenetre_vitre` : un seul plan émissif, qui ne projette pas d'ombre."""
    x0, x1 = OUVERTURE_X[0] + CADRE_LARGEUR, OUVERTURE_X[1] - CADRE_LARGEUR
    z0, z1 = OUVERTURE_Z[0] + CADRE_LARGEUR, OUVERTURE_Z[1] - CADRE_LARGEUR
    origine = Vector(((x0 + x1) / 2, VITRE_Y, z0))
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    coins = [bm.verts.new(Vector(c) - origine) for c in
             ((x0, VITRE_Y, z0), (x1, VITRE_Y, z0), (x1, VITRE_Y, z1), (x0, VITRE_Y, z1))]
    bm.faces.new(coins)                 # normale vers -Y : vers la pièce
    uv_a_plat(bm)
    obj = objet_maillage("mur_fenetre_vitre", bm, origine, "fenetre", col)
    # Le soleil traverse la vitre et dessine les carreaux au sol.
    obj.visible_shadow = False
    materiau("fenetre", emission=EMISSION_VITRE)
    return obj


def appui(col):
    """`mur_fenetre_appui` : tablette côté pièce, dessus au bas de l'ouverture."""
    grille = (APPUI_X, APPUI_Y, APPUI_Z)
    origine = Vector((sum(APPUI_X) / 2, sum(APPUI_Y) / 2, APPUI_Z[0]))
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    cellules(bm, grille, toutes(grille), origine)
    biseau_contre_mur(bm, origine, BISEAU_APPUI, SEGMENTS_APPUI)
    return objet_maillage("mur_fenetre_appui", bm, origine, "blanc_meuble", col)


# --- Aperçu avec la pièce d'A01 ---------------------------------------------------

def importer_a01():
    """Importe a01.glb dans APERCU_A01, après avoir vidé l'import précédent.

    Les maillages, matériaux et images de l'ancien import, devenus orphelins, sont
    supprimés : aucun `.001` au lancement suivant.
    """
    ancienne = bpy.data.collections.get(APERCU_A01)
    if ancienne:
        donnees = {o.data for o in ancienne.all_objects if o.data is not None}
        mats = {m for d in donnees for m in getattr(d, "materials", []) if m}
        images = {n.image for m in mats if m.node_tree for n in m.node_tree.nodes
                  if n.type == "TEX_IMAGE" and n.image}
        for obj in list(ancienne.all_objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(ancienne)
        for groupe in (donnees, mats, images):
            orphelins = [d for d in groupe if d.users == 0]
            if orphelins:
                bpy.data.batch_remove(orphelins)
        bpy.context.view_layer.update()

    col = collection(APERCU_A01, collection("APERCU"))
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(GLB_A01), import_scene_extras=False,
                              import_scene_as_collection=False)
    # L'importeur range les objets dans la collection de la scène : on les déplace.
    for obj in sorted(set(bpy.data.objects) - avant, key=lambda o: o.name):
        for autre in list(obj.users_collection):
            autre.objects.unlink(obj)
        col.objects.link(obj)

    communs = {m.name for o in col.all_objects if o.data for m in o.data.materials if m}
    communs &= {f"mat_{c}" for c in CLES}
    if communs:
        raise RuntimeError(f"ERREUR : matériaux partagés avec A01 : {sorted(communs)}")
    print(f"Pièce d'A01 importée pour l'aperçu : {len(col.all_objects)} objets")
    return col


def doublons():
    """Noms en `.001` dans les données qui peuvent en recevoir."""
    blocs = (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images,
             bpy.data.collections, bpy.data.node_groups, bpy.data.cameras, bpy.data.lights,
             bpy.data.worlds)
    return [d.name for bloc in blocs for d in bloc
            if d.name[-4:-3] == "." and d.name[-3:].isdigit()]


def main():
    blend = ASSETS / "blend" / "a02_pilier_fenetre.blend"
    ouvrir_blend(blend)

    piece = collection("PIECE")
    archi = collection_propre("A02_PILIER_FENETRE", piece)

    pilier(archi)
    cadre(archi)
    vitre(archi)
    appui(archi)

    for obj in archi.all_objects:
        extras(obj, pf_asset=ETAPE)
        uv_bake(obj)

    verifier_budget(archi, BUDGET)

    piece_a01 = importer_a01()
    apercu(ASSETS / "apercus" / "a02.png", [archi, piece_a01])

    print(f"Objets : {len(bpy.data.objects)} (dont {len(archi.all_objects)} dans "
          f"A02_PILIER_FENETRE et {len(piece_a01.all_objects)} dans {APERCU_A01})")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    print(f"Doublons .001 : {doublons() or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a02.glb", [piece])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
