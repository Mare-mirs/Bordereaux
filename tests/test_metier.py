# -*- coding: utf-8 -*-
"""Tests de la couche métier (validation, génération .docx, stockage).

Ils s'exécutent sans interface graphique :
    python -m pytest
"""
import zipfile

import pytest

import config
import modeles
import moteur
import stockage


def formulaire_valide(type_="transmission"):
    f = modeles.nouveau_formulaire()
    f["type"] = type_
    f["lieu_date"] = modeles.TYPES[type_]["lieu_date"]
    f["ref_numero"] = "12"
    f["dest_titre"] = "Monsieur le Maire de la commune"
    f["dest_ville"] = "DJIDJA"
    f["signataire"] = "Blaise AKPOTROSSOU"
    f["mentions"] = ["Le Secrétaire Exécutif,"]
    f["pieces"] = [
        {"nombre": "1", "sommaire": "Mandat n° 12"},
        {"nombre": "2", "sommaire": "Arrêté n° 45"},
    ]
    return f


# ---------------------------------------------------------------- validation
def test_formulaire_neuf_signale_les_champs_obligatoires():
    erreurs = moteur.valider_details(modeles.nouveau_formulaire())
    champs = [champ for champ, _ in erreurs]
    assert "dest_titre" in champs
    assert "dest_ville" in champs
    assert "piece.0.sommaire" in champs
    assert "signataire" in champs
    # Le type et la date sont déjà valides dans un formulaire neuf.
    assert "type" not in champs
    assert "date" not in champs
    # valider() reste la version « liste de messages ».
    messages = moteur.valider(modeles.nouveau_formulaire())
    assert messages == [message for _, message in erreurs]


def test_formulaire_valide_ne_produit_aucune_erreur():
    assert moteur.valider_details(formulaire_valide()) == []
    assert moteur.valider_details(formulaire_valide("envoi")) == []


def test_erreurs_date_nombre_et_sommaire():
    f = formulaire_valide()
    f["jour"] = "32"
    f["pieces"] = [
        {"nombre": "0", "sommaire": "Mandat"},
        {"nombre": "abc", "sommaire": ""},
    ]
    champs = dict(moteur.valider_details(f))
    assert "date" in champs
    assert "piece.0.nombre" in champs
    assert "piece.1.nombre" in champs
    assert "piece.1.sommaire" in champs


def test_ligne_de_piece_vide_est_ignoree():
    f = formulaire_valide()
    f["pieces"] = [
        {"nombre": "1", "sommaire": "Mandat n° 12"},
        {"nombre": "", "sommaire": ""},
    ]
    assert moteur.valider_details(f) == []
    assert len(moteur.pieces_valides(f)) == 1


def test_aucune_piece_valide_signale_la_section_pieces():
    f = formulaire_valide()
    f["pieces"] = [{"nombre": "", "sommaire": "   "}]
    champs = [champ for champ, _ in moteur.valider_details(f)]
    assert champs == ["pieces"]


# ---------------------------------------------------------------- génération
def test_generation_transmission_contenu_et_en_tete(tmp_path):
    f = formulaire_valide()
    chemin = moteur.generer(f, dossier=str(tmp_path))
    assert chemin.endswith(".docx")
    with zipfile.ZipFile(chemin) as z:
        noms = set(z.namelist())
        assert "word/document.xml" in noms
        xml = z.read("word/document.xml").decode("utf-8")
        # L'en-tête officiel (tout sauf document.xml) est conservé à l'identique.
        with zipfile.ZipFile(config.ENTETE) as src:
            for info in src.infolist():
                if info.filename != "word/document.xml":
                    assert z.read(info.filename) == src.read(info.filename)
        if "word/header1.xml" in noms:
            assert len(z.read("word/header1.xml")) > 0
    assert "BORDEREAU DE TRANSMISSION DES PIECES" in xml
    assert "Monsieur le Maire de la commune" in xml
    assert "DJIDJA" in xml
    assert "Mandat n° 12" in xml
    assert "Arrêté n° 45" in xml
    assert "Transmis pour attribution" in xml
    assert "Le Secrétaire Exécutif," in xml
    assert "Blaise AKPOTROSSOU" in xml
    assert "N°12E/12/SE/C-DJ/DAAF/SA" in xml
    assert xml.count("<w:gridCol") == 3  # transmission : 3 colonnes


def test_generation_envoi_quatre_colonnes(tmp_path):
    f = formulaire_valide("envoi")
    chemin = moteur.generer(f, dossier=str(tmp_path))
    with zipfile.ZipFile(chemin) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "BORDEREAU D'ENVOI DE PIECES" in xml
    assert xml.count("<w:gridCol") == 4
    assert "Fait à Djidja, le" in xml
    assert ">01<" in xml and ">02<" in xml


def test_generer_refuse_un_formulaire_invalide(tmp_path):
    with pytest.raises(ValueError):
        moteur.generer(modeles.nouveau_formulaire(), dossier=str(tmp_path))


def test_nom_fichier_transmission():
    f = formulaire_valide()
    nom = moteur.nom_fichier(f)
    assert nom.startswith("Bordereau_Transmission_")
    assert nom.endswith(".docx")


