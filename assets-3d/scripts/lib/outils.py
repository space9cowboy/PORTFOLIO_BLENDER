"""Outils communs : fichier, collections, maillages, extras, UV et budgets."""

from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from materiaux import materiau


def ouvrir_blend(chemin):
    """Ouvre le .blend de l'étape, ou le crée (vide) s'il n'existe pas."""
    chemin = Path(chemin).resolve()
    if bpy.data.filepath and Path(bpy.data.filepath).resolve() == chemin:
        return
    if chemin.exists():
        bpy.ops.wm.open_mainfile(filepath=str(chemin))
        return
    chemin.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(chemin))


def collection(nom, parent=None):
    """Renvoie la collection `nom`, créée si besoin sous `parent` (par défaut : la scène)."""
    parent = parent or bpy.context.scene.collection
    col = bpy.data.collections.get(nom) or bpy.data.collections.new(nom)
    if col.name not in parent.children:
        parent.children.link(col)
    return col


def collection_propre(nom, parent):
    """Crée la collection, ou vide seulement celle-ci (objets et données orphelines)."""
    col = collection(nom, parent)
    for obj in list(col.all_objects):
        donnees = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if donnees is not None and donnees.users == 0:
            bpy.data.batch_remove([donnees])
    for enfant in list(col.children_recursive):
        bpy.data.collections.remove(enfant)
    # Sans cette mise à jour, la couche de vue garde des entrées vides (None).
    bpy.context.view_layer.update()
    return col


def ajouter_objet(nom, donnees, position, col):
    """Crée un objet (vide si `donnees` est None) et refuse un nom déjà pris."""
    obj = bpy.data.objects.new(nom, donnees)
    if obj.name != nom:
        raise RuntimeError(f"ERREUR : le nom « {nom} » est déjà pris ({obj.name})")
    obj.location = position
    col.objects.link(obj)
    return obj


def objet_maillage(nom, bm, position, cle, col):
    """Transforme un bmesh en objet, avec le matériau de la clé ; libère le bmesh."""
    maillage = bpy.data.meshes.new(nom)
    bm.to_mesh(maillage)
    bm.free()
    maillage.materials.append(materiau(cle))
    return ajouter_objet(nom, maillage, position, col)


def boite(nom, dimensions, position, cle, biseau=0.0, col=None):
    """Boîte de `dimensions` (x, y, z) en mètres, origine au centre de la base.

    `position` est celle de l'origine ; `biseau` est la largeur du biseau (0 = aucun).
    `col` est la collection d'accueil (par défaut : la collection active).

    Le biseau passe ici par le modificateur Bevel : réservé à la scène d'essai d'A00,
    figée (règle 19). Les autres étapes taillent le biseau avec `biseauter`.
    """
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=True)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0.0, 0.0, 0.5))
    bmesh.ops.scale(bm, verts=bm.verts, vec=dimensions)
    obj = objet_maillage(nom, bm, position, cle, col or bpy.context.collection)
    if biseau > 0:
        mod = obj.modifiers.new("biseau", "BEVEL")
        mod.width = biseau
        mod.segments = 2
        mod.limit_method = "ANGLE"
    return obj


def uv_a_plat(bm):
    """Remplit `UVMap` : chaque face est projetée selon son axe dominant, en mètres.

    Même méthode que dans a01_piece.py.
    """
    uv = bm.loops.layers.uv.verify()
    bm.normal_update()
    for face in bm.faces:
        # L'arrondi départage toujours de la même façon les biseaux à 45°.
        axe = max(range(3), key=lambda a: round(abs(face.normal[a]), 3))
        for boucle in face.loops:
            co = boucle.vert.co
            boucle[uv].uv = (co[(axe + 1) % 3], co[(axe + 2) % 3])


