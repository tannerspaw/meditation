"""Rhapsody • seated winged traveller. Python 3.9+, optional Node.js for soft occlusion.
Run: python rhapsody.py Rhapsody.glb
Coordinates are Y-up, facing +Z. The three groups use the Purrvana kit's pivots.
"""
import sys, math, shutil, subprocess
from pathlib import Path
from math import sin, cos, pi, sqrt, exp
from character import Character, add, mul, unit, cross
from functools import lru_cache

model=Character()
seat, coat, head = model.base, model.body, model.head
skin, warm, blush = 'FFDDC4','F3AC94','FF998D'
hair, milk, pearl, periwinkle = 'EFF3FF','FFFCFF','D5DEF6','AAB7D8'
gold, honey, light = 'F7B841','C37424','FFE396'
red, ruby, shade = 'D33340','A21E38','77172F'
blue, sky, aqua = '228BBF','4CC0E6','06DBDD'
ink, lash, leather = '33212B','48252C','633A2F'
white, seam = 'F9F8FF','B3B8D5'
Z=(0,0,1)
Y=(0,1,0)

def sub(a,b): return tuple(i-j for i,j in zip(a,b))
def lerp(a,b,t): return tuple(i+(j-i)*t for i,j in zip(a,b))
def clamp(t): return max(0,min(1,t))
@lru_cache(None)
def rgb(c):
    return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)
                 for v in [int(c[i:i+2],16)/255 for i in (0,2,4)])
def color(c):return rgb(c) if isinstance(c,str) else c
def mix(a,b,t):return lerp(color(a),color(b),clamp(t))
def spline(points,n=2):
    out=[]
    for i,(b,c) in enumerate(zip(points,points[1:])):
        a,d=points[max(0,i-1)],points[min(len(points)-1,i+2)]
        for j in range(n):
            t=j/n
            out.append(tuple(x+t*.5*((y-w)+t*((2*w-5*x+4*y-z)+t*(-w+3*x-3*y+z)))
                             for w,x,y,z in zip(a,b,c,d)))
    return out+[points[-1]]

def grid(p,rings,paint,reverse=False,loop=False,flat=False):
    # Rings wind CCW looking down the path, with normals along the outer surface.
    m,n=len(rings),len(rings[0])
    ix=len(p.p)
    for j,row in enumerate(rings):
        for k,q in enumerate(row):
            p.p.append(q)
            p.n.append((0,0,0))
            p.c.append(color(paint(j/(m-1),2*pi*k/n,q) if callable(paint) else paint))
    for j in range(m if loop else m-1):
        for k in range(n):
            a=ix+j*n+k
            b=ix+j*n+(k+1)%n
            c=ix+((j+1)%m)*n+k
            d=ix+((j+1)%m)*n+(k+1)%n
            for i,l,h in ((a,b,c),(b,d,c)):
                if reverse:l,h=h,l
                normal=cross(sub(p.p[l],p.p[i]),sub(p.p[h],p.p[i]))
                if math.hypot(*normal)<1e-13:continue
                normal=unit(normal)
                if flat:
                    for v in (i,l,h):
                        p.i.append(len(p.p));p.p.append(p.p[v]);p.n.append(normal);p.c.append(p.c[v])
                else:
                    p.i.extend((i,l,h))
                    for v in (i,l,h): p.n[v]=add(p.n[v],normal)
    if not flat:
        for v in range(ix,len(p.p)):
            p.n[v]=unit(p.n[v]) if math.hypot(*p.n[v])>1e-8 else Y

def loft(p,c,rows,k=16,n=1,shape=None,flat=False):
    # horizontal sections (y, width, depth, z, x)
    rings=[]
    for y,w,d,z,x in spline(rows,n):
        row=[]
        for i in range(k):
            a=2*pi*i/k
            v=(x+w*sin(a),y,z+d*cos(a))
            row.append(shape(v,a) if shape else v)
        rings.append(row)
    grid(p,rings,c,flat=flat)

def ball(p,c,pos,r,k=12,n=8,tilt=0):
    if isinstance(r,(float,int)):r=(r,r,r)
    x,y,z=pos
    def rot(v,a):
        u,b,h=sub(v,pos)
        return x+u*cos(tilt)-b*sin(tilt), y+b*cos(tilt)+u*sin(tilt), h+z
    loft(p,c,[(y+sin(a)*r[1],r[0]*cos(a),r[2]*cos(a),z,x) for a in
              [(i/n-.5)*pi for i in range(n+1)]],k,shape=rot)

