# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""G-code pour MK3S, firmware Prusa d'origine, sans chauffe.
Usage : python3 generer.py dossier_sortie [trace.svg]   (SVG a un seul trait, par ex. 1-lignes-ondulees.svg)

OX, OY : a ajouter a la position voulue du stylo pour obtenir celle de la buse (porte-stylo de ce depot)."""
import os,sys
ICI=os.path.dirname(os.path.abspath(__file__)); SVG=os.path.abspath(sys.argv[2]) if len(sys.argv)>2 else None; os.makedirs(sys.argv[1],exist_ok=True); os.chdir(sys.argv[1])
import re,math,ctypes as C,numpy as np,cv2,cairocffi as cairo
OX,OY=-54.,22.; TOUCH,DOWN,UP=10.,9.5,14.; X0,Y0,W,H=65.,10.,120.,160.
def head(t,pen): 
    s=f"; {t}\n; MK3S firmware d'origine, sans chauffe, sans extrusion\nM107\nM104 S0\nM140 S0\nG21\nG90\nM84 S0 ; moteurs maintenus pendant les pauses\nM204 P800 T800\nM117 mise a l'origine\nM0 stylo retire ?\nG28 W ; origine sans palpage du plateau\nG1 Z30 F600\n"
    if pen: s+=f"G1 X{X0+W/2+OX:.2f} Y{Y0+H/2+OY:.2f} F3000\nG1 Z{TOUCH:.2f} F600\nM400\nM0 inserer le stylo\nM0 pointe au papier ?\nG1 Z{UP:.2f} F600\nM117 dessin en cours\n"
    return s
END="G1 Z40 F600\nM400\nM0 retirer le stylo\nG1 X10 Y200 F3000\nM84 S60\nM84\n"
def path(p,f,up=UP,down=DOWN):
    q=[(x+X0+OX,y+Y0+OY) for x,y in p]; o=[f"G1 X{q[0][0]:.2f} Y{q[0][1]:.2f} F4800",f"G1 Z{down:.2f} F480"]+[f"G1 X{x:.2f} Y{y:.2f}"+(f" F{f*60:.0f}" if i==0 else "") for i,(x,y) in enumerate(q[1:])]+[f"G1 Z{up:.2f} F480"]
    return "\n".join(o)+"\n"
cadre=[(0,0),(W,0),(W,H),(0,H),(0,0)]
open('1-essai-a-vide.gcode','w').write(head('Essai a vide, SANS stylo',0)+path(cadre,40,30,30)+path([(0,0),(W,H)],60,30,30)+"G1 X10 Y200 F3000\nM84 S60\nM84\n")
g=head('Mire de reglage',1); 
for c in ((0,0),(W,0),(W,H),(0,H)):
    sx,sy=(1 if c[0]==0 else -1),(1 if c[1]==0 else -1); g+=path([(c[0]+6*sx,c[1]),c,(c[0],c[1]+6*sy)],25)
g+=path([(10,120),(50,120),(50,160-.0),(10,160),(10,120)],25)
g+=path([(90+20*math.cos(a),140+20*math.sin(a)) for a in np.linspace(0,2*math.pi,73)],25)
g+=path([(20,130),(40,150)],25)+path([(20,150),(40,130)],25)
for i,v in enumerate((15,25,35,45,60)):
    y=18+i*16; g+=path([(x,y+2.2*math.sin(x*2*math.pi/(6-4.6*x/W))) for x in np.arange(5,115,.15)],v)
for i in range(12): g+=path([(5+i*.5+i*i*.28,100),(5+i*.5+i*i*.28,112)],25)
for i in range(12): g+=path([(60,100+i),(115,100+i)][::1 if i%2 else -1],35)
open('2-mire.gcode','w').write(g+END)
if SVG:
    s=open(SVG).read(); p=np.array([[float(v) for v in q.split()] for q in re.search(r'd="M([^"]+)"',s)[1].split('L')])
    k=W/130; p=np.c_[p[:,0]*k,(173-p[:,1])*k]; n0=len(p); p=cv2.approxPolyDP(p.astype(np.float32).reshape(-1,1,2),.03,False).reshape(-1,2); p=np.clip(p,0,[W,H]); print('points',n0,'->',len(p))
    open('3-dessin.gcode','w').write(head('Dessin',1)+path(p,35)+END)
lib=C.CDLL(os.path.join(ICI,'..','trames','plan.so')); lib.ptime.restype=C.c_double
for n in ['1-essai-a-vide','2-mire']+(['3-dessin'] if SVG else []):
    P=[0,0,0]; F=0; T=0; dr=[]; cu=[]; lo=[9e9]*3; hi=[-9e9]*3; homed=False
    for l in open(n+'.gcode'):
        c=l.split(';')[0].strip()
        if not c: continue
        if c.startswith('G28'): homed=True; assert c=='G28 W'; continue
        if c.startswith('M0'): assert 'P' not in c and 'S' not in c and len(c)<=23,c
        assert not re.match(r'M1(04|09|40|90) S[1-9]',c)
        if c.startswith('G1'):
            assert homed and 'E' not in c; Q=P[:]; 
            for a,v in re.findall(r'([XYZF])([-\d.]+)',c):
                if a=='F': F=float(v)/60
                else: Q['XYZ'.index(a)]=float(v)
            for i in range(3):
                if 'XYZ'[i] in c: lo[i]=min(lo[i],Q[i]); hi[i]=max(hi[i],Q[i])
            if Q[2]!=P[2]:
                T+=abs(Q[2]-P[2])/F+.08
                if len(cu)>1: dr.append((np.array(cu),F0))
                cu=[Q[:2]] if Q[2]<=DOWN else []
            elif Q[2]<=DOWN: cu.append(Q[:2]); F0=F
            else: T+=math.dist(P[:2],Q[:2])/F+F/800
            P=Q
    ln=C.c_double(0)
    for q,f in dr: a=np.ascontiguousarray(q,np.float64); T+=lib.ptime(a.ctypes.data_as(C.POINTER(C.c_double)),len(a),C.c_double(f),C.c_double(800.),C.c_double(.05),C.byref(ln))
    print(n,'min',np.round(lo,1),'max',np.round(hi,1),f'trait {ln.value/1000:.1f} m, {T/60:.1f} min')
    assert lo[0]>=0 and hi[0]<=250 and lo[1]>=0 and hi[1]<=210 and lo[2]>=DOWN
    if dr:
        S=8; s=cairo.ImageSurface(cairo.FORMAT_RGB24,148*S,190*S); c=cairo.Context(s); c.set_source_rgb(.985,.98,.965); c.paint(); c.scale(S,S); c.set_source_rgb(.07,.17,.55); c.set_line_width(.4); c.set_line_cap(1); c.set_line_join(1)
        for q,_ in dr:
            c.new_path(); [c.line_to(x-OX-X0+14,175-(y-OY-Y0)) for x,y in q]; c.stroke()
        s.write_to_png(n+'.png')
