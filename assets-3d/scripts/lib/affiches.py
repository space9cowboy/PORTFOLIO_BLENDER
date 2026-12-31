"""L'affiche du pin et les cinq pochettes, dessinées par le code (règles 39 et 42), et les six
aplats des cases du Rubik's Cube (A18b).

`dessiner_affiches(chemin)` les construit côte à côte, comme une scène à plat (maillages et
textes en émission pure), et les rend vues de dessus dans une seule image. Aucune image ni
aucun tracé importé ; polices livrées avec Blender (Inter et Noto Sans CJK, licence OFL).

- `PIN` : un pin penché par le vent, « 松 » (le pin) ;
- `POCHETTES` : une scène sans texte par morceau du catalogue, et la couleur unie de son dos.

Les mesures sont en pixels de l'image, x vers la droite, y vers le bas.
"""

import random
import struct
import zlib
from math import cos, hypot, pi, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.geometry import delaunay_2d_cdt

from palette import PALETTE, couleur, hex_vers_lineaire

IMAGE = (1022, 978)
# Place de l'affiche dans l'image : x, y (depuis le haut), largeur, hauteur.
PIN = (8, 8, 354, 503)
COTE = 310                                      # côté d'une pochette
DEBORD = 8                                      # débord des fonds autour d'une pochette
MARGE_TEXTE = 0.04                              # du bord de l'affiche, au moins

# Teintes propres à l'image, six au plus ; les autres viennent de la palette (règle 1).
TEINTES = {
    "ciel": "#7DB4D6",
    "aiguilles": "#3F5E3A",                     # le vert sombre du pin
    "mer": "#1F3F6E",
    "sapin": "#1F3B38",
    "brume": "#93AEB3",
    "aube": "#F3B99A",
}

# Couleurs des cases du Rubik's Cube (A18b), qui lit ici des aplats au lieu d'ajouter un matériau :
# ni une affiche ni une pochette ne les emploie.
CUBE = {
    "blanc": "#F4F2EA",
    "jaune": "#FFD21F",
    "rouge": "#C4203A",
    "orange": "#FF7A1C",
    "vert": "#12924A",
    "bleu": "#1558B8",
}

GRAINE = 16
ECHANTILLONS = 64
PAS_Z = 0.01                                    # chaque forme passe devant la précédente
SCENE = "a16_affiches"
OCTETS_MAX = 120_000
PAS_TRANSITION = 8                              # niveaux (sur 255), voir alleger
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
        propre = TEINTES.get(cle) or CUBE.get(cle.removeprefix("cube_"))
        rvb = hex_vers_lineaire(propre) if propre else couleur(cle)
        emission.inputs["Color"].default_value = (*rvb, 1.0)
        sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
        arbre.links.new(emission.outputs["Emission"], sortie.inputs["Surface"])
    return mat


class Feuille:
    """Une affiche : dessine dans son rectangle, une forme par-dessus l'autre."""

    def __init__(self, scene, rectangle, debord=None):
        """`debord` : le dessin est coupé à cette distance autour du rectangle."""
        self.scene = scene
        self.x, self.y, self.l, self.h = rectangle
        self.debord = debord

    def poser(self, maillage, cle, dx=0.0, dy=0.0):
        maillage.materials.clear()
        maillage.materials.append(matiere(cle))
        obj = bpy.data.objects.new(f"{SCENE}_forme", maillage)
        obj.location = (self.x + dx, dy - self.y, len(self.scene.collection.objects) * PAS_Z)
        self.scene.collection.objects.link(obj)

    def forme(self, points, cle):
        """Polygone plein (il peut être creux par endroits)."""
        if self.debord is not None:
            points = couper(points, -self.debord, COTE + self.debord)
            if len(points) < 3:
                return
        maillage = bpy.data.meshes.new(f"{SCENE}_forme")
        maillage.from_pydata([(x, -y, 0.0) for x, y in points], [], [range(len(points))])
        self.poser(maillage, cle)

    def fond(self, cle):
        """Fond d'une pochette, avec son débord."""
        self.rectangle(-DEBORD, -DEBORD, COTE + DEBORD, COTE + DEBORD, cle)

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


def couper(points, mini, maxi):
    """Partie du polygone dans le carré de `mini` à `maxi` (Sutherland et Hodgman)."""
    for axe in (0, 1):
        for limite, sens in ((mini, 1), (maxi, -1)):
            sortie = []
            for p, q in zip(points, [*points[1:], points[0]]):
                dp, dq = (p[axe] - limite) * sens, (q[axe] - limite) * sens
                if dp >= 0:
                    sortie.append(p)
                if (dp >= 0) != (dq >= 0):
                    t = dp / (dp - dq)
                    sortie.append(tuple(p[i] + t * (q[i] - p[i]) for i in (0, 1)))
            points = sortie
            if not points:
                return points
    return points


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


