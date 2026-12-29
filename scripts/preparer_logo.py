# -*- coding: utf-8 -*-
"""Prépare le logo officiel pour les fonds colorés (supprime le fond noir).

Le fichier `logo_mairie.png` à la racine sert d'icône d'application et de
source ; ce script en dérive `assets/logo_mairie.png` (fond transparent),
utilisé dans l'interface (accueil, en-tête) pour se fondre dans les bandeaux
verts et éviter un cadre noir disgracieux.
"""
from pathlib import Path

from PIL import Image

RACINE = Path(__file__).resolve().parent.parent


def rendre_transparent(source: Path, dest: Path):
    im = Image.open(source).convert("RGBA")
    pixels = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, _ = pixels[x, y]
            m = max(r, g, b)
            if m <= 10:
                pixels[x, y] = (r, g, b, 0)
            elif m < 48:
                # bord doux du fond noir : alpha progressif, couleur éclaircie
                a = int(255 * (m - 10) / 38)
                k = 255 / max(1, m)
                pixels[x, y] = (min(255, int(r * k)), min(255, int(g * k)),
                                min(255, int(b * k)), a)
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest)
    print("logo transparent :", dest, im.size)


if __name__ == "__main__":
    rendre_transparent(RACINE / "logo_mairie.png", RACINE / "assets" / "logo_mairie.png")
