# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import pathlib
import re
import sys
import threading
import time
import urllib.error
import urllib.request

ICI = pathlib.Path(__file__).parent
sys.path[:0] = [str(ICI), str(ICI.parent)]
from fausse_prusa import FaussePrusa  # noqa: E402
from skia import gcode  # noqa: E402
from skia.moteur import APPUI, LEVEE, POINTS, Moteur  # noqa: E402
from skia.serveur import serveur  # noqa: E402

DESSINS = ICI.parent / "dessins"


def attendre(f, s=20):
    fin = time.time() + s
    while time.time() < fin:
        if f():
            return
        time.sleep(0.01)
    raise AssertionError("trop long")


def pret():
    p = FaussePrusa()
    m = Moteur(p.port)
    m.connecter()
    assert m.etat == "pret", m.erreur
    return p, m


def suivre(m, s=120):
    fin = time.time() + s
    while m.etat not in ("pret", "erreur") and time.time() < fin:
        if m.etat == "attente":
            m.continuer()
        time.sleep(0.01)


PENTE = lambda x, y: 9.0 - 0.018 * (x - 71) + 0.007 * (y - 112)     # inclinaison relevee sur la vraie machine


def calibrer(m, plan=PENTE):
    m.calibrer()
    attendre(lambda: m.message == "cale en place ?")
    m.continuer()
    attendre(lambda: m.message == "retirer la cale")
    m.continuer()
    for i, (x, y) in enumerate(POINTS, 1):
        attendre(lambda: m.etat == "reglage" and m.message.startswith(str(i)))
        while m._cible > plan(x, y) + 0.05:
            m.regler(-0.5 if m._cible > plan(x, y) + 0.6 else -0.1)
        m.continuer()
    attendre(lambda: m.etat != "dessin" and m.etat != "reglage")


def positions(lignes):
    return [tuple(float(v) for v in re.findall(r"[XYZ](-?[\d.]+)", l)[:3]) for l in lignes if re.match(r"G1 X\S+ Y\S+ Z", l)]


def test_calibrage():
    p, m = pret()
    mire = (DESSINS / "2-mire.gcode").read_text()
    try:
        m.lancer("x", mire)
    except gcode.Refus:
        pass
    else:
        raise AssertionError("dessin accepte sans calibrage")
    calibrer(m)
    assert m.etat == "pret" and m.plan, m.resume()
    for x, y in ((11, 32), (131, 192), (11, 192)):
        a, b, c = m.plan
        assert abs(a * x + b * y + c - PENTE(x, y)) < 0.25
    for tour in range(2):                   # deux dessins de suite, sans nouvelle origine
        n = len(p.recu)
        m.lancer("x", mire)
        suivre(m)
        assert m.etat == "pret", m.erreur
        a, b, c = m.plan
        ecarts = {round(z - (a * x + b * y + c), 1) for x, y, z in positions(p.recu[n:])}
        assert ecarts == {-APPUI, LEVEE}, ecarts
    assert sum(l.startswith("G28") for l in p.recu) == 1 and "M84" not in p.recu
    assert not any("M0" in l for l in p.recu)
    try:                                    # l'essai a vide referait une origine, stylo en place
        m.lancer("x", (DESSINS / "1-essai-a-vide.gcode").read_text())
    except gcode.Refus:
        pass
    else:
        raise AssertionError("origine acceptee avec le stylo calibre")
    p.pos.update(X=0.0, Y=0.0, Z=0.0)       # Prusa eteinte puis rallumee
    n = len(p.recu)
    m.lancer("x", mire)
    suivre(m)
    assert m.etat == "erreur" and "calibrage" in m.erreur and not m.plan
    assert not any(l.startswith("G1") for l in p.recu[n:]), "a bouge sans origine"


def test_calibrage_arrete_ou_incline():
    p, m = pret()
    m.calibrer()
    attendre(lambda: m.etat == "attente")
    m.arreter()
    attendre(lambda: m.etat == "pret")
    assert not m.plan and not any(l.startswith("G") for l in p.recu), "a bouge avant la cale"
    calibrer(m, lambda x, y: 12 - 0.05 * (x - 11))
    assert m.etat == "pret" and not m.plan and "incliné" in m.message
    m.calibrer()
    for q in ("cale en place ?", "retirer la cale"):
        attendre(lambda: m.message == q)
        m.continuer()
    attendre(lambda: m.etat == "reglage")
    for _ in range(100):
        m.regler(-0.5)
    assert m._cible == 4.0                  # jamais plus bas
    m.arreter()
    attendre(lambda: m.etat == "pret")
    assert not m.plan and p.pos["Z"] == 40


