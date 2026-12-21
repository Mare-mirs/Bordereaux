# -*- coding: utf-8 -*-
"""Écrans de l'application (tout en Python : pas de désaccord kv/Python possible)."""
import datetime

from kivy.animation import Animation
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.screen import MDScreen

import config
import modeles
import moteur
import partage
import stockage
from outils import (CREME, GRIS, JAUNE, ORANGE, ROUGE, TURQUOISE, VERT, VIOLET, bouton,
                    boite_message, carte, champ, choisir, couleur, etiquette, journal)


def _barre(titre, retour):
    """Barre de titre simple (couleurs fiables, sans MDTopAppBar)."""
    from kivymd.uix.button import MDIconButton
    from kivymd.uix.label import MDLabel
    barre = MDBoxLayout(size_hint_y=None, height=dp(56), md_bg_color=couleur(VERT),
                        padding=(dp(4), 0, dp(12), 0), spacing=dp(4))
    retour_btn = MDIconButton(icon="arrow-left", theme_text_color="Custom",
                              text_color=(1, 1, 1, 1), pos_hint={"center_y": 0.5})
    retour_btn.bind(on_release=lambda *_: retour())
    titre_lbl = MDLabel(text=titre, bold=True, font_size=sp(19), theme_text_color="Custom",
                        text_color=(1, 1, 1, 1), valign="middle")
    barre.add_widget(retour_btn)
    barre.add_widget(titre_lbl)
    return barre


def _liste_defilante():
    sv = ScrollView(do_scroll_x=False)
    boite = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(12), spacing=dp(16))
    boite.bind(minimum_height=boite.setter("height"))
    sv.add_widget(boite)
    return sv, boite


def _ligne(*widgets, hauteur=None, espace=8):
    l = BoxLayout(size_hint_y=None, spacing=dp(espace))
    if hauteur:
        l.height = hauteur
    else:
        l.bind(minimum_height=l.setter("height"))
    for w in widgets:
        l.add_widget(w)
    return l


# ======================================================================
#  ACCUEIL
# ======================================================================
class EcranAccueil(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="accueil", **kw)
        self.app = app
        fond = MDBoxLayout(orientation="vertical", md_bg_color=couleur(CREME))
        # bandeau tricolore
        bande = MDBoxLayout(size_hint_y=None, height=dp(10))
        for c in (VERT, JAUNE, ROUGE):
            bande.add_widget(MDBoxLayout(md_bg_color=couleur(c)))
        fond.add_widget(bande)

        centre = BoxLayout(orientation="vertical", padding=dp(24), spacing=dp(14))
        centre.add_widget(BoxLayout(size_hint_y=0.05))

        self.logo_carte = MDCard(size_hint=(None, None), size=(dp(120), dp(120)),
                                 pos_hint={"center_x": 0.5}, radius=[dp(30)], elevation=10,
                                 md_bg_color=(0, 0, 0, 1), padding=dp(4))
        self.logo_carte.add_widget(Image(source=config.ressource("logo_mairie.png"),
                                         allow_stretch=True, keep_ratio=True))
        zone_logo = BoxLayout(size_hint_y=None, height=dp(200))
        zone_logo.add_widget(BoxLayout())
        zone_logo.add_widget(self.logo_carte)
        zone_logo.add_widget(BoxLayout())
        centre.add_widget(zone_logo)

        self.titre = etiquette("Bienvenue à la Mairie de Djidja", taille=24, gras=True,
                               couleur_hex=VERT, centre=True)
        self.sous = etiquette("Générateur de bordereaux officiels", taille=17,
                              couleur_hex=ORANGE, centre=True)
        centre.add_widget(self.titre)
        centre.add_widget(self.sous)
        centre.add_widget(BoxLayout(size_hint_y=0.05))

        centre.add_widget(bouton("CHOISIR UN DESTINATAIRE", self.app.nouveau, VERT))
        centre.add_widget(bouton("MES BORDEREAUX", self.app.ouvrir_historique, ORANGE))
        centre.add_widget(BoxLayout())
        for b in centre.children:
            if hasattr(b, "text"):
                b.size_hint_x = 1
                b.font_size = sp(17)
        fond.add_widget(centre)
        pied = MDBoxLayout(size_hint_y=None, height=dp(10))
        for c in (ROUGE, JAUNE, VERT):
            pied.add_widget(MDBoxLayout(md_bg_color=couleur(c)))
        fond.add_widget(pied)
        self.add_widget(fond)

    def on_enter(self, *args):
        for w in (self.titre, self.sous):
            w.opacity = 0
        self.logo_carte.opacity = 0
        self.logo_carte.size = (dp(120), dp(120))
        a = Animation(opacity=1, size=(dp(180), dp(180)), d=0.9, t="out_back")
        a.start(self.logo_carte)
        Animation(opacity=1, d=0.8).start(self.titre)
        (Animation(d=0.4) + Animation(opacity=1, d=0.8)).start(self.sous)
        pulse = Animation(size=(dp(188), dp(188)), d=1.2, t="in_out_sine") + \
            Animation(size=(dp(176), dp(176)), d=1.2, t="in_out_sine")
        pulse.repeat = True
        self._pulse = (Animation(d=1.0) + pulse)
        self._pulse.start(self.logo_carte)

    def on_leave(self, *args):
        Animation.cancel_all(self.logo_carte)


