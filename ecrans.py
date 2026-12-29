# -*- coding: utf-8 -*-
"""Écrans de l'application (Kivy pur) : accueil, saisie, résultat, historique.

Design « relief 3D » : cartes colorées par section, zones de saisie en creux
avec libellé, exemple et phrase d'aide, boutons qui s'enfoncent au toucher.
La logique Word reste dans moteur.py ; ici on ne fait que collecter et montrer.
"""
from __future__ import annotations

import datetime
import os
import unicodedata

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex as hexc

import config
import dialogues
import modeles
import moteur
import partage
import stockage
import style
from icones import Icone
from outils import journal
from style import BORDURE, ENCRE, ERREUR, FOND, GRIS, GRIS_CLAIR, VERT_FONCE, clair, sombre
from widgets3d import (
    Btn3D,
    Champ3D,
    ImeSafeTextInput,
    Inset,
    Raised,
    Tuile3D,
    bande_tricolore,
    etiquette,
    icone_bouton,
)

# Couleur, icône et libellés de chaque type de bordereau
TYPES_UI = {
    "transmission": {"couleur": hexc("#0B7A4B"), "icone": "send",
                     "titre": "Transmission", "sous_titre": "3 colonnes"},
    "envoi": {"couleur": hexc("#D9480F"), "icone": "file-export-outline",
              "titre": "Envoi de pièces", "sous_titre": "4 colonnes"},
}


# --------------------------------------------------------------------------
#  Petits utilitaires de mise en page
# --------------------------------------------------------------------------
def _fond(widget, couleur=FOND):
    """Peint le fond d'un conteneur (suit sa position et sa taille)."""
    with widget.canvas.before:
        Color(*couleur)
        rect = Rectangle(pos=widget.pos, size=widget.size)
    widget.bind(pos=lambda i, v: setattr(rect, "pos", v),
                size=lambda i, v: setattr(rect, "size", v))


def _liste_defilante():
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(20),
                    padding=[0, 0, 0, dp(24)])
    box.bind(minimum_height=box.setter("height"))
    sv = ScrollView(do_scroll_x=False, bar_width=dp(4), bar_color=VERT_FONCE)
    sv.add_widget(box)
    return sv, box


def _normaliser(texte):
    t = unicodedata.normalize("NFKD", texte or "").encode("ascii", "ignore").decode("ascii")
    return " ".join(t.lower().split())


def _bouton(texte, action, couleur, icone="", hauteur=54, taille=14.5):
    b = Btn3D(text=texte, icone=icone, face_color=couleur, size_hint_y=None, height=dp(hauteur),
              font_size_sp=taille, radius=dp(15), depth=dp(5), padding=[dp(8), dp(6)])
    b.bind(on_release=lambda *_: action())
    return b


def _date_longue(f):
    jour = str(f.get("jour", "")).strip()
    mois = str(f.get("mois", "")).strip()
    annee = str(f.get("annee", "")).strip()
    return ("%s %s %s" % (jour, mois, annee)).strip() or "date non précisée"


class BarreTitre(BoxLayout):
    """Bande tricolore + barre de titre en relief (retour, titre, sous-titre)."""

    def __init__(self, titre, sous_titre="", accent=VERT_FONCE, retour=None, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, height=dp(5) + dp(86), **kw)
        self.add_widget(bande_tricolore())
        self.barre = Raised(size_hint_y=None, height=dp(86), face_color=accent, radius=0, depth=dp(5),
                            padding=[dp(10), dp(8), dp(10), dp(8)], spacing=dp(8))
        if retour is not None:
            b = icone_bouton("arrow-left", sombre(accent, .72), largeur=46, taille=24)
            b.bind(on_release=lambda *_: retour())
            self.barre.add_widget(b)
        col = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(52),
                        pos_hint={"center_y": .5}, spacing=0)
        self._titre = Label(text=titre, bold=True, font_size=sp(19), color=[1, 1, 1, 1],
                            halign="left", valign="middle", size_hint_y=None, height=dp(29),
                            shorten=True, shorten_from="right")
        self._titre.bind(size=lambda i, s: setattr(i, "text_size", s))
        self._sous = Label(text=sous_titre, bold=True, font_size=sp(11.5), color=[1, 1, 1, .78],
                           halign="left", valign="middle", size_hint_y=None, height=dp(19),
                           shorten=True, shorten_from="right")
        self._sous.bind(size=lambda i, s: setattr(i, "text_size", s))
        col.add_widget(self._titre)
        col.add_widget(self._sous)
        self.barre.add_widget(col)
        self.add_widget(self.barre)

    def set_sous_titre(self, texte):
        self._sous.text = texte


class EnteteSection(Raised):
    """Bandeau coloré numéroté en tête de section."""

    def __init__(self, numero, titre, icone, accent, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(42),
                         face_color=accent, radius=dp(14), depth=dp(4),
                         padding=[dp(12), 0, dp(12), 0], spacing=dp(8), **kw)
        self.add_widget(Icone(nom=icone, taille=20, couleur=[1, 1, 1, .95],
                              size_hint_x=None, width=dp(22)))
        lbl = Label(text="%02d  ·  %s" % (numero, titre.upper()), bold=True, font_size=sp(13.5),
                    color=[1, 1, 1, 1], halign="left", valign="middle")
        lbl.bind(size=lambda i, s: setattr(i, "text_size", s))
        self.add_widget(lbl)


def _carte_section(numero, titre, icone, accent, intro=""):
    carte = Raised(orientation="vertical", auto_height=True, face_color=clair(accent, .93),
                   border_color=clair(accent, .55), border_width=dp(1.2),
                   padding=[dp(14), dp(14), dp(14), dp(14)], spacing=dp(14),
                   radius=dp(22), depth=dp(7))
    carte.add_widget(EnteteSection(numero, titre, icone, accent))
    if intro:
        carte.add_widget(etiquette(intro, 12.5, sombre(accent, .6), False))
    return carte


