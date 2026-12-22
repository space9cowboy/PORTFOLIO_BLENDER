"""A15 : deux lampions japonais, un au bout de chaque mur (demande de Loïc pendant A14).

- `deco_lampion_gauche` : mur gauche, au-dessus de la grande plante ; « 奇想天外 » (une idée
  qui sort de l'ordinaire) ;
- `deco_lampion_droit` : mur droit, à droite de la fenêtre ; « 共存共栄 » (vivre et prospérer
  ensemble).
Corps en papier (`papier`, règle 37) cerclé de fines baguettes (`noyer`), coiffes, potence
et écriture en `ecran`. Décor fixe : ni `pf_section`, ni `pf_anim`. Éteints le jour, allumés
la nuit : leur lumière (`lum_lampion_*`) est réglée dans a14_eclairage.py.

L'écriture est en relief, posée sur le papier et tournée vers la caméra. Ses contours
viennent de Noto Sans CJK, police libre (licence OFL) livrée avec Blender : rien à installer.
L'aperçu montre aussi A01 à A13. Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, sin
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bmesh
import bpy
from mathutils import Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (assembler, collection, collection_propre, doublons, extras, lisser,
                    nouveau, ordonner, ouvrir_blend, primitives, r6, tour, triangles_objet,
                    uv_bake, verifier_budget)

ETAPE = "A15"
BUDGET = 5000                                   # règle 8 (table des budgets)
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in range(1, 14)]
CLES = ["papier", "noyer", "ecran"]
PAPIER, NOYER, ECRAN = range(3)
AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# Nom, centre du corps, direction du mur vers la pièce, point du mur, texte.
LAMPIONS = (
    ("deco_lampion_gauche", Vector((0.19, 0.36, 2.28)), AXE_X, "奇想天外"),
    ("deco_lampion_droit", Vector((3.24, 3.41, 2.28)), -AXE_Y, "共存共栄"),
)
ECART_MUR = 0.19                                # de l'axe du lampion au mur
COTES = 32
RAYON = 0.125                                   # au milieu du corps
RAYON_BOUT = 0.070
HAUTEUR = 0.34                                  # corps seul, sans les coiffes
RONDEUR = 2.4                                   # 2 : ellipse ; plus : flancs plus droits
BAGUETTES = 9
BAGUETTE = 0.004                                # hauteur d'une baguette
COIFFE = ((0.072, -0.004), (0.074, 0.0), (0.074, 0.014), (0.070, 0.018),
          (0.0, 0.018))                         # ouverte du côté du corps
POTENCE_Z = 0.245                               # du centre du corps à l'axe du bras
POTENCE_RAYON = 0.006
ROSACE = ((0.030, 0.0), (0.030, 0.007), (0.026, 0.010), (0.0, 0.010))

# --- Écriture ---------------------------------------------------------------------------
POLICE = "Noto Sans CJK Regular.woff2"
SIGNE = 0.060                                   # hauteur du plus haut signe d'un texte
PAS_SIGNE = 0.064
TOURNE = -pi / 4                                # vers la caméra (x > 3,6, y < 0)
RELIEF = 0.0025                                 # au-dessus du papier
MAILLE = 0.016                                  # découpe, pour suivre l'arrondi du papier


def rayon(h):
    """Rayon du papier à la hauteur h, comptée depuis le centre du corps."""
    bout = (1 - (RAYON_BOUT / RAYON) ** RONDEUR) ** (1 / RONDEUR)
    t = min(1.0, abs(h) / (HAUTEUR / 2)) * bout
    return RAYON * (1 - t ** RONDEUR) ** (1 / RONDEUR)


def corps(centre, o):
    """Papier en bandes et baguettes, d'une seule surface de révolution."""
    pas = HAUTEUR / (BAGUETTES + 1)
    hauteurs, idx = [-HAUTEUR / 2], []
    for k in range(1, BAGUETTES + 1):
        z = -HAUTEUR / 2 + k * pas
        hauteurs += [z - BAGUETTE / 2, z + BAGUETTE / 2]
        idx += [PAPIER, NOYER]
    hauteurs.append(HAUTEUR / 2)
    idx.append(PAPIER)
    bm = nouveau()
    tour(bm, [(rayon(h), h) for h in hauteurs], COTES, centre, AXE_Z, AXE_X, idx, o)
    lisser(bm, 50.0)
    return bm


def ferrures(centre, sortie, o):
    """Deux coiffes, la potence et sa rosace contre le mur."""
    bm = nouveau()
    tour(bm, COIFFE, COTES, centre + AXE_Z * (HAUTEUR / 2), AXE_Z, AXE_X, ECRAN, o)
    tour(bm, [(r, -h) for r, h in reversed(COIFFE)], COTES, centre - AXE_Z * (HAUTEUR / 2),
         AXE_Z, AXE_X, ECRAN, o)
    mur = centre - sortie * ECART_MUR + AXE_Z * POTENCE_Z
    r, bout = POTENCE_RAYON, ECART_MUR + 0.016
    tour(bm, ROSACE, 16, mur, sortie, AXE_Z, ECRAN, o)
    tour(bm, ((r, 0.010), (r, bout), (0.0, bout)), 8, mur, sortie, AXE_Z, ECRAN, o)
    bas = HAUTEUR / 2 + COIFFE[-1][1]
    tour(bm, ((r * 0.7, bas), (r * 0.7, POTENCE_Z)), 8, centre, AXE_Z, AXE_X, ECRAN, o)
    lisser(bm, 40.0)
    return bm