# ======================================================================
#  SAISIE
# ======================================================================
class EcranDestinataires(MDScreen):
    """Sélection rapide d'un destinataire avant d'ouvrir son formulaire dédié."""

    def __init__(self, app, **kw):
        super().__init__(name="destinataires", **kw)
        self.app = app
        fond = MDBoxLayout(orientation="vertical", md_bg_color=couleur(CREME))
        fond.add_widget(_barre("Choisir un destinataire", self.app.accueil))
        sv, self.boite = _liste_defilante()
        fond.add_widget(sv)
        self.add_widget(fond)
        self.animations = []
        self._charger_liste()

    def _charger_liste(self):
        for _animation, widget in self.animations:
            Animation.cancel_all(widget)
        self.boite.clear_widgets()
        self.animations = []
        self.boite.add_widget(etiquette("Appuyez sur un destinataire pour ouvrir son formulaire.",
                                        taille=15, couleur_hex=GRIS, centre=True))
        couleurs = [VERT, ORANGE, VIOLET, TURQUOISE, ROUGE, "1565C0", "AD1457"]
        for i, destinataire in enumerate(modeles.DESTINATAIRES):
            c = couleurs[i % len(couleurs)]
            btn = bouton(destinataire["nom"],
                         lambda d=destinataire: self.app.nouveau_destinataire(d), c)
            btn.size_hint_y = None
            btn.height = dp(62)
            btn.font_size = sp(16)
            self.boite.add_widget(btn)
            animation = Animation(elevation=9, duration=0.8) + Animation(elevation=3, duration=0.8)
            animation.repeat = True
            self.animations.append((animation, btn))

        carnet = stockage.carnet().get("destinataires", [])
        if carnet:
            self.boite.add_widget(etiquette("Autres destinataires enregistrés",
                                            taille=16, gras=True, couleur_hex=ORANGE))
            for i, destinataire in enumerate(carnet):
                c = couleurs[(i + len(modeles.DESTINATAIRES)) % len(couleurs)]
                btn = bouton(destinataire["nom"],
                             lambda d=destinataire: self.app.nouveau_destinataire(d), c)
                btn.size_hint_y = None
                btn.height = dp(62)
                btn.font_size = sp(16)
                self.boite.add_widget(btn)
                animation = Animation(elevation=9, duration=0.8) + Animation(elevation=3, duration=0.8)
                animation.repeat = True
                self.animations.append((animation, btn))

    def on_pre_enter(self, *args):
        self._charger_liste()

    def on_enter(self, *args):
        for animation, widget in self.animations:
            animation.start(widget)

    def on_leave(self, *args):
        for _animation, widget in self.animations:
            Animation.cancel_all(widget)