# --- Les cinq pochettes ------------------------------------------------------------------
# Une scène sans texte par morceau, dans un carré de COTE pixels. Les fonds débordent de
# DEBORD : la carte graphique, qui moyenne des pixels voisins, ne lit jamais une autre scène.

def sapin(feuille, x, bas, h, cle):
    """Sapin : trois étages et un tronc court."""
    for debut, fin, large in ((0.0, 0.46, 0.17), (0.24, 0.72, 0.24), (0.48, 0.92, 0.31)):
        feuille.forme(((x, bas - h * (1 - debut)), (x + large * h, bas - h * (1 - fin)),
                       (x - large * h, bas - h * (1 - fin))), cle)
    feuille.rectangle(x - 0.035 * h, bas - 0.1 * h, x + 0.035 * h, bas, cle)


def nuage(feuille, x, y, e, cle):
    """Nuage plat dessous ; `e` : échelle."""
    for dx, dy, r in ((-34, -10, 15), (-12, -20, 22), (14, -15, 19), (34, -8, 12)):
        feuille.ovale(x + dx * e, y + dy * e, r * e, r * e, cle)
    feuille.forme([*arc(x - 36 * e, y - 6 * e, 14 * e, 8 * e, pi / 2, 3 * pi / 2, 12),
                   *arc(x + 36 * e, y - 6 * e, 12 * e, 8 * e, -pi / 2, pi / 2, 12)], cle)


def colline(feuille, points, cle):
    """Sol sous une ligne de crête, jusqu'en bas."""
    crete = courbe(points)
    feuille.forme([*crete, (COTE + DEBORD, COTE + DEBORD), (-DEBORD, COTE + DEBORD)], cle)


def countryside(f):
    """La campagne : soleil, collines, maison au toit rouge, champ doré."""
    f.fond("ciel")
    f.ovale(64, 66, 31, 31, "papier")
    nuage(f, 214, 74, 1.15, "blanc_meuble")
    colline(f, ((-8, 176), (60, 138), (130, 150), (210, 124), (318, 160)), "aiguilles")
    colline(f, ((-8, 196), (80, 186), (170, 172), (250, 184), (318, 178)), "plante")
    # Maison
    f.rectangle(178, 152, 236, 196, "blanc_meuble")
    f.forme(((168, 154), (188, 122), (226, 122), (246, 154)), "accent")
    f.rectangle(200, 170, 214, 196, "noyer")
    # Arbre
    f.rectangle(92, 158, 100, 200, "noyer")
    f.ovale(96, 138, 27, 31, "aiguilles")
    colline(f, ((-8, 226), (90, 206), (200, 204), (318, 222)), "led")
    for bas in (-90, -20, 45, 105, 165, 230, 300, 390):
        haut = 155 + (bas - 155) * 0.34
        y = 211 + abs(haut - 150) * 0.10
        f.trait(((haut, y), ((haut + bas) / 2, (y + 318) / 2), (bas, 318)), "parquet", (2, 9))


def oceanside(f):
    """L'océan : grand soleil couchant posé sur la mer, voilier, plage."""
    f.fond("aube")
    f.ovale(176, 150, 72, 72, "accent")
    f.rectangle(-DEBORD, 152, COTE + DEBORD, COTE + DEBORD, "mer")
    for y, l in ((164, 58), (178, 44), (192, 50), (206, 30), (220, 20)):
        f.rectangle(176 - l, y, 176 + l, y + 5, "accent")
    for x, y in ((30, 178), (282, 176), (22, 210), (262, 204), (290, 226), (108, 214)):
        f.trait(arc(x, y, 13, 7, pi, 0, 16), "ecran_allume", (3, 3))
    # Voilier
    f.forme(((44, 172), (118, 172), (104, 190), (58, 190)), "noyer")
    f.forme(((82, 72), (82, 166), (122, 166)), "blanc_meuble")
    f.forme(((76, 88), (76, 166), (44, 166)), "blanc_meuble")
    colline(f, ((-8, 240), (70, 252), (160, 238), (240, 252), (318, 236)), "blanc_meuble")
    colline(f, ((-8, 250), (70, 263), (160, 249), (240, 263), (318, 247)), "tapis")


