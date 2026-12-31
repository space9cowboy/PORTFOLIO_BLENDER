"""A14 : éclairage précalculé de la pièce, de jour et de nuit (règle 35).

Importe a01.glb à a13.glb, a15.glb, a16.glb et a18.glb, place leur carte `uv_bake` dans
l'atlas commun (atlas.json, écrit par `npm run piece`), puis précalcule avec Cycles deux cartes
de lumière : lumière diffuse reçue, directe et indirecte, sans la couleur des matériaux. Écrit
dans export/bake/ : jour.webp, nuit.webp et eclairage.json. Deux autres passes éclairent ce que
les objets animés découvrent (règle 40) : tiroirs ouverts, tableau effacé et pochettes retirées ;
puis pochettes sorties, pour leurs propres faces. Les aiguilles de l'horloge, qui tournent, ont
aussi leur passe : elles ne laissent aucune ombre sur le cadran (règle 43). Rend
apercus/a14_jour.png et a14_nuit.png.
N'exporte aucun .glb. Commandes de lancement : voir assets-3d/README.md.

Après `--`, pour les essais : `--echantillons N` et `--modes jour,nuit`.
"""

import hashlib
import json
import sys
import time
from collections import Counter
from math import cos, pi, radians, sin, sqrt
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from apercu import (HAUTEUR, LARGEUR, _cadrer, _moteur_eevee, _objet_apercu,
                    importer_contexte)
from materiaux import AFFICHES, charger_image
from outils import ajouter_objet, collection, collection_propre, doublons, ouvrir_blend
from palette import PALETTE, couleur, hex_vers_lineaire

SOURCES = [ASSETS / "export" / f"a{n:02d}.glb" for n in (*range(1, 14), 15, 16, 18)]
BAKE = ASSETS / "export" / "bake"
TRAVAIL = "A14_PIECE"                           # sous-collection d'APERCU, jamais exportée

# --- Bake ---------------------------------------------------------------------------
ECHANTILLONS = 512
GRAINE = 14
REBONDS = 6
MARGE = 8                                       # pixels
QUALITE_WEBP = 90
ECRETES_MAX = 0.005                             # part de texels écrêtés
# Échantillons indirects plus forts que cela : ramenés à cette valeur (points brillants).
PLAFOND_INDIRECT = 4.0

# --- Lumières ------------------------------------------------------------------------
# `emission_bake` : force d'émission des matériaux pendant le calcul.
# `emission_site` : force affichée par le site et par les aperçus (couleur x force, ajoutée
# à couleur x carte). La même valeur est dans src/scene/eclairage.ts ; un test les compare.
NICHES = (0.859, 1.253, 1.647, 2.041)           # x (m) du milieu des niches du meuble (A10, A18b)
MODES = {
    "jour": {
        "monde": ("fond", 1.55),
        "fond_page": PALETTE["fond"],
        "soleils": {
            # Passe par la fenêtre et dessine les carreaux. `sens` : celui de ses rayons.
            "lum_soleil": {"couleur": "#FFD9A8", "force": 3.2, "sens": (0.08, -1.0, -0.70),
                           "angle": 0.6},
            # Ciel chaud, très doux, du même côté que le soleil des aperçus (règle 9) : sans
            # lui, le mur gauche reste gris et n'est pas plus clair que le mur droit.
            "lum_ciel_chaud": {"couleur": "#FFD9A8", "force": 1.75,
                               "sens": (-1.0, 0.45, -0.9), "angle": 70.0},
        },
        # Écran invisible au-dessus du mur droit : le soleil n'entre que par la fenêtre. Il
        # émet la lumière du monde, pour ne rien assombrir.
        "cache": ((-1.5, 4.5), 3.72, (2.605, 5.6)),
        "emission_bake": {"led": 0.1, "lisere": 0.1, "fenetre": 0.3, "ecran_allume": 0.2},
        "emission_site": {"led": 0.1, "lisere": 0.1, "fenetre": 0.3, "ecran_allume": 0.2,
                          "papier": 0.0, "neon": 0.0},
    },
    "nuit": {
        "monde": ("#22304F", 1.4),
        "fond_page": "#141A28",
        # Clair de lune : entre par la fenêtre et dessine les carreaux (demande de Loïc).
        "soleils": {
            "lum_lune": {"couleur": "#94B4FF", "force": 2.2, "sens": (0.08, -1.0, -0.70),
                         "angle": 1.5},
        },
        # Comme le jour : la lune n'entre que par la fenêtre.
        "cache": ((-1.5, 4.5), 3.72, (2.605, 5.6)),
        # Ampoules : dans le chapeau de la lampe champignon et dans la lanterne du bureau.
        "points": {
            "lum_lampe_meuble": {"position": (2.085, 3.40, 0.625), "couleur": "led",
                                 "watts": 3.6, "rayon": 0.02},
            "lum_lampe_bureau": {"position": (0.15, 3.0, 0.84), "couleur": "led",
                                 "watts": 1.9, "rayon": 0.03},
            # Lampions des deux murs (A15), dans le papier mais du côté de la pièce : au centre,
            # ils brûleraient le mur, à 19 cm.
            "lum_lampion_gauche": {"position": (0.25, 0.36, 2.28), "couleur": "#FFC878",
                                   "watts": 9.0, "rayon": 0.05},
            "lum_lampion_droit": {"position": (3.24, 3.35, 2.28), "couleur": "#FFC878",
                                  "watts": 9.0, "rayon": 0.05},
            # Halo de l'enseigne (A18b) : des ampoules au-dessus et au-dessous du caisson, un peu
            # écartées du mur. Collées à lui, elles n'y laisseraient qu'un point brûlé.
            **{f"lum_enseigne_{k}": {"position": (x, 3.47, z), "couleur": "neon",
                                     "watts": watts, "rayon": 0.05}
               for k, (x, z, watts) in enumerate(((0.98, 0.93, 0.60), (1.30, 0.93, 0.60),
                                                  (0.98, 0.585, 0.12), (1.30, 0.585, 0.12)), 1)},
            # Guirlande (A18b) : une ampoule par feston, entre le mur et les livres.
            **{f"lum_guirlande_{k}": {"position": (0.11, 1.73 + 0.228 * (k - 0.5), 1.66),
                                      "couleur": "led", "watts": 0.32, "rayon": 0.04}
               for k in range(1, 6)},
        },
        "surfaces": {
            # Lueur du ciel de lune, douce, derrière la vitre : éclaire toute la pièce.
            "lum_lune_ciel": {"position": (2.2, 3.95, 1.6), "taille": (1.4, 1.3),
                              "vers": (0.0, -1.0, 0.0), "couleur": "#94B4FF",
                              "watts": 26.0},
            # Juste devant la dalle (ses bords avancent jusqu'à x = 0,2543), vers le bureau.
            "lum_ecran": {"position": (0.262, 2.1, 1.075), "taille": (0.76, 0.32),
                          "vers": (1.0, 0.0, -0.55), "couleur": "ecran_allume", "watts": 3.6},
            # Vers la dalle : sans elle, les fenêtres en relief seraient noires sur un écran
            # allumé.
            "lum_ecran_fenetres": {"position": (0.40, 2.1, 1.075), "taille": (0.70, 0.25),
                                   "vers": (-1.0, 0.0, 0.0), "couleur": "ecran_allume",
                                   "watts": 0.42},
            # Face de l'enseigne : rougit la platine et le dessus du meuble.
            "lum_enseigne_face": {"position": (1.14, 3.47, 0.745), "taille": (0.46, 0.22),
                                  "vers": (0.0, -1.0, -0.6), "couleur": "neon", "watts": 0.8},
            # Sous chaque liseré du meuble : la niche, puis un reflet sur le parquet.
            **{f"lum_niche_{k}": {"position": (x, 3.215, 0.412), "taille": (0.34, 0.01),
                                  "vers": (0.0, 0.7, -1.0), "couleur": "neon", "watts": 0.55}
               for k, x in enumerate(NICHES, 1)},
        },
        "emission_bake": {"led": 2.5, "lisere": 0.0, "ecran_allume": 0.9, "neon": 1.0},
        "emission_site": {"led": 0.9, "lisere": 0.0, "fenetre": 0.0, "ecran_allume": 0.9,
                          "papier": 0.85, "neon": 1.0},
        # Les rayons d'ombre traversent la LED, les lampions et les néons : la lumière des ampoules
        # en sort, sans ombre en V des coiffes sur le mur.
        "transparents": ("led", "neon", *(f"{cle}@lampion" for cle in ("papier", "noyer", "ecran"))),
        # Part de la lumière de l'ampoule qui traverse le chapeau de la lampe champignon.
        "abat_jour": 0.015,
        # Le verre renvoie peu de lumière diffuse : la vitre reste sombre.
        "vitre_recue": 0.35,
    },
}
ABAT_JOUR = "deco_lampe"                        # son `accent` laisse passer la lumière
LAMPIONS = ("deco_lampion_gauche", "deco_lampion_droit")   # traversés par leur lumière
VITRE = "mur_fenetre_vitre"
CADRE = "mur_fenetre_cadre"
DERRIERE_VITRE = 3.648                          # y (m) : au-delà, la vitre cache le cadre
CONTACT = 0.0001                                # deux faces plus proches (m) sont confondues
COUVERTURE = 0.03                               # épaisseur (m) d'une pièce posée sur une autre
DEHORS = 3.55                                   # y (m) : au-delà, une face vers +y est dehors
JOINT = 0.002                                   # jeu (m) entre deux faces plaquées

