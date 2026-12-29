# -*- coding: utf-8 -*-
"""Crée la police d'icônes réduite de l'application (`assets/fonts/materiel-icones.ttf`).

L'interface utilise une quarantaine d'icônes tirées de Material Design Icons
(https://pictogrammers.com, licence Pictogrammers Free License). Au lieu
d'embarquer la police complète (1,3 Mo), on n'en garde que les dessins
réellement utilisés (quelques Ko).

Pour la régénérer :
    python scripts/creer_police_icones.py <materialdesignicons-webfont.ttf>
    python scripts/creer_police_icones.py            # réutilise CODES ci-dessous
"""
from __future__ import annotations

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Nom Material Design -> point de code Unicode (table officielle de la police)
CODES = {
    "arrow-left": 0xf004d,
    "chevron-left": 0xf0141,
    "chevron-right": 0xf0142,
    "plus": 0xf0415,
    "close": 0xf0156,
    "check-bold": 0xf0e1e,
    "check-circle": 0xf05e0,
    "file-document-outline": 0xf09ee,
    "file-document-plus-outline": 0xf1a9e,
    "file-word-outline": 0xf103e,
    "file-export-outline": 0xf102e,
    "folder-open": 0xf0770,
    "folder-multiple-outline": 0xf0255,
    "send": 0xf048a,
    "tray-arrow-up": 0xf011d,
    "calendar-month": 0xf0e17,
    "calendar-check": 0xf00ef,
    "magnify": 0xf0349,
    "pencil": 0xf03eb,
    "delete-outline": 0xf09e7,
    "share-variant": 0xf0497,
    "eye-outline": 0xf06d0,
    "menu-down": 0xf035d,
    "counter": 0xf0199,
    "refresh": 0xf0450,
    "information-outline": 0xf02fd,
    "alert": 0xf0026,
    "format-list-bulleted": 0xf0279,
    "account-tie-outline": 0xf10ca,
    "paperclip": 0xf03e2,
    "message-text-outline": 0xf036a,
    "signature": 0xf0dfb,
    "office-building": 0xf0991,
    "numeric": 0xf03a0,
    "text-box-outline": 0xf09ed,
    "content-copy": 0xf018f,
    "content-save": 0xf0193,
    "book-open-variant": 0xf14f7,
    "tune-variant": 0xf1542,
    "circle-medium": 0xf09de,
}


def main() -> None:
    from fontTools import subset

    police = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if not police or not police.is_file():
        raise SystemExit(__doc__)

    sortie = RACINE / "assets" / "fonts" / "materiel-icones.ttf"
    options = subset.Options()
    options.layout_features = ["*"]
    options.name_IDs = [1, 2, 3, 4, 6]
    options.drop_tables += ["DSIG"]
    sous_ensemble = subset.Subsetter(options)
    sous_ensemble.populate(unicodes=list(CODES.values()))
    police_chargee = subset.load_font(str(police), options)
    sous_ensemble.subset(police_chargee)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    subset.save_font(police_chargee, str(sortie), options)

    print(f"Écrite : {sortie} ({sortie.stat().st_size // 1024} Ko, {len(CODES)} icônes)")


if __name__ == "__main__":
    main()
