"""CléAvenir · espace établissement · 60 s, 1920x1080, 25 i/s (Skia).
python film.py stills 1,2.5,...   |  python film.py seg I0 I1 out.mp4  | python film.py cover out.png
"""
import sys, math, json, subprocess as sp, functools
import numpy as np, skia as sk, cv2
W,H,FPS,D=1920,1080,25,82
T1,DEC2=58.5,22.0  # plan « données protégées » : la fin d'origine (51,75 s) est décalée de 22 s
T0,DEC=31.0,7.0   # plan « CV, offres » inséré à 31 s : le reste de la chronologie d'origine est décalé de 7 s
A='assets/'; C=A+'captures/'
INDIGO,GREEN,NAVY,WHITE,GRAY=0xFF4F46E5,0xFF1DD1A1,0xFF0F172A,0xFFFFFFFF,0xFF64748B
def al(c,a): return (int(max(0,min(1,a))*(c>>24))<<24)|(c&0xFFFFFF)
def ph(t,a,b): return min(1,max(0,(t-a)/(b-a)))
def eo(x): return 1-(1-x)**4
def eio(x): return x*x*x*(x*(6*x-15)+10)
def back(x,s=1.5): return 1+(s+1)*(x-1)**3+s*(x-1)**2 if x>0 else 0
def lerp(a,b,x): return a+(b-a)*x
def mixc(a,b,x): return 0xFF000000|sum(int(lerp((a>>s)&255,(b>>s)&255,x))<<s for s in(0,8,16))
_tf={}
def font(size,wt=600,f='Outfit'):
    if (f,wt) not in _tf:
        b=sk.Typeface.MakeFromFile(A+f+'.ttf')
        ax=[(0x77676874,wt)]+([(0x6F70737A,28)] if f=='Inter' else [])
        co=sk.FontArguments.VariationPosition.Coordinates([sk.FontArguments.VariationPosition.Coordinate(a,v) for a,v in ax])
        fa=sk.FontArguments(); fa.setVariationDesignPosition(sk.FontArguments.VariationPosition(co)); _tf[f,wt]=b.makeClone(fa)
    q=sk.Font(_tf[f,wt],size); q.setSubpixel(True); q.setEdging(sk.Font.Edging.kAntiAlias); q.setHinting(sk.FontHinting.kNone); return q
def tw(s,size,wt=600,f='Outfit'): return font(size,wt,f).measureText(s)
def text(c,s,x,y,size,wt=600,col=NAVY,a=1,al_='l',f='Outfit',shader=None,blur=0):
    if a<=.004: return
    q=font(size,wt,f); w=q.measureText(s); x-= {'l':0,'c':w/2,'r':w}[al_]
    p=sk.Paint(AntiAlias=True,Color=al(col,a))
    if shader: p.setShader(shader); p.setAlphaf(a)
    if blur: p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,blur))
    c.drawString(s,x,y,q,p)
@functools.lru_cache(None)
def img(f): return sk.Image.open(f).withDefaultMipmaps()
SO=sk.SamplingOptions(sk.FilterMode.kLinear,sk.MipmapMode.kLinear)
SC=sk.SamplingOptions(sk.CubicResampler.Mitchell())
def draw(c,im,src,dst,a=1,rad=0,sharp=False):
    if a<=.004: return
    s=sk.Rect.MakeXYWH(*src); d=sk.Rect.MakeXYWH(*dst); c.save()
    if rad: c.clipRRect(sk.RRect.MakeRectXY(d,rad,rad),True)
    c.drawImageRect(im,s,d,SC if dst[2]>src[2] else SO,sk.Paint(Alphaf=a,AntiAlias=True)); c.restore()
def rr(c,x,y,w,h,r,col,a=1,stroke=0):
    p=sk.Paint(AntiAlias=True,Color=al(col,a))
    if stroke: p.setStyle(sk.Paint.kStroke_Style); p.setStrokeWidth(stroke)
    c.drawRoundRect(sk.Rect.MakeXYWH(x,y,w,h),r,r,p)
def shadow(c,x,y,w,h,r,a=.22,s=36,dy=22,col=0xFF1E1B4B):
    c.drawRoundRect(sk.Rect.MakeXYWH(x,y+dy,w,h),r,r,sk.Paint(AntiAlias=True,Color=al(col,a),MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,s)))
def disk(c,x,y,r,col,a=1): c.drawCircle(x,y,r,sk.Paint(AntiAlias=True,Color=al(col,a)))
def ring(c,x,y,r,col,a,w): c.drawCircle(x,y,r,sk.Paint(AntiAlias=True,Color=al(col,a),Style=sk.Paint.kStroke_Style,StrokeWidth=w))
def light(c,t,a=1):
    """fond blanc très légèrement teinté, halos lents"""
    c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=al(0xFFFFFFFF,a)))
    for x,y,r,col,k in((300+60*math.sin(t*.5),160,720,0xFFE0E7FF,.95),(1640+50*math.cos(t*.45),900,760,0xFFD5F7EC,.8),(1500,60+40*math.sin(t*.6),520,0xFFEDE9FE,.8)):
        c.drawCircle(x,y,r,sk.Paint(Shader=sk.GradientShader.MakeRadial((x,y),r,[al(col,k*a),al(col,0)])))
@functools.lru_cache(12)
def frame(d,i): return sk.Image.open(f'build/clips/{d}/{i:04d}.jpg')
def clip(c,d,i,n,z=1,a=1,ox=0):
    i=min(n,max(1,int(i)));im=frame(d,i);w,h=W*z,H*z
    c.drawImageRect(im,sk.Rect.MakeWH(im.width(),im.height()),sk.Rect.MakeXYWH((W-w)/2+ox,(H-h)/2,w,h),SO,sk.Paint(Alphaf=a))
def shade(c,cols,pos): c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Shader=sk.GradientShader.MakeLinear([(0,0),(0,H)],cols,pos)))
def cleo(c,n,cx,by,h,rot=0,a=1,sq=1):
    im=img(A+f'cleo-{n}.png'); w=h*im.width()/im.height(); c.save(); c.translate(cx,by); c.rotate(rot); c.scale(1,sq)
    draw(c,im,(0,0,im.width(),im.height()),(-w/2,-h,w,h),a); c.restore()
# ---- logo (géométrie du SVG officiel, 512)
BR=[((256,430),(256,180)),((256,330),(150,240)),((256,280),(380,200)),((256,230),(200,130)),((256,180),(350,100))]
ND=[(256,430,45,0xFFFF5563),(150,240,40,0xFF1DD1A1),(380,200,40,0xFF1DD1A1),(200,130,40,0xFF2ED573),(350,100,40,0xFF2ED573)]
def logo(c,cx,cy,s,grow=1,nodes=1,a=1):
    k=s/512; c.save(); c.translate(cx-s/2,cy-s/2); c.scale(k,k)
    p=sk.Paint(AntiAlias=True,Style=sk.Paint.kStroke_Style,StrokeWidth=40,StrokeCap=sk.Paint.kRound_Cap,Shader=sk.GradientShader.MakeLinear([(256,450),(256,100)],[0xFFFF4757,0xFFA020F0]),Alphaf=a)
    for j,(q,r) in enumerate(BR):
        g=eo(ph(grow,j*.13,j*.13+.45))
        if g>.01: c.drawLine(q[0],q[1],lerp(q[0],r[0],g),lerp(q[1],r[1],g),p)
    if nodes>0:
        for x,y,r,col in ND: disk(c,x,y,r*nodes,col,a)
    c.restore()
def wordmark(c,cx,y,size,a=1,white=False,al_='c'):
    w1,w2=tw('Clé',size,700),tw('Avenir',size,700); x=cx-(w1+w2)/2 if al_=='c' else cx
    text(c,'Clé',x,y,size,700,WHITE if white else INDIGO,a); text(c,'Avenir',x+w1,y,size,700,0xFFC7D2FE if white else 0xFF7C78F2,a)
