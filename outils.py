# -*- coding: utf-8 -*-
"""Journal des erreurs et garde-fou : l'application ne se ferme jamais sur une erreur."""
import datetime
import traceback

from kivy.base import ExceptionHandler, ExceptionManager

import config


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
            from dialogues import boite_message
            boite_message("Une erreur est survenue",
                          "L'action a échoué mais l'application continue.\n\n%s" % inst)
        except Exception:
            pass
        return ExceptionManager.PASS


def installer_gestionnaire_erreurs():
    ExceptionManager.add_handler(GestionnaireErreurs())
