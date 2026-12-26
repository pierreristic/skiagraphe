# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Interface 480 x 320 : manette USB (ou clavier), recopiee dans /dev/fb0 comme sur le projet Corto."""
import fcntl
import json
import os
import pathlib
import subprocess
import time
import urllib.error
import urllib.request

SIMU = os.environ.get("SKIA_FENETRE")
if not SIMU:
    os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame  # noqa: E402

KDSETMODE, KD_GRAPHICS, FBIOBLANK = 0x4B3A, 1, 0x4611      # linux/kd.h et linux/fb.h
BASE = "http://127.0.0.1:8070/"
NOIR, CREME, JAUNE, ROUGE, GRIS = (0, 0, 0), (255, 244, 220), (247, 181, 43), (228, 68, 43), (150, 143, 130)
POLICE = pathlib.Path(__file__).parent / "MuseoModerno.ttf"
MANETTE = {1: "A", 2: "B", 8: "SELECT", 9: "START"}      # releve sur la manette 0810:e501
CLAVIER = {pygame.K_UP: "HAUT", pygame.K_DOWN: "BAS", pygame.K_RETURN: "A", pygame.K_ESCAPE: "B",
           pygame.K_SPACE: "START"}
NOMS = {"1-essai-a-vide.gcode": "Essai à vide, sans stylo", "2-mire.gcode": "Mire de réglage",
        "2b-appui.gcode": "Test de contact", "3-lac.gcode": "Paysage de lac", "calibrer": "Calibrer le stylo",
        "eteindre": "Éteindre le Raspberry"}
QUESTIONS = {"stylo retire ?": "Stylo retiré ou relevé par la cale ?",
             "cale en place ?": "La cale relève-t-elle bien le stylo ?", "retirer la cale": "Retire la cale", "inserer le stylo": "Mets le stylo en place",
             "pointe au papier ?": "La pointe touche-t-elle le papier ?", "retirer le stylo": "Retire le stylo"}


def appel(chemin, poste=False):
    try:
        r = urllib.request.Request(BASE + chemin, data=b"" if poste else None)
        return json.load(urllib.request.urlopen(r, timeout=2))
    except urllib.error.HTTPError as e:
        return json.load(e)
    except OSError:
        return {"etat": "erreur", "erreur": "le moteur ne répond pas"} if chemin == "etat" else {}