def cursor(c,x,y,press=0,a=1):
    if press>0 and press<1: ring(c,x,y,14+46*eo(press),INDIGO,.55*(1-press)*a,6)
    c.save(); c.translate(x,y); s=1.9*(1-.14*math.sin(math.pi*ph(press,0,.45))); c.scale(s,s)
    p=sk.Path(); p.addPoly([(0,0),(0,17),(4.4,13.2),(7.3,19.8),(10.2,18.5),(7.4,12.1),(13,12)],True)
    c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(0xFF000000,.28*a),MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,2.5)))
    c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(NAVY,a))); c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(WHITE,a),Style=sk.Paint.kStroke_Style,StrokeWidth=1.5)); c.restore()
# ---- sous-titres
SUB=[(.55,6.1,["Dans le public, on compte 1 147 élèves","pour un psychologue de l’Éducation nationale."]),(6.2,8.0,["Comment accompagner chacun ?"]),
(8.3,11.2,["Qui a un projet ? Qui n’en a aucun ?"]),(11.4,14.9,["Souvent, on le découvre au moment des vœux."]),
(16.2,20.25,["CléAvenir est une plateforme IA","qui aide chaque élève à trouver sa voie,"]),(20.25,22.7,["et votre équipe à le suivre."]),
(23.2,25.0,["Vous partagez un code."]),(25.1,28.2,["L’élève crée son compte,","passe le test d’orientation,"]),(28.2,31.7,["puis explore des métiers et des formations."]),
(32.05,33.1,["Une question ?"]),(33.1,36.0,["Cléo, son coach IA, lui répond."]),
(36.3,38.75,["De votre côté, un tableau de bord :"]),(38.75,42.4,["qui a passé le test, son profil,","son métier numéro un,"]),(42.4,45.7,["et les tendances de l’établissement."]),
(46.2,48.2,["Vous voyez qui n’a pas encore commencé,"]),(48.2,51.7,["et vous préparez mieux chaque entretien."]),
(52.4,55.6,["CléAvenir aide vos équipes à agir plus tôt."]),(55.7,59.98,["Répondez à cet e-mail pour voir une démonstration."])]
SUB=[(a,min(b,30.95),L) if a<T0 else (a+DEC,min(b+DEC,T1),L) if a<51.75 else (a+DEC2,b+DEC2,L) for a,b,L in SUB]+[(59.3,62.4,['Les données de vos élèves','sont précieuses.']),(62.45,64.95,['Notre base de données','est hébergée en Europe,']),(64.95,68.2,['et la plateforme est conçue','pour respecter le RGPD.']),(68.3,71.1,['Nous préparons aussi','notre raccordement au GAR,']),(71.1,73.5,['pour être accessible','depuis votre ENT.'])]+[(31.1,34.15,['Il crée aussi son CV','et sa lettre de motivation,']),(34.15,38.75,['et consulte établissements, métiers','et offres d’emploi partout en France.'])]
def subs(c,t):
    for a,b,L in SUB:
        if a<=t<b:
            o=min(ph(t,a,a+.12),1-ph(t,b-.08,b) if b<D-.1 else 1); sz=38; lh=50; n=len(L); w=max(tw(s,sz,600,'Inter') for s in L)+64; h=n*lh+24
            y=1010-h
            rr(c,(W-w)/2,y,w,h,18,0xFF0B1022,.86*o)
            for i,s in enumerate(L): text(c,s,W/2,y+12+lh*i+38,sz,600,WHITE,o,'c','Inter')
# ---- plan 1 : couloir + 1 147 points
def dots():
    """1 147 points régulièrement répartis (tournesol) autour du chiffre, du centre vers les bords"""
    g=math.pi*(3-5**.5)
    for sp in np.arange(34,20,-.25):
        P=[]
        for i in range(1,9000):
            r=sp*math.sqrt(i/math.pi); x=960+r*math.cos(i*g); y=430+r*math.sin(i*g)
            if ((x-960)/640)**4+((y-435)/300)**4>=1 and 16<y<846 and 16<x<1904: P.append((x,y))
        if len(P)>=1147: return P[:1147]
DOTS=dots()
def number(c,n,a):
    q=290; g=52
    if n<1000: text(c,str(n),0,0,q,800,WHITE,a,'c'); return
    h,l=str(n//1000),f'{n%1000:03d}'; w1,w2=tw(h,q,800),tw(l,q,800); x=-(w1+g+w2)/2
    text(c,h,x,0,q,800,WHITE,a); text(c,l,x+w1+g,0,q,800,WHITE,a)
def s1(c,t):
    if t<3.9: clip(c,'a',6+t*25*.95,127,1.03+.012*t)
    else: clip(c,'b',18+(t-3.9)*25*1.1,147,1.04)
    shade(c,[al(0xFF10123A,.80),al(0xFF10123A,.58),al(0xFF0B1022,.86)],[0,.5,1])
    n=int(round(1147*(eio(ph(t,.35,3.7))*.985+.015*ph(t,3.5,3.9)))) if t>.2 else 0
    if t>=3.9: n=1147
    pul=eo(ph(t,5.85,6.6)); a0=1-.9*ph(t,7.6,8)
    for tier in(0,1):
        pts=[sk.Point(*p) for j,p in enumerate(DOTS[:n]) if (j%3==0)==(tier==0)]
        if pts: c.drawPoints(sk.Canvas.PointMode.kPoints_PointMode,pts,sk.Paint(AntiAlias=True,StrokeCap=sk.Paint.kRound_Cap,StrokeWidth=9+1.5*math.sin(t*2.4+tier*2),Color=al(0xFFC7D2FE if tier else 0xFFFFFFFF,(.62 if tier else .85)*(1-.35*pul)*a0)))
    pop=1+.05*math.sin(math.pi*ph(t,3.9,4.25)); s=lerp(.72,1,eo(ph(t,.2,3.9)))*pop
    text(c,'Dans le public',960,262,58,500,WHITE,eo(ph(t,.35,.9)),'c')
    c.save(); c.translate(960,520); c.scale(s,s); number(c,n,ph(t,.05,.35)); c.restore()
    a=eo(ph(t,2.7,3.3)); y=632+18*(1-a); q=78; w1=tw('élèves pour ',q,600); w2=tw('1 psychologue',q,800); x=960-(w1+w2)/2
    text(c,'élèves pour ',x,y,q,600,WHITE,a); text(c,'1 psychologue',x+w1,y,q,800,GREEN,eo(ph(t,3.2,3.7)))
    if t>3.9:
        g=eo(ph(t,3.9,4.5)); disk(c,960,712,13*g,GREEN); 
        for k in range(2): 
            u=((t-4)*.7+k*.5)%1
            if t>4: ring(c,960,712,14+44*u,GREEN,.6*(1-u),3)
    text(c,'Source : Cour des comptes, rapport public annuel 2025',960,1053,25,500,0xFFE2E8F0,eo(ph(t,1.0,1.5)),'c','Inter')
# ---- plan 2 : classe
HEADS=[(8.55,(395,418),(385,370),(0)),(9.0,(255,720),(245,525),1),(9.35,(305,1350),(295,1212),2),(9.75,(278,520),(274,392),3),(10.15,(230,1292),(222,1090),4),(10.6,(405,1490),(385,1420),5)]
QC=[INDIGO,GREEN,INDIGO,GREEN,INDIGO,0xFFFFFFFF]
def headpos(j,t):
    i=20+(t-8)*25; u=(i-10)/160; _,(y0,x0),(y1,x1),_=HEADS[j]; z=1.03+.006*(t-8)
    x,y=lerp(x0,x1,u),lerp(y0,y1,u)-72; return 960+(x-960)*z,540+(y-540)*z
def qchip(c,x,y,r,col,a=1,rot=0,tail=1,q=1):
    c.save(); c.translate(x,y); c.rotate(rot)
    c.drawCircle(0,8,r,sk.Paint(AntiAlias=True,Color=al(0xFF000000,.35*a),MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,14)))
    if tail>.02:
        p=sk.Path(); p.addPoly([(-r*.34*tail,r*.8),(r*.34*tail,r*.8),(0,r*(1+.42*tail))],True); c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(col,a)))
    disk(c,0,0,r,col,a); text(c,'?',0,r*.42,r*1.25,800,INDIGO if col==WHITE else WHITE,a*q,'c'); c.restore()
