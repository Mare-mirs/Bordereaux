# -*- coding: utf-8 -*-
"""Widgets au style « relief » : cartes, boutons 3D, puces, champs de saisie.

Principe : chaque élément en relief dessine une ombre, une tranche foncée
(le bord, sous l'élément) et une face claire. Au toucher, la face s'enfonce.
La tranche et l'ombre sont dessinées SOUS le widget : prévoir un espacement
d'au moins 8 dp autour des boutons.
"""
from __future__ import annotations

from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ColorProperty, NumericProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

import style
from icones import Icone
from style import BORDURE, CREUX, ENCRE, ERREUR, GRIS, GRIS_CLAIR, VERT_FONCE, clair, sombre


class ImeSafeTextInput(TextInput):
    """Empêche Kivy 2.x de doubler le texte en cours de composition (clavier Android)."""

    def _retirer_composition(self):
        composition = self._ime_composition
        curseur = self._ime_cursor
        if composition and curseur is not None:
            fin = self.cursor_index(curseur)
            debut = fin - len(composition)
            if debut >= 0 and self.text[debut:fin] == composition:
                index = self.cursor_index()
                self.text = self.text[:debut] + self.text[fin:]
                if index >= fin:
                    index -= len(composition)
                elif index > debut:
                    index = debut
                self.cursor = self.get_cursor_from_index(index)
        self._ime_composition = ""
        self._ime_cursor = None

    def keyboard_on_textinput(self, window, text):
        self._retirer_composition()
        return super().keyboard_on_textinput(window, text)

    def _unbind_keyboard(self):
        super()._unbind_keyboard()
        self._retirer_composition()


def etiquette(texte, taille=13, couleur=ENCRE, gras=True, halign="left", hauteur=None) -> Label:
    """Label à hauteur ajustée automatiquement au texte."""
    lbl = Label(text=texte, bold=gras, color=couleur, font_size=sp(taille), halign=halign,
                valign="middle", size_hint_y=None)
    lbl.bind(size=lambda i, s: setattr(i, "text_size", (s[0], None)))
    lbl.bind(texture_size=lambda i, t: setattr(i, "height", max(hauteur or 0, t[1] + dp(4))))
    return lbl


def bande_tricolore(hauteur=dp(5)) -> BoxLayout:
    """Bande horizontale aux couleurs du drapeau du Bénin."""
    bande = BoxLayout(size_hint_y=None, height=hauteur)
    couleurs = (style.VERT_DRAPEAU, style.OR, style.ROUGE_DRAPEAU)
    with bande.canvas.before:
        for coul in couleurs:
            Color(*coul)
        rects = [Rectangle() for _ in couleurs]

    def dessiner(inst, valeur):
        x, y = inst.pos
        w, h = inst.size
        for k, rect in enumerate(rects):
            rect.pos = (x + k * w / 3, y)
            rect.size = (w / 3 + 1, h)

    bande.bind(pos=dessiner, size=dessiner)
    return bande


# --------------------------------------------------------------------------
# Relief
# --------------------------------------------------------------------------
class Raised(BoxLayout):
    """Conteneur en relief (carte, bouton, barre de titre)."""

    face_color = ColorProperty([1, 1, 1, 1])
    edge_color = ColorProperty([0, 0, 0, 0])      # alpha 0 => tranche calculée
    border_color = ColorProperty([0, 0, 0, 0])
    border_width = NumericProperty(0)
    depth = NumericProperty(dp(5))
    radius = NumericProperty(dp(18))
    sunk = BooleanProperty(False)

    def __init__(self, auto_height=False, **kw):
        super().__init__(**kw)
        if auto_height:
            self.size_hint_y = None
            self.bind(minimum_height=self.setter("height"))
        for p in ("pos", "size", "face_color", "edge_color", "border_color", "border_width",
                  "depth", "radius", "sunk"):
            self.bind(**{p: self._dessiner})
        self._dessiner()

    def _dessiner(self, *_):
        c = self.canvas.before
        c.clear()
        x, y = self.pos
        w, h = self.size
        if w <= 2 or h <= 2:
            return
        d = self.depth
        r = max(0, min(self.radius, h / 2, w / 2))
        off = d * 0.8 if self.sunk else 0
        face = self.face_color
        edge = self.edge_color if self.edge_color[3] > 0 else sombre(face)
        with c:
            k = 0.5 if self.sunk else 1
            for g, a in ((dp(7), .04), (dp(4.5), .05), (dp(2.5), .07)):
                Color(0.06, 0.09, 0.16, a * k)
                RoundedRectangle(pos=(x - g, y - d - g - dp(1.5)), size=(w + 2 * g, h + 2 * g),
                                 radius=[r + g])
            if d > 0:
                Color(*edge)
                RoundedRectangle(pos=(x, y - d), size=(w, h), radius=[r])
            Color(*face)
            RoundedRectangle(pos=(x, y - off), size=(w, h), radius=[r])
            Color(1, 1, 1, .10)
            RoundedRectangle(pos=(x, y - off + h * .55), size=(w, h * .45), radius=[r, r, 0, 0])
            if w - r * 1.4 > 0 and r > 0:
                Color(1, 1, 1, .32)
                RoundedRectangle(pos=(x + r * .7, y - off + h - dp(3)), size=(w - r * 1.4, dp(1.6)),
                                 radius=[dp(1)])
            if self.border_width > 0 and self.border_color[3] > 0:
                Color(*self.border_color)
                Line(rounded_rectangle=(x, y - off, w, h, r), width=self.border_width)


