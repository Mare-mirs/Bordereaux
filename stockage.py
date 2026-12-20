# -*- coding: utf-8 -*-
"""Historique des bordereaux (.json) et carnet de destinataires / signataires."""
import datetime
import json
import os

import config


def _lire(chemin, defaut):
    try:
        with open(chemin, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return defaut


def _ecrire(chemin, data):
    tmp = chemin + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, chemin)


# ------------------------------------------------------------------ historique
def sauver_bordereau(formulaire, chemin_docx, uri_public=""):
    """Enregistre le formulaire pour pouvoir le rouvrir et le corriger."""
    nom = os.path.splitext(os.path.basename(chemin_docx))[0] + ".json"
    data = {
        "cree_le": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "docx": os.path.basename(chemin_docx),
        "uri_public": uri_public,
        "formulaire": formulaire,
    }
    _ecrire(os.path.join(config.dossier_historique(), nom), data)
    return nom


def lister_bordereaux():
    d = config.dossier_historique()
    res = []
    for nom in sorted(os.listdir(d), reverse=True):
        if not nom.endswith(".json"):
            continue
        data = _lire(os.path.join(d, nom), None)
        if data and "formulaire" in data:
            data["_fichier_json"] = nom
            res.append(data)
    return res


def supprimer_bordereau(nom_json):
    try:
        os.remove(os.path.join(config.dossier_historique(), nom_json))
    except OSError:
        pass


# ------------------------------------------------------------------ carnet
def carnet():
    return _lire(config.fichier_carnet(), {"destinataires": [], "signataires": []})


def ajouter_destinataire(titre, attention, ville):
    c = carnet()
    cle = (titre.strip().lower(), ville.strip().lower())
    for d in c["destinataires"]:
        if (d["titre"].strip().lower(), d["ville"].strip().lower()) == cle:
            return
    c["destinataires"].append({
        "nom": "%s (%s)" % (titre.strip(), ville.strip()),
        "titre": titre.strip(), "attention": attention.strip(), "ville": ville.strip()})
    _ecrire(config.fichier_carnet(), c)


def ajouter_signataire(nom, mentions, emetteur=""):
    c = carnet()
    for s in c["signataires"]:
        if s["signataire"].strip().lower() == nom.strip().lower() and s["mentions"] == mentions:
            return
    c["signataires"].append({
        "nom": nom.strip(), "mentions": mentions, "signataire": nom.strip(),
        "emetteur": emetteur})
    _ecrire(config.fichier_carnet(), c)
