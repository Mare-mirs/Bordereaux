# -*- coding: utf-8 -*-
"""Boîtes de dialogue et fenêtres de l'application, toutes au style de la mairie.

Fenêtres maison (relief, textes français, calendrier en français) à la place
des composants KivyMD : messages, confirmations, choix dans une liste, bulle
de notification en bas d'écran.
"""
from __future__ import annotations

import datetime as dt

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView

from modeles import MOIS
from style import ENCRE, FOND, GRIS, INFO, ROUGE_DRAPEAU, VERT_FONCE, clair, sombre
from widgets3d import (
    Btn3D,
    Chip3D,
    LigneBouton3D,
    Raised,
    etiquette,
    icone_bouton,
)


class Dialogue(ModalView):
    """Fenêtre de message : titre, texte et boutons ([(libellé, action, couleur)]).

    Une action `None` ferme simplement la fenêtre. Les actions reçoivent la
    fenêtre en argument.
    """

    def __init__(self, titre, texte="", boutons=None, accent=VERT_FONCE, **kw):
        super().__init__(size_hint=(.92, None), auto_dismiss=True, background="",
                         background_color=[0, 0, 0, 0], overlay_color=[0, 0, 0, .55], **kw)
        carte = Raised(orientation="vertical", auto_height=True, size_hint=(1, None),
                       padding=[dp(18), dp(16), dp(18), dp(12)],
                       spacing=dp(12), radius=dp(22), depth=dp(0))
        carte.add_widget(etiquette(titre, 18, sombre(accent, .8)))
        if texte:
            lbl = etiquette(texte, 14, ENCRE, False)
            lbl.bind(width=lambda i, w: setattr(i, "text_size", (w, None)))
            carte.add_widget(lbl)
        boutons = boutons or [("OK", None, accent)]
        n = len(boutons)
        # Deux boutons (ou un seul) tiennent sur une ligne ; au-delà, il faut
        # empiler : sinon les libellés sont écrasés sur un écran de téléphone.
        vertical = n > 2
        if vertical:
            ligne = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10))
            ligne.height = n * dp(50) + (n - 1) * dp(10)
        else:
            ligne = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(10))
        for libelle, action, couleur in boutons:
            if vertical:
                b = Btn3D(text=libelle, font_size_sp=14, face_color=couleur, size_hint_y=None,
                          height=dp(50), halign="left", padding=[dp(16), dp(4)])
            else:
                b = Btn3D(text=libelle, font_size_sp=14, face_color=couleur, size_hint_x=1 / n)
            b.bind(on_release=lambda w, f=action, v=self: (v.dismiss(), f(v) if f else None))
            ligne.add_widget(b)
        carte.add_widget(ligne)
        self.add_widget(carte)
        # La fenêtre épouse la hauteur de la carte (calculée après mise en page)
        carte.bind(height=self._epouser)
        Clock.schedule_once(lambda _dt: self._epouser(carte, carte.height), 0)

    def _epouser(self, carte, hauteur):
        if hauteur:
            # `ModalView.window` n'existe qu'à partir de Kivy 2.3 : on passe
            # directement par Window pour rester compatible avec Kivy 2.2.1
            # (version utilisée dans l'APK Android).
            self.height = min(hauteur + dp(2), Window.height * .92)


class Bulle:
    """Message bref affiché en bas de l'écran."""

    _vue = None

    @classmethod
    def montrer(cls, texte, couleur=INFO):
        cls._fermer()
        # Un ModalView est toujours recentré par Kivy : pour placer le message
        # en bas de l'écran, on ajoute un calque transparent non modal par-dessus
        # la fenêtre (les touchers le traversent : il ne consomme aucun clic).
        from kivy.uix.anchorlayout import AnchorLayout
        vue = AnchorLayout(anchor_x="center", anchor_y="bottom", size_hint=(1, 1),
                           padding=[0, 0, 0, dp(16)])
        carte = Raised(size_hint=(.94, None), height=dp(58), face_color=clair(couleur, .15),
                       radius=dp(16), depth=dp(4), padding=[dp(16), dp(10)])
        lbl = Label(text=texte, bold=True, color=[1, 1, 1, 1], font_size=sp(14),
                    halign="center", valign="middle")
        lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        carte.add_widget(lbl)
        vue.add_widget(carte)
        Window.add_widget(vue)
        cls._vue = vue
        Clock.schedule_once(lambda _dt: cls._fermer(vue), 3.0)

    @classmethod
    def _fermer(cls, vue=None):
        cible = cls._vue if vue is None else vue
        if cible is None:
            return
        if cls._vue is cible:
            cls._vue = None
        try:
            Window.remove_widget(cible)
        except Exception:
            pass


