#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# A lancer sur le Raspberry (Raspberry Pi OS Lite 64 bits) : ./deploiement/installer.sh
set -e
cd "$(dirname "$0")/.."
ICI=$(pwd); MOI=$(id -un)
[ "$MOI" = root ] && { echo "Lance ce script sans sudo."; exit 1; }
[ "$(hostname)" = corto ] && { echo "Ce Raspberry est celui du bar Corto : utilise une autre carte SD."; exit 1; }
sudo apt-get update
sudo apt-get install -y python3-pygame python3-serial
sudo usermod -aG dialout,video,input "$MOI"
# Kuman 3,5" HDMI : 480x320 donne « no signal », 720x480 fonctionne (releve sur le projet Corto)
C=/boot/firmware/cmdline.txt
if ! grep -q "video=HDMI-A-1" $C; then
  sudo cp $C $C.avant-skiagraphe
  sudo sed -i '1 s/$/ video=HDMI-A-1:720x480@60 vt.global_cursor_default=0 consoleblank=0/' $C
fi
# La manette peut eteindre le Raspberry : cette commande seulement, sans mot de passe
R=$(mktemp)
echo "$MOI ALL=(root) NOPASSWD: /usr/bin/systemctl poweroff" > "$R"
sudo visudo -cqf "$R"
sudo install -m 0440 -o root -g root "$R" /etc/sudoers.d/skiagraphe-eteindre
rm -f "$R"
for s in moteur ecran; do
  sed "s|UTILISATEUR|$MOI|; s|DOSSIER|$ICI|" deploiement/skiagraphe-$s.service | sudo tee /etc/systemd/system/skiagraphe-$s.service >/dev/null
done
sudo systemctl daemon-reload
sudo systemctl disable getty@tty1 || true
sudo systemctl enable skiagraphe-moteur skiagraphe-ecran
echo "Installe. Redemarre avec : sudo reboot"