# ======================================================================
#  ACCUEIL
# ======================================================================
class EcranAccueil(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="accueil", **kw)
        self.app = app
        racine = BoxLayout(orientation="vertical")
        _fond(racine, FOND)
        racine.add_widget(bande_tricolore())
        racine.add_widget(self._entete())

        sv, boite = _liste_defilante()
        boite.padding = [dp(14), dp(24), dp(14), dp(28)]
        boite.spacing = dp(20)

        accueil = Raised(orientation="vertical", auto_height=True, face_color=[1, 1, 1, 1],
                         border_color=clair(VERT_FONCE, .55), border_width=dp(1.2),
                         padding=[dp(16)] * 4, spacing=dp(8), radius=dp(22), depth=dp(6))
        accueil.add_widget(etiquette("BIENVENUE À LA MAIRIE DE DJIDJA", 11.5, style.ACCENT_REFERENCE))
        accueil.add_widget(etiquette("Bordereaux officiels", 22, sombre(VERT_FONCE, .85)))
        accueil.add_widget(etiquette(
            "Créez en quelques touches vos bordereaux de transmission et d'envoi de pièces, "
            "prêts à imprimer ou à partager en Word.", 13.5, ENCRE, False))
        boite.add_widget(accueil)

        boite.add_widget(etiquette("CHOISIR UN TYPE DE BORDEREAU", 12.5, sombre(FOND, .45)))
        grille = GridLayout(cols=2, size_hint_y=None, row_default_height=dp(112),
                            row_force_default=True, spacing=dp(18), padding=[0, 0, 0, dp(8)])
        grille.bind(minimum_height=grille.setter("height"))
        for cle, infos in TYPES_UI.items():
            tuile = Tuile3D(infos["icone"], infos["titre"], infos["sous_titre"],
                            accent=infos["couleur"], padding=[dp(8), dp(10), dp(8), dp(8)],
                            radius=dp(20), depth=dp(6))
            tuile.bind(on_release=lambda w, k=cle: self.app.nouveau(k))
            grille.add_widget(tuile)
        boite.add_widget(grille)
        boite.add_widget(etiquette(
            "Touchez un type pour commencer, ou utilisez les boutons ci-dessous.",
            12, GRIS, False, "center"))

        self.btn_nouveau = _bouton("NOUVEAU BORDEREAU", lambda: self.app.nouveau(None), VERT_FONCE,
                                   icone="file-document-plus-outline", hauteur=58, taille=15)
        boite.add_widget(self.btn_nouveau)
        self.btn_histo = _bouton("MES BORDEREAUX", self.app.ouvrir_historique, hexc("#D9480F"),
                                 icone="folder-open", hauteur=58, taille=15)
        boite.add_widget(self.btn_histo)

        emplacement = ("Téléchargements/BordereauxDjidja" if config.IS_ANDROID
                       else "Documents/BordereauxDjidja")
        info = Raised(orientation="horizontal", auto_height=True,
                      face_color=clair(style.ACCENT_ACTION, .93),
                      border_color=clair(style.ACCENT_ACTION, .45), border_width=dp(1.2),
                      padding=[dp(12), dp(10), dp(12), dp(10)], spacing=dp(10),
                      radius=dp(16), depth=dp(4))
        info.add_widget(Icone(nom="information-outline", taille=22, couleur=style.ACCENT_ACTION,
                              size_hint=(None, None), size=(dp(24), dp(24)),
                              pos_hint={"center_y": .5}))
        info.add_widget(etiquette(
            "Chaque bordereau généré est enregistré en Word (.docx) dans %s, "
            "puis peut être partagé ou ouvert." % emplacement,
            12, sombre(style.ACCENT_ACTION, .7), False))
        boite.add_widget(info)

        racine.add_widget(sv)
        self.add_widget(racine)

    def _entete(self):
        barre = Raised(size_hint_y=None, height=dp(108), face_color=VERT_FONCE, radius=0,
                       depth=dp(6), padding=[dp(14), dp(8), dp(12), dp(8)], spacing=dp(10))
        barre.add_widget(Image(source=config.ressource(os.path.join("assets", "logo_mairie.png")),
                               size_hint=(None, None), size=(dp(54), dp(74)),
                               pos_hint={"center_y": .5}, fit_mode="contain"))
        col = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(80),
                        pos_hint={"center_y": .5}, spacing=0)
        for texte, taille, coul, hauteur in (
                ("MAIRIE DE DJIDJA", 10, [1, 1, 1, .9], dp(15)),
                ("SERVICE ADMINISTRATIF", 8.5, [1, 1, 1, .72], dp(12)),
                ("Bordereaux", 23, [1, 1, 1, 1], dp(34)),
                ("Générateur de documents officiels", 11, style.OR, dp(19))):
            lbl = Label(text=texte, font_size=sp(taille), bold=True, color=coul, halign="left",
                        valign="middle", size_hint_y=None, height=hauteur)
            lbl.bind(size=lambda i, s: setattr(i, "text_size", (s[0], None)))
            col.add_widget(lbl)
        barre.add_widget(col)
        return barre

    def on_pre_enter(self, *args):
        n = len(stockage.lister_bordereaux())
        self.btn_histo.text = "MES BORDEREAUX (%d)" % n if n else "MES BORDEREAUX"


# ======================================================================
#  SAISIE
# ======================================================================
class CartePiece(Raised):
    """Carte d'une pièce du bordereau : numéro, nombre, sommaire, retrait."""

    def __init__(self, nombre, sommaire, accent, on_supprimer, **kw):
        super().__init__(orientation="vertical", auto_height=True, face_color=[1, 1, 1, 1],
                         edge_color=BORDURE, border_color=clair(accent, .5),
                         border_width=dp(1.2), padding=[dp(12), dp(10), dp(12), dp(12)],
                         spacing=dp(10), radius=dp(16), depth=dp(5), **kw)
        tete = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.titre = etiquette("PIÈCE N° 1", 13, sombre(accent, .85))
        tete.add_widget(self.titre)
        sup = Btn3D(with_label=False, size_hint=(None, None), size=(dp(42), dp(36)),
                    face_color=clair(ERREUR, .9), radius=dp(11), depth=dp(3), padding=0,
                    pos_hint={"center_y": .5})
        sup.add_widget(Widget())
        sup.add_widget(Icone(nom="delete-outline", taille=21, couleur=ERREUR))
        sup.add_widget(Widget())
        sup.bind(on_release=lambda *_: on_supprimer(self))
        tete.add_widget(sup)
        self.add_widget(tete)

        self.nombre = Champ3D("Nombre de pièces", str(nombre or ""), accent, hint="Ex. 1",
                              filtre="int", type_clavier="number", aide="Entier positif.")
        self.nombre.size_hint_x = None
        self.nombre.width = dp(150)
        self.add_widget(self.nombre)
        self.sommaire = Champ3D(
            "Sommaire", sommaire or "", accent, multiligne=True, hauteur=dp(88),
            hint="Ex. Mandat n° 12, 13",
            aide="Décrivez la pièce : ce texte s'écrit dans la colonne « Sommaire ».")
        self.add_widget(self.sommaire)

    def numeroter(self, n):
        self.titre.text = "PIÈCE N° %d" % n


