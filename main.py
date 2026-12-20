# -*- coding: utf-8 -*-
"""Bordereaux — Mairie de Djidja (Android / KivyMD).

main.py : application, navigation, bouton Retour. La logique Word est dans moteur.py.
"""
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.config import Config  # noqa: E402

Config.set("kivy", "exit_on_escape", "0")

from kivy.core.window import Window  # noqa: E402
from kivy.uix.screenmanager import FadeTransition  # noqa: E402
from kivymd.app import MDApp  # noqa: E402
from kivymd.uix.screenmanager import MDScreenManager  # noqa: E402

import config  # noqa: E402
import outils  # noqa: E402
from ecrans import EcranAccueil, EcranHistorique, EcranResultat, EcranSaisie  # noqa: E402

Window.softinput_mode = "below_target"


class BordereauxApp(MDApp):
    title = "Bordereaux Djidja"
    icon = config.ressource("icone.png")

    def build(self):
        self.theme_cls.primary_palette = "Green"
        self.theme_cls.accent_palette = "Amber"
        self.theme_cls.theme_style = "Light"
        outils.installer_gestionnaire_erreurs()
        Window.bind(on_keyboard=self._touche)

        self.sm = MDScreenManager(transition=FadeTransition(duration=0.2))
        self.e_accueil = EcranAccueil(self)
        self.e_saisie = EcranSaisie(self)
        self.e_resultat = EcranResultat(self)
        self.e_histo = EcranHistorique(self)
        for e in (self.e_accueil, self.e_saisie, self.e_resultat, self.e_histo):
            self.sm.add_widget(e)
        self.sm.current = "accueil"
        return self.sm

    def on_start(self):
        if config.IS_ANDROID:
            try:
                from jnius import autoclass
                if autoclass("android.os.Build$VERSION").SDK_INT <= 28:
                    from android.permissions import Permission, request_permissions
                    request_permissions([Permission.WRITE_EXTERNAL_STORAGE])
            except Exception as e:  # ne jamais bloquer le démarrage
                outils.journal("permissions : %s" % e)

    # ---- navigation
    def accueil(self):
        self.sm.current = "accueil"

    def nouveau(self):
        self.e_saisie.charger(None)
        self.sm.current = "saisie"

    def modifier(self, formulaire):
        self.e_saisie.charger(formulaire)
        self.sm.current = "saisie"

    def revenir_saisie(self):
        self.sm.current = "saisie"

    def ouvrir_historique(self):
        self.sm.current = "historique"

    def afficher_resultat(self, chemin, emplacement, uri):
        self.e_resultat.afficher(chemin, emplacement, uri)
        self.sm.current = "resultat"

    def _touche(self, window, key, *args):
        if key == 27:  # bouton Retour Android / Échap
            if self.sm.current == "accueil":
                return False  # quitter
            self.sm.current = "accueil" if self.sm.current != "resultat" else "saisie"
            return True
        return False


if __name__ == "__main__":
    BordereauxApp().run()
