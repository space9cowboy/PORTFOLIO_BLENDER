"""Matériaux partagés : un Principled BSDF par clé de palette (règle 2)."""

import bpy

from palette import couleur

CLES_EMISSIVES = {"fenetre", "led", "neon", "ecran"}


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
