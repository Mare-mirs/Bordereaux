# -*- coding: utf-8 -*-
"""Validation + génération du document Word (.docx) d'un bordereau.

Le .docx est écrit directement (zipfile + XML) : aucune dépendance native
(lxml, python-docx), ce qui rend le build Android beaucoup plus fiable.
"""
import datetime
import os
import re
import unicodedata
import zipfile
from xml.sax.saxutils import escape

import config
import modeles

NBSP = "\u00a0"
TWIPS_PAGE_LARGEUR = 11906
MARGE_G, MARGE_D = 1134, 1133
LARGEUR_UTILE = TWIPS_PAGE_LARGEUR - MARGE_G - MARGE_D  # 9495
RETRAIT_DROIT = 5000      # bloc destinataire / signature
RETRAIT_DATE = 4300



# ======================================================================
#  Utilitaires
# ======================================================================
def _txt(valeur):
    return (valeur or "").strip()


def _lignes(valeur):
    return [l.strip() for l in (valeur or "").replace("\r", "").split("\n") if l.strip()]


def _zero(n):
    n = _txt(n)
    return n.zfill(2) if n.isdigit() else n


def _jour_texte(jour):
    return "1er" if str(jour).strip() in ("1", "01") else str(int(jour))


def date_texte(f):
    return "%s %s %s" % (_jour_texte(f["jour"]), _txt(f["mois"]).lower(), _txt(f["annee"]))


def _slug(texte, maxi=40):
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")
    return (t[:maxi] or "bordereau")


# ======================================================================
#  Validation
# ======================================================================
def pieces_valides(f):
    """Lignes non vides (une ligne totalement vide est ignorée)."""
    res = []
    for p in f.get("pieces", []):
        if _txt(p.get("nombre")) or _txt(p.get("sommaire")):
            res.append(p)
    return res


def valider_details(f):
    """Erreurs de saisie avec la zone fautive : [(champ, message)].

    `champ` vaut « type », « dest_titre », « dest_ville », « lieu_date »,
    « date », « pieces », « piece.0.nombre », « piece.2.sommaire » ou
    « signataire » : l'interface s'en sert pour entourer le champ en rouge.
    """
    erreurs = []
    if f.get("type") not in modeles.TYPES:
        erreurs.append(("type", "Type de bordereau inconnu."))
    if not _txt(f.get("dest_titre")):
        erreurs.append(("dest_titre",
                        "Destinataire : indiquez le titre (ex. « Monsieur le Maire »)."))
    if not _txt(f.get("dest_ville")):
        erreurs.append(("dest_ville", "Destinataire : indiquez la ville."))
    if not _txt(f.get("lieu_date")):
        erreurs.append(("lieu_date", "Indiquez le lieu (ex. « Djidja, le »)."))
    try:
        j = int(_txt(f.get("jour")))
        a = int(_txt(f.get("annee")))
        m = modeles.MOIS.index(_txt(f.get("mois")).lower()) + 1
        datetime.date(a, m, j)
    except Exception:
        erreurs.append(("date", "Date invalide (jour, mois, année)."))
    au_moins_une = False
    for i, p in enumerate(f.get("pieces", []), 1):
        nombre, sommaire = _txt(p.get("nombre")), _txt(p.get("sommaire"))
        if not nombre and not sommaire:
            continue  # ligne entièrement vide : ignorée, comme à la génération
        au_moins_une = True
        if not sommaire:
            erreurs.append(("piece.%d.sommaire" % (i - 1), "Pièce %d : le sommaire est vide." % i))
        if not nombre.isdigit() or int(nombre) <= 0:
            erreurs.append(("piece.%d.nombre" % (i - 1),
                            "Pièce %d : le nombre doit être un entier positif." % i))
    if not au_moins_une:
        erreurs.append(("pieces", "Ajoutez au moins une pièce."))
    if not _txt(f.get("signataire")):
        erreurs.append(("signataire", "Indiquez le nom du signataire."))
    return erreurs


def valider(f):
    """Liste des messages d'erreur (vide si le formulaire est prêt à générer)."""
    return [message for _, message in valider_details(f)]


