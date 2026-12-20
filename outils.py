# -*- coding: utf-8 -*-
"""Petits utilitaires d'interface : journal, champs, boîtes de dialogue, sélection.

Choix de conception : pas de MDDropdownMenu (instable sur Android), pas de
suggestions clavier (source de fermetures inattendues) : la sélection se fait
dans une fenêtre simple (ModalView + boutons Kivy).
"""
import datetime
import traceback

from kivy.base import ExceptionHandler, ExceptionManager
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex as hexa

import config

VERT = "008751"
JAUNE = "FCD116"
ROUGE = "E8112D"
ORANGE = "EF6C00"
VIOLET = "6A1B9A"
TURQUOISE = "00897B"
CREME = "FFF8E1"
GRIS = "455A64"


def couleur(h, alpha=1):
    r, g, b, _ = hexa(h)
    return (r, g, b, alpha)


# ----------------------------------------------------------------- journal
def journal(message):
    try:
        with open(config.fichier_journal(), "a", encoding="utf-8") as fh:
            fh.write("[%s] %s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), message))
    except Exception:
        pass


class GestionnaireErreurs(ExceptionHandler):
    """Empêche l'application de se fermer sur une erreur Python dans l'interface."""

    def handle_exception(self, inst):
        journal("ERREUR :\n" + "".join(traceback.format_exception(type(inst), inst, inst.__traceback__)))
        try:
            boite_message("Une erreur est survenue",
                          "L'action a échoué mais l'application continue.\n\n%s" % inst)
        except Exception:
            pass
        return ExceptionManager.PASS


def installer_gestionnaire_erreurs():
    ExceptionManager.add_handler(GestionnaireErreurs())


# ----------------------------------------------------------------- widgets
def etiquette(texte, taille=15, gras=False, couleur_hex=GRIS, centre=False):
    from kivymd.uix.label import MDLabel
    lbl = MDLabel(text=texte, font_size=sp(taille), bold=gras, theme_text_color="Custom",
                  text_color=couleur(couleur_hex), size_hint_y=None,
                  halign="center" if centre else "left")
    lbl.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
    lbl.bind(texture_size=lambda w, v: setattr(w, "height", max(v[1], dp(20))))
    return lbl


def champ(indice, texte="", multiligne=False, filtre=None):
    from kivymd.uix.textfield import MDTextField
    tf = MDTextField(hint_text=indice, text=texte, mode="rectangle",
                     multiline=multiligne, size_hint_y=None)
    try:
        tf.keyboard_suggestions = False
    except Exception:
        pass
    if filtre:
        tf.input_filter = filtre
    return tf


def bouton(texte, action, couleur_hex=VERT, largeur=None):
    from kivymd.uix.button import MDRaisedButton
    kw = {"size_hint_x": 1}
    if largeur:
        kw["size_hint_x"] = None
        kw["width"] = largeur
    b = MDRaisedButton(text=texte, md_bg_color=couleur(couleur_hex),
                       theme_text_color="Custom", text_color=(1, 1, 1, 1), **kw)
    b.bind(on_release=lambda *_: action())
    return b


def carte(titre, couleur_hex):
    """Carte avec titre coloré. Retourne (carte, boîte_contenu)."""
    from kivymd.uix.card import MDCard
    c = MDCard(orientation="vertical", padding=dp(12), spacing=dp(12), size_hint_y=None,
               radius=[dp(14)], elevation=4, md_bg_color=(1, 1, 1, 1))
    c.bind(minimum_height=c.setter("height"))
    bandeau = etiquette(titre, taille=16, gras=True, couleur_hex=couleur_hex)
    c.add_widget(bandeau)
    return c, c


# ----------------------------------------------------------------- dialogues
def boite_message(titre, texte, bouton_ok="OK"):
    from kivymd.uix.button import MDFlatButton
    from kivymd.uix.dialog import MDDialog
    d = MDDialog(title=titre, text=texte,
                 buttons=[MDFlatButton(text=bouton_ok, on_release=lambda *_: d.dismiss())])
    d.open()
    return d


def choisir(titre, options, rappel, couleur_hex=VERT):
    """Fenêtre de choix. options = liste de libellés ; rappel(indice)."""
    vue = ModalView(size_hint=(0.92, 0.8), auto_dismiss=True,
                    background_color=(0, 0, 0, 0.55), background="")
    fond = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
    from kivy.graphics import Color, RoundedRectangle

    def dessiner(*_):
        fond.canvas.before.clear()
        with fond.canvas.before:
            Color(1, 1, 1, 1)
            RoundedRectangle(pos=fond.pos, size=fond.size, radius=[dp(14)])
    fond.bind(pos=dessiner, size=dessiner)

    fond.add_widget(etiquette(titre, taille=17, gras=True, couleur_hex=couleur_hex))
    sv = ScrollView(do_scroll_x=False)
    liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
    liste.bind(minimum_height=liste.setter("height"))

    def creer(i, libelle):
        b = Button(text=libelle, size_hint_y=None, halign="left", valign="middle",
                   background_normal="", background_color=couleur(couleur_hex, 0.12),
                   color=couleur(GRIS), font_size=sp(15), padding=(dp(12), dp(8)))
        b.bind(width=lambda w, v: setattr(w, "text_size", (v - dp(24), None)))
        b.bind(texture_size=lambda w, v: setattr(w, "height", max(dp(50), v[1] + dp(20))))

        def choisi(*_):
            vue.dismiss()
            rappel(i)
        b.bind(on_release=choisi)
        return b

    for i, o in enumerate(options):
        liste.add_widget(creer(i, o))
    sv.add_widget(liste)
    fond.add_widget(sv)
    fermer = Button(text="Annuler", size_hint_y=None, height=dp(46), background_normal="",
                    background_color=couleur(ROUGE), color=(1, 1, 1, 1), font_size=sp(15))
    fermer.bind(on_release=lambda *_: vue.dismiss())
    fond.add_widget(fermer)
    vue.add_widget(fond)
    vue.open()
    return vue
