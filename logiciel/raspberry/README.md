# Raspberry Pi : pilotage de la machine

État : essai à vide et premiers dessins faits sur la vraie machine. Le calibrage stylo en place n'est testé que sur une fausse Prusa.

```
manette + écran ──► skia ecran ──► API locale ──► skia moteur ──► USB ──► Prusa (firmware d'origine)
```

- **`skia moteur`** : le seul programme qui parle à la Prusa. Il vérifie tout le fichier avant le premier mouvement, envoie les commandes numérotées et lit les consignes de température toutes les 2 secondes.
- **`skia ecran`** : l'interface. Si elle plante, le dessin continue.
- **`dessins/`** : les fichiers `.gcode` proposés à l'écran.

## Protections
- Liste blanche : toute commande inconnue, d'extrusion ou de chauffe fait refuser le fichier entier.
- Une seule mise à l'origine par allumage, pendant le calibrage, stylo relevé par une cale. Si la Prusa s'éteint, le calibrage est à refaire.
- Si une chauffe est active, elle est coupée et le dessin s'arrête.
- **SELECT + START** : arrêt d'urgence logiciel. Le vrai arrêt reste l'interrupteur de la Prusa.

Ces protections ne remplacent pas le débranchement des câbles de chauffe : voir `docs/securite.md`.

## Installation
Carte SD neuve, Raspberry Pi OS Lite 64 bits, nom `skiagraphe`. Depuis l'ordinateur :

```sh
rsync -a logiciel/raspberry/ UTILISATEUR@skiagraphe.local:skiagraphe/
ssh -t UTILISATEUR@skiagraphe.local 'cd skiagraphe && ./deploiement/installer.sh && sudo reboot'
```

## Calibrer, stylo en place
Une fois par allumage, avec « Calibrer le stylo » :
1. Glisser une cale de 15 mm sous la collerette du coulisseau : la pointe doit passer plus haut que la buse.
2. A : la machine cherche son origine. Retirer la cale, puis A.
3. En trois points, descendre la pointe avec bas (maintenir pour aller plus vite) jusqu'au papier, puis A.

Le programme en déduit l'inclinaison du papier et la suit pendant tous les dessins. Le stylo et les élastiques ne bougent plus.

## Manette
Haut / bas : choisir. A : valider. B : arrêter. START : pause, ou éteindre si la Prusa n'est pas connectée.

Éteindre : dernière ligne du menu, ou START. Débrancher quand la lumière verte ne clignote plus.

Numéros de boutons dans `skia/ecran.py` (`MANETTE`).

## Sans Raspberry
```sh
python3 -m skia verifier dessins/2-mire.gcode
python3 tests/tests.py
```
