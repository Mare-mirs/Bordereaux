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
    c = _lire(config.fichier_carnet(), {"destinataires": [], "signataires": []})
    if not isinstance(c, dict):
        c = {}
    c.setdefault("destinataires", [])
    c.setdefault("signataires", [])
    if not isinstance(c.get("references"), dict):
        c["references"] = {}
    return c


def cle_destinataire(titre, ville):
    """Clé stable d'un destinataire (titre + ville, sans casse ni espaces en trop)."""
    return "%s|%s" % (" ".join((titre or "").strip().lower().split()),
                      " ".join((ville or "").strip().lower().split()))


def references():
    """Références automatiques mémorisées : {clé destinataire: {ref_prefixe, ref_suffixe}}."""
    return dict(carnet().get("references") or {})


def memoriser_reference(titre, ville, ref_prefixe, ref_suffixe):
    """Enregistre la référence du courrier sous le destinataire (sans doublon)."""
    prefixe, suffixe = (ref_prefixe or "").strip(), (ref_suffixe or "").strip()
    if not (titre or "").strip() or not (prefixe or suffixe):
        return
    c = carnet()
    c["references"][cle_destinataire(titre, ville)] = {
        "ref_prefixe": prefixe, "ref_suffixe": suffixe}
    _ecrire(config.fichier_carnet(), c)


def ajouter_destinataire(titre, attention, ville, ref_prefixe="", ref_suffixe=""):
    """Ajoute un destinataire au carnet (ou complète sa référence s'il existe déjà)."""
    prefixe, suffixe = (ref_prefixe or "").strip(), (ref_suffixe or "").strip()
    c = carnet()
    cle = (titre.strip().lower(), ville.strip().lower())
    for d in c["destinataires"]:
        if (d["titre"].strip().lower(), d["ville"].strip().lower()) == cle:
            if prefixe or suffixe:
                d["ref_prefixe"], d["ref_suffixe"] = prefixe, suffixe
                c["references"][cle_destinataire(titre, ville)] = {
                    "ref_prefixe": prefixe, "ref_suffixe": suffixe}
                _ecrire(config.fichier_carnet(), c)
            return
    entree = {
        "nom": "%s (%s)" % (titre.strip(), ville.strip()),
        "titre": titre.strip(), "attention": attention.strip(), "ville": ville.strip()}
    if prefixe or suffixe:
        entree["ref_prefixe"], entree["ref_suffixe"] = prefixe, suffixe
        c["references"][cle_destinataire(titre, ville)] = {
            "ref_prefixe": prefixe, "ref_suffixe": suffixe}
    c["destinataires"].append(entree)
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
