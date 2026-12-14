"""Contrôle d'un .glb sans Blender : nœuds, extras et boîte englobante d'un objet.

Usage : python3 assets-3d/scripts/lib/lire_glb.py <fichier.glb> [noeud] [x y z]
Le nœud mesuré est `test_dalle` par défaut. Avec x y z (en mètres, Y vertical), sa boîte
doit avoir ces dimensions, à 0,001 près. Code de sortie 1 si un contrôle échoue.
"""

import json
import re
import struct
import sys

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


def boite_englobante(gltf, noeud):
    """Boîte (mini, maxi) d'un nœud racine sans rotation, dans le repère du .glb."""
    if "rotation" in noeud or "matrix" in noeud:
        raise ValueError("nœud tourné : boîte englobante non calculée")
    prims = gltf["meshes"][noeud["mesh"]]["primitives"]
    acces = [gltf["accessors"][p["attributes"]["POSITION"]] for p in prims]
    t = noeud.get("translation", [0, 0, 0])
    e = noeud.get("scale", [1, 1, 1])
    mini = [min(a["min"][i] for a in acces) * e[i] + t[i] for i in range(3)]
    maxi = [max(a["max"][i] for a in acces) * e[i] + t[i] for i in range(3)]
    return mini, maxi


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

    noeud = next((n for n in noeuds if n["name"] == cible), None)
    if noeud is None:
        print(f"ERREUR : nœud « {cible} » absent de {chemin}")
        return 1
    mini, maxi = boite_englobante(gltf, noeud)
    dims = [b - a for a, b in zip(mini, maxi)]
    print(f"Boîte de {cible} :")
    for axe, a, b, d in zip("XYZ", mini, maxi, dims):
        print(f"  {axe} : de {a:.4f} à {b:.4f} (taille {d:.4f})")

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