def modale_ouverte():
    """Vrai si une fenêtre modale (dialogue, calendrier, choix) est affichée."""
    return any(isinstance(w, ModalView) for w in Window.children)


def boite_message(titre, texte, bouton_ok="OK", accent=VERT_FONCE):
    d = Dialogue(titre, texte, [(bouton_ok, None, accent)], accent=accent)
    d.open()
    return d


def confirmer(titre, texte, on_oui, libelle_oui="CONFIRMER", accent=ROUGE_DRAPEAU):
    """Demande confirmation avant une action irréversible."""
    d = Dialogue(titre, texte, [
        ("ANNULER", None, sombre(FOND, .5)),
        (libelle_oui, lambda v: on_oui(), accent),
    ], accent=accent)
    d.open()
    return d


def choisir(titre, options, rappel, accent=VERT_FONCE, details=None, consigne=""):
    """Fenêtre de choix : liste défilante en relief. `rappel(indice)` est appelé
    après fermeture de la fenêtre. `details` : sous-titre facultatif par option.
    """
    vue = ModalView(size_hint=(.94, .86), background="", background_color=[0, 0, 0, 0],
                    overlay_color=[0, 0, 0, .58])
    carte = Raised(orientation="vertical", padding=dp(14), spacing=dp(8), radius=dp(22), depth=dp(0))
    carte.add_widget(etiquette(titre, 17, sombre(accent, .82)))
    if consigne:
        carte.add_widget(etiquette(consigne, 11.5, GRIS, False))
    liste = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12),
                      padding=[0, dp(6), 0, dp(14)])
    liste.bind(minimum_height=liste.setter("height"))
    for i, o in enumerate(options):
        detail = details[i] if details else ""
        ligne = LigneBouton3D(o, detail, accent=accent)

        def choisi(_w, idx=i):
            vue.dismiss()
            # On attend le tour de boucle suivant : le nouveau dialogue (ou la
            # confirmation) ne doit pas recevoir le relâchement du toucher qui
            # vient de choisir la ligne, sinon il se referme aussitôt.
            Clock.schedule_once(lambda _dt: rappel(idx), 0)

        ligne.bind(on_release=choisi)
        liste.add_widget(ligne)
    sv = ScrollView(do_scroll_x=False, bar_width=dp(4), bar_color=accent)
    sv.add_widget(liste)
    carte.add_widget(sv)
    fermer = Btn3D(text="ANNULER", face_color=sombre(FOND, .55), text_color=ENCRE,
                   font_size_sp=13, size_hint_y=None, height=dp(48), radius=dp(12), depth=dp(4))
    fermer.bind(on_release=lambda *_: vue.dismiss())
    carte.add_widget(fermer)
    vue.add_widget(carte)
    vue.open()
    return vue


