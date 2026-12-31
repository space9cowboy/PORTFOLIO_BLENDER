"""A01 : structure de la pièce (dalle, parquet, deux murs et liseré lumineux).

Tous les assets suivants sont posés dessus. Repère et dimensions : règle 17.
Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Matrix, Vector

from apercu import apercu
from export import exporter_glb
from materiaux import materiau
from outils import (boite, collection, collection_propre, extras, objet_maillage,
                    ouvrir_blend, uv_bake, verifier_budget)

ETAPE = "A01"
BUDGET = 6000
EMISSION_LISERE = 0.1  # au-delà, la couleur sature vers le jaune (décision de Loïc en A01)

COTE, EP_MUR = 3.6, 0.1
COTE_DALLE = COTE + EP_MUR           # la dalle passe sous les murs
BAS_DALLE, BAS_PARQUET = -0.12, -0.02
HAUT_MUR, HAUT_LISERE = 2.58, 2.60
FENETRE_X, FENETRE_Z = (1.5, 2.9), (0.9, 2.2)  # ouverture ; la fenêtre vient en A02

RANGEES = 20
LARGEUR_LAME, LONGUEUR_LAME = COTE_DALLE / RANGEES, 1.2
DECALAGE_LAME, RANGEES_MOTIF = 0.4, 3
BISEAU_LAME = 0.003  # plus fin que sur les meubles (règle 6) : décision de Loïc en A01


def uv_a_plat(bm):
    """Remplit `UVMap` : chaque face est projetée selon son axe dominant, en mètres."""
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for face in bm.faces:
        # L'arrondi départage toujours de la même façon les biseaux à 45°.
        axe = max(range(3), key=lambda a: round(abs(face.normal[a]), 3))
        for boucle in face.loops:
            co = boucle.vert.co
            boucle[uv].uv = (co[(axe + 1) % 3], co[(axe + 2) % 3])


def volume(nom, xs, ys, zs, cle, col, vide=None):
    """Volume d'un seul tenant découpé selon la grille `xs`, `ys`, `zs`.

    `vide(i, j, k)` indique les cases à laisser vides. Seules les faces entre une case
    pleine et le vide sont créées : pas de face interne, et une embrasure propre.
    """
    grille = (xs, ys, zs)
    cases = {(i, j, k) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
             for k in range(len(zs) - 1) if not (vide and vide(i, j, k))}
    origine = Vector(((xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2, zs[0]))

    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    sommets = {}

    def sommet(indices):
        if indices not in sommets:
            point = Vector(g[n] for g, n in zip(grille, indices))
            sommets[indices] = bm.verts.new(point - origine)
        return sommets[indices]

    for case in sorted(cases):
        for axe in range(3):
            b, c = (axe + 1) % 3, (axe + 2) % 3
            for cote in (0, 1):
                voisine = list(case)
                voisine[axe] += 1 if cote else -1
                if tuple(voisine) in cases:
                    continue
                coins = []
                for db, dc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    coin = list(case)
                    coin[axe] += cote
                    coin[b] += db
                    coin[c] += dc
                    coins.append(sommet(tuple(coin)))
                # L'ordre des coins donne une normale vers l'extérieur.
                bm.faces.new(coins if cote else coins[::-1])
    uv_a_plat(bm)
    return objet_maillage(nom, bm, origine, cle, col)


def coupes_rangee(rangee):
    """Abscisses des joints d'une rangée de lames, bords de la dalle compris."""
    decalage = (rangee % RANGEES_MOTIF) * DECALAGE_LAME
    coupes = [0.0, decalage] if decalage else [0.0]
    while coupes[-1] + LONGUEUR_LAME < COTE_DALLE:
        coupes.append(coupes[-1] + LONGUEUR_LAME)
    return [x - EP_MUR for x in (*coupes, COTE_DALLE)]


def parquet(col):
    """Lames parallèles à l'axe X, en quinconce ; une boîte séparée par lame.

    Le biseau est taillé ici et non par le modificateur Bevel : celui-ci interpole les UV
    avec un bruit de 6e-8 qui change à chaque lancement, donc un .glb jamais identique.
    """
    origine = Vector((COTE - COTE_DALLE / 2, COTE_DALLE / 2, BAS_PARQUET))
    epaisseur = -BAS_PARQUET
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    lames = 0
    for rangee in range(RANGEES):
        y = (rangee + 0.5) * LARGEUR_LAME
        coupes = coupes_rangee(rangee)
        for x0, x1 in zip(coupes, coupes[1:]):
            centre = Vector(((x0 + x1) / 2, y, BAS_PARQUET + epaisseur / 2)) - origine
            taille = Matrix.Diagonal((x1 - x0, LARGEUR_LAME, epaisseur, 1.0))
            bmesh.ops.create_cube(bm, size=1.0,
                                  matrix=Matrix.Translation(centre) @ taille)
            lames += 1
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=BISEAU_LAME, offset_type="OFFSET",
                    segments=1, affect="EDGES")
    uv_a_plat(bm)
    objet_maillage("sol_parquet", bm, origine, "parquet", col)
    print(f"Lames de parquet : {lames}")


def murs(col):
    """Deux murs, l'ouverture de la fenêtre et le liseré lumineux au sommet."""
    boite("mur_gauche", (EP_MUR, COTE, HAUT_MUR), (-EP_MUR / 2, COTE / 2, 0),
          "mur_lumiere", col=col)
    # Le mur droit dépasse de l'épaisseur du mur gauche pour fermer l'angle.
    volume("mur_droit", (-EP_MUR, *FENETRE_X, COTE), (COTE, COTE_DALLE),
           (0.0, *FENETRE_Z, HAUT_MUR), "mur_lumiere", col,
           vide=lambda i, j, k: (i, k) == (1, 1))
    # Un seul liseré en L : la case vide est l'intérieur de la pièce.
    volume("mur_lisere", (-EP_MUR, 0.0, COTE), (0.0, COTE, COTE_DALLE),
           (HAUT_MUR, HAUT_LISERE), "lisere", col,
           vide=lambda i, j, k: (i, j) == (1, 0))
    materiau("lisere", emission=EMISSION_LISERE)     # éteint la nuit (règle 35, A18b)


def main():
    blend = ASSETS / "blend" / "a01_piece.blend"
    ouvrir_blend(blend)

    piece = collection("PIECE")
    structure = collection_propre("A01_PIECE", piece)

    boite("sol_dalle", (COTE_DALLE, COTE_DALLE, BAS_PARQUET - BAS_DALLE),
          (COTE - COTE_DALLE / 2, COTE_DALLE / 2, BAS_DALLE), "parquet", col=structure)
    parquet(structure)
    murs(structure)

    for obj in structure.all_objects:
        extras(obj, pf_asset=ETAPE)
        uv_bake(obj)

    verifier_budget(structure, BUDGET)

    apercu(ASSETS / "apercus" / "a01.png", structure)

    print(f"Objets : {len(bpy.data.objects)} (dont {len(structure.all_objects)} dans A01_PIECE)")
    print(f"Maillages : {len(bpy.data.meshes)}")
    print(f"Matériaux : {len(bpy.data.materials)}")
    doublons = [d.name for bloc in (bpy.data.objects, bpy.data.meshes, bpy.data.materials)
                for d in bloc if d.name[-4:-3] == "." and d.name[-3:].isdigit()]
    print(f"Doublons .001 : {doublons or 'aucun'}")

    exporter_glb(ASSETS / "export" / "a01.glb", [piece])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