def sweep(p,c,keys,k=10,n=2,axis=Z,loop=False,warp=None):
    # centerline (xyz) with two local radii, axis indicates preferred depth direction
    path=spline(keys,n)
    rings=[]
    for i,v in enumerate(path):
        tangent=unit(sub(path[(i+1)%len(path) if loop else min(i+1,len(path)-1)][:3],
                         path[i-1 if i or loop else 0][:3]))
        side=unit(cross(axis,tangent))
        top=cross(tangent,side)
        w=max(.00015,v[3])
        d=max(.00015,v[4]) if len(v)>4 else w
        row=[]
        for j in range(k):
            a=j*2*pi/k
            u,h=w*cos(a),d*sin(a)
            if warp:u,h=warp(i/(len(path)-1),a,u,h)
            row.append(add(v[:3],add(mul(side,u),mul(top,h))))
        rings.append(row)
    grid(p,rings,c,loop=loop)

def line(p,c,pts,r,k=7,n=2,axis=Z,loop=False):
    sweep(p,c,[(*v,r) for v in pts],k,n,axis,loop)
def pair(s,pts):return [(s*x,*rest) for x,*rest in pts]
def gem(p,x,y,z,r,h,c=aqua):
    loft(p,lambda t,a,q:mix('006494',c,.26+.68*(1-t)+.17*cos(a*3)),
        [(y+h,0,0,z,x),(y+.1*h,r,r*.8,z,x),(y-.39*h,r*.87,r*.7,z,x),(y-h,0,0,z,x)][::-1],6,flat=True)
    ball(p,'B6FFFF',(x-r*.31,y+.18*h,z+.71*r),(.14*r,.22*h,.09*r),6,4)

# A gently tapered chin, broad cheeks and a painted flush.
profile=[(1.594,.004,.005,.198,0),(1.611,.070,.092,.152,0),
 (1.655,.164,.187,.107,0),(1.729,.269,.278,.067,0),
 (1.82,.338,.332,.045,0),(1.92,.377,.367,.033,0),
 (2.025,.392,.38,.026,0),(2.16,.39,.38,.017,0),(2.285,.352,.33,.01,0),
 (2.39,.247,.243,0,0),(2.46,.002,.002,0,0)]
face=spline(profile,3)
def facez(x,y):
    for a,b in zip(face,face[1:]):
        if a[0]<=y<=b[0]:
            _,w,d,z,_=lerp(a,b,(y-a[0])/(b[0]-a[0]))
            return z+d*sqrt(max(0,1-(x/w)**2))
    raise ValueError(y)
def cheeks(t,a,v):
    x,y,z=v
    f=exp(-((abs(x)-.225)/.082)**2-((y-1.849)/.053)**2)
    return mix(skin,blush,.59*f if z>.1 else .02)