class EcranSaisie(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="saisie", **kw)
        self.app = app
        self.type_courant = modeles.TYPE_PAR_DEFAUT
        aujourd_hui = datetime.date.today()
        self.mois = modeles.MOIS[aujourd_hui.month - 1]
        self.jour = str(aujourd_hui.day)
        self.annee = str(aujourd_hui.year)
        self.pieces = []
        # Remplis automatiquement (jamais saisis à la main) :
        self.ref_prefixe = modeles.REFERENCE_PREFIXE
        self.ref_numero = ""
        self.ref_suffixe = modeles.REF_SUFFIXE_DEFAUT
        self.emetteur = ""
        self.lieu_date = modeles.TYPES[self.type_courant]["lieu_date"]
        self.modele_courant = ""

        racine = BoxLayout(orientation="vertical")
        _fond(racine, FOND)
        self.barre = BarreTitre("Nouveau bordereau", "", VERT_FONCE, retour=self.app.accueil)
        racine.add_widget(self.barre)
        self.scroll, self.boite = _liste_defilante()
        self.boite.padding = [dp(14), dp(22), dp(14), dp(10)]
        self._construire()
        racine.add_widget(self.scroll)
        racine.add_widget(self._pied())
        self.add_widget(racine)

    # ------------------------------------------------------------ pied
    def _pied(self):
        pied = BoxLayout(size_hint_y=None, height=dp(82),
                         padding=[dp(10), dp(12), dp(10), dp(16)], spacing=dp(10))
        with pied.canvas.before:
            Color(1, 1, 1, 1)
            self._pied_rect = Rectangle(pos=pied.pos, size=pied.size)
            Color(0, 0, 0, .10)
            self._pied_ligne = Rectangle(pos=(0, 0), size=(0, dp(1)))

        def dessiner(inst, _valeur):
            self._pied_rect.pos = inst.pos
            self._pied_rect.size = inst.size
            self._pied_ligne.pos = (inst.x, inst.top)
            self._pied_ligne.size = (inst.width, dp(1))

        pied.bind(pos=dessiner, size=dessiner)
        retour = Btn3D(text="RETOUR", font_size_sp=13, size_hint_x=.32,
                       face_color=sombre(FOND, .5), text_color=ENCRE, padding=[dp(4), dp(6)])
        retour.bind(on_release=lambda *_: self.app.accueil())
        self.btn_generer = Btn3D(text="GÉNÉRER LE WORD", icone="file-word-outline",
                                 font_size_sp=14, size_hint_x=.68, face_color=VERT_FONCE,
                                 padding=[dp(4), dp(6)])
        self.btn_generer.bind(on_release=lambda *_: self.generer())
        pied.add_widget(retour)
        pied.add_widget(self.btn_generer)
        return pied

    # ------------------------------------------------------------ construction
    def _construire(self):
        b = self.boite

        # 1. Type de bordereau + modèles prêts à l'emploi
        acc = style.ACCENT_TYPE
        c = _carte_section(1, "Type de bordereau", "file-document-outline", acc)
        grille = GridLayout(cols=2, size_hint_y=None, row_default_height=dp(110),
                            row_force_default=True, spacing=dp(16), padding=[0, 0, 0, dp(6)])
        grille.bind(minimum_height=grille.setter("height"))
        self.tuiles = {}
        for cle, infos in TYPES_UI.items():
            t = Tuile3D(infos["icone"], infos["titre"], infos["sous_titre"],
                        accent=infos["couleur"], padding=[dp(8), dp(10), dp(8), dp(8)],
                        radius=dp(20), depth=dp(6))
            t.bind(on_release=lambda w, k=cle: self.definir_type(k))
            self.tuiles[cle] = t
            grille.add_widget(t)
        c.add_widget(grille)
        self.lbl_colonnes = etiquette("", 12, sombre(acc, .6), False)
        c.add_widget(self.lbl_colonnes)
        self.btn_modele = _bouton("PARTIR D'UN MODÈLE PRÉ-REMPLI", self.choisir_modele, acc,
                                  icone="book-open-variant", hauteur=52, taille=13)
        c.add_widget(self.btn_modele)
        c.add_widget(etiquette(
            "Un modèle reprend un bordereau réel : destinataire, référence, pièces, "
            "observation et signataire sont déjà remplis. Tout reste modifiable.",
            11.5, GRIS, False))
        b.add_widget(c)

        # 2. Destinataire (+ référence automatique enregistrée avec lui)
        acc = style.ACCENT_DESTINATAIRE
        c = _carte_section(2, "Destinataire", "account-tie-outline", acc)
        c.add_widget(_bouton("CHOISIR DANS LA LISTE", self.choisir_destinataire, acc,
                             icone="book-open-variant", hauteur=48, taille=12.5))
        self.t_dest_titre = Champ3D("Titre du destinataire", "", acc, multiligne=True,
                                    hauteur=dp(84), hint="Ex. Monsieur le Maire de la commune",
                                    aide="Les lignes qui suivent « A » sur le bordereau.")
        self.t_dest_attention = Champ3D("Attention (facultatif)", "", acc,
                                        hint="Ex. Chef service des Ressources Humaines",
                                        aide="Service ou personne à l'attention de qui le courrier est adressé.")
        self.t_dest_ville = Champ3D("Ville", "", acc, hint="Ex. ABOMEY",
                                    aide="Écrite en gras sous le titre (ex. ABOMEY, DJIDJA).")
        for w in (self.t_dest_titre, self.t_dest_attention, self.t_dest_ville):
            c.add_widget(w)
        self.info_ref = Raised(orientation="vertical", auto_height=True,
                               face_color=clair(style.ACCENT_REFERENCE, .92),
                               border_color=clair(style.ACCENT_REFERENCE, .5),
                               border_width=dp(1), padding=[dp(12), dp(10), dp(12), dp(10)],
                               spacing=dp(2), radius=dp(14), depth=dp(3))
        self.info_ref.add_widget(etiquette("RÉFÉRENCE AUTOMATIQUE DU COURRIER", 10.5,
                                           sombre(style.ACCENT_REFERENCE, .72)))
        self.lbl_ref = etiquette("", 14.5, sombre(style.ACCENT_REFERENCE, .95))
        self.info_ref.add_widget(self.lbl_ref)
        self.info_ref.add_widget(etiquette(
            "Enregistrée avec le destinataire · le n° d'ordre s'écrit à la main sur le papier.",
            10.5, GRIS, False))
        c.add_widget(self.info_ref)
        b.add_widget(c)

        # 3. Pièces (le cœur du bordereau)
        acc = style.ACCENT_PIECES
        c = _carte_section(
            3, "Pièces transmises", "paperclip", acc,
            intro="Chaque pièce du bordereau : son nombre et son sommaire. "
                  "Ajoutez autant de lignes que nécessaire.")
        self.zone_pieces = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(16))
        self.zone_pieces.bind(minimum_height=self.zone_pieces.setter("height"))
        c.add_widget(self.zone_pieces)
        self.btn_ajouter = _bouton("AJOUTER UNE PIÈCE", self.ajouter_ligne, acc,
                                   icone="plus", hauteur=50, taille=13.5)
        c.add_widget(self.btn_ajouter)
        b.add_widget(c)

        # 4. Observation
        acc = style.ACCENT_OBSERVATION
        c = _carte_section(4, "Observation", "message-text-outline", acc)
        self.t_obs = Champ3D("Observation", modeles.OBSERVATIONS[0], acc, multiligne=True,
                             hauteur=dp(84), hint="Ex. Transmis pour attribution",
                             aide="Phrase de la colonne « Observation » (elle s'applique à tout le tableau).")
        c.add_widget(self.t_obs)
        c.add_widget(_bouton("CHOISIR UN MODÈLE D'OBSERVATION", self.choisir_observation, acc,
                             icone="format-list-bulleted", hauteur=48, taille=12.5))
        b.add_widget(c)

        # 5. Signataire
        acc = style.ACCENT_SIGNATAIRE
        c = _carte_section(5, "Signataire", "signature", acc)
        c.add_widget(_bouton("CHOISIR UN SIGNATAIRE", self.choisir_signataire, acc,
                             icone="book-open-variant", hauteur=48, taille=12.5))
        self.t_mentions = Champ3D("Mentions au-dessus du nom", "", acc, multiligne=True,
                                  hauteur=dp(84), hint="Ex. Le Secrétaire Exécutif,",
                                  aide="Une mention par ligne (elles s'écrivent au-dessus du nom).")
        self.t_signataire = Champ3D("Nom du signataire", "", acc, hint="Ex. Blaise AKPOTROSSOU",
                                    aide="Le nom écrit en gras sous les mentions.")
        for w in (self.t_mentions, self.t_signataire):
            c.add_widget(w)
        b.add_widget(c)

        # 6. Date simplifiée, tout en bas du formulaire
        acc = style.ACCENT_DATE
        c = _carte_section(
            6, "Date du courrier", "calendar-month", acc,
            intro="Le lieu et la date sont écrits automatiquement en toutes lettres "
                  "à la fin du bordereau.")
        self.boite_date = Inset(accent=acc, size_hint_y=None, height=dp(64),
                                padding=[dp(8), dp(20), dp(8), 0])
        self.lbl_date = etiquette("", 16.5, ENCRE, True, "center")
        self.boite_date.add_widget(self.lbl_date)
        c.add_widget(self.boite_date)
        self.btn_date = _bouton("CHOISIR UNE DATE", self.ouvrir_calendrier, acc,
                                icone="calendar-month", hauteur=52, taille=13.5)
        c.add_widget(self.btn_date)
        b.add_widget(c)
        b.add_widget(Widget(size_hint_y=None, height=dp(180)))   # place pour le clavier
        if not self.pieces:
            self.ajouter_ligne("1", "")
        self.definir_type(self.type_courant)
        self._maj_reference()

    # ------------------------------------------------------------ type & modèles
    def definir_type(self, cle, maj_lieu=True):
        if cle not in TYPES_UI:
            return
        self.type_courant = cle
        for k, t in self.tuiles.items():
            t.selected = (k == cle)
        colonnes = modeles.TYPES[cle]["colonnes"]
        self.lbl_colonnes.text = "Colonnes du tableau :  " + "  ·  ".join(colonnes)
        self.barre.set_sous_titre(modeles.TYPES[cle]["libelle"])
        if maj_lieu:
            self.lieu_date = modeles.TYPES[cle]["lieu_date"]
        self._maj_date()

    def choisir_modele(self):
        def ok(i):
            m = modeles.MODELES[i]
            if self._contenu_neuf():
                self._appliquer_modele_avec_bulle(m)
            else:
                dialogues.confirmer(
                    "Appliquer ce modèle ?",
                    "Le modèle « %s » va remplacer le destinataire, les pièces, "
                    "l'observation et le signataire actuels." % m["nom"],
                    lambda: self._appliquer_modele_avec_bulle(m), "REMPLACER",
                    style.ACCENT_TYPE)

        dialogues.choisir(
            "Modèles prêts à l'emploi",
            [m["nom"] for m in modeles.MODELES],
            ok, accent=style.ACCENT_TYPE,
            details=[modeles.detail_modele(m) for m in modeles.MODELES],
            consigne="Touchez un modèle : type, destinataire, référence, pièces, "
                     "observation et signataire se remplissent. Tout reste modifiable.")

    def _appliquer_modele_avec_bulle(self, m):
        self.appliquer_modele(m["cle"])
        dialogues.Bulle.montrer("Modèle prêt : %s" % m["nom"])

    def appliquer_modele(self, cle):
        """Remplit tout le formulaire avec un modèle (l'utilisateur peut ensuite modifier)."""
        m = modeles.modele(cle)
        if not m:
            return
        self._effacer_erreurs()
        self.modele_courant = cle
        self.definir_type(m["type"])
        self.ref_prefixe = m.get("ref_prefixe") or modeles.REFERENCE_PREFIXE
        self.ref_numero = ""
        self.ref_suffixe = m.get("ref_suffixe") or modeles.REF_SUFFIXE_DEFAUT
        self.emetteur = m.get("emetteur", "")
        self.t_dest_titre.set_value(m["dest_titre"])
        self.t_dest_attention.set_value(m.get("dest_attention", ""))
        self.t_dest_ville.set_value(m["dest_ville"])
        self.t_obs.set_value(m["observation"])
        self.t_mentions.set_value("\n".join(m.get("mentions") or []))
        self.t_signataire.set_value(m["signataire"])
        self._remplacer_pieces(m["pieces"])
        self._maj_reference()
        self._maj_date()

    def _remplacer_pieces(self, pieces):
        for p in list(self.pieces):
            self.zone_pieces.remove_widget(p)
        self.pieces = []
        for p in pieces or [{"nombre": "1", "sommaire": ""}]:
            self.ajouter_ligne(p.get("nombre", "1"), p.get("sommaire", ""))

    def _contenu_neuf(self):
        """Vrai si pièces, observation et signataire n'ont pas encore été saisis."""
        if self.t_signataire.get_value().strip() or self.t_mentions.get_value().strip():
            return False
        if any(p.sommaire.get_value().strip() for p in self.pieces):
            return False
        obs = self.t_obs.get_value().strip()
        return obs in ("", modeles.OBSERVATIONS[0])

    # ------------------------------------------------------------ pièces
    def ajouter_ligne(self, nombre="1", sommaire=""):
        carte = CartePiece(nombre, sommaire, style.ACCENT_PIECES, self.supprimer_ligne)
        self.pieces.append(carte)
        self.zone_pieces.add_widget(carte)
        self._renumeroter()

    def supprimer_ligne(self, carte):
        if len(self.pieces) <= 1:
            dialogues.boite_message("Impossible", "Il faut au moins une pièce sur le bordereau.")
            return
        self.pieces.remove(carte)
        self.zone_pieces.remove_widget(carte)
        self._renumeroter()

    def _renumeroter(self):
        for i, p in enumerate(self.pieces, 1):
            p.numeroter(i)

    # ------------------------------------------------------------ choix
    def _destinataires(self):
        """Destinataires prédéfinis + carnet, avec la référence enregistrée sous chacun."""
        refs = stockage.references()
        liste, vus = [], set()
        for d in list(modeles.DESTINATAIRES) + list(stockage.carnet().get("destinataires", [])):
            cle = stockage.cle_destinataire(d.get("titre", ""), d.get("ville", ""))
            if cle in vus:
                continue
            vus.add(cle)
            d = dict(d)
            d.setdefault("ref_prefixe", modeles.REFERENCE_PREFIXE)
            d.setdefault("ref_suffixe", modeles.REF_SUFFIXE_DEFAUT)
            enreg = refs.get(cle)
            if enreg:
                if enreg.get("ref_prefixe"):
                    d["ref_prefixe"] = enreg["ref_prefixe"]
                if enreg.get("ref_suffixe"):
                    d["ref_suffixe"] = enreg["ref_suffixe"]
            liste.append(d)
        return liste

    def _signataires(self):
        return list(modeles.SIGNATAIRES) + list(stockage.carnet().get("signataires", []))

    def _maj_reference(self):
        prefixe = self.ref_prefixe or modeles.REFERENCE_PREFIXE
        suffixe = self.ref_suffixe or ""
        numero = (self.ref_numero or "").strip()
        trous = numero if numero else "______"
        self.lbl_ref.text = "%s%s%s" % (prefixe, trous, suffixe)

    def choisir_destinataire(self):
        liste = self._destinataires()
        details = []
        for d in liste:
            morceaux = [d.get("titre", "").replace("\n", " ")]
            if d.get("attention"):
                morceaux.append("Attention : " + d["attention"])
            morceaux.append(d.get("ville", ""))
            morceaux.append("Réf. " + (d.get("ref_suffixe") or ""))
            details.append(" — ".join(x for x in morceaux if x))

        def ok(i):
            d = liste[i]
            self.t_dest_titre.set_value(d.get("titre", ""))
            self.t_dest_attention.set_value(d.get("attention", ""))
            self.t_dest_ville.set_value(d.get("ville", ""))
            self.ref_prefixe = d.get("ref_prefixe") or modeles.REFERENCE_PREFIXE
            self.ref_suffixe = d.get("ref_suffixe") or modeles.REF_SUFFIXE_DEFAUT
            self.ref_numero = ""
            self.modele_courant = ""
            self._maj_reference()
            trouves = modeles.modeles_pour(d.get("titre", ""), d.get("ville", ""))
            if trouves and self._contenu_neuf():
                self.appliquer_modele(trouves[0]["cle"])
                dialogues.Bulle.montrer(
                    "Destinataire et modèle pré-rempli : %s" % trouves[0]["nom"])
            else:
                dialogues.Bulle.montrer("Destinataire choisi : %s" % d.get("nom", ""))

        dialogues.choisir(
            "Choisir un destinataire", [d["nom"] for d in liste], ok,
            accent=style.ACCENT_DESTINATAIRE, details=details,
            consigne="Touchez une ligne : titre, attention, ville et référence se remplissent ; "
                     "le modèle du destinataire s'applique s'il existe.")

    def choisir_signataire(self):
        liste = self._signataires()
        details = []
        for s in liste:
            mentions = s.get("mentions") or []
            details.append(" / ".join(mentions) if mentions else "Sans mention au-dessus du nom")

        def ok(i):
            s = liste[i]
            self.t_mentions.set_value("\n".join(s.get("mentions") or []))
            self.t_signataire.set_value(s.get("signataire", ""))
            self.emetteur = s.get("emetteur", "")
            dialogues.Bulle.montrer("Signataire choisi : %s" % s.get("nom", ""))

        dialogues.choisir("Choisir un signataire", [s["nom"] for s in liste], ok,
                          accent=style.ACCENT_SIGNATAIRE, details=details,
                          consigne="Touchez une ligne : mentions, nom et émetteur se remplissent.")

    def choisir_observation(self):
        dialogues.choisir("Modèles d'observation", modeles.OBSERVATIONS,
                          lambda i: self.t_obs.set_value(modeles.OBSERVATIONS[i]),
                          accent=style.ACCENT_OBSERVATION,
                          consigne="Touchez une phrase pour la reprendre (vous pourrez la modifier).")

    # ------------------------------------------------------------ date simplifiée
    def _maj_date(self, *_):
        if not hasattr(self, "lbl_date"):
            return
        try:
            d = datetime.date(int(self.annee), modeles.MOIS.index(self.mois) + 1, int(self.jour))
            jour = "1er" if d.day == 1 else str(d.day)
            self.lbl_date.text = "%s %s %s %s" % (self.lieu_date, jour, self.mois, d.year)
            self.lbl_date.color = ENCRE
            self.boite_date.error = False
        except Exception:
            self.lbl_date.text = "Date à choisir sur le calendrier"
            self.lbl_date.color = ERREUR
            self.boite_date.error = True

    def ouvrir_calendrier(self):
        try:
            initiale = datetime.date(int(self.annee), modeles.MOIS.index(self.mois) + 1,
                                     int(self.jour))
        except Exception:
            initiale = None
        dialogues.ouvrir_calendrier(self._date_choisie, date_initiale=initiale,
                                    accent=style.ACCENT_DATE)

    def _date_choisie(self, d):
        self.jour, self.mois, self.annee = str(d.day), modeles.MOIS[d.month - 1], str(d.year)
        self._maj_date()
        dialogues.Bulle.montrer("Date choisie : %s" % self.lbl_date.text)

    # ------------------------------------------------------------ lecture / chargement
    def _champs(self):
        return (self.t_dest_titre, self.t_dest_attention, self.t_dest_ville,
                self.t_obs, self.t_mentions, self.t_signataire)

    def lire(self):
        return {
            "type": self.type_courant,
            "ref_prefixe": self.ref_prefixe,
            "ref_numero": self.ref_numero,
            "ref_suffixe": self.ref_suffixe,
            "emetteur": self.emetteur,
            "dest_titre": self.t_dest_titre.get_value(),
            "dest_attention": self.t_dest_attention.get_value(),
            "dest_ville": self.t_dest_ville.get_value(),
            "lieu_date": self.lieu_date,
            "jour": self.jour,
            "mois": self.mois,
            "annee": self.annee,
            "pieces": [{"nombre": p.nombre.get_value(), "sommaire": p.sommaire.get_value()}
                       for p in self.pieces],
            "observation": self.t_obs.get_value(),
            "mentions": [m.strip() for m in self.t_mentions.get_value().split("\n") if m.strip()],
            "signataire": self.t_signataire.get_value(),
            "modele": self.modele_courant,
        }

    def charger(self, f=None, type_force=None):
        f = dict(f) if f else modeles.nouveau_formulaire()
        if type_force and type_force in modeles.TYPES and f.get("type") != type_force:
            f["type"] = type_force
            f["lieu_date"] = modeles.TYPES[type_force]["lieu_date"]
        self._effacer_erreurs()
        self.modele_courant = f.get("modele", "") or ""
        self.ref_prefixe = f.get("ref_prefixe") or modeles.REFERENCE_PREFIXE
        self.ref_numero = f.get("ref_numero", "") or ""
        self.ref_suffixe = f.get("ref_suffixe", modeles.REF_SUFFIXE_DEFAUT) or ""
        self.emetteur = f.get("emetteur", "") or ""
        self.t_dest_titre.set_value(f.get("dest_titre", ""))
        self.t_dest_attention.set_value(f.get("dest_attention", ""))
        self.t_dest_ville.set_value(f.get("dest_ville", ""))
        type_f = f.get("type", modeles.TYPE_PAR_DEFAUT)
        if type_f not in modeles.TYPES:
            type_f = modeles.TYPE_PAR_DEFAUT
        self.t_obs.set_value(f.get("observation", modeles.OBSERVATIONS[0]))
        mentions = f.get("mentions") or []
        self.t_mentions.set_value("\n".join(mentions) if isinstance(mentions, list) else str(mentions))
        self.t_signataire.set_value(f.get("signataire", ""))
        self.jour = str(f.get("jour", "") or "")
        mois = f.get("mois")
        self.mois = mois if mois in modeles.MOIS else modeles.MOIS[datetime.date.today().month - 1]
        self.annee = str(f.get("annee", "") or "")
        self.lieu_date = f.get("lieu_date") or modeles.TYPES[type_f]["lieu_date"]
        self._remplacer_pieces(f.get("pieces") or [{"nombre": "1", "sommaire": ""}])
        self.definir_type(type_f, maj_lieu=False)
        self._maj_reference()
        self._maj_date()
        self.scroll.scroll_y = 1

    # ------------------------------------------------------------ erreurs
    def _effacer_erreurs(self):
        for w in self._champs():
            w.set_error(False)
        if hasattr(self, "boite_date"):
            self.boite_date.error = False
        for p in self.pieces:
            p.nombre.set_error(False)
            p.sommaire.set_error(False)

    def _widget_pour(self, cle):
        simples = {
            "dest_titre": self.t_dest_titre, "dest_ville": self.t_dest_ville,
            "signataire": self.t_signataire, "date": self.boite_date,
            "lieu_date": self.boite_date,
        }
        if cle in simples:
            return simples[cle]
        if cle == "pieces":
            return self.zone_pieces
        if cle == "type":
            return next(iter(self.tuiles.values()))
        if cle.startswith("piece."):
            morceaux = cle.split(".")
            try:
                piece = self.pieces[int(morceaux[1])]
            except (ValueError, IndexError):
                return None
            return piece.sommaire if morceaux[2] == "sommaire" else piece.nombre
        return None

    def _signaler(self, erreurs):
        cible = None
        for cle, _msg in erreurs:
            if cle in ("date", "lieu_date"):
                self.boite_date.error = True
                cible = cible or self.boite_date
                continue
            w = self._widget_pour(cle)
            if w is None:
                continue
            if cle == "pieces":
                cible = cible or self.btn_ajouter
            elif cle.startswith("piece."):
                w.set_error(True)
                cible = cible or self.pieces[int(cle.split(".")[1])]
            elif cle == "type":
                cible = cible or w
            else:
                w.set_error(True)
                cible = cible or w
        if cible is not None:
            Clock.schedule_once(
                lambda _dt: self.scroll.scroll_to(cible, padding=dp(160), animate=True), .2)
        dialogues.boite_message("À corriger", "\n".join("•  " + msg for _, msg in erreurs),
                                "OK", ERREUR)

    # ------------------------------------------------------------ génération
    def generer(self):
        self._effacer_erreurs()
        for w in self._champs():
            w.input.focus = False
        for p in self.pieces:
            p.nombre.input.focus = False
            p.sommaire.input.focus = False
        f = self.lire()
        erreurs = moteur.valider_details(f)
        if erreurs:
            self._signaler(erreurs)
            return
        try:
            chemin = moteur.generer(f)
        except moteur.ErreurModele as e:
            dialogues.boite_message("Modèle introuvable", str(e))
            return
        except Exception as e:
            dialogues.boite_message("Génération impossible",
                                    "Le document Word n'a pas pu être créé.\n\n%s" % e)
            return
        emplacement, uri = partage.enregistrer_public(chemin)
        stockage.sauver_bordereau(f, chemin, uri)
        self._memoriser_carnet(f)
        self.app.afficher_resultat(chemin, emplacement, uri, formulaire=f)

    def _memoriser_carnet(self, f):
        try:
            titre, attention, ville = f["dest_titre"], f.get("dest_attention", ""), f["dest_ville"]
            prefixe = f.get("ref_prefixe") or modeles.REFERENCE_PREFIXE
            suffixe = f.get("ref_suffixe") or modeles.REF_SUFFIXE_DEFAUT
            connus = {(d["titre"].strip().lower(), d["ville"].strip().lower())
                      for d in modeles.DESTINATAIRES}
            if (titre.strip().lower(), ville.strip().lower()) not in connus:
                stockage.ajouter_destinataire(titre, attention, ville, prefixe, suffixe)
            noms = {s["signataire"].strip().lower() for s in modeles.SIGNATAIRES}
            if f["signataire"].strip().lower() not in noms:
                stockage.ajouter_signataire(f["signataire"], f["mentions"], f.get("emetteur", ""))
        except Exception as e:
            journal("carnet : %s" % e)


