#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aperçu live de l'application Bordereaux dans un cadre de téléphone.

Ce petit « studio » local :
  1. lance l'application dans une vraie fenêtre au format téléphone (360×640) ;
  2. capture son écran plusieurs fois par seconde ;
  3. sert une page web qui affiche cette capture dans un cadre de téléphone,
     avec l'écran courant et l'état de l'application en temps réel ;
  4. surveille les fichiers source : dès qu'un fichier change, l'application
     redémarre toute seule et la page montre la nouvelle version.

Utilisation (depuis la racine du projet) :
    python apercu/apercu_live.py
    python apercu/apercu_live.py --port 8765 --no-browser

Laisser tourner, puis ouvrir http://127.0.0.1:8765 dans le navigateur.
Ctrl+C (ou fermer la console) arrête l'application d'aperçu.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

RACINE = Path(__file__).resolve().parent.parent
APERCU = Path(__file__).resolve().parent
FRAMES = APERCU / "_frames"
FICHIER_ETAT = FRAMES / "etat.json"
FICHIER_FRAME = FRAMES / "frame.png"
FICHIER_LOG = FRAMES / "app.log"
FICHIER_SUP = FRAMES / "superviseur.json"

# Fichiers surveillés : toute modification relance l'application d'aperçu.
SOURCES = [
    "main.py", "ecrans.py", "dialogues.py", "widgets3d.py", "icones.py", "style.py",
    "outils.py", "moteur.py", "modeles.py", "stockage.py", "partage.py", "config.py",
    "apercu/app_apercu.py",
]