loft(head,cheeks,face,48)
for s in (-1,1):
    ball(head,warm,(s*.368,1.873,.053),(.079,.108,.063),12,8,-s*.36)
    ball(head,skin,(s*.374,1.882,.068),(.07,.1,.056),12,8,-s*.36)
    ball(head,'E99583',(s*.385,1.876,.111),(.04,.065,.018),10,6,-s*.36)
    # closed, tapered eyelids and fine raised brows
    for c,points in [(lash,[(.072,1.938,.001),(.106,1.916,.008),(.161,1.905,.0115),(.218,1.914,.012),(.252,1.933,.009),(.273,1.952,.0005)]),
      ('89565A',[(.083,2.073,.001),(.122,2.097,.008),(.174,2.107,.009),(.22,2.1,.005),(.256,2.085,.0005)]),
      (lash,[(.23,1.923,.005),(.252,1.925,.005),(.27,1.936,.0005)])]:
        path=[(s*x,y,facez(x,y)+.005,r,r*.63) for x,y,r in points]
        sweep(head,c,path,7,3)
    for i in range(3):
        x=.198+i*.022
        y=1.847+.005*i
        line(head,'F5968A',[(s*u,v,facez(u,v)+.002) for u,v in [(x-.006,y-.009),(x+.006,y+.009)]],.0024,5,1)
    # Round wire frames are slightly wrapped at the temples.
    hoop=[(s*(.17+.142*cos(a)),1.94+.146*sin(a),.387-.053*cos(a))
        for a in [2*pi*i/48 for i in range(48)]]
    line(head,ink,hoop,.0093,8,1,loop=True)
    line(head,ink,pair(s,[(.304,1.966,.335),(.345,1.969,.305),(.4,1.976,.157),(.406,1.95,.021)]),.009,7,3,Y)
    ball(head,gold,(s*.322,1.966,.336),(.014,.013,.011),8,6)
    # suspended turquoise and gold earrings
    ball(head,gold,(s*.383,1.803,.116),.022,9,6)
    line(head,honey,pair(s,[(.383,1.81,.114),(.39,1.736,.15),(.397,1.665,.163)]),.005,6)
    gem(head,s*.393,1.674,.164,.026,.061)
    line(head,gold,pair(s,[(.39,1.78,.144),(.422,1.738,.151),(.392,1.696,.156),(.358,1.737,.151)]),.006,6,1,loop=True)
    gem(head,s*.391,1.738,.151,.018,.03,'38C6FF')
line(head,ink,[(-.035,1.947,.438),(-.019,1.96,.444),(0,1.963,.446),(.019,1.96,.444),(.035,1.947,.438)],.0085,8)
ball(head,'FFCFB1',(0,1.851,.38),(.017,.021,.017))
smile=[(-.077,1.755,.0005),(-.057,1.742,.005),(-.022,1.74,.005),(0,1.748,.004),(.022,1.74,.005),(.057,1.742,.005),(.077,1.755,.0005)]
sweep(head,'974D4A',[(x,y,facez(x,y)+.004,r) for x,y,r in smile],6,3)


# Scalloped hairline and rounded crown
cap=[]
for j in range(13):
    row=[]
    for i in range(40):
        a=2*pi*i/40
        b=abs((a+pi)%(2*pi)-pi)
        low=.38+.15*sin(4*b)-1.53*clamp((b-.7)/1.36)
        u=low+(pi/2-low)*j/12
        row.append((.449*cos(u)*sin(a),2.047+.51*sin(u),-.026+.452*cos(u)*cos(a)))
    cap.append(row)
grid(head,cap,lambda t,a,p:mix(periwinkle,hair,t*1.6))
def lock(keys,c=hair,axis=Z,k=10,n=2):
    def silk(t,a,q):
        return mix(periwinkle,c,.69+.22*sin(a)+.08*cos(a*3)+.11*sin(t*4))
    sweep(head,silk,keys,k,n,axis)
# Draped hair behind the shoulders
for i in range(-5,6):
    a=i*.278
    dx,dz=sin(a),-cos(a)
    drop=.96+.23*(i/5)**2+.045*cos(3*i)
    keys=[(.045,2.532,.0,.057,.036),(.257,2.439,0,.117,.066),
          (.404,2.245,-.013,.121,.08),(.434,1.988,-.045,.121,.081),
          (.424,1.756,-.081,.124,.078),(.443,1.545,-.134,.131,.076),
          (.514,1.29+.09*abs(dx),-.162,.117,.063),(.56,drop+.095,-.182,.062,.037),
          (.507,drop,-.168,.001,.001)]
    lock([(r*dx+.026*sin(y*8+i),y,r*dz+z,w,d) for r,y,z,w,d in keys],
         pearl if i%2 else hair,(dx,0,dz),10)
