# Choix techniques

| Sujet | Décision | Raison |
|---|---|---|
| Procédé | Stylo plutôt que cyanotype | Pas d'UV, de boîte opaque ni de rinçage |
| Stylo | MUJI à capuchon, 0,5 mm, corps de 10 mm | Corps cylindrique et diamètre constant |
| Porte-stylo | Conception propre, à droite de la tête | Garde environ 188 mm utiles en profondeur, assez pour un dessin A5 |
| Firmware | Prusa d'origine pour les essais | Conserve écran, carte SD et sonde Z |
| Firmware final | Klipper envisagé, non testé | Machine sans chauffe, pilotée par le Raspberry Pi |
| Premier style | Lignes ondulées | Presque aucun lever de stylo |

## Durées simulées

Dessin de 13 × 17,3 cm avec un portrait, 50 mm/s au maximum, 0,25 s par lever. Hypothèses à vérifier, compter ± 30 %.

| Style | Avec servo | Avec l'axe Z |
|---|---|---|
| Trait unique | 8 min | 8 min |
| Lignes ondulées | 16 min | 16 min |
| Spirale | 18 min | 19 min |
| Hachures croisées | 21 min | 30 min |
| Pointillisme | 57 min | 1 h 42 |
| Points variables | 1 h 32 | 2 h 45 |

La durée dépend de l'image : le lac d'exemple, plus sombre, prend 27 min en lignes ondulées.
