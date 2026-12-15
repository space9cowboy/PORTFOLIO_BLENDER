"""Outils communs : fichier, collections, maillages, extras, UV et budgets."""

from pathlib import Path

import bmesh
import bpy

from materiaux import materiau


def ouvrir_blend(chemin):
    """Ouvre le .blend de l'étape, ou le crée (vide) s'il n'existe pas."""
    chemin = Path(chemin).resolve()
    if bpy.data.filepath and Path(bpy.data.filepath).resolve() == chemin:
        return
    if chemin.exists():
        bpy.ops.wm.open_mainfile(filepath=str(chemin))
        return
    chemin.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(chemin))


def collection(nom, parent=None):
    """Renvoie la collection `nom`, créée si besoin sous `parent` (par défaut : la scène)."""
    parent = parent or bpy.context.scene.collection
    col = bpy.data.collections.get(nom) or bpy.data.collections.new(nom)
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def collection_propre(nom, parent):
    """Crée la collection, ou vide seulement celle-ci (objets et données orphelines)."""
    col = collection(nom, parent)
    for obj in list(col.all_objects):
        donnees = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if donnees is not None and donnees.users == 0:
            bpy.data.batch_remove([donnees])
    for enfant in list(col.children_recursive):
        bpy.data.collections.remove(enfant)
    # Sans cette mise à jour, la couche de vue garde des entrées vides (None).
    bpy.context.view_layer.update()
    return col


def ajouter_objet(nom, donnees, position, col):
    """Crée un objet (vide si `donnees` est None) et refuse un nom déjà pris."""
    obj = bpy.data.objects.new(nom, donnees)
    if obj.name != nom:
        raise RuntimeError(f"ERREUR : le nom « {nom} » est déjà pris ({obj.name})")
    obj.location = position
    col.objects.link(obj)
    return obj


def objet_maillage(nom, bm, position, cle, col):
    """Transforme un bmesh en objet, avec le matériau de la clé ; libère le bmesh."""
    maillage = bpy.data.meshes.new(nom)
    bm.to_mesh(maillage)
    bm.free()
    maillage.materials.append(materiau(cle))
    return ajouter_objet(nom, maillage, position, col)


def boite(nom, dimensions, position, cle, biseau=0.0, col=None):
    """Boîte de `dimensions` (x, y, z) en mètres, origine au centre de la base.

    `position` est celle de l'origine ; `biseau` est la largeur du biseau (0 = aucun).
    `col` est la collection d'accueil (par défaut : la collection active).

    Le biseau passe ici par le modificateur Bevel : réservé à la scène d'essai d'A00,
    figée (règle 19). Les autres étapes taillent le biseau avec `biseauter`.
    """
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, 0.5))
    bmesh.ops.scale(bm, verts=bm.verts, vec=dimensions)
    obj = objet_maillage(nom, bm, position, cle, col or bpy.context.collection)
    if biseau > 0:
        mod = obj.modifiers.new("biseau", "BEVEL")
        mod.width = biseau
        mod.segments = 2
        mod.limit_method = "ANGLE"
    return obj


def uv_a_plat(bm):
    """Remplit `UVMap` : chaque face est projetée selon son axe dominant, en mètres.

    Même méthode que dans a01_piece.py.
    """
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for face in bm.faces:
        # L'arrondi départage toujours de la même façon les biseaux à 45°.
        axe = max(range(3), key=lambda a: round(abs(face.normal[a]), 3))
        for boucle in face.loops:
            co = boucle.vert.co
            boucle[uv].uv = (co[(axe + 1) % 3], co[(axe + 2) % 3])


def aretes_vives(bm, exclues=()):
    """Arêtes saillantes entre deux faces, dans l'ordre du bmesh.

    Sont écartées : les arêtes plates (faces coplanaires), les arêtes rentrantes, les
    bords ouverts et les arêtes d'une face de `exclues` (par exemple une face plaquée
    contre un mur, retirée ensuite).
    """
    bm.normal_update()
    exclues = set(exclues)
    vives = []
    for arete in bm.edges:
        if len(arete.link_faces) != 2:
            continue
        f1, f2 = arete.link_faces
        if f1 in exclues or f2 in exclues or f1.normal.dot(f2.normal) > 0.9999:
            continue
        # Saillante si la seconde face est derrière le plan de la première.
        ecart = f2.calc_center_median() - f1.calc_center_median()
        if ecart.dot(f1.normal) < -1e-6:
            vives.append(arete)
    return vives


def biseauter(bm, largeur, segments, aretes=None):
    """Taille le biseau dans la géométrie, puis recalcule `UVMap` (règle 19).

    `aretes` : arêtes à biseauter (par défaut, toutes les arêtes vives). Pas de
    modificateur Bevel : son bruit dans les UV change le .glb à chaque lancement.
    """
    if segments < 1 or segments > 2:
        raise ValueError(f"ERREUR : {segments} segments de biseau (1 ou 2, règle 19)")
    aretes = aretes_vives(bm) if aretes is None else list(aretes)
    # profile = 0,5 : arrondi régulier quand il y a 2 segments.
    bmesh.ops.bevel(bm, geom=aretes, offset=largeur, offset_type="OFFSET",
                    segments=segments, profile=0.5, affect="EDGES")
    uv_a_plat(bm)


def extras(obj, **props):
    """Pose des propriétés personnalisées, exportées comme extras glTF (règle 5)."""
    for cle, valeur in props.items():
        obj[cle] = valeur


def uv_bake(obj):
    """Ajoute ou refait la carte `uv_bake` (règle 7) ; `UVMap` reste la carte de rendu."""
    cartes = obj.data.uv_layers
    carte = cartes.get("uv_bake") or cartes.new(name="uv_bake")
    cartes.active = carte

    for autre in bpy.context.view_layer.objects:
        autre.select_set(autre == obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    # L'édition peut réallouer les cartes : on les relit par leur nom.
    obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
    obj.data.uv_layers["UVMap"].active_render = True


def triangles(col):
    """Nombre de triangles de la collection, modificateurs appliqués."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in col.all_objects:
        if obj.type != "MESH":
            continue
        evalue = obj.evaluated_get(depsgraph)
        maillage = evalue.to_mesh()
        maillage.calc_loop_triangles()
        total += len(maillage.loop_triangles)
        evalue.to_mesh_clear()
    return total


def verifier_budget(col, budget):
    """Affiche le nombre de triangles et lève une erreur si le budget est dépassé (règle 8)."""
    n = triangles(col)
    print(f"Triangles {col.name} : {n} / {budget}")
    if n > budget:
        raise RuntimeError(f"ERREUR : budget dépassé pour {col.name} ({n} > {budget})")
    return n