def s2bg(c,t):
    clip(c,'c',20+(t-8)*25,218,1.03+.006*(t-8)); shade(c,[al(0xFF10123A,.62),al(0xFF10123A,.42),al(0xFF0B1022,.90)],[0,.36,.8])
def s2(c,t):
    s2bg(c,t)
    f=ph(t,8,8.3)
    if f<1: c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=al(0xFF0B1022,1-f)))
    a=eo(ph(t,8.35,8.9)); b=eo(ph(t,9.5,10.05)); q=84; w1=tw('Qui a un projet ? ',q,700); w2=tw('Qui n’en a pas ?',q,700); x=960-(w1+w2)/2
    out=1-ph(t,14.6,15)
    text(c,'Qui a un projet ? ',x,845+16*(1-a),q,700,WHITE,a*out); text(c,'Qui n’en a pas ?',x+w1,845+16*(1-b),q,700,GREEN,b*out)
    for j,h in enumerate(HEADS):
        g=ph(t,h[0],h[0]+.45)
        if g>0:
            x,y=headpos(j,t); r=(56 if j in(0,5) else 44)
            qchip(c,x,y+5*math.sin(t*2.6+j*1.3),r*back(g),QC[j],1,7*math.sin(t*1.9+j))
# ---- plan 3 : les ? deviennent le logo
LX,LY,LS=960,350,430
def s3(c,t):
    if t<16.1: s2bg(c,min(t,16.7))
    g=eio(ph(t,15.05,15.95))
    if g>0:
        c.save(); p=sk.Path(); p.addCircle(LX,LY,1450*g); c.clipPath(p,True); light(c,t); c.restore()
    # phase finale : le bloc se resserre et laisse place aux deux côtés
    m=eio(ph(t,19.2,20.0)); k=LS/512
    exitz=eio(ph(t,22.45,23.0))
    if m>0:
        ph_im(c,lerp(-420,150,eo(ph(t,19.1,20.0))),190+8*math.sin(t*1.3),300,'07',a=1-exitz)
        text(c,'Côté élève',300,905 if 0 else 168,34,600,GRAY,eo(ph(t,19.7,20.2))*(1-exitz),'c')
        # côté équipe : l'écran grossit et devient le plan suivant
        lx,ly,lw=lerp(2000,1330,eo(ph(t,19.5,20.4))),330+8*math.sin(t*1.3+1),520
        zx,zy,zw=lerp(lx,0,exitz),lerp(ly,0,exitz),lerp(lw,1920,exitz)
        text(c,'Côté équipe',lx+260,300,34,600,GRAY,eo(ph(t,20.1,20.6))*(1-ph(t,22.4,22.6)),'c')
    cx,cy,ls=LX,LY,LS
    mv=eo(ph(t,15.0,15.95)); 
    c.save(); s=(1-.12*m)*(1+.012*max(0,t-16)); c.translate(960,430); c.scale(s,s); c.translate(-960,-430)
    c.saveLayer(None,sk.Paint(Alphaf=1-exitz)) if exitz>0 else c.save()
    if t>=15.85: logo(c,cx,cy,ls,ph(t,15.85,16.55),0)
    for j in range(6):
        d=15.0+j*.05; u=eio(ph(t,d,d+.85)); x0,y0=headpos(j,min(t,16)); n=ND[j if j<5 else 0]
        tx,ty=cx-ls/2+n[0]*k,cy-ls/2+n[1]*k; bx=(x0+tx)/2+(-1)**j*150; by=min(y0,ty)-160
        x=(1-u)**2*x0+2*u*(1-u)*bx+u*u*tx; y=(1-u)**2*y0+2*u*(1-u)*by+u*u*ty
        if j==5 and u>=1: continue
        bump=1+.22*math.sin(math.pi*ph(t,15.95+j*.04,16.4+j*.04)); r=lerp(56 if j in(0,5) else 44,n[2]*k,u)*(bump if u>=1 else 1)
        if u<1: qchip(c,x,y,r,mixc(QC[j],n[3],u),1,360*u*(1 if j%2 else -1),1-u,1-ph(u,.55,.95))
        else: disk(c,x,y,r,n[3])
    a=eo(ph(t,16.25,16.9)); wordmark(c,960,692+24*(1-a),132,a)
    b=eo(ph(t,17.0,17.7)); text(c,'La plateforme IA qui aide à trouver sa voie',960,778+18*(1-b),lerp(50,50,m),500,NAVY,b*(1-0*m),'c')
    c.restore(); c.restore()
    if m>0: 
        if exitz>0: laptop_or_full(c,zx,zy,zw,exitz)
        else: laptop(c,lx,ly,lw,lambda c,w,h:draw(c,img(C+'01-tableau-de-bord-vue-ensemble.png'),(0,0,3840,2160),(0,0,w,h)))
def laptop_or_full(c,x,y,w,e):
    laptop(c,x,y,w,lambda c,w,h:draw(c,img(C+'01-tableau-de-bord-vue-ensemble.png'),(0,0,3840,2160),(0,0,w,h)))
CAP={'06':'06-saisie-du-code','07':'07-question-du-test','08':'08-fiche-metier','09':'09-fiche-metier-competences'}
def phone(c,x,y,w,scr,a=1):
    h=w*3376/1560; b=w*.032; r=w*.13
    shadow(c,x-b,y-b,w+2*b,h+2*b,r+b,.28*a,40,26); rr(c,x-b,y-b,w+2*b,h+2*b,r+b,0xFF111733,a); rr(c,x-b,y-b,w+2*b,h+2*b,r+b,0xFF3B4270,a,2)
    c.save(); c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x,y,w,h),r,r),True); c.translate(x,y); c.drawRect(sk.Rect.MakeWH(w,h),sk.Paint(Color=al(WHITE,a))); scr(c,w,h); c.restore()
def ph_im(c,x,y,w,k,a=1): phone(c,x,y,w,lambda c,w,h:draw(c,img(C+CAP[k]+'.png'),(0,0,1560,3376),(0,0,w,h),a),a)
def laptop(c,x,y,w,scr,a=1):
    h=w*9/16; b=w*.018
    shadow(c,x-b,y-b,w+2*b,h+2*b,b*1.6,.28*a,46,30); rr(c,x-b,y-b,w+2*b,h+2*b,b*1.6,0xFF111733,a)
    bh=w*.028; p=sk.Path(); p.addRoundRect(sk.Rect.MakeXYWH(x-w*.09,y+h+b*.9,w*1.18,bh),bh*.55,bh*.55); c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(0xFFCBD5E1,a))); rr(c,x+w*.42,y+h+b*.9,w*.16,bh*.4,bh*.2,0xFF94A3B8,a)
    c.save(); c.clipRect(sk.Rect.MakeXYWH(x,y,w,h),True); c.translate(x,y); scr(c,w,h); c.restore()
# ---- plan 4 : code -> téléphone
def codechip(c,cx,cy,s,a=1,glow=0):
    c.save(); c.translate(cx,cy); c.scale(s,s)
    if glow: shadow(c,-250,-62,500,124,28,.4*glow,34,14,INDIGO)
    rr(c,-250,-62,500,124,28,WHITE,a); rr(c,-250,-62,500,124,28,0xFFBFDBFE,a,4); text(c,'DEMO-3E27',0,23,66,700,0xFF1D4ED8,a,'c','JB'); c.restore()
def dash01(c,z,fx,fy,sx,sy,im='01-tableau-de-bord-vue-ensemble'):
    """zoom z, point (fx,fy) de la page 1920 posé en (sx,sy)"""
    x,y=sx-fx*z,sy-fy*z; draw(c,img(C+im+'.png'),(0,0,3840,2160),(x,y,1920*z,1080*z)); return x,y
