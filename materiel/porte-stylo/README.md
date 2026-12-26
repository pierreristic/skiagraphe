# Porte-stylo MUJI 10 mm pour MK3S

Conception originale. Le bras se fixe sur les deux vis du ventilateur de pièce, sans démonter la tête. Le stylo est serré dans un tube qui coulisse. Deux élastiques tirent ce tube vers le bas, et le stylo remonte sur les bosses.

| Bras | Coulisseau |
|---|---|
| ![](images/piece-support.jpg) | ![](images/piece-coulisseau.jpg) |

## Impression

Fichier : `stl/porte-stylo-MUJI-MK3S.stl` (les deux pièces, déjà orientées).

- PLA ou PETG, couches de 0,2 mm, 5 parois en PLA (4 en PETG), 25 % de remplissage
- Supports arborescents sous le bras, bordure de 5 mm
- Encombrement : 117 × 61 × 55 mm

## Visserie

- 2 vis M3 × 25 (ventilateur)
- 1 vis M3 × 12 et 1 écrou M3 (serrage du stylo)
- 2 petits élastiques

## Montage

1. Mesurer l'épaisseur du ventilateur au niveau des vis. Le modèle suppose 15 mm. Sinon, changer `FAN` dans `porte_stylo.py`.
2. Machine éteinte et froide, retirer les deux vis du ventilateur.
3. Poser le bras et visser sans forcer.
4. Glisser le coulisseau, puis accrocher un élastique de chaque côté.
5. Serrer le stylo, pointe à environ 13,5 mm sous le tube. La hauteur exacte se règle à la manette : voir `logiciel/raspberry/README.md`.

## Cotes

| Grandeur | Valeur |
|---|---|
| Stylo par rapport à la buse | 54 mm à droite, 22 mm devant |
| Pointe du stylo | 10 mm sous la buse |
| Point le plus bas du bras | environ 3 mm au-dessus de la pointe de buse |
| Alésage du stylo | 10,3 mm |
| Jeu de coulissement | 0,3 mm au diamètre |

## Modifier la pièce

```sh
python3 porte_stylo.py
```

Pour contrôler les collisions, récupérer la branche `MK3S` de `prusa3d/Original-Prusa-i3`, puis donner le chemin absolu de ses fichiers STEP :

```sh
PRUSA_STEP=/chemin/Original-Prusa-i3/Printed-Parts/STEP python3 porte_stylo.py
```

Limite de ce contrôle : le moteur et le ventilateur y sont de simples blocs, sans câbles.
