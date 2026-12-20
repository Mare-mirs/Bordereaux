# -*- coding: utf-8 -*-
"""Chemins et plateforme (Android / bureau)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IS_ANDROID = "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ
NOM_DOSSIER_PUBLIC = "BordereauxDjidja"
ENTETE = os.path.join(BASE_DIR, "ressources", "entete.docx")


def ressource(relatif):
    """Chemin absolu d'une ressource embarquée (assets/..., logo_mairie.png...)."""
    return os.path.join(BASE_DIR, relatif)


def dossier_donnees():
    """Dossier privé de l'application (JSON, carnet, journal)."""
    if IS_ANDROID:
        base = os.environ.get("ANDROID_PRIVATE") or BASE_DIR
    else:
        base = os.path.join(os.path.expanduser("~"), ".bordereaux_djidja")
    os.makedirs(base, exist_ok=True)
    return base


def dossier_sorties():
    """Dossier de travail où le .docx est d'abord généré."""
    d = os.path.join(dossier_donnees(), "sorties")
    os.makedirs(d, exist_ok=True)
    return d


def dossier_historique():
    d = os.path.join(dossier_donnees(), "historique")
    os.makedirs(d, exist_ok=True)
    return d


def fichier_carnet():
    return os.path.join(dossier_donnees(), "carnet.json")


def fichier_journal():
    return os.path.join(dossier_donnees(), "journal.log")


def dossier_public_bureau():
    """Hors Android : copie dans Documents/BordereauxDjidja."""
    d = os.path.join(os.path.expanduser("~"), "Documents", NOM_DOSSIER_PUBLIC)
    os.makedirs(d, exist_ok=True)
    return d
