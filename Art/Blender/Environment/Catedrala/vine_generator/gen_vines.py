import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
random.seed(7)
W,H=1024,2048; S=2                      # supersample
w,h=W*S,H*S
col=Image.new("RGBA",(w,h),(0,0,0,0)); hgt=Image.new("L",(w,h),0)
dc=ImageDraw.Draw(col); dh=ImageDraw.Draw(hgt)
BARK_D=(44,36,30); BARK_M=(70,58,47); BARK_L=(104,90,74)
LEAF=[(52,62,36),(60,70,40),(74,64,40),(58,48,32)]
SEGS=[]; THORNS=[]; LEAVES=[]
def seg(p0,p1,r): SEGS.append((p0,p1,r))
def draw_all():
    for k,(c,hv) in enumerate([(BARK_D,90),(BARK_M,170),(BARK_L,235)]):
        f=(1.0,0.70,0.28)[k]
        for p0,p1,r in SEGS:
            rr=r*f
            if rr<0.9: continue
            dc.line([p0,p1],fill=c+(255,),width=max(1,int(rr*2)),joint="curve")
            dh.line([p0,p1],fill=hv,width=max(1,int(rr*2)),joint="curve")
            if rr>2: 
                dc.ellipse([p1[0]-rr+0.5,p1[1]-rr+0.5,p1[0]+rr-0.5,p1[1]+rr-0.5],fill=c+(255,))
                dh.ellipse([p1[0]-rr+0.5,p1[1]-rr+0.5,p1[0]+rr-0.5,p1[1]+rr-0.5],fill=hv)
        if k==0:
            for t in THORNS: _thorn(*t)
    for l in LEAVES: _leaf(*l)
def thorn(p,ang,r): THORNS.append((p,ang,r))
def _thorn(p,ang,r):
    L=r*2.6+6; a1=ang
    tip=(p[0]+math.cos(a1)*L,p[1]+math.sin(a1)*L)
    b1=(p[0]+math.cos(a1+1.57)*r*0.8,p[1]+math.sin(a1+1.57)*r*0.8)
    b2=(p[0]+math.cos(a1-1.57)*r*0.8,p[1]+math.sin(a1-1.57)*r*0.8)
    dc.polygon([b1,tip,b2],fill=BARK_D+(255,)); dh.polygon([b1,tip,b2],fill=140)
def leaf(p,ang,size): LEAVES.append((p,ang,size))
def _leaf(p,ang,size):
    c=random.choice(LEAF); L=size; Wd=size*0.45
    pts=[]
    for i in range(14):
        t=i/13; x=t*L; y=math.sin(t*math.pi)*Wd*(1-0.3*t)
        pts.append((x,y))
    pts+= [(x,-y) for x,y in reversed(pts)]
    ca,sa=math.cos(ang),math.sin(ang)
    P=[(p[0]+x*ca-y*sa,p[1]+x*sa+y*ca) for x,y in pts]
    dc.polygon(P,fill=c+(255,)); dh.polygon(P,fill=120)
    dc.line([P[0],(p[0]+L*ca,p[1]+L*sa)],fill=(c[0]+18,c[1]+18,c[2]+10,255),width=2)
def grow(x,y,ang,r,length,depth):
    steps=int(length/10)
    wob=random.uniform(0,6.28); thorn_side=1
    for i in range(steps):
        t=i/max(1,steps-1)
        ang+= 0.09*math.sin(wob+i*0.21)+random.uniform(-0.05,0.05)
        ang+= (-math.pi/2-ang)*0.012               # keep climbing upward
        rr=r*(1-0.75*t)
        nx,ny=x+math.cos(ang)*10,y+math.sin(ang)*10
        if not (-50<nx<w+50 and -50<ny<h+50): break
        seg((x,y),(nx,ny),rr)
        if i%7==0 and rr>3:
            thorn((nx,ny),ang+thorn_side*random.uniform(0.7,1.2),rr*0.55); thorn_side*=-1
        if depth<3 and i>4 and random.random()<(0.028 if depth==0 else 0.016):
            side=random.choice((-1,1))
            grow(nx,ny,ang+side*random.uniform(0.55,1.1),rr*0.62,length*random.uniform(0.25,0.5),depth+1)
        if depth>=1 and random.random()<0.025 and rr<9:
            leaf((nx,ny),ang+random.choice((-1,1))*random.uniform(0.6,1.4),random.uniform(26,46))
        x,y=nx,ny
# three main stems from the bottom
for x0,a in ((w*0.30,-1.45),(w*0.55,-1.62),(w*0.78,-1.75)):
    grow(x0,h+20,a,random.uniform(20,26),h*random.uniform(0.85,1.05),0)
# a couple of low creeping runners
grow(w*0.05,h*0.93,-0.35,12,w*0.6,1); grow(w*0.95,h*0.88,-2.7,11,w*0.5,1)
draw_all()
col=col.resize((W,H),Image.LANCZOS); hgt=hgt.resize((W,H),Image.LANCZOS)
a=np.array(col)[...,3]
# normal map from a softened height field (OpenGL: +Y up)
hf=np.array(hgt.filter(ImageFilter.GaussianBlur(2.2)),dtype=np.float32)/255.0
gy,gx=np.gradient(hf); k=6.0
n=np.dstack((-gx*k,gy*k,np.ones_like(hf))); n/=np.linalg.norm(n,axis=2,keepdims=True)
nm=((n*0.5+0.5)*255).astype(np.uint8)
nm[a<8]=(128,128,255)
rough=np.full((H,W),222,np.uint8); rough[np.array(hgt)>200]=200
out=sys.argv[1]
col.save(out+"/Vines_Color.png"); Image.fromarray(nm).save(out+"/Vines_NormalGL.png"); Image.fromarray(rough).save(out+"/Vines_Roughness.png")
prev=Image.new("RGBA",(W,H),(150,148,144,255)); prev.alpha_composite(col); prev.convert("RGB").resize((512,1024)).save(out+"/_preview_vines.png")
print("coverage",round(float((a>128).mean()),3))
