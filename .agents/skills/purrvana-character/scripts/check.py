"""Preflight a seated Purrvana GLB. Run Khronos glTF Validator for full conformance."""
from pathlib import Path
import json, math, struct, sys

def require(test, message):
    if not test:
        raise ValueError(message)

def check(path):
    require(path.suffix.lower()=='.glb','Use a binary .glb filename')
    require(path.stat().st_size<=25_000_000,'Exceeds 25 MB')
    raw=path.read_bytes()
    magic,ver,total,n,kind=struct.unpack_from('<4s4I',raw)
    require((magic,ver,total,kind)==(b'glTF',2,len(raw),0x4e4f534a),'Invalid GLB header')
    require(n%4==0 and n<=4_000_000,'Invalid JSON chunk length')
    g=json.loads(raw[20:20+n])
    size,tag=struct.unpack_from('<I4s',raw,20+n)
    require(tag==b'BIN\0' and size+28+n==total,'Invalid binary chunk')
    require(len(g['buffers'])==1 and 'uri' not in g['buffers'][0],'Embed all buffers')
    require(g['buffers'][0]['byteLength']<=size,'Truncated buffer')
    for view in g['bufferViews']:
        require(view['buffer']==0 and 0<=view.get('byteOffset',0)<=size-view['byteLength'],'Invalid buffer view')
    require(len(g.get('images',[]))<=32,'Too many textures')
    for im in g.get('images',[]):
        require('uri' not in im and im.get('mimeType') in ('image/png','image/jpeg'),'Embed PNG/JPEG only')
    require(not any(k in g.get('extensionsUsed',[]) for k in (
        'KHR_draco_mesh_compression','EXT_meshopt_compression','KHR_texture_basisu','EXT_mesh_gpu_instancing')),
        'Export without compression or instancing extensions')
    nodes=g['nodes']
    require(0<len(nodes)<=1500,'Invalid node count')
    names=[node.get('name') for node in nodes]
    require(all(0<a['count']<=900000 for a in g['accessors']) and sum(a['count'] for a in g['accessors'])<=8500000,'Too much accessor data')
    seen=set()
    def visit(i,depth):
        require(0<=i<len(nodes) and i not in seen and depth<=128,'Invalid node hierarchy')
        seen.add(i)
        for child in nodes[i].get('children',[]):visit(child,depth+1)
    for i in g['scenes'][g.get('scene',0)]['nodes']:visit(i,0)
    vertices=draws=triangles=0
    for i in seen:
        node=nodes[i]
        if 'mesh' not in node:continue
        for part in g['meshes'][node['mesh']]['primitives']:
            a=g['accessors'][part['attributes']['POSITION']]
            require(a['type']=='VEC3' and all(math.isfinite(x) for x in a['min']+a['max']),'Invalid position bounds')
            require(part.get('mode',4)==4,'Use triangle meshes')
            count=g['accessors'][part['indices']]['count'] if 'indices' in part else a['count']
            require(count%3==0,'Incomplete triangle')
            vertices+=a['count'];draws+=1;triangles+=count//3
    require(0<vertices<=300000 and draws<=300,'Missing mesh or too much geometry')
    if 'Breath' not in names:print('Note: whole-model breathing fallback will be used.')
    print(f'{path.name}: {vertices} vertices, {triangles} triangles, {draws} primitives, {total:,} bytes')
    print('Motion nodes:',', '.join(k for k in ('Breath','Head','Tail') if k in names) or 'none')

if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python check.py Character.glb')
    try:check(Path(sys.argv[1]))
    except (ValueError,IndexError,KeyError,TypeError,struct.error,OSError) as exc:sys.exit(f'Preflight failed: {exc}')
