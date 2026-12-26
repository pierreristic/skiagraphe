# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Lecture d'un G-code : liste blanche, limites de la machine, simplification du trace."""
import math
import re

# Tout ce qui n'est pas ici est refuse : une commande de chauffe ne peut pas partir par erreur.
PERMIS = {"G0", "G1", "G4", "G21", "G28", "G90", "M0", "M1", "M84", "M107", "M117", "M204", "M400"}
ETEINDRE = {"M104", "M140"}            # admis seulement avec S0
LIMITES = {"X": (0, 250), "Y": (0, 210), "Z": (9, 60)}   # Z 9 : la pointe est 10 mm sous la buse
TOLERANCE = 0.08                       # mm, bien moins que la largeur du trait
MOT = re.compile(r"([A-Z])\s*(-?\d*\.?\d+)")


class Refus(Exception):
    pass


def lire(texte):
    """Rend la liste des commandes, ou leve Refus avec le numero de ligne."""
    sortie, origines = [], 0
    for n, brut in enumerate(texte.splitlines(), 1):
        ligne = brut.split(";")[0].strip()
        if not ligne:
            continue
        code = ligne.split()[0].upper()
        if code in ETEINDRE:
            if not re.fullmatch(r"M1[04][04]\s+S0+", ligne.upper()):
                raise Refus(f"ligne {n} : chauffe interdite ({ligne})")
            continue                   # inutile de l'envoyer
        if code not in PERMIS:
            raise Refus(f"ligne {n} : commande refusee ({ligne})")
        if code == "G28":
            origines += 1
            if origines > 1:           # une origine avec le stylo monte l'ecraserait
                raise Refus(f"ligne {n} : une seule mise a l'origine par dessin")
        if code in ("G0", "G1"):
            for axe, v in MOT.findall(ligne.upper()[len(code):]):
                if axe not in "XYZF":
                    raise Refus(f"ligne {n} : axe {axe} interdit ({ligne})")
                bas, haut = LIMITES.get(axe, (1, 12000))
                if not bas <= float(v) <= haut:
                    raise Refus(f"ligne {n} : {axe}{v} hors limites ({bas} a {haut})")
        sortie.append(ligne)
    if not sortie:
        raise Refus("fichier vide")
    return simplifier(sortie)


def au_stylo(lignes):
    return any(l.startswith("M0") and "inserer le stylo" in l for l in lignes)


def poser(lignes, plan, appui, leve):
    """Garde le trace seul et suit le papier : plan = (a, b, c), contact a Z = a x + b y + c."""
    if "M117 dessin en cours" not in lignes:
        raise Refus("fichier sans repere « dessin en cours »")
    debut = lignes.index("M117 dessin en cours") + 1
    fin = max(i for i, l in enumerate(lignes) if l.startswith("M0"))
    a, b, c = plan
    sortie, x, y, bas = [], None, None, False
    for l in lignes[debut:fin]:
        if l.split()[0].upper() not in ("G0", "G1"):
            sortie.append(l)
            continue
        g = dict(MOT.findall(l.upper()[2:]))
        x, y = float(g.get("X", x if x is not None else "nan")), float(g.get("Y", y if y is not None else "nan"))
        if "Z" in g:
            bas = float(g["Z"]) <= 10
        if x != x or y != y:
            raise Refus("trace sans position de depart")
        z = a * x + b * y + c + (-appui if bas else leve)
        if z < 3:
            raise Refus("stylo trop court : la buse passerait trop pres du papier")
        sortie.append(f"G1 X{x:.2f} Y{y:.2f} Z{z:.2f}" + (f" F{g['F']}" if "F" in g else ""))
    return sortie


def _garder(p, tol):
    """Douglas-Peucker sans recursion : indices des points a garder."""
    garde, pile = {0, len(p) - 1}, [(0, len(p) - 1)]
    while pile:
        a, b = pile.pop()
        (ax, ay), (bx, by) = p[a], p[b]
        dx, dy = bx - ax, by - ay
        l2, pire, k = dx * dx + dy * dy, tol, None
        for i in range(a + 1, b):
            t = max(0, min(1, ((p[i][0] - ax) * dx + (p[i][1] - ay) * dy) / l2)) if l2 else 0
            d = math.hypot(p[i][0] - ax - t * dx, p[i][1] - ay - t * dy)
            if d > pire:
                pire, k = d, i
        if k is not None:
            garde.add(k)
            pile += [(a, k), (k, b)]
    return sorted(garde)


def simplifier(lignes, tol=TOLERANCE):
    """Retire les points inutiles : la liaison serie ne suit pas des segments de 0,1 mm."""
    sortie, pos, suite = [], None, []

    def vider():
        if len(suite) > 1:
            pts = [q for q, _ in suite]
            for i in _garder(pts, tol)[1:]:
                sortie.append(suite[i][1])
        suite.clear()

    for l in lignes:
        g = dict(MOT.findall(l.upper()[2:])) if l.upper().startswith("G1 ") else {}
        if "X" in g and "Y" in g and "Z" not in g:
            q = (float(g["X"]), float(g["Y"]))
            if "F" in g or not suite:
                vider()
                sortie.append(l)       # la vitesse change ici : point conserve
            if suite:
                suite.append((q, l))
            else:
                suite.append((q, l))
        else:
            vider()
            sortie.append(l)
    vider()
    return sortie
