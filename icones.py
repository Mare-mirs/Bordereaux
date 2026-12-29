# -*- coding: utf-8 -*-
"""Icônes de l'interface.

L'application embarque une police Material Design Icons réduite aux seuls
dessins utilisés (assets/fonts/materiel-icones.ttf, ~5 Ko). Pour ajouter
une icône : ajouter son nom dans scripts/creer_police_icones.py, relancer
le script, puis compléter CODES ci-dessous avec le code affiché.
"""
from __future__ import annotations

from kivy.core.text import LabelBase
from kivy.metrics import dp
from kivy.properties import ColorProperty, StringProperty
from kivy.uix.label import Label

import config

POLICE = "MaterielIcones"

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

_enregistree = False


def enregistrer_police() -> None:
    """Déclare la police d'icônes auprès de Kivy (à faire une seule fois)."""
    global _enregistree
    if _enregistree:
        return
    LabelBase.register(name=POLICE, fn_regular=str(config.ressource("assets/fonts/materiel-icones.ttf")))
    _enregistree = True


class Icone(Label):
    """Un pictogramme Material Design (s'utilise comme un Label)."""

    nom = StringProperty("information-outline")
    couleur = ColorProperty([1, 1, 1, 1])

    def __init__(self, nom="information-outline", taille=24, couleur=(1, 1, 1, 1), **kw):
        enregistrer_police()
        kw.setdefault("halign", "center")
        kw.setdefault("valign", "middle")
        kw.setdefault("font_name", POLICE)
        kw.setdefault("font_size", dp(taille))
        super().__init__(nom=nom, couleur=couleur, **kw)
        self.bind(nom=self._maj, couleur=self._maj, font_size=self._maj)
        self._maj()

    def _maj(self, *_):
        code = CODES.get(self.nom)
        self.text = chr(code) if code else ""
        self.color = self.couleur


def icone(nom, taille=24, couleur=(1, 1, 1, 1)) -> Icone:
    """Raccourci de construction."""
    return Icone(nom=nom, taille=taille, couleur=couleur)