class LignePiece(BoxLayout):
    def __init__(self, nombre, sommaire, supprimer, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, spacing=dp(14), **kw)
        self.bind(minimum_height=self.setter("height"))
        self.titre = etiquette("", taille=14, gras=True, couleur_hex=TURQUOISE)
        self.nombre = champ("Nombre", nombre, filtre="int")
        self.nombre.size_hint_x = None
        self.nombre.width = dp(120)
        self.sommaire = champ("Sommaire (ex. Mandat n° 12, 13)", sommaire, multiligne=True)
        sup = bouton("Supprimer", lambda: supprimer(self), ROUGE)
        sup.size_hint_x = None
        self.add_widget(self.titre)
        self.add_widget(_ligne(self.nombre, BoxLayout(), sup))
        self.add_widget(self.sommaire)

    def numeroter(self, n):
        self.titre.text = "Pièce n° %d" % n


class EcranSaisie(MDScreen):
    def __init__(self, app, profil=None, **kw):
        nom_ecran = kw.pop("name", "saisie")
        super().__init__(name=nom_ecran, **kw)
        self.app = app
        self.profil = profil
        self.type_courant = modeles.TYPE_PAR_DEFAUT
        self.mois = modeles.MOIS[datetime.date.today().month - 1]
        self.lignes = []
        corps = MDBoxLayout(orientation="vertical", md_bg_color=couleur(CREME))
        retour = self.app.ouvrir_destinataires if profil else self.app.accueil
        titre = "Bordereau — %s" % profil["nom"] if profil else "Nouveau bordereau"
        corps.add_widget(_barre(titre, retour))
        sv, self.boite = _liste_defilante()
        corps.add_widget(sv)
        self.add_widget(corps)
        self._construire()

    # ------------------------------------------------------------ construction
    def _construire(self):
        b = self.boite

        # 1. type
        c, _ = carte("1. Type de bordereau", VERT)
        self.btn_types = {}
        for cle, t in modeles.TYPES.items():
            btn = bouton(t["libelle"], lambda k=cle: self.definir_type(k), GRIS)
            btn.size_hint_x = 1
            self.btn_types[cle] = btn
            c.add_widget(btn)
        b.add_widget(c)

        # 2. référence
        c, _ = carte("2. Référence et émetteur", ORANGE)
        self.t_prefixe = champ("Début de la référence", modeles.REFERENCE_PREFIXE)
        self.t_numero = champ("Numéro d'ordre (laisser vide pour l'écrire à la main)")
        self.t_suffixe = champ("Fin de la référence", modeles.REFERENCES_SUFFIXES[0])
        btn_suf = bouton("Modèles", self.choisir_suffixe, ORANGE, largeur=dp(110))
        self.t_emetteur = champ("Émetteur au-dessus de « A » (facultatif)", multiligne=True)
        c.add_widget(self.t_prefixe)
        c.add_widget(self.t_numero)
        c.add_widget(_ligne(self.t_suffixe, btn_suf))
        c.add_widget(self.t_emetteur)
        b.add_widget(c)

        # 3. destinataire
        c, _ = carte("3. Destinataire", ROUGE)
        c.add_widget(bouton("Choisir dans la liste", self.choisir_destinataire, ROUGE))
        self.t_dest_titre = champ("Titre (ex. Monsieur le Maire de la commune)", multiligne=True)
        self.t_dest_attention = champ("Attention (facultatif)")
        self.t_dest_ville = champ("Ville (ex. ABOMEY)")
        c.add_widget(self.t_dest_titre)
        c.add_widget(self.t_dest_attention)
        c.add_widget(self.t_dest_ville)
        b.add_widget(c)

        # 4. date
        c, _ = carte("4. Lieu et date", VIOLET)
        self.t_lieu = champ("Lieu (ex. Djidja, le)",
                            modeles.TYPES[self.type_courant]["lieu_date"])
        self.t_jour = champ("Jour", str(datetime.date.today().day), filtre="int")
        self.t_jour.size_hint_x = None
        self.t_jour.width = dp(90)
        self.btn_mois = bouton(self.mois, self.choisir_mois, VIOLET)
        self.btn_mois.size_hint_x = 1
        self.t_annee = champ("Année", str(datetime.date.today().year), filtre="int")
        self.t_annee.size_hint_x = None
        self.t_annee.width = dp(110)
        c.add_widget(self.t_lieu)
        c.add_widget(_ligne(self.t_jour, self.btn_mois, self.t_annee))
        b.add_widget(c)

        # 5. pièces
        c, _ = carte("5. Pièces transmises", TURQUOISE)
        self.zone_pieces = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(20))
        self.zone_pieces.bind(minimum_height=self.zone_pieces.setter("height"))
        c.add_widget(self.zone_pieces)
        c.add_widget(bouton("+ Ajouter une pièce", lambda: self.ajouter_ligne(), TURQUOISE))
        b.add_widget(c)

        # 6. observation
        c, _ = carte("6. Observation", ORANGE)
        self.t_obs = champ("Observation", modeles.OBSERVATIONS[0], multiligne=True)
        c.add_widget(self.t_obs)
        c.add_widget(bouton("Modèles d'observation", self.choisir_observation, ORANGE))
        b.add_widget(c)

        # 7. signature
        c, _ = carte("7. Signataire", VERT)
        c.add_widget(bouton("Choisir un signataire", self.choisir_signataire, VERT))
        self.t_mentions = champ("Mention(s) au-dessus du nom (une par ligne)", multiligne=True)
        self.t_signataire = champ("Nom du signataire")
        c.add_widget(self.t_mentions)
        c.add_widget(self.t_signataire)
        b.add_widget(c)

        gen = bouton("GÉNÉRER LE BORDEREAU (WORD)", self.generer, ROUGE)
        gen.size_hint_x = 1
        gen.font_size = sp(17)
        b.add_widget(gen)
        b.add_widget(BoxLayout(size_hint_y=None, height=dp(30)))
        self.definir_type(self.type_courant, maj_lieu=False)
        self.ajouter_ligne()

    # ------------------------------------------------------------ type
    def definir_type(self, cle, maj_lieu=True):
        ancien = self.type_courant
        self.type_courant = cle
        for k, btn in self.btn_types.items():
            btn.md_bg_color = couleur(VERT if k == cle else GRIS)
        if maj_lieu and _txt(self.t_lieu.text) in (modeles.TYPES[ancien]["lieu_date"], ""):
            self.t_lieu.text = modeles.TYPES[cle]["lieu_date"]

    # ------------------------------------------------------------ pièces
    def ajouter_ligne(self, nombre="1", sommaire=""):
        l = LignePiece(nombre, sommaire, self.supprimer_ligne)
        self.lignes.append(l)
        self.zone_pieces.add_widget(l)
        self._renumeroter()

    def supprimer_ligne(self, ligne):
        if len(self.lignes) <= 1:
            boite_message("Impossible", "Il faut au moins une pièce.")
            return
        self.lignes.remove(ligne)
        self.zone_pieces.remove_widget(ligne)
        self._renumeroter()

    def _renumeroter(self):
        for i, l in enumerate(self.lignes, 1):
            l.numeroter(i)

    # ------------------------------------------------------------ choix
    def _destinataires(self):
        return modeles.DESTINATAIRES + stockage.carnet().get("destinataires", [])

    def _signataires(self):
        return modeles.SIGNATAIRES + stockage.carnet().get("signataires", [])

    def choisir_destinataire(self):
        liste = self._destinataires()

        def ok(i):
            d = liste[i]
            self.t_dest_titre.text = d["titre"]
            self.t_dest_attention.text = d.get("attention", "")
            self.t_dest_ville.text = d["ville"]
        choisir("Destinataire", [d["nom"] for d in liste], ok, ROUGE)

    def choisir_signataire(self):
        liste = self._signataires()

        def ok(i):
            s = liste[i]
            self.t_mentions.text = "\n".join(s.get("mentions", []))
            self.t_signataire.text = s["signataire"]
            self.t_emetteur.text = s.get("emetteur", "")
        choisir("Signataire", [s["nom"] for s in liste], ok, VERT)

    def choisir_observation(self):
        choisir("Observation", modeles.OBSERVATIONS,
                lambda i: setattr(self.t_obs, "text", modeles.OBSERVATIONS[i]), ORANGE)

    def choisir_suffixe(self):
        choisir("Fin de la référence", modeles.REFERENCES_SUFFIXES,
                lambda i: setattr(self.t_suffixe, "text", modeles.REFERENCES_SUFFIXES[i]), ORANGE)

    def choisir_mois(self):
        def ok(i):
            self.mois = modeles.MOIS[i]
            self.btn_mois.text = self.mois
        choisir("Mois", modeles.MOIS, ok, VIOLET)

    # ------------------------------------------------------------ lecture / chargement
    def lire(self):
        return {
            "type": self.type_courant,
            "ref_prefixe": self.t_prefixe.text,
            "ref_numero": self.t_numero.text,
            "ref_suffixe": self.t_suffixe.text,
            "emetteur": self.t_emetteur.text,
            "dest_titre": self.t_dest_titre.text,
            "dest_attention": self.t_dest_attention.text,
            "dest_ville": self.t_dest_ville.text,
            "lieu_date": self.t_lieu.text,
            "jour": self.t_jour.text,
            "mois": self.mois,
            "annee": self.t_annee.text,
            "pieces": [{"nombre": l.nombre.text, "sommaire": l.sommaire.text} for l in self.lignes],
            "observation": self.t_obs.text,
            "mentions": [m.strip() for m in self.t_mentions.text.split("\n") if m.strip()],
            "signataire": self.t_signataire.text,
        }

    def charger(self, f=None):
        f = f or modeles.nouveau_formulaire(self.profil)
        self.definir_type(f["type"], maj_lieu=False)
        self.t_prefixe.text = f["ref_prefixe"]
        self.t_numero.text = f["ref_numero"]
        self.t_suffixe.text = f["ref_suffixe"]
        self.t_emetteur.text = f["emetteur"]
        self.t_dest_titre.text = f["dest_titre"]
        self.t_dest_attention.text = f["dest_attention"]
        self.t_dest_ville.text = f["dest_ville"]
        self.t_lieu.text = f["lieu_date"]
        self.t_jour.text = str(f["jour"])
        self.mois = f["mois"]
        self.btn_mois.text = self.mois
        self.t_annee.text = str(f["annee"])
        self.t_obs.text = f["observation"]
        self.t_mentions.text = "\n".join(f.get("mentions", []))
        self.t_signataire.text = f["signataire"]
        for l in list(self.lignes):
            self.zone_pieces.remove_widget(l)
        self.lignes = []
        for p in f.get("pieces") or [{"nombre": "1", "sommaire": ""}]:
            self.ajouter_ligne(p.get("nombre", ""), p.get("sommaire", ""))

    # ------------------------------------------------------------ génération
    def generer(self):
        f = self.lire()
        erreurs = moteur.valider(f)
        if erreurs:
            boite_message("À corriger", "\n".join("• " + e for e in erreurs))
            return
        chemin = moteur.generer(f)
        emplacement, uri = partage.enregistrer_public(chemin)
        stockage.sauver_bordereau(f, chemin, uri)
        self._memoriser_carnet(f)
        self.app.afficher_resultat(chemin, emplacement, uri)

    def _memoriser_carnet(self, f):
        try:
            connus = {(d["titre"].strip().lower(), d["ville"].strip().lower())
                      for d in modeles.DESTINATAIRES}
            if (f["dest_titre"].strip().lower(), f["dest_ville"].strip().lower()) not in connus:
                stockage.ajouter_destinataire(f["dest_titre"], f["dest_attention"], f["dest_ville"])
            noms = {s["signataire"].strip().lower() for s in modeles.SIGNATAIRES}
            if f["signataire"].strip().lower() not in noms:
                stockage.ajouter_signataire(f["signataire"], f["mentions"], f["emetteur"])
        except Exception as e:
            journal("carnet : %s" % e)