# --- Passes découvertes (règle 40) -------------------------------------------------------
RAYONS = 128                                    # directions essayées depuis chaque texel
SORTIES = 2                                     # rayons libres qui suffisent à le dire visible
PORTEE = 1.0                                    # longueur (m) d'un rayon libre : plus qu'un tiroir
# Ce que touchent les pochettes du mur, qui n'ont pas de parent (celles du meuble : leur parent).
APPUIS_DU_MUR = ("mur_droit", "deco_tasseau_countryside", "deco_tasseau_oceanside")
SORTIE_DU_MUR = 0.25                            # (m) avance d'une pochette du mur, pochettes sorties
# Autour d'une pochette, la lumière « retirées » jusqu'à PRES (m), puis un fondu jusqu'à LOIN :
# ni bord net, ni ombre peinte quand la pochette s'en va.
PRES, LOIN = 0.03, 0.12


def lineaire(c):
    """Clé de palette ou hexadécimal → triplet linéaire."""
    return hex_vers_lineaire(c) if c.startswith("#") else couleur(c)


# --- Atlas ---------------------------------------------------------------------------

def ilots_carte(maillage, uv):
    """Numéro d'îlot de chaque coin de face : les faces qui ont un point de carte commun."""
    _, points = np.unique(uv, axis=0, return_inverse=True)
    points = points.reshape(-1)
    parent = list(range(int(points.max()) + 1))

    def chef(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for face in maillage.polygons:
        debut = face.loop_start
        a = chef(points[debut])
        for k in range(debut + 1, debut + face.loop_total):
            parent[chef(points[k])] = a
    chefs = np.array([chef(i) for i in range(len(parent))])
    return chefs[points]


def appliquer_atlas(obj, donnees):
    """Place la carte `uv_bake` de l'objet dans l'atlas, îlot par îlot.

    L'import nomme la carte autrement : c'est la deuxième (index 1). Le .glb compte v vers
    le bas, Blender vers le haut. Chaque îlot est reconnu par son ancre.
    """
    me = obj.data
    carte = me.uv_layers[1]
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    carte.uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 2)
    chefs = ilots_carte(me, uv)
    if len(np.unique(chefs)) != len(donnees["ilots"]):
        raise RuntimeError(f"ERREUR : {obj.name} : {len(np.unique(chefs))} îlots dans Blender, "
                           f"{len(donnees['ilots'])} dans atlas.json (relancer npm run piece)")
    arbre = KDTree(len(uv))
    for i, (u, v) in enumerate(uv):
        arbre.insert((u, 1.0 - v, 0.0), i)
    arbre.balance()
    u = uv[:, 0].astype(np.float64)
    v = 1.0 - uv[:, 1].astype(np.float64)
    faits = np.zeros(len(uv), dtype=bool)
    e = donnees["echelle"]
    for ancre_u, ancre_v, du, dv, *_ in donnees["ilots"]:
        _, i, ecart = arbre.find((ancre_u, ancre_v, 0.0))
        ilot = chefs == chefs[i]
        if ecart > 1e-6 or faits[ilot].any():
            raise RuntimeError(f"ERREUR : {obj.name} : ancre ({ancre_u}, {ancre_v}) perdue")
        faits |= ilot
        uv[ilot, 0] = u[ilot] * e + du
        uv[ilot, 1] = 1.0 - (v[ilot] * e + dv)
    carte.uv.foreach_set("vector", uv.reshape(-1))


# --- Matériaux de travail --------------------------------------------------------------

def cle_de(materiau):
    """Clé de palette du matériau, suivie de « @abat_jour » ou « @lampion » au besoin."""
    return materiau.name.removeprefix("mat_").removeprefix("bake_").removeprefix("vue_")


def arbre_neuf(nom):
    """Matériau `nom` vidé de ses nœuds : (matériau, créer un nœud, relier, sortie)."""
    mat = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
    arbre = mat.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    return mat, arbre.nodes.new, arbre.links.new, sortie


def materiau_bake(cle, emission, image, transparent=False, translucide=0.0):
    """Diffus pur de la couleur de palette, plus son émission. Ni reflet, ni métal : la carte
    ne garde que la lumière diffuse reçue. `image` : cible du bake (nœud actif, non relié)."""
    mat, noeud, relier, sortie = arbre_neuf(f"bake_{cle}")
    rvba = (*couleur(cle.partition("@")[0]), 1.0)
    diffus = noeud("ShaderNodeBsdfDiffuse")
    diffus.inputs["Color"].default_value = rvba
    lueur = noeud("ShaderNodeEmission")
    lueur.inputs["Color"].default_value = rvba
    lueur.inputs["Strength"].default_value = emission
    somme = noeud("ShaderNodeAddShader")
    relier(diffus.outputs[0], somme.inputs[0])
    relier(lueur.outputs[0], somme.inputs[1])
    fin = somme
    if translucide:
        travers = noeud("ShaderNodeBsdfTranslucent")
        travers.inputs["Color"].default_value = rvba
        fin = noeud("ShaderNodeMixShader")
        fin.inputs[0].default_value = translucide
        relier(somme.outputs[0], fin.inputs[1])
        relier(travers.outputs[0], fin.inputs[2])
    if transparent:
        rayon = noeud("ShaderNodeLightPath")
        vide = noeud("ShaderNodeBsdfTransparent")
        fin = noeud("ShaderNodeMixShader")
        relier(rayon.outputs["Is Shadow Ray"], fin.inputs[0])
        relier(somme.outputs[0], fin.inputs[1])
        relier(vide.outputs[0], fin.inputs[2])
    relier(fin.outputs[0], sortie.inputs["Surface"])
    cible = noeud("ShaderNodeTexImage")
    cible.image = image
    mat.node_tree.nodes.active = cible
    return mat


