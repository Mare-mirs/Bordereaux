# Bordereaux — Mairie de Djidja (Android)

Application **Kivy pur** (sans KivyMD) à l'interface en relief 3D et aux couleurs de la
mairie, qui génère les bordereaux officiels de la Commune de Djidja en Word (`.docx`)
à partir de `entete.docx` (en-tête officiel). Pour changer l'en-tête, remplacez ce fichier.

## Deux présentations (issues de vos 9 modèles)
- **Transmission des pièces** : Nombre | Sommaire | Observation
- **Envoi de pièces** : N° | Nombre de pièces | Sommaire | Observation

## L'application en un coup d'œil
- **Accueil animé** : logo de la mairie, bande tricolore et message de bienvenue
  (touchez l'écran pour passer, fermeture automatique au bout de quelques secondes).
- **Accueil** : deux grandes tuiles colorées (Transmission / Envoi de pièces),
  boutons **NOUVEAU BORDEREAU** et **MES BORDEREAUX**.
- **Saisie** : 6 cartes colorées numérotées :
  1. **Type de bordereau** (Transmission / Envoi) et bouton **PARTIR D'UN MODÈLE PRÉ-REMPLI** ;
  2. **Destinataire** (liste, titre, attention, ville) avec la **référence automatique**
     du courrier enregistrée sous chaque destinataire (plus rien à saisir) ;
  3. **Pièces transmises** (nombre + sommaire, autant de lignes que nécessaire) ;
  4. **Observation** (avec modèles de phrases) ;
  5. **Signataire** (mentions + nom) ;
  6. **Date du courrier**, tout en bas, simplifiée : le lieu et la date s'écrivent
     automatiquement (« Djidja, le 29 décembre 2026 »), un bouton ouvre le calendrier.

  Les **modèles prêts à l'emploi** (Trésorier, Contrôleur Financier, CNSS, Préfet,
  Maire, CASCS, Receveur des Impôts…) reprennent vos bordereaux réels : type,
  destinataire, référence, pièces, observation et signataire sont déjà remplis.
  Choisir un destinataire de la liste propose aussi son modèle s'il existe.
  Les champs obligatoires oubliés sont surlignés en rouge et listés dans un message
  clair ; l'écran défile automatiquement vers le premier.
- **Résultat** : partager, ouvrir le document, modifier ce bordereau, en créer un
  nouveau ou aller à l'historique.
- **Historique** : recherche (destinataire, pièce, type), modification, partage et
  suppression de la liste (le fichier Word déjà généré n'est pas effacé).

## Design system (pur Kivy)
| Fichier | Rôle |
|---|---|
| `style.py` | Couleurs, ombres, palettes des sections |
| `icones.py` + `assets/fonts/materiel-icones.ttf` | Icônes vectorielles (police réduite à 40 icônes) |
| `widgets3d.py` | Relief 3D : `Raised`, `Btn3D`, `Chip3D`, `Tuile3D`, `Inset`, `Champ3D`, `ChampDate3D` |
| `dialogues.py` | Messages, confirmations, listes de choix, bulles et calendrier français |
| `ecrans.py` | Accueil animé, écrans Accueil / Saisie / Résultat / Historique |
| `main.py` | Application, navigation, bouton Retour Android / Échap |

## Logique métier (inchangée)
| Fichier | Rôle |
|---|---|
| `modeles.py` | **Textes officiels, destinataires, signataires, observations et modèles de bordereaux pré-remplis (à modifier en priorité)** |
| `moteur.py` | Validation (`valider_details`, `valider`) + génération du `.docx` (sans lxml/python-docx) |
| `stockage.py` | Historique `.json` (rouvrir/corriger) + carnet de destinataires/signataires et références automatiques |
| `partage.py` | Enregistrement dans Téléchargements, partage, ouverture |
| `config.py` | Chemins Android / bureau |
| `outils.py` | Journal, gestionnaire d'erreurs (l'application ne se ferme pas sur une erreur) |
| `entete.docx` | Modèle officiel (en-tête + pied de page) dans lequel le bordereau est inséré |
| `buildozer.spec` | Configuration APK |
| `.github/workflows/build.yml` | Compilation de l'APK sur GitHub |

## Aperçu live dans un cadre de téléphone
Pour suivre l'application en temps réel dans une petite fenêtre au format téléphone :

```
python apercu/apercu_live.py
```

Le script :
1. lance l'application dans une **vraie fenêtre 360 × 640** sur le PC, ouverte
   directement sur le formulaire de saisie pré-rempli avec un modèle réel ;
2. publie une capture plusieurs fois par seconde ;
3. ouvre la page `http://127.0.0.1:8765` : un **cadre de téléphone** (bézel + encoche)
   y affiche l'écran courant, le nom de l'écran, la fenêtre ouverte, le nombre
   d'images reçues et le journal récent ;
4. surveille les fichiers source : dès qu'un fichier change, l'application est
   relancée automatiquement et la page montre la nouvelle version.

Options : `--port 8765`, `--no-browser`, `--python <interpréteur qui possède Kivy>`.
Sous Windows, si Kivy n'est pas dans l'interpréteur par défaut :
`python apercu/apercu_live.py --python chemin\vers\python-avec-kivy`.
Les images temporaires sont dans `apercu/_frames/` (non versionné).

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
pip install kivy==2.2.1 pillow
python main.py
```
Les fichiers sont copiés dans `Documents/BordereauxDjidja`.

Pour les tests métier (sans interface graphique) :
```
pip install pytest
python -m pytest
```

## Où est le fichier sur le téléphone ?
`Téléchargements/BordereauxDjidja/` (Android 10+ via MediaStore ; Android 5-9 : copie directe).
Les erreurs éventuelles sont écrites dans `journal.log` (dossier privé de l'application).
