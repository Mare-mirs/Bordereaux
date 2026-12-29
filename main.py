# -*- coding: utf-8 -*-
"""Bordereaux — Mairie de Djidja (Android / ordinateur, Kivy pur).

main.py : application, navigation entre les écrans, bouton Retour Android.
La logique Word reste dans moteur.py ; l'interface est dans ecrans.py.
"""
import os

os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.config import Config  # noqa: E402

Config.set("kivy", "exit_on_escape", "0")

import config  # noqa: E402

# Sur ordinateur, une fenêtre au format téléphone rend l'application plus
# agréable à utiliser. L'aperçu live (apercu/app_apercu.py) impose sa taille.
if not config.IS_ANDROID and not os.environ.get("BORDEREAUX_APERCU"):
    Config.set("graphics", "width", "412")
    Config.set("graphics", "height", "820")

from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402
from kivy.uix.screenmanager import FadeTransition, ScreenManager  # noqa: E402

import ecrans  # noqa: E402
import outils  # noqa: E402
import style  # noqa: E402


class BordereauxApp(App):
    title = "Bordereaux Djidja"
    icon = config.ressource("icone.png")

    def build(self):
        outils.installer_gestionnaire_erreurs()
        Window.softinput_mode = "below_target"
        Window.clearcolor = style.FOND
        Window.bind(on_keyboard=self._touche)

        self.sm = ScreenManager(transition=FadeTransition(duration=0.2))
        self.e_accueil = ecrans.EcranAccueil(self)
        self.e_saisie = ecrans.EcranSaisie(self)
        self.e_resultat = ecrans.EcranResultat(self)
        self.e_histo = ecrans.EcranHistorique(self)
        for e in (self.e_accueil, self.e_saisie, self.e_resultat, self.e_histo):
            self.sm.add_widget(e)
        self.sm.current = "accueil"

        # L'accueil s'ouvre après le premier tour de boucle : pendant build(),
        # la fenêtre principale n'est pas encore attachée et l'accueil
        # s'afficherait derrière elle.
        Clock.schedule_once(self._ouvrir_accueil, 0)
        return self.sm

    def _ouvrir_accueil(self, *_):
        try:
            ecrans.ouvrir_accueil(config.ressource(os.path.join("assets", "logo_mairie.png")))
        except Exception as e:
            outils.journal("accueil : %s" % e)

    def on_start(self):
        if config.IS_ANDROID:
            try:
                from jnius import autoclass
                if autoclass("android.os.Build$VERSION").SDK_INT <= 28:
                    from android.permissions import Permission, request_permissions
                    request_permissions([Permission.WRITE_EXTERNAL_STORAGE])
            except Exception as e:  # ne jamais bloquer le démarrage
                outils.journal("permissions : %s" % e)

    # ---- navigation -------------------------------------------------------
    def accueil(self):
        self.sm.current = "accueil"

    def nouveau(self, cle=None):
        self.e_saisie.charger(None, type_force=cle)
        self.sm.current = "saisie"

    def modifier(self, formulaire):
        self.e_saisie.charger(formulaire)
        self.sm.current = "saisie"

    def revenir_saisie(self):
        self.sm.current = "saisie"

    def ouvrir_historique(self):
        self.sm.current = "historique"

    def afficher_resultat(self, chemin, emplacement, uri, formulaire=None):
        self.e_resultat.afficher(chemin, emplacement, uri, formulaire=formulaire)
        self.sm.current = "resultat"

    # ---- bouton Retour Android / Échap ------------------------------------
    def _touche(self, window, key, *args):
        if key != 27:
            return False
        # Une fenêtre (dialogue, calendrier, choix) est ouverte : on la ferme.
        modales = [w for w in Window.children if isinstance(w, ModalView)]
        if modales:
            try:
                modales[0].dismiss()
            except Exception:
                pass
            return True
        if self.sm.current == "accueil":
            return False  # quitter l'application
        if self.sm.current == "resultat":
            self.revenir_saisie()
        else:
            self.accueil()
        return True


if __name__ == "__main__":
    BordereauxApp().run()