def signe(lettre):
    """Un signe à plat, centré, pour un corps de police de 1 m : x à droite, y en haut."""
    chemin = Path(bpy.utils.system_resource("DATAFILES")) / "fonts" / POLICE
    police = bpy.data.fonts.load(str(chemin), check_existing=True)
    courbe = bpy.data.curves.new("a15_signe", "FONT")
    courbe.body = lettre
    courbe.font = police
    courbe.size = 1.0
    courbe.resolution_u = 1
    courbe.fill_mode = "FRONT"
    courbe.offset = 0.010                       # traits un peu plus gras, comme au pinceau
    obj = bpy.data.objects.new("a15_signe", courbe)
    bpy.context.scene.collection.objects.link(obj)
    evalue = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    maillage = evalue.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(maillage)
    evalue.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(courbe)
    if not bm.faces:
        raise RuntimeError(f"ERREUR : signe « {lettre} » absent de la police")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.02, verts=bm.verts, edges=bm.edges)
    milieu = [(min(v.co[i] for v in bm.verts) + max(v.co[i] for v in bm.verts)) / 2
              for i in (0, 1)]
    for v in bm.verts:
        v.co = (v.co.x - milieu[0], v.co.y - milieu[1], 0.0)
    return bm


def mailler(bm):
    """Découpe un signe en mailles, pour qu'il suive l'arrondi du papier."""
    for axe in (0, 1):
        for k in range(-3, 4):
            plan = Vector((0, 0, 0))
            plan[axe] = k * MAILLE
            normale = Vector((0, 0, 0))
            normale[axe] = 1.0
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=1e-5,
                                   plane_co=plan, plane_no=normale)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm


def ecriture(texte, centre, o):
    """Texte de haut en bas, enroulé sur le papier. Vu de dehors, l'angle croît à droite."""
    neuf = nouveau()
    signes = [signe(lettre) for lettre in texte]
    echelle = SIGNE / max(2 * v.co.y for bm in signes for v in bm.verts)
    print(f"  Écriture {texte} : échelle {echelle:.4f}")
    for k, bm in enumerate(signes):
        for v in bm.verts:
            v.co *= echelle
        mailler(bm)
        z = ((len(texte) - 1) / 2 - k) * PAS_SIGNE
        sommets = {}
        for v in bm.verts:
            h = z + v.co.y
            r = rayon(h) + RELIEF
            a = TOURNE + v.co.x / RAYON
            p = centre + Vector((cos(a) * r, sin(a) * r, h)) - o
            sommets[v] = neuf.verts.new(tuple(r6(c) for c in p))
        for f in bm.faces:
            vs = list(f.verts) if f.normal.z > 0 else list(reversed(f.verts))
            neuf.faces.new([sommets[v] for v in vs]).material_index = ECRAN
        bm.free()
    lisser(neuf, 50.0)
    return ordonner(neuf)


def lampion(nom, centre, sortie, texte, col):
    """Origine contre le mur, derrière le centre du corps."""
    o = centre - sortie * ECART_MUR
    pieces = [corps(centre, o), ferrures(centre, sortie, o), ecriture(texte, centre, o)]
    return assembler(nom, pieces, o, CLES, col)


def main():
    blend = ASSETS / "blend" / "a15_lampions.blend"
    ouvrir_blend(blend)
    decor = collection("DECOR")
    col = collection_propre("A15_LAMPIONS", decor)
    for donnees in LAMPIONS:
        obj = lampion(*donnees, col)
        bpy.context.view_layer.update()         # oublie les signes supprimés
        extras(obj, pf_asset=ETAPE)
        uv_bake(obj)
        pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
        boite = [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]
        print(f"  {obj.name} : {triangles_objet(obj)} triangles, {primitives(obj)} primitives ; "
              + ", ".join(f"{a} {lo:.3f}..{hi:.3f}" for a, (lo, hi) in zip("xyz", boite)))
        if any(lo < -1e-6 or hi > m + 1e-6 for (lo, hi), m in zip(boite, (3.6, 3.6, 2.6))):
            raise RuntimeError(f"ERREUR : {obj.name} sort de la pièce")
    verifier_budget(col, BUDGET, nom=ETAPE)

    contexte = importer_contexte(CONTEXTE)
    apercu(ASSETS / "apercus" / "a15.png", [col, contexte])
    print(f"Doublons .001 : {doublons() or 'aucun'}")
    exporter_glb(ASSETS / "export" / "a15.glb", [decor])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