def eteindre():
    """Rend un message d'erreur, ou rien si l'arret est lance (droit donne par installer.sh)."""
    try:
        r = subprocess.run(["sudo", "-n", "/usr/bin/systemctl", "poweroff"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as x:
        print("extinction :", x, flush=True)
        return "Extinction impossible"
    if r.returncode:
        print("extinction :", r.stderr.strip(), flush=True)
        return "Extinction refusée : relancer installer.sh"
    return ""


def nom(d):
    return NOMS.get(d) or d[:-6].split("-", 1)[-1].replace("-", " ").capitalize()


class Ecran:
    def __init__(self):
        pygame.init()
        self.fen = pygame.display.set_mode((480, 320))
        self.s = pygame.Surface((480, 320))
        self.g, self.m, self.p = (pygame.font.Font(str(POLICE), t) for t in (32, 22, 16))
        self.fb = None
        if not SIMU and os.path.exists("/dev/fb0"):
            lire = lambda n: open(f"/sys/class/graphics/fb0/{n}").read().strip()
            self.taille = tuple(map(int, lire("virtual_size").split(",")))
            self.pas, self.bits = int(lire("stride")), int(lire("bits_per_pixel"))
            self.fb = open("/dev/fb0", "r+b", buffering=0)
            try:      # la console tty1 (donnee par systemd) n'ecrit plus par-dessus l'image
                fcntl.ioctl(0, KDSETMODE, KD_GRAPHICS)
            except OSError as e:
                print("console non reservee :", e, flush=True)
        self.brut, self.pousse = b"", 0
        self.choix, self.avis, self.confirme = 0, "", False
        self.dessins, self.joueurs, self.axe, self.tenus = [], {}, 0, set()
        self.repete, self.extinction = 0, ""       # "", "question" ou "en cours"

    def texte(self, t, police, c, x, y, centre=False, large=440):
        mots, ligne, lignes = t.split(), "", []
        for m in mots:
            if ligne and police.size(ligne + " " + m)[0] > large:
                lignes.append(ligne)
                ligne = m
            else:
                ligne = (ligne + " " + m).strip()
        for l in lignes + [ligne]:
            i = police.render(l, True, c)
            self.s.blit(i, (x - i.get_width() // 2 if centre else x, y))
            y += police.get_linesize()
        return y

    def montrer(self):
        self.fen.blit(self.s, (0, 0))
        pygame.display.flip()
        if self.fb:
            i = pygame.transform.smoothscale(self.s, self.taille)
            masques = (0xF800, 0x7E0, 0x1F, 0) if self.bits == 16 else (0xFF0000, 0xFF00, 0xFF, 0)
            i = i.convert(pygame.Surface(self.taille, 0, self.bits, masques))
            brut, large = i.get_buffer().raw, self.taille[0] * self.bits // 8
            p = i.get_pitch()
            if p != self.pas:
                brut = b"".join(brut[k * p:k * p + large].ljust(self.pas, b"\0") for k in range(self.taille[1]))
            self.brut = brut
            self.pousser()

    def pousser(self):
        """Recopie l'image a l'ecran, et le rallume si le noyau l'a mis en veille."""
        self.pousse = time.time()
        if not self.fb or not self.brut:
            return
        try:
            with open("/sys/class/graphics/fb0/blank") as f:
                veille = f.read().strip()
            if veille not in ("", "0"):
                print("ecran en veille, rallume : blank =", veille, flush=True)
                fcntl.ioctl(self.fb, FBIOBLANK, 0)
        except OSError as e:
            print("veille de l'ecran :", e, flush=True)
        self.fb.seek(0)
        self.fb.write(self.brut)

    def dessiner(self, e):
        s = self.s
        s.fill(NOIR)
        self.texte("Skiagraphe", self.m, CREME, 20, 10)
        t = self.p.render(e.get("temperature", ""), True, GRIS)
        s.blit(t, (460 - t.get_width(), 16))
        for k, c in enumerate((CREME, ROUGE, JAUNE)):
            pygame.draw.rect(s, c, (20, 46 + 3 * k, 440, 3))
        etat, aide = e["etat"], ""
        if self.extinction == "question":
            self.texte("Éteindre le Raspberry ?", self.g, CREME, 240, 120, True)
            aide = "A : éteindre  ·  B : non"
        elif self.extinction:
            self.texte("Extinction...", self.g, CREME, 240, 100, True)
            self.texte("Débranche quand la lumière verte ne clignote plus", self.p, CREME, 240, 160, True)
        elif etat in ("deconnecte", "connexion", "erreur"):
            titre = {"deconnecte": "Prusa non connectée", "connexion": "Connexion...", "erreur": "Arrêté"}[etat]
            y = self.texte(titre, self.g, ROUGE if etat == "erreur" else CREME, 240, 100, True)
            self.texte(e.get("erreur", ""), self.p, CREME, 240, y + 8, True)
            aide = "" if etat == "connexion" else self.avis or "A : connecter  ·  START : éteindre"
        elif etat == "pret":
            haut = max(0, self.choix - 4)
            for k, d in enumerate(self.dessins[haut:haut + 5]):
                r, ici = pygame.Rect(20, 68 + 42 * k, 440, 36), haut + k == self.choix
                if ici:
                    pygame.draw.rect(s, CREME, r, border_radius=8)
                self.texte(nom(d), self.m, NOIR if ici else CREME, 34, r.y + 3)
            aide = self.avis or e.get("message") or "Haut / bas : choisir  ·  A : lancer"
        elif self.confirme:
            self.texte("Arrêter ce dessin ?", self.g, CREME, 240, 120, True)
            aide = "A : arrêter  ·  B : non"
        elif etat == "reglage":
            self.texte(f"Point {e['message']}", self.m, CREME, 240, 72, True)
            self.texte("Descends jusqu'à toucher le papier", self.g, JAUNE, 240, 112, True)
            self.texte(f"Z {e['z']:.1f} mm", self.m, CREME, 240, 218, True)
            aide = "Haut / bas : pointe  ·  A : elle touche  ·  B : arrêter"
        elif etat == "attente":
            self.texte(QUESTIONS.get(e["message"], e["message"]), self.g, JAUNE, 240, 96, True)
            aide = "A : c'est fait  ·  B : arrêter"
        else:
            part = e["fait"] / max(1, e["total"])
            self.texte("En pause" if etat == "pause" else nom(e["fichier"]) if e["fichier"] else "Calibrage", self.m, CREME, 240, 84, True)
            self.texte(f"{part * 100:.0f} %", self.g, JAUNE, 240, 126, True)
            pygame.draw.rect(s, GRIS, (40, 190, 400, 20), 2, 10)
            pygame.draw.rect(s, JAUNE, (40, 190, max(20, int(400 * part)), 20), 0, 10)
            aide = ("A : reprendre" if etat == "pause" else "START : pause") + "  ·  B : arrêter"
        self.texte(aide, self.p, GRIS, 240, 288, True)
        self.montrer()

    def touche(self, t, e):
        etat = e["etat"]
        if t == "URGENCE":
            self.extinction = ""
            appel("urgence", True)
        elif self.extinction:
            if t == "B":
                self.extinction = ""
            elif t == "A" and self.extinction == "question":
                self.extinction = "en cours"
                self.dessiner(e)
                self.avis = eteindre()
                if self.avis:
                    self.extinction = ""
        elif etat in ("deconnecte", "erreur"):
            if t == "A":
                self.avis = ""
                appel("connecter", True)
            elif t == "START":
                self.extinction = "question"
        elif etat == "pret" and self.dessins:
            if t in ("HAUT", "BAS"):
                self.choix = (self.choix + (1 if t == "BAS" else -1)) % len(self.dessins)
                self.avis = ""
            elif t == "A":
                d = self.dessins[self.choix]
                if d == "eteindre":
                    self.avis, self.extinction = "", "question"
                    return
                self.avis = appel(d if d == "calibrer" else "lancer/" + d, True).get("erreur", "")
        elif self.confirme:
            if t in ("A", "B"):
                self.confirme = False
                if t == "A":
                    appel("arreter", True)
        elif etat == "reglage":
            if t in ("HAUT", "BAS"):
                appel("regler/" + ("0.1" if t == "HAUT" else "-0.1"), True)
            elif t == "A":
                appel("continuer", True)
            elif t == "B":
                self.confirme = True
        elif etat in ("dessin", "attente", "pause"):
            if t == "B":
                self.confirme = True
            elif t == "A" and etat != "dessin":
                appel("continuer", True)
            elif t == "START":
                appel("pause" if etat == "dessin" else "continuer", True)

    def evenements(self):
        for v in pygame.event.get():
            if v.type == pygame.QUIT:
                raise SystemExit
            if v.type == pygame.JOYDEVICEADDED:
                j = pygame.joystick.Joystick(v.device_index)
                self.joueurs[j.get_instance_id()] = j
            elif v.type == pygame.JOYBUTTONDOWN and v.button in MANETTE:
                t = MANETTE[v.button]
                self.tenus.add(t)
                yield "URGENCE" if {"SELECT", "START"} <= self.tenus else t
            elif v.type == pygame.JOYBUTTONUP:
                self.tenus.discard(MANETTE.get(v.button))
            elif v.type == pygame.JOYAXISMOTION and v.axis == 1:
                a = round(v.value)
                if a != self.axe and a:
                    yield "BAS" if a > 0 else "HAUT"
                self.axe, self.repete = a, time.time() + 0.5
            elif v.type == pygame.KEYDOWN and v.key in CLAVIER:
                yield CLAVIER[v.key]

    def boucle(self):
        vu, e, avant = 0, {"etat": "deconnecte"}, None
        while True:
            touches = list(self.evenements())
            for t in touches:
                self.touche(t, e)
            if self.axe and e["etat"] == "reglage" and not self.confirme and time.time() > self.repete:
                appel("regler/" + ("-0.5" if self.axe > 0 else "0.5"), True)     # touche maintenue
                self.repete = time.time() + 0.15
            if touches or time.time() - vu > 0.3:
                e, vu = appel("etat"), time.time()
                if e["etat"] == "pret":
                    self.dessins, self.confirme = ["calibrer"] + (appel("dessins") or []) + ["eteindre"], False
                image = (json.dumps(e), self.choix, self.avis, self.confirme, self.extinction, tuple(self.dessins))
                if image != avant:     # rien ne change : on ne redessine pas
                    self.dessiner(e)
                    avant = image
            if time.time() - self.pousse > 1:     # si autre chose a efface l'ecran
                self.pousser()
            time.sleep(0.03)
