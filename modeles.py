# -*- coding: utf-8 -*-
"""Textes officiels, listes prédéfinies et variables des bordereaux.

C'est LE fichier à modifier pour changer un texte officiel, un numéro de
téléphone, ajouter un destinataire ou un signataire prédéfini.
"""

# L'en-tête officiel (armoiries, logo, téléphones, IFU) vient de ressources/entete.docx.

# --------------------------------------------------------------- Types de bordereau
# Deux présentations existent dans vos modèles :
#  - "transmission" : 3 colonnes (Nombre | Sommaire | Observation)
#  - "envoi"        : 4 colonnes (N° | Nombre de pièces | Sommaire | Observation)
TYPES = {
    "transmission": {
        "libelle": "Transmission des pièces (3 colonnes)",
        "titre": "BORDEREAU DE TRANSMISSION DES PIECES",
        "colonnes": ["Nombre", "Sommaire", "Observation"],
        "lieu_date": "Djidja, le",
    },
    "envoi": {
        "libelle": "Envoi de pièces (4 colonnes)",
        "titre": "BORDEREAU D'ENVOI DE PIECES",
        "colonnes": ["N°", "Nombre de pièces", "Sommaire", "Observation"],
        "lieu_date": "Fait à Djidja, le",
    },
}
TYPE_PAR_DEFAUT = "transmission"

# --------------------------------------------------------------- Référence « N°… »
REFERENCE_PREFIXE = "N°12E/"
# (suffixe affiché dans le choix, valeur)
REFERENCES_SUFFIXES = [
    "/SE/C-DJ/DAAF/SA",
    "/SE/C-DJ/SP",
    "/C-DJ/CASCS/RAP",
]

# --------------------------------------------------------------- Destinataires
# titre = ligne après « A » ; attention = ligne facultative ; ville = en gras
DESTINATAIRES = [
    {"nom": "Trésorier Communal (Djidja)",
     "titre": "Monsieur le Trésorier Communal.", "attention": "", "ville": "Djidja"},
    {"nom": "Contrôleur Financier du Zou (Abomey)",
     "titre": "Monsieur le Contrôleur Financier du Département du Zou.",
     "attention": "", "ville": "ABOMEY"},
    {"nom": "Chef d'Agence CNSS Zou (Abomey)",
     "titre": "Monsieur le Chef d'Agence CNSS Zou", "attention": "", "ville": "ABOMEY"},
    {"nom": "Préfet du Zou (Abomey)",
     "titre": "Monsieur le Préfet du département du Zou", "attention": "", "ville": "ABOMEY"},
    {"nom": "Préfet du Zou - Chef service RH (Abomey)",
     "titre": "Monsieur le Préfet départemental du Zou",
     "attention": "Chef service des Ressources Humaines", "ville": "ABOMEY"},
    {"nom": "Maire de Djidja",
     "titre": "Monsieur le Maire de la commune", "attention": "", "ville": "DJIDJA"},
    {"nom": "Receveur Auxiliaire des Impôts (Djidja)",
     "titre": "Monsieur le Receveur Auxiliaire des Impôts.", "attention": "", "ville": "Djidja"},
]

# --------------------------------------------------------------- Signataires
# mentions = lignes affichées au-dessus du nom (une par ligne)
SIGNATAIRES = [
    {"nom": "Secrétaire Exécutif (Blaise AKPOTROSSOU)",
     "mentions": ["Le Secrétaire Exécutif,"], "signataire": "Blaise AKPOTROSSOU",
     "emetteur": "Le Secrétaire Exécutif"},
    {"nom": "DAAF pour le SE (Issiakou MOUSSA)",
     "mentions": ["Pour le Secrétaire Exécutif et PO", "Le DAAF"],
     "signataire": "Issiakou MOUSSA", "emetteur": ""},
    {"nom": "Président Commission CASCS (Gafarou FEGNITIOLA)",
     "mentions": [], "signataire": "Gafarou FEGNITIOLA",
     "emetteur": "Président de la Commission des\nAffaires Sociales, Culturelles et Sportives"},
    {"nom": "Blaise AKPOTROSSOU (sans mention)",
     "mentions": [], "signataire": "Blaise AKPOTROSSOU", "emetteur": ""},
]

# --------------------------------------------------------------- Observations
OBSERVATIONS = [
    "Transmis pour attribution",
    "Transmission pour attributions",
    "Transmis pour étude et visa",
    "Transmis pour visa",
    "Transmis pour études",
    "Transmis pour vérification",
    "Transmission pour compte rendu",
]

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]

LIEU_PAR_DEFAUT = "Djidja"


def nouveau_formulaire():
    """Valeurs de départ d'un nouveau bordereau."""
    import datetime
    t = datetime.date.today()
    return {
        "type": TYPE_PAR_DEFAUT,
        "ref_prefixe": REFERENCE_PREFIXE,
        "ref_numero": "",
        "ref_suffixe": REFERENCES_SUFFIXES[0],
        "emetteur": "",
        "dest_titre": "",
        "dest_attention": "",
        "dest_ville": "",
        "lieu_date": TYPES[TYPE_PAR_DEFAUT]["lieu_date"],
        "jour": str(t.day),
        "mois": MOIS[t.month - 1],
        "annee": str(t.year),
        "pieces": [{"nombre": "1", "sommaire": ""}],
        "observation": OBSERVATIONS[0],
        "mentions": [],
        "signataire": "",
    }
