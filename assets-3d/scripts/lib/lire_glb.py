"""Contrôle d'un .glb sans Blender : nœuds, extras et boîte englobante d'un objet.

Usage : python3 assets-3d/scripts/lib/lire_glb.py <fichier.glb> [noeud] [x y z]
Le nœud mesuré est `test_dalle` par défaut. Avec x y z (en mètres, Y vertical), sa boîte
doit avoir ces dimensions, à 0,001 près. Code de sortie 1 si un contrôle échoue.

Les transformations des nœuds parents sont composées : la boîte et l'origine d'un nœud
sont données dans le repère de la scène. La hiérarchie (parent, origine et rotation
autour de la verticale de chaque nœud) est affichée après les contrôles de noms.
"""

import json
import math
import re
import struct
import sys
from array import array

# Caractères que le chargeur glTF de three.js remplace ou supprime dans les noms.
CARACTERES_MODIFIES = re.compile(r"[\s\[\].:/]")
NOM_ATTENDU = re.compile(r"[a-z0-9_]+")
TOLERANCE = 0.001


def lire_json(chemin):
    """Renvoie le bloc JSON d'un fichier glTF binaire (version 2)."""
    with open(chemin, "rb") as f:
        magie, version, _ = struct.unpack("<4sII", f.read(12))
        longueur, genre = struct.unpack("<I4s", f.read(8))
        if magie != b"glTF" or version != 2 or genre != b"JSON":
            raise ValueError(f"{chemin} n'est pas un .glb version 2")
        return json.loads(f.read(longueur))


def lire_binaire(chemin):
    """Renvoie le bloc binaire (BIN) d'un fichier glTF binaire, ou b"" s'il n'y en a pas."""
    with open(chemin, "rb") as f:
        f.read(12)
        longueur, _ = struct.unpack("<I4s", f.read(8))
        f.read(longueur)
        entete = f.read(8)
        if len(entete) < 8:
            return b""
        longueur, genre = struct.unpack("<I4s", entete)
        return f.read(longueur) if genre == b"BIN\0" else b""


