# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Petit serveur local entre le moteur et les interfaces (ecran aujourd'hui, telephone demain)."""
import json
import pathlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .gcode import Refus

DESSINS = pathlib.Path(__file__).parent.parent / "dessins"


def serveur(moteur, port=8070, dossier=DESSINS):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _rend(self, code, objet):
            b = json.dumps(objet).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/etat":
                self._rend(200, moteur.resume())
            elif self.path == "/dessins":
                self._rend(200, sorted(p.name for p in dossier.glob("*.gcode")))
            else:
                self._rend(404, {"erreur": "inconnu"})

        def do_POST(self):
            action, _, nom = self.path.strip("/").partition("/")
            try:
                if action == "lancer":
                    if nom not in {p.name for p in dossier.glob("*.gcode")}:
                        raise Refus("dessin inconnu")
                    moteur.lancer(nom, (dossier / nom).read_text())
                elif action == "connecter":
                    threading.Thread(target=moteur.connecter, daemon=True).start()
                elif action == "calibrer":
                    moteur.calibrer()
                elif action == "regler" and nom in ("0.1", "-0.1", "0.5", "-0.5"):
                    moteur.regler(float(nom))
                elif action in ("continuer", "pause", "arreter", "urgence"):
                    getattr(moteur, action)()
                else:
                    return self._rend(404, {"erreur": "inconnu"})
                self._rend(200, {"ok": True})
            except Refus as e:
                self._rend(409, {"erreur": str(e)})

    # 127.0.0.1 : rien n'est visible du reseau tant qu'il n'y a pas de mot de passe
    return ThreadingHTTPServer(("127.0.0.1", port), H)
