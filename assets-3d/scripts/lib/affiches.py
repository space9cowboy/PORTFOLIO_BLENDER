"""Les deux affiches des tableaux, dessinées par le code (règle 39).

`dessiner_affiches(chemin)` construit les deux affiches côte à côte, comme une scène à plat
(maillages et textes en émission pure), et les rend vues de dessus dans une seule image. Aucune
image ni aucun tracé importé ; polices livrées avec Blender (Inter et Noto Sans CJK, licence OFL).

- `PIN` : un pin penché par le vent, « 松 » (le pin) ;
- `MONTAGNE` : montagne, soleil et mer, « 七転び八起き » (tomber sept fois, se relever huit).

Les mesures sont en pixels de l'image, x vers la droite, y vers le bas.
"""

import random
from math import cos, hypot, pi, sin
from pathlib import Path

import bpy
from mathutils import Matrix
from mathutils.geometry import delaunay_2d_cdt

from palette import couleur, hex_vers_lineaire

IMAGE = (884, 519)
# Place de chaque affiche dans l'image : x, y (depuis le haut), largeur, hauteur.
PIN = (8, 8, 354, 503)
MONTAGNE = (378, 8, 498, 371)
MARGE_TEXTE = 0.04                              # du bord de l'affiche, au moins

# Teintes propres aux affiches ; toutes les autres viennent de la palette (règle 1).
TEINTES = {
    "ciel": "#7DB4D6",
    "aiguilles": "#3F5E3A",                     # le vert sombre du pin
    "montagne": "#4A5A70",
    "mer": "#1F3F6E",
}

GRAINE = 16
ECHANTILLONS = 64
PAS_Z = 0.01                                    # chaque forme passe devant la précédente
SCENE = "a16_affiches"
LATIN, JAPONAIS = "Inter.woff2", "Noto Sans CJK Regular.woff2"


def matiere(cle):
    """Émission pure : l'image porte exactement la couleur demandée."""
    nom = f"{SCENE}_{cle}"
    mat = bpy.data.materials.get(nom)
    if mat is None:
        mat = bpy.data.materials.new(nom)
        arbre = mat.node_tree
        arbre.nodes.clear()
        emission = arbre.nodes.new("ShaderNodeEmission")
        rvb = hex_vers_lineaire(TEINTES[cle]) if cle in TEINTES else couleur(cle)
        emission.inputs["Color"].default_value = (*rvb, 1.0)
        sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
        arbre.links.new(emission.outputs["Emission"], sortie.inputs["Surface"])
    return mat


class Feuille:
    """Une affiche : dessine dans son rectangle, une forme par-dessus l'autre."""

    def __init__(self, scene, rectangle):
        self.scene = scene
        self.x, self.y, self.l, self.h = rectangle

    def poser(self, maillage, cle, dx=0.0, dy=0.0):
        maillage.materials.clear()
        maillage.materials.append(matiere(cle))
        obj = bpy.data.objects.new(f"{SCENE}_forme", maillage)
        obj.location = (self.x + dx, dy - self.y, len(self.scene.collection.objects) * PAS_Z)
        self.scene.collection.objects.link(obj)

    def forme(self, points, cle):
        """Polygone plein (il peut être creux par endroits)."""
        maillage = bpy.data.meshes.new(f"{SCENE}_forme")
        maillage.from_pydata([(x, -y, 0.0) for x, y in points], [], [range(len(points))])
        self.poser(maillage, cle)

    def rectangle(self, x0, y0, x1, y1, cle):
        self.forme(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), cle)

    def ovale(self, x, y, rx, ry, cle):
        self.forme(arc(x, y, rx, ry, 0, 2 * pi, 64)[:-1], cle)

    def trait(self, points, cle, largeurs):
        """Trait plein le long d'une ligne ; `largeurs` au début et à la fin."""
        gauche, droite = [], []
        for k, (x, y) in enumerate(points):
            (xa, ya), (xb, yb) = points[max(k - 1, 0)], points[min(k + 1, len(points) - 1)]
            n = hypot(xb - xa, yb - ya)
            t = k / (len(points) - 1)
            e = (largeurs[0] * (1 - t) + largeurs[1] * t) / 2
            dx, dy = -(yb - ya) / n * e, (xb - xa) / n * e
            gauche.append((x + dx, y + dy))
            droite.append((x - dx, y - dy))
        self.forme(gauche + droite[::-1], cle)

    def texte(self, phrase, cle, milieu, haut, hauteur, gras, police=LATIN):
        """Texte centré sur `milieu`, son encre de `haut` à `haut + hauteur`.

        Il est grossi de `gras` pixels tout autour, par des copies décalées. Refuse un signe absent de la police et un texte trop près du bord.
        """
        absent = contour("\uffff", police)
        for lettre in sorted(set(phrase) - {" "}):
            if contour(lettre, police) in ([], absent):
                raise RuntimeError(f"ERREUR : « {lettre} » absent de {police}")
        maillage = ecrire(phrase, police)
        x0, x1 = bornes(maillage, 0)
        y0, y1 = bornes(maillage, 1)
        e = (hauteur - 2 * gras) / (y1 - y0)
        maillage.transform(Matrix.Translation((milieu - e * (x0 + x1) / 2, -haut - gras - e * y1, 0))
                           @ Matrix.Diagonal((e, e, 1, 1)))
        x0, x1 = bornes(maillage, 0)
        x0, x1 = x0 - gras, x1 + gras
        marges = (x0 / self.l, 1 - x1 / self.l, haut / self.h, 1 - (haut + hauteur) / self.h)
        print(f"  Texte « {phrase} » : x {x0:.0f}..{x1:.0f}, y {haut:.0f}..{haut + hauteur:.0f} ; "
              f"plus petite marge {min(marges):.1%}")
        if min(marges) < MARGE_TEXTE:
            raise RuntimeError(f"ERREUR : « {phrase} » est trop près du bord")
        for dx, dy in arc(0, 0, gras, gras, 0, 2 * pi, 12)[:-1]:
            self.poser(maillage, cle, dx, dy)


