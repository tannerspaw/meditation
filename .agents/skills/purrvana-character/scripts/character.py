"""Dependency-free authoring helpers for seated, vertex-colored Purrvana GLBs."""
import json, math, struct
from math import sin, cos, pi

def add(a,b): return tuple(x+y for x,y in zip(a,b))
def mul(v,f): return tuple(x*f for x in v)
def unit(v): return mul(v,1/math.hypot(*v))
def cross(a,b):
    x,y,z=a
    i,j,k=b
    return (y*k-z*j,z*i-x*k,x*j-y*i)

class Part:
    def __init__(self):
        self.p,self.n,self.c,self.i=[],[],[],[]

    def surface(self,color,rows,cols,fn):
        rgb=[int(color[j:j+2],16)/255 for j in (0,2,4)]
        linear=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in rgb]
        for j in range(rows+1):
            for k in range(cols):
                p,n=fn(j/rows,2*pi*k/cols)
                a=len(self.p)
                self.p.append(p)
                self.n.append(unit(n))
                self.c.append(linear)
                if j:
                    b=a+1 if k+1<cols else a-k
                    self.i.extend([a-cols,b-cols,a,b-cols,b,a])

    def oval(self,color,center,radii,tilt=0):
        """Radii xyz. Tilt in radians around Z."""
        def rot(x,y,z): return (x*cos(tilt)-y*sin(tilt),x*sin(tilt)+y*cos(tilt),z)
        def fn(t,u):
            a=(t-.5)*pi
            v=cos(a)*sin(u),sin(a),cos(a)*cos(u)
            return add(center,rot(*(x*r for x,r in zip(v,radii)))),rot(*(x/r for x,r in zip(v,radii)))
        self.surface(color,12,20,fn)

    def curve(self,color,points,r):
        """Smooth Bezier stroke with rounded ends."""
        def at(t):
            p=points
            while len(p)>1:
                p=[add(mul(a,1-t),mul(b,t)) for a,b in zip(p,p[1:])]
            return p[0]
        def fn(t,u):
            tangent=unit(add(at(t+.001),mul(at(t-.001),-1)))
            x=unit(cross(tangent,(0,0,1) if abs(tangent[2])<.95 else (0,1,0)))
            y=cross(tangent,x)
            normal=add(mul(x,cos(u)),mul(y,sin(u)))
            return add(at(t),mul(normal,r)),normal
        self.surface(color,14,10,fn)
        for p in (points[0],points[-1]): self.oval(color,p,(r,r,r))

class Character:
    def __init__(self):
        self.base,self.body,self.head,self.tail=Part(),Part(),Part(),Part()

    def save(self,path,name):
        data=bytearray()
        doc=dict(asset=dict(version='2.0',generator='Purrvana Character Kit'),scene=0,
                 scenes=[dict(name=name,nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],
                 materials=[dict(pbrMetallicRoughness={'metallicFactor':0,'roughnessFactor':.88})])
        def field(values,indices=False):
            i=len(doc['accessors'])
            buf=struct.pack('<'+str(len(values))+'I',*values) if indices else b''.join(struct.pack('<3f',*v) for v in values)
            doc['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=len(buf),target=34963 if indices else 34962))
            data.extend(buf)
            acc=dict(bufferView=i,count=len(values),type='SCALAR' if indices else 'VEC3',componentType=5125 if indices else 5126)
            if not indices:
                acc.update(min=list(map(min,zip(*values))),max=list(map(max,zip(*values))))
            doc['accessors'].append(acc)
            return i
        for part,label,pivot,parent in [(self.base,'Seat',(0,0,0),None),(self.body,'Breath',(0,.45,0),None),
                                        (self.head,'Head',(0,1.6,0),1),(self.tail,'Tail',(0,.3,-.35),None)]:
            if not part.p:
                if part is self.base or part is self.body: raise ValueError('Add both seated and breathing geometry')
                continue
            i=len(doc['nodes'])
            translation=pivot if parent is None else add(pivot,(0,-.45,0))
            doc['nodes'].append(dict(name=label,translation=translation,mesh=i))
            if parent is None: doc['scenes'][0]['nodes'].append(i)
            else: doc['nodes'][parent]['children']=[i]
            attrs=dict(POSITION=field([add(p,mul(pivot,-1)) for p in part.p]),NORMAL=field(part.n),COLOR_0=field(part.c))
            doc['meshes'].append(dict(primitives=[dict(attributes=attrs,indices=field(part.i,True),material=0)]))
        doc['buffers']=[dict(byteLength=len(data))]
        info=json.dumps(doc,allow_nan=False,separators=(',',':')).encode()
        info+=b' '*(-len(info)%4)
        with open(path,'wb') as out:
            out.write(struct.pack('<4s4I',b'glTF',2,28+len(info)+len(data),len(info),0x4e4f534a))
            out.write(info+struct.pack('<I4s',len(data),b'BIN\0')+data)
