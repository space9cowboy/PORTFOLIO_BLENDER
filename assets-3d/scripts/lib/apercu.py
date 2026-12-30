"""Aperçu PNG isométrique d'une étape (règle 9)."""

from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Vector

from outils import ajouter_objet, collection
from palette import SOLEIL_APERCU, couleur, hex_vers_lineaire

LARGEUR, HAUTEUR = 1600, 1200
ROTATION_ISO = Euler((radians(54.7356), 0.0, radians(45.0)))
# Direction d'où vient le soleil : de la droite de l'image, devant le mur droit,
# pour que celui-ci ne mette pas toute la pièce à l'ombre.
ORIGINE_SOLEIL = Vector((1.0, -0.45, 0.9))
FORCE_SOLEIL = 2.8
FORCE_CIEL = 1.0  # à 1, le ciel a exactement la couleur « fond » (le sol de l'aperçu le cache)
MARGE = 1.08
# Sol réfléchissant de l'aperçu : grand plan posé sous la dalle de la pièce (règle 17).
COTE_SOL_FOND = 30.0
CENTRE_SOL_FOND = (1.8, 1.8, -0.12)
RUGOSITE_SOL_FOND = 0.15
SPECULAIRE_SOL_FOND = 1.0  # 0,5 par défaut : le reflet serait à peine visible


def _moteur_eevee():
    """Nom du moteur EEVEE parmi ceux que propose cette version de Blender."""
    moteurs = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    return next(m.identifier for m in moteurs if "EEVEE" in m.identifier)


def _objet_apercu(nom, donnees, creer):
    """Réutilise l'objet `nom` de la collection APERCU, ou le crée."""
    return bpy.data.objects.get(nom) or ajouter_objet(
        nom, creer(name=nom, **donnees), (0, 0, 0), collection("APERCU"))


def _eclairage():
    """Soleil chaud et ciel de monde."""
    soleil = _objet_apercu("lum_apercu_soleil", {"type": "SUN"}, bpy.data.lights.new)
    soleil.data.color = hex_vers_lineaire(SOLEIL_APERCU)
    soleil.data.energy = FORCE_SOLEIL
    soleil.data.angle = radians(3.0)
    soleil.rotation_euler = ORIGINE_SOLEIL.to_track_quat("Z", "Y").to_euler()

    monde = bpy.data.worlds.get("monde_apercu") or bpy.data.worlds.new("monde_apercu")
    ciel = next(n for n in monde.node_tree.nodes if n.type == "BACKGROUND")
    ciel.inputs["Color"].default_value = (*couleur("fond"), 1.0)
    ciel.inputs["Strength"].default_value = FORCE_CIEL
    bpy.context.scene.world = monde


def _sol_fond():
    """Sol réfléchissant, pour l'aperçu seulement : le site fera le sien en temps réel."""
    sol = _objet_apercu("apercu_sol_fond", {}, bpy.data.meshes.new)
    d = COTE_SOL_FOND / 2
    sol.data.clear_geometry()
    sol.data.from_pydata([(-d, -d, 0), (d, -d, 0), (d, d, 0), (-d, d, 0)], [], [(0, 1, 2, 3)])
    sol.location = CENTRE_SOL_FOND

    # Matériau à part : `mat_fond` est partagé avec les assets et reste mat (règle 2).
    nom = "mat_apercu_sol_fond"
    mat = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*couleur("fond"), 1.0)
    bsdf.inputs["Roughness"].default_value = RUGOSITE_SOL_FOND
    bsdf.inputs["Specular IOR Level"].default_value = SPECULAIRE_SOL_FOND
    sol.data.materials.clear()
    sol.data.materials.append(mat)


