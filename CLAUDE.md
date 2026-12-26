# Skiagraphe : consignes pour Claude

Traceur à stylo fait avec une Prusa MK3S d'origine, pilotée par un Raspberry Pi (écran 3,5 pouces, manette USB). Répondre en français, simplement. Version **alpha**.

## Règles de sécurité

- **Ne jamais connecter ni faire bouger la Prusa sans l'accord explicite de la personne.** C'est elle qui appuie sur la manette. Se limiter à lire l'état : `curl -s http://127.0.0.1:8070/etat` sur le Raspberry.
- Ne jamais ouvrir `/dev/ttyACM*` pour « tester » : cela fait redémarrer la carte.
- Aucune chauffe. Ne pas élargir la liste blanche de `gcode.py` sans raison écrite.
- **Mise à l'origine (`G28`) avec le stylo en bas : interdit**, il s'écrase. Stylo retiré, ou relevé par la cale.
- Le seul arrêt sûr est l'interrupteur de la Prusa. SELECT + START n'a pas été testé sur la vraie machine.
- Avant de redéployer ou de relancer le moteur, vérifier que l'état est `pret`, `deconnecte` ou `erreur`.

## Où sont les choses

| Fichier | Rôle |
|---|---|
| `logiciel/raspberry/skia/moteur.py` | Seul programme qui parle à la Prusa ; calibrage et dessin |
| `logiciel/raspberry/skia/gcode.py` | Liste blanche, limites, simplification, suivi du papier (`poser`) |
| `logiciel/raspberry/skia/ecran.py` | Écran et manette, écrit dans `/dev/fb0` |
| `logiciel/raspberry/skia/serveur.py` | API locale, 127.0.0.1:8070 |
| `logiciel/raspberry/deploiement/` | Installation et services systemd |
| `logiciel/trames/`, `logiciel/gcode/` | Photo vers traits, puis traits vers G-code |
| `materiel/porte-stylo/` | Pièce imprimée, cotes, montage |

## Tester et déployer

Les tests utilisent une fausse Prusa et demandent `pyserial` ; ils tournent aussi sur le Raspberry sans toucher à la vraie :

```sh
python3 logiciel/raspberry/tests/tests.py
```

Déploiement : voir `logiciel/raspberry/README.md`. L'installation et le redémarrage demandent `sudo`, donc le mot de passe de la personne : lui donner la commande.

## Ce qui est su de la machine (2026-12-26)

- Essai à vide réussi, traits nets jusqu'à 60 mm/s.
- Le papier est plus bas à droite : 1 à 2 mm d'écart avec le centre, estimé sur photo. Avec un appui fixe de 0,5 mm, la moitié droite du dessin manque.
- Retirer et remettre le stylo à chaque dessin est à éviter : risque de mal remettre les élastiques. D'où le calibrage stylo en place.
- **Ce calibrage n'est testé que sur la fausse Prusa.** La cale de 15 mm et la course du coulisseau restent à essayer.
- Un message noyau `blank = 4` au démarrage est normal : `ecran.py` rallume l'écran.

## Suite

Essais en pause jusqu'à ce que la webcam fonctionne : ne pas relancer de tests avec des photos existantes. Voir « Avancement » dans `README.md`.

## Données personnelles

`photos/` est exclu de Git : aucune photo de personne, ni dessin tiré d'une telle photo, dans le dépôt. Pas d'adresse IP, d'identifiant ni de mot de passe non plus.

## Écrire

Textes courts, faits vérifiés, dire ce qui n'est pas testé. Mettre à jour `CHANGELOG.md` à chaque changement visible.