def _txt(v):
    return (v or "").strip()


# ======================================================================
#  RÉSULTAT
# ======================================================================
class EcranResultat(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="resultat", **kw)
        self.app = app
        self.uri = ""
        corps = MDBoxLayout(orientation="vertical", md_bg_color=couleur(CREME))
        corps.add_widget(_barre("Bordereau généré", self.app.accueil))
        sv, self.boite = _liste_defilante()
        corps.add_widget(sv)
        self.add_widget(corps)
        c, _ = carte("Votre bordereau est prêt", VERT)
        self.lbl_nom = etiquette("", taille=15, gras=True)
        self.lbl_lieu = etiquette("", taille=14)
        c.add_widget(self.lbl_nom)
        c.add_widget(self.lbl_lieu)
        self.boite.add_widget(c)
        for texte, action, col in (
                ("PARTAGER", self.partager, VIOLET),
                ("OUVRIR LE DOCUMENT", self.ouvrir, TURQUOISE),
                ("MODIFIER CE BORDEREAU", self.modifier, ORANGE),
                ("NOUVEAU BORDEREAU", self.app.nouveau, VERT),
                ("MES BORDEREAUX", self.app.ouvrir_historique, GRIS)):
            b = bouton(texte, action, col)
            b.size_hint_x = 1
            self.boite.add_widget(b)

    def afficher(self, chemin, emplacement, uri):
        import os
        self.uri = uri
        self.lbl_nom.text = os.path.basename(chemin)
        self.lbl_lieu.text = "Enregistré dans : " + emplacement

    def partager(self):
        try:
            partage.partager(self.uri)
        except partage.ErreurPartage as e:
            boite_message("Partage impossible", str(e))

    def ouvrir(self):
        try:
            partage.ouvrir(self.uri)
        except partage.ErreurPartage as e:
            boite_message("Ouverture impossible", str(e))

    def modifier(self):
        self.app.revenir_saisie()