def materiau_vue(cle, emission, image, facteur):
    """Ce que le site affiche : couleur x carte x facteur, plus l'émission."""
    mat, noeud, relier, sortie = arbre_neuf(f"vue_{cle}")
    rvba = (*couleur(cle.partition("@")[0]), 1.0)
    carte = noeud("ShaderNodeTexImage")
    carte.image = image
    carte.interpolation = "Linear"
    recue = noeud("ShaderNodeEmission")
    recue.inputs["Strength"].default_value = facteur
    produit = noeud("ShaderNodeVectorMath")
    produit.operation = "MULTIPLY"
    produit.inputs[1].default_value = rvba[:3]
    if cle == "affiches":                           # les affiches, lues avec la carte de rendu
        visuel, place = noeud("ShaderNodeTexImage"), noeud("ShaderNodeUVMap")
        visuel.image = charger_image(AFFICHES)
        place.uv_map = "a14_0"
        relier(place.outputs["UV"], visuel.inputs["Vector"])
        relier(visuel.outputs["Color"], produit.inputs[1])
    relier(carte.outputs["Color"], produit.inputs[0])
    relier(produit.outputs[0], recue.inputs["Color"])
    lueur = noeud("ShaderNodeEmission")
    lueur.inputs["Color"].default_value = rvba
    lueur.inputs["Strength"].default_value = emission
    somme = noeud("ShaderNodeAddShader")
    relier(recue.outputs[0], somme.inputs[0])
    relier(lueur.outputs[0], somme.inputs[1])
    relier(somme.outputs[0], sortie.inputs["Surface"])
    return mat


def poser(objets, fabrique):
    """Remplace chaque matériau des objets par `fabrique(clé)`, emplacement par emplacement."""
    for obj in objets:
        for emplacement in obj.material_slots:
            emplacement.material = fabrique(cle_de(emplacement.material))


# --- Pièce de travail ------------------------------------------------------------------

def decor_fixe(obj):
    """Ni l'objet ni aucun de ses parents n'est cliquable, animé ou un bug (règle 32)."""
    while obj:
        if any(cle in obj for cle in ("pf_section", "pf_anim", "pf_bug")):
            return False
        obj = obj.parent
    return True


def joindre(groupe, nom):
    """Joint les objets en un seul maillage, nommé `nom`."""
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj in groupe)
    bpy.context.view_layer.objects.active = groupe[0]
    if len(groupe) > 1:
        bpy.ops.object.join()
    joint = bpy.context.view_layer.objects.active
    joint.name = nom
    return joint


def preparer_piece(atlas):
    """Importe la pièce, la met en atlas et la joint en trois maillages : tout, la vitre
    (qui ne projette pas d'ombre, comme dans A02) et les aiguilles de l'horloge."""
    col = importer_contexte(SOURCES, TRAVAIL)
    maillages = sorted((o for o in col.all_objects if o.type == "MESH"), key=lambda o: o.name)
    if {o.name for o in maillages} != set(atlas["noeuds"]):
        raise RuntimeError("ERREUR : atlas.json ne décrit pas les mêmes maillages que les .glb "
                           "(relancer npm run piece)")
    fixes = {o.name for o in maillages if decor_fixe(o)}
    for obj in maillages:
        appliquer_atlas(obj, atlas["noeuds"][obj.name])
        obj.data.uv_layers.active_index = 1
        obj.data.uv_layers[1].active_render = True
        for n in range(len(obj.data.uv_layers)):     # mêmes noms partout, pour la jonction
            obj.data.uv_layers[n].name = f"a14_{n}"
    print(f"Atlas appliqué à {len(maillages)} maillages")
    for emplacement in bpy.data.objects[ABAT_JOUR].material_slots:
        if cle_de(emplacement.material) == "accent":
            nom = "mat_accent@abat_jour"
            emplacement.material = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)

    for nom_lampion in LAMPIONS:
        for emplacement in bpy.data.objects[nom_lampion].material_slots:
            nom = f"mat_{cle_de(emplacement.material)}@lampion"
            emplacement.material = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)

    decouverte = preparer_decouverte(maillages)
    decouverte["aiguilles"] = sorted(o.name for o in maillages if o.get("pf_anim") == "aiguille")
    aiguilles = [o for o in maillages if o.get("pf_anim") == "aiguille"]
    vitres = [o for o in maillages
              if all(cle_de(s.material) == "fenetre" for s in o.material_slots)]
    finaux = []
    for nom, groupe in (("a14_piece", [o for o in maillages
                                       if o not in vitres and o not in aiguilles]),
                        ("a14_vitre", vitres), ("a14_aiguilles", aiguilles)):
        joint = joindre(groupe, nom)
        carte = joint.data.uv_layers["a14_1"]
        joint.data.uv_layers.active = carte
        carte.active_render = True
        finaux.append(joint)
    finaux[1].visible_shadow = False
    # Les aiguilles tournent : elles ne portent d'ombre sur rien, pas même l'une sur l'autre.
    finaux[2].visible_shadow = finaux[2].visible_diffuse = False
    return finaux, fixes, decouverte


def preparer_decouverte(maillages):
    """Copie de la pièce pour les passes découvertes (règle 40) : tiroirs ouverts de leur
    course, sans les écritures qui s'effacent, et pochettes sorties de leur place.

    Renvoie un dictionnaire : `cibles`, ce que la passe « retirées » éclaire (tiroirs, leur
    meuble, tableaux, appuis des pochettes), joint ; `pochettes`, jointes, éclairées par la
    passe « sorties » ; `reste`, le reste de la pièce ; les noms `a_tiroirs`, `tableaux`,
    `appuis` et `mobiles` ; et `boites`, la place de chaque pochette au repos."""
    tiroirs = [o for o in maillages if o.get("pf_anim") == "tiroir"]
    ecritures = [o for o in maillages if o.get("pf_anim") == "ecriture"]
    a_tiroirs = {o.name for o in tiroirs} | {o.parent.name for o in tiroirs}
    tableaux = {o.parent.name for o in ecritures}
    pochettes = [o for o in maillages if o.get("pf_anim") == "pochette"]
    appuis = {o.parent.name for o in pochettes if o.parent} | set(APPUIS_DU_MUR)
    if appuis - {o.name for o in maillages}:
        raise RuntimeError("ERREUR : un appui de APPUIS_DU_MUR n'est pas dans la pièce")
    boites = []
    for obj in pochettes:
        points = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
        boites.append((points.min(axis=0), points.max(axis=0)))
    col = collection_propre("A14_DECOUVERTE", collection("APERCU"))
    cibles, sorties, reste = [], [], []
    for obj in maillages:
        if (obj in ecritures or obj.get("pf_anim") == "aiguille"
                or all(cle_de(m.material) == "fenetre" for m in obj.material_slots)):
            continue
        copie = obj.copy()
        copie.data = obj.data.copy()
        copie.parent = None
        copie.matrix_world = obj.matrix_world.copy()
        if obj in tiroirs:
            copie.matrix_world @= Matrix.Translation((obj["pf_course"], 0.0, 0.0))
        elif obj in pochettes:                       # règle 42 : axes d'une pochette
            sortie = (-obj["pf_course"], 0.0, 0.0) if "pf_course" in obj else \
                (0.0, -SORTIE_DU_MUR, 0.0)
            copie.matrix_world @= Matrix.Translation(sortie)
        copie.name = copie.data.name = f"a14_ouvert_{obj.name}"
        copie.hide_render = True
        col.objects.link(copie)
        (sorties if obj in pochettes else
         cibles if obj.name in a_tiroirs | tableaux | appuis else reste).append(copie)
    bpy.context.view_layer.update()
    # Joints : calculés l'un après l'autre, la marge de l'un couvrirait les cases de l'autre.
    print(f"Passe « retirées » : {', '.join(sorted(a_tiroirs | tableaux | appuis))}")
    print(f"Passe « sorties » : {', '.join(sorted(o.name for o in pochettes))}")
    return {"cibles": [joindre(cibles, "a14_ouvert")],
            "pochettes": [joindre(sorties, "a14_sorties")], "reste": reste,
            "a_tiroirs": a_tiroirs, "tableaux": tableaux, "appuis": appuis,
            "mobiles": {o.name for o in pochettes}, "boites": boites}


