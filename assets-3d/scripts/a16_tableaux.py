"""A16 : deux tableaux encadrés, aux emplacements marqués par Loïc.

- `deco_tableau_pin` : mur gauche, entre l'angle avant et la bibliothèque ;
- `deco_tableau_montagne` : mur droit, sous le tableau de liège.
Cadre en `ecran`, affiche en `affiches` (règle 39) : les deux affiches sont
dessinées par lib/affiches.py, côte à côte dans textures/affiches.png, lue par la carte
`UVMap`. Décor fixe : ni
`pf_section`, ni `pf_anim`. Le format de chaque cadre suit celui de son affiche.
L'aperçu montre aussi A01 à A13 et A15. Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
from mathutils import Vector

from affiches import IMAGE, MONTAGNE, PIN, dessiner_affiches
from apercu import apercu, importer_contexte
from export import exporter_glb
from materiaux import AFFICHES, texturer
from outils import (assembler, collection, collection_propre, doublons, extras, nouveau,
                    ouvrir_blend, pave, primitives, r6, triangles_objet, uv_bake,
                    verifier_budget)

ETAPE = "A16"
BUDGET = 500                                    # règle 8 (table des budgets)
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in (*range(1, 14), 15)]
CLES = ["ecran", "affiches"]
CADRE, AFFICHE = range(2)
AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# Nom, milieu du cadre contre le mur, droite du tableau vu de face, vers la pièce, hauteur de
# l'affiche (m), place de l'affiche dans l'image.
TABLEAUX = (
    ("deco_tableau_pin", Vector((0.0, 0.385, 1.46)), AXE_Y, AXE_X, 0.69, PIN),
    ("deco_tableau_montagne", Vector((0.914, 3.6, 1.12)), AXE_X, -AXE_Y, 0.40,
     MONTAGNE),
)
PROFIL = 0.018                                  # largeur d'un montant
EPAISSEUR = 0.022
RETRAIT = 0.007                                 # de l'affiche, derrière l'avant du cadre
BISEAU = 0.003                                  # règle 19


def tableau(nom, o, droite, sortie, hauteur, place, col):
    """Quatre montants et l'affiche, en retrait. Origine contre le mur, au centre."""
    px, py, pl, ph = place
    b, a = hauteur / 2, hauteur * pl / ph / 2
    A, B = a + PROFIL, b + PROFIL

    def boite(u0, u1, v0, v1):
        coins = [droite * u + sortie * w + AXE_Z * v
                 for u in (u0, u1) for w in (0.0, EPAISSEUR) for v in (v0, v1)]
        return tuple((r6(min(c[i] for c in coins)), r6(max(c[i] for c in coins)))
                     for i in range(3))

    zero = Vector((0, 0, 0))
    pieces = [pave(boite(*m), zero, index_mat=CADRE, biseau=BISEAU, segments=1)
              for m in ((-A, -a, -B, B), (a, A, -B, B), (-a, a, b, B), (-a, a, -B, -b))]
    fond = nouveau()
    coins = [fond.verts.new(tuple(r6(c) for c in droite * u + AXE_Z * v
                                  + sortie * (EPAISSEUR - RETRAIT)))
             for u, v in ((-a, -b), (a, -b), (a, b), (-a, b))]
    fond.faces.new(coins).material_index = AFFICHE
    pieces.append(fond)
    obj = assembler(nom, pieces, o, CLES, col)

    # Carte de rendu de l'affiche : sa place dans l'image commune (v vers le haut).
    me = obj.data
    carte = me.uv_layers["UVMap"]
    (l, h), n = IMAGE, 0
    for face in me.polygons:
        if face.material_index != AFFICHE:
            continue
        n += 1
        if face.normal.dot(sortie) < 0.999:
            raise RuntimeError(f"ERREUR : l'affiche de {nom} tourne le dos à la pièce")
        for i in face.loop_indices:
            co = me.vertices[me.loops[i].vertex_index].co
            u, v = co.dot(droite) / (2 * a) + 0.5, co.z / (2 * b) + 0.5
            carte.uv[i].vector = ((px + u * pl) / l, 1 - (py + (1 - v) * ph) / h)
    if n != 1:
        raise RuntimeError(f"ERREUR : {n} faces d'affiche dans {nom}")
    return obj


def main():
    blend = ASSETS / "blend" / "a16_tableaux.blend"
    ouvrir_blend(blend)
    dessiner_affiches(AFFICHES)
    decor = collection("DECOR")
    col = collection_propre("A16_TABLEAUX", decor)
    for donnees in TABLEAUX:
        obj = tableau(*donnees, col)
        texturer(bpy.data.materials["mat_affiches"], AFFICHES)
        extras(obj, pf_asset=ETAPE)
        uv_bake(obj)
        bpy.context.view_layer.update()
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        boite = [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]
        print(f"  {obj.name} : {triangles_objet(obj)} triangles, {primitives(obj)} primitives ; "
              + ", ".join(f"{a} {lo:.3f}..{hi:.3f}" for a, (lo, hi) in zip("xyz", boite)))
        if any(lo < -1e-6 or hi > m + 1e-6 for (lo, hi), m in zip(boite, (3.6, 3.6, 2.6))):
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")
    verifier_budget(col, BUDGET, nom=ETAPE)
    if tuple(bpy.data.images[AFFICHES.name].size) != IMAGE:
        raise RuntimeError("ERREUR : affiches.png n'a pas la taille attendue")

    contexte = importer_contexte(CONTEXTE)
    apercu(ASSETS / "apercus" / "a16.png", [col, contexte])
    print(f"Doublons .001 : {doublons() or 'aucun'}")
    exporter_glb(ASSETS / "export" / "a16.glb", [decor])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
