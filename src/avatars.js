// Offline character importer. Keep user files separate from the audio database.
const avatars=(()=>{
 const {GLTFLoader,VRMLoaderPlugin,VRMUtils}=AvatarLoader
 const button=$id('preferencesButton'),list=$id('avatarList'),input=$id('avatarFile')
 const add=$id('importAvatar'),status=$id('avatarStatus')
 // Route Android through the main frame's native navigation delegate.
 if(location.origin==='https://appassets.androidplatform.net')$id('authorProfile').target='_self'
 const light=new T.Group()
 light.add(new T.HemisphereLight(0xfff1da,0xe6c5df,1.65))
 put(light,new T.DirectionalLight(0xffe7cd,1.8),-3,5,4)
 put(light,new T.DirectionalLight(0xffae71,2),2,3,-4)
 let active=null,busy=false,items=[],db
 const tanner={id:0,name:'Tanner',format:'Built in'}
 const invalid=message=>{throw new Error(message)}
 function inspect(bytes){
  const v=new DataView(bytes)
  if(v.byteLength<28||v.getUint32(0,true)!==0x46546c67||v.getUint32(4,true)!==2||
     v.getUint32(8,true)!==v.byteLength||v.getUint32(16,true)!==0x4e4f534a)
   invalid('Choose a binary GLB 2.0 or VRM file.')
  const size=v.getUint32(12,true)
  if(size>4000000||size+28>bytes.byteLength)invalid('Invalid or oversized model description.')
  const g=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,size)))
  if(g.buffers?.length!==1||g.buffers[0].uri!=null||g.images?.some(i=>i.uri!=null||!['image/png','image/jpeg'].includes(i.mimeType)))
   invalid('Embed all textures and geometry in the file. Use PNG or JPEG textures.')
  if(g.extensionsUsed?.some(x=>/draco|meshopt|basisu/i.test(x)))invalid('Export without Draco, Meshopt or KTX2 compression.')
  if(!g.meshes?.length||!g.nodes?.length)invalid('No character mesh found.')
  if(g.nodes.length>1500||(g.images?.length||0)>32||g.accessors?.some(a=>!Number.isSafeInteger(a.count)||a.count<1||a.count>900000))
   invalid('Simplify this character before importing.')
  // Bound expanded morph data and embedded textures before GLTFLoader allocates them.
  if(g.accessors.reduce((n,a)=>n+a.count,0)>8500000)invalid('Too much vertex or expression data.')
  let pixels=0
  for(const image of g.images||[]){
   const view=g.bufferViews[image.bufferView]
   const d=new DataView(bytes,28+size+(view.byteOffset||0),view.byteLength)
   let width,height
   if(d.getUint32(0)===0x89504e47){
    width=d.getUint32(16);height=d.getUint32(20)
   }else if(d.getUint16(0)===0xffd8){
    for(let i=2;i+9<d.byteLength&&d.getUint8(i)===255;){
     const marker=d.getUint8(i+1)
     if([192,193,194].includes(marker)){width=d.getUint16(i+7);height=d.getUint16(i+5);break}
     i+=2+d.getUint16(i+2)
    }
   }
   pixels+=width*height
   if(!width||!height||width>4096||height>4096||pixels>24000000)
    invalid('Use smaller PNG or JPEG textures (up to 4096 px and 24 MP total).')
  }
  const children=new Map()
  let vertices=0,draws=0
  for(const [index,node] of g.nodes.entries()){
   for(const i of node.children||[]){
    if(!g.nodes[i]||children.has(i))invalid('Invalid character hierarchy.')
    children.set(i,index)
   }
   if(node.mesh!=null)for(const p of g.meshes[node.mesh].primitives){
    vertices+=g.accessors[p.attributes.POSITION].count
    draws++
   }
  }
  for(const start of children.keys()){
   let depth=0
   for(let i=start;children.has(i);i=children.get(i)){
    if(++depth>128)invalid('Invalid character hierarchy.')
   }
  }
  if(vertices>300000||draws>300||g.extensionsUsed?.includes('EXT_mesh_gpu_instancing'))
   invalid('This character is too detailed. Reduce the mesh or material count.')
  return g
 }
 // Aim normalized humanoid bones in world space. Left and right knees open
 // outward and the shins fold back across the center at different depths.
 function seat(vrm){
  VRMUtils.rotateVRM0(vrm)
  const bone=name=>vrm.humanoid.getNormalizedBoneNode(name)
  function aim(from,to,direction){
   const a=bone(from),b=bone(to)
   if(!a||!b)invalid('This VRM is missing required humanoid bones.')
   const local=a.parent.getWorldQuaternion(new T.Quaternion()).invert()
   const rest=b.getWorldPosition(V()).sub(a.getWorldPosition(V())).normalize().applyQuaternion(local)
   a.quaternion.premultiply(new T.Quaternion().setFromUnitVectors(rest,direction.normalize().applyQuaternion(local)))
  }
  for(const [side,s] of [['left',1],['right',-1]]){
   aim(side+'UpperLeg',side+'LowerLeg',V(.82*s,.04,.62))
   aim(side+'LowerLeg',side+'Foot',V(-s,-.32,s>0?.23:.04))
   aim(side+'UpperArm',side+'LowerArm',V(.46*s,-1,.12))
   aim(side+'LowerArm',side+'Hand',V(.28*s,-.48,1))
  }
  const expressions=vrm.expressionManager
  if(expressions?.getExpression('blink'))expressions.setValue('blink',1)
  else for(const e of ['blinkLeft','blinkRight'])expressions?.setValue(e,1)
  vrm.update(0)
  return [vrm.humanoid.getRawBoneNode('spine'),bone('head')]
 }
 function release(root){
  root.removeFromParent()
  const textures=new Set()
  root.traverse(o=>{
   o.geometry?.dispose()
   o.skeleton?.dispose()
   for(const mat of [].concat(o.material||[])){
    for(const t of Object.values(mat))if(t?.isTexture)textures.add(t)
    mat.dispose()
   }
  })
  for(const t of textures){t.dispose();t.image?.close?.()}
 }
 async function decode(file){
  if(file.size>25000000)invalid('Choose a character smaller than 25 MB.')
  if(!/\.(glb|vrm)$/i.test(file.name))invalid('Choose a .glb or .vrm file.')
  const data=await file.arrayBuffer()
  const json=inspect(data)
  const humanoid=!!(json.extensions?.VRM||json.extensions?.VRMC_vrm)
  const manager=new T.LoadingManager()
  manager.setURLModifier(url=>url.startsWith('blob:')?url:invalid('External resources are disabled.'))
  const loader=new GLTFLoader(manager)
  if(humanoid)loader.register(parser=>new VRMLoaderPlugin(parser))
  const gltf=await loader.parseAsync(data,'')
  const model=gltf.scene,vrm=gltf.userData.vrm
  const root=new T.Group(),pivot=group(root)
  pivot.add(model)
  try{
   if(/\.vrm$/i.test(file.name)&&!vrm)invalid('No humanoid rig found. Export a VRM or a seated GLB.')
   if(humanoid&&!vrm)invalid('Unsupported VRM version.')
   const [chest,face]=vrm?seat(vrm):[model.getObjectByName('Breath'),model.getObjectByName('Head')]
   const plume=vrm?null:model.getObjectByName('Tail')
   model.traverse(o=>{
    if(o.isLight||o.isCamera)o.visible=false
    if(o.isSkinnedMesh)o.frustumCulled=false
   })
   root.updateMatrixWorld(true)
   const box=new T.Box3().setFromObject(model,true),size=box.getSize(V())
   if(!Number.isFinite(size.length())||size.y<.001||size.x<.001)invalid('This character has no visible volume.')
   const scale=Math.min(2.68/size.y,2.86/size.x,2.55/size.z)
   const center=box.getCenter(V())
   pivot.scale.setScalar(scale)
   pivot.position.set(-center.x,-box.min.y,-center.z).multiplyScalar(scale)
   root.add(light.clone())
   const base=chest||root,y=base.scale.y,pitch=face?.rotation.x,roll=plume?.rotation.z
   return {root,format:vrm?'VRM':'GLB',tick(b,t,dt){
    base.scale.y=y*(1+b*.013)
    if(face)face.rotation.x=pitch+b*.019
    if(plume)plume.rotation.z=roll+sin(t*9)*.046
    if(vrm)vrm.update(Math.min(dt,.05))
   }}
  }catch(error){release(root);throw error}
 }
 function display(row,model){
  if(active)release(active.root)
  active=model
  if(model){model.id=row.id;S.add(model.root)}
  boy.visible=tip.visible=tail.visible=!model
  $id('breathTitle').textContent='Breathe with '+row.name
  dirty=true
 }
 function read(store,key){
  return new Promise((resolve,reject)=>{
   const req=db.transaction(store).objectStore(store).get(key)
   req.onsuccess=()=>resolve(req.result)
   req.onerror=()=>reject(req.error)
  })
 }
 function save(rows,id,file,remove){
  return new Promise((resolve,reject)=>{
   const tx=db.transaction(['files','state'],'readwrite')
   tx.oncomplete=resolve
   tx.onabort=()=>reject(tx.error)
   if(file)tx.objectStore('files').put(file,id)
   if(remove)tx.objectStore('files').delete(remove)
   tx.objectStore('state').put({rows,id},'library')
  })
 }
 async function run(task){
  if(busy)return
  busy=true;status.textContent='Loading…';render()
  try{await task();status.textContent=''}
  catch(e){
   console.warn('Character import',e)
   status.textContent=e.name==='QuotaExceededError'?'Not enough storage. Remove a character and try again.':
    e.name==='Error'&&e.message.length<100?e.message:'Could not load this character. Try another VRM or seated GLB.'
  }finally{busy=false;render()}
 }
 async function select(row,file){
  const fresh=!!file
  let model
  if(row.id)model=await decode(file||await read('files',row.id))
  if(fresh)row.format=model.format
  const rows=fresh?[...items,row]:items
  try{if(db)await save(rows,row.id,file)}catch(e){if(model)release(model.root);throw e}
  items=rows
  display(row,model)
  prefs.close()
 }
 async function remove(row){
  const rows=items.filter(r=>r.id!==row.id)
  const reset=active?.id===row.id
  await save(rows,reset?0:active?.id||0,null,row.id)
  items=rows
  if(reset)display(tanner,null)
 }
 function render(){
  add.disabled=busy||!db
  list.replaceChildren()
  for(const row of [tanner,...items]){
   const wrap=document.createElement('div'),pick=document.createElement('button')
   wrap.className='avatarRow'
   const badge=document.createElement('i'),text=document.createElement('div'),detail=document.createElement('small')
   badge.textContent=Array.from(row.name)[0].toUpperCase()
   badge.setAttribute('aria-hidden','true')
   text.textContent=row.name;detail.textContent=row.format;text.append(detail)
   pick.append(badge,text)
   const selected=row.id===(active?.id||0)
   pick.setAttribute('aria-pressed',selected)
   pick.disabled=busy
   pick.onclick=()=>selected?prefs.close():run(()=>select(row))
   wrap.append(pick)
   if(row.id){
    const del=document.createElement('button')
    del.className='avatarRemove';del.textContent='Remove';del.disabled=busy
    del.setAttribute('aria-label','Remove '+row.name)
    del.onclick=()=>{
     if(del.textContent==='Confirm')return run(()=>remove(row))
     del.textContent='Confirm';del.setAttribute('aria-label','Confirm removal of '+row.name)
     del.onblur=()=>{del.textContent='Remove';del.setAttribute('aria-label','Remove '+row.name)}
    }
    wrap.append(del)
   }
   list.append(wrap)
  }
 }
 button.onclick=()=>{
  closeSheet();render();prefs.show();button.setAttribute('aria-expanded','true');syncSheets()
 }
 prefs.querySelector('.cross').onclick=()=>prefs.close()
 prefs.onclose=()=>{button.setAttribute('aria-expanded','false');syncSheets()}
 add.onclick=()=>input.click()
 input.onchange=()=>{
  const file=input.files[0];input.value=''
  if(!file)return
  const name=Array.from(file.name.replace(/\.(glb|vrm)$/i,'').trim()).slice(0,36).join('')||'Guest'
  run(()=>select({name,id:Date.now()},file))
 }
 run(async()=>{
  db=await new Promise((resolve,reject)=>{
   const req=indexedDB.open('purrvana-characters',1)
   req.onupgradeneeded=()=>{for(const key of ['state','files'])req.result.createObjectStore(key)}
   req.onsuccess=()=>resolve(req.result)
   req.onerror=()=>reject(new Error('Device storage is unavailable.'))
  })
  const state=await read('state','library')
  if(!state)return
  items=state.rows
  const row=items.find(r=>r.id===state.id)
  if(row)display(row,await decode(await read('files',row.id)))
 })
 return {root:()=>active?.root,tick:(...args)=>active?.tick(...args)}
})()