# ======================================================================
#  RÉSULTAT
# ======================================================================
class EcranResultat(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="resultat", **kw)
        self.app = app
        self.uri = ""
        self._formulaire = None
        racine = BoxLayout(orientation="vertical")
        _fond(racine, FOND)
        racine.add_widget(BarreTitre("Bordereau généré", "Votre document Word est prêt",
                                     VERT_FONCE, retour=self.app.accueil))
        self.scroll, self.boite = _liste_defilante()
        boite = self.boite
        boite.padding = [dp(14), dp(24), dp(14), dp(28)]
        boite.spacing = dp(18)

        succes = Raised(orientation="vertical", auto_height=True, face_color=clair(style.SUCCESS, .93),
                        border_color=clair(style.SUCCESS, .5), border_width=dp(1.2),
                        padding=[dp(16), dp(18), dp(16), dp(16)], spacing=dp(10),
                        radius=dp(22), depth=dp(6))
        succes.add_widget(Icone(nom="check-circle", taille=56, couleur=VERT_FONCE,
                                size_hint_y=None, height=dp(60)))
        succes.add_widget(etiquette("VOTRE BORDEREAU EST PRÊT", 16, sombre(VERT_FONCE, .85),
                                    halign="center"))
        self.lbl_nom = etiquette("", 14.5, ENCRE, halign="center")
        succes.add_widget(self.lbl_nom)
        self.lbl_lieu = etiquette("", 12.5, GRIS, False, "center")
        succes.add_widget(self.lbl_lieu)
        self.lbl_type = etiquette("", 12, sombre(VERT_FONCE, .7), False, "center")
        succes.add_widget(self.lbl_type)
        boite.add_widget(succes)

        for texte, action, coul, ico in (
                ("PARTAGER", self.partager, style.ACCENT_PARTAGE, "share-variant"),
                ("OUVRIR LE DOCUMENT", self.ouvrir, style.ACCENT_PIECES, "file-word-outline"),
                ("MODIFIER CE BORDEREAU", self.modifier, style.ACCENT_OBSERVATION, "pencil"),
                ("NOUVEAU BORDEREAU", lambda: self.app.nouveau(None), VERT_FONCE,
                 "file-document-plus-outline"),
                ("MES BORDEREAUX", self.app.ouvrir_historique, hexc("#64748B"), "folder-open")):
            boite.add_widget(_bouton(texte, action, coul, icone=ico, hauteur=54, taille=14))
        boite.add_widget(etiquette("Le fichier reste enregistré même si vous fermez l'application.",
                                   12, GRIS, False, "center"))
        racine.add_widget(self.scroll)
        self.add_widget(racine)

    def afficher(self, chemin, emplacement, uri, formulaire=None):
        self.uri = uri
        self._formulaire = formulaire
        self.lbl_nom.text = os.path.basename(chemin)
        if config.IS_ANDROID:
            lieu = emplacement if emplacement.startswith("Téléchargements") else emplacement
        else:
            lieu = "Documents/%s/" % config.NOM_DOSSIER_PUBLIC
        self.lbl_lieu.text = "Enregistré dans : " + lieu
        type_f = (formulaire or {}).get("type", "")
        self.lbl_type.text = "Type : " + modeles.TYPES.get(type_f, {}).get("libelle", "Bordereau")
        self.scroll.scroll_y = 1

    def partager(self):
        try:
            partage.partager(self.uri)
            if not config.IS_ANDROID:
                dialogues.Bulle.montrer("Dossier du document ouvert.")
        except partage.ErreurPartage as e:
            dialogues.boite_message("Partage impossible", str(e))

    def ouvrir(self):
        try:
            partage.ouvrir(self.uri)
        except partage.ErreurPartage as e:
            dialogues.boite_message("Ouverture impossible", str(e))

    def modifier(self):
        if self._formulaire:
            self.app.modifier(dict(self._formulaire))
        else:
            self.app.revenir_saisie()


