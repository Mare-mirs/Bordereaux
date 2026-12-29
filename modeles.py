# -*- coding: utf-8 -*-
"""Textes officiels, listes prédéfinies et modèles prêts à l'emploi.

C'est LE fichier à modifier pour changer un texte officiel, un numéro de
téléphone, ajouter un destinataire, un signataire ou un modèle de bordereau.
Chaque modèle reprend la présentation d'un exemplaire réel de la mairie :
destinataire, référence automatique, pièces, observation et signataire.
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
# La référence n'est plus saisie : elle est enregistrée avec chaque destinataire
# (le numéro d'ordre, lui, s'écrit à la main sur le papier).
REFERENCE_PREFIXE = "N°12E/"
REFERENCES_SUFFIXES = [
    "/SE/C-DJ/DAAF/SA",
    "/SE/C-DJ/SP",
    "/C-DJ/CASCS/RAP",
]
REF_SUFFIXE_DEFAUT = REFERENCES_SUFFIXES[0]

# --------------------------------------------------------------- Destinataires
# titre = ligne après « A » ; attention = ligne facultative ; ville = en gras
# ref_prefixe / ref_suffixe = référence automatique du courrier pour ce destinataire
DESTINATAIRES = [
    {"nom": "Trésorier Communal (Djidja)",
     "titre": "Monsieur le Trésorier Communal.", "attention": "", "ville": "Djidja",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Contrôleur Financier du Zou (Abomey)",
     "titre": "Monsieur le Contrôleur Financier du Département du Zou.",
     "attention": "", "ville": "ABOMEY",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Chef d'Agence CNSS Zou (Abomey)",
     "titre": "Monsieur le Chef d'Agence CNSS Zou", "attention": "", "ville": "ABOMEY",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Préfet du Zou (Abomey)",
     "titre": "Monsieur le Préfet du département du Zou", "attention": "", "ville": "ABOMEY",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Préfet du Zou - Chef service RH (Abomey)",
     "titre": "Monsieur le Préfet départemental du Zou",
     "attention": "Chef service des Ressources Humaines", "ville": "ABOMEY",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Maire de Djidja",
     "titre": "Monsieur le Maire de la commune", "attention": "", "ville": "DJIDJA",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/DAAF/SA"},
    {"nom": "Receveur Auxiliaire des Impôts (Djidja)",
     "titre": "Monsieur le Receveur Auxiliaire des Impôts.", "attention": "", "ville": "Djidja",
     "ref_prefixe": REFERENCE_PREFIXE, "ref_suffixe": "/SE/C-DJ/SP"},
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

# Raccourci pour les mentions du DAAF (exemplaires Trésorier, CF, CNSS, Maire…)
_M_DAF = ["Pour le Secrétaire Exécutif et PO", "Le DAAF"]


# ======================================================================
#  Modèles de bordereaux prêts à l'emploi (d'après les exemplaires réels)
# ======================================================================
def _modele(cle, nom, type_, dest_titre, dest_ville, pieces, observation,
            signataire, mentions, emetteur="", dest_attention="",
            ref_suffixe=REF_SUFFIXE_DEFAUT, ref_prefixe=REFERENCE_PREFIXE):
    return {
        "cle": cle,
        "nom": nom,
        "type": type_,
        "dest_titre": dest_titre,
        "dest_attention": dest_attention,
        "dest_ville": dest_ville,
        "ref_prefixe": ref_prefixe,
        "ref_suffixe": ref_suffixe,
        "signataire": signataire,
        "mentions": list(mentions),
        "emetteur": emetteur,
        "pieces": [{"nombre": n, "sommaire": s} for n, s in pieces],
        "observation": observation,
    }


_DECISION_003 = ("Décision N°12E/003/SE/C-DJ/DAAF/SA portant virement de l'article 6372 "
                 "à l'article 6328 du chapitre 63 du budget de la commune, exercice 2026")
_DECISION_004 = ("Décision N°12E/004/SE/C-DJ/DAAF/SA portant virement de l'article 6372 "
                 "à l'article 6328 du chapitre 63 du budget de la commune, exercice 2026")

MODELES = [
    _modele(
        "tresor_mandats", "Trésorier Communal · Mandats",
        "transmission",
        "Monsieur le Trésorier Communal.", "Djidja",
        [("05", "Mandats N° 317, 462, 463, 464 et 468")],
        "Transmis pour attribution",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "cf_etude_visa", "Contrôleur Financier · Mandats (étude et visa)",
        "transmission",
        "Monsieur le Contrôleur Financier du Département du Zou.", "ABOMEY",
        [("07", "Mandat n° 529, 530, 531, 533, 532, 534, 535"),
         ("01", "Mandat OP n° 6")],
        "Transmis pour étude et visa",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "cf_visa", "Contrôleur Financier · Mandats et décisions (visa)",
        "transmission",
        "Monsieur le Contrôleur Financier du Département du Zou.", "ABOMEY",
        [("05", "Mandat n° 461, 462, 463, 464, 465"),
         ("01", _DECISION_003),
         ("01", _DECISION_004)],
        "Transmis pour visa",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "cnss_visa", "CNSS Zou · Mandats et décisions (visa)",
        "transmission",
        "Monsieur le Chef d'Agence CNSS Zou", "ABOMEY",
        [("05", "Mandat n° 461, 462, 463, 464, 465"),
         ("01", _DECISION_003),
         ("01", _DECISION_004)],
        "Transmis pour visa",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "prefet_pdz", "Préfet du Zou · Délibérations du conseil communal",
        "transmission",
        "Monsieur le Préfet du département du Zou", "ABOMEY",
        [("01", "Compte rendu de la deuxième session ordinaire du conseil communal de Djidja."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/20/C-DJ/SE/DAAF/SA du "
                "17 avril 2026 portant adoption du rapport d'activités du conseil de "
                "supervision au titre du 1er trimestre 2026."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/21/C-DJ/SE/DAAF/SA du "
                "17 avril 2026 portant validation du compte administratif, exercice 2025 "
                "de la commune de Djidja."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/22/C-DJ/SE/DAAF/SA du "
                "17 avril 2026 portant adoption de l'affectation du résultat du compte "
                "administratif, exercice 2025 de la commune de Djidja."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/23/C-DJ/SE/DAAF/SA du "
                "17 avril 2026 portant adoption du rapport du règlement intérieur du "
                "conseil communal de Djidja, 5ème mandature.")],
        "Transmission pour attributions",
        "Blaise AKPOTROSSOU", ["Le Secrétaire Exécutif,"], "Le Secrétaire Exécutif"),
    _modele(
        "envoi_prefet_rh", "Préfet du Zou · Envoi RH (prise de fonction)",
        "envoi",
        "Monsieur le Préfet départemental du Zou", "ABOMEY",
        [("01", "Attestation de prise de fonction du Maire de la commune de Djidja")],
        "Transmis pour attribution",
        "Blaise AKPOTROSSOU", [], "Le Secrétaire Exécutif",
        dest_attention="Chef service des Ressources Humaines"),
    _modele(
        "maire_conseil_communal", "Maire de Djidja · Conseil communal (compte rendu)",
        "transmission",
        "Monsieur le Maire de la commune", "DJIDJA",
        [("01", "Compte rendu de la quatrième session du conseil communal de Djidja."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/59/C-DJ/SE/DAAF/SA du "
                "30 octobre 2026 portant validation du budget primitif, exercice 2027 de "
                "la commune de Djidja, adopté par le conseil de supervision."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/60/C-DJ/SE/DAAF/SA du "
                "30 octobre 2026 portant adoption du programme annuel des manifestations "
                "officielles sur fonds propres pour l'exercice 2027."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/61/C-DJ/SE/DAAF/SA du "
                "30 octobre 2026 portant adoption du programme annuel des voyages et "
                "missions à l'étranger sur fonds propres pour l'exercice 2027."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/62/C-DJ/SE/DAAF/SA du "
                "30 octobre 2026 portant adoption du rapport d'activités du conseil de "
                "supervision au titre du troisième trimestre 2026."),
         ("01", "Délibération du conseil communal ANNEE 2026 N°12E/63/C-DJ/SE/DAAF/SA du "
                "30 octobre 2026 portant validation du manuel des procédures budgétaires "
                "et comptables des collectivités territoriales adopté par le conseil de "
                "supervision.")],
        "Transmission pour compte rendu",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "maire_supervision", "Maire de Djidja · Conseil de supervision (PDZ)",
        "transmission",
        "Monsieur le Maire de la commune", "DJIDJA",
        [("01", "Compte rendu de la session ordinaire du conseil de supervision du mois "
                "d'octobre 2026."),
         ("01", "Délibération du conseil de supervision ANNEE 2026 N°12E/54/C-DJ/SE/DAAF/SA "
                "du 14 octobre 2026 portant adoption du Plan de Travail Annuel (PTA) 2027 "
                "de la commune de Djidja."),
         ("01", "Délibération du conseil de supervision ANNEE 2026 N°12E/55/C-DJ/SE/DAAF/SA "
                "du 14 octobre 2026 portant adoption du Plan Annuel d'Investissement (PAI) "
                "2027 de la commune de Djidja."),
         ("01", "Délibération du conseil de supervision ANNEE 2026 N°12E/56/C-DJ/SE/DAAF/SA "
                "du 14 octobre 2026 portant adoption du budget primitif, exercice 2027 de "
                "la commune de Djidja."),
         ("01", "Délibération du conseil de supervision ANNEE 2026 N°12E/57/C-DJ/SE/DAAF/SA "
                "du 14 octobre 2026 portant adoption de la convention de partenariat pour "
                "la mobilisation des ressources fiscales de la commune de Djidja au titre "
                "de l'année 2027."),
         ("01", "Délibération du conseil de supervision ANNEE 2026 N°12E/58/C-DJ/SE/DAAF/SA "
                "du 14 octobre 2026 portant adoption du protocole d'accord pour la "
                "mobilisation des recettes non fiscales communales, exercice 2027, entre "
                "le Trésorier Communal et la Mairie de Djidja.")],
        "Transmission pour attributions",
        "Issiakou MOUSSA", _M_DAF),
    _modele(
        "envoi_cascs", "Maire de Djidja · Commission CASCS (envoi de pièces)",
        "envoi",
        "Monsieur le Maire de la commune", "DJIDJA",
        [("02", "Rapport d'étude et de propositions\nProposition de dossiers à "
                "l'auto-saisine de la Commission des Affaires Sociales, Culturelles et "
                "Sportives.")],
        "Transmis pour études",
        "Gafarou FEGNITIOLA", [],
        "Président de la Commission des\nAffaires Sociales, Culturelles et Sportives",
        ref_suffixe="/C-DJ/CASCS/RAP"),
    _modele(
        "rai_verification", "Receveur Auxiliaire des Impôts · Vérification des souches",
        "transmission",
        "Monsieur le Receveur Auxiliaire des Impôts.", "Djidja",
        [("1", "Vérification de la situation des trois souches de tickets de deux mille "
               "(2000) F de CDL vendues portant les numéros 000590, 000591 et 000589 "
               "délivrés le 09 octobre 2026")],
        "Transmis pour vérification",
        "Blaise AKPOTROSSOU", [], "",
        ref_suffixe="/SE/C-DJ/SP"),
]

MODELES_PAR_CLE = {m["cle"]: m for m in MODELES}


def modele(cle):
    """Modèle pré-rempli par sa clé (None s'il n'existe pas)."""
    return MODELES_PAR_CLE.get(cle)


def _norm(texte):
    return " ".join(str(texte or "").lower().split())


def modeles_pour(titre, ville):
    """Modèles dont le destinataire correspond à (titre, ville)."""
    t, v = _norm(titre), _norm(ville)
    return [m for m in MODELES
            if _norm(m["dest_titre"]) == t and _norm(m["dest_ville"]) == v]


def detail_modele(m):
    """Sous-titre lisible d'un modèle pour la liste de choix."""
    nb = len(m["pieces"])
    genre = "Transmission" if m["type"] == "transmission" else "Envoi de pièces"
    return "%s · %d pièce%s · %s" % (genre, nb, "s" if nb > 1 else "", m["observation"])


def formulaire_modele(cle):
    """Formulaire complet (prêt pour moteur.generer) tiré d'un modèle."""
    m = MODELES_PAR_CLE[cle]
    f = nouveau_formulaire()
    f["type"] = m["type"]
    f["lieu_date"] = TYPES[m["type"]]["lieu_date"]
    f["ref_prefixe"] = m["ref_prefixe"]
    f["ref_numero"] = ""
    f["ref_suffixe"] = m["ref_suffixe"]
    f["emetteur"] = m["emetteur"]
    f["dest_titre"] = m["dest_titre"]
    f["dest_attention"] = m["dest_attention"]
    f["dest_ville"] = m["dest_ville"]
    f["pieces"] = [dict(p) for p in m["pieces"]]
    f["observation"] = m["observation"]
    f["mentions"] = list(m["mentions"])
    f["signataire"] = m["signataire"]
    f["modele"] = cle
    return f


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
        "modele": "",
    }