for s in (-1,1):
    # Folded-back part, winged bangs and flyaways
    lock(pair(s,[(.012,2.204,.39,.005,.013),(.07,2.341,.374,.081,.072),
      (.171,2.426,.272,.111,.095),(.258,2.434,.122,.123,.091),(.328,2.366,-.08,.086,.071),
      (.36,2.19,-.21,.002,.003)]),hair,(s*.5,1,.3),12,3)
    lock(pair(s,[(.002,2.18,.401,.002,.003),(.073,2.283,.396,.075,.061),
      (.167,2.322,.367,.107,.091),(.263,2.268,.31,.123,.088),(.348,2.149,.261,.109,.071),
      (.441,2.036,.218,.078,.054),(.531,1.995,.17,.034,.024),(.613,1.986,.127,.001,.001)]),milk,Z,12,3)
    lock(pair(s,[(.182,2.36,.265,.022,.02),(.291,2.251,.272,.083,.069),
      (.33,2.121,.256,.078,.061),(.383,2.007,.224,.073,.058),
      (.442,1.918,.199,.046,.042),(.533,1.866,.164,.001,.001)]),hair)
    lock(pair(s,[(.131,2.52,.055,.022,.024),(.306,2.41,.133,.078,.067),(.403,2.241,.138,.097,.069),
      (.439,2.042,.103,.071,.064),(.49,1.899,.061,.047,.044),(.558,1.757,.047,.022,.024),
      (.536,1.653,.07,.001,.002)]),milk)
    lock(pair(s,[(.407,2.16,-.023,.049,.044),(.428,1.973,-.011,.083,.057),
        (.449,1.748,-.026,.084,.07),(.521,1.547,-.047,.097,.06),(.648,1.38,-.069,.062,.039),
        (.677,1.233,-.044,.003,.002)]),milk)
    lock(pair(s,[(.313,2.095,.21,.021,.021),(.341,1.941,.198,.049,.045),(.331,1.782,.215,.044,.042),
        (.301,1.653,.242,.034,.035),(.306,1.552,.275,.001,.002)]),milk)
    # Braid lobes alternate over the centerline, with tapered ribbon ends
    for j in range(5):
        t=j/5
        y=1.727-.107*j
        x=.3-.017*t
        z=.203+.153*sin(t*1.53)
        zn=.203+.153*sin((t+.2)*1.53)
        for side in (-1,1):
            f=side*(-1)**j
            lock(pair(s,[(x+.013*side,y+.051,z-.022,.019,.025),
                (x+.032*side,y-.001,z+.017*f,.043,.048),
                (x+.026*side,y-.058,(z+zn)/2+.024*f,.045,.047),
                (x-.014*side,y-.115,zn+.011*f,.023,.025)]),milk if f==1 else hair,k=9)
    x,z=s*.285,.357
    loft(head,gold,[(1.149,.042,.04,z,x),(1.154,.05,.052,z,x),(1.204,.05,.052,z,x),(1.213,.044,.04,z,x)],12)
    lock(pair(s,[(.285,1.174,.356,.03,.037),(.296,1.10,.366,.06,.064),
      (.316,1.023,.382,.057,.055),(.308,.955,.396,.03,.028),(.269,.9,.404,.002,.002)]),milk)
# A single windswept wisp
lock([(.04,2.37,.319,.024,.032),(-.017,2.516,.206,.045,.039),(-.149,2.57,.119,.042,.03),
      (-.285,2.526,.069,.021,.016),(-.409,2.4,.067,.001,.001)],milk,n=3)

# Three small vanes tucked into the right side of the crown
def plume(tip,w,c,shadow,offset):
    start=(.337,2.304,.072+offset)
    end=tip
    path=[]
    for j in range(13):
        t=j/12
        x,y,z=lerp(start,end,t)
        f=sin(t*pi)
        path.append((x-.027*f,y+.018*f,z+.021*f,w*f**.82*(.63 if j==8 else 1)+.0004,.017*f+.001))
    sweep(head,lambda t,a,q:mix(shadow,c,.48+.45*t-.27*cos(a)),path,8,1)
    line(head,shadow,[(x,y,z+d) for x,y,z,r,d in path[:-2]],.0036,5,1)
plume((.665,2.702,.052),.062,'ED4544','961934',-.03)
plume((.491,2.797,.084),.067,'F65044','A3182A',.004)
plume((.718,2.531,.129),.056,'08C3D1','006884',.039)

# Neck and scoop-neck blue shirt
loft(coat,lambda t,a,q:mix(warm,skin,.88-t**3),[
 (1.256,.28,.231,.024,0),(1.327,.265,.249,.022,0),(1.409,.243,.204,.019,0),(1.465,.204,.172,.019,0),
 (1.526,.137,.141,.027,0),(1.729,.137,.131,.034,0)],22)
