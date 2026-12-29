[app]
title = Bordereaux Djidja
package.name = bordereauxdjidja
package.domain = bj.mairie.djidja
source.dir = .
source.include_exts = py,png,jpg,jpeg,json,docx,ttf
source.include_patterns = ressources/*,assets/*
source.exclude_dirs = .github, bin, .buildozer, __pycache__, exemples, apercu, tests, scripts, .pytest_cache, .ruff_cache
version = 2.0.0
p4a.branch = v2024.01.21

# sdl2_ttf==2.20.2 : nécessaire avec kivy 2.2.1 pour un rendu du texte fiable
requirements = python3,kivy==2.2.1,sdl2_ttf==2.20.2,pillow,pygments,docutils,android

orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icone.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #FFFFFF

# Permission utile seulement sur Android 5 à 9 (sur 10+ l'écriture passe par MediaStore)
android.permissions = WRITE_EXTERNAL_STORAGE

android.api = 34
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.enable_androidx = True
android.logcat_filters = *:S python:D

[buildozer]
log_level = 2
warn_on_root = 1
