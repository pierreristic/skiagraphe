# Skiagraphe

**La machine à dessiner les ombres.** Objet n° 1 de **CameraFabuLab**, des objets pratiques ou poétiques autour de la photo.

Du grec *skia*, l'ombre, et *graphein*, écrire ou dessiner : le photographe écrit la lumière, le skiagraphe dessine l'ombre.

Recyclage d'une imprimante 3D Original Prusa i3 MK3S en traceur à stylo : on choisit une photo, la machine la dessine.

> **État : version alpha.** La machine dessine, mais le trait s'efface à droite car le papier n'est pas parallèle à la tête. Le calibrage qui corrige ce défaut n'est testé que sur une fausse Prusa. Lire [docs/securite.md](docs/securite.md) avant tout essai.

![Porte-stylo monté sur la tête](materiel/porte-stylo/images/monte.jpg)

## Contenu

| Dossier | Contenu |
|---|---|
| [materiel/porte-stylo](materiel/porte-stylo) | Porte-stylo MUJI 10 mm : STL, source CAO, montage |
| [logiciel/trames](logiciel/trames) | Photo vers six styles de trait, en SVG, avec durée estimée |
| [logiciel/gcode](logiciel/gcode) | Tracé SVG vers G-code pour le firmware Prusa d'origine |
| [logiciel/raspberry](logiciel/raspberry) | Pilotage par Raspberry Pi, écran et manette |
| [exemples](exemples) | Essai à vide, mire de réglage, dessin d'exemple |
| [docs](docs) | Page d’accueil, sécurité, choix techniques, boîtier, sources, maquette 3D |

## Démarrage

Python 3.10 ou plus récent, et `gcc`.

```sh
pip install -r requirements.txt
gcc -O3 -shared -fPIC logiciel/trames/plan.c -o logiciel/trames/plan.so -lm
python3 logiciel/trames/trames.py exemples/lac.png sortie
python3 logiciel/gcode/generer.py sortie/gcode sortie/svg/1-lignes-ondulees.svg
```

Pour recadrer une photo, ajouter `x y largeur` en pixels à la commande `trames.py`.

![Six styles de trait](docs/images/trames.jpg)

## Avancement

- [x] Concept, maquette 3D et dimensions du boîtier
- [x] Six styles de trait simulés
- [x] Porte-stylo dessiné, sans collision détectée en CAO
- [x] Imprimer et monter le porte-stylo
- [x] Essai à vide, puis mire : traits nets jusqu'à 60 mm/s
- [x] Raspberry Pi, écran 3,5 pouces et manette USB
- [x] Premier dessin, incomplet à droite
- [ ] Calibrage stylo en place sur la vraie machine
- [ ] Dessin complet
- [ ] Mesurer le décalage réel du stylo
- [ ] Webcam : photo prise et dessinée par la machine
- [ ] Boîtier

## Licence

Copyright (C) 2026 CameraFabuLab

Ce projet est un logiciel libre, distribué selon la licence publique générale GNU, version 3 ou, à votre choix, toute version ultérieure (`GPL-3.0-or-later`). Elle couvre le code, les pièces 3D et la documentation, sauf three.js (licence MIT) et la police MuseoModerno (licence OFL 1.1), intégrés aux pages de `docs`. Il est fourni **sans aucune garantie**. Texte complet : [LICENSE](LICENSE).

Travaux utilisés : [docs/sources.md](docs/sources.md).
