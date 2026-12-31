"""Matériaux partagés : un Principled BSDF par clé de palette (règle 2)."""

from pathlib import Path

import bpy

from palette import couleur

# Affiches des tableaux, dessinées par affiches.py (règle 39) : seule texture image.
AFFICHES = Path(__file__).resolve().parents[2] / "textures" / "affiches.png"

CLES_EMISSIVES = {"fenetre", "led", "lisere", "neon", "ecran", "ecran_allume", "papier"}


def materiau(cle, emission=0.0):
    """Crée ou réutilise `mat_<cle>` et remet ses réglages à jour.

    Le matériau est partagé : `emission` vaut pour tous les objets qui l'utilisent.
    """
    if emission and cle not in CLES_EMISSIVES:
        raise ValueError(f"La clé « {cle} » ne peut pas recevoir d'émission (règle 2)")

    nom = f"mat_{cle}"
    mat = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
    # Un matériau neuf contient déjà un nœud Principled BSDF.
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    rvba = (*couleur(cle), 1.0)
    bsdf.inputs["Base Color"].default_value = rvba
    bsdf.inputs["Metallic"].default_value = 1.0 if cle == "chrome" else 0.0
    bsdf.inputs["Roughness"].default_value = 0.25 if cle == "chrome" else 0.6
    bsdf.inputs["Emission Color"].default_value = rvba
    bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def charger_image(chemin):
    """Image du fichier, chargée une seule fois sous son nom."""
    img = bpy.data.images.get(chemin.name)
    if img is None:
        img = bpy.data.images.load(str(chemin))
        img.name = chemin.name
    else:
        img.filepath = str(chemin)
        img.reload()
    return img


def texturer(mat, chemin):
    """Remplace la couleur du matériau par une image, lue avec la carte `UVMap`."""
    arbre = mat.node_tree
    bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in arbre.nodes if n.type in ("TEX_IMAGE", "UVMAP")]:
        arbre.nodes.remove(n)
    texture = arbre.nodes.new("ShaderNodeTexImage")
    texture.image = charger_image(chemin)
    carte = arbre.nodes.new("ShaderNodeUVMap")
    carte.uv_map = "UVMap"
    arbre.links.new(carte.outputs["UV"], texture.inputs["Vector"])
    arbre.links.new(texture.outputs["Color"], bsdf.inputs["Base Color"])
