"""Pochettes de disque des morceaux (règle 42), communes à a10 et a16.

Repère d'une pochette, le même partout : la scène regarde vers y négatif (z positif dans le
.glb), son haut est vers z, sa droite vers x ; la tranche gauche, côté x négatif, est celle
qu'on voit dans le meuble. Un seul matériau, `mat_affiches` : la face avant lit sa scène, tout
le reste lit la couleur unie du morceau.
"""

import bpy
from mathutils import Vector

from affiches import IMAGE, place_scene, point_uni
from materiaux import AFFICHES, texturer
from outils import assembler, extras, ordonner, pave, r6

COTE = 0.315                                    # côté d'une pochette (m)
BISEAU = 0.001                                  # trop fine pour la règle 19 (exception d'A10)
CENTRE_DU_DOS = "centre_du_dos"                 # au mur, et sur le support de la platine
BAS_DE_TRANCHE = "bas_de_tranche"               # dans le meuble


def carte_d_image(obj, place, droite, mini, taille):
    """Donne aux faces `place(face)` leur rectangle ou leur point de l'image commune.

    `place` renvoie (x, y, largeur, hauteur) en pixels, (x, y), ou None (face laissée telle
    quelle). `droite` : la droite de l'image dans le repère de l'objet ; `mini` et `taille` :
    coin bas gauche et dimensions du rectangle dans ce repère (droite, z)."""
    me = obj.data
    carte = me.uv_layers["UVMap"]
    l, h = IMAGE
    n = 0
    for face in me.polygons:
        zone = place(face)
        if zone is None:
            continue
        n += len(zone) == 4
        for i in face.loop_indices:
            if len(zone) == 2:
                x, y = zone
            else:
                co = me.vertices[me.loops[i].vertex_index].co
                px, py, pl, ph = zone
                x = px + (co.dot(droite) - mini[0]) / taille[0] * pl
                y = py + (1 - (co.z - mini[1]) / taille[1]) * ph
            carte.uv[i].vector = (x / l, 1 - y / h)
    return n


def pochette(nom, morceau, epaisseur, origine, col, **autres):
    """Pochette fermée du morceau, à placer par l'appelant ; `autres` : extras en plus."""
    o = {CENTRE_DU_DOS: Vector((COTE / 2, 0.0, COTE / 2)),
         BAS_DE_TRANCHE: Vector((0.0, -epaisseur / 2, 0.0))}[origine]
    plaque = pave(((0.0, COTE), (-epaisseur, 0.0), (0.0, COTE)), o, biseau=BISEAU, segments=1)
    obj = assembler(nom, [ordonner(plaque)], (0, 0, 0), ["affiches"], col)
    texturer(bpy.data.materials["mat_affiches"], AFFICHES)
    devant = lambda f: f.normal.y < -0.999  # noqa: E731
    n = carte_d_image(obj, lambda f: place_scene(morceau) if devant(f) else point_uni(morceau),
                      Vector((1, 0, 0)), (r6(-o.x), r6(-o.z)), (COTE, COTE))
    if n != 1:
        raise RuntimeError(f"ERREUR : {n} faces avant sur {nom}")
    extras(obj, pf_anim="pochette", pf_morceau=morceau, **autres)
    return obj