PX,PY,PW=1290,64,400
def s4(c,t):
    pin=eio(ph(t,24.25,25.0))
    z=lerp(1,1.75,eio(ph(t,23.0,23.6)))
    if pin<1:
        fx,fy=1510,279; sx,sy=lerp(1510,1212,eio(ph(t,23,23.6))),lerp(279,430,eio(ph(t,23,23.6)))
        x,y=dash01(c,z,fx,fy,sx,sy)
        if x+1920*z<W: c.drawRect(sk.Rect.MakeLTRB(x+1920*z-1,0,W,H),sk.Paint(Color=0xFFF8FAFC))
        d=ph(t,23.45,23.75); 
        c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=al(NAVY,.42*d)))
    if pin>0:
        c.save(); c.clipRect(sk.Rect.MakeXYWH(0,H*(1-pin),W,H)); light(c,t); c.restore()
    off=(1-pin)*1100
    st=0 if t<26.45 else 1 if t<28.05 else 2
    # liste d'étapes
    for i,(s,sub) in enumerate((('Un code',''),('Un test',''),('Des pistes',''))):
        a=eo(ph(t,24.75+i*.12,25.2+i*.12)); on=eio(ph(t,[24.9,26.45,28.05][i],[24.9,26.45,28.05][i]+.35)); off2=eio(ph(t,[26.45,28.05,99][i],[26.8,28.4,100][i])) ; k=on*(1-off2)
        y=300+i*170; x=270-40*(1-a)
        if k>0: rr(c,x-46,y-78,640,132,34,INDIGO,.10*k*a)
        disk(c,x+34,y-12,lerp(38,42,k),mixc(0xFFE2E8F0,INDIGO,k) if not off2 else mixc(INDIGO,GREEN,off2),a)
        if off2>.5:
            p=sk.Path(); p.moveTo(x+18,y-12); p.lineTo(x+30,y+1); p.lineTo(x+52,y-25); c.drawPath(p,sk.Paint(AntiAlias=True,Style=sk.Paint.kStroke_Style,StrokeWidth=7,StrokeCap=sk.Paint.kRound_Cap,StrokeJoin=sk.Paint.kRound_Join,Color=al(WHITE,a)))
        else: text(c,str(i+1),x+34,y+5,46,700,mixc(GRAY,WHITE,k),a,'c')
        text(c,s,x+106,y+13,lerp(70,82,k),lerp(600,700,1 if k>.5 else 0),mixc(0xFF94A3B8,NAVY,max(k,off2*.55)),a)
    K=PW/1560
    def scr(c,w,h):
        u1,u2=eio(ph(t,26.45,26.95)),eio(ph(t,28.05,28.55))
        def put(k,dx):
            if abs(dx)<w: draw(c,img(C+CAP[k]+'.png'),(0,0,1560,3376),(dx,0,w,h)) 
        put('06',-w*u1)
        if u1<1: # saisie : champ vidé puis tapé
            fxx=-w*u1; n=9 if t>25.25 else 0
            if n==0: c.drawRect(sk.Rect.MakeXYWH(fxx+180*K,700*K,800*K,130*K),sk.Paint(Color=WHITE))
        if u1>0: put('07',w*(1-u1)-w*u2)
        if u2>0:
            put('08',w*(1-u2)); c.drawRect(sk.Rect.MakeXYWH(w*(1-u2)+800*K,2105*K,615*K,465*K),sk.Paint(Color=WHITE)) # chiffre de salaire non vérifié : retiré
    phone(c,PX,PY+off,PW,scr)
    # puce code qui vole
    if 23.45<t<25.32:
        u=eio(ph(t,24.35,25.15)); land=ph(t,25.15,25.32)
        x=lerp(1212,PX+(180+400)*K,u); y=lerp(430,PY+765*K,u)-150*math.sin(math.pi*u); s0=lerp(.665,1.55,back(ph(t,23.45,23.95),1.1)); s=lerp(s0,.44,u)
        codechip(c,x,y,s,1-land,1)
    if 25.2<t<26.5: # clic Valider
        cx,cy=PX+1238*K,PY+775*K; u=eo(ph(t,25.25,25.6)); cursor(c,lerp(cx+190,cx,u),lerp(cy+210,cy,u),ph(t,25.62,26.1),1-ph(t,26.3,26.5))
    if 27.0<t<28.1:
        cx,cy=PX+900*K,PY+2880*K; u=eo(ph(t,27.05,27.5)); cursor(c,lerp(cx+190,cx,u),lerp(cy-160,cy,u),ph(t,27.55,28.0),1-ph(t,27.95,28.1))
    # cartes qui sortent de la fiche métier
    for i,(k,src,dx,dy,w0,tt) in enumerate((('09',(78,645,1410,1085),-190,425,560,28.45),)):
        g=ph(t,tt,tt+.5)
        if g>0:
            s=back(g,1.0); w=w0; h=w*src[3]/src[2]; x,y=PX+dx,PY+dy
            c.save(); c.translate(x+w/2,y+h/2+6*math.sin(t*1.7)); c.scale(s,s); shadow(c,-w/2,-h/2,w,h,26,.26,34,20); draw(c,img(C+CAP[k]+'.png'),src,(-w/2,-h/2,w,h),1,26); rr(c,-w/2,-h/2,w,h,26,0xFFE0E7FF,1,2); c.restore()
# ---- plan ajouté : CV, lettre, établissements, métiers, offres
_FR=json.load(open(A+'france.json')); DOM=['Guadeloupe','Martinique','Guyane','La Réunion','Mayotte']; VIOLET=0xFF7C3AED
def _path(polys,k,ox,oy):
    p=sk.Path()
    for q in polys: p.addPoly([(ox+x*k,oy+y*k) for x,y in q],True)
    return p
def _box(L): xs=[x for q in L for x,_ in q]; ys=[y for q in L for _,y in q]; return min(xs),min(ys),max(xs),max(ys)
_m=[q for n,v in _FR.items() if n not in DOM for q in v]; _b=_box(_m); MK=780/(_b[3]-_b[1]); MX,MY=970-_b[0]*MK,70-_b[1]*MK
REG=[(n,_path(v,MK,MX,MY),(_box(v)[0]*MK+MX)) for n,v in _FR.items() if n not in DOM]
DP=[]
for i,n in enumerate(DOM):
    b=_box(_FR[n]); k=74/max(b[2]-b[0],b[3]-b[1]); cx,cy=1838,170+i*140; DP.append((n,cx,cy,_path(_FR[n],k,cx-(b[0]+b[2])/2*k,cy-(b[1]+b[3])/2*k)))
def geo(lon,lat): k=math.cos(math.radians(46.5)); return lon*k*MK+MX,-math.degrees(math.log(math.tan(math.pi/4+math.radians(lat)/2)))*k*MK+MY
PINS=[[(2.35,48.86),(-1.55,47.22),(5.37,43.6),(7.6,48.5),(1.44,43.6),(-3.6,48.3),(3.06,50.5)],[(1.9,47.9),(4.84,45.76),(-.6,44.84),(5.0,47.3),(-.4,49.1),(3.3,43.7),(9.1,42.2)],[(6.15,49.0),(1.25,45.8),(7.1,43.85),(-1.6,48.1),(.35,46.6),(3.1,45.75),(4.0,49.2),(-.3,43.3)]]
def icon(c,k,x,y,s,col=WHITE,a=1):
    P=sk.Paint(AntiAlias=True,Color=al(col,a)); c.save(); c.translate(x,y); c.scale(s,s)
    if k==0: # établissement : toque
        p=sk.Path(); p.addPoly([(0,-9),(15,-2),(0,5),(-15,-2)],True); c.drawPath(p,P); q=sk.Path(); q.addPoly([(-8,3),(0,7),(8,3),(8,8),(0,12),(-8,8)],True); c.drawPath(q,P); c.drawRect(sk.Rect.MakeXYWH(12,-1,2,10),P)
    elif k==1: # métier : mallette
        c.drawRoundRect(sk.Rect.MakeXYWH(-13,-6,26,17),3,3,P); c.drawRoundRect(sk.Rect.MakeXYWH(-5,-11,10,7),2,2,sk.Paint(AntiAlias=True,Color=al(col,a),Style=sk.Paint.kStroke_Style,StrokeWidth=2.6))
    else: # offre : loupe
        c.drawCircle(-2,-2,8,sk.Paint(AntiAlias=True,Color=al(col,a),Style=sk.Paint.kStroke_Style,StrokeWidth=3.4)); c.drawLine(4,4,11,11,sk.Paint(AntiAlias=True,Color=al(col,a),StrokeWidth=4,StrokeCap=sk.Paint.kRound_Cap))
    c.restore()