# ======================================================================
#  Briques XML
# ======================================================================
def _run(texte, b=False, i=False, u=False, sz=24, police="Times New Roman", fond=None, sym=False):
    rpr = ""
    if police:
        rpr += '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>' % (police, police, police)
    if b:
        rpr += "<w:b/><w:bCs/>"
    if i:
        rpr += "<w:i/><w:iCs/>"
    if u:
        rpr += '<w:u w:val="single"/>'
    if fond:
        rpr += '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % fond
    rpr += '<w:sz w:val="%d"/><w:szCs w:val="%d"/>' % (sz, sz)
    return '<w:r><w:rPr>%s</w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, escape(texte))


def _para(runs, jc="left", gauche=0, avant=0, apres=0, interligne=None, bordure_bas=False,
          garder=False):
    ppr = ""
    if garder:
        ppr += "<w:keepNext/><w:keepLines/>"
    if bordure_bas:
        ppr += ('<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="808080"/></w:pBdr>')
    sp = '<w:spacing w:before="%d" w:after="%d"' % (avant, apres)
    if interligne:
        sp += ' w:line="%d" w:lineRule="auto"' % interligne
    sp += "/>"
    ppr += sp
    if gauche:
        ppr += '<w:ind w:left="%d"/>' % gauche
    ppr += '<w:jc w:val="%s"/>' % jc
    if isinstance(runs, (list, tuple)):
        runs = "".join(runs)
    return "<w:p><w:pPr>%s</w:pPr>%s</w:p>" % (ppr, runs)


def _cellule(contenu, largeur, vmerge=None, valign="top", bordures=True, marge=80):
    tcpr = '<w:tcW w:w="%d" w:type="dxa"/>' % largeur
    if vmerge == "restart":
        tcpr += '<w:vMerge w:val="restart"/>'
    elif vmerge == "suite":
        tcpr += "<w:vMerge/>"
    if not bordures:
        tcpr += ('<w:tcBorders><w:top w:val="nil"/><w:left w:val="nil"/>'
                 '<w:bottom w:val="nil"/><w:right w:val="nil"/></w:tcBorders>')
    tcpr += '<w:vAlign w:val="%s"/>' % valign
    return "<w:tc><w:tcPr>%s</w:tcPr>%s</w:tc>" % (tcpr, contenu)


# ======================================================================
#  Corps
# ======================================================================
def _bloc_destinataire(f):
    out = []
    for l in _lignes(f.get("emetteur")):
        out.append(_para(_run(l, sz=24), gauche=RETRAIT_DROIT))
    out.append(_para(_run("A", b=True, sz=24), gauche=RETRAIT_DROIT, avant=160, apres=60))
    out.append(_para(_run(_txt(f["dest_titre"]), sz=24), gauche=RETRAIT_DROIT))
    if _txt(f.get("dest_attention")):
        out.append(_para([_run("Attention", u=True, sz=24),
                          _run(" : " + _txt(f["dest_attention"]), sz=24)], gauche=RETRAIT_DROIT))
    out.append(_para(_run(_txt(f["dest_ville"]).upper() if _txt(f["dest_ville"]).islower()
                          else _txt(f["dest_ville"]), b=True, sz=24),
                     gauche=RETRAIT_DROIT, avant=60))
    return "".join(out)


def _ligne_reference(f):
    num = _txt(f.get("ref_numero")) or (NBSP * 8)
    texte = "%s%s%s" % (_txt(f.get("ref_prefixe")) or modeles.REFERENCE_PREFIXE,
                        num, _txt(f.get("ref_suffixe")))
    return _para(_run(texte, b=True, sz=22), avant=40, apres=60)


def _cellule_texte(texte, largeur, jc="left", b=False, i=False, vmerge=None, valign="center", sz=24):
    lignes = _lignes(texte) or [""]
    contenu = "".join(_para(_run(l, b=b, i=i, sz=sz), jc=jc, avant=90, apres=90) for l in lignes)
    return _cellule(contenu, largeur, vmerge=vmerge, valign=valign)


