"""A00 : scène d'essai du pipeline (script -> .blend -> aperçu PNG -> .glb).

Cette scène prouve la chaîne de production ; le site ne l'utilise pas.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy

from apercu import apercu
from export import exporter_glb
from outils import (ajouter_objet, boite, collection, collection_propre, extras,
                    objet_maillage, ouvrir_blend, uv_bake, verifier_budget)
from palette import PALETTE

ETAPE = "A00"
BUDGET = 3000
COTE, HAUTEUR_MUR = 3.6, 2.6
EP_DALLE, EP_MUR = 0.12, 0.1


def structure(col):
    """Dalle et deux murs ; les faces intérieures des murs sont en x = 0 et y = 3,6.

    La dalle passe sous les murs : elle va de (-0,1, 0) à (3,6, 3,7).
    """
    milieu = COTE / 2
    cote_dalle = COTE + EP_MUR
    boite("test_dalle", (cote_dalle, cote_dalle, EP_DALLE),
          (COTE - cote_dalle / 2, cote_dalle / 2, -EP_DALLE), "parquet", col=col)
    boite("test_mur_gauche", (EP_MUR, COTE, HAUTEUR_MUR), (-EP_MUR / 2, milieu, 0),
          "mur_lumiere", col=col)
    # Le mur droit dépasse de l'épaisseur du mur gauche pour fermer l'angle.
    boite("test_mur_droit", (COTE + EP_MUR, EP_MUR, HAUTEUR_MUR),
          (milieu - EP_MUR / 2, COTE + EP_MUR / 2, 0), "mur_lumiere", col=col)


def nuancier(col):
    """Un cube par clé de palette, sur deux rangées (17 cubes ne tiennent pas sur une)."""
    par_rangee = 9
    for i, cle in enumerate(PALETTE):
        rangee, rang = divmod(i, par_rangee)
        position = (0.32 + rang * 0.37, 1.0 - rangee * 0.6, 0)
        boite(f"test_nuancier_{cle}", (0.25, 0.25, 0.25), position, cle, biseau=0.015, col=col)


def mannequin(col):
    """Cylindre de 1,75 m de haut et 0,3 m de diamètre, pour l'échelle."""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.15, radius2=0.15,
                          depth=1.75, calc_uvs=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, 1.75 / 2))
    objet_maillage("test_mannequin", bm, (1.1, 2.4, 0), "chaise", col)


def main():
    blend = ASSETS / "blend" / "a00_socle.blend"
    ouvrir_blend(blend)

    piece, objets, cameras = (collection(n) for n in ("PIECE", "OBJETS", "CAMERAS"))
    essai = collection_propre("A00_ESSAI", piece)
    # Un nom de collection est unique dans un .blend : suffixe pour la partie CAMERAS.
    essai_cameras = collection_propre("A00_ESSAI_CAMERAS", cameras)

    structure(essai)
    nuancier(essai)
    mannequin(essai)
    cube = boite("obj_test", (0.4, 0.4, 0.4), (2.5, 2.2, 0), "accent", biseau=0.02, col=essai)
    ajouter_objet("cam_test", None, (COTE / 2, COTE / 2, 2.0), essai_cameras)

    for obj in [*essai.all_objects, *essai_cameras.all_objects]:
        extras(obj, pf_asset=ETAPE)
    extras(cube, pf_section="about", pf_anim="rebond")

    for obj in essai.all_objects:
        uv_bake(obj)

    verifier_budget(essai, BUDGET)

    apercu(ASSETS / "apercus" / "a00.png", essai)

    print(f"Objets : {len(bpy.data.objects)} (dont {len(essai.all_objects)} dans A00_ESSAI)")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    doublons = [d.name for bloc in (bpy.data.objects, bpy.data.meshes, bpy.data.materials)
                for d in bloc if d.name[-4:-3] == "." and d.name[-3:].isdigit()]
    print(f"Doublons .001 : {doublons or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a00.glb", [piece, objets, cameras])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
