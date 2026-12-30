"""A18 : néon « LOÏC » sur le mur gauche, au-dessus de la bibliothèque (règle 41).

`deco_neon` : quatre lettres et le tréma, chacun d'un tube continu fermé aux deux bouts, à
2 cm du mur, tenus par de petites attaches. Un seul matériau, `mat_neon`. Décor fixe : ni
`pf_section`, ni `pf_anim`. Éteint le jour, allumé la nuit : son émission et les lumières
`lum_neon_*` sont réglées dans a14_eclairage.py.
Place : entre le lampion gauche et le tableau blanc, au-dessus du vase, sous le liseré ; le
script le vérifie. Lettres tracées par le code, sans police.
L'aperçu montre aussi A01 à A13, A15 et A16. Commandes de lancement : voir assets-3d/README.md.
"""

import sys
from math import cos, pi, sin
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True  # pas de __pycache__ dans le dépôt
sys.path.insert(0, str(ASSETS / "scripts" / "lib"))

import bpy
from mathutils import Vector

from apercu import apercu, importer_contexte
from export import exporter_glb
from outils import (assembler, collection, collection_propre, doublons, extras, lisser,
                    nouveau, ouvrir_blend, primitives, r6, tour, triangles_objet, uv_bake,
                    verifier_budget)

ETAPE = "A18"
BUDGET = 4000                                   # règle 8 (table des budgets)
TRIANGLES_MAX = 2000                            # du néon seul
CONTEXTE = [ASSETS / "export" / f"a{n:02d}.glb" for n in (*range(1, 14), 15, 16)]
AXE_X, AXE_Y, AXE_Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# Repère d'une lettre : u vers la droite (y de la pièce), v vers le haut.
RAYON = 0.010
ECART = 0.020                                   # du mur au tube
AXE = ECART + RAYON                             # du mur à l'axe du tube
COTES = 6
BAS = 2.315                                     # z du bas des lettres
MILIEU_Y = 1.090                                # milieu du mot
CAPITALE = 0.165                                # hauteur d'une lettre, sans le tréma
LARGEUR_L, LARGEUR_O, LARGEUR_C = 0.105, 0.175, 0.155
ENTRE = 0.052                                   # entre deux lettres
COUDE = 0.018                                   # rayon du coude du L
PAS_O, PAS_C, PAS_COUDE = 28, 20, 5
OUVERTURE_C = 48                                # degrés, de chaque côté de l'horizontale
TREMA = (0.026, 0.030, 0.006)                   # demi-écart, au-dessus de la lettre, longueur
ATTACHE_R, ATTACHE_COTES = 0.0025, 5

# Place libre : lampion gauche (y jusqu'à 0,485), tableau blanc (dès y = 1,700), vase (z
# jusqu'à 2,245), liseré (dès z = 2,580).
LIBRE_Y, LIBRE_Z = (0.485, 1.700), (2.245, 2.580)
HAUTEUR = (0.16, 0.22)                          # permise, tréma compris


def lettres():
    """Tracés de l'axe des tubes : (nom, points (u, v), fermé, attaches (u, v))."""
    r = RAYON
    haut, milieu = CAPITALE - r, CAPITALE / 2
    traces = []

    # L : un trait, un coude, un trait.
    u0, u1 = r, LARGEUR_L - r
    coude = [(u0 + COUDE * (1 - cos(a)), r + COUDE * (1 - sin(a)))
             for a in (pi / 2 * k / PAS_COUDE for k in range(PAS_COUDE + 1))]
    traces.append(("L", [(u0, haut), *coude, (u1, r)], False, [(u0, 0.125), (0.080, r)]))
    u = LARGEUR_L + ENTRE

    a, b = LARGEUR_O / 2 - r, milieu - r
    c = u + LARGEUR_O / 2
    traces.append(("O", [(c + a * cos(t), milieu + b * sin(t))
                         for t in (2 * pi * k / PAS_O for k in range(PAS_O))], True,
                   [(c - a, milieu), (c + a, milieu)]))
    u += LARGEUR_O + ENTRE

    c = u + r
    traces.append(("I", [(c, r), (c, haut)], False, [(c, 0.080)]))
    ecart, dessus, longueur = TREMA
    for nom, s in (("tréma gauche", -1), ("tréma droit", 1)):
        v = CAPITALE + dessus
        traces.append((nom, [(c + s * ecart, v), (c + s * ecart, v + longueur)], False,
                       [(c + s * ecart, v + longueur / 2)]))
    u += 2 * r + ENTRE

    a = LARGEUR_C / 2 - r
    c = u + LARGEUR_C / 2
    debut = OUVERTURE_C * pi / 180
    traces.append(("C", [(c + a * cos(t), milieu + b * sin(t))
                         for t in (debut + (2 * pi - 2 * debut) * k / PAS_C
                                   for k in range(PAS_C + 1))], False,
                   [(c, haut), (c, r)]))
    return traces, u + LARGEUR_C