# --- Lumières ---------------------------------------------------------------------------

def monde(nom, teinte, force):
    m = bpy.data.worlds.get(nom) or bpy.data.worlds.new(nom)
    ciel = next(n for n in m.node_tree.nodes if n.type == "BACKGROUND")
    ciel.inputs["Color"].default_value = (*lineaire(teinte), 1.0)
    ciel.inputs["Strength"].default_value = force
    bpy.context.scene.world = m


def eclairer(mode):
    """Refait la collection LUMIERES pour ce mode ; jamais exportée (règle 4)."""
    r = MODES[mode]
    col = collection_propre("A14_ECLAIRAGE", collection("LUMIERES"))
    monde("monde_a14", *r["monde"])

    def lampe(nom, genre, teinte, energie, position):
        lumiere = bpy.data.lights.new(nom, genre)
        lumiere.color = lineaire(teinte)
        lumiere.energy = energie
        return ajouter_objet(nom, lumiere, position, col)

    for nom, d in r.get("soleils", {}).items():
        obj = lampe(nom, "SUN", d["couleur"], d["force"], (2.2, 6.0, 4.0))
        obj.data.angle = radians(d["angle"])
        obj.rotation_euler = Vector(d["sens"]).to_track_quat("-Z", "Y").to_euler()
    for nom, d in r.get("points", {}).items():
        obj = lampe(nom, "POINT", d["couleur"], d["watts"], d["position"])
        obj.data.shadow_soft_size = d["rayon"]
    for nom, d in r.get("surfaces", {}).items():
        obj = lampe(nom, "AREA", d["couleur"], d["watts"], d["position"])
        obj.data.shape = "RECTANGLE"
        obj.data.size, obj.data.size_y = d["taille"]
        obj.rotation_euler = Vector(d["vers"]).to_track_quat("-Z", "Y").to_euler()
    if "cache" in r:
        (x0, x1), y, (z0, z1) = r["cache"]
        me = bpy.data.meshes.new("lum_cache")
        me.from_pydata([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [], [(0, 1, 2, 3)])
        mat, noeud, relier, sortie = arbre_neuf("bake_cache")
        ciel = noeud("ShaderNodeEmission")
        ciel.inputs["Color"].default_value = (*lineaire(r["monde"][0]), 1.0)
        ciel.inputs["Strength"].default_value = r["monde"][1]
        relier(ciel.outputs[0], sortie.inputs["Surface"])
        me.materials.append(mat)
        ajouter_objet("lum_cache", me, (0, 0, 0), col)


# --- Texels trop fins --------------------------------------------------------------------

def preparer_texels(objets, atlas):
    """Texels que le bake ne remplit pas : ceux des îlots plus fins qu'un pixel (biseaux de
    3 mm), dont aucun centre de pixel ne tombe dans un triangle.

    Renvoie (lignes, colonnes, u, v) : pour chacun, le point de la carte où lire sa lumière,
    celui du triangle calculé le plus proche dans la pièce.
    """
    n = atlas["taille"]
    # Numéro d'îlot de chaque texel, deux pixels autour de sa case compris.
    ilot = np.full((n, n), -1, dtype=np.int32)
    k = 0
    for noeud in atlas["noeuds"].values():
        for *_, x, y, w, h in noeud["ilots"]:
            haut = n - y                            # les lignes de Blender montent
            ilot[max(0, haut - h - 2):haut + 2, max(0, x - 2):x + w + 2] = k
            k += 1

    couvert = np.zeros((n, n), dtype=bool)
    triangles, positions = [], []
    for obj in objets:
        me = obj.data
        me.calc_loop_triangles()
        uv = np.empty(len(me.loops) * 2, dtype=np.float32)
        me.uv_layers["a14_1"].uv.foreach_get("vector", uv)
        uv = uv.reshape(-1, 2).astype(np.float64)
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        m = np.array(obj.matrix_world)
        co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        for t in me.loop_triangles:
            triangles.append(uv[list(t.loops)] * n)
            positions.append(co[list(t.vertices)])

    def grille(t, bord):
        x0, y0 = np.maximum(np.floor(t.min(axis=0) - bord), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(t.max(axis=0) + bord), n).astype(int)
        return x0, y0, np.mgrid[y0:y1, x0:x1]

    def poids(t, px, py):
        (ax, ay), (bx, by), (cx, cy) = t
        d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(d) < 1e-12:
            return None
        b = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) / d
        c = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / d
        return 1 - b - c, b, c

    calcules = []
    for i, t in enumerate(triangles):
        _, _, (gy, gx) = grille(t, 0)
        p = poids(t, gx + 0.5, gy + 0.5)
        if p is None:
            continue
        dedans = (p[0] >= 0) & (p[1] >= 0) & (p[2] >= 0)
        if dedans.any():
            couvert[gy[dedans], gx[dedans]] = True
            calcules.append(i)

    # Un texel voisin d'un texel calculé du même îlot est rempli par la marge du bake.
    sur = couvert.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            voisin = np.roll(couvert, (dy, dx), (0, 1)) & (np.roll(ilot, (dy, dx), (0, 1)) == ilot)
            sur |= voisin

    sommets = [tuple(p) for i in calcules for p in positions[i]]
    arbre = BVHTree.FromPolygons(sommets, [(3 * j, 3 * j + 1, 3 * j + 2)
                                           for j in range(len(calcules))])
    trouves = {}
    for t, pos in zip(triangles, positions):
        _, _, (gy, gx) = grille(t, 1)
        manque = ~sur[gy, gx]
        if not manque.any():
            continue
        for y, x in zip(gy[manque], gx[manque]):
            q = np.array((x + 0.5, y + 0.5))
            # Point du triangle le plus proche du centre du texel (sur ses trois côtés).
            mieux = None
            for a, b in ((0, 1), (1, 2), (2, 0)):
                cote = t[b] - t[a]
                s = float(np.clip((q - t[a]) @ cote / max(cote @ cote, 1e-12), 0, 1))
                d = float(np.abs(t[a] + s * cote - q).max())
                if mieux is None or d < mieux[0]:
                    mieux = (d, pos[a] + s * (pos[b] - pos[a]))
            if mieux[0] <= 1.0 and (y, x) not in trouves or \
                    (y, x) in trouves and mieux[0] < trouves[y, x][0]:
                trouves[y, x] = mieux
    lignes, colonnes, us, vs = [], [], [], []
    for (y, x), (_, p) in sorted(trouves.items()):
        point, _, j, _ = arbre.find_nearest(Vector(p))
        pos, t = positions[calcules[j]], triangles[calcules[j]]
        e1, e2, r = pos[1] - pos[0], pos[2] - pos[0], np.array(point) - pos[0]
        g = np.array(((e1 @ e1, e1 @ e2), (e1 @ e2, e2 @ e2)))
        b, c = np.linalg.solve(g, np.array((r @ e1, r @ e2)))
        q = t[0] + b * (t[1] - t[0]) + c * (t[2] - t[0])
        lignes.append(y)
        colonnes.append(x)
        us.append(q[0])
        vs.append(q[1])
    print(f"Texels : {couvert.sum()} calculés ({couvert.mean():.1%} de la carte), "
          f"{len(lignes)} trop fins, repris du triangle calculé le plus proche ; "
          f"{len(triangles) - len(calcules)} triangles sans centre de pixel sur {len(triangles)}")
    return (np.array(lignes, int), np.array(colonnes, int), np.array(us), np.array(vs)), couvert


def texels_de(nom, atlas):
    """Masque des cases d'un maillage dans la carte, deux pixels autour compris."""
    n = atlas["taille"]
    masque = np.zeros((n, n), dtype=bool)
    for *_, x, y, w, h in atlas["noeuds"][nom]["ilots"]:
        masque[max(0, n - y - h - 2):n - y + 2, max(0, x - 2):x + w + 2] = True
    return masque


