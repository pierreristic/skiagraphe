# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""python3 -m skia moteur | ecran | verifier fichier.gcode"""
import sys

mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode == "moteur":
    from .moteur import Moteur
    from .serveur import serveur
    serveur(Moteur(sys.argv[2] if len(sys.argv) > 2 else None)).serve_forever()
elif mode == "ecran":
    from .ecran import Ecran
    Ecran().boucle()
elif mode == "verifier" and len(sys.argv) > 2:
    from . import gcode
    try:
        print("Bon pour la machine :", len(gcode.lire(open(sys.argv[2]).read())), "commandes")
    except gcode.Refus as e:
        sys.exit(f"REFUSE, {e}")
else:
    sys.exit(__doc__)
