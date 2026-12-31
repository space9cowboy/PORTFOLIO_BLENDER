"""A16 : l'affiche encadrée du pin et, depuis A18, les deux pochettes du mur droit.

- `deco_tableau_pin` : mur gauche, entre l'angle avant et la bibliothèque. Cadre en `ecran`,
  affiche en `affiches` ; le format du cadre suit celui de l'affiche ;
- `deco_pochette_countryside` et `deco_pochette_oceanside` : mur droit, côte à côte sous le
  tableau de liège, à la place de l'affiche de la montagne (retirée en A18). Objets mobiles
  (`pf_anim = "pochette"`, règle 42), sans `pf_section` ; chacune est posée sur un tasseau en
  noyer, `deco_tasseau_countryside` et `deco_tasseau_oceanside`, décor fixe.
L'image commune, textures/affiches.png, est dessinée par lib/affiches.py (règle 39).
L'aperçu montre aussi A01 à A13 et A15. Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
from mathutils import Vector

from affiches import IMAGE, PIN, dessiner_affiches
from apercu import apercu, importer_contexte
from export import exporter_glb
from materiaux import AFFICHES, texturer
from outils import (assembler, collection, collection_propre, doublons, extras, nouveau,
                    ordonner, ouvrir_blend, pave, primitives, r6, triangles_objet, uv_bake,
                    verifier_budget)
from pochettes import CENTRE_DU_DOS, COTE, carte_d_image, pochette

ETAPE = "A16"
BUDGET = 500                                    # règle 8 (table des budgets)
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in (*range(1, 14), 15)]
CLES = ["ecran", "affiches"]                    # du tableau
CADRE, AFFICHE = range(2)
AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# Nom, milieu du cadre contre le mur, droite du tableau vu de face, vers la pièce, hauteur de
# l'affiche (m), place de l'affiche dans l'image.
TABLEAU = ("deco_tableau_pin", Vector((0.0, 0.385, 1.46)), AXE_Y, AXE_X, 0.69, PIN)
PROFIL = 0.018                                  # largeur d'un montant
EPAISSEUR = 0.022
RETRAIT = 0.007                                 # de l'affiche, derrière l'avant du cadre
BISEAU = 0.003                                  # règle 19

# --- Pochettes du mur droit, sous le liège (x de 0,514 à 1,314, bas en z = 1,40) ----------
POCHETTES = (("countryside", 0.734), ("oceanside", 1.094))      # morceau, milieu en x
POCHETTE_BAS = 0.985                            # dessus des tasseaux
POCHETTE_EP = 0.010
JEU_MUR = 0.002                                 # du dos au mur
TASSEAU = (0.20, 0.024, 0.018)                  # largeur, saillie, hauteur
LIBRE = ((0.408, 1.420), (0.864, 1.400))        # entre pilier et appui, entre robot et liège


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

    # Carte de rendu de l'affiche : sa place dans l'image commune.
    def place_affiche(face):
        if face.material_index != AFFICHE:
            return None
        if face.normal.dot(sortie) < 0.999:
            raise RuntimeError(f"ERREUR : l'affiche de {nom} tourne le dos à la pièce")
        return place

    n = carte_d_image(obj, place_affiche, droite, (-a, -b), (2 * a, 2 * b))
    if n != 1:
        raise RuntimeError(f"ERREUR : {n} faces d'affiche dans {nom}")
    texturer(bpy.data.materials["mat_affiches"], AFFICHES)
    return obj


def pochettes_du_mur(col):
    """Deux pochettes posées sur leur tasseau. Origines : centre du dos ; mur, sous la
    pochette, pour le tasseau."""
    objets = []
    for morceau, x in POCHETTES:
        nom = morceau.replace("-", "_")
        obj = pochette(f"deco_pochette_{nom}", morceau, POCHETTE_EP, CENTRE_DU_DOS, col)
        obj.location = (x, r6(3.6 - JEU_MUR), r6(POCHETTE_BAS + COTE / 2))
        l, p, h = TASSEAU
        o = Vector((x, 3.6, POCHETTE_BAS))
        barre = pave(((r6(x - l / 2), r6(x + l / 2)), (r6(3.6 - p), 3.6),
                      (r6(POCHETTE_BAS - h), POCHETTE_BAS)), o, biseau=BISEAU, segments=1,
                     cachees=lambda c: c.y > 3.6)
        objets += [obj, assembler(f"deco_tasseau_{nom}", [ordonner(barre)], o, ["noyer"], col)]
        (x0, x1), (z0, z1) = LIBRE
        if not (x0 < x - COTE / 2 and x + COTE / 2 < x1
                and z0 < POCHETTE_BAS - h and POCHETTE_BAS + COTE < z1):
            raise RuntimeError(f"ERREUR : la pochette {morceau} sort de la place libre")
    return objets


def main():
    blend = ASSETS / "blend" / "a16_tableaux.blend"
    ouvrir_blend(blend)
    dessiner_affiches(AFFICHES)
    decor = collection("DECOR")
    col = collection_propre("A16_TABLEAUX", decor)
    for obj in [tableau(*TABLEAU, col), *pochettes_du_mur(col)]:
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
