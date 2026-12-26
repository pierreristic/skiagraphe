# SPDX-FileCopyrightText: 2026 CameraFabuLab
# SPDX-License-Identifier: GPL-3.0-or-later
"""Photo -> six trames au stylo (SVG en mm) avec duree estimee.
Usage : python3 trames.py photo.jpg dossier_sortie [x y largeur]   (recadrage facultatif, en pixels)"""
import sys, ctypes as C, numpy as np, cv2, math, cairocffi as cairo, os, time
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageCms
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
W,H,S=130.,173.,8; PEN=.4; A=800.; V=50.; VT=100.; JD=.05; SERVO=.25; ZAXIS=.55
ICI=os.path.dirname(os.path.abspath(__file__)); lib=C.CDLL(os.path.join(ICI,'plan.so')); lib.ptime.restype=C.c_double
im=ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB'); OUT=sys.argv[2]
if len(sys.argv)>5: x0,y0,w=map(float,sys.argv[3:6]); im=im.crop((int(x0),int(y0),int(x0+w),int(y0+w*H/W))).resize((650,865),Image.LANCZOS)
else: im=ImageOps.fit(im,(650,865),Image.LANCZOS)
os.makedirs(OUT,exist_ok=True); os.chdir(OUT)
rgb=np.asarray(im).astype(np.float32); g=rgb@np.array([.45,.45,.10],np.float32); g=.6*g+.4*cv2.createCLAHE(1.6,(4,4)).apply(g.astype(np.uint8)); g/=255
g=np.clip(g+.25*(g-cv2.GaussianBlur(g,(0,0),5))+.35*(g-cv2.GaussianBlur(g,(0,0),1.5)),0,1); lo,hi=np.percentile(g,[1.5,95]); L=np.clip((g-lo)/(hi-lo),0,1)
dark=np.clip(1-L**.8,0,.97)
def dk(x,y): return map_coordinates(dark,[np.asarray(y)*5-.5,np.asarray(x)*5-.5],order=1,mode='nearest')
def wave(x,y,pitch):
    "ondule une ligne porteuse selon la densite"
    d=dk(x,y); ds=np.r_[0,np.hypot(np.diff(x),np.diff(y))]; ph=np.cumsum(ds*2*np.pi*(.18+1.02*d)); tx,ty=np.gradient(x),np.gradient(y); n=np.hypot(tx,ty)+1e-9
    a=pitch*.52*np.clip(d*1.35,0,1)*np.sin(ph); return np.c_[x-ty/n*a,y+tx/n*a]
def ondes():
    p=1.15; out=[]
    for r in range(int(H/p)):
        x=np.arange(0,W,.06); x=x if r%2==0 else x[::-1]; out.append(wave(x,np.full_like(x,(r+.5)*p),p))
    return [np.vstack(out)]
def spirale():
    p=1.15; cx,cy=W/2,H*.42; R=math.hypot(max(cx,W-cx),max(cy,H-cy)); th=[0.]; 
    t=np.sqrt(np.arange(0,R*R/p*math.pi*1.0,.06)*4*math.pi/p); r=p*t/(2*math.pi); x,y=cx+r*np.cos(t),cy+r*np.sin(t); q=wave(x,y,p); ok=(x>0)&(x<W)&(y>0)&(y<H); out=[]; i=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0]))
    return [q[a:b] for a,b in zip(i[::2],i[1::2]) if b-a>12]
def hachures():
    out=[]
    for ang,th,p in((45,.17,1.25),(-45,.38,1.25),(0,.58,1.1),(90,.76,1.1)):
        c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang)); R=110; k=0
        for o in np.arange(-R,R,p):
            u=np.arange(-R,R,.15); u=u if k%2==0 else u[::-1]; k+=1; x=W/2+u*c-o*s; y=H/2+u*s+o*c; ok=(x>0)&(x<W)&(y>0)&(y<H); ok[ok]=dk(x[ok],y[ok])>th
            i=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0])); a=i[::2]; b=i[1::2]
            run=[]
            for q,z in zip(a,b):
                if run and q-run[-1][1]<5: run[-1][1]=z
                else: run.append([q,z])
            out+= [np.array([[x[q],y[q]],[x[z-1],y[z-1]]]) for q,z in run if z-q>6]
    return out
def grille(p,ang):
    c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang)); out=[]
    for j in range(-160,160):
        i=np.arange(-160,160)*(1 if j%2 else -1); x=W/2+(i*c-j*s)*p; y=H/2+(i*s+j*c)*p; ok=(x>0)&(x<W)&(y>0)&(y<H); out.append(np.c_[x[ok],y[ok]])
    return np.vstack(out)
def stipple(n,it=45):
    rng=np.random.default_rng(4); gy,gx=np.mgrid[0:dark.shape[0]:2,0:dark.shape[1]:2]; q=np.c_[(gx.ravel()+.5)/5,(gy.ravel()+.5)/5]; wt=(cv2.GaussianBlur(dark.astype(np.float32),(0,0),1)[::2,::2].ravel()**1.5+.004).astype(float)
    p=q[rng.choice(len(q),n,replace=False,p=wt/wt.sum())]+rng.uniform(-.1,.1,(n,2))
    for _ in range(it):
        k=cKDTree(p).query(q,workers=2)[1]; s=np.bincount(k,wt,n); p=np.c_[np.bincount(k,wt*q[:,0],n),np.bincount(k,wt*q[:,1],n)]/np.maximum(s,1e-9)[:,None]*(s>0)[:,None]+p*(s==0)[:,None]
    return p