PC=[INDIGO,0xFF0FA97F,VIOLET]
def pin(c,k,x,y,g,s=1):
    if g<=0: return
    c.save(); c.translate(x,y); c.scale(g*s,g*s); p=sk.Path(); p.addPoly([(-11,-17),(11,-17),(0,0)],True)
    c.drawOval(sk.Rect.MakeXYWH(-12,-4,24,8),sk.Paint(AntiAlias=True,Color=0x33000000)); q=sk.Paint(AntiAlias=True,Color=PC[k]); c.drawPath(p,q); c.drawCircle(0,-30,21,q); icon(c,k,0,-30,.86); c.restore()
def feuille(c,x,y,rot,titre,t,t0,cv,out):
    e=eo(ph(t,t0,t0+.65)); 
    if e<=0: return
    c.save(); c.translate(x,y+900*(1-e)-1150*out+6*math.sin(t*1.6+x)); c.rotate(rot+(8 if cv else -8)*(1-e)); c.translate(-230,-325)
    shadow(c,0,0,460,650,18,.24,36,24); rr(c,0,0,460,650,18,WHITE); rr(c,0,0,460,650,18,0xFFE0E7FF,1,2)
    d=lambda i:eio(ph(t,t0+.35+i*.07,t0+.75+i*.07)) # chaque ligne s'écrit
    bar=lambda i,x,y,w,h=12,col=0xFFE2E8F0: rr(c,x,y,max(h,w*d(i)),h,h/2,col) if d(i)>0 else None
    if cv:
        c.save(); c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeWH(460,650),18,18),True); c.drawRect(sk.Rect.MakeWH(460,150),sk.Paint(Color=INDIGO)); c.restore()
        disk(c,84,84,46,WHITE); disk(c,84,72,17,0xFFA5B4FC); c.save(); c.clipPath(sk.Path.Circle(84,84,46),True); c.drawOval(sk.Rect.MakeXYWH(50,96,68,60),sk.Paint(AntiAlias=True,Color=0xFFA5B4FC)); c.restore()
        text(c,titre,160,82,60,800,WHITE); bar(0,162,102,190,14,0xFFA5B4FC)
        for b,(yy,col) in enumerate(((190,INDIGO),(340,GREEN),(490,VIOLET))):
            bar(1+b*3,40,yy,130,16,col); bar(2+b*3,40,yy+36,380); bar(3+b*3,40,yy+62,320); bar(4+b*3,40,yy+88,350)
    else:
        text(c,titre[0],40,84,42,700,INDIGO); text(c,titre[1],40,130,42,700,INDIGO)
        for i in range(12): bar(i,40,180+i*29+(i//4)*16,(380,366,376,210)[i%4])
        u=ph(t,t0+1.25,t0+1.8)
        if u>0: # signature
            p=sk.Path(); p.moveTo(270,590)
            for j in range(1,int(40*u)+1): z=j/40; p.lineTo(270+140*z,590-26*math.sin(z*15)*(1-z*.6))
            c.drawPath(p,sk.Paint(AntiAlias=True,Color=NAVY,Style=sk.Paint.kStroke_Style,StrokeWidth=4,StrokeCap=sk.Paint.kRound_Cap,StrokeJoin=sk.Paint.kRound_Join))
    c.restore()
def s9(c,t):
    light(c,t-DEC); q=eio(ph(t,T0,31.45))
    if q<1: c.save(); c.translate(-W*q,0); s4(c,min(t,T0+.4)); c.restore()
    sx=W*(1-q); out=eio(ph(t,34.0,34.65))
    # 1. CV et lettre
    if out<1:
        c.save(); c.translate(sx,-0*out); a=1-ph(t,34.0,34.3)
        for i,(l,t0,col) in enumerate((('Son CV',31.25,INDIGO),('et sa lettre',32.45,NAVY),('de motivation',32.6,NAVY))):
            k=eo(ph(t,t0,t0+.55)); text(c,l,170,(400,520,630)[i]+24*(1-k),(120,96,96)[i],700,col,k*a)
        c.restore()
        feuille(c,1560,470,5,('Lettre','de motivation'),t,32.35,False,out); feuille(c,1085+230*(1-eio(ph(t,32.35,32.95))),480,-5,'CV',t,31.2,True,out)
    # 2. la carte
    if t>34.05:
        for n,p,x0 in REG:
            k=eo(ph(t,34.2+(x0-1010)/2600,34.75+(x0-1010)/2600))
            if k>0:
                b=p.getBounds(); c.save(); c.translate(b.centerX(),b.centerY()); c.scale(.6+.4*k,.6+.4*k); c.translate(-b.centerX(),-b.centerY())
                c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(0xFFD5DAFB,k))); c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(WHITE,k),Style=sk.Paint.kStroke_Style,StrokeWidth=4,StrokeJoin=sk.Paint.kRound_Join)); c.restore()
        for i,(n,cx,cy,p) in enumerate(DP):
            k=eo(ph(t,34.6+i*.07,35.1+i*.07))
            if k>0:
                rr(c,cx-62,cy-54,124,126,18,WHITE,.85*k); c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(0xFFB9C1F7,k))); text(c,n,cx,cy+62,19,500,GRAY,k,'c','Inter')
        TT=(34.9,35.87,36.45)
        text(c,'Partout en France',150,250,88,700,NAVY,eo(ph(t,34.45,35.0)))
        for k,(l,t0) in enumerate(zip(('Établissements','Métiers','Offres d’emploi'),TT)):
            g=ph(t,t0-.1,t0+.3); y=390+k*142
            if g>0:
                z=back(g,1.1); c.save(); c.translate(205,y); c.scale(z,z); rr(c,-48,-48,96,96,28,PC[k]); icon(c,k,0,0,2); c.restore(); text(c,l,285+20*(1-eo(g)),y+22,66,600,NAVY,eo(g))
            for j,(lo,la) in enumerate(PINS[k]):
                x,y2=geo(lo,la); h=ph(t,t0+j*.06,t0+.4+j*.06); pin(c,k,x,y2-70*(1-eo(h))+2.5*math.sin(t*2.6+j+k),back(h,1.3),1.12)
            h=ph(t,37.3+k*.12,37.7+k*.12)
            for j in ((0,3),(2,),(1,4))[k]: pin(c,k,DP[j][1],DP[j][2]+8,back(h,1.3),.8)
# ---- plan ajouté : données protégées, GAR
_EU=json.load(open(A+'europe.json')); EK=19; EX,EY=1390-9*EK,455+57.5*EK
EUP=sk.Path()
for q in _EU: EUP.addPoly([(EX+x*EK,EY+y*EK) for x,y in q],True)
def bouclier(c,x,y,s,a=1,fill=1,chk=1):
    p=sk.Path(); p.moveTo(0,-100); p.cubicTo(28,-78,58,-70,86,-68); p.cubicTo(88,10,66,70,0,104); p.cubicTo(-66,70,-88,10,-86,-68); p.cubicTo(-58,-70,-28,-78,0,-100); p.close()
    c.save(); c.translate(x,y); c.scale(s,s)
    c.drawPath(p,sk.Paint(AntiAlias=True,Color=al(NAVY,.22*a),MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,14)))
    c.drawPath(p,sk.Paint(AntiAlias=True,Shader=sk.GradientShader.MakeLinear([(-80,-100),(80,100)],[al(0xFF6366F1,a),al(0xFF4338CA,a)])))
    if chk>0:
        q=sk.Path(); q.moveTo(-36,2); q.lineTo(-10,28); q.lineTo(38,-26); m=sk.PathMeasure(q,False); o=sk.Path(); m.getSegment(0,m.getLength()*chk,o,True)
        c.drawPath(o,sk.Paint(AntiAlias=True,Color=al(GREEN,a),Style=sk.Paint.kStroke_Style,StrokeWidth=17,StrokeCap=sk.Paint.kRound_Cap,StrokeJoin=sk.Paint.kRound_Join))
    c.restore()
