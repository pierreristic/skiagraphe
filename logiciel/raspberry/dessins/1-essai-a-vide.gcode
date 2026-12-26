; Essai a vide, SANS stylo
; MK3S firmware d'origine, sans chauffe, sans extrusion
M107
M104 S0
M140 S0
G21
G90
M84 S0 ; moteurs maintenus pendant les pauses
M204 P800 T800
M117 mise a l'origine
M0 stylo retire ?
G28 W ; origine sans palpage du plateau
G1 Z30 F600
G1 X11.00 Y32.00 F4800
G1 Z30.00 F480
G1 X131.00 Y32.00 F2400
G1 X131.00 Y192.00
G1 X11.00 Y192.00
G1 X11.00 Y32.00
G1 Z30.00 F480
G1 X11.00 Y32.00 F4800
G1 Z30.00 F480
G1 X131.00 Y192.00 F3600
G1 Z30.00 F480
G1 X10 Y200 F3000
M84 S60
M84
