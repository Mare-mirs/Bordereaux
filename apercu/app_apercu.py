# -*- coding: utf-8 -*-
"""Lance l'application Bordereaux dans une vraie fenêtre 360×640 et publie
régulièrement une capture (`_frames/frame.png`) et l'écran courant
(`_frames/etat.json`) pour la page de suivi `apercu_live.py`.

Ce fichier est prévu pour être lancé par `apercu_live.py` (ou à la main).
"""
import json
import os
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

os.environ["BORDEREAUX_APERCU"] = "1"
os.environ.setdefault("KIVY_NO_ARGS", "1")

from kivy.config import Config  # noqa: E402

Config.set("graphics", "width", "360")
Config.set("graphics", "height", "640")
Config.set("graphics", "resizable", "0")

from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402

from main import BordereauxApp  # noqa: E402

DOSSIER = Path(os.environ.get("BORDEREAUX_APERCU_DIR") or (RACINE / "apercu" / "_frames"))
DOSSIER.mkdir(parents=True, exist_ok=True)
INTERVALLE = float(os.environ.get("BORDEREAUX_APERCU_INTERVALLE", "0.45"))

ECRANS = {
    "accueil": "Accueil",
    "saisie": "Saisie du bordereau",
    "resultat": "Bordereau généré",
    "historique": "Mes bordereaux",
}


def _ecrire(chemin, donnees):
    tmp = chemin.with_name(chemin.name + ".tmp")
    tmp.write_bytes(donnees)
    for _ in range(6):
        try:
            os.replace(str(tmp), str(chemin))
            return
        except OSError:
            # Sous Windows, le serveur peut lire l'image au même instant :
            # on réessaie juste après plutôt que de perdre une image.
            time.sleep(0.03)
    try:
        tmp.unlink()
    except OSError:
        pass


def _nom_modale(modale):
    noms = {
        "Accueil": "Accueil animé",
        "Dialogue": "Message / confirmation",
        "Calendrier": "Calendrier",
        "Choix": "Liste de choix",
    }
    for cls in type(modale).__mro__:
        if cls.__name__ in noms:
            return noms[cls.__name__]
    return "Fenêtre ouverte"


class AppApercu(BordereauxApp):
    def build(self):
        racine = super().build()
        self._captures = 0
        Clock.schedule_interval(self._capturer, INTERVALLE)
        return racine

    def _ouvrir_accueil(self, *_):
        # Suivi en direct : on ouvre directement le formulaire de saisie avec un
        # modèle réellement pré-rempli (l'utilisateur reste libre de toucher la fenêtre).
        try:
            self.nouveau()
            self.e_saisie.appliquer_modele("tresor_mandats")
        except Exception:
            pass

    def _capturer(self, *_):
        try:
            base = str(DOSSIER / "capture.png")
            chemin = Window.screenshot(name=base)
            if not chemin or not os.path.exists(chemin):
                return
            with open(chemin, "rb") as fh:
                donnees = fh.read()
            try:
                os.remove(chemin)
            except OSError:
                pass
            if not donnees:
                return
            _ecrire(DOSSIER / "frame.png", donnees)
            self._captures += 1
            modales = [w for w in Window.children if isinstance(w, ModalView)]
            etat = {
                "ecran": ECRANS.get(self.sm.current, self.sm.current),
                "modale": _nom_modale(modales[0]) if modales else "",
                "captures": self._captures,
                "horodatage": time.time(),
            }
            _ecrire(DOSSIER / "etat.json", json.dumps(etat, ensure_ascii=False).encode("utf-8"))
        except Exception:
            pass


if __name__ == "__main__":
    AppApercu().run()
