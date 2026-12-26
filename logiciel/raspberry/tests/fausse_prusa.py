# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Fausse Prusa sur un port serie virtuel : verifie numeros et sommes, perd une ligne sur 500."""
import os
import pty
import re
import threading
import time
import tty


class FaussePrusa:
    def __init__(self, delai=0.0):
        self.fd, esclave = pty.openpty()
        tty.setraw(self.fd)
        tty.setraw(esclave)
        self.port, self.recu, self.delai = os.ttyname(esclave), [], delai
        self.chauffe, self.tue, self.n, self.compte = 0, False, 0, 0
        self.pos = {"X": 0.0, "Y": 0.0, "Z": 0.0}
        threading.Thread(target=self._vivre, daemon=True).start()

    def dire(self, t):
        os.write(self.fd, (t + "\n").encode())

    def _vivre(self):
        time.sleep(0.3)
        self.dire("start")
        reste = b""
        while True:
            reste += os.read(self.fd, 4096)
            while b"\n" in reste:
                l, reste = reste.split(b"\n", 1)
                if l.strip() and not self.tue:
                    self._ligne(l.decode())

    def _ligne(self, l):
        self.compte += 1
        if l == "M112":
            self.tue = True
            return
        m = re.fullmatch(r"N(\d+) (.*)\*(\d+)", l)
        if m:
            somme = 0
            for c in l[:l.rindex("*")].encode():
                somme ^= c
            if somme != int(m[3]) or int(m[1]) != self.n + 1 or self.compte % 500 == 0:
                self.dire(f"Error:checksum mismatch, Last Line: {self.n}")
                self.dire(f"Resend: {self.n + 1}")
                self.dire("ok")
                return
            self.n, l = int(m[1]), m[2]
        elif l == "M110 N0":
            self.n = 0
        time.sleep(self.delai)
        self.recu.append(l)
        if l.startswith("G1"):
            self.pos.update({a: float(v) for a, v in re.findall(r"([XYZ])(-?[\d.]+)", l)})
        if l == "M114":
            x, y, z = self.pos.values()
            self.dire(f"X:{x:.2f} Y:{y:.2f} Z:{z:.2f} E:0.00 Count X: {x:.2f} Y:{y:.2f} Z:{z:.2f} E:0.00")
        self.dire(f"ok T:21.3 /{self.chauffe}.0 B:20.9 /0.0 T0:21.3 /{self.chauffe}.0 @:0 B@:0" if l == "M105" else "ok")