def bornes(maillage, axe):
    valeurs = [v.co[axe] for v in maillage.vertices]
    return min(valeurs), max(valeurs)


def lignes(phrase, police):
    """Contours d'un texte, pour un corps de 1 : points et segments orientés."""
    chemin = Path(bpy.utils.system_resource("DATAFILES")) / "fonts" / police
    texte = bpy.data.curves.new(f"{SCENE}_texte", "FONT")
    texte.body = phrase
    texte.font = bpy.data.fonts.load(str(chemin), check_existing=True)
    texte.size = 1.0
    texte.resolution_u = 6
    texte.fill_mode = "NONE"
    obj = bpy.data.objects.new(f"{SCENE}_texte", texte)
    bpy.context.scene.collection.objects.link(obj)
    brut = bpy.data.meshes.new_from_object(
        obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    points = [v.co.to_2d() for v in brut.vertices]
    segments = [tuple(e.vertices) for e in brut.edges]
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(texte)
    bpy.data.meshes.remove(brut)
    # Un segment qui ferme un contour est rangé (premier, dernier) : on le remet dans le sens.
    return points, [(j, i) if j - i > 1 else (i, j) for i, j in map(sorted, segments)]


def ecrire(phrase, police):
    """Maillage plat d'un texte, pour un corps de 1.

    Dans Inter, des contours se chevauchent (barre du A, queue du Q) et Blender vide leurs
    parties communes. On découpe donc le plan en triangles, et on garde ceux dont les
    contours font le tour (règle « non nul », celle des polices).
    """
    points, segments = lignes(phrase, police)
    p, _, triangles, *_ = delaunay_2d_cdt(points, segments, [], 0, 1e-6)

    def tours(x, y):
        n = 0
        for i, j in segments:
            (xa, ya), (xb, yb) = points[i], points[j]
            if (ya <= y) != (yb <= y) and xa + (y - ya) * (xb - xa) / (yb - ya) > x:
                n += 1 if yb > ya else -1
        return n

    pleins = [t for t in triangles
              if tours(sum(p[i].x for i in t) / 3, sum(p[i].y for i in t) / 3)]
    utiles = sorted({i for t in pleins for i in t})
    rang = {i: k for k, i in enumerate(utiles)}
    maillage = bpy.data.meshes.new(f"{SCENE}_texte")
    maillage.from_pydata([(*p[i], 0.0) for i in utiles], [],
                         [[rang[i] for i in t] for t in pleins])
    return maillage


def contour(lettre, police):
    """Points d'un signe, pour reconnaître le carré qui remplace un signe absent."""
    return [tuple(round(c, 4) for c in p) for p in lignes(lettre, police)[0]]


def arc(x, y, rx, ry, debut, fin, pas):
    """Points d'un arc ; 0 à droite, pi / 2 en haut."""
    angles = [debut + (fin - debut) * k / pas for k in range(pas + 1)]
    return [(x + rx * cos(a), y - ry * sin(a)) for a in angles]


def courbe(points, pas=12):
    """Courbe de Catmull-Rom qui passe par les points."""
    p = [points[0], *points, points[-1]]
    sortie = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(pas):
            t = k / pas
            sortie.append(tuple(
                0.5 * (2 * b[i] + (c[i] - a[i]) * t
                       + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t ** 2
                       + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    return [*sortie, points[-1]]


# --- Le pin -----------------------------------------------------------------------------
ARCHE = (55, 299, 116, 372)                     # gauche, droite, haut, bas
TRONC = ((96, 373), (97, 362), (106, 334), (130, 304), (152, 272), (160, 240), (180, 210),
         (208, 186))
LARGEUR_TRONC = (24, 5)
# Branches (départ sur le tronc, arrivée), puis plateaux : milieu, demi-largeur, lobes.
BRANCHES = (((132, 302), (112, 292), (98, 278)), ((152, 272), (190, 272), (226, 262)),
            ((160, 240), (138, 234), (124, 222)), ((180, 210), (220, 218), (250, 212)))
PLATEAUX = ((102, 276, 36, 5), (222, 264, 42, 6), (128, 220, 34, 5), (240, 212, 38, 5),
            (204, 176, 46, 6))
CERNE = 1.6


def plateau(feuille, hasard, x, y, demi, lobes):
    """Un plateau d'aiguilles : lobes sombres derrière et au-dessus, lobes clairs devant."""
    for cle, n, dy, taille in (("aiguilles", lobes - 1, -11, 1.05), ("plante", lobes, 0, 1.0)):
        rangs = []
        for k in range(n):
            t = 2 * k / (n - 1) - 1             # -1 à gauche, 1 à droite
            large = demi * (0.72 if cle == "aiguilles" else 1.0)
            r = demi / lobes * taille * hasard.uniform(1.25, 1.55)
            rangs.append((x + t * (large - r) + hasard.uniform(-1.5, 1.5),
                          y + dy + 3 * t * t + hasard.uniform(-1.5, 1.5), r, 0.82 * r, t))
        for lx, ly, rx, ry, _ in sorted(rangs, key=lambda c: -abs(c[4])):
            feuille.ovale(lx, ly, rx + CERNE, ry + CERNE, "ecran")
            feuille.ovale(lx, ly, rx, ry, cle)


def affiche_pin(feuille):
    milieu = feuille.l / 2
    feuille.texte("MATSU", "ecran", milieu, 28, 66, gras=3.4)

    g, d, haut, bas = ARCHE
    r = (d - g) / 2
    feuille.forme([(g, bas), (d, bas), *arc(g + r, haut + r, r, r, 0, pi, 96)], "ciel")
    feuille.rectangle(24, bas, feuille.l - 24, bas + 22, "mur_lumiere")

    for points in BRANCHES:
        feuille.trait(courbe(points), "noyer", (7, 3))
    feuille.trait(courbe(TRONC), "noyer", LARGEUR_TRONC)
    hasard = random.Random(GRAINE)
    for donnees in PLATEAUX:
        plateau(feuille, hasard, *donnees)
    feuille.texte("松", "ecran", 254, 312, 42, gras=0.6, police=JAPONAIS)

    feuille.texte("LE PIN QUI TIENT", "ecran", milieu, 411, 17, gras=0.35)
    feuille.texte("FACE AU VENT", "ecran", milieu, 436, 17, gras=0.35)
    feuille.texte("STUDIO · 2026", "accent", milieu, 466, 11, gras=0.25)


# --- La montagne ------------------------------------------------------------------------
PANNEAU = (30, 68, 468, 312)                    # gauche, haut, droite, bas
SOLEIL = (392, 122, 32)
MER = 254                                       # haut de la mer
VAGUE = 11                                      # rayon d'un arc
# Pente gauche, deux sommets, pente droite.
MONT = ((52, 260), (98, 234), (138, 196), (168, 152), (190, 104), (199, 97), (208, 106),
        (217, 113), (227, 104), (236, 99), (246, 110), (272, 156), (306, 198), (352, 234),
        (404, 260))
# La cime blanche reprend le haut de MONT, puis revient en dents de droite à gauche.
NEIGE = (*MONT[3:12], (262, 170), (252, 153), (242, 182), (230, 157), (219, 190), (207, 160),
         (196, 178), (186, 154), (175, 168))


def affiche_montagne(feuille):
    milieu = feuille.l / 2
    feuille.texte("七転び八起き", "blanc_meuble", milieu, 21, 33, gras=0.5, police=JAPONAIS)

    g, haut, d, bas = PANNEAU
    feuille.rectangle(g, haut, d, bas, "ciel")
    x, y, r = SOLEIL
    feuille.ovale(x, y, r, r, "accent")
    feuille.forme(MONT, "montagne")
    feuille.forme(NEIGE, "blanc_meuble")
    feuille.rectangle(g, MER, d, bas, "mer")
    pas = (d - g) / 16
    for rang in range(4):
        decale = rang % 2
        for k in range(16 - decale):
            x = g + pas * (k + 0.5 + decale / 2)
            feuille.trait(arc(x, MER + 16 + 12.5 * rang, VAGUE, VAGUE * 0.85, pi, 0, 24),
                          "ecran_allume", (2.2, 2.2))

    feuille.texte("TOMBER SEPT FOIS, SE RELEVER HUIT", "blanc_meuble", milieu, 330, 18,
                  gras=0.35)


# --- Rendu ------------------------------------------------------------------------------
def regler(scene, chemin):
    """Vue de dessus, un pixel par unité, sans gestion des couleurs ni tramage."""
    camera = bpy.data.objects.new(f"{SCENE}_camera", bpy.data.cameras.new(f"{SCENE}_camera"))
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = IMAGE[0]
    camera.data.clip_start, camera.data.clip_end = 1.0, 100.0
    camera.location = (IMAGE[0] / 2, -IMAGE[1] / 2, 50.0)
    scene.collection.objects.link(camera)
    scene.camera = camera

    moteurs = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    rendu = scene.render
    rendu.engine = next(m.identifier for m in moteurs if "EEVEE" in m.identifier)
    scene.eevee.taa_render_samples = ECHANTILLONS
    scene.eevee.use_raytracing = False
    rendu.resolution_x, rendu.resolution_y = IMAGE
    rendu.resolution_percentage = 100
    rendu.filter_size = 1.0
    rendu.dither_intensity = 0.0                # aplats exacts, même image à chaque lancement
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    rendu.image_settings.file_format = "PNG"
    rendu.image_settings.color_mode = "RGB"
    rendu.image_settings.color_depth = "8"
    rendu.image_settings.compression = 100
    for info in ("date", "time", "render_time", "memory", "filename", "frame", "scene",
                 "camera"):                     # rien du poste dans le PNG
        setattr(rendu, f"use_stamp_{info}", False)
    rendu.filepath = str(chemin)


def nettoyer():
    """Retire du .blend tout ce qui a servi au dessin."""
    scene = bpy.data.scenes.get(SCENE)
    if scene is not None:
        bpy.data.scenes.remove(scene)
    for groupe in (bpy.data.objects, bpy.data.meshes, bpy.data.cameras, bpy.data.materials,
                   bpy.data.curves):
        for d in [d for d in groupe if d.name.startswith(SCENE)]:
            groupe.remove(d)
    for police in [p for p in bpy.data.fonts if p.users == 0]:
        bpy.data.fonts.remove(police)


def dessiner_affiches(chemin):
    """Dessine et rend les deux affiches dans `chemin` (PNG)."""
    chemin = Path(chemin).resolve()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nettoyer()
    scene = bpy.data.scenes.new(SCENE)
    # Fonds, étendus au-delà des affiches : aucune autre couleur ne déborde sur leur bord.
    fond = Feuille(scene, (0, 0, *IMAGE))
    coupe = (PIN[0] + PIN[2] + MONTAGNE[0]) / 2
    fond.rectangle(0, 0, coupe, IMAGE[1], "blanc_meuble")
    fond.rectangle(coupe, 0, *IMAGE, "ecran")
    affiche_pin(Feuille(scene, PIN))
    affiche_montagne(Feuille(scene, MONTAGNE))
    regler(scene, chemin)
    bpy.ops.render.render(write_still=True, scene=SCENE)
    nettoyer()
    print(f"Affiches : {chemin.name} ({IMAGE[0]} x {IMAGE[1]}, {chemin.stat().st_size} octets)")