shirt=[(.526,.355,.255,.004,0),(.625,.39,.286,.008,0),(.741,.387,.296,.009,0),
 (.79,.401,.327,.009,0),(.855,.39,.308,.009,0),(1.01,.368,.288,.012,0),
 (1.225,.389,.281,.008,0),(1.322,.408,.271,.007,0),(1.388,.361,.238,.004,0),(1.459,.283,.191,.002,0)]
def scoop(q,a):
    x,y,z=q
    w=clamp((y-1.225)/.234)*max(0,cos(a))**3
    return (x,y-.148*w,z+.091*w)
loft(coat,lambda t,a,v:mix('126696',blue,.89+.14*cos(3*a)-.23*cos(9*t)),shirt,40,2,scoop)
line(coat,'176E9F',[scoop((.283*sin(a),1.459,.002+.191*cos(a)),a)
    for a in [i*pi/40 for i in range(-13,14)]],.011,8,1)
for s in (-1,1):

    line(coat,light,pair(s,[(.183,1.472,.118),(.151,1.39,.227),(.121,1.318,.281),(.08,1.25,.304),(0,1.164,.317)]),.0055,6,3)
ball(coat,gold,(0,1.164,.317),.024,10,6)
gem(coat,0,1.078,.32,.038,.077)
# Brown belt with sculpted buckle
loft(coat,leather,[(.602,.38,.291,.012,0),(.613,.413,.304,.012,0),(.714,.406,.308,.012,0),(.729,.375,.293,.012,0)],32)
def rectangle(x,y,z,w,h,r):
    return [(x+u*(w-r)+r*cos(a),y+v*(h-r)+r*sin(a),z)
            for j,(u,v) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)])
            for a in [(j+i/4)*pi/2 for i in range(5)]]
line(coat,gold,rectangle(0,.663,.33,.085,.059,.023),.015,8,1,loop=True)
ball(coat,honey,(0,.663,.327),(.078,.056,.015),12,6)
ball(coat,gold,(0,.663,.336),(.058,.046,.012),12,6)
for s in (-1,1):
    ball(coat,honey,(s*.155,.669,.302),.011,7,5)

# Open robe shell. The gold bands follow both front edges to the lap.
robe=[(.301,.682,.421,.016,.54),(.47,.568,.397,.01,.522),(.615,.453,.35,0,.545),
 (.8,.427,.346,.006,.493),(1.05,.418,.312,.007,.475),(1.259,.459,.32,.004,.412),
 (1.376,.48,.296,0,.398),(1.452,.397,.251,0,.465),(1.516,.241,.188,0,.753),
 (1.551,.191,.17,0,1.005)]
rings=[]
for y,w,d,z,b in spline(robe,2):
    angles=[b,b+.025,b+.123,b+.146]+[b+.146+(2*pi-2*(b+.146))*i/28 for i in range(1,28)]
    angles+= [2*pi-u for u in angles[:4][::-1]]
    row=[]
    for a in angles:
        r=1+.016*cos(12*a+y*3)
        row.append((w*r*sin(a),y,z+d*r*cos(a)))
    rings.append(row+[(.938*x,h,.936*f) for x,h,f in row[::-1]])
