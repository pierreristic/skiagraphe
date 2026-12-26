# Sécurité et premier essai

- **Aucune chauffe.** Recommandé : débrancher sur la carte Einsy les fils de puissance de la buse et du plateau, machine éteinte et prise secteur retirée. Garder les deux sondes de température branchées, sinon le firmware se met en erreur.
- **Si les fils de chauffe restent branchés :** ne pas utiliser le préchauffage de la Prusa, vérifier à l'allumage que les deux consignes sont à 0 et ne pas la laisser sans surveillance. Le programme ne lit pas la température quand il attend dans le menu.
- **Mise à l'origine sans stylo, ou stylo relevé par une cale** plus haut que la buse. Garder la sonde PINDA en place.
- **Ni pince ni ruban épais** sur le trajet : le bras passe à environ 3 mm au-dessus de la buse.
- **Main sur l'interrupteur** pendant les premiers essais.

## Ordre des essais, par carte SD

Avec le Raspberry, le stylo reste en place : voir le [calibrage](../logiciel/raspberry/README.md).

1. `exemples/1-essai-a-vide.gcode`, sans stylo : parcours du cadre à 30 mm de haut.
2. `exemples/2-mire.gcode` : formes, traits et ondulations à 15, 25, 35, 45 et 60 mm/s, de bas en haut.
3. `exemples/3-lac.gcode` : dessin complet de 12 × 16 cm, environ 25 min.

Feuille d'environ 21 × 22 cm, centrée en largeur et alignée sur l'avant du plateau.

Au moment demandé par l'écran, insérer le stylo pointe juste posée sur le papier, serrer, puis valider. Le retirer avant de lancer un autre fichier.

![Mire](images/mire.jpg)