# --------------------------------------------------------------------------
# Calendrier en français
# --------------------------------------------------------------------------
class Calendrier(ModalView):
    """Choix d'une date : grille mensuelle, navigation mois par mois."""

    def __init__(self, on_choisir, date_initiale=None, accent=VERT_FONCE):
        super().__init__(size_hint=(.94, None), height=dp(462), auto_dismiss=True, background="",
                         background_color=[0, 0, 0, 0], overlay_color=[0, 0, 0, .6])
        self.accent = accent
        self.on_choisir = on_choisir
        self.mois_affiche = date_initiale or dt.date.today()

        carte = Raised(orientation="vertical", padding=dp(14), spacing=dp(8), radius=dp(22), depth=dp(0))
        tete = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        prec = icone_bouton("chevron-left", accent, largeur=48, taille=24)
        prec.bind(on_release=lambda *_: self._naviguer(-1))
        suiv = icone_bouton("chevron-right", accent, largeur=48, taille=24)
        suiv.bind(on_release=lambda *_: self._naviguer(1))
        self.libelle_mois = etiquette("", 16, sombre(accent, .85), halign="center")
        for w in (prec, self.libelle_mois, suiv):
            tete.add_widget(w)
        carte.add_widget(tete)

        jours = BoxLayout(size_hint_y=None, height=dp(28))
        for j in ("L", "M", "M", "J", "V", "S", "D"):
            jours.add_widget(etiquette(j, 12, GRIS, False, "center"))
        carte.add_widget(jours)

        self._espace = dp(3)
        self.grille = GridLayout(cols=7, size_hint_y=None, spacing=self._espace, padding=[0, 0, 0, dp(4)])
        self.grille.bind(minimum_height=self.grille.setter("height"))
        # Les cases s'adaptent à la largeur réelle du téléphone : sans cela,
        # les 7 colonnes débordent sur un écran de 360 dp.
        self.grille.bind(width=self._ajuster_jours)
        sv = ScrollView(do_scroll_x=False, bar_width=0)
        sv.add_widget(self.grille)
        carte.add_widget(sv)

        aujourdhui = Btn3D(text="AUJOURD'HUI", font_size_sp=13, face_color=sombre(accent, .75),
                           size_hint_y=None, height=dp(48), radius=dp(12), depth=dp(4))
        aujourdhui.bind(on_release=lambda *_: self._choisir(dt.date.today()))
        carte.add_widget(aujourdhui)
        self.add_widget(carte)
        self._dessiner()

    def _naviguer(self, delta):
        mois = self.mois_affiche.month + delta
        annee = self.mois_affiche.year
        if mois == 0:
            mois, annee = 12, annee - 1
        if mois == 13:
            mois, annee = 1, annee + 1
        self.mois_affiche = dt.date(annee, mois, 1)
        self._dessiner()

    def _dessiner(self):
        self.libelle_mois.text = "%s %d" % (MOIS[self.mois_affiche.month - 1].capitalize(),
                                            self.mois_affiche.year)
        self.grille.clear_widgets()
        premier = dt.date(self.mois_affiche.year, self.mois_affiche.month, 1)
        decalage = premier.weekday()  # lundi en tête
        nb_jours = (dt.date(self.mois_affiche.year + (self.mois_affiche.month == 12),
                            self.mois_affiche.month % 12 + 1, 1) - premier).days
        for _ in range(decalage):
            self.grille.add_widget(Label(size_hint=(None, None), size=(dp(40), dp(40))))
        aujourd_hui = dt.date.today()
        for jour in range(1, nb_jours + 1):
            d = dt.date(self.mois_affiche.year, self.mois_affiche.month, jour)
            week_end = d.weekday() >= 5
            # Aujourd'hui : pastille pleine, texte blanc ; autres jours : fond
            # clair teinté, texte foncé (lisible même sur petit écran).
            if d == aujourd_hui:
                fond, encre = sombre(self.accent, .78), [1, 1, 1, 1]
            elif week_end:
                fond, encre = clair(self.accent, .74), sombre(self.accent, .82)
            else:
                fond, encre = clair(self.accent, .9), sombre(self.accent, .78)
            chip = Chip3D(text=str(jour), accent=self.accent, font_size_sp=15,
                          size_hint=(None, None), size=(dp(40), dp(40)), radius=dp(20),
                          depth=dp(3), padding=[0, 0])
            chip.unbind(selected=chip._appliquer)
            chip.face_color = fond
            chip.edge_color = sombre(fond, .88)
            chip.border_width = 0
            chip.text_color = encre
            chip.bind(on_release=lambda w, dd=d: self._choisir(dd))
            self.grille.add_widget(chip)
        self._ajuster_jours()

    def _ajuster_jours(self, *_):
        cote = max(dp(26), (self.grille.width - 6 * self._espace) / 7)
        for enfant in self.grille.children:
            enfant.size = (cote, cote)
            if isinstance(enfant, Chip3D):
                enfant.radius = cote / 2

    def _choisir(self, d):
        self.dismiss()
        self.on_choisir(d)


def ouvrir_calendrier(on_choisir, date_initiale=None, accent=VERT_FONCE):
    """Ouvre le calendrier ; le rappel reçoit la date choisie."""
    vue = Calendrier(on_choisir, date_initiale, accent)
    vue.open()
    return vue