def aretes_vives(bm, exclues=()):
    """Arêtes saillantes entre deux faces, dans l'ordre du bmesh.

    Sont écartées : les arêtes plates (faces coplanaires), les arêtes rentrantes, les
    bords ouverts et les arêtes d'une face de `exclues` (par exemple une face plaquée
    contre un mur, retirée ensuite).
    """
    bm.normal_update()
    exclues = set(exclues)
    vives = []
    for arete in bm.edges:
        if len(arete.link_faces) != 2:
            continue
        f1, f2 = arete.link_faces
        if f1 in exclues or f2 in exclues or f1.normal.dot(f2.normal) > 0.9999:
            continue
        # Saillante si la seconde face est derrière le plan de la première.
        ecart = f2.calc_center_median() - f1.calc_center_median()
        if ecart.dot(f1.normal) < -1e-6:
            vives.append(arete)
    return vives


def biseauter(bm, largeur, segments, aretes=None):
    """Taille le biseau dans la géométrie, puis recalcule `UVMap` (règle 19).

    `aretes` : arêtes à biseauter (par défaut, toutes les arêtes vives). Pas de
    modificateur Bevel : son bruit dans les UV change le .glb à chaque lancement.
    """
    if segments < 1 or segments > 2:
        raise ValueError(f"ERREUR : {segments} segments de biseau (1 ou 2, règle 19)")
    aretes = aretes_vives(bm) if aretes is None else list(aretes)
    # profile = 0,5 : arrondi régulier quand il y a 2 segments.
    bmesh.ops.bevel(bm, geom=aretes, offset=largeur, offset_type="OFFSET",
                    segments=segments, profile=0.5, affect="EDGES")
    uv_a_plat(bm)


def extras(obj, **props):
    """Pose des propriétés personnalisées, exportées comme extras glTF (règle 5)."""
    for cle, valeur in props.items():
        obj[cle] = valeur