def rainy_forest(f):
    """La forêt sous la pluie : sapins sombres dans la brume, traits de pluie serrés."""
    f.fond("brume")
    for x, h in ((20, 128), (66, 150), (116, 124), (160, 156), (206, 130), (252, 152), (292, 126)):
        sapin(f, x, 236, h, "aiguilles")
    f.rectangle(-DEBORD, 218, COTE + DEBORD, COTE + DEBORD, "aiguilles")
    for x, h in ((58, 178), (150, 146), (244, 190)):
        sapin(f, x, 286, h, "sapin")
    colline(f, ((-8, 280), (100, 272), (210, 282), (318, 272)), "sapin")
    nuage(f, 96, 52, 1.5, "blanc_meuble")
    nuage(f, 222, 42, 1.4, "blanc_meuble")
    for rang in range(5):
        for k in range(7):
            x, y = 26 + 44 * k + 22 * (rang % 2), 72 + 46 * rang
            if x < COTE - 6:
                f.trait(((x, y), (x - 5, y + 13), (x - 10, y + 26)), "blanc_meuble", (3, 3))


def cat_caffe(f):
    """Le chat au café : un chat noir assis devant une grande tasse fumante."""
    f.fond("parquet")
    f.ovale(128, 128, 104, 104, "papier")
    # Queue, corps, tête, oreilles
    f.trait(courbe(((92, 230), (48, 226), (24, 198), (30, 164), (48, 156))), "ecran", (20, 13))
    f.forme(courbe(((62, 240), (66, 190), (88, 150), (112, 138), (138, 150), (160, 190),
                    (164, 240))), "ecran")
    f.ovale(112, 112, 45, 39, "ecran")
    f.forme(((70, 104), (72, 48), (106, 78)), "ecran")
    f.forme(((154, 104), (152, 48), (118, 78)), "ecran")
    for x in (95, 129):
        f.ovale(x, 110, 9, 10, "papier")
        f.ovale(x, 110, 3, 8, "ecran")
    f.forme(((107, 124), (117, 124), (112, 130)), "aube")
    f.trait(arc(112, 142, 32, 10, pi, 2 * pi, 24), "accent", (8, 8))
    # Table, soucoupe et tasse
    f.rectangle(-DEBORD, 238, COTE + DEBORD, COTE + DEBORD, "noyer")
    f.ovale(226, 254, 58, 10, "tapis")
    f.trait(arc(268, 206, 19, 18, -pi / 2, pi / 2, 24), "blanc_meuble", (9, 9))
    f.forme([(180, 178), (272, 178), *courbe(((272, 184), (264, 230), (244, 252))),
             *courbe(((208, 252), (188, 230), (180, 184)))], "blanc_meuble")
    f.ovale(226, 178, 46, 9, "tapis")
    f.ovale(226, 179, 39, 6, "noyer")
    for x in (210, 240):
        f.trait(courbe(((x, 164), (x - 9, 146), (x + 7, 126), (x - 3, 104))), "blanc_meuble",
                (8, 3))


def morning_rain(f):
    """La pluie du matin : parapluie rouge, soleil pâle derrière un nuage, gouttes, flaque."""
    f.fond("papier")
    f.ovale(248, 62, 34, 34, "led")
    nuage(f, 208, 92, 1.35, "blanc_meuble")
    nuage(f, 66, 58, 1.1, "blanc_meuble")
    f.rectangle(-DEBORD, 262, COTE + DEBORD, COTE + DEBORD, "ciel")
    for x, y in ((34, 92), (82, 78), (24, 156), (22, 222), (278, 128), (288, 186), (270, 232),
                 (232, 118), (122, 72), (56, 122)):
        f.forme([(x, y - 14), *arc(x, y + 3, 7, 7, 0.45, -pi - 0.45, 20)], "mer")
    # Parapluie : manche, toile à quatre pans
    f.trait([(155, 122), (155, 190), (155, 256), *arc(168, 256, 13, 13, pi, 2 * pi, 16)[1:]],
            "noyer", (7, 7))
    toile = arc(155, 196, 100, 92, 0, pi, 48)
    bas = []
    for k in range(4):
        bas += arc(80 + 50 * k, 196, 25, 13, pi, 0, 12)[(1 if k else 0):]
    f.forme([*toile, *bas[1:-1]], "accent")
    f.trait(((155, 90), (155, 98), (155, 106)), "noyer", (6, 6))
    for x in (105, 205):
        f.trait(courbe(((155, 104), ((155 + x) / 2 + (x - 155) * 0.22, 134), (x, 194))), "aube",
                (2, 4))
    for rx, ry in ((74, 13), (44, 7)):
        f.trait(arc(160, 284, rx, ry, 0, 2 * pi, 48), "blanc_meuble", (3, 3))