def base(c,x,y,s,t): # base de données : trois étages
    c.save(); c.translate(x,y); c.scale(s,s)
    c.drawOval(sk.Rect.MakeXYWH(-74,52,148,40),sk.Paint(AntiAlias=True,Color=0x380F172A,MaskFilter=sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,9)))
    for i in (2,1,0):
        yy=-62+i*44; P=sk.Paint(AntiAlias=True,Color=(0xFF4F46E5,0xFF4338CA,0xFF3730A3)[i]); c.drawRect(sk.Rect.MakeXYWH(-64,yy,128,34),P); c.drawOval(sk.Rect.MakeXYWH(-64,yy+16,128,36),P)
        c.drawOval(sk.Rect.MakeXYWH(-64,yy-18,128,36),sk.Paint(AntiAlias=True,Color=(0xFF818CF8,0xFF6366F1,0xFF4F46E5)[i])); disk(c,42,yy+22,5.5,GREEN,.55+.45*math.sin(t*5-i*1.3))
    c.restore()
def ligne(c,k,t0,t,l,y,ico,col):
    g=ph(t,t0,t0+.4)
    if g<=0: return
    z=back(g,1.1); c.save(); c.translate(205,y); c.scale(z,z); rr(c,-48,-48,96,96,28,col); ico(c); c.restore()
    for i,s in enumerate(l): text(c,s,285+20*(1-eo(g)),y+(22 if len(l)==1 else -8+58*i),60 if len(l)==1 else 52,600,NAVY,eo(g))
def coche(c): 
    q=sk.Path(); q.moveTo(-20,1); q.lineTo(-6,16); q.lineTo(21,-14); c.drawPath(q,sk.Paint(AntiAlias=True,Color=WHITE,Style=sk.Paint.kStroke_Style,StrokeWidth=9,StrokeCap=sk.Paint.kRound_Cap,StrokeJoin=sk.Paint.kRound_Join))
def s10(c,t):
    q=eio(ph(t,T1,T1+.6))
    if q<1: s7(c,t-DEC)
    c.save(); c.translate(W*(1-q),0); c.clipRect(sk.Rect.MakeWH(W,H)); light(c,t-DEC2)
    o1=eio(ph(t,62.2,62.8)); o2=eio(ph(t,68.1,68.7))
    # 1. données précieuses
    if o1<1:
        c.save(); c.translate(0,-1000*o1); a=1-ph(t,62.2,62.5)
        for i,(l,t0,sz,col) in enumerate((('Les données',59.35,84,NAVY),('de vos élèves',59.75,84,NAVY),('sont précieuses',60.75,104,INDIGO))):
            k=eo(ph(t,t0,t0+.55)); text(c,l,150,(370,470,600)[i]+24*(1-k),sz,700,col,k*a)
        z=back(ph(t,59.2,59.8),.9); hit=math.exp(-7*max(0,t-61.05))*(t>61.05)
        for i in range(3):
            u=((t-59.6)/2.4+i/3)%1
            if t>59.6: disk(c,1400,455,200+190*u,INDIGO,.10*(1-u))
        L=(('Profil',1080,205),('Résultats',1720,235),('Analyses',1090,700),('Projet',1710,690))
        for i,(l,x,y) in enumerate(L):
            g=eo(ph(t,59.5+i*.14,60.1+i*.14)); m=eio(ph(t,60.55+i*.1,61.1+i*.1)) # les fiches rentrent dans le bouclier
            if g<=0 or m>=1: continue
            X=lerp(x+(80 if x>1400 else -80)*(1-g),1400,m); Y=lerp(y+8*math.sin(t*2+i),455,m); c.save(); c.translate(X,Y); c.scale(1-.8*m,1-.8*m)
            shadow(c,-125,-58,250,116,22,.18*g,26,14); rr(c,-125,-58,250,116,22,WHITE,g); disk(c,-78,0,27,(INDIGO,GREEN,VIOLET,0xFF0FA97F)[i],.9*g); text(c,l,-36,-4,30,600,NAVY,g); rr(c,-36,14,110,10,5,0xFFE2E8F0,g); c.restore()
        if z>0: bouclier(c,1400,455,2.1*z*(1+.05*hit),1,1,eio(ph(t,61.0,61.5)))
        c.restore()
    # 2. base hébergée en Europe, RGPD
    if t>62.2 and o2<1:
        c.save(); c.translate(-W*o2,1000*(1-o1)); x,y,w,h=1000,90,790,740
        shadow(c,x,y,w,h,44,.16,44,24); rr(c,x,y,w,h,44,0xFFE9ECFF); c.save(); c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x,y,w,h),44,44),True)
        z=1.10-.10*eo(ph(t,62.3,64.6))-.004*(t-64.6 if t>64.6 else 0); c.translate(1390,455); c.scale(z,z); c.translate(-1390,-455)
        c.drawPath(EUP,sk.Paint(AntiAlias=True,Color=mixc(0xFFFFFFFF,0xFFC3C9FB,eio(ph(t,64.0,64.7))))); c.drawPath(EUP,sk.Paint(AntiAlias=True,Color=0xFFF4F5FF,Style=sk.Paint.kStroke_Style,StrokeWidth=2.4))
        fx,fy=EX+8.68*EK,EY-math.degrees(math.log(math.tan(math.pi/4+math.radians(50.1)/2)))*EK
        for i in range(3):
            u=((t-64.3)/2.1+i/3)%1
            if t>64.3: c.drawCircle(fx,fy,70+250*u,sk.Paint(AntiAlias=True,Color=al(INDIGO,.5*(1-u)),Style=sk.Paint.kStroke_Style,StrokeWidth=4))
        g=ph(t,62.75,63.25)
        if g>0: base(c,fx,fy-30-260*(1-eo(g)),1.25*back(g,.8),t)
        c.restore()
        g=back(ph(t,66.95,67.4),1.2)
        if g>0: bouclier(c,1690,740,.86*g,1,1,eio(ph(t,67.15,67.5)))
        for i,(l,t0,sz,col) in enumerate((('Base de données',62.7,74,NAVY),('hébergée en Europe',63.75,74,INDIGO))):
            k=eo(ph(t,t0,t0+.5)); text(c,l,150,(270,362)[i]+20*(1-k),sz,700,col,k)
        ligne(c,0,65.15,t,('Plateforme conçue','pour respecter le RGPD'),540,coche,0xFF0FA97F)
        c.restore()
    # 3. GAR et ENT
    if t>68.1:
        c.save(); c.translate(W*(1-o2),0)
        k=eo(ph(t,68.45,69.0)); text(c,'Nous préparons notre raccordement au GAR',960,205+20*(1-k),70,700,NAVY,k,'c')
        k=eo(ph(t,69.0,69.5)); s='En préparation'; w=tw(s,34,600)+92; rr(c,960-w/2,250,w,62,31,0xFFFEF3C7,k); disk(c,960-w/2+34,281,8,0xFFD97706,k*(.6+.4*math.sin(t*5))); text(c,s,960-w/2+56,293,34,600,0xFF92400E,k)
        N=((400,69.3,'CléAvenir','La plateforme'),(960,70.35,'GAR','Gestionnaire d’accès aux ressources'),(1520,72.2,'Votre ENT','Espace numérique de travail'))
        for a,b,t0 in ((560,800,70.0),(1120,1360,71.6)): # liaisons en pointillé : le raccordement n'est pas encore fait
            u=eio(ph(t,t0,t0+.6))
            if u>0:
                c.drawLine(a,560,a+(b-a)*u,560,sk.Paint(AntiAlias=True,Color=0xFFA5B4FC,StrokeWidth=9,StrokeCap=sk.Paint.kRound_Cap,PathEffect=sk.DashPathEffect.Make([2,24],-t*40)))
        for i,(x,t0,l,sub) in enumerate(N):
            g=ph(t,t0,t0+.45)
            if g<=0: continue
            z=back(g,.9); c.save(); c.translate(x,560+4*math.sin(t*1.8+i)); c.scale(z,z); shadow(c,-120,-120,240,240,54,.2,40,22); rr(c,-120,-120,240,240,54,INDIGO if i==1 else WHITE)
            if i==0: logo(c,0,0,170,1,1)
            elif i==1: text(c,'GAR',0,30,84,700,WHITE,1,'c')
            else: # écran d'ENT schématique
                rr(c,-80,-62,160,108,14,0xFF312E81); rr(c,-70,-52,140,88,8,WHITE)
                for j in range(6): rr(c,-60+j%3*43,-42+j//3*38,34,30,8,GREEN if (j==4 and t>72.7) else 0xFFC7D2FE)
                rr(c,-100,52,200,14,7,0xFF312E81)
            c.restore(); e=eo(g); text(c,l,x,752,44,700,NAVY,e,'c'); text(c,sub,x,798,28,500,GRAY,e,'c','Inter')
        c.restore()
    c.restore()
# ---- plan 5 : Cléo
def s5(c,t):
    light(c,t); e=eo(ph(t,31.85,32.6))
    c.drawCircle(480,560,330*back(e,.8) if e else 0,sk.Paint(AntiAlias=True,Shader=sk.GradientShader.MakeLinear([(200,300),(760,860)],[0xFFE0E7FF,0xFFC7F5E6])))
    cleo(c,'ordinateur',480,880+260*(1-e),640,1.6*math.sin(t*2.2),1,1+.008*math.sin(t*4.4))
    a=eo(ph(t,32.2,32.8)); w1=tw('Cléo, ',78,700); x0=120; text(c,'Cléo, ',x0,170,78,700,INDIGO,a); text(c,'le coach IA',x0+w1,170,78,700,NAVY,a)
    g=back(ph(t,32.6,33.0),1.2) # Cléo est une option payante pour l'établissement
    if g>0:
        xo=x0+tw('Cléo, le coach IA',78,700)+30; wo=tw('En option',42,700)+56; c.save(); c.translate(xo+wo/2,143); c.scale(g,g); rr(c,-wo/2,-36,wo,72,36,GREEN); text(c,'En option',0,15,42,700,NAVY,1,'c'); c.restore()
    im=img(C+'11-cleo-question-et-reponse.png'); g=back(ph(t,32.35,32.8),1.0); fl=4*math.sin(t*1.8)
    if g>0: # question de l'élève
        K=.53; w,h=1137*K,356*K; c.save(); c.translate(1810,60+h+fl); c.scale(g,g); c.translate(-w,-h)
        shadow(c,0,0,w,h,46*K,.2); draw(c,im,(98,721,1137,356),(0,0,w,h),1,46*K); c.restore()
    im2=img(C+'12-cleo-reponse-seule.png'); g2=ph(t,33.3,33.75); a2=eo(ph(t,32.85,33.15))
    if t<33.4: rr(c,1190,290,150,70,35,WHITE,a2*(1-ph(t,33.25,33.4))); [disk(c,1230+i*35,325-7*max(0,math.sin(t*11-i*.9)),8,0xFF94A3B8,a2*(1-ph(t,33.25,33.4))) for i in range(3)]
    if a2>0:
        c.save(); p=sk.Path(); p.addCircle(1120,325,46*back(a2,.8)); c.clipPath(p,True); draw(c,im2,(97,532,166,166),(1120-46,325-46,92,92)); c.restore()
    if g2>0:
        g=back(g2,.7); k=.55; w,hh=1131*k,646
        c.save(); c.translate(1188,272+fl*.7); c.scale(g,g); shadow(c,0,0,w,hh,28,.2); rr(c,0,0,w,hh,28,WHITE)
        c.save(); c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeWH(w,hh),28,28),True); draw(c,im2,(326,612,1131,hh/k),(0,0,w,hh)); c.restore(); rr(c,0,0,w,hh,28,0xFFE0E7FF,1,2); c.restore()
