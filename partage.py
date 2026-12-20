# -*- coding: utf-8 -*-
"""Enregistrement public, partage et ouverture du .docx.

Android 10+ : écriture via MediaStore dans Téléchargements/BordereauxDjidja
(aucune permission ni FileProvider nécessaire, l'URI content:// est partageable).
Android 5 à 9 : copie dans Téléchargements (permission WRITE_EXTERNAL_STORAGE).
Bureau : copie dans Documents/BordereauxDjidja.
"""
import os
import shutil
import traceback

import config
from outils import journal

MIME_DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
LIBELLE_DOSSIER = "Téléchargements/%s" % config.NOM_DOSSIER_PUBLIC


class ErreurPartage(Exception):
    pass


def _api():
    from jnius import autoclass
    return autoclass("android.os.Build$VERSION").SDK_INT


def _activite():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity


# ------------------------------------------------------------------ enregistrer
def enregistrer_public(chemin):
    """Retourne (texte_emplacement, uri_ou_chemin_public).
    En cas d'échec, le fichier reste dans le dossier privé (uri vide)."""
    nom = os.path.basename(chemin)
    if not config.IS_ANDROID:
        dest = os.path.join(config.dossier_public_bureau(), nom)
        shutil.copy2(chemin, dest)
        return dest, dest
    try:
        return _android_enregistrer(chemin, nom)
    except Exception:
        journal("enregistrer_public a échoué :\n" + traceback.format_exc())
        return "Espace privé de l'application (copie dans Téléchargements impossible)", ""


def _android_enregistrer(chemin, nom):
    from jnius import autoclass
    activite = _activite()
    if _api() >= 29:
        ContentValues = autoclass("android.content.ContentValues")
        Downloads = autoclass("android.provider.MediaStore$Downloads")
        FileInputStream = autoclass("java.io.FileInputStream")
        FileUtils = autoclass("android.os.FileUtils")
        valeurs = ContentValues()
        valeurs.put("_display_name", nom)
        valeurs.put("mime_type", MIME_DOCX)
        valeurs.put("relative_path", "Download/%s" % config.NOM_DOSSIER_PUBLIC)
        resolveur = activite.getContentResolver()
        uri = resolveur.insert(Downloads.EXTERNAL_CONTENT_URI, valeurs)
        if uri is None:
            raise ErreurPartage("MediaStore a refusé la création du fichier")
        sortie = resolveur.openOutputStream(uri)
        entree = FileInputStream(chemin)
        try:
            FileUtils.copy(entree, sortie)
        finally:
            entree.close()
            sortie.close()
        return "%s/%s" % (LIBELLE_DOSSIER, nom), uri.toString()

    # Android 5 à 9
    Environment = autoclass("android.os.Environment")
    File = autoclass("java.io.File")
    Uri = autoclass("android.net.Uri")
    pub = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS).getAbsolutePath()
    dossier = os.path.join(pub, config.NOM_DOSSIER_PUBLIC)
    os.makedirs(dossier, exist_ok=True)
    dest = os.path.join(dossier, nom)
    shutil.copy2(chemin, dest)
    _autoriser_uri_fichier()
    return "%s/%s" % (LIBELLE_DOSSIER, nom), Uri.fromFile(File(dest)).toString()


def _autoriser_uri_fichier():
    """Android 7-9 : autorise file:// dans les intents (sans FileProvider)."""
    from jnius import autoclass
    StrictMode = autoclass("android.os.StrictMode")
    Builder = autoclass("android.os.StrictMode$VmPolicy$Builder")
    StrictMode.setVmPolicy(Builder().build())


# ------------------------------------------------------------------ partager / ouvrir
def partager(uri):
    if not uri:
        raise ErreurPartage("Le fichier n'a pas pu être copié dans Téléchargements : "
                            "partage indisponible.")
    if not config.IS_ANDROID:
        _ouvrir_bureau(os.path.dirname(uri))
        return
    from jnius import autoclass, cast
    Intent = autoclass("android.content.Intent")
    Uri = autoclass("android.net.Uri")
    JString = autoclass("java.lang.String")
    _autoriser_uri_fichier() if uri.startswith("file:") else None
    intent = Intent(Intent.ACTION_SEND)
    intent.setType(MIME_DOCX)
    intent.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", Uri.parse(uri)))
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    choix = Intent.createChooser(intent, cast("java.lang.CharSequence", JString("Partager le bordereau")))
    _activite().startActivity(choix)


def ouvrir(uri):
    if not uri:
        raise ErreurPartage("Le fichier n'a pas pu être copié dans Téléchargements : "
                            "ouverture indisponible.")
    if not config.IS_ANDROID:
        _ouvrir_bureau(uri)
        return
    from jnius import autoclass, cast
    Intent = autoclass("android.content.Intent")
    Uri = autoclass("android.net.Uri")
    JString = autoclass("java.lang.String")
    _autoriser_uri_fichier() if uri.startswith("file:") else None
    intent = Intent(Intent.ACTION_VIEW)
    intent.setDataAndType(Uri.parse(uri), MIME_DOCX)
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    try:
        choix = Intent.createChooser(intent, cast("java.lang.CharSequence", JString("Ouvrir avec")))
        _activite().startActivity(choix)
    except Exception as e:
        raise ErreurPartage("Aucune application ne peut ouvrir un fichier Word. "
                            "Installez Word, WPS Office ou Google Docs.\n(%s)" % e)


def _ouvrir_bureau(chemin):
    import subprocess
    import sys
    if sys.platform.startswith("win"):
        os.startfile(chemin)  # noqa
    elif sys.platform == "darwin":
        subprocess.Popen(["open", chemin])
    else:
        subprocess.Popen(["xdg-open", chemin])