# Identifiant du catalogue (src/musique/catalogue.ts) : coin de la scène dans l'image, dessin,
# couleur unie du dos et des tranches.
POCHETTES = {
    "countryside": ((378, 8), countryside, "plante"),
    "oceanside": ((704, 8), oceanside, "mer"),
    "rainy-forest": ((378, 334), rainy_forest, "sapin"),
    "cat-caffe": ((704, 334), cat_caffe, "parquet"),
    "morning-rain": ((378, 660), morning_rain, "papier"),
}
NUANCIER = (712, 668, 56)                       # x, y du premier carré uni, côté
NUANCIER_CUBE = (712, 740, 32)                  # de même, pour les cases du cube


def place_scene(morceau):
    """Place de la scène d'un morceau dans l'image : x, y (depuis le haut), largeur, hauteur."""
    return (*POCHETTES[morceau][0], COTE, COTE)


def point_uni(morceau):
    """Point de l'image (pixels) au milieu du carré uni d'un morceau."""
    x, y, c = NUANCIER
    return x + c * (list(POCHETTES).index(morceau) + 0.5), y + c / 2


def point_cube(teinte):
    """Point de l'image (pixels) au milieu du carré uni d'une couleur de CUBE."""
    x, y, c = NUANCIER_CUBE
    return x + c * (list(CUBE).index(teinte) + 0.5), y + c / 2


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


def alleger(chemin):
    """Réécrit le PNG, plus léger : les aplats gardent leur couleur exacte, les pixels de
    transition entre deux aplats sont arrondis à PAS_TRANSITION près, et les lignes sont
    compressées sans filtre, ce qui convient mieux à des aplats."""
    image = bpy.data.images.load(str(chemin))
    l, h = image.size
    rvba = np.empty(l * h * 4, dtype=np.float32)
    image.pixels.foreach_get(rvba)
    bpy.data.images.remove(image)
    pixels = np.rint(rvba.reshape(h, l, 4)[::-1, :, :3] * 255).astype(np.int32)
    code = pixels @ (65536, 256, 1)
    aplats = [int(c.lstrip("#"), 16) for c in (*PALETTE.values(), *TEINTES.values(), *CUBE.values())]
    arrondi = np.minimum(np.rint(pixels / PAS_TRANSITION) * PAS_TRANSITION, 255)
    pixels = np.where(np.isin(code, aplats)[:, :, None], pixels, arrondi).astype(np.uint8)

    def bloc(genre, donnees):
        corps = genre + donnees
        return struct.pack(">I", len(donnees)) + corps + struct.pack(">I", zlib.crc32(corps))

    lignes_png = b"".join(b"\0" + ligne.tobytes() for ligne in pixels)
    chemin.write_bytes(b"\x89PNG\r\n\x1a\n"
                       + bloc(b"IHDR", struct.pack(">IIBBBBB", l, h, 8, 2, 0, 0, 0))
                       + bloc(b"sRGB", b"\0")
                       + bloc(b"IDAT", zlib.compress(lignes_png, 9)) + bloc(b"IEND", b""))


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
    """Dessine et rend l'affiche et les pochettes dans `chemin` (PNG)."""
    if len(TEINTES) > 6:
        raise RuntimeError(f"ERREUR : {len(TEINTES)} teintes propres (6 au plus, règle 39)")
    chemin = Path(chemin).resolve()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nettoyer()
    scene = bpy.data.scenes.new(SCENE)
    # Fond du pin, étendu au-delà de l'affiche : aucune autre couleur ne déborde sur son bord.
    fond = Feuille(scene, (0, 0, *IMAGE))
    fond.rectangle(0, 0, *IMAGE, "blanc_meuble")
    affiche_pin(Feuille(scene, PIN))
    x, y, c = NUANCIER
    for k, (morceau, (_, dessin, unie)) in enumerate(POCHETTES.items()):
        dessin(Feuille(scene, place_scene(morceau), DEBORD))
        fond.rectangle(x + c * k, y, x + c * (k + 1), y + c, unie)
    x, y, c = NUANCIER_CUBE
    for k, teinte in enumerate(CUBE):
        fond.rectangle(x + c * k, y, x + c * (k + 1), y + c, f"cube_{teinte}")
    regler(scene, chemin)
    bpy.ops.render.render(write_still=True, scene=SCENE)
    nettoyer()
    alleger(chemin)
    octets = chemin.stat().st_size
    print(f"Affiches : {chemin.name} ({IMAGE[0]} x {IMAGE[1]}, {octets} octets)")
    if octets > OCTETS_MAX:
        raise RuntimeError(f"ERREUR : {octets} octets ({OCTETS_MAX} au plus, règle 39)")
