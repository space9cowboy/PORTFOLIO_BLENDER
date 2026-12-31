"""Palette du Studio (règle 1 de CONVENTIONS.md) et conversion sRGB -> linéaire.

Ce module ne dépend pas de bpy : il peut être testé avec python3 seul.
"""

PALETTE = {
    "mur_lumiere": "#E9D3BF",
    "mur_ombre": "#C8A68C",
    "parquet": "#D69A63",
    "brique": "#6B3A2A",
    "brique_joint": "#4A2A20",
    "blanc_meuble": "#F1ECE4",
    "noyer": "#5E3F2D",
    "tapis": "#E8D8C3",
    "chaise": "#DAD6CF",
    "chrome": "#B8BCC0",
    "accent": "#D4562B",
    "plante": "#6E8A48",
    "fenetre": "#FFF0D2",
    "led": "#FFB45C",
    "lisere": "#FFB45C",
    "fond": "#B7BDB2",
    "neon": "#FF2A38",
    "ecran": "#1E2126",
    "ecran_allume": "#8FB2FF",
    "papier": "#FFDC93",
    "affiches": "#C4B5A6",
    "jaune": "#F2B705",
}

# Couleur du soleil des aperçus (règle 9). Le ciel reprend la clé « fond ».
SOLEIL_APERCU = "#FFD9A8"


def composante_lineaire(c):
    """Convertit une composante sRGB (0 à 1) en linéaire (formule sRGB standard)."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_vers_lineaire(hexa):
    """Convertit « #RRGGBB » en triplet (r, v, b) linéaire."""
    h = hexa.lstrip("#")
    return tuple(composante_lineaire(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


def couleur(cle):
    """Couleur linéaire (r, v, b) d'une clé de palette."""
    return hex_vers_lineaire(PALETTE[cle])