class Btn3D(ButtonBehavior, Raised):
    """Bouton 3D : texte et/ou icône, face qui s'enfonce au toucher."""

    text = StringProperty("")
    text_color = ColorProperty([1, 1, 1, 1])
    font_size_sp = NumericProperty(15)
    icone = StringProperty("")           # nom d'icône, vide = pas d'icône
    halign = StringProperty("center")

    def __init__(self, with_label=True, **kw):
        kw.setdefault("padding", [dp(10), dp(6)])
        kw.setdefault("depth", dp(5))
        kw.setdefault("radius", dp(16))
        super().__init__(**kw)
        self._ligne = None
        if with_label:
            self._ligne = BoxLayout(spacing=0)
            self._lbl = Label(text=self.text, bold=True, color=self.text_color,
                              font_size=sp(self.font_size_sp), halign=self.halign, valign="middle")
            self._lbl.bind(size=lambda i, s: setattr(i, "text_size", (s[0], s[1])))
            self._ligne.add_widget(self._lbl)
            self._icone_w = Icone(nom=self.icone, taille=self.font_size_sp + 4,
                                  couleur=self.text_color, size_hint_x=None, width=0, opacity=0)
            self._ligne.add_widget(self._icone_w)
            self.add_widget(self._ligne)
            for p in ("text", "text_color", "font_size_sp", "halign", "icone"):
                self.bind(**{p: self._synchroniser})
            self._synchroniser()
        self._padding_base = list(self.padding)
        self.bind(state=self._appuyer)

    def _synchroniser(self, *_):
        self._lbl.text = self.text
        self._lbl.color = self.text_color
        self._lbl.font_size = sp(self.font_size_sp)
        self._lbl.halign = self.halign
        self._lbl.text_size = self._lbl.size
        actif = bool(self.icone)
        self._icone_w.nom = self.icone
        self._icone_w.couleur = self.text_color
        self._icone_w.font_size = sp(self.font_size_sp + 4)
        self._icone_w.width = dp(self.font_size_sp + 10) if actif else 0
        self._icone_w.opacity = 1 if actif else 0
        self._ligne.spacing = dp(8) if actif else 0

    def _appuyer(self, _inst, etat):
        self.sunk = etat == "down"
        p = self._padding_base
        dec = dp(4)
        if self.sunk:
            self.padding = [p[0], p[1] + dec, p[2], max(0, p[3] - dec)]
        else:
            self.padding = list(p)


class Chip3D(Btn3D):
    """Puce à deux états : choisie (couleur pleine) / non choisie (blanche bordée)."""

    selected = BooleanProperty(False)
    accent = ColorProperty([.04, .48, .29, 1])

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(selected=self._appliquer, accent=self._appliquer)
        self._appliquer()

    def _appliquer(self, *_):
        if self.selected:
            self.face_color = self.accent
            self.edge_color = sombre(self.accent)
            self.text_color = [1, 1, 1, 1]
            self.border_width = 0
        else:
            self.face_color = [1, 1, 1, 1]
            self.edge_color = BORDURE
            self.text_color = ENCRE
            self.border_color = clair(self.accent, .45)
            self.border_width = dp(1.4)