def _tableau(f):
    t = modeles.TYPES[f["type"]]
    cols = t["colonnes"]
    pieces = pieces_valides(f)
    if f["type"] == "envoi":
        w = [800, 1400, 5144, 2295]
        entete_gras_italique = False
    else:
        w = [1200, 6044, 2395]
        entete_gras_italique = True
    assert sum(w) == LARGEUR_UTILE

    bord = ("".join('<w:%s w:val="single" w:sz="6" w:space="0" w:color="000000"/>' % s
                    for s in ("top", "left", "bottom", "right", "insideH", "insideV")))
    xml = ('<w:tbl><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:tblBorders>%s</w:tblBorders>'
           '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/>'
           '<w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>%s</w:tblGrid>'
           % (LARGEUR_UTILE, bord, "".join('<w:gridCol w:w="%d"/>' % x for x in w)))

    # ligne d'en-tête
    cells = "".join(
        _cellule_texte(c, w[k], jc="center", b=True, i=entete_gras_italique, sz=24)
        for k, c in enumerate(cols))
    xml += "<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>%s</w:tr>" % cells

    # lignes
    for idx, p in enumerate(pieces):
        vm = "restart" if idx == 0 else "suite"
        obs = _txt(f.get("observation")) if idx == 0 else ""
        if f["type"] == "envoi":
            c = (_cellule_texte("%02d" % (idx + 1), w[0], jc="center")
                 + _cellule_texte(_zero(p["nombre"]), w[1], jc="center")
                 + _cellule_texte(p["sommaire"], w[2], jc="center")
                 + _cellule_texte(obs, w[3], jc="center", vmerge=vm))
        else:
            c = (_cellule_texte(_zero(p["nombre"]), w[0], jc="center")
                 + _cellule_texte(p["sommaire"], w[1], jc="left")
                 + _cellule_texte(obs, w[2], jc="center", vmerge=vm))
        xml += "<w:tr><w:trPr><w:cantSplit/></w:trPr>%s</w:tr>" % c
    return xml + "</w:tbl>"


def _bloc_signature(f):
    out = [_para(_run("%s %s" % (_txt(f["lieu_date"]), date_texte(f)), i=True, sz=24),
                 gauche=RETRAIT_DATE, avant=360, apres=60, garder=True)]
    mentions = f.get("mentions") or []
    if isinstance(mentions, str):
        mentions = _lignes(mentions)
    for m in mentions:
        out.append(_para(_run(m, sz=24), jc="center", gauche=RETRAIT_DROIT, garder=True))
    out.append(_para(_run(_txt(f["signataire"]), b=True, sz=24), jc="center",
                     gauche=RETRAIT_DROIT, avant=1300))
    return "".join(out)


def construire_corps_xml(f):
    """Éléments à insérer dans le corps de entete.docx (l'en-tête vient du modèle)."""
    t = modeles.TYPES[f["type"]]
    return (
        _ligne_reference(f)
        + _bloc_destinataire(f)
        + _para(_run(t["titre"], b=True, sz=26), jc="center", avant=300, apres=180, garder=True)
        + _tableau(f)
        + _bloc_signature(f)
    )


# ======================================================================
#  Assemblage dans le modèle officiel entete.docx
# ======================================================================
class ErreurModele(Exception):
    pass


def verifier_modele():
    if not os.path.exists(config.ENTETE):
        raise ErreurModele("Le modèle d'en-tête est introuvable : %s. "
                           "Placez le fichier ressources/entete.docx dans l'application." % config.ENTETE)


def _inserer_dans_modele(document_xml, corps_xml):
    """Insère le corps juste avant le sectPr final (comme le fait l'app des autorisations)."""
    i = document_xml.rfind("<w:sectPr")
    if i < 0:
        raise ErreurModele("entete.docx : section finale introuvable.")
    return document_xml[:i] + corps_xml + document_xml[i:]


def nom_fichier(f):
    t = "Transmission" if f["type"] == "transmission" else "Envoi"
    dest = _slug(_txt(f.get("dest_titre")).replace("Monsieur", "").replace("le ", " "), 28)
    try:
        m = modeles.MOIS.index(_txt(f["mois"]).lower()) + 1
        d = "%04d%02d%02d" % (int(f["annee"]), m, int(f["jour"]))
    except Exception:
        d = datetime.date.today().strftime("%Y%m%d")
    h = datetime.datetime.now().strftime("%H%M%S")
    return "Bordereau_%s_%s_%s_%s.docx" % (t, dest, d, h)


def generer(f, dossier=None):
    """Génère le .docx et retourne son chemin. Lève ValueError si invalide."""
    erreurs = valider(f)
    if erreurs:
        raise ValueError("\n".join(erreurs))
    dossier = dossier or config.dossier_sorties()
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, nom_fichier(f))
    verifier_modele()
    corps = construire_corps_xml(f)
    with zipfile.ZipFile(config.ENTETE, "r") as src, \
            zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "word/document.xml":
                data = _inserer_dans_modele(data.decode("utf-8"), corps).encode("utf-8")
            z.writestr(info, data)
    return chemin