# ---- plan 6 : tableau de bord
def cam(t,keys):
    for (a,*p),(b,*q) in zip(keys,keys[1:]):
        if t<=b:
            u=eio(ph(t,a,b)); return [lerp(x,y,u) if i else math.exp(lerp(math.log(x),math.log(y),u)) for i,(x,y) in enumerate(zip(p,q))]
    return list(keys[-1][1:])
def hl(c,x,y,w,h,a,col=INDIGO,r=16):
    if a>0: 
        g=(1-a)*16; rr(c,x-g,y-g,w+2*g,h+2*g,r,col,a,5); rr(c,x-g,y-g,w+2*g,h+2*g,r,col,.07*a)
def page(c,im,z,fx,fy,a=1,sx=960,sy=470):
    x,y=sx-fx*z,sy-fy*z; draw(c,img(C+im+'.png'),(0,0,3840,2160),(x,y,1920*z,1080*z),a); return lambda px,py,pw,ph_:(x+px*z,y+py*z,pw*z,ph_*z)
def chips(c,t,a):
    L=[('Participation',38.7),('Profils',40.0),('Métiers',41.0)]; q=46; ws=[tw(s,q,700)+70 for s,_ in L]; tot=sum(ws)+2*22; x=960-tot/2; y=66
    if a<=0: return
    shadow(c,x-18,y-16,tot+36,104,52,.25*a,26,12); rr(c,x-18,y-16,tot+36,104,52,WHITE,a)
    for (s,t0),w in zip(L,ws):
        k=eio(ph(t,t0,t0+.3)); rr(c,x,y,w,72,36,INDIGO,k*a); text(c,s,x+w/2,y+51,q,700,mixc(0xFF94A3B8,WHITE,k),a,'c'); x+=w+22
def s6(c,t):
    # 36-37.4 : ordinateur entier ; puis on entre dans l'écran
    e=eo(ph(t,35.9,36.7)); inn=eio(ph(t,37.35,38.2)); light(c,t)
    if inn<1:
        w=lerp(1180,1920*1.0,inn); x=960-w/2; y=lerp(150,0,inn)+(1-e)*700
        z=1
        laptop(c,x,y,w,lambda c,w,h:draw(c,img(C+'01-tableau-de-bord-vue-ensemble.png'),(0,0,3840,2160),(0,0,w,h)))
        return
    c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=0xFFF8FAFC))
    if t<39.75:
        z,fx,fy=cam(t,[(38.2,1,960,470),(38.95,1.62,780,470),(39.8,1.66,790,470)]); R=page(c,'01-tableau-de-bord-vue-ensemble',z,fx,fy)
        hl(c,*R(604,374,344,128),eo(ph(t,38.85,39.2)))
    if t>=39.45:
        u=eio(ph(t,39.45,39.95))
        if t<42.25:
            c.save(); c.translate(0,H*(1-u)); z,fx,fy=cam(t,[(39.4,1.2,960,470),(40.6,1.3,960,475),(42.2,1.36,975,480)]); c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=0xFFF8FAFC)); R=page(c,'04-onglet-eleves',z,fx,fy)
            k1=eo(ph(t,40.0,40.35))*(1-ph(t,40.9,41.1)); k2=eo(ph(t,41.0,41.35)); hl(c,*R(696,284,170,900),k1); hl(c,*R(902,284,360,900),k2,0xFF0FA97F); c.restore()
    if t>=41.9:
        u=eio(ph(t,41.9,42.4)); c.save(); c.translate(0,H*(1-u)); c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=0xFFF8FAFC))
        z,fx,fy=cam(t,[(41.9,1.02,960,480),(43.0,1.08,960,390),(43.9,1.62,1329,360),(44.7,1.64,1329,380),(45.5,1.62,1329,800),(46.2,1.64,1329,806)]); page(c,'05b-analyses-profils-et-domaines',z,fx,fy); c.restore()
    chips(c,t,eo(ph(t,38.25,38.7))*(1-ph(t,45.6,45.9)))