class Tuile3D(Chip3D):
    """Grande tuile avec icône, titre et sous-titre (choix du type de bordereau)."""

    def __init__(self, nom_icone, titre, sous_titre="", **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("padding", [dp(8), dp(10), dp(8), dp(8)])
        kw.setdefault("spacing", dp(2))
        kw.setdefault("radius", dp(20))
        kw.setdefault("depth", dp(6))
        super().__init__(with_label=False, **kw)
        self._icone = Icone(nom=nom_icone, taille=32, couleur=self.text_color, size_hint_y=.46,
                            pos_hint={"center_x": .5})
        self._titre = Label(text=titre, bold=True, color=self.text_color, font_size=sp(13.5),
                            halign="center", valign="middle", size_hint_y=None, height=dp(20))
        self._titre.bind(size=lambda i, s: setattr(i, "text_size", (s[0], s[1])))
        self.add_widget(self._icone)
        self.add_widget(self._titre)
        self._sous = None
        if sous_titre:
            self._sous = Label(text=sous_titre, color=self.text_color, font_size=sp(10.5),
                               halign="center", valign="middle", size_hint_y=None, height=dp(15))
            self._sous.bind(size=lambda i, s: setattr(i, "text_size", (s[0], s[1])))
            self.add_widget(self._sous)
        self.bind(text_color=self._teinter, selected=self._teinter)
        self._teinter()

    def _teinter(self, *_):
        self._icone.couleur = self.text_color
        self._titre.color = self.text_color
        if self._sous is not None:
            self._sous.color = self.text_color


class LigneBouton3D(ButtonBehavior, Raised):
    """Ligne cliquable en relief (listes de choix, résultats)."""

    def __init__(self, titre, sous_titre="", accent=VERT_FONCE, **kw):
        kw.setdefault("orientation", "vertical")
        kw.setdefault("face_color", [1, 1, 1, 1])
        kw.setdefault("edge_color", BORDURE)
        kw.setdefault("border_color", clair(accent, .45))
        kw.setdefault("border_width", dp(1.4))
        kw.setdefault("depth", dp(4))
        kw.setdefault("radius", dp(14))
        kw.setdefault("padding", [dp(14), dp(8), dp(12), dp(8)])
        kw.setdefault("spacing", dp(2))
        super().__init__(auto_height=True, **kw)
        self.add_widget(etiquette(titre, 14, ENCRE))
        if sous_titre:
            self.add_widget(etiquette(sous_titre, 11.5, GRIS, False))
        self.bind(state=self._enfoncer)

    def _enfoncer(self, _inst, etat):
        self.sunk = etat == "down"


def icone_bouton(nom_icone, accent, largeur=54, taille=26, **kw) -> Btn3D:
    """Bouton carré avec une seule icône (calendrier, compteur…)."""
    b = Btn3D(with_label=False, size_hint_x=None, width=dp(largeur), face_color=accent,
              radius=dp(14), padding=0, **kw)
    b.add_widget(Widget())
    b.add_widget(Icone(nom=nom_icone, taille=taille, pos_hint={"center_y": .5}))
    b.add_widget(Widget())
    return b


class Inset(BoxLayout):
    """Zone de saisie « en creux » : fond clair, bord coloré au focus, rouge en erreur."""

    accent = ColorProperty([.04, .48, .29, 1])
    focused = BooleanProperty(False)
    error = BooleanProperty(False)
    radius = NumericProperty(dp(13))

    def __init__(self, **kw):
        super().__init__(**kw)
        for p in ("pos", "size", "accent", "focused", "error"):
            self.bind(**{p: self._dessiner})
        self._dessiner()

    def _dessiner(self, *_):
        c = self.canvas.before
        c.clear()
        x, y = self.pos
        w, h = self.size
        r = self.radius
        with c:
            Color(*CREUX)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            Color(0, 0, 0, .07)
            RoundedRectangle(pos=(x, y + h - dp(6)), size=(w, dp(6)), radius=[r, r, 0, 0])
            Color(1, 1, 1, .95)
            Line(points=[x + r, y + .5, x + w - r, y + .5], width=1)
            if self.error:
                Color(*ERREUR)
                Line(rounded_rectangle=(x, y, w, h, r), width=dp(2))
            elif self.focused:
                Color(*self.accent)
                Line(rounded_rectangle=(x, y, w, h, r), width=dp(2.2))
            else:
                Color(*BORDURE)
                Line(rounded_rectangle=(x, y, w, h, r), width=dp(1.2))


# --------------------------------------------------------------------------
# Champs du formulaire
# --------------------------------------------------------------------------
class Champ3D(BoxLayout):
    """Champ de formulaire lisible : libellé au-dessus, zone en creux, aide dessous.

    - libelle : texte au-dessus du champ (None pour masquer, ex. colonne date)
    - aide : phrase courte expliquant ce qu'il faut écrire
    - hint : exemple à l'intérieur du champ (texte indicatif)
    - multiligne : zone de texte sur plusieurs lignes
    - bouton / on_bouton : bouton carré à droite (calendrier, liste…)
    """

    def __init__(self, libelle, value="", accent=VERT_FONCE, aide="", hint="",
                 multiligne=False, hauteur=None, filtre=None, type_clavier="text",
                 bouton=None, on_bouton=None, on_change=None, on_validate=None,
                 on_focus=None, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, spacing=dp(5), **kw)
        self.bind(minimum_height=self.setter("height"))
        self.accent = accent
        self.multiligne = multiligne
        self._on_change, self._on_validate, self._on_focus = on_change, on_validate, on_focus
        self.titre = None
        if libelle:
            self.titre = etiquette(libelle, 13, sombre(accent, .85))
            self.add_widget(self.titre)
        self.hauteur = hauteur or (dp(96) if multiligne else dp(54))
        ligne = BoxLayout(size_hint_y=None, height=self.hauteur, spacing=dp(10))
        self.inset = Inset(accent=accent)
        params = dict(
            text="" if value is None else str(value), multiline=multiligne, write_tab=False,
            hint_text=hint, font_size=sp(16 if multiligne else 17),
            background_normal="", background_active="", background_color=(0, 0, 0, 0),
            foreground_color=ENCRE, hint_text_color=GRIS_CLAIR, cursor_color=accent,
            selection_color=[accent[0], accent[1], accent[2], .3],
            padding=(dp(14), dp(10), dp(14), dp(10)) if multiligne else (dp(14), dp(12), dp(14), dp(8)),
            text_validate_unfocus=False, unfocus_on_touch=False, keyboard_suggestions=False,
            input_type="number" if type_clavier in ("number", "tel") else "null",
        )
        if filtre:
            params["input_filter"] = filtre
        self.input = ImeSafeTextInput(**params)
        self.inset.add_widget(self.input)
        ligne.add_widget(self.inset)
        if bouton and on_bouton:
            b = icone_bouton(bouton, accent, largeur=54, taille=25)
            b.size_hint_y = None
            b.height = self.hauteur
            b.bind(on_release=lambda *_: on_bouton())
            ligne.add_widget(b)
        self.add_widget(ligne)
        self.aide_lbl = None
        if aide:
            self.aide_lbl = etiquette(aide, 11.5, GRIS, False)
            self.add_widget(self.aide_lbl)
        self.input.bind(text=self._texte, focus=self._focus, on_text_validate=self._valider)
        if not multiligne:
            self.input.bind(height=self._centrer)
            Clock.schedule_once(self._centrer, 0)

    # -- API commune des champs
    def get_value(self):
        return self.input.text

    def set_value(self, valeur):
        self.input.text = "" if valeur is None else str(valeur)

    def set_error(self, on=True):
        self.inset.error = on
        if self.titre is not None:
            self.titre.color = ERREUR if on else sombre(self.accent, .85)
        if self.aide_lbl is not None:
            self.aide_lbl.color = ERREUR if on else GRIS

    def focus_input(self):
        self.input.focus = True

    # -- interne
    def _centrer(self, *_):
        ti = self.input
        haut = max(dp(6), (ti.height - ti.line_height) / 2)
        ti.padding = [dp(14), haut, dp(14), 0]

    def _texte(self, *_):
        self.inset.error = False
        if self.titre is not None:
            self.titre.color = sombre(self.accent, .85)
        if self.aide_lbl is not None:
            self.aide_lbl.color = GRIS
        if self._on_change:
            self._on_change()

    def _focus(self, _inst, val):
        self.inset.focused = val
        if val:
            if self._on_focus:
                self._on_focus(self)
        elif not self.multiligne:
            propre = self.input.text.strip()
            if propre != self.input.text:
                self.input.text = propre

    def _valider(self, *_):
        if self._on_validate:
            Clock.schedule_once(lambda _dt: self._on_validate(self), .05)


class ChampDate3D(BoxLayout):
    """Ligne Date : Jour | Mois (choix) | Année, alignée sur une même hauteur."""

    def __init__(self, accent, on_mois, on_change=None, **kw):
        super().__init__(size_hint_y=None, height=dp(84), spacing=dp(8), **kw)
        self.accent = accent
        self._on_change = on_change
        self.jour = self._colonne("Jour", 74)
        self.inset_jour = Inset(accent=accent, size_hint_y=None, height=dp(54))
        self.input_jour = ImeSafeTextInput(
            multiline=False, write_tab=False, hint_text="JJ", font_size=sp(17),
            background_normal="", background_active="", background_color=(0, 0, 0, 0),
            foreground_color=ENCRE, hint_text_color=GRIS_CLAIR, cursor_color=accent,
            padding=(dp(8), dp(12), dp(8), dp(8)), input_type="number", input_filter="int",
            text_validate_unfocus=False, unfocus_on_touch=False, keyboard_suggestions=False)
        self.inset_jour.add_widget(self.input_jour)
        self.input_jour.bind(text=self._change, focus=lambda i, v: setattr(self.inset_jour, "focused", v))
        self.input_jour.bind(height=self._centrer)
        self.jour.add_widget(self.inset_jour)

        self.col_mois = BoxLayout(orientation="vertical", size_hint_x=1, size_hint_y=None,
                                  height=dp(84), spacing=dp(5))
        self.col_mois.add_widget(etiquette("Mois", 13, sombre(accent, .85)))
        self.btn_mois = Btn3D(text="janvier", icone="menu-down", face_color=[1, 1, 1, 1],
                              text_color=ENCRE, size_hint_y=None, height=dp(54), font_size_sp=14.5,
                              radius=dp(13), depth=dp(4), padding=[dp(8), dp(6)])
        self.btn_mois.edge_color = BORDURE
        self.btn_mois.border_color = clair(accent, .45)
        self.btn_mois.border_width = dp(1.4)
        self.btn_mois.bind(on_release=lambda *_: on_mois())
        self.col_mois.add_widget(self.btn_mois)

        self.annee = self._colonne("Année", 92)
        self.inset_annee = Inset(accent=accent, size_hint_y=None, height=dp(54))
        self.input_annee = ImeSafeTextInput(
            multiline=False, write_tab=False, hint_text="AAAA", font_size=sp(17),
            background_normal="", background_active="", background_color=(0, 0, 0, 0),
            foreground_color=ENCRE, hint_text_color=GRIS_CLAIR, cursor_color=accent,
            padding=(dp(8), dp(12), dp(8), dp(8)), input_type="number", input_filter="int",
            text_validate_unfocus=False, unfocus_on_touch=False, keyboard_suggestions=False)
        self.inset_annee.add_widget(self.input_annee)
        self.input_annee.bind(text=self._change, focus=lambda i, v: setattr(self.inset_annee, "focused", v))
        self.input_annee.bind(height=self._centrer)
        self.annee.add_widget(self.inset_annee)

        self.add_widget(self.jour)
        self.add_widget(self.col_mois)
        self.add_widget(self.annee)
        Clock.schedule_once(self._centrer, 0)

    def _colonne(self, libelle, largeur):
        col = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(largeur),
                        size_hint_y=None, height=dp(84), spacing=dp(5))
        col.add_widget(etiquette(libelle, 13, sombre(self.accent, .85)))
        return col

    def _centrer(self, *_):
        for ti in (self.input_jour, self.input_annee):
            haut = max(dp(6), (ti.height - ti.line_height) / 2)
            ti.padding = [dp(8), haut, dp(8), 0]

    def _change(self, *_):
        self.inset_jour.error = False
        self.inset_annee.error = False
        if self._on_change:
            self._on_change()

    def get_values(self):
        return self.input_jour.text, self.input_annee.text

    def set_values(self, jour, annee):
        self.input_jour.text = "" if jour is None else str(jour)
        self.input_annee.text = "" if annee is None else str(annee)

    def set_mois(self, mois):
        self.btn_mois.text = mois

    def set_error(self, on=True):
        self.inset_jour.error = on
        self.inset_annee.error = on

    def focus_input(self):
        self.input_jour.focus = True