# ======================================================================
#  HISTORIQUE
# ======================================================================
class EcranHistorique(MDScreen):
    def __init__(self, app, **kw):
        super().__init__(name="historique", **kw)
        self.app = app
        corps = MDBoxLayout(orientation="vertical", md_bg_color=couleur(CREME))
        corps.add_widget(_barre("Mes bordereaux", self.app.accueil))
        sv, self.boite = _liste_defilante()
        corps.add_widget(sv)
        self.add_widget(corps)

    def on_pre_enter(self, *args):
        self.boite.clear_widgets()
        liste = stockage.lister_bordereaux()
        if not liste:
            self.boite.add_widget(etiquette("Aucun bordereau enregistré pour le moment.",
                                            taille=16, centre=True))
            return
        for data in liste:
            self.boite.add_widget(self._carte(data))

    def _carte(self, data):
        f = data["formulaire"]
        typ = "Transmission" if f.get("type") == "transmission" else "Envoi"
        c = MDCard(orientation="vertical", padding=dp(12), spacing=dp(8), size_hint_y=None,
                   radius=[dp(14)], elevation=4, md_bg_color=(1, 1, 1, 1))
        c.bind(minimum_height=c.setter("height"))
        c.add_widget(etiquette("%s — %s" % (typ, f.get("dest_titre", "").replace("\n", " ")),
                               taille=15, gras=True, couleur_hex=VERT))
        c.add_widget(etiquette("Date : %s %s %s   |   créé le %s" % (
            f.get("jour", ""), f.get("mois", ""), f.get("annee", ""), data.get("cree_le", "")),
            taille=13))
        pieces = ", ".join((p.get("sommaire", "") or "").replace("\n", " ")[:40]
                           for p in f.get("pieces", [])[:2])
        c.add_widget(etiquette(pieces, taille=13, couleur_hex=ORANGE))
        mod = bouton("Modifier", lambda d=data: self.app.modifier(d["formulaire"]), ORANGE)
        sup = bouton("Supprimer", lambda d=data: self._supprimer(d), ROUGE)
        c.add_widget(_ligne(mod, sup))
        return c

    def _supprimer(self, data):
        stockage.supprimer_bordereau(data["_fichier_json"])
        self.on_pre_enter()