# ======================================================================
#  HISTORIQUE
# ======================================================================
class EcranHistorique(Screen):
    def __init__(self, app, **kw):
        super().__init__(name="historique", **kw)
        self.app = app
        self._tous = []
        racine = BoxLayout(orientation="vertical")
        _fond(racine, FOND)
        self.barre = BarreTitre("Mes bordereaux", "Enregistrés sur cet appareil", VERT_FONCE,
                                retour=self.app.accueil)
        racine.add_widget(self.barre)

        haut = BoxLayout(orientation="vertical", size_hint_y=None,
                         padding=[dp(14), dp(14), dp(14), dp(6)], spacing=dp(6))
        self.inset_recherche = Inset(accent=VERT_FONCE, size_hint_y=None, height=dp(50))
        self.champ_recherche = ImeSafeTextInput(
            multiline=False, hint_text="Rechercher (destinataire, pièce, type)…",
            font_size=sp(15), background_normal="", background_active="",
            background_color=(0, 0, 0, 0), foreground_color=ENCRE,
            hint_text_color=GRIS_CLAIR, cursor_color=VERT_FONCE,
            padding=(dp(12), dp(12), dp(12), dp(6)), unfocus_on_touch=False,
            input_type="null", keyboard_suggestions=False)
        self.champ_recherche.bind(focus=lambda i, v: setattr(self.inset_recherche, "focused", v))
        self.champ_recherche.bind(text=lambda i, v: self._rafraichir())
        self.inset_recherche.add_widget(self.champ_recherche)
        haut.add_widget(self.inset_recherche)
        self.info = etiquette("", 12, GRIS, False)
        haut.add_widget(self.info)
        racine.add_widget(haut)

        self.scroll, self.boite = _liste_defilante()
        self.boite.padding = [dp(14), dp(10), dp(14), dp(28)]
        self.boite.spacing = dp(18)
        racine.add_widget(self.scroll)
        self.add_widget(racine)

    def on_pre_enter(self, *args):
        self._tous = stockage.lister_bordereaux()
        if self.champ_recherche.text:
            self.champ_recherche.text = ""   # déclenche _rafraichir
        self._rafraichir()
        self.scroll.scroll_y = 1

    def _rafraichir(self, *_):
        q = _normaliser(self.champ_recherche.text)
        self.boite.clear_widgets()
        affiches = []
        for data in self._tous:
            f = data.get("formulaire") or {}
            morceaux = [f.get("dest_titre", ""), f.get("dest_ville", ""), f.get("observation", ""),
                        modeles.TYPES.get(f.get("type"), {}).get("libelle", "")]
            morceaux += [p.get("sommaire", "") for p in f.get("pieces", [])]
            if not q or q in _normaliser(" ".join(morceaux)):
                affiches.append(data)
        total = len(self._tous)
        self.barre.set_sous_titre("%d bordereau(x) enregistré(s)" % total if total
                                  else "Enregistrés sur cet appareil")
        if not total:
            self.info.text = "Aucun bordereau enregistré"
        elif q:
            self.info.text = "%d bordereau(x) affiché(s) sur %d" % (len(affiches), total)
        else:
            self.info.text = "%d bordereau(x) enregistré(s)" % total

        if not affiches:
            vide = Raised(orientation="vertical", auto_height=True, face_color=[1, 1, 1, 1],
                          border_color=clair(VERT_FONCE, .45), border_width=dp(1.2),
                          padding=[dp(18), dp(20), dp(18), dp(18)], spacing=dp(10),
                          radius=dp(20), depth=dp(5))
            vide.add_widget(Icone(nom="folder-open", taille=44, couleur=clair(VERT_FONCE, .3),
                                  size_hint_y=None, height=dp(48)))
            vide.add_widget(etiquette("Aucun résultat" if q else "Aucun bordereau pour le moment",
                                      15, ENCRE, halign="center"))
            vide.add_widget(etiquette(
                "Essayez avec un autre mot." if q else
                "Touchez « NOUVEAU BORDEREAU » pour créer le premier.",
                12.5, GRIS, False, "center"))
            if not q:
                vide.add_widget(_bouton("NOUVEAU BORDEREAU", lambda: self.app.nouveau(None),
                                        VERT_FONCE, icone="file-document-plus-outline",
                                        hauteur=50, taille=13.5))
            self.boite.add_widget(vide)
            return
        for data in affiches:
            self.boite.add_widget(self._carte(data))

    def _carte(self, data):
        f = data.get("formulaire") or {}
        infos = TYPES_UI.get(f.get("type"), {"couleur": VERT_FONCE, "titre": "Bordereau"})
        coul = infos["couleur"]
        carte = Raised(orientation="vertical", auto_height=True, face_color=[1, 1, 1, 1],
                       edge_color=BORDURE, border_color=clair(coul, .5), border_width=dp(1.2),
                       padding=[dp(12), dp(10), dp(12), dp(10)], spacing=dp(6),
                       radius=dp(16), depth=dp(5))
        tete = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(6))
        tete.add_widget(etiquette(infos["titre"].upper(), 11.5, sombre(coul, .85)))
        tete.add_widget(Widget())
        tete.add_widget(etiquette(_date_longue(f), 11.5, GRIS, False, "right"))
        carte.add_widget(tete)
        dest = " — ".join(x for x in (f.get("dest_titre", "").replace("\n", " "),
                                      f.get("dest_ville", "")) if x) or "Destinataire non précisé"
        carte.add_widget(etiquette(dest, 15, ENCRE))
        pieces = " ; ".join((p.get("sommaire", "") or "").replace("\n", " ")[:46]
                            for p in f.get("pieces", [])[:2] if p.get("sommaire"))
        if pieces:
            carte.add_widget(etiquette(pieces, 12, sombre(coul, .75), False))
        carte.add_widget(etiquette("Enregistré le %s" % data.get("cree_le", ""), 11,
                                   GRIS_CLAIR, False))
        boutons = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8), padding=[0, dp(4), 0, 0])
        mod = Btn3D(text="MODIFIER", font_size_sp=11.5, face_color=style.ACCENT_OBSERVATION,
                    radius=dp(12), depth=dp(3), padding=[dp(4), dp(6)])
        mod.bind(on_release=lambda *_: self.app.modifier(dict(f)))
        part = Btn3D(text="PARTAGER", font_size_sp=11.5, face_color=style.ACCENT_PARTAGE,
                     radius=dp(12), depth=dp(3), padding=[dp(4), dp(6)])
        part.bind(on_release=lambda *_, d=data: self._partager(d))
        sup = Btn3D(text="SUPPRIMER", font_size_sp=11.5, face_color=ERREUR,
                    radius=dp(12), depth=dp(3), padding=[dp(4), dp(6)])
        sup.bind(on_release=lambda *_, d=data: self._supprimer(d))
        for b in (mod, part, sup):
            boutons.add_widget(b)
        carte.add_widget(boutons)
        return carte

    def _partager(self, data):
        try:
            partage.partager(data.get("uri_public", ""))
            if not config.IS_ANDROID:
                dialogues.Bulle.montrer("Dossier du document ouvert.")
        except partage.ErreurPartage as e:
            dialogues.boite_message("Partage impossible", str(e))

    def _supprimer(self, data):
        dest = ((data.get("formulaire") or {}).get("dest_titre", "") or "").replace("\n", " ")
        dest = dest[:60] or "ce bordereau"
        dialogues.confirmer(
            "Supprimer le bordereau",
            "Supprimer « %s » de la liste ?\nLe fichier Word déjà généré n'est pas effacé." % dest,
            lambda: self._supprimer_confirme(data.get("_fichier_json", "")), "SUPPRIMER", ERREUR)

    def _supprimer_confirme(self, nom):
        if nom:
            stockage.supprimer_bordereau(nom)
        dialogues.Bulle.montrer("Bordereau supprimé de la liste.")
        self.on_pre_enter()