def _cadrer(camera, objets):
    """Place la caméra orthographique pour que tous les `objets` tiennent dans l'image."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    vers_camera = ROTATION_ISO.to_matrix().transposed()
    points = []
    for obj in objets:
        evalue = obj.evaluated_get(depsgraph)
        points += [vers_camera @ (evalue.matrix_world @ Vector(c)) for c in evalue.bound_box]
    if not points:
        raise RuntimeError("ERREUR : aucun maillage à cadrer pour l'aperçu")

    mini = Vector(min(p[i] for p in points) for i in range(3))
    maxi = Vector(max(p[i] for p in points) for i in range(3))
    centre = (mini + maxi) / 2
    # L'axe Z de la caméra pointe vers l'arrière : on recule d'une marge fixe.
    centre.z = maxi.z + 5.0
    taille = maxi - mini

    camera.rotation_euler = ROTATION_ISO
    camera.location = ROTATION_ISO.to_matrix() @ centre
    camera.data.type = "ORTHO"
    # ortho_scale mesure la largeur de l'image (le plus grand côté).
    camera.data.ortho_scale = max(taille.x, taille.y * LARGEUR / HAUTEUR) * MARGE
    camera.data.clip_end = taille.z + 10.0


def apercu(chemin_png, cible):
    """Rend l'aperçu de `cible` dans `chemin_png`.

    `cible` est une collection, ou une liste de collections cadrées ensemble.
    """
    chemin_png = Path(chemin_png).resolve()
    chemin_png.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    cibles = cible if isinstance(cible, (list, tuple)) else [cible]

    _eclairage()
    _sol_fond()
    camera = _objet_apercu("cam_apercu", {}, bpy.data.cameras.new)
    _cadrer(camera, [o for c in cibles for o in c.all_objects if o.type == "MESH"])
    scene.camera = camera

    scene.render.engine = _moteur_eevee()
    scene.eevee.taa_render_samples = 16
    # Sans traçage, EEVEE ne montre aucun reflet de la pièce. Il adoucit aussi la
    # lumière dans la pièce (décision de Loïc en A01).
    scene.eevee.use_raytracing = True
    scene.eevee.ray_tracing_method = "SCREEN"
    scene.render.resolution_x = LARGEUR
    scene.render.resolution_y = HAUTEUR
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    # « Standard » garde les couleurs de la palette ; AgX (défaut) les désature.
    scene.view_settings.view_transform = "Standard"
    # Ni date, ni durée, ni chemin du poste dans le PNG, qui est versionné.
    for info in ("date", "time", "render_time", "memory", "filename"):
        setattr(scene.render, f"use_stamp_{info}", False)
    scene.render.filepath = str(chemin_png)
    bpy.ops.render.render(write_still=True)
    print(f"Aperçu : {chemin_png.name} ({LARGEUR} x {HAUTEUR}, {scene.render.engine})")


def _vider_contexte(nom):
    """Supprime la sous-collection `nom`, ses objets, et les données devenues orphelines.

    Maillages, matériaux et images de l'ancien import sont supprimés s'ils n'ont plus
    d'utilisateur : aucun `.001` au lancement suivant.
    """
    ancienne = bpy.data.collections.get(nom)
    if ancienne is None:
        return
    objets = list(ancienne.all_objects)
    donnees = {o.data for o in objets if o.data is not None}
    mats = {m for d in donnees for m in getattr(d, "materials", []) if m}
    images = {n.image for m in mats if m.node_tree for n in m.node_tree.nodes
              if n.type == "TEX_IMAGE" and n.image}
    for obj in objets:
        bpy.data.objects.remove(obj, do_unlink=True)
    for enfant in list(ancienne.children_recursive):
        bpy.data.collections.remove(enfant)
    bpy.data.collections.remove(ancienne)
    for groupe in (donnees, mats, images):
        orphelins = [d for d in groupe if d.users == 0]
        if orphelins:
            bpy.data.batch_remove(orphelins)
    bpy.context.view_layer.update()


def importer_contexte(glbs, nom="APERCU_CONTEXTE"):
    """Importe les .glb de contexte (étapes précédentes) dans la sous-collection `nom`
    de APERCU, jamais exportée (règle 4), après avoir vidé l'import précédent.

    Méthode d'`importer_a01` (a02_pilier_fenetre.py, qui garde sa copie). L'importeur
    range les objets dans la collection de la scène : on les déplace. Un matériau déjà
    présent sous le même nom (par exemple `mat_blanc_meuble`, partagé avec l'étape en
    cours) reviendrait en `.001` : ses utilisateurs importés reprennent le matériau
    existant, qui n'est pas modifié, et la copie est supprimée.
    """
    _vider_contexte(nom)
    col = collection(nom, collection("APERCU"))
    repris = []
    for glb in glbs:
        avant_objets, avant_mats = set(bpy.data.objects), set(bpy.data.materials)
        bpy.ops.import_scene.gltf(filepath=str(glb), import_scene_extras=False,
                                  import_scene_as_collection=False)
        for obj in sorted(set(bpy.data.objects) - avant_objets, key=lambda o: o.name):
            for autre in list(obj.users_collection):
                autre.objects.unlink(obj)
            col.objects.link(obj)
        for mat in sorted(set(bpy.data.materials) - avant_mats, key=lambda m: m.name):
            base, point, suffixe = mat.name.rpartition(".")
            existant = bpy.data.materials.get(base) if point else None
            if existant is not None and len(suffixe) == 3 and suffixe.isdigit():
                images = {n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"}
                mat.user_remap(existant)
                bpy.data.materials.remove(mat)
                for img in images:              # l'image des affiches, dans a10 et a16
                    if img is not None and img.users == 0:
                        bpy.data.images.remove(img)
                repris.append(base)
    print(f"Contexte importé pour l'aperçu : {len(col.all_objects)} objets "
          f"depuis {', '.join(Path(g).name for g in glbs)} ; "
          f"matériaux repris : {', '.join(repris) or 'aucun'}")
    return col