def matrice_locale(noeud):
    """Matrice 4 x 4 (liste de lignes) du nœud : `matrix`, ou translation, rotation, échelle."""
    if "matrix" in noeud:
        m = noeud["matrix"]  # rangée par colonnes dans le glTF
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    tx, ty, tz = noeud.get("translation", [0, 0, 0])
    x, y, z, w = noeud.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = noeud.get("scale", [1, 1, 1])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
            [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
            [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
            [0, 0, 0, 1]]


def produit(a, b):
    """Produit de deux matrices 4 x 4."""
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def parents(gltf):
    """Index du parent de chaque nœud qui en a un."""
    return {e: i for i, n in enumerate(gltf["nodes"]) for e in n.get("children", [])}


def matrice_scene(gltf, index):
    """Matrice du nœud dans le repère de la scène : celles des parents sont composées."""
    peres = parents(gltf)
    m = matrice_locale(gltf["nodes"][index])
    while index in peres:
        index = peres[index]
        m = produit(matrice_locale(gltf["nodes"][index]), m)
    return m


def sans_rotation(m):
    """Vrai si la matrice n'a ni rotation ni cisaillement (seulement échelle et translation)."""
    return all(m[i][j] == 0 for i in range(3) for j in range(3) if i != j)


def positions(gltf, binaire, index_acces):
    """Sommets (x, y, z) d'un accesseur POSITION en flottants 32 bits."""
    acces = gltf["accessors"][index_acces]
    vue = gltf["bufferViews"][acces["bufferView"]]
    debut = vue.get("byteOffset", 0) + acces.get("byteOffset", 0)
    pas = vue.get("byteStride", 12)
    res = []
    for n in range(acces["count"]):
        valeurs = array("f")
        valeurs.frombytes(binaire[debut + n * pas: debut + n * pas + 12])
        if sys.byteorder != "little":
            valeurs.byteswap()
        res.append(tuple(valeurs))
    return res


def boite_englobante(gltf, noeud, binaire=b""):
    """Boîte (mini, maxi) d'un nœud, dans le repère de la scène (parents compris).

    Sans rotation, la boîte vient des min et max de l'accesseur, comme avant A03 ; avec
    une rotation, de tous les sommets, lus dans le bloc binaire.
    """
    index = gltf["nodes"].index(noeud)
    m = matrice_scene(gltf, index)
    prims = gltf["meshes"][noeud["mesh"]]["primitives"]
    acces = [gltf["accessors"][p["attributes"]["POSITION"]] for p in prims]
    if sans_rotation(m):
        e = [m[i][i] for i in range(3)]
        t = [m[i][3] for i in range(3)]
        mini = [min(a["min"][i] for a in acces) * e[i] + t[i] for i in range(3)]
        maxi = [max(a["max"][i] for a in acces) * e[i] + t[i] for i in range(3)]
        return mini, maxi
    if not binaire:
        raise ValueError("nœud tourné : bloc binaire nécessaire pour la boîte")
    points = [p for prim in prims
              for p in positions(gltf, binaire, prim["attributes"]["POSITION"])]
    monde = [[sum(m[i][k] * p[k] for k in range(3)) + m[i][3] for i in range(3)]
             for p in points]
    return ([min(q[i] for q in monde) for i in range(3)],
            [max(q[i] for q in monde) for i in range(3)])


def descendants(gltf, index):
    """Index du nœud et de tous ses descendants."""
    res = [index]
    for enfant in gltf["nodes"][index].get("children", []):
        res += descendants(gltf, enfant)
    return res


def boite_avec_enfants(gltf, index, binaire):
    """Boîte d'un nœud et de ses descendants à maillage, dans le repère de la scène."""
    boites = [boite_englobante(gltf, gltf["nodes"][i], binaire)
              for i in descendants(gltf, index) if "mesh" in gltf["nodes"][i]]
    return ([min(b[0][i] for b in boites) for i in range(3)],
            [max(b[1][i] for b in boites) for i in range(3)])


def coord(valeurs):
    """Triplet écrit à la française, 4 décimales : « (0,3500 ; 2,3000 ; 0,0000) »."""
    return "(" + " ; ".join(f"{v:.4f}".replace(".", ",").replace("-0,0000", "0,0000")
                            for v in valeurs) + ")"


def afficher_hierarchie(gltf):
    """Parent, origine (glTF Y vertical, puis Blender Z vertical) et rotation de chaque nœud."""
    noeuds = gltf["nodes"]
    peres = parents(gltf)
    print("Hiérarchie (repère de la scène) :")
    for i, n in enumerate(noeuds):
        m = matrice_scene(gltf, i)
        o = [m[0][3], m[1][3], m[2][3]]
        pere = noeuds[peres[i]]["name"] if i in peres else "(racine)"
        # Rotation autour de la verticale (Y du glTF) ; « autre » si elle penche.
        if abs(m[1][1] - 1) < 1e-6 and abs(m[0][1]) < 1e-6 and abs(m[2][1]) < 1e-6:
            rot = f"{math.degrees(math.atan2(m[0][2], m[0][0])):.2f}°".replace(".", ",")
        else:
            rot = "autre"
        print(f"  {n['name']:<28} parent : {pere:<24} origine glTF {coord(o)}"
              f" = Blender {coord((o[0], -o[2], o[1]))}, rotation verticale {rot}")


def nombre(valeur):
    """Nombre écrit à la française : 3.7 -> « 3,7 »."""
    return f"{valeur:g}".replace(".", ",")


def main():
    if len(sys.argv) not in (2, 3, 6):
        print(__doc__)
        return 1
    chemin = sys.argv[1]
    cible = sys.argv[2] if len(sys.argv) > 2 else "test_dalle"
    attendues = [float(v.replace(",", ".")) for v in sys.argv[3:6]]
    gltf = lire_json(chemin)
    binaire = lire_binaire(chemin)
    noeuds = gltf["nodes"]
    ok = True

    print(f"{len(noeuds)} nœuds")
    for n in noeuds:
        print(f"  {n['name']:<28} {json.dumps(n.get('extras', {}), ensure_ascii=False)}")

    print(f"Caméras : {len(gltf.get('cameras', []))}")
    lumieres = gltf.get("extensions", {}).get("KHR_lights_punctual", {}).get("lights", [])
    print(f"Lumières : {len(lumieres)}")
    ok &= not gltf.get("cameras") and not lumieres

    suspects = [n["name"] for n in noeuds
                if CARACTERES_MODIFIES.search(n["name"]) or not NOM_ATTENDU.fullmatch(n["name"])]
    print(f"Noms intacts : {'oui' if not suspects else 'NON ' + str(suspects)}")
    ok &= not suspects
    afficher_hierarchie(gltf)

    noeud = next((n for n in noeuds if n["name"] == cible), None)
    if noeud is None:
        print(f"ERREUR : nœud « {cible} » absent de {chemin}")
        return 1
    if "mesh" not in noeud:
        print(f"{cible} n'a pas de maillage : pas de boîte (origine ci-dessus)")
        return 0 if ok and not attendues else 1
    mini, maxi = boite_englobante(gltf, noeud, binaire)
    dims = [b - a for a, b in zip(mini, maxi)]
    print(f"Boîte de {cible} :")
    for axe, a, b, d in zip("XYZ", mini, maxi, dims):
        print(f"  {axe} : de {a:.4f} à {b:.4f} (taille {d:.4f})")
    if noeud.get("children"):
        mini_e, maxi_e = boite_avec_enfants(gltf, noeuds.index(noeud), binaire)
        print(f"Boîte de {cible} avec ses enfants :")
        for axe, a, b in zip("XYZ", mini_e, maxi_e):
            print(f"  {axe} : de {a:.4f} à {b:.4f} (taille {b - a:.4f})")

    if attendues:
        conforme = all(abs(d - v) < TOLERANCE for d, v in zip(dims, attendues))
        texte = " x ".join(nombre(v) for v in attendues)
        print(f"{cible} {texte} avec Y vertical : {'oui' if conforme else 'NON'}")
        ok &= conforme
    elif cible == "test_dalle":
        conforme = all(abs(d - v) < TOLERANCE for d, v in zip(dims, (3.7, 0.12, 3.7)))
        print(f"Dalle 3,7 x 0,12 x 3,7 avec Y vertical : {'oui' if conforme else 'NON'}")
        ok &= conforme
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