def tour(p):
    "plus proche voisin puis 2-opt"
    n=len(p); alive=np.ones(n,bool); t=cKDTree(p); o=[int(np.argmin(p.sum(1)))]; alive[o[0]]=False; nb=t.query(p,40)[1]
    for _ in range(n-1):
        c=nb[o[-1]]; c=c[alive[c]]
        if len(c): j=int(c[0])
        else: r=np.flatnonzero(alive); j=int(r[np.argmin(((p[r]-p[o[-1]])**2).sum(1))])
        o.append(j); alive[j]=False
    o=np.array(o,np.int32); q=np.ascontiguousarray(p,np.float64); k=np.ascontiguousarray(nb[:,1:13],np.int32); lib.twoopt(q.ctypes.data_as(C.POINTER(C.c_double)),n,k.ctypes.data_as(C.POINTER(C.c_int)),12,o.ctypes.data_as(C.POINTER(C.c_int)),200); return p[o]
def smooth(p):
    a,b,c,d=p[:-3],p[1:-2],p[2:-1],p[3:]; t=np.linspace(0,1,6,endpoint=False)[None,:,None]; a,b,c,d=[z[:,None] for z in(a,b,c,d)]
    return (.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3)).reshape(-1,2)
def duree(strokes,dots=False):
    ln=C.c_double(0); T=0; tr=0
    if dots: d=np.hypot(*np.diff(strokes,axis=0).T); tr=2*np.minimum(np.sqrt(d/A),1e9).sum(); return 0,len(strokes),tr,.05*len(strokes)
    for s in strokes: a=np.ascontiguousarray(s,np.float64); T+=lib.ptime(a.ctypes.data_as(C.POINTER(C.c_double)),len(a),C.c_double(V),C.c_double(A),C.c_double(JD),C.byref(ln))
    for a,b in zip(strokes,strokes[1:]):
        d=math.dist(a[-1],b[0]); tr+= 2*math.sqrt(d/A) if d<VT*VT/A else d/VT+VT/A
    return ln.value/1000,len(strokes),tr,T
def ctx():
    s=cairo.ImageSurface(cairo.FORMAT_RGB24,int(W*S),int(H*S)); c=cairo.Context(s); c.set_source_rgb(.985,.98,.965); c.paint(); c.scale(S,S); c.set_source_rgba(.07,.19,.62,.9); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(PEN); return s,c
os.makedirs('svg',exist_ok=True); res=[]
def fin(name,label,strokes=None,dots=None,r=None):
    s,c=ctx()
    if dots is not None:
        for (x,y),q in zip(dots,r): c.arc(x,y,q,0,7); c.fill()
        km,n,tr,T=duree(dots,True); body=''.join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{q:.2f}"/>' for (x,y),q in zip(dots,r)); st='fill="#1230a0"'
    else:
        for q in strokes: c.move_to(*q[0]); [c.line_to(*z) for z in q[1:]]; c.stroke()
        km,n,tr,T=duree(strokes); body=''.join('<path d="M'+'L'.join(f'{x:.2f} {y:.2f}' for x,y in q)+'"/>' for q in strokes); st=f'fill="none" stroke="#1230a0" stroke-width="{PEN}" stroke-linecap="round" stroke-linejoin="round"'
    open(f'svg/{name}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}"><g {st}>{body}</g></svg>')
    s.write_to_png(f'{name}.png'); a=(T+tr+n*SERVO)/60; b=(T+tr+n*ZAXIS)/60; res.append((name,label,a)); print(f'{label:24s} trait {km:5.1f} m  levers {n:6d}  servo {a:5.1f} min  axeZ {b:5.1f} min  vmoy {km*1e3/max(T,1):.0f} mm/s')
fin('1-lignes-ondulees','Lignes ondulées',ondes()); fin('2-spirale','Spirale',spirale()); fin('3-hachures','Hachures croisées',hachures())
g1=grille(1.15,45); d=dk(g1[:,0],g1[:,1]); k=d>.05; fin('4-points-variables','Points variables',dots=g1[k],r=.13+.52*np.sqrt(d[k]))
p=tour(stipple(9000)); fin('5-pointillisme','Pointillisme',dots=p,r=np.full(len(p),.3)); fin('6-trait-unique','Trait unique',[smooth(tour(stipple(11000)))])
ww,hh=int(W*S*.7),int(H*S*.7); B=Image.new('RGB',(3*ww+160,2*(hh+100)+40),'white'); dr=ImageDraw.Draw(B); f1=ImageFont.truetype('DejaVuSans.ttf',30)
for i,(n,l,a) in enumerate(res):
    x,y=40+(i%3)*(ww+40),40+(i//3)*(hh+100); B.paste(Image.open(n+'.png').convert('RGB').resize((ww,hh),Image.LANCZOS),(x,y)); dr.text((x,y+hh+16),f'{l}, environ {round(a)} min',fill='#222',font=f1)
B.save('planche.png')