# ---------------------------------------------------------------- stockage
def test_stockage_historique_et_carnet(tmp_path, monkeypatch):
    hist = tmp_path / "historique"
    hist.mkdir()
    monkeypatch.setattr(config, "dossier_historique", lambda: str(hist))
    monkeypatch.setattr(config, "fichier_carnet", lambda: str(tmp_path / "carnet.json"))

    f = formulaire_valide()
    nom = stockage.sauver_bordereau(f, str(tmp_path / "Bordereau_test.docx"), "file:///doc.docx")
    assert nom.endswith(".json")
    liste = stockage.lister_bordereaux()
    assert len(liste) == 1
    assert liste[0]["_fichier_json"] == nom
    assert liste[0]["formulaire"]["dest_ville"] == "DJIDJA"
    assert liste[0]["uri_public"] == "file:///doc.docx"

    stockage.supprimer_bordereau(nom)
    assert stockage.lister_bordereaux() == []

    stockage.ajouter_destinataire("Monsieur le Maire", "", "DJIDJA")
    stockage.ajouter_destinataire("Monsieur le Maire", "", "DJIDJA")  # doublon ignoré
    stockage.ajouter_signataire("Blaise AKPOTROSSOU", ["Le Secrétaire Exécutif,"], "Le SE")
    stockage.ajouter_signataire("Blaise AKPOTROSSOU", ["Le Secrétaire Exécutif,"], "Le SE")
    car = stockage.carnet()
    assert len(car["destinataires"]) == 1
    assert len(car["signataires"]) == 1
    assert car["destinataires"][0]["ville"] == "DJIDJA"
    assert car["signataires"][0]["signataire"] == "Blaise AKPOTROSSOU"


# ---------------------------------------------------------------- modèles & références
def test_chaque_modele_est_complet_et_valide():
    assert len(modeles.MODELES) >= 8
    cles = set()
    for m in modeles.MODELES:
        assert m["cle"] not in cles, "clé de modèle en double"
        cles.add(m["cle"])
        f = modeles.formulaire_modele(m["cle"])
        assert moteur.valider_details(f) == [], m["cle"]
        assert f["pieces"] and all(p["sommaire"].strip() for p in f["pieces"]), m["cle"]
        assert f["observation"].strip(), m["cle"]
        assert f["dest_titre"].strip() and f["dest_ville"].strip(), m["cle"]
        assert f["signataire"].strip(), m["cle"]
        assert f["ref_suffixe"] in modeles.REFERENCES_SUFFIXES, m["cle"]


def test_references_par_destinataire():
    par_nom = {d["nom"]: d for d in modeles.DESTINATAIRES}
    assert par_nom["Contrôleur Financier du Zou (Abomey)"]["ref_suffixe"] == "/SE/C-DJ/DAAF/SA"
    assert par_nom["Receveur Auxiliaire des Impôts (Djidja)"]["ref_suffixe"] == "/SE/C-DJ/SP"
    trouves = modeles.modeles_pour("Monsieur le Receveur Auxiliaire des Impôts.", "Djidja")
    assert [m["cle"] for m in trouves] == ["rai_verification"]
    assert trouves[0]["ref_suffixe"] == "/SE/C-DJ/SP"
    assert modeles.modeles_pour("Monsieur le Receveur Auxiliaire des Impôts.", "ABOMEY") == []


def test_modeles_par_destinataire_tous_pre_remplis():
    trouves = modeles.modeles_pour("Monsieur le Maire de la commune", "DJIDJA")
    assert len(trouves) >= 2
    assert trouves[0]["type"] == "transmission"
    assert all(p["sommaire"].strip() for p in trouves[0]["pieces"])
    envois = [m for m in trouves if m["type"] == "envoi"]
    assert envois and envois[0]["ref_suffixe"] == "/C-DJ/CASCS/RAP"
    assert envois[0]["dest_attention"] == ""
    # Chaque destinataire prédéfini a au moins un modèle pré-rempli correspondant.
    for d in modeles.DESTINATAIRES:
        assert modeles.modeles_pour(d["titre"], d["ville"]), d["nom"]


def test_generation_depuis_un_modele(tmp_path):
    f = modeles.formulaire_modele("cnss_visa")
    chemin = moteur.generer(f, dossier=str(tmp_path))
    with zipfile.ZipFile(chemin) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "Mandat n° 461, 462, 463, 464, 465" in xml
    assert "Transmis pour visa" in xml
    assert "N°12E/" in xml and "/SE/C-DJ/DAAF/SA" in xml
    assert "Monsieur le Chef d'Agence CNSS Zou" in xml


def test_reference_automatique_enregistree_sous_le_destinataire(tmp_path, monkeypatch):
    carnet = tmp_path / "carnet.json"
    monkeypatch.setattr(config, "fichier_carnet", lambda: str(carnet))
    stockage.memoriser_reference("Monsieur le Receveur Auxiliaire des Impôts.", "Djidja",
                                 "N°12E/", "/SE/C-DJ/SP")
    cle = stockage.cle_destinataire("Monsieur le Receveur Auxiliaire des Impôts.", "Djidja")
    assert stockage.references()[cle] == {"ref_prefixe": "N°12E/", "ref_suffixe": "/SE/C-DJ/SP"}
    # Un nouveau destinataire garde sa référence dans le carnet.
    stockage.ajouter_destinataire("Monsieur le Directeur Général", "", "COTONOU",
                                  "N°12E/", "/SE/C-DJ/DAAF/SA")
    car = stockage.carnet()
    assert len(car["destinataires"]) == 1
    assert car["destinataires"][0]["ref_suffixe"] == "/SE/C-DJ/DAAF/SA"
    cle2 = stockage.cle_destinataire("Monsieur le Directeur Général", "COTONOU")
    assert stockage.references()[cle2]["ref_suffixe"] == "/SE/C-DJ/DAAF/SA"
    # Mémoriser à nouveau ne crée pas de doublon.
    stockage.memoriser_reference("Monsieur le Receveur Auxiliaire des Impôts.", "Djidja",
                                 "N°12E/", "/SE/C-DJ/DAAF/SA")
    assert len(stockage.references()) == 2
    assert stockage.references()[cle]["ref_suffixe"] == "/SE/C-DJ/DAAF/SA"