def uv_bake(obj):
    """Ajoute ou refait la carte `uv_bake` (règle 7) ; `UVMap` reste la carte de rendu."""
    cartes = obj.data.uv_layers
    carte = cartes.get("uv_bake") or cartes.new(name="uv_bake")
    cartes.active = carte

    for autre in bpy.context.view_layer.objects:
        autre.select_set(autre == obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    # L'édition peut réallouer les cartes : on les relit par leur nom.
    obj.data.uv_layers.active = obj.data.uv_layers["UVMap"]
    obj.data.uv_layers["UVMap"].active_render = True


def triangles(col):
    """Nombre de triangles de la collection, modificateurs appliqués."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in col.all_objects:
        if obj.type != "MESH":
            continue
        evalue = obj.evaluated_get(depsgraph)
        maillage = evalue.to_mesh()
        maillage.calc_loop_triangles()
        total += len(maillage.loop_triangles)
        evalue.to_mesh_clear()
    return total


def verifier_budget(col, budget, nom=None):
    """Affiche le nombre de triangles et lève une erreur si le budget est dépassé (règle 8).

    `col` : une collection, ou une liste de collections dont les triangles sont
    additionnés (depuis A04). `nom` : nom affiché, par défaut celui de la collection
    (ou les noms de la liste, joints par « + »).
    """
    cols = list(col) if isinstance(col, (list, tuple)) else [col]
    n = sum(triangles(c) for c in cols)
    nom = nom or " + ".join(c.name for c in cols)
    print(f"Triangles {nom} : {n} / {budget}")
    if n > budget:
        raise RuntimeError(f"ERREUR : budget dépassé pour {nom} ({n} > {budget})")
    return n


# --- Ajouts d'A03 -----------------------------------------------------------------
# `cellules`, `toutes`, `faces_contre`, `retirer` et `doublons` reprennent les fonctions
# d'a02_pilier_fenetre.py, qui garde ses copies locales (A02 n'est pas modifié).

EPS_CONTACT = 1e-4


def toutes(grille):
    """Toutes les cellules d'une grille (xs, ys, zs)."""
    xs, ys, zs = grille
    return {(i, j, k) for i in range(len(xs) - 1) for j in range(len(ys) - 1)
            for k in range(len(zs) - 1)}


def cellules(bm, grille, pleines, origine, index_mat=0):
    """Ajoute les faces d'un volume fait de cellules pleines de la grille (xs, ys, zs).

    Pas de face entre deux cellules pleines, donc pas de face interne ; normales vers
    l'extérieur. Les sommets sont exprimés par rapport à `origine` (Vector).
    """
    sommets = {}

    def sommet(indices):
        if indices not in sommets:
            point = Vector(g[n] for g, n in zip(grille, indices))
            sommets[indices] = bm.verts.new(point - origine)
        return sommets[indices]

    for case in sorted(pleines):
        for axe in range(3):
            b, c = (axe + 1) % 3, (axe + 2) % 3
            for cote in (0, 1):
                voisine = list(case)
                voisine[axe] += 1 if cote else -1
                if tuple(voisine) in pleines:
                    continue
                coins = []
                for db, dc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    coin = list(case)
                    coin[axe] += cote
                    coin[b] += db
                    coin[c] += dc
                    coins.append(sommet(tuple(coin)))
                face = bm.faces.new(coins if cote else coins[::-1])
                face.material_index = index_mat


def faces_contre(bm, origine, solide):
    """Faces plaquées contre un volume voisin (`solide(point)` vrai dedans) : invisibles."""
    bm.normal_update()
    return [f for f in bm.faces
            if solide(f.calc_center_median() + origine + f.normal * EPS_CONTACT)]


def retirer(bm, faces):
    """Supprime les faces, et leurs arêtes et sommets devenus inutiles."""
    bmesh.ops.delete(bm, geom=list(faces), context="FACES")


def fusionner(dest, source):
    """Recopie les faces de `source` dans `dest` (matériau, lissage, arêtes vives, UV),
    puis libère `source`. Les sommets ne sont pas soudés : chaque pièce reste à part.
    """
    uv_dest = dest.loops.layers.uv.verify()
    uv_source = source.loops.layers.uv.verify()
    neufs = {v: dest.verts.new(v.co) for v in source.verts}
    for face in source.faces:
        neuve = dest.faces.new([neufs[v] for v in face.verts])
        neuve.material_index = face.material_index
        neuve.smooth = face.smooth
        for boucle_d, boucle_s in zip(neuve.loops, face.loops):
            boucle_d[uv_dest].uv = boucle_s[uv_source].uv
    dest.edges.index_update()
    for arete in source.edges:
        if not arete.smooth:
            a, b = (neufs[v] for v in arete.verts)
            commune = dest.edges.get((a, b))
            if commune is not None:
                commune.smooth = False
    source.free()


def cylindre(bm, rayon, z0, z1, segments, matrice=None, angle0=0.0,
             bouchons=(True, True), index_mat=0):
    """Cylindre à `segments` côtés, le long de l'axe Z local, de z0 à z1.

    Le premier sommet de chaque cercle est à l'angle `angle0` (radians, depuis X local).
    `matrice` (4 x 4) place le cylindre ; `bouchons` dit quels disques (bas, haut) fermer.
    Côtés lissés, arêtes des bords marquées vives. Renvoie les arêtes des bords fermés,
    à biseauter au besoin (un biseau des arêtes entre deux côtés serait une erreur).
    """
    if not 3 <= segments <= 12:
        raise ValueError(f"ERREUR : {segments} segments de cylindre (12 au plus)")
    cercles = []
    for z in (z0, z1):
        cercle = []
        for n in range(segments):
            a = angle0 + 2.0 * pi * n / segments
            cercle.append(bm.verts.new((rayon * cos(a), rayon * sin(a), z)))
        cercles.append(cercle)
    bas, haut = cercles
    for n in range(segments):
        m = (n + 1) % segments
        face = bm.faces.new((bas[n], bas[m], haut[m], haut[n]))
        face.smooth = True
        face.material_index = index_mat
    bords = []
    for cercle, ferme, sens in ((bas, bouchons[0], -1), (haut, bouchons[1], 1)):
        aretes = [bm.edges.get((cercle[n], cercle[(n + 1) % segments]))
                  for n in range(segments)]
        for arete in aretes:
            arete.smooth = False
        if ferme:
            face = bm.faces.new(cercle[::sens])
            face.material_index = index_mat
            bords += aretes
    if matrice is not None:
        bmesh.ops.transform(bm, matrix=matrice, verts=bas + haut)
    return bords


def triangles_objet(obj):
    """Nombre de triangles d'un maillage, modificateurs appliqués."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evalue = obj.evaluated_get(depsgraph)
    maillage = evalue.to_mesh()
    maillage.calc_loop_triangles()
    n = len(maillage.loop_triangles)
    evalue.to_mesh_clear()
    return n


def doublons():
    """Noms en `.001` dans les données qui peuvent en recevoir."""
    blocs = (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images,
             bpy.data.collections, bpy.data.node_groups, bpy.data.cameras, bpy.data.lights,
             bpy.data.worlds)
    return [d.name for bloc in blocs for d in bloc
            if d.name[-4:-3] == "." and d.name[-3:].isdigit()]


# --- Ajouts d'A04 -----------------------------------------------------------------
# `nouveau`, `dans`, `dans_une`, `r6`, `piece` et `pave` reprennent les fonctions
# d'a03_bureau_chaise.py, qui garde ses copies locales. `assembler` est généralisé :
# il prend une liste de clés de palette (une par index de matériau) au lieu d'un drapeau
# « chrome ».

def nouveau():
    """bmesh vide avec la carte `UVMap`."""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def dans(p, boite):
    """Le point `p` est-il strictement dans la boîte ((x0, x1), (y0, y1), (z0, z1)) ?"""
    return all(a < v < b for v, (a, b) in zip(p, boite))


def dans_une(*boites):
    """Prédicat : le point est dans l'une des boîtes."""
    return lambda p: any(dans(p, b) for b in boites)


def r6(v):
    """Arrondi au micromètre : mêmes coordonnées à chaque lancement."""
    return round(v, 6)


def piece(grille, pleines, origine, index_mat=0, biseau=0.0, segments=1,
          cachees=None, sans_biseau=None):
    """Une pièce taillée à part (cellules pleines d'une grille), à fusionner ensuite.

    `cachees(point)` : vrai dans un volume voisin ; les faces plaquées contre lui sont
    retirées, et leurs arêtes ne sont pas biseautées. `sans_biseau(point)` : faces gardées
    dont les arêtes ne sont pas biseautées non plus. Les sommets sont exprimés par rapport
    à `origine` ; les prédicats reçoivent des points du repère de la pièce.
    """
    bm = nouveau()
    cellules(bm, grille, pleines, origine, index_mat)
    if biseau:
        exclues = faces_contre(bm, origine, cachees) if cachees else []
        if sans_biseau:
            exclues += faces_contre(bm, origine, sans_biseau)
        biseauter(bm, biseau, segments, aretes_vives(bm, exclues))
    if cachees:
        retirer(bm, faces_contre(bm, origine, cachees))
    return bm


def pave(boite, origine, **options):
    """Une boîte pleine ((x0, x1), (y0, y1), (z0, z1)), voir `piece`."""
    return piece(boite, toutes(boite), origine, **options)


def assembler(nom, pieces, origine, cles, col, emission=None):
    """Fusionne les pièces en un objet, avec `UVMap` recalculée.

    `cles` : clés de palette, dans l'ordre des index de matériau des pièces.
    `emission` : force d'émission par clé (par exemple {"led": 0.1}) ; le matériau étant
    partagé, toute clé absente est remise à 0 (voir `materiau`).
    """
    emission = emission or {}
    bm = nouveau()
    for p in pieces:
        fusionner(bm, p)
    uv_a_plat(bm)
    maillage = bpy.data.meshes.new(nom)
    bm.to_mesh(maillage)
    bm.free()
    for cle in cles:
        maillage.materials.append(materiau(cle, emission.get(cle, 0.0)))
    return ajouter_objet(nom, maillage, origine, col)


def lisser(bm, angle_max=30.0):
    """Faces lissées ; arêtes vives (normales séparées à l'export) là où deux faces font
    un angle de plus de `angle_max` degrés, et sur les bords ouverts.
    """
    bm.normal_update()
    seuil = cos(angle_max * pi / 180.0)
    for face in bm.faces:
        face.smooth = True
    for arete in bm.edges:
        faces = arete.link_faces
        arete.smooth = len(faces) == 2 and faces[0].normal.dot(faces[1].normal) >= seuil


def primitives(obj):
    """Nombre de primitives glTF (appels de dessin) d'un maillage : une par matériau
    réellement porté par au moins une face.
    """
    return len({p.material_index for p in obj.data.polygons})


# --- Ajouts d'A07 -----------------------------------------------------------------
# `cle_point` et `ordonner` viennent d'a06_tableau_blanc.py, `ruban` et `union` (avec
# ECHELLE_CDT) d'a05_objets_bureau.py ; calcul inchangé, ces deux scripts les importent.

ECHELLE_CDT = 1000.0                            # triangulation calculée en millimètres


def cle_point(co):
    return (round(co.x, 6), round(co.y, 6), round(co.z, 6))


def ordonner(bm):
    """Recopie la pièce avec ses sommets et ses faces dans un ordre fixe (coordonnées).

    `bmesh.ops.bevel` ne rend pas toujours ses faces dans le même ordre (constaté sur les
    coins de la lèvre, après la seconde passe) : sans ce tri, le .glb change d'un
    lancement à l'autre. Les UV sont refaites par `assembler`.
    """
    neuf = nouveau()
    sommets = {v: neuf.verts.new(v.co) for v in sorted(bm.verts, key=lambda v: cle_point(v.co))}

    def cle_face(f):
        cles = sorted(cle_point(v.co) for v in f.verts)
        return (f.material_index, cles)

    for f in sorted(bm.faces, key=cle_face):
        vs = list(f.verts)
        k = min(range(len(vs)), key=lambda i: cle_point(vs[i].co))
        neuve = neuf.faces.new([sommets[v] for v in vs[k:] + vs[:k]])
        neuve.material_index = f.material_index
        neuve.smooth = f.smooth
    for arete in bm.edges:
        if not arete.smooth:
            commune = neuf.edges.get([sommets[v] for v in arete.verts])
            if commune is not None:
                commune.smooth = False
    bm.free()
    return neuf


def ruban(points, largeur, ferme):
    """Trait le long d'une ligne brisée (raccords en onglet) : un quadrilatère par
    segment, sans recouvrement entre eux."""
    n = len(points)
    h = largeur / 2
    P = [Vector(p) for p in points]
    decal = []
    for k in range(n):
        if not ferme and k == 0:
            t = (P[1] - P[0]).normalized()
            m, l = Vector((-t.y, t.x)), 1.0
        elif not ferme and k == n - 1:
            t = (P[-1] - P[-2]).normalized()
            m, l = Vector((-t.y, t.x)), 1.0
        else:
            t1 = (P[k] - P[k - 1]).normalized()
            t2 = (P[(k + 1) % n] - P[k]).normalized()
            n1, n2 = Vector((-t1.y, t1.x)), Vector((-t2.y, t2.x))
            m = (n1 + n2).normalized()
            l = 1.0 / m.dot(n1)
        decal.append((P[k] - m * h * l, P[k] + m * h * l))
    polys = []
    for k in range(n if ferme else n - 1):
        (a0, a1), (b0, b1) = decal[k], decal[(k + 1) % n]
        polys.append([a0, b0, b1, a1])
    return polys


def union(polygones):
    """Union des polygones (u, v) : triangles sans recouvrement, sens trigonométrique.

    Triangulation de Delaunay contrainte complète (calculée en millimètres), dont on
    garde les triangles contenus dans au moins un polygone : chaque point du dessin n'est
    couvert qu'une fois, même là où deux traits se croisent. Les triangles aplatis sont
    gardés ici (les retirer ouvrirait de faux bords) ; `relief` les nettoie.
    """
    sommets, faces = [], []
    for poly in polygones:
        debut = len(sommets)
        sommets += [Vector((r6(p[0]) * ECHELLE_CDT, r6(p[1]) * ECHELLE_CDT)) for p in poly]
        aire = sum(poly[i][0] * poly[(i + 1) % len(poly)][1]
                   - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
        idx = list(range(debut, len(sommets)))
        faces.append(idx if aire > 0 else idx[::-1])
    co, _, tris, _, _, origines = delaunay_2d_cdt(sommets, [], faces, 0, 1e-6)
    pts = [Vector((c.x / ECHELLE_CDT, c.y / ECHELLE_CDT)) for c in co]
    gardes = []
    for tri, orig in zip(tris, origines):
        if orig:
            a, b, c = (pts[i] for i in tri)
            gardes.append(tuple(tri) if (b - a).cross(c - a) >= 0 else (tri[0], tri[2], tri[1]))
    return pts, gardes


# --- Ajouts d'A09 -----------------------------------------------------------------
# `livre` (avec DEBOUT_ROT et COUCHE_ROT) et `tour` viennent d'a08_bibliotheque.py ; calcul
# inchangé, ce script les importe. a04_poste_informatique.py garde sa fonction `livre`, qui est
# une autre fonction (livre posé sur le bureau).

def livre(position, rotation, prof, T, H, couv, retrait_haut, retrait_fond, biseau,
          idx_couv, idx_pages, interieur, pose, o):
    """Livre en cellules, fermé (repère canonique : x de -prof à 0, dos en x = 0 ; t de 0 à
    T ; h de 0 à H). Deux plats et un dos de `couv`, bloc de pages en retrait de
    `retrait_fond` au fond et `retrait_haut` en haut, en `idx_pages`.

    Biseau de `biseau` (1 segment) sur les arêtes vives entre deux faces de couverture ;
    sans `interieur`, les faces intérieures des plats et du dos (dans le retrait) ne sont
    pas biseautées. `pose` : axe canonique ('h' debout, 't' couché) dont la face basse,
    posée, est retirée avec ses arêtes ; None : livre fermé de tous les côtés.
    `rotation` (3 x 3) envoie (x, t, h) dans la pièce ; `position` : point (dos, t = 0,
    h = 0) dans la pièce. Sommets rendus relatifs à `o`, dans un ordre fixe."""
    c = couv
    xs = sorted({-prof, r6(-prof + retrait_fond), -c, 0.0})
    grille = (tuple(r6(v) for v in xs), (0.0, c, r6(T - c), T), (0.0, r6(H - retrait_haut), H))
    pleines = set()
    for i in range(len(grille[0]) - 1):
        for j in range(3):
            for k in range(2):
                xc = (grille[0][i] + grille[0][i + 1]) / 2
                plat, dos = j != 1, xc > -c
                pages = xc > -prof + retrait_fond and k == 0
                if plat or dos or pages:
                    pleines.add((i, j, k))
    bm = nouveau()
    cellules(bm, grille, pleines, Vector((0.0, 0.0, 0.0)), idx_couv)
    bm.normal_update()
    e = 1e-7
    pages_f, interieures, posees = [], [], []
    for f in bm.faces:
        p, n = f.calc_center_median(), f.normal
        if (c + e < p.y < T - c - e and p.x < -c + e and p.x > -prof + retrait_fond - e
                and p.z < H - retrait_haut + e):
            f.material_index = idx_pages
            pages_f.append(f)
        elif ((abs(p.y - c) < e and n.y > 0.5) or (abs(p.y - (T - c)) < e and n.y < -0.5)
              or (abs(p.x + c) < e and n.x < -0.5)):
            interieures.append(f)
        if pose == "h" and abs(p.z) < e and n.z < -0.5:
            posees.append(f)
        if pose == "t" and abs(p.y) < e and n.y < -0.5:
            posees.append(f)
    exclues = pages_f + posees + ([] if interieur else interieures)
    biseauter(bm, biseau, 1, aretes_vives(bm, exclues))
    if pose:
        axe = 2 if pose == "h" else 1          # h ou t, dans l'ordre (x, t, h) de la grille
        retirer(bm, [f for f in bm.faces if all(abs(v.co[axe]) < e for v in f.verts)])
    m = Matrix.Translation(Vector(position) - o) @ Matrix(rotation).to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return ordonner(bm)


DEBOUT_ROT = ((1, 0, 0), (0, 1, 0), (0, 0, 1))          # (x, t, h) -> (x, y, z)
COUCHE_ROT = ((1, 0, 0), (0, 0, -1), (0, 1, 0))         # (x, t, h) -> (x, -h, t)


def tour(bm, profil, cotes, centre, axe, u, idx, o, angle0=0.0):
    """Surface de révolution : profil [(rayon, hauteur le long de `axe`)], `cotes` côtés,
    angle compté depuis `u` (perpendiculaire à `axe`). Un rayon nul donne un pôle.
    Normales vers l'extérieur de la matière pour un profil parcouru matière à gauche
    (montant à l'extérieur, descendant à l'intérieur). `idx` : index de matériau, un seul
    ou un par segment du profil. Renvoie les anneaux (listes de sommets)."""
    w = axe.cross(u)
    anneaux = []
    for r, h in profil:
        base = centre + axe * h - o
        if r == 0.0:
            anneaux.append([bm.verts.new(base)])
            continue
        anneau = []
        for k in range(cotes):
            a = angle0 + 2 * pi * k / cotes
            p = base + (u * cos(a) + w * sin(a)) * r
            anneau.append(bm.verts.new(tuple(r6(c) for c in p)))
        anneaux.append(anneau)
    idxs = idx if isinstance(idx, (list, tuple)) else [idx] * (len(profil) - 1)
    for s, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
        for k in range(cotes):
            m = (k + 1) % cotes
            if len(a) == 1:
                vs = (a[0], b[m], b[k])
            elif len(b) == 1:
                vs = (a[k], a[m], b[0])
            else:
                vs = (a[k], a[m], b[m], b[k])
            bm.faces.new(vs).material_index = idxs[s]
    return anneaux


# --- Ajout d'A10 -------------------------------------------------------------------
# `couvrir` vient d'a09_etagere_flottante.py, généralisée par `idx_biseau` ; a09 et a08
# l'importent.

def couvrir(bm, idx, idx_biseau=0):
    """Faces du biseau d'une pièce : `biseauter` ne passe pas de matériau à
    `bmesh.ops.bevel`, qui leur donne l'index 0 ; les faces d'index `idx_biseau` prennent
    l'index `idx` (couleur de la couverture d'un livre, par exemple). À n'appliquer qu'à
    une pièce qui n'a pas d'autre face d'index `idx_biseau`."""
    for f in bm.faces:
        if f.material_index == idx_biseau:
            f.material_index = idx
    return bm


# --- Ajout d'A11 -------------------------------------------------------------------
# `catmull_rom` vient d'a09_etagere_flottante.py, qui l'importe ; le pas devient un argument.
# a07_tableau_liege.py garde sa fonction du même nom, qui renvoie autre chose.

def catmull_rom(points, pas):
    """Courbe lisse qui passe par les points (Catmull-Rom uniforme, bouts doublés), en
    polyligne dense (`pas` points par segment)."""
    P = [Vector(p) for p in points]
    Q = [P[0]] + P + [P[-1]]
    res = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        for k in range(pas):
            t = k / pas
            res.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t))
    res.append(P[-1])
    return res