# ---- plan 7
def s7(c,t):
    ROW=(246,554,1428,56)
    if t<49.25:
        c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=0xFFF8FAFC)); z,fx,fy=cam(t,[(46,1.0,960,540),(47.1,1.5,880,582),(49.3,1.56,880,582)])
        R=page(c,'04-onglet-eleves',z,fx,fy,1,960,lerp(540,440,eio(ph(t,46,47.1))))
        d=eio(ph(t,46.8,47.3)); x,y,w,h=R(*ROW)
        if d>0:
            c.save(); c.clipRRect(sk.RRect.MakeRectXY(sk.Rect.MakeXYWH(x,y,w,h),18,18),sk.ClipOp.kDifference,True); c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Color=al(0xFF10123A,.62*d))); c.restore()
            rr(c,x,y,w,h,18,GREEN,d,6)
            bx,by,bw,bh=R(562,566,84,32); g=eo(ph(t,47.3,47.8)); rr(c,bx-6,by-6,bw+12,bh+12,34,INDIGO,g,6)
            u=(t-47.6)%1.1/1.1
            if t>47.6: rr(c,bx-6-26*u,by-6-26*u,bw+12+52*u,bh+12+52*u,34+26*u,INDIGO,.5*(1-u),4)
    u=eio(ph(t,48.75,49.3))
    if u>0:
        c.save(); c.clipRect(sk.Rect.MakeXYWH(W*(1-u),0,W,H)); clip(c,'d',2+(t-48.75)*25,125,1.04+.01*(t-48.75),1,120*(1-u))
        c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Shader=sk.GradientShader.MakeLinear([(0,0),(0,H)],[al(0xFF10123A,.12),al(0xFF10123A,.12),al(0xFF0B1022,.8)],[0,.45,1])))
        a=eo(ph(t,49.3,49.9)); s='Un entretien mieux préparé'; w=tw(s,92,700); text(c,s,960,820+20*(1-a),92,700,WHITE,a,'c'); rr(c,960-w/2,846,w*eo(ph(t,49.6,50.3)),8,4,GREEN); c.restore()
# ---- plan 8
def s8(c,t):
    g=eio(ph(t,51.75,52.45))
    if g<1: s10(c,t+DEC2)
    c.save(); p=sk.Path(); p.addCircle(960,1080,2250*g); c.clipPath(p,True)
    c.drawRect(sk.Rect.MakeWH(W,H),sk.Paint(Shader=sk.GradientShader.MakeLinear([(0,0),(W,H)],[0xFF4F46E5,0xFF4338CA])))
    for x,y,r in((1500,480,520),(1500,480,380)): disk(c,x,y,r*eo(ph(t,52.1,52.9)),WHITE,.06)
    e=eo(ph(t,52.25,53.0)); wv=math.sin((t-52.5)*5.2)*(1-ph(t,58.2,59)) 
    cleo(c,'coucou',1500,905+300*(1-e),790,2.6*wv,1,1)
    a=back(ph(t,52.35,52.85),1.0)
    if a>0: c.save(); c.translate(262,238); c.scale(a,a); rr(c,-82,-82,164,164,40,WHITE); logo(c,0,0,134,ph(t,52.5,53.1),eo(ph(t,52.6,53.1))); c.restore()
    b=eo(ph(t,52.6,53.2)); wordmark(c,376-24*(1-b),278,120,b,True,'l')
    L=['Répondez à cet e-mail','pour voir une','démonstration']
    for i,s in enumerate(L):
        k=eo(ph(t,55.0+i*.16,55.6+i*.16)); text(c,s,180,486+i*112+22*(1-k),98,700,WHITE if i<2 else 0xFF7CF0CF,k)
    s=eo(ph(t,53.2,53.8))*(1-ph(t,54.75,55.0)); text(c,'La plateforme IA',180,520,84,600,WHITE,s); text(c,'qui aide à trouver sa voie',180,620,84,600,0xFFC7D2FE,s)
    c.restore()
def demo(c,t):
    if 23.3<t<24.3 or 36.5<t<48.8: 
        a=1; s='Données de démonstration, élèves fictifs'; w=tw(s,22,500,'Inter')+32; rr(c,W-w-28,1034,w,34,17,0xFF0B1022,.62*a); text(c,s,W-28-w/2,1059,22,500,WHITE,a,'c','Inter')
CUTS=[8,15,23,T0,T0+.4]+[x+DEC for x in(31.9,35.95,46)]+[T1,T1+.6,51.75+DEC2]
def scene(c,t):
    if T0<=t<31.9+DEC: return s9(c,t)
    if T1<=t<51.75+DEC2: return s10(c,t)
    if t>=T0: t-=DEC if t<T1 else DEC2
    (s1 if t<8 else s2 if t<15 else s3 if t<23 else s4 if t<31.9 else s5 if t<35.95 else s6 if t<46 else s7 if t<51.75 else s8)(c,t)
def raw(t,surf):
    c=surf.getCanvas(); c.clear(0xFF0F172A); c.save(); scene(c,t); c.restore(); return surf.toarray(colorType=sk.kRGBA_8888_ColorType)[:,:,:3]
MOVE_=[(15,16.1),(19.1,20.4),(22.4,25.2),(26.4,27),(28,28.6),(35.9,36.8),(37.3,39),(39.4,40),(41.85,42.5),(43,44),(44.7,45.6),(46,47.2),(48.7,49.4),(51.7,53)]
MOVE=[(a,b) if b<T0 else (a+DEC,b+DEC) if b<51 else (a+DEC2,b+DEC2) for a,b in MOVE_]+[(T1,59.3),(62.2,63.1),(68.1,69)]+[(T0,31.7),(34,34.9)]
def render(i,surf):
    t=i/FPS; n=12 if any(a<=t<=b for a,b in MOVE) else 1
    if n==1: f=raw(t,surf)
    else:
        lo=max([0]+[x for x in CUTS if x<=t+1e-6]); acc=np.zeros((H,W,3),np.float32)
        hi=min([D]+[x for x in CUTS if x>t+1e-6])
        for k in range(n): acc+=raw(min(hi-1e-4,max(lo,t+(k/n-.4)*.5/FPS)),surf)
        f=(acc/n+.5).astype(np.uint8)
    o=sk.Surface(W,H); c=o.getCanvas(); c.drawImage(sk.Image.fromarray(np.dstack([f,np.full((H,W),255,np.uint8)]).copy(),colorType=sk.kRGBA_8888_ColorType),0,0); demo(c,t if t<T0 else t-DEC if t>=31.9+DEC else 0); subs(c,t)
    return o.toarray(colorType=sk.kRGBA_8888_ColorType)[:,:,:3].copy()
def cover(play):
    s=sk.Surface(W,H); c=s.getCanvas(); light(c,1)
    logo(c,190,210,130); wordmark(c,275,248,92,al_='l')
    text(c,'L’espace',130,440,112,700,NAVY); text(c,'établissement',130,555,112,700,INDIGO)
    text(c,'La plateforme IA qui aide',130,660,46,500,GRAY); text(c,'à trouver sa voie',130,718,46,500,GRAY)
    laptop(c,1010,240,1130,lambda c,w,h:draw(c,img(C+'01-tableau-de-bord-vue-ensemble.png'),(0,0,3840,2160),(0,0,w,h)))
    cleo(c,'coucou',985,1050,440)
    if play: disk(c,1500,520,88,INDIGO,.95); p=sk.Path(); p.addPoly([(1473,470),(1473,570),(1557,520)],True); c.drawPath(p,sk.Paint(AntiAlias=True,Color=WHITE))
    text(c,'Données de démonstration, élèves fictifs',W-30,1058,22,500,GRAY,1,'r','Inter')
    return s
if __name__=='__main__':
    m=sys.argv[1]; surf=sk.Surface(W,H)
    if m=='stills':
        for x in sys.argv[2].split(','): cv2.imwrite(f'build/st_{float(x):05.2f}.png',render(round(float(x)*FPS),surf)[:,:,::-1])
    elif m=='cover':
        for p,n in((True,'couverture'),(False,'couverture-sans-bouton')): cover(p).makeImageSnapshot().save(f'build/{n}.png',sk.kPNG)
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3]); q=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-crf','8','-pix_fmt','yuv420p','-threads','2',sys.argv[4]],stdin=sp.PIPE)
        for i in range(a,b): q.stdin.write(render(i,surf).tobytes())
        q.stdin.close(); q.wait()
