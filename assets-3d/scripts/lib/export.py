"""Export glTF binaire, limité aux collections voulues (règles 4, 10 et 15)."""

from pathlib import Path

import bpy

JAMAIS_EXPORTEES = {"LUMIERES", "APERCU"}


def exporter_glb(chemin, collections):
    """Exporte dans `chemin` (.glb) les objets des `collections`, et rien d'autre."""
    interdites = JAMAIS_EXPORTEES & {c.name for c in collections}
    if interdites:
        raise ValueError(f"ERREUR : collections jamais exportées : {sorted(interdites)}")

    chemin = Path(chemin).resolve()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    voulus = {o for c in collections for o in c.all_objects}
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj in voulus)

    bpy.ops.export_scene.gltf(
        filepath=str(chemin),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
    )
    print(f"Export : {chemin.name} ({len(voulus)} objets, {chemin.stat().st_size} octets)")