def texels_caches(objets, atlas, fixes):
    """Masque des îlots du décor fixe entièrement cachés par du décor fixe : plaqués contre
    une autre pièce, ou dans un volume (dessus des murs sous le liseré, par exemple). Jamais
    visibles, ils piègent la lumière de la LED : leurs valeurs énormes imposeraient un
    facteur d'échelle trop grand à toute la carte. Un point est caché si une face opposée
    est confondue avec la sienne, ou si la première face devant lui se présente de dos.
    Les faces tournées vers l'extérieur, derrière la fenêtre, comptent aussi : la lune les
    éclaire fort et aucune vue ne les montre.
    `fixes` : noms des maillages qui ne bougent jamais."""
    n = atlas["taille"]
    cases = [c[-4:] for v in atlas["noeuds"].values() for c in v["ilots"]]
    noms = [nom for nom, v in atlas["noeuds"].items() for _ in v["ilots"]]
    numero = np.full((n, n), -1, dtype=np.int32)
    for k, (x, y, w, h) in enumerate(cases):
        numero[y:y + h, x:x + w] = k
    sommets, faces, centres = [], [], []
    for obj in objets:
        me = obj.data
        m = obj.matrix_world
        uv = me.uv_layers["a14_1"].uv
        for t in me.loop_triangles:
            u, v = sum((uv[i].vector for i in t.loops), Vector((0.0, 0.0))) / 3
            x, y = min(n - 1, int(u * n)), min(n - 1, int((1.0 - v) * n))
            if noms[numero[y, x]] not in fixes:
                continue
            debut = len(sommets)
            sommets += [m @ me.vertices[i].co for i in t.vertices]
            faces.append((debut, debut + 1, debut + 2))
            centres.append((x, y))
    arbre = BVHTree.FromPolygons(sommets, faces)
    libres = np.array([nom not in fixes for nom in noms])
    for f, (x, y) in zip(faces, centres):
        k = numero[y, x]
        if libres[k]:
            continue
        a, b, c = (sommets[i] for i in f)
        normale = (b - a).cross(c - a)
        if normale.length < 1e-14:
            continue
        normale.normalize()
        centre = (a + b + c) / 3
        if normale.y > 0.3 and centre.y > DEHORS:   # dos du mur droit et de la fenêtre
            continue
        for point in (centre, *(p + (centre - p) * 0.05 for p in (a, b, c))):
            confondue = any(autre.dot(normale) < -0.999 for _, autre, _, _ in
                            arbre.find_nearest_range(point, CONTACT))
            dos = arbre.ray_cast(point + normale * 1e-5, normale)[1]
            if not confondue and (dos is None or dos.dot(normale) <= 0):
                libres[k] = True
                break
    masque = np.zeros((n, n), dtype=bool)
    for (x, y, w, h), libre in zip(cases, libres):
        if not libre:
            masque[max(0, n - y - h - 2):n - y + 2, max(0, x - 2):x + w + 2] = True
    par_nom = Counter(nom for nom, libre in zip(noms, libres) if not libre)
    print(f"Îlots cachés, mis à zéro : {(~libres).sum()} sur {len(cases)} "
          f"({masque.mean():.1%} de la carte) : "
          + ", ".join(f"{nom} {k}" for nom, k in par_nom.most_common()))
    return masque


def preparer_couverts(objets, atlas, fixes):
    """Texels du décor fixe cachés de près par du décor fixe : couverts (la dalle sous le
    parquet, le parquet sous le tapis) ou plaqués (les flancs de deux lames voisines).
    Calculés, ils sont noirs, et la carte graphique les montre en points sombres par les
    fentes d'un millième de pixel entre deux triangles. Un texel couvert reprend la lumière
    de la pièce posée dessus ; un texel plaqué, celle du triangle visible le plus proche.
    Le cadre de la fenêtre, derrière la vitre, reprend de même la lumière de devant.

    Renvoie (lignes, colonnes, u, v), comme `preparer_texels`."""
    n = atlas["taille"]
    numero = np.full((n, n), -1, dtype=np.int32)
    noms = []
    for nom, noeud in atlas["noeuds"].items():
        for *_, x, y, w, h in noeud["ilots"]:
            numero[max(0, n - y - h - 2):n - y + 2, max(0, x - 2):x + w + 2] = len(noms)
            noms.append(nom)
    sommets, cartes = [], []
    for obj in objets:
        me = obj.data
        m = obj.matrix_world
        uv = me.uv_layers["a14_1"].uv
        for t in me.loop_triangles:
            T = np.array([uv[i].vector for i in t.loops], dtype=np.float64) * n
            x, y = np.clip(T.mean(axis=0).astype(int), 0, n - 1)
            if noms[numero[y, x]] in fixes:
                sommets.append([m @ me.vertices[i].co for i in t.vertices])
                cartes.append(T)
    arbre = BVHTree.FromPolygons([p for t in sommets for p in t],
                                 [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(sommets))])

    def plaque(p, normale):
        """Vrai si une face opposée est confondue avec celle-ci, ou à moins de JOINT."""
        _, autre, _, _ = arbre.ray_cast(p - normale * CONTACT, normale, JOINT + CONTACT)
        if autre is not None and autre.dot(normale) < -0.9:
            return True
        return any(autre.dot(normale) < -0.999
                   for _, autre, _, _ in arbre.find_nearest_range(p, CONTACT))

    def couvert(p, normale):
        """Point et triangle de la pièce posée dessus, vue par-dessous ; None sinon."""
        point, dos, j, _ = arbre.ray_cast(p + normale * 1e-5, normale, COUVERTURE)
        return None if point is None or dos.dot(normale) < 0.5 else (point, j)

    def centres(T):
        """Texels dont le centre est dans le triangle T de la carte, et leurs poids."""
        (ax, ay), (bx, by), (cx, cy) = T
        d = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        x0, y0 = np.maximum(np.floor(T.min(axis=0)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(T.max(axis=0)), n).astype(int)
        gy, gx = np.mgrid[y0:y1, x0:x1]
        if abs(d) < 1e-12:
            return ()
        px, py = gx + 0.5, gy + 0.5
        b = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) / d
        c = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / d
        dedans = (b >= 0) & (c >= 0) & (b + c <= 1)
        return list(zip(gy[dedans], gx[dedans], b[dedans], c[dedans]))

    # Surfaces visibles où lire la lumière : jamais un triangle sans texel calculé.
    visibles = []
    for i, pos in enumerate(sommets):
        normale = (pos[1] - pos[0]).cross(pos[2] - pos[0])
        if normale.length < 1e-14 or not centres(cartes[i]):
            continue
        normale.normalize()
        centre = (pos[0] + pos[1] + pos[2]) / 3
        if not plaque(centre, normale) and couvert(centre, normale) is None:
            visibles.append(i)
    arbre_visible = BVHTree.FromPolygons(
        [p for i in visibles for p in sommets[i]],
        [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(visibles))])
    fait = np.zeros((n, n), dtype=bool)
    u, v = np.zeros((n, n)), np.zeros((n, n))
    for pos, T in zip(sommets, cartes):
        normale = (pos[1] - pos[0]).cross(pos[2] - pos[0])
        if normale.length < 1e-14:
            continue
        normale.normalize()
        for y, x, kb, kc in centres(T):
            p = pos[0] + (pos[1] - pos[0]) * kb + (pos[2] - pos[0]) * kc
            if noms[numero[y, x]] == CADRE and p.y > DERRIERE_VITRE:
                point, _, k, _ = arbre_visible.find_nearest(Vector((p.x, DERRIERE_VITRE, p.z)))
                j = visibles[k]
            elif (dessus := couvert(p, normale)) is not None:
                point, j = dessus
            elif plaque(p, normale):
                point, _, k, _ = arbre_visible.find_nearest(p)
                j = visibles[k]
            else:
                continue
            q, S = sommets[j], cartes[j]
            e1, e2, r = q[1] - q[0], q[2] - q[0], point - q[0]
            g11, g12, g22 = e1.dot(e1), e1.dot(e2), e2.dot(e2)
            det = g11 * g22 - g12 * g12
            if det <= 0:
                continue
            r1, r2 = r.dot(e1), r.dot(e2)
            lb, lc = (g22 * r1 - g12 * r2) / det, (g11 * r2 - g12 * r1) / det
            fait[y, x] = True
            u[y, x], v[y, x] = S[0] + lb * (S[1] - S[0]) + lc * (S[2] - S[0])
    nombre = int(fait.sum())
    # Deux pixels de plus autour, dans le même îlot : la carte est lue entre les texels.
    for _ in range(2):
        avant = fait.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            voisin = np.roll(avant, (dy, dx), (0, 1)) & ~fait
            voisin &= np.roll(numero, (dy, dx), (0, 1)) == numero
            for source in (u, v):
                source[voisin] = np.roll(source, (dy, dx), (0, 1))[voisin]
            fait |= voisin
    lignes, colonnes = np.nonzero(fait)
    print(f"Texels couverts ou plaqués : {nombre}, éclairés comme la surface visible voisine ; "
          f"{len(lignes)} avec leur bord")
    return lignes, colonnes, u[fait], v[fait]