def _ecrire_json(chemin: Path, donnees):
    tmp = chemin.with_name(chemin.name + ".tmp")
    tmp.write_text(json.dumps(donnees, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.replace(str(tmp), str(chemin))
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass


def _supprimer(chemin: Path):
    try:
        chemin.unlink()
    except OSError:
        pass


class Superviseur:
    """Lance, surveille et relance l'application d'aperçu (processus enfant)."""

    def __init__(self, python_exe: str):
        self.python_exe = python_exe
        self._processus = None
        self._verrou = threading.Lock()
        self._arret = threading.Event()
        self._redemande = threading.Event()
        self._fil = None
        self.redemarrages = 0
        self.depuis = time.time()
        self.evenement = "Démarrage en cours…"
        self._crash_horloge = 0.0
        self._dernier_statut = 0.0

    # ---- API publique ----
    def demarrer(self):
        self._fil = threading.Thread(target=self._boucle, name="superviseur-apercu", daemon=True)
        self._fil.start()

    def arreter(self):
        self._arret.set()
        self._tuer()

    def demander_redemarrage(self):
        self.evenement = "Relance demandée…"
        self._redemande.set()

    def statut(self) -> dict:
        p = self._processus
        vivant = p is not None and p.poll() is None
        return {
            "vivant": vivant,
            "pid": p.pid if vivant else None,
            "redemarrages": self.redemarrages,
            "depuis": self.depuis,
            "evenement": self.evenement,
            "journal": self._lire_journal(),
        }

    # ---- interne ----
    def _snapshot(self):
        res = {}
        for rel in SOURCES:
            p = RACINE / rel
            try:
                st = p.stat()
                res[rel] = (st.st_mtime_ns, st.st_size)
            except OSError:
                pass
        return res

    def _tuer(self):
        with self._verrou:
            p = self._processus
            self._processus = None
        if p is None:
            return
        if p.poll() is None:
            try:
                p.terminate()
            except Exception:
                pass
            try:
                p.wait(timeout=2.5)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
                try:
                    p.wait(timeout=1.5)
                except Exception:
                    pass

    def _lancer(self):
        # On efface l'image précédente : la page affiche « Démarrage… ».
        _supprimer(FICHIER_FRAME)
        _supprimer(FICHIER_ETAT)
        env = os.environ.copy()
        env.update({
            "BORDEREAUX_APERCU": "1",
            "BORDEREAUX_APERCU_DIR": str(FRAMES),
            "KIVY_NO_ARGS": "1",
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
        })
        journal = None
        try:
            journal = open(FICHIER_LOG, "wb")
        except OSError:
            journal = subprocess.DEVNULL
        try:
            with self._verrou:
                self._processus = subprocess.Popen(
                    [self.python_exe, "-u", str(APERCU / "app_apercu.py")],
                    cwd=str(RACINE), env=env, stdin=subprocess.DEVNULL,
                    stdout=journal, stderr=subprocess.STDOUT,
                )
            self.depuis = time.time()
            self.evenement = "Application lancée"
        except Exception as e:
            with self._verrou:
                self._processus = None
            self.evenement = "Lancement impossible : %s" % e
        finally:
            if journal not in (None, subprocess.DEVNULL):
                try:
                    journal.close()
                except Exception:
                    pass

    def _relancer(self, message):
        self.redemarrages += 1
        self.evenement = message
        self._tuer()
        self._lancer()

    def _boucle(self):
        self._lancer()
        dernier = self._snapshot()
        while not self._arret.is_set():
            time.sleep(0.35)
            if self._arret.is_set():
                break
            if self._redemande.is_set():
                self._redemande.clear()
                self._crash_horloge = 0.0
                self._relancer("Relance demandée depuis la page de suivi")
                dernier = self._snapshot()
                continue

            with self._verrou:
                p = self._processus
            if p is not None and p.poll() is not None:
                code = p.returncode
                with self._verrou:
                    self._processus = None
                if code == 0:
                    self.evenement = "Application fermée — relaxer ou modifier un fichier pour la relancer"
                    self._crash_horloge = 0.0
                else:
                    self.evenement = "Arrêt inattendu (code %s) — relance…" % code
                    self._crash_horloge = time.time()

            actuel = self._snapshot()
            if actuel != dernier:
                time.sleep(0.45)
                if self._arret.is_set():
                    break
                stable = self._snapshot()
                if stable == actuel:
                    self._crash_horloge = 0.0
                    self._relancer("Fichier modifié — rechargement automatique")
                    dernier = self._snapshot()
                    continue
                continue

            if p is None and self._crash_horloge and time.time() - self._crash_horloge > 1.2:
                self._crash_horloge = 0.0
                self._relancer("Relance après un arrêt inattendu")
                dernier = self._snapshot()
                continue

            if time.time() - self._dernier_statut > 0.8:
                self._dernier_statut = time.time()
                try:
                    _ecrire_json(FICHIER_SUP, self.statut())
                except Exception:
                    pass
        self._tuer()

    def _lire_journal(self, maxi=3500) -> str:
        try:
            data = FICHIER_LOG.read_bytes()[-maxi:]
            texte = data.decode("utf-8", errors="replace")
            # Retire les codes couleur ANSI des journaux Kivy (lisibilité page web)
            texte = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", texte)
            lignes = [l for l in texte.splitlines() if l.strip()]
            return "\n".join(lignes[-14:])
        except OSError:
            return ""


_SUPERVISEUR: Superviseur | None = None


def _etat_complet() -> bytes:
    app = {}
    try:
        app = json.loads(FICHIER_ETAT.read_text(encoding="utf-8"))
    except Exception:
        pass
    sup = _SUPERVISEUR.statut() if _SUPERVISEUR else {}
    return json.dumps({
        "application": app,
        "superviseur": sup,
        "serveur": time.time(),
    }, ensure_ascii=False).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    server_version = "ApercuBordereaux/1.0"

    def log_message(self, fmt, *args):  # silence
        pass

    def _envoyer(self, code, corps=b"", type_mime="application/octet-stream", entetes=None):
        self.send_response(code)
        self.send_header("Content-Type", type_mime)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        for cle, val in (entetes or {}).items():
            self.send_header(cle, val)
        self.end_headers()
        if corps:
            try:
                self.wfile.write(corps)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def do_GET(self):
        chemin = urlparse(self.path).path
        if chemin in ("/", "/index.html"):
            try:
                corps = (APERCU / "studio.html").read_bytes()
            except OSError:
                corps = b"<h1>studio.html introuvable</h1>"
            self._envoyer(200, corps, "text/html; charset=utf-8")
        elif chemin == "/frame.png":
            try:
                self._envoyer(200, FICHIER_FRAME.read_bytes(), "image/png")
            except OSError:
                self._envoyer(404, b"", "image/png")
        elif chemin in ("/api/etat", "/etat.json"):
            self._envoyer(200, _etat_complet(), "application/json; charset=utf-8")
        elif chemin == "/logo.png":
            try:
                self._envoyer(200, (RACINE / "logo_mairie.png").read_bytes(), "image/png")
            except OSError:
                self._envoyer(404, b"", "image/png")
        elif chemin == "/favicon.ico":
            self._envoyer(204)
        else:
            self._envoyer(404, b'{"erreur": "introuvable"}', "application/json; charset=utf-8")

    def do_POST(self):
        chemin = urlparse(self.path).path
        if chemin in ("/restart", "/api/relancer"):
            longueur = int(self.headers.get("Content-Length") or 0)
            if longueur:
                try:
                    self.rfile.read(longueur)
                except Exception:
                    pass
            if _SUPERVISEUR:
                _SUPERVISEUR.demander_redemarrage()
            self._envoyer(200, b'{"ok": true}', "application/json; charset=utf-8")
        else:
            self._envoyer(404, b'{"erreur": "introuvable"}', "application/json; charset=utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Aperçu live de l'application Bordereaux dans un cadre de téléphone.")
    parser.add_argument("--port", type=int, default=8765, help="port local (défaut : 8765)")
    parser.add_argument("--host", default="127.0.0.1", help="adresse locale (défaut : 127.0.0.1)")
    parser.add_argument("--no-browser", action="store_true", help="ne pas ouvrir le navigateur automatiquement")
    parser.add_argument("--python", default=os.environ.get("BORDEREAUX_APERCU_PYTHON") or sys.executable,
                        help="interpréteur Python qui possède Kivy (défaut : celui qui lance ce script)")
    args = parser.parse_args(argv)

    global _SUPERVISEUR
    FRAMES.mkdir(parents=True, exist_ok=True)
    for f in (FICHIER_FRAME, FICHIER_ETAT, FICHIER_SUP):
        _supprimer(f)

    _SUPERVISEUR = Superviseur(args.python)

    httpd = None
    port = args.port
    for essai in range(25):
        try:
            httpd = ThreadingHTTPServer((args.host, port + essai), Handler)
            port += essai
            break
        except OSError:
            continue
    if httpd is None:
        print("Impossible d'ouvrir un port local autour de %d." % args.port, file=sys.stderr)
        return 1
    httpd.daemon_threads = True
    url = "http://%s:%d/" % (args.host, port)

    _SUPERVISEUR.demarrer()
    fil_serveur = threading.Thread(target=httpd.serve_forever, name="serveur-apercu", daemon=True)
    fil_serveur.start()

    print("=" * 64)
    print("  Aperçu live — Bordereaux Mairie de Djidja")
    print("  Page de suivi : %s" % url)
    print("  Fenêtre réelle : 360 × 640 (application lancée sur ce PC)")
    print("  Les modifications de fichiers rechargent l'application.")
    print("  Ctrl+C ou fermer cette fenêtre pour arrêter.")
    print("=" * 64)
    sys.stdout.flush()

    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()

    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nArrêt de l'aperçu…")
    finally:
        if _SUPERVISEUR:
            _SUPERVISEUR.arreter()
        httpd.shutdown()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
