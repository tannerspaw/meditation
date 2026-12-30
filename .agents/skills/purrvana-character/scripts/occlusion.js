// Optional offline ambient occlusion baker for the Purrvana kit. Node, no packages.
const fs=require("fs")
function read(file,inhale=0){
 const buf=fs.readFileSync(file), len=buf.readUInt32LE(12), g=JSON.parse(buf.subarray(20,20+len))
 function field(i){
   const a=g.accessors[i], offset=28+len+g.bufferViews[a.bufferView].byteOffset+buf.byteOffset
   return a.type==='VEC3'?new Float32Array(buf.buffer,offset,3*a.count):new Uint32Array(buf.buffer,offset,a.count)
 }
 let xyz=[],norm=[],colors=[],idx=[],base=0
 for (const node of g.nodes){
    const {attributes:a,indices}=g.meshes[node.mesh].primitives[0]
    const v=field(a.POSITION), n=field(a.NORMAL), c=field(a.COLOR_0)
    const [x,y,z]=node.translation,head=node.name==='Head',t=head?inhale*.019:0
    const cs=Math.cos(t),sn=Math.sin(t),scale=node.name==='Seat'?1:1+inhale*.013
    for(let j=0;j<v.length;j+=3){
       xyz.push(x+v[j],.45+scale*(y+(head?0:-.45)+cs*v[j+1]-sn*v[j+2]),z+v[j+2]*cs+v[j+1]*sn)
       norm.push(n[j],n[j+1]*cs-n[j+2]*sn,n[j+1]*sn+n[j+2]*cs)
       colors.push(c.subarray(j,j+3))
    }
    for(let i of field(indices))idx.push(base+i)
    base+=v.length/3
 }
 return {xyz,norm,colors,idx,buf,g}
}
function raster(m,w,h,scale,az,el,center,draw){
 const {xyz,idx,norm}=m
 const x=[],y=[],z=[],ca=Math.cos(az),sa=Math.sin(az),ce=Math.cos(el),se=Math.sin(el)
 for(let i=0;i<xyz.length;i+=3){
    let a=xyz[i]-center[0],b=xyz[i+1]-center[1],c=xyz[i+2]-center[2]
    x.push(w/2+scale*(a*ca-c*sa))
    y.push(h/2-scale*(b*ce-(a*sa+c*ca)*se))
    z.push(b*se+(a*sa+c*ca)*ce)
 }
 const depth=new Float32Array(w*h).fill(-10)
 for(let k=0;k<idx.length;k+=3){
    let a=idx[k],b=idx[k+1],c=idx[k+2]
    let u=x[a],v=y[a],dx=x[b]-u,dy=y[b]-v,ex=x[c]-u,ey=y[c]-v,det=dx*ey-dy*ex
    if(det>=-1e-10)continue
    let left=Math.max(0,Math.ceil(Math.min(u,x[b],x[c]))), right=Math.min(w-1,Math.max(u,x[b],x[c]))
    for(let j=Math.max(0,Math.ceil(Math.min(v,y[b],y[c])));j<=Math.min(h-1,Math.max(v,y[b],y[c]));j++){
        for(let i=left;i<=right;i++){
            let f=((i-u)*ey-(j-v)*ex)/det,g=((j-v)*dx-(i-u)*dy)/det,r=1-f-g
            if(f<0||g<0||r<0)continue
            let id=j*w+i,d=r*z[a]+f*z[b]+g*z[c]
            if(d>depth[id]){
                depth[id]=d
                if(draw)draw(id,a,b,c,r,f,g,d)
            }
        }
    }
 }
 return {depth,x,y,z,sa,ca,se,ce}
}
if(require.main===module){
 const file=process.argv[2],m=read(file),{colors,norm,xyz}=m,N=80,w=700,wt=new Float32Array(colors.length),sum=wt.slice()
 for(let k=0;k<N;k++){
    const {depth,x,y,z,sa,ca,se,ce}=raster(m,w,w,w/3.65,k*2.3999632,Math.asin(2*(k+.5)/N-1),[0,1.38,0])
    for(let j=0;j<x.length;j++){
       let d=norm[3*j]*sa*ce+norm[3*j+1]*se+norm[3*j+2]*ca*ce
       if(d<.13)continue
       wt[j]+=d
       let dz=depth[Math.round(y[j])*w+Math.round(x[j])]-z[j]
       if(dz>.0045/d)sum[j]+=d*Math.min(1,.145/dz)
    }
 }
 for(let i=0;i<colors.length;i++){
    let occ=sum[i]/Math.max(wt[i],.001)
    for(let j=0;j<3;j++)colors[i][j]*=1-[.71,.73,.62][j]*occ
 }
 // The kit records the vertex color bounds. Update them after shading.
 const n=m.buf.readUInt32LE(12)
 let newG=JSON.parse(m.buf.subarray(20,20+n))
 for(let mesh of newG.meshes){
    let a=newG.accessors[mesh.primitives[0].attributes.COLOR_0]
    delete a.min
    delete a.max
 }
 m.buf.write(JSON.stringify(newG).padEnd(n),20,n,'utf8')
 fs.writeFileSync(file,m.buf)
}
module.exports={read,raster}