# ======================================================================
#  ACCUEIL ANIMÉ (logo de la mairie + message de bienvenue)
# ======================================================================
class Accueil(ModalView):
    """Page de bienvenue affichée avant l'interface (touchez pour passer)."""

    echelle = NumericProperty(.55)
    apparition = NumericProperty(0)
    flot = NumericProperty(0)
    onde = NumericProperty(0)
    t1 = NumericProperty(0)
    t2 = NumericProperty(0)
    t3 = NumericProperty(0)
    clignote = NumericProperty(.35)

    # (texte, taille sp, couleur, gras, hauteur relative, propriété, relief, couleur de tranche)
    TEXTES = (
        ("BIENVENUE", 42, "#FCD116", True, .485, "t1", 7, "#8A5A00"),
        ("à la Mairie de Djidja", 24, "#FFFFFF", True, .420, "t2", 4, "#0A2F1D"),
        ("Commune de Djidja  ·  Département du Zou", 13, "#CFE8DA", True, .335, "t3", 2, "#06251A"),
        ("Générateur de bordereaux officiels", 13, "#FFFFFF", False, .275, "t3", 1, "#06251A"),
        ("Touchez l'écran pour continuer", 12, "#FFFFFF", False, .075, "clignote", 1, "#06251A"),
    )

    def __init__(self, logo, on_fin=None, **kw):
        super().__init__(size_hint=(1, 1), background="", background_color=[0, 0, 0, 0],
                         overlay_color=[0, 0, 0, 0], auto_dismiss=False, **kw)
        self._on_fin = on_fin
        self._ferme = False
        self._tex = CoreImage(logo).texture
        sc = self._scene = FloatLayout()

        degrade = Texture.create(size=(1, 2), colorfmt="rgb")
        degrade.blit_buffer(bytes((5, 38, 24, 20, 104, 66)), colorfmt="rgb", bufferfmt="ubyte")
        degrade.mag_filter = degrade.min_filter = "linear"
        degrade.wrap = "clamp_to_edge"
        with sc.canvas.before:
            Color(1, 1, 1, 1)
            self._fond = Rectangle(texture=degrade)
            Color(1, 1, 1, .045)
            self._cercle1 = Ellipse()
            self._cercle2 = Ellipse()
            Color(*style.VERT_DRAPEAU)
            self._h1 = Rectangle()
            self._b1 = Rectangle()
            Color(*style.OR)
            self._h2 = Rectangle()
            self._b2 = Rectangle()
            Color(*style.ROUGE_DRAPEAU)
            self._h3 = Rectangle()
            self._b3 = Rectangle()
            self._c_onde1 = Color(.99, .82, .09, 0)
            self._onde1 = Line(circle=(0, 0, 1), width=dp(2))
            self._c_onde2 = Color(.99, .82, .09, 0)
            self._onde2 = Line(circle=(0, 0, 1), width=dp(2))
            self._c_ombre = Color(0, 0, 0, 0)
            self._ombre = Ellipse()
            self._c_logo = Color(1, 1, 1, 0)
            self._logo = Rectangle(texture=self._tex)
            self._c_trait = Color(.99, .82, .09, 0)
            self._trait = Rectangle()

        # Relief 3D : des copies décalées (la tranche) sous le texte de face
        self._labels = []
        for txt, taille, coul, gras, y, prop, relief, tranche in self.TEXTES:
            couches = []
            for i in range(relief, -1, -1):
                lbl = Label(text=txt, bold=gras, font_size=sp(taille),
                            color=hexc(tranche if i else coul), halign="center", valign="middle",
                            size_hint=(None, None), height=dp(taille * 2.2), opacity=0)
                lbl.bind(width=lambda w_, w: setattr(w_, "text_size", (w - dp(24), None)))
                couches.append((i, lbl))
                sc.add_widget(lbl)
            self._labels.append((couches, y, prop))

        self.add_widget(sc)
        self.bind(echelle=self._maj, apparition=self._maj, flot=self._maj, onde=self._maj,
                  t1=self._maj, t2=self._maj, t3=self._maj, clignote=self._maj)
        sc.bind(pos=self._maj, size=self._maj)
        self._maj()

    def _maj(self, *_):
        sc = self._scene
        W, H = sc.size
        x0, y0 = sc.pos
        if W <= 2 or H <= 2:
            return
        self._fond.pos, self._fond.size = (x0, y0), (W, H)
        d1, d2 = W * 1.1, W * .8
        self._cercle1.pos, self._cercle1.size = (x0 - W * .45, y0 + H * .58), (d1, d1)
        self._cercle2.pos, self._cercle2.size = (x0 + W * .35, y0 - W * .25), (d2, d2)
        bande = dp(7)
        for rect, i, haut in ((self._h1, 0, True), (self._h2, 1, True), (self._h3, 2, True),
                              (self._b1, 0, False), (self._b2, 1, False), (self._b3, 2, False)):
            rect.pos = (x0 + i * W / 3, y0 + H - bande if haut else y0)
            rect.size = (W / 3 + 1, bande)

        hl = min(H * .20, dp(160))
        wl = hl * self._tex.width / self._tex.height
        e, a = self.echelle, min(1, self.apparition)
        cx, cy = x0 + W / 2, y0 + H * .68 + self.flot
        w, h = wl * e, hl * e
        self._logo.pos, self._logo.size = (cx - w / 2, cy - h / 2), (w, h)
        self._c_logo.a = a
        k = 1 - .18 * self.flot / dp(10)
        self._ombre.size = (wl * .72 * k * e, dp(16) * k)
        self._ombre.pos = (cx - self._ombre.size[0] / 2, y0 + H * .68 - hl / 2 * e - dp(30))
        self._c_ombre.a = .38 * a * k
        o2 = (self.onde + .5) % 1
        for cercle, coul, o in ((self._onde1, self._c_onde1, self.onde),
                                (self._onde2, self._c_onde2, o2)):
            r = hl * .56 * (1 + .45 * o)
            cercle.circle = (cx, y0 + H * .68, r)
            coul.a = .5 * (1 - o) * a
        lt = W * .30 * max(0, min(1, self.t2))
        self._trait.pos, self._trait.size = (x0 + W / 2 - lt / 2, y0 + H * .385), (lt, dp(2.5))
        self._c_trait.a = max(0, min(1, self.t2))

        for couches, base, prop in self._labels:
            t = getattr(self, prop)
            mobile = prop != "clignote"
            glisse = (1 - t) * H * .05 if mobile else 0   # t dépasse 1 avec out_back : rebond
            balance = self.flot * .35 if prop in ("t1", "t2") else 0
            for i, lbl in couches:
                lbl.width = W
                lbl.opacity = max(0, min(1, t))
                lbl.center = (x0 + W / 2 + dp(i * .6), y0 + H * base - glisse + balance - dp(i))

    def demarrer(self):
        flot = Animation(flot=dp(10), d=1.5, t="in_out_sine") + Animation(flot=0, d=1.5, t="in_out_sine")
        flot.repeat = True
        onde = Animation(onde=1, d=2.4, t="out_quad")
        onde.repeat = True
        clig = Animation(clignote=1, d=.9) + Animation(clignote=.35, d=.9)
        clig.repeat = True
        Animation(echelle=1, d=1.0, t="out_back").start(self)
        Animation(apparition=1, d=.6, t="out_cubic").start(self)
        Clock.schedule_once(lambda dt: Animation(t1=1, d=.8, t="out_back").start(self), .55)
        Clock.schedule_once(lambda dt: Animation(t2=1, d=.8, t="out_back").start(self), .85)
        Clock.schedule_once(lambda dt: Animation(t3=1, d=.8, t="out_cubic").start(self), 1.15)
        Clock.schedule_once(lambda dt: (flot.start(self), onde.start(self), clig.start(self)), .9)
        Clock.schedule_once(self._fermer, 4.5)

    def _fermer(self, *_):
        if self._ferme:
            return
        self._ferme = True
        Clock.unschedule(self._fermer)
        Animation.cancel_all(self)
        sortie = Animation(opacity=0, d=.5, t="in_quad")
        sortie.bind(on_complete=self._fin)
        sortie.start(self)

    def _fin(self, *_):
        self.dismiss(force=True)
        if self._on_fin:
            try:
                self._on_fin()
            except Exception:
                import traceback
                traceback.print_exc()

    def on_touch_down(self, touch):
        self._fermer()
        return True


def ouvrir_accueil(logo, on_fin=None):
    ecran = Accueil(logo, on_fin=on_fin)
    ecran.open()
    ecran.demarrer()
    return ecran