def silk(t,a,q):
    j=round(a*len(rings[0])/(2*pi))
    if j>=len(rings[0])//2:return shade
    j=min(j,len(rings[0])//2-1-j)
    if j<=2:return honey if j==0 else gold
    return mix(ruby,red,.46+.54*t)
grid(coat,rings,silk)
for s in (-1,1):
    line(coat,light,[(s*x,y,z) for x,y,z in [r[1] for r in rings]],.005,6,1)


# Wide sleeves, with a recessed lining and a turned gold edge
arm_begin=len(coat.p)
for s in (-1,1):
    keys=pair(s,[(.305,1.36,0,.076,.073),(.406,1.313,.005,.163,.15),
       (.48,1.188,.008,.177,.165),(.544,.989,.046,.173,.178),
       (.591,.839,.116,.171,.168),(.659,.75,.207,.184,.183),
       (.697,.728,.255,.19,.189),(.735,.717,.303,.193,.198)])
    def folds(t,a,x,y):
        v=1+.038*cos(6*a+t*2)*sin(pi*t)
        return x*v,y*v
    sweep(coat,lambda t,a,q:mix(ruby,red,.69+.24*cos(a)),keys,18,2,(s*.68,.54,-.52),warp=folds)
    # Cuff sections are perpendicular to the forearm, widening toward the opening.
    rings=[]
    for t,w,d in [(-.127,.183,.184),(-.044,.21,.22),(-.032,.217,.227),(.016,.22,.233),
                  (.026,.217,.23),(.026,.198,.208),(.015,.196,.205),(-.043,.187,.191),(-.102,.102,.118),(-.113,.014,.016)]:
        rings.append([(s*(.791+.62*t+.7846*w*cos(a)),.713+d*sin(a),.374+.7846*t-.62*w*cos(a))
                      for a in [2*pi*j/20 for j in range(20)]])
    grid(coat,rings,lambda t,a,v:[red,red,gold,gold,light,gold,honey,shade,shade,shade][round(t*9)],reverse=s<0)
    # Local palm axes: forward from wrist, across toward pinky, normal to palm.
    # The fingers follow separate arcs from the metacarpals, with a relaxed thumb.
    def hand(u,v,h):
        a=.68
        side=v*cos(.31)-h*sin(.31)
        return (s*(.805+u*cos(a)+side*sin(a)),.74+v*sin(.31)+h*cos(.31)+.053*u,
                .417+u*sin(a)-side*cos(a))
    up=(s*(-sin(.31)*sin(.68)),cos(.31),sin(.31)*cos(.68))
    def handpath(data):
        return [(*hand(u,v,h),w,d) for u,v,h,w,d in data]
    sweep(coat,skin,handpath([(-.145,0,.014,.069,.069),(-.05,0,.006,.062,.056),
      (.008,0,0,.057,.046),(.071,-.004,-.005,.074,.044),
      (.12,.002,-.006,.087,.04),(.152,0,-.004,.078,.032),(.171,-.01,-.004,.048,.022),
      (.176,-.012,-.003,.006,.005)]),14,2,up)
    for v,length,r,spread,bend in [(-.061,.123,.022,-.006,.056),(-.019,.14,.022,.001,.064),
            (.023,.129,.0205,.006,.063),(.062,.102,.018,.012,.057)]:
        finger=[(.116,v*.91,-.008,r*1.05,r*1.18),(.153,v,-.006,r,r*1.04),
            (.154+length*.39,v+spread*.5,.004,r*.94,r*.98),
            (.154+length*.69,v+spread,bend*.44,r*.9,r*.91),
            (.154+length*.816,v+spread,bend*.84,r*.83,r*.86),
            (.154+length*.803,v+spread*.83,bend*1.13,r*.75,r*.78),
            (.154+length*.74,v+spread*.65,bend*1.265,r*.47,r*.48),
            (.154+length*.687,v+spread*.59,bend*1.30,.001,.001)]
        sweep(coat,lambda t,a,q:mix(skin,'FFBFAB',.29*t*t),handpath(finger),9,2,
              (s*sin(.68),0,-cos(.68)))
    sweep(coat,skin,handpath([(.019,-.014,0,.029,.03),(.065,-.045,.012,.038,.032),
       (.099,-.075,.021,.031,.029),(.13,-.102,.04,.025,.024),(.155,-.119,.063,.023,.021),
       (.177,-.119,.077,.019,.019),(.188,-.113,.082,.012,.012),(.193,-.109,.083,.001,.001)]),
       10,2,up)

for j in range(arm_begin,len(coat.p)):
    x,y,z=coat.p[j]
    coat.p[j]=(x,y+.053*clamp((1.27-y)/.42),z)

# Seated legs. Each pair of separate lofts meets at the kneecap.
# The nearer shin crosses over the far foot, the far shin tucks beneath it.
ball(seat,white,(0,.333,0),(.501,.332,.327),20,10)
for s in (-1,1):
    front=s==1
    def trousers(rows,c,subdiv=2):
        # Cross sections normal to X, with a slight bias for the hanging fabric.
        rings=[]
        data=spline(rows,subdiv)
        for j,(x,y,z,h,d,bias) in enumerate(data):
            ring=[]
            for i in range(24):
                a=i*pi/12
                fold=1+.021*sin(5*a+2*x)+.012*cos(7*a-3*x)
                v=h*sin(a)*fold
                u=d*cos(a)*fold
                ring.append((s*(x+bias*v),y+v,z+u))
            rings.append(ring)
        grid(seat,rings,c,reverse=s>0)
    def twill(t,a,q):
        return mix('BDC7E2',white,.80+.12*sin(a)+.07*cos(4*a+t*6))
    # Upper leg flares out from the hip and rises toward a rounded knee.
    trousers([(.025,.332,.012,.182,.16,0),(.239,.312,.036,.261,.23,0),
      (.446,.307,.081,.274,.245,0),(.608,.318,.149,.238,.242,.04),
      (.756,.33,.236,.195,.219,.065),(.883,.353,.332,.178,.212,.075),
      (.956,.368,.389,.18,.199,.055),(1.035,.367,.409,.16,.17,.03),
      (1.098,.363,.418,.105,.115,0),(1.126,.361,.418,0,0,0)],twill,3)
    if front:
        def shin(x):
            return .196+.218*x,.936-.482*x
    else:
        def shin(x):
            return .165+.222*x,.61-.174*x
    def section(x,h,d,dy=0,dz=0,bias=-.19):
        y,z=shin(x)
        return (x,y+dy,z+dz,h,d,bias)
    def cotton(t,a,q):
        base=mix('D7DEF4',white,.77+.19*sin(a)+.07*cos(6*a-3*t))
        if front:return base
        return mix('9DAACF',base,.46+.41*clamp((abs(q[0])-.15)*1.5))
    # Calf has its widest point near the knee. Wrinkles bunch at the turned cuff.
    trousers([section(-.192,.095,.11),section(-.127,.119,.128),
      section(-.059,.14,.146),section(.022,.136,.142),
      section(.098,.142,.142),section(.254,.135,.149),
      section(.491,.155,.172),section(.655,.167,.187),
      section(.767,.158,.173,-.001,.004),
      section(.875,.177,.187,-.004,.015,-.05),
      (.961,.369,.452,.185,.204,.04),(1.04,.37,.452,.164,.177,.03),
      (1.106,.365,.449,.104,.115,.01),(1.136,.36,.445,0,0,0)],cotton,3)
    def hem(t,a,q):
        return mix(seam,white,(.94 if front else .55) if .21<t<.8 else .38)
    trousers([section(-.168,.032,.034),section(-.201,.094,.106),section(-.217,.12,.134),
      section(-.208,.134,.148),section(-.186,.138,.152),
      section(-.086,.153,.164),section(-.07,.154,.165),
      section(-.059,.146,.158),section(-.059,.134,.14)],hem,1)
    # Sandals lie on the outer edges of the feet. The back foot tucks in lower.
    def foot(x,y,h):
        if front:
            return (-s*(x-.036),.142-.055*(x-.22)+.83*y-.56*h,1.006+.56*y+.83*h-.112*(x-.22))
        return (-s*(x-.042),.099-.036*(x-.22)+.79*y-.24*h,.608+.255*y+.81*h-.193*(x-.22))
    def shoe(c,sections,k=12):
        grid(seat,[[foot(x,y+d*sin(a),w*cos(a)) for a in [i*2*pi/k for i in range(k)]]
              for x,y,w,d in sections],c,reverse=s<0)
    shoe(leather,[(.218,-.063,.001,.002),(.234,-.064,.072,.024),(.279,-.069,.101,.029),
       (.417,-.078,.108,.031),(.553,-.078,.133,.031),(.633,-.075,.112,.029),
       (.659,-.072,.067,.024),(.667,-.068,.001,.003)])
    shoe(skin,[(.191,.04,.081,.068),(.281,.05,.098,.095),(.338,.043,.101,.09),(.412,.026,.096,.074),
       (.494,.007,.114,.061),(.541,.004,.116,.053),(.572,.002,.102,.035),(.585,0,.018,.018)])
    for j in range(5):
        x=.6-.012*j
        h=.084-j*.044
        r=[.035,.026,.023,.021,.019][j]
        ball(seat,'FFCFB3',foot(x,-.006,h),(.045 if not j else .036,r,r),9,6)
    for j in (-1,1):
        line(seat,'754337',[foot(x,y,w) for x,y,w in [(.426,-.065,.107*j),(.445,.023,.111*j),
             (.483,.075,.077*j),(.547,.061,.049),(.572,.02,.049)]],.019,8,2,axis=(1,0,0))
    ball(seat,gold,foot(.539,.073,.042),.016,8,5)

# Compress the lowest cloth and sole edges against the floor.
for i,(x,y,z) in enumerate(seat.p):
    if y<.035:
        seat.p[i]=(x,.035*clamp((y+.012)/.047)**1.7,z)

# Layered wings. Lower courses form the long primary feathers, then smaller coverts.
def feather(s,points,w,d,root,tip,k=8,n=2):
    path=[]
    for j,q in enumerate(points):
        f=[.045,.8,1,.76,.39,.004][j]
        path.append((*q,w*f,d*f**.67))
    def vane(t,a,q):
        c=mix(root,tip,t**1.7)
        return mix('66152F',c,.79+.17*abs(sin(a))+.09*cos(a))
    sweep(coat,vane,pair(s,path),k,n)
for s in (-1,1):
    for i in range(7):
        v=i/6
        x=.535+.798*v
        y=.539-.495*sin(1.41*v)+.42*v**11
        z=-.376-.237*v
        feather(s,[(.226+.62*v,1.354+.396*v,-.266-.304*v),
          (.353+.619*v,1.256+.272*v,z),(.46+.638*v,1.046+.172*v,z-.066),
          (x-.089,y+.44,z-.095),(x-.01,y+.169,z-.079),(x,y,z-.021)],
          .132,.062,'8D142D','D36469',10)
    for i in range(6):
        v=i/5
        x=.508+.843*v
        y=.875-.294*sin(2.7*v)+.066*v
        z=-.292-.257*v
        feather(s,[(.236+.64*v,1.417+.321*v,z),(.339+.631*v,1.35+.257*v,z-.008),
            (.421+.697*v,1.171+.195*v,z-.032),(x-.081,y+.247,z-.046),
            (x-.033,y+.097,z-.052),(x,y,z-.055)],.143,.057,'AA1931','D43641')
    # Upper arch, tucked against the back
    sweep(coat,lambda t,a,q:mix(ruby,'E84245',t),pair(s,[(.167,1.292,-.191,.08,.065),
        (.433,1.338,-.317,.176,.117),(.659,1.475,-.419,.208,.124),(.822,1.644,-.491,.188,.113),
        (.925,1.744,-.544,.144,.102),(1.059,1.589,-.58,.153,.095),
        (1.142,1.359,-.606,.113,.069),(1.192,1.21,-.611,.004,.002)]),14,3)
    for side in (1,-1):
        for i in range(6):
            v=i/5
            x=.479+.79*v
            y=1.044+.14*v+.055*cos(6*v)
            z=-.328-.248*v+side*.107
            feather(s,[(.345+.527*v,1.41+.404*v,z-side*.043),
                (.355+.594*v,1.391+.342*v,z),(.389+.67*v,1.305+.261*v,z+.017*side),
                (x-.088,y+.114,z+.008*side),(x-.032,y+.048,z-.01*side),(x,y,z-.04*side)],
                .111,.047,'C52437','EE4647',8,1)
        for i in range(3):
            v=i/2
            z=-.493+.125*side
            feather(s,[(.862,1.784,z-.046*side),(.859+.069*v,1.756,z),
                (.83+.16*v,1.668,z+.013*side),(.773+.29*v,1.55+.057*v,z-.015),
                (.74+.37*v,1.479+.086*v,z-.024),(.702+.444*v,1.41+.115*v,z-.036)],
                .095,.039,'DE303B','ED4B48',8,1)

def export(path):
    # Remove vertices which were only used to calculate faceted jewelry.
    for p in (seat,coat,head):
        used=sorted(set(p.i))
        mapping={old:i for i,old in enumerate(used)}
        p.i=[mapping[i] for i in p.i]
        p.p,p.n,p.c=([arr[i] for i in used] for arr in (p.p,p.n,p.c))
        print(len(p.i)//3,'triangles')
    model.save(path,'Rhapsody')
    baker=Path(__file__).with_name('occlusion.js')
    if baker.exists() and shutil.which('node') and '--quick' not in sys.argv:
        subprocess.run(['node',str(baker),str(path)],check=True)
if __name__=='__main__':
    export(Path(sys.argv[1] if len(sys.argv)>1 else 'Rhapsody.glb'))
