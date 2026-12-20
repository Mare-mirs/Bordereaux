# Bordereaux — Mairie de Djidja (Android)

Application Kivy/KivyMD qui génère les bordereaux officiels de la Commune de Djidja
en Word (.docx) à partir de `ressources/entete.docx` (en-tête officiel). Pour changer l'en-tête, remplacez ce fichier.

## Deux présentations (issues de vos 9 modèles)
- **Transmission des pièces** : Nombre | Sommaire | Observation
- **Envoi de pièces** : N° | Nombre de pièces | Sommaire | Observation

## Structure
| Fichier | Rôle |
|---|---|
| `main.py` | Application, navigation, bouton Retour |
| `ecrans.py` | Écrans : accueil animé, saisie, résultat, historique |
| `outils.py` | Champs, dialogues de choix, journal, anti-fermeture sur erreur |
| `modeles.py` | **Textes officiels, destinataires, signataires, observations (à modifier en priorité)** |
| `moteur.py` | Validation + génération du .docx (insertion dans entete.docx, sans lxml/python-docx) |
| `stockage.py` | Historique `.json` (rouvrir/corriger) + carnet de destinataires/signataires |
| `partage.py` | Enregistrement dans Téléchargements, partage, ouverture |
| `config.py` | Chemins Android / bureau |
| `ressources/entete.docx` | Modèle officiel (en-tête + pied de page), identique à l'app des autorisations : le bordereau est inséré dedans |
| `buildozer.spec` | Configuration APK |
| `.github/workflows/build.yml` | Compilation de l'APK sur GitHub |

## Compiler l'APK
**Option 1 — GitHub (recommandé, rien à installer)** : envoyez tous les fichiers dans un dépôt,
onglet *Actions* → *Build APK* → *Run workflow*. L'APK est dans les *Artifacts* (≈ 20-40 min la 1re fois).

**Option 2 — WSL/Linux** :
```
python3 -m pip install --user --upgrade buildozer "cython<3" virtualenv
cd /chemin/vers/bordereaux-djidja
buildozer -v android debug
```
APK dans `bin/`.

## Tester sur ordinateur
```
pip install kivy==2.3.0 kivymd==1.1.1 pillow
python main.py
```
Les fichiers sont copiés dans `Documents/BordereauxDjidja`.

## Où est le fichier sur le téléphone ?
`Téléchargements/BordereauxDjidja/` (Android 10+ via MediaStore ; Android 5-9 : copie directe).
Les erreurs éventuelles sont écrites dans `journal.log` (dossier privé de l'application).