def texels_decouverts(piece, atlas, a_tiroirs, tableaux):
    """Masque des texels que la passe découverte remplace : ceux des tableaux, et ceux des
    meubles à tiroirs et de leurs tiroirs qu'on ne voit pas tiroirs fermés. Un texel est
    caché si moins de SORTIES rayons sur RAYONS, répartis devant lui, vont à PORTEE sans rien
    toucher. Le bord de chaque îlot suit son texel calculé le plus proche."""
    n = atlas["taille"]
    numero = np.full((n, n), -1, dtype=np.int32)
    vises = []
    for nom, noeud in atlas["noeuds"].items():
        for *_, x, y, w, h in noeud["ilots"]:
            if nom in a_tiroirs:
                numero[max(0, n - y - h - 2):n - y + 2, max(0, x - 2):x + w + 2] = len(vises)
                vises.append(nom)
    me, m = piece.data, piece.matrix_world
    points = [m @ v.co for v in me.vertices]
    me.calc_loop_triangles()
    arbre = BVHTree.FromPolygons(points, [tuple(t.vertices) for t in me.loop_triangles])
    # Directions fixes, réparties sur la demi-sphère (spirale de Fibonacci).
    directions = []
    for k in range(RAYONS):
        z = (k + 0.5) / RAYONS
        a = k * pi * (3 - sqrt(5))
        directions.append((sqrt(1 - z * z) * cos(a), sqrt(1 - z * z) * sin(a), z))
    uv = me.uv_layers["a14_1"].uv
    connu = np.zeros((n, n), dtype=bool)
    cache = np.zeros((n, n), dtype=bool)
    for t in me.loop_triangles:
        T = np.array([uv[i].vector for i in t.loops], dtype=np.float64) * n
        cx, cy = np.clip(T.mean(axis=0).astype(int), 0, n - 1)
        if numero[cy, cx] < 0:
            continue
        a, b, c = (points[i] for i in t.vertices)
        normale = (b - a).cross(c - a)
        (ax, ay), (bx, by), (dx, dy) = T
        d = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        if normale.length < 1e-14 or abs(d) < 1e-12:
            continue
        normale.normalize()
        base = normale.to_track_quat("Z", "Y").to_matrix()
        rayons = [base @ Vector(v) for v in directions]
        x0, y0 = np.maximum(np.floor(T.min(axis=0)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(T.max(axis=0)), n).astype(int)
        for y in range(y0, y1):
            for x in range(x0, x1):
                px, py = x + 0.5, y + 0.5
                kb = ((px - ax) * (dy - ay) - (py - ay) * (dx - ax)) / d
                kc = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / d
                if kb < 0 or kc < 0 or kb + kc > 1:
                    continue
                p = a + (b - a) * kb + (c - a) * kc + normale * 1e-4
                libres = 0
                for rayon in rayons:
                    libres += arbre.ray_cast(p, rayon, PORTEE)[0] is None
                    if libres >= SORTIES:
                        break
                connu[y, x] = True
                cache[y, x] = libres < SORTIES
    nombre = int(cache.sum())
    for _ in range(MARGE):
        avant = connu.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            voisin = np.roll(avant, (dy, dx), (0, 1)) & ~connu
            voisin &= (np.roll(numero, (dy, dx), (0, 1)) == numero) & (numero >= 0)
            cache[voisin] = np.roll(cache, (dy, dx), (0, 1))[voisin]
            connu |= voisin
    for nom in sorted(tableaux):
        cache |= texels_de(nom, atlas)
    print(f"Texels découverts : {nombre} cachés tiroirs fermés ; {cache.sum()} remplacés avec "
          f"leur bord et les tableaux ({cache.mean():.1%} de la carte)")
    return cache


def lire_triangles(objet):
    """Triangles d'un objet : points de la carte (0 à 1) et sommets dans la pièce."""
    me, m = objet.data, np.array(objet.matrix_world)
    me.calc_loop_triangles()
    uv = np.empty(len(me.loops) * 2, dtype=np.float32)
    me.uv_layers["a14_1"].uv.foreach_get("vector", uv)
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    boucles = np.array([t.loops for t in me.loop_triangles])
    sommets = np.array([t.vertices for t in me.loop_triangles])
    return uv.reshape(-1, 2).astype(np.float64)[boucles], co[sommets]


def poids_pochettes(piece, atlas, decouverte):
    """Part de la lumière « retirées » de chaque texel des appuis (0 à 1, selon la distance
    aux pochettes au repos), et masque des texels des pochettes qui prennent la lumière
    « sorties » : tous, sauf ceux tournés vers l'avant (y négatif), qu'on voit au repos."""
    n = atlas["taille"]
    numero = np.full((n, n), -1, dtype=np.int32)
    vises = []
    for nom, noeud in atlas["noeuds"].items():
        for *_, x, y, w, h in noeud["ilots"]:
            if nom in decouverte["appuis"] | decouverte["mobiles"]:
                numero[max(0, n - y - h - 2):n - y + 2, max(0, x - 2):x + w + 2] = len(vises)
                vises.append(nom)
    poids = np.zeros((n, n))
    sorties = np.zeros((n, n), dtype=bool)
    connu = np.zeros((n, n), dtype=bool)
    for T, P in zip(*lire_triangles(piece)):
        T = T * n
        cx, cy = np.clip(T.mean(axis=0).astype(int), 0, n - 1)
        if numero[cy, cx] < 0:
            continue
        x0, y0 = np.maximum(np.floor(T.min(axis=0)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(T.max(axis=0)), n).astype(int)
        gy, gx = np.mgrid[y0:y1, x0:x1]
        (ax, ay), (bx, by), (dx, dy) = T
        d = (bx - ax) * (dy - ay) - (by - ay) * (dx - ax)
        if abs(d) < 1e-12:
            continue
        kb = ((gx + 0.5 - ax) * (dy - ay) - (gy + 0.5 - ay) * (dx - ax)) / d
        kc = ((bx - ax) * (gy + 0.5 - ay) - (by - ay) * (gx + 0.5 - ax)) / d
        dedans = (kb >= -1e-9) & (kc >= -1e-9) & (kb + kc <= 1 + 1e-9)
        lignes, colonnes = gy[dedans], gx[dedans]
        connu[lignes, colonnes] = True
        if vises[numero[cy, cx]] in decouverte["mobiles"]:
            normale = np.cross(P[1] - P[0], P[2] - P[0])
            sorties[lignes, colonnes] = normale[1] > -0.5 * np.linalg.norm(normale)
            continue
        points = P[0] + kb[dedans][:, None] * (P[1] - P[0]) + kc[dedans][:, None] * (P[2] - P[0])
        ecart = np.full(len(points), np.inf)
        for mini, maxi in decouverte["boites"]:
            dehors = np.maximum(np.maximum(mini - points, points - maxi), 0.0)
            ecart = np.minimum(ecart, np.linalg.norm(dehors, axis=1))
        t = np.clip((LOIN - ecart) / (LOIN - PRES), 0.0, 1.0)
        poids[lignes, colonnes] = t * t * (3 - 2 * t)
    for _ in range(MARGE):                          # le bord d'un îlot suit son texel voisin
        avant = connu.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            voisin = np.roll(avant, (dy, dx), (0, 1)) & ~connu
            voisin &= (np.roll(numero, (dy, dx), (0, 1)) == numero) & (numero >= 0)
            for source in (poids, sorties):
                source[voisin] = np.roll(source, (dy, dx), (0, 1))[voisin]
            connu |= voisin
    print(f"Pochettes : {int((poids > 0).sum())} texels de leurs appuis prennent la lumière "
          f"« retirées », dont {int((poids >= 1).sum())} en entier ; {int(sorties.sum())} texels "
          "des pochettes prennent la lumière « sorties »")
    return poids, sorties


def lire_bilineaire(carte, u, v):
    """Lecture bilinéaire de la carte aux points (u, v), en pixels."""
    n = carte.shape[0]
    x, y = np.clip(u - 0.5, 0, n - 1.001), np.clip(v - 0.5, 0, n - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[:, None], (y - j)[:, None]
    return ((carte[j, i] * (1 - fx) + carte[j, i + 1] * fx) * (1 - fy)
            + (carte[j + 1, i] * (1 - fx) + carte[j + 1, i + 1] * fx) * fy)


# --- Bake --------------------------------------------------------------------------------

def image(nom, taille):
    """Image flottante linéaire, neuve."""
    ancienne = bpy.data.images.get(nom)
    if ancienne is not None:
        bpy.data.images.remove(ancienne)
    return bpy.data.images.new(nom, taille, taille, alpha=False, float_buffer=True)


def lire(img):
    pixels = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(pixels)
    return pixels.reshape(img.size[1], img.size[0], 4)[:, :, :3].copy()


def ecrire(img, carte):
    rvba = np.ones((*carte.shape[:2], 4), dtype=np.float32)
    rvba[:, :, :3] = carte
    img.pixels.foreach_set(rvba.reshape(-1))
    img.update()


def regler_cycles(echantillons):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device = "CPU"
    c.samples = echantillons
    c.seed = GRAINE
    c.use_animated_seed = False
    c.use_adaptive_sampling = False
    c.use_denoising = False                         # débruitage après la marge, voir debruiter
    c.max_bounces = c.diffuse_bounces = REBONDS
    c.sample_clamp_direct = 0.0
    c.sample_clamp_indirect = PLAFOND_INDIRECT
    c.use_light_tree = True


def debruiter(carte):
    """Débruitage OpenImageDenoise par le compositeur, sur le processeur.

    Fait après la marge : le bord des îlots ne touche plus de noir, il ne s'assombrit pas.
    """
    s = bpy.context.scene
    n = carte.shape[0]
    source = image("a14_bruitee", n)
    ecrire(source, carte)
    arbre = bpy.data.node_groups.get("a14_debruitage")
    if arbre is not None:
        bpy.data.node_groups.remove(arbre)
    arbre = bpy.data.node_groups.new("a14_debruitage", "CompositorNodeTree")
    arbre.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    entree = arbre.nodes.new("CompositorNodeImage")
    entree.image = source
    oidn = arbre.nodes.new("CompositorNodeDenoise")
    sortie = arbre.nodes.new("NodeGroupOutput")
    arbre.links.new(entree.outputs["Image"], oidn.inputs["Image"])
    arbre.links.new(oidn.outputs["Image"], sortie.inputs["Image"])
    s.compositing_node_group = arbre
    s.render.use_compositing = True
    s.render.compositor_device = "CPU"
    s.render.compositor_denoise_device = "CPU"
    s.render.compositor_denoise_final_quality = "HIGH"
    s.render.resolution_x = s.render.resolution_y = n
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "OPEN_EXR"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "32"
    chemin = Path(bpy.app.tempdir) / "a14_debruitee.exr"
    s.render.filepath = str(chemin)
    moteur, camera = s.render.engine, s.camera
    s.render.engine = "BLENDER_WORKBENCH"           # l'image rendue ne sert pas
    s.camera = _objet_apercu("cam_apercu", {}, bpy.data.cameras.new)
    bpy.ops.render.render(write_still=True)
    s.render.engine, s.camera = moteur, camera
    s.compositing_node_group = None
    s.render.use_compositing = False
    resultat = bpy.data.images.load(str(chemin))
    propre = lire(resultat)
    bpy.data.images.remove(resultat)
    chemin.unlink()
    return np.maximum(propre, 0.0)


def combler(carte, vide):
    """Remplit les texels `vide` avec la lumière voisine, de proche en proche : lue un peu
    hors de sa case par une carte graphique, la carte ne montre jamais de noir."""
    vide = vide.copy()
    while vide.any():
        avant = ~vide
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            voisin = np.roll(avant, (dy, dx), (0, 1)) & vide
            carte[voisin] = np.roll(carte, (dy, dx), (0, 1))[voisin]
            vide &= ~voisin
    return carte


def facteur_echelle(carte, couvert):
    """Plus petite puissance de 2 qui écrête au plus ECRETES_MAX des texels calculés."""
    fortes = carte.max(axis=2)[couvert]
    facteur = 2.0 ** -4
    while (fortes > facteur).mean() > ECRETES_MAX:
        facteur *= 2
    return facteur, float((fortes > facteur).mean())


def enregistrer_webp(carte, facteur, chemin):
    s = bpy.context.scene
    img = image("a14_sortie", carte.shape[0])
    ecrire(img, np.clip(carte / facteur, 0.0, 1.0))
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure, s.view_settings.gamma = 0.0, 1.0
    r = s.render.image_settings
    r.file_format = "WEBP"
    r.color_mode = "RGB"
    r.quality = QUALITE_WEBP
    img.save_render(str(chemin), scene=s)


def precalculer(cibles, image_cible):
    """Lance le bake des objets `cibles` dans l'image ; renvoie la carte et la durée."""
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj in cibles)
    bpy.context.view_layer.objects.active = cibles[0]
    debut = time.time()
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=MARGE,
                        margin_type="ADJACENT_FACES", use_clear=True, target="IMAGE_TEXTURES")
    return lire(image_cible), time.time() - debut


def cuire_decouverte(objets, decouverte, cible):
    """Passes découvertes (règle 40), pièce au repos cachée. « Retirées » : tiroirs ouverts,
    tableaux effacés, sans les pochettes. « Sorties » : les pochettes seules sont calculées,
    hors de leur place. Renvoie la carte débruitée, ses texels vides et la durée."""
    piece = decouverte["cibles"] + decouverte["reste"]
    pochettes = decouverte["pochettes"]
    objets[0].hide_render = True
    for obj in piece:
        obj.hide_render = False
    carte, duree = precalculer(decouverte["cibles"], cible)
    for obj in pochettes:
        obj.hide_render = False
    dehors, duree_sorties = precalculer(pochettes, cible)
    for obj in piece + pochettes:
        obj.hide_render = True
    objets[0].hide_render = False
    for lue, (lignes, colonnes, u, v) in ((carte, decouverte["fins"]),
                                          (dehors, decouverte["fins_pochettes"])):
        lue[lignes, colonnes] = lire_bilineaire(lue, u, v)
    zone = decouverte["zone_pochettes"]
    carte[zone] = dehors[zone]
    vide = carte.max(axis=2) <= 0.0
    return debruiter(carte), vide, duree + duree_sorties


def cuire(mode, objets, atlas, fins, couverts, couvert, vitre, caches, decouverte, masque,
          echantillons):
    """Précalcule la carte du mode et l'enregistre. Renvoie son facteur et la part écrêtée."""
    r = MODES[mode]
    n = atlas["taille"]
    eclairer(mode)
    cible = image("a14_bake", n)
    copies = decouverte["cibles"] + decouverte["pochettes"] + decouverte["reste"]
    poser(objets + copies, lambda cle: materiau_bake(
        cle, r["emission_bake"].get(cle.partition("@")[0], 0.0), cible,
        transparent=cle in r.get("transparents", ()),
        translucide=r.get("abat_jour", 0.0) if cle == "accent@abat_jour" else 0.0))
    regler_cycles(echantillons)
    # Les aiguilles à part (règle 43) : la pièce est calculée sans elles, puis elles seules.
    aiguilles = objets[2]
    aiguilles.hide_render = True
    carte, duree = precalculer(objets[:2], cible)
    aiguilles.hide_render = False
    seules, duree_aiguilles = precalculer([aiguilles], cible)
    aiguilles.hide_render = True
    zone = np.logical_or.reduce([texels_de(nom, atlas) for nom in decouverte["aiguilles"]])
    carte[zone] = seules[zone]
    duree += duree_aiguilles
    carte[caches] = 0.0
    # Les texels cachés d'abord : un coin de lame trop fin peut reprendre celui d'un flanc.
    for lignes, colonnes, u, v in (couverts, fins):
        carte[lignes, colonnes] = lire_bilineaire(carte, u, v)
    carte[vitre] *= r.get("vitre_recue", 1.0)
    vide = carte.max(axis=2) <= 0.0
    debut = time.time()
    carte = debruiter(carte)
    duree_debruitage = time.time() - debut
    ouverte, vide_ouvert, duree_ouverte = cuire_decouverte(objets, decouverte, cible)
    aiguilles.hide_render = False
    masque = masque | decouverte["sorties"]
    carte[masque], vide[masque] = ouverte[masque], vide_ouvert[masque]
    # Autour des pochettes : fondu entre la lumière au repos et celle sans elles.
    p = np.where(vide_ouvert, 0.0, decouverte["poids"])
    p = np.where(vide & (p > 0), 1.0, p)[:, :, None]
    carte = (carte * (1 - p) + ouverte * p).astype(np.float32)
    vide &= p[:, :, 0] <= 0
    facteur, ecretes = facteur_echelle(carte, couvert)
    valeurs = carte.max(axis=2)[couvert]
    carte = combler(carte, vide)
    chemin = BAKE / f"{mode}.webp"
    enregistrer_webp(carte, facteur, chemin)
    print(f"Carte {mode} : bake {duree:.0f} s ({echantillons} échantillons), débruitage "
          f"{duree_debruitage:.0f} s, passes découvertes {duree_ouverte:.0f} s, facteur {facteur:g}, "
          f"{ecretes:.3%} de texels écrêtés, "
          f"lumière médiane {np.median(valeurs):.3f}, 99 % sous {np.quantile(valeurs, 0.99):.3f}, "
          f"{chemin.stat().st_size} octets")
    return {"facteur": facteur, "texels_ecretes": round(ecretes, 6)}


# --- Aperçus -------------------------------------------------------------------------------

def apercevoir(mode, objets, facteur):
    """Aperçu de la règle 9, sans lumière : couleur x carte + émission, relu du WebP."""
    r = MODES[mode]
    s = bpy.context.scene
    chemin = BAKE / f"{mode}.webp"
    carte = bpy.data.images.load(str(chemin))
    carte.name = f"a14_carte_{mode}"
    poser(objets, lambda cle: materiau_vue(
        cle, r["emission_site"].get(cle.partition("@")[0], 0.0), carte, facteur))
    monde("monde_a14_vue", r["fond_page"], 1.0)
    camera = _objet_apercu("cam_apercu", {}, bpy.data.cameras.new)
    _cadrer(camera, objets)
    s.camera = camera
    s.render.engine = _moteur_eevee()
    s.eevee.taa_render_samples = 16
    s.eevee.use_raytracing = False                  # rien ne se reflète
    s.render.resolution_x, s.render.resolution_y = LARGEUR, HAUTEUR
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.view_settings.view_transform = "Standard"
    for info in ("date", "time", "render_time", "memory", "filename"):
        setattr(s.render, f"use_stamp_{info}", False)
    sortie = ASSETS / "apercus" / f"a14_{mode}.png"
    s.render.filepath = str(sortie)
    for col in bpy.data.collections:
        if col.name == "LUMIERES":
            col.hide_render = True
    bpy.ops.render.render(write_still=True)
    bpy.data.collections["LUMIERES"].hide_render = False
    print(f"Aperçu : {sortie.name}")


def options():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    valeurs = dict(zip(args[::2], args[1::2]))
    return (int(valeurs.get("--echantillons", ECHANTILLONS)),
            valeurs.get("--modes", "jour,nuit").split(","))


def main():
    debut = time.time()
    echantillons, modes = options()
    blend = ASSETS / "blend" / "a14_eclairage.blend"
    ouvrir_blend(blend)
    BAKE.mkdir(parents=True, exist_ok=True)
    texte_atlas = (BAKE / "atlas.json").read_bytes()
    atlas = json.loads(texte_atlas)

    objets, fixes, decouverte = preparer_piece(atlas)
    fins, couvert = preparer_texels(objets, atlas)
    vitre = texels_de(VITRE, atlas)
    caches = texels_caches(objets, atlas, fixes)
    couverts = preparer_couverts(objets, atlas, fixes)
    masque = texels_decouverts(objets[0], atlas, decouverte["a_tiroirs"],
                               decouverte["tableaux"])
    decouverte["poids"], decouverte["sorties"] = poids_pochettes(objets[0], atlas, decouverte)
    decouverte["fins"] = preparer_texels(decouverte["cibles"], atlas)[0]
    decouverte["fins_pochettes"] = preparer_texels(decouverte["pochettes"], atlas)[0]
    decouverte["zone_pochettes"] = np.logical_or.reduce(
        [texels_de(nom, atlas) for nom in sorted(decouverte["mobiles"])])
    chemin = BAKE / "eclairage.json"
    ancien = json.loads(chemin.read_text()) if chemin.exists() else {}
    cartes = ancien.get("cartes", {})
    for mode in modes:
        mesure = cuire(mode, objets, atlas, fins, couverts, couvert, vitre, caches,
                       decouverte, masque, echantillons)
        apercevoir(mode, objets, mesure["facteur"])
        cartes[mode] = {"fichier": f"{mode}.webp", **mesure}
    eclairage = {
        "atlas_sha256": hashlib.sha256(texte_atlas).hexdigest(),
        "cartes": {m: cartes[m] for m in MODES if m in cartes},
        "bake": {"moteur": "CYCLES", "appareil": "CPU", "echantillons": echantillons,
                 "graine": GRAINE, "rebonds": REBONDS, "marge": MARGE,
                 "plafond_indirect": PLAFOND_INDIRECT, "qualite_webp": QUALITE_WEBP},
        "lumieres": MODES,
    }
    chemin.write_text(json.dumps(eclairage, ensure_ascii=False, indent=2) + "\n")
    collection_propre("A14_DECOUVERTE", collection("APERCU"))   # copies inutiles ensuite
    for img in list(bpy.data.images):               # le .blend reste léger
        if img.name.startswith(("a14_", "affiches")):    # et sans copie des affiches
            bpy.data.images.remove(img)
    print(f"Doublons .001 : {doublons() or 'aucun'}")
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    print(f"Durée totale : {time.time() - debut:.0f} s")


main()