def tube(bm, points, ferme):
    """Tube de COTES côtés le long d'une ligne du plan x = AXE, bouts arrondis."""
    P = [Vector((AXE, *p)) for p in points]
    n = len(P)

    def anneau(p, t, rayon):
        travers = t.cross(AXE_X)
        return [bm.verts.new(tuple(r6(c) for c in p + (AXE_X * cos(a) + travers * sin(a)) * rayon))
                for a in (2 * pi * (k + 0.5) / COTES for k in range(COTES))]

    anneaux = []
    for k, p in enumerate(P):
        avant = P[k - 1] if k or ferme else p
        apres = P[(k + 1) % n] if k < n - 1 or ferme else p
        t1, t2 = (p - avant).normalized(), (apres - p).normalized()
        anneaux.append(anneau(p, (t1 + t2).normalized(), RAYON))
    if not ferme:
        for bout, voisin, place in ((P[0], P[1], 0), (P[-1], P[-2], n)):
            dehors = (bout - voisin).normalized()
            t = -dehors if place == 0 else dehors
            petit = anneau(bout + dehors * (RAYON * 0.6), t, RAYON * 0.7)
            pointe = [bm.verts.new(tuple(r6(c) for c in bout + dehors * (RAYON * 0.95)))]
            anneaux = [pointe, petit, *anneaux] if place == 0 else [*anneaux, petit, pointe]
    paires = list(zip(anneaux, anneaux[1:] + (anneaux[:1] if ferme else [])))
    for a, b in paires:
        for k in range(COTES):
            m = (k + 1) % COTES
            if len(a) == 1:
                bm.faces.new((a[0], b[m], b[k]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[m], b[0]))
            else:
                bm.faces.new((a[k], a[m], b[m], b[k]))


def neon(col):
    """Le mot entier en un seul maillage ; origine contre le mur, au milieu du bas."""
    traces, largeur = lettres()
    o = Vector((0.0, MILIEU_Y, BAS))
    bm = nouveau()
    for nom, points, ferme, attaches in traces:
        decales = [(u - largeur / 2, v) for u, v in points]
        tube(bm, decales, ferme)
        for u, v in attaches:                   # du mur au milieu du tube, ouvertes aux bouts
            tour(bm, ((ATTACHE_R, 0.0), (ATTACHE_R, AXE)), ATTACHE_COTES,
                 Vector((0.0, u - largeur / 2, v)), AXE_X, AXE_Z, 0, Vector((0, 0, 0)))
    bm.normal_update()
    lisser(bm, 75.0)
    return assembler("deco_neon", [bm], o, ["neon"], col)


def verifier(obj):
    """Place, hauteur, distance au mur, un seul matériau, normales vers l'extérieur."""
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    (x0, x1), (y0, y1), (z0, z1) = ((min(p[i] for p in pts), max(p[i] for p in pts))
                                    for i in range(3))
    n = triangles_objet(obj)
    print(f"  {obj.name} : {n} triangles, {primitives(obj)} primitive ; x {x0:.4f}..{x1:.4f}, "
          f"y {y0:.4f}..{y1:.4f}, z {z0:.4f}..{z1:.4f} ; hauteur {z1 - z0:.4f} m, à "
          f"{y0 - LIBRE_Y[0]:.3f} m du lampion, {LIBRE_Y[1] - y1:.3f} m du tableau blanc, "
          f"{z0 - LIBRE_Z[0]:.3f} m du vase et {LIBRE_Z[1] - z1:.3f} m du liseré")
    if not (LIBRE_Y[0] < y0 and y1 < LIBRE_Y[1] and LIBRE_Z[0] < z0 and z1 < LIBRE_Z[1]):
        raise RuntimeError("ERREUR : le néon sort de la place libre")
    if not HAUTEUR[0] <= z1 - z0 <= HAUTEUR[1]:
        raise RuntimeError(f"ERREUR : hauteur du néon hors de {HAUTEUR}")
    if n > TRIANGLES_MAX or primitives(obj) != 1:
        raise RuntimeError("ERREUR : trop de triangles ou de matériaux")
    # Volume signé positif : les faces regardent dehors.
    volume = sum(a.dot(b.cross(c)) for f in obj.data.polygons
                 for a, b, c in [[obj.data.vertices[i].co for i in f.vertices[:3]]]) / 6
    volume += sum(a.dot(b.cross(c)) for f in obj.data.polygons if len(f.vertices) == 4
                  for a, b, c in [[obj.data.vertices[f.vertices[i]].co for i in (0, 2, 3)]]) / 6
    if volume <= 0:
        raise RuntimeError("ERREUR : les faces du néon sont à l'envers")


def main():
    blend = ASSETS / "blend" / "a18_neon.blend"
    ouvrir_blend(blend)
    decor = collection("DECOR")
    col = collection_propre("A18_NEON", decor)
    obj = neon(col)
    extras(obj, pf_asset=ETAPE)
    uv_bake(obj)
    verifier(obj)
    verifier_budget(col, BUDGET, nom=ETAPE)

    contexte = importer_contexte(CONTEXTE)
    apercu(ASSETS / "apercus" / "a18.png", [col, contexte])
    print(f"Doublons .001 : {doublons() or 'aucun'}")
    exporter_glb(ASSETS / "export" / "a18.glb", [decor])
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))


main()
