# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Moteur : le seul programme qui parle a la Prusa (firmware d'origine, port USB)."""
import glob
import re
import threading
import time

import serial

from . import gcode

LEVE = 14.0        # hauteur de degagement du stylo, mm
APPUI, LEVEE = 0.8, 4.0          # stylo calibre : enfoncement du ressort, degagement, mm
POINTS = ((11, 32), (131, 32), (71, 192))   # buse ; le stylo est 54 mm a droite et 22 mm devant
Z_REGLAGE = (4.0, 25.0)    # sous 4 mm, la buse et le bras seraient trop pres du papier
PENTE = 0.04               # au dela (5 mm sur la largeur), l'axe est a redresser
REPOS = (10, 200, 40)
SILENCE = 90       # s sans reponse avant de conclure a une panne


class Arret(Exception):
    pass


class Moteur:
    def __init__(self, port=None):
        self.port, self.s = port, None
        self.etat, self.message, self.erreur = "deconnecte", "", ""
        self.fait = self.total = 0
        self.fichier, self.temperature = "", ""
        self._suite, self._pause, self._stop = threading.Event(), threading.Event(), threading.Event()
        self._verrou = threading.Lock()
        self._tue, self._fil, self._n = threading.Event(), None, 0
        self.plan, self._cible, self._position = None, 0.0, ""

    # --- liaison ---
    def connecter(self):
        with self._verrou:
            if self.etat not in ("deconnecte", "erreur"):
                return
            self.etat, self.erreur, self.plan = "connexion", "", None
        try:
            if self._fil:              # l'ancien dessin doit avoir lache le port
                self._fil.join(5)
            self._tue.clear()
            if self.s:
                self.s.close()
            port = self.port or next(iter(sorted(glob.glob("/dev/serial/by-id/*Prusa*")) or
                                          sorted(glob.glob("/dev/ttyACM*"))), None)
            if not port:
                raise Arret("Prusa introuvable : cable USB et alimentation ?")
            self.s = serial.Serial(port, 115200, timeout=1)
            fin = time.time() + 20     # ouvrir le port redemarre la carte
            while time.time() < fin and "start" not in self._lire():
                pass
            time.sleep(1)
            self.s.reset_input_buffer()
            self._n = 0
            self._envoyer("M110 N0", numero=False)
            self._chauffe()
            self.etat = "pret"
        except Exception as e:
            self._panne(e)

    def _lire(self):
        return self.s.readline().decode("ascii", "replace").strip()

    def _envoyer(self, cmd, numero=True):
        """Envoie une commande et attend « ok ». Renvoie la ligne si la carte le demande."""
        if numero:
            self._n += 1
            corps = f"N{self._n} {cmd}"
            somme = 0
            for c in corps.encode():
                somme ^= c
            trame = f"{corps}*{somme}\n".encode()
        else:
            trame = (cmd + "\n").encode()
        for _ in range(6):
            self.s.write(trame)
            renvoi, vu = False, time.time()
            while True:
                r = self._lire()
                if self._tue.is_set():
                    raise Arret("arret d'urgence")
                if r:
                    vu = time.time()
                if re.match(r"(ok )?X:", r):
                    self._position = r
                if r.startswith("ok"):
                    if renvoi:
                        break
                    return r
                if r.lower().startswith("resend"):
                    renvoi = True
                elif r == "start":
                    raise Arret("la Prusa a redemarre")
                elif re.search(r"kill|halted|MINTEMP|MAXTEMP", r, re.I):
                    raise Arret(f"la Prusa s'est arretee : {r}")
                if time.time() - vu > SILENCE:
                    raise Arret("la Prusa ne repond plus")
        raise Arret("liaison USB trop mauvaise")

    def _chauffe(self):
        """Lit les consignes : la moindre chauffe demandee arrete tout."""
        r = self._envoyer("M105")
        self.temperature = " ".join(re.findall(r"[TB]:-?[\d.]+", r)[:2])
        if any(float(c) > 0 for c in re.findall(r"/\s*(-?[\d.]+)", r)):
            self._envoyer("M104 S0")
            self._envoyer("M140 S0")
            raise Arret("une chauffe etait active : coupee")

    def _panne(self, e):
        self.erreur, self.etat, self.message, self.plan = str(e), "erreur", "", None

    # --- dessin ---
    def lancer(self, nom, texte):
        lignes = gcode.lire(texte)     # verifie tout avant le premier mouvement
        if gcode.au_stylo(lignes):
            if not self.plan:
                raise gcode.Refus("calibre d'abord le stylo")
            lignes = gcode.poser(lignes, self.plan, APPUI, LEVEE)
        elif self.plan:                # une origine sans la cale ecraserait le stylo
            raise gcode.Refus("essai inutile : stylo calibré")
        self._partir(self._dessiner, nom, lignes)

    def calibrer(self):
        self._partir(self._calibrer, "", [])

    def _partir(self, travail, nom, lignes):
        with self._verrou:
            if self.etat != "pret":
                raise gcode.Refus(f"machine non prete ({self.etat})")
            self.etat = "dessin"
        self.erreur = ""
        self.fichier, self.fait, self.total, self.message = nom, 0, len(lignes), ""
        for e in (self._suite, self._pause, self._stop):
            e.clear()
        self._fil = threading.Thread(target=travail, args=(lignes,), daemon=True)
        self._fil.start()

    def _attendre(self, etat, message):
        self._suite.clear()
        self.etat, self.message = etat, message
        dernier = time.time()
        while not self._suite.wait(0.2):
            if self._stop.is_set():
                return
            if time.time() - dernier > 5:
                self._chauffe()
                dernier = time.time()
        self.etat, self.message = "dessin", ""

    # --- calibrage, stylo en place ---
    def regler(self, pas):
        """Monte ou descend la pointe pendant un reglage."""
        if self.etat == "reglage":
            z = self._cible + max(-0.5, min(0.5, pas))
            self._cible = round(max(Z_REGLAGE[0], min(Z_REGLAGE[1], z)), 2)

    def _regler_point(self, message, depart):
        self._cible = envoye = depart
        self._attente_reglage(message)
        dernier = time.time()
        while True:
            fini = self._suite.wait(0.03)
            if self._stop.is_set():
                return None
            z = self._cible
            if z != envoye:
                self._envoyer(f"G1 Z{z:.2f} F480")
                self._envoyer("M400")  # pas de mouvement en reserve : la pointe s'arrete avec le doigt
                envoye = z
            elif fini:
                self.etat, self.message = "dessin", ""
                return envoye
            if time.time() - dernier > 5:
                self._chauffe()
                dernier = time.time()

    def _attente_reglage(self, message):
        self._suite.clear()
        self.message, self.etat = message, "reglage"

    def _calibrer(self, _):
        """Une seule origine, puis contact regle a la manette en trois points : donne le plan du papier."""
        self.plan, origine, hauteurs = None, False, []
        try:
            self._attendre("attente", "cale en place ?")
            if not self._stop.is_set():
                for l in ("M107", "G21", "G90", "M84 S0", "M204 P800 T800", "G28 W", "G1 Z40 F600", "M400"):
                    self._envoyer(l)
                origine = True
                self._attendre("attente", "retirer la cale")
            z = 18.0
            for i, (x, y) in enumerate(POINTS, 1):
                if self._stop.is_set():
                    break
                self._envoyer(f"G1 X{x} Y{y} F3000")
                self._envoyer(f"G1 Z{z:.2f} F600")
                self._envoyer("M400")
                contact = self._regler_point(f"{i}/{len(POINTS)}", z)
                if contact is None:
                    break
                hauteurs.append(contact)
                z = min(Z_REGLAGE[1], contact + 6)
                self._envoyer(f"G1 Z{z:.2f} F600")
            if origine:
                self._ranger()
            if len(hauteurs) == len(POINTS):
                (x0, y0), (x1, _y), (_x, y2) = POINTS     # deux points devant, un au milieu derriere
                a = (hauteurs[1] - hauteurs[0]) / (x1 - x0)
                b = (hauteurs[2] - (hauteurs[0] + hauteurs[1]) / 2) / (y2 - y0)
                if max(abs(a), abs(b)) > PENTE:
                    self.message = "Trop incliné : redresse l'axe"
                else:
                    self.plan = (a, b, hauteurs[0] - a * x0 - b * y0)
                    self.message = "Stylo calibré"
            else:
                self.message = "Calibrage arrêté"
            self.etat = "pret"
        except Exception as e:
            self._panne(e)

    def _ranger(self):
        """Degage le papier ; les moteurs restent tenus, sinon l'origine serait perdue."""
        x, y, z = REPOS
        for l in (f"G1 Z{z} F600", f"G1 X{x} Y{y} F3000", "M400"):
            self._envoyer(l)

    def _verifier_position(self):
        """Prusa eteinte ou redemarree depuis le calibrage : l'origine n'est plus bonne."""
        self._position = ""
        self._envoyer("M114")
        p = [float(v) for v in re.findall(r"[XYZ]:\s*(-?[\d.]+)", self._position)[:3]]
        if len(p) < 3 or any(abs(u - v) > 1 for u, v in zip(p, REPOS)):
            raise Arret("position perdue : recommence le calibrage")

    def _dessiner(self, lignes):
        z, origine, controle, plan = None, False, 0, self.plan
        try:
            if plan:
                self._verifier_position()
            for l in lignes:
                if self._stop.is_set():
                    break
                if self._pause.is_set():
                    self._pause.clear()
                    self._envoyer("M400")
                    leve = z is not None and (bool(plan) or z < LEVE)
                    if leve:
                        self._envoyer(f"G1 Z{z + 5 if plan else LEVE:.2f} F480")
                    self._attendre("pause", "Pause")
                    if self._stop.is_set():
                        break
                    if leve:
                        self._envoyer(f"G1 Z{z} F480")
                code = l.split()[0].upper()
                if code in ("M0", "M1"):   # la question s'affiche sur notre ecran, pas sur la Prusa
                    self._envoyer("M400")
                    self._attendre("attente", l[2:].strip() or "Continuer ?")
                else:
                    self._envoyer(l)
                    origine |= code == "G28"
                    if code in ("G0", "G1"):
                        v = re.search(r"Z(-?[\d.]+)", l.upper())
                        z = float(v[1]) if v else z
                self.fait += 1
                if time.time() - controle > 2:
                    self._chauffe()
                    controle = time.time()
            if plan:
                self._ranger()
            else:
                if self._stop.is_set() and origine and (z or 0) < LEVE:
                    self._envoyer(f"G1 Z{LEVE} F480")
                self._envoyer("M400")
                self._envoyer("M84")
            self.message = "Dessin arrete" if self._stop.is_set() else "Dessin termine"
            self.etat = "pret"
        except Exception as e:
            self._panne(e)

    def continuer(self):
        self._suite.set()

    def pause(self):
        if self.etat == "dessin":
            self._pause.set()

    def arreter(self):
        self._stop.set()

    def urgence(self):
        """Coupe les moteurs tout de suite. Il faut ensuite se reconnecter."""
        self._tue.set()
        self._stop.set()
        if self.s:
            self.s.write(b"\nM112\n")
        self._panne("arret d'urgence")

    def resume(self):
        return dict(etat=self.etat, message=self.message, erreur=self.erreur, fait=self.fait,
                    total=self.total, fichier=self.fichier, temperature=self.temperature,
                    calibre=bool(self.plan), z=self._cible)
