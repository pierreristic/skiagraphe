# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Porte-stylo MUJI 10 mm pour tete Prusa MK3S. Repere : X droite, Y arriere, Z haut, origine = pointe de buse.

Parametres utiles : PEN (alesage du stylo), BORE-TUBE (jeu de coulissement), FACE (30,12 + epaisseur du ventilateur).
Usage : python3 porte_stylo.py
"""
import cadquery as cq, numpy as np, math
import os,sys
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'stl'); os.makedirs(OUT,exist_ok=True); os.chdir(OUT)
# Facultatif : dossier Printed-Parts/STEP du depot prusa3d/Original-Prusa-i3 (branche MK3S), pour le controle des collisions.
R=os.path.join(os.environ.get('PRUSA_STEP',''),'')
S=lambda cy,cz:(cz-35,cy+72.9)                                   # repere piece Prusa -> machine
def pt(s,e): cy=-.743*s+.669*e; cz=-.669*s-.743*e; return S(cy,cz)
FAN=15.0; FACE=30.12+FAN; EL,ET=-45.48,-7.69; XL,XT=37.25,-5.25; PX,PY=54.,-22.; ZB=3.5; ZT=45.; BORE=15.3; TUBE=15.0; PEN=10.3
y,z=pt(FACE,EL); pl=cq.Plane(origin=(XL,y,z),xDir=(1,0,0),normal=(0,-.669,-.743)); tx,te=XT-XL,ET-EL; ang=math.degrees(math.atan2(te,tx)); L=math.hypot(tx,te)
box=lambda x0,x1,y0,y1,z0,z1: cq.Workplane().box(x1-x0,y1-y0,z1-z0,centered=False).translate((x0,y0,z0))
bar=cq.Workplane(pl).workplane(offset=1).center(tx/2,te/2).transformed(rotate=(0,0,ang)).slot2D(L+12,12).extrude(4)
pads=cq.Workplane(pl).pushPoints([(0,0),(tx,te)]).circle(4.6).extrude(1.2)
slab=cq.Workplane(pl).workplane(offset=1).center(4.2,4).rect(17.2,20).extrude(5.5)
def yz(s,e): a=pt(s,e); return a
poly=[(PY,ZB),(PY,41),(PY-8,41),yz(FACE+6.5,EL+14),yz(FACE+6.5,EL-6),(PY-9,ZB)]
from shapely.geometry import MultiPoint
hull=list(MultiPoint(poly).convex_hull.exterior.coords)[:-1]
web=cq.Workplane('YZ').polyline(hull).close().extrude(6.6).translate((43.4,0,0))
sl=cq.Workplane().circle(BORE/2+2.8).extrude(ZT-ZB).translate((PX,PY,ZB))
for k in(1,-1): sl=sl.union(box(PX-2.5,PX+2.5,PY+(k*9 if k>0 else -16),PY+(16 if k>0 else -9),ZB,ZB+9))
br=bar.union(pads).union(slab).union(web).union(sl)
br=br.cut(cq.Workplane().circle(BORE/2).extrude(80).translate((PX,PY,-10))).cut(box(PX-BORE/2-1.5,PX,PY-1.8,PY+1.8,-10,80))
for k in(1,-1): br=br.cut(box(PX-3,PX+3,PY+k*13-1.4,PY+k*13+1.4,ZB-1,ZB+3))       # gorge de l'elastique
br=br.cut(cq.Workplane(pl).workplane(offset=-2).circle(1.75).extrude(20)).cut(cq.Workplane(pl).workplane(offset=2.6).circle(3.3).extrude(20))
br=br.cut(cq.Workplane(pl).workplane(offset=-2).center(tx,te).transformed(rotate=(0,0,ang)).slot2D(5.5,3.5).extrude(20))
br=br.cut(box(-50,100,-120,60,-60,ZB)); br=br.cut(cq.Workplane().circle(BORE/2+1).workplane(offset=1.2).circle(BORE/2).loft().translate((PX,PY,ZB)))
# coulisseau (assemble : le collier repose sur le manchon)
CH=13.; low=ZB
ca=cq.Workplane().circle(TUBE/2).extrude(ZT+CH-low).translate((PX,PY,low)).union(cq.Workplane().circle(10.8).extrude(CH).translate((PX,PY,ZT))).union(box(PX-TUBE/2-1.2,PX,PY-1.5,PY+1.5,low+1,ZT+1)).union(box(PX,PX+18,PY-6.5,PY+6.5,ZT,ZT+CH))
for k in(1,-1): ca=ca.union(box(PX-2.5,PX+2.5,PY+(k*8 if k>0 else -16),PY+(16 if k>0 else -8),ZT,ZT+CH)).cut(box(PX-3,PX+3,PY+k*13-1.4,PY+k*13+1.4,ZT+CH-3,ZT+CH+1))
ca=ca.cut(cq.Workplane().circle(PEN/2).extrude(120).translate((PX,PY,-20))).cut(box(PX,PX+30,PY-1.1,PY+1.1,ZT-6,ZT+CH+1))
hx,hz=PX+13.6,ZT+CH/2; ca=ca.cut(cq.Workplane('XZ').center(hx,hz).circle(1.7).extrude(60,both=True)).cut(cq.Workplane('XZ',origin=(0,PY+6.5,0)).center(hx,hz).polygon(6,6.5).extrude(2.6)).cut(cq.Workplane('XZ',origin=(0,PY-6.5+1.5,0)).center(hx,hz).circle(3.2).extrude(5))
ca=ca.cut(cq.Workplane().circle(PEN/2+.8).workplane(offset=1).circle(PEN/2).loft().translate((PX,PY,low)))
import trimesh
def ex(w,n):
    cq.exporters.export(w,n,tolerance=.02,angularTolerance=.12); m=trimesh.load(n); m.merge_vertices(); print(n,'etanche',m.is_watertight,'corps',m.body_count,'dim',np.round(m.extents,1),'cm3',round(m.volume/1000,1)); return m
P=br.translate((0,0,-ZB)); C_=ca.rotate((PX,PY,0),(PX+1,PY,0),180); C_=C_.translate((0,0,-C_.val().BoundingBox().zmin))
c=lambda w:(lambda b:w.translate((-b.center.x,-b.center.y,0)))(w.val().BoundingBox())
a=ex(c(P),'support-ventilateur.stl'); b=ex(c(C_),'coulisseau-10mm.stl')
a.apply_translation(-a.bounds[0]); b.apply_translation(-b.bounds[0]); b.apply_translation([a.extents[0]+12,(a.extents[1]-b.extents[1])/2,0]); trimesh.util.concatenate([a,b]).export('porte-stylo-MUJI-MK3S.stl')
if os.environ.get('PRUSA_STEP'):
    # --- controle des collisions avec les pieces Prusa
    def prusa(n,f): 
        s=cq.importers.importStep(R+n+'.stp').val(); return cq.Workplane(s.transformGeometry(cq.Matrix(f)))
    cover=prusa('extruder-cover',[[-1,0,0,-28.25],[0,0,1,-35],[0,1,0,72.9]])   # rotation pure ? controle ci-dessous
    sup=prusa('print-fan-support',[[0,0,-1,2.75],[-1,0,0,12.5-63.65-35],[0,1,0,72.9-22.8]])
    fan=cq.Workplane(pl).workplane(offset=-15).center(tx/2,te/2).rect(51,47).extrude(15).edges('|Z').fillet(.1) if 0 else cq.Workplane(pl).workplane(offset=-15).center(tx/2,te/2).rect(51,47).extrude(15)
    fan=fan.cut(cq.Workplane(pl).workplane(offset=-4).center(tx/2,te/2).circle(16).extrude(10)); motor=box(-4.25-21.2,-4.25+21.2,-70,-23,72.9-31.05+36.5-21.2,72.9-31.05+36.5+21.2)
    penz=ZB; pen=cq.Workplane().circle(5).extrude(125).translate((PX,PY,5)).union(cq.Workplane().circle(.4).workplane(offset=15).circle(5).loft().translate((PX,PY,-10)))
    noz=cq.Workplane().circle(.6).workplane(offset=5).circle(4).loft().union(cq.Workplane().circle(11).extrude(43).translate((0,0,19)))
    V=lambda a,b: round(a.intersect(b).val().Volume() if a.intersect(b).vals() else 0,2)
    for n,a in(('support',br),('coulisseau',ca)):
        b=a.val().BoundingBox(); print(n,'solides',a.solids().size(),'valide',a.val().isValid(),'vol cm3',round(a.val().Volume()/1000,1),'dim',[round(v,1) for v in(b.xlen,b.ylen,b.zlen)],'zmin',round(b.zmin,2),{k:V(a,o) for k,o in dict(cover=cover,sup=sup,fan=fan,motor=motor,pen=pen,noz=noz).items()})
    print('support/coulisseau',V(br,ca),'haut de course 4mm',V(br,ca.translate((0,0,4))),'det cover',np.linalg.det([[-1,0,0],[0,0,1],[0,1,0]]),'cover/sup',V(cover,sup),'fan/cover',V(fan,cover),'fan/sup',V(fan,sup))