def test_refus():
    for mauvais in ("M104 S200", "M109 S0", "M140 S60", "M190 S60", "M303 E0", "G80", "G28 W\nG28 W",
                    "G1 X10 E1", "G1 Z5", "G1 X300", "M104 S0 S200", "M104 S0\nM104 S215", "T0", "M500"):
        try:
            gcode.lire("G21\n" + mauvais)
        except gcode.Refus:
            continue
        raise AssertionError("accepte : " + mauvais)


def test_dessins_complets():
    for f in sorted(DESSINS.glob("*.gcode")):
        p, m = pret()
        attendu = gcode.lire(f.read_text())
        if gcode.au_stylo(attendu):
            calibrer(m)
            attendu = gcode.poser(attendu, m.plan, APPUI, LEVEE)
        attendu, p.recu = [l for l in attendu if not l.startswith("M0")], []
        t = time.time()
        m.lancer(f.name, f.read_text())
        suivre(m)
        assert m.etat == "pret", m.erreur
        recu = [l for l in p.recu if l not in ("M105", "M110 N0", "M114")]
        if m.plan:
            assert recu[-3:] == ["G1 Z40 F600", "G1 X10 Y200 F3000", "M400"]
            recu = recu[:-3]
        # M400 ajoute avant chaque question, puis M400 et M84 a la fin
        sans = lambda x: [l for l in x if l not in ("M400", "M84")]
        assert sans(recu) == sans(attendu), "ordre ou lignes perdues"
        assert not any(l.startswith(("M104", "M109", "M140", "M190")) for l in p.recu)
        print(f"  {f.name} : {len(attendu)} commandes, {(time.time() - t) / len(attendu) * 1000:.2f} ms chacune")


def test_chauffe_detectee():
    p, m = pret()
    calibrer(m)
    p.delai = 0.002
    m.lancer("x", (DESSINS / "2-mire.gcode").read_text())
    p.chauffe = 200
    suivre(m)
    assert m.etat == "erreur" and "chauffe" in m.erreur
    assert "M104 S0" in p.recu and "M140 S0" in p.recu


def test_pause_arret_urgence():
    p, m = pret()
    calibrer(m)
    p.delai = 0.003
    m.lancer("x", (DESSINS / "2-mire.gcode").read_text())
    attendre(lambda: m.fait >= 300)
    m.pause()
    attendre(lambda: m.etat == "pause")
    n = m.fait
    time.sleep(0.3)
    assert m.fait == n
    m.continuer()
    attendre(lambda: m.fait > n + 20)
    m.arreter()
    attendre(lambda: m.etat == "pret")
    assert p.recu[-1] == "M400" and p.pos == {"X": 10, "Y": 200, "Z": 40}
    m.lancer("x", (DESSINS / "2-mire.gcode").read_text())
    m.urgence()
    attendre(lambda: p.tue)
    time.sleep(0.3)
    assert m.etat == "erreur" and "urgence" in m.erreur, m.resume()
    p.tue, p.n = False, 0               # comme apres un appui sur reset
    threading.Timer(1.5, p.dire, ["start"]).start()
    m.connecter()
    assert m.etat == "pret", m.erreur
    time.sleep(1.5)
    assert m.etat == "pret", m.erreur   # l'ancien dessin ne revient pas polluer l'etat


def test_api():
    p, m = pret()
    s = serveur(m, 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    b = f"http://127.0.0.1:{s.server_port}/"
    assert json.load(urllib.request.urlopen(b + "etat"))["etat"] == "pret"
    for c in ("lancer/../../etc/passwd", "lancer/rien.gcode"):
        try:
            urllib.request.urlopen(b + c, data=b"")
        except urllib.error.HTTPError as e:
            assert e.code == 409
        else:
            raise AssertionError(c)


if __name__ == "__main__":
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            f()
            print("ok", nom)
