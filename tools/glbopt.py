#!/usr/bin/env python3
"""Shrink a Sketchfab GLB for C4MAP on phones.

- bakes all node transforms (output is Y-up, ground at y=0, centred in x/z)
- optional extra rotation about Y (degrees) so the model's front points +X
- simplifies geometry by vertex clustering towards a triangle budget
- keeps base colour textures only, resized to JPEG (normal/ORM maps dropped)
- converts KHR_materials_pbrSpecularGlossiness to plain metallic-roughness
usage: glbopt.py in.glb out.glb --tris 20000 --tex 512 --roty 90
"""
import argparse, io, json, math, struct
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--tris', type=int, default=20000)
ap.add_argument('--tex', type=int, default=512)
ap.add_argument('--roty', type=float, default=0.0)
ap.add_argument('--rotx', type=float, default=0.0)
ap.add_argument('--sx', type=float, default=1.0)
ap.add_argument('--sz', type=float, default=1.0)
ap.add_argument('--colorize', default='', help='recolour textures to this hex colour (keeps light/dark detail)')
ap.add_argument('--dropbase', type=float, default=0.0, help='drop flat triangles below this fraction of model height (removes ground plates)')
a = ap.parse_args()

b = open(a.src, 'rb').read()
off, J, BIN = 12, None, None
while off < len(b):
    ln, ty = struct.unpack('<II', b[off:off + 8])
    if ty == 0x4E4F534A: J = json.loads(b[off + 8:off + 8 + ln])
    elif ty == 0x004E4942: BIN = b[off + 8:off + 8 + ln]
    off += 8 + ln
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}

def acc(i):
    ac = J['accessors'][i]; v = J['bufferViews'][ac['bufferView']]; n = NC[ac['type']]; dt = np.dtype(CT[ac['componentType']])
    o = v.get('byteOffset', 0) + ac.get('byteOffset', 0); st = v.get('byteStride', n * dt.itemsize)
    if st == n * dt.itemsize:
        return np.frombuffer(BIN, dt, ac['count'] * n, o).reshape(ac['count'], n).astype(np.float64 if dt == np.float32 else np.int64)
    raw = np.frombuffer(BIN, np.uint8, ac['count'] * st, o).reshape(ac['count'], st)[:, :n * dt.itemsize]
    return raw.copy().view(dt).reshape(ac['count'], n).astype(np.float64 if dt == np.float32 else np.int64)

def nmat(nd):
    if 'matrix' in nd: return np.array(nd['matrix'], float).reshape(4, 4).T
    M = np.eye(4)
    if 'scale' in nd: M = np.diag(list(nd['scale']) + [1]) @ M
    if 'rotation' in nd:
        x, y, z, w = nd['rotation']
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        R4 = np.eye(4); R4[:3, :3] = R; M = R4 @ M
    if 'translation' in nd:
        T = np.eye(4); T[:3, 3] = nd['translation']; M = T @ M
    return M

prims = []  # (pos, uv, idx, material)
def walk(i, P):
    nd = J['nodes'][i]; M = P @ nmat(nd)
    if 'mesh' in nd:
        for pr in J['meshes'][nd['mesh']]['primitives']:
            if pr.get('mode', 4) != 4: continue
            pos = acc(pr['attributes']['POSITION']); pos = (np.c_[pos, np.ones(len(pos))] @ M.T)[:, :3]
            uv = acc(pr['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in pr['attributes'] else np.zeros((len(pos), 2))
            idx = acc(pr['indices']).reshape(-1) if 'indices' in pr else np.arange(len(pos))
            prims.append([pos, uv, idx.reshape(-1, 3), pr.get('material', -1)])
    for c in nd.get('children', []): walk(c, M)
for r in J['scenes'][J.get('scene', 0)]['nodes']: walk(r, np.eye(4))

tx = math.radians(a.rotx); cx_, sx_ = math.cos(tx), math.sin(tx)
Rx = np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]])
for p in prims: p[0] = (p[0] @ Rx.T) * np.array([a.sx, 1.0, a.sz])
allp = np.vstack([p[0][np.unique(p[2])] for p in prims if len(p[2])])
th = math.radians(a.roty); c, s = math.cos(th), math.sin(th)
Ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
cen = np.array([(allp[:, 0].min() + allp[:, 0].max()) / 2, allp[:, 1].min(), (allp[:, 2].min() + allp[:, 2].max()) / 2])
for p in prims: p[0] = (p[0] - cen) @ Ry.T
size = np.ptp(np.vstack([p[0][np.unique(p[2])] for p in prims if len(p[2])]), axis=0).max()
if a.dropbase > 0:
    hgt = np.vstack([p[0] for p in prims])[:, 1].max()
    for p in prims:
        tri = p[0][p[2]]; keep = ~(tri[:, :, 1].max(1) < a.dropbase * hgt)
        p[2] = p[2][keep]
tot = sum(len(p[2]) for p in prims)

def cluster(pos, uv, idx, cell):
    key = np.c_[np.floor(pos / cell).astype(np.int64), np.floor(uv * 24).astype(np.int64)]
    u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    cnt = np.bincount(inv); npos = np.zeros((len(u), 3))
    for k in range(3): npos[:, k] = np.bincount(inv, pos[:, k]) / cnt
    nuv = uv[first]; t = inv[idx]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); t = t[ok]
    if len(t):
        _, ui = np.unique(np.sort(t, axis=1), axis=0, return_index=True); t = t[np.sort(ui)]
    return npos, nuv, t

lo, hi = size / 2000, size / 20
out = prims
if tot > a.tris:
    for _ in range(18):
        mid = math.sqrt(lo * hi); res = [cluster(p[0], p[1], p[2], mid) + (p[3],) for p in prims]
        n = sum(len(r[2]) for r in res)
        if n > a.tris: lo = mid
        else: hi = mid; out = [list(r) for r in res]
    if out is prims: out = [list(cluster(p[0], p[1], p[2], hi)) + [p[3]] for p in prims]

# textures: base colour only
def base_tex(m):
    if m < 0: return None, [1, 1, 1, 1]
    mt = J['materials'][m]; sg = mt.get('extensions', {}).get('KHR_materials_pbrSpecularGlossiness')
    if sg: return (sg.get('diffuseTexture') or {}).get('index'), sg.get('diffuseFactor', [1, 1, 1, 1])
    pb = mt.get('pbrMetallicRoughness', {}); return (pb.get('baseColorTexture') or {}).get('index'), pb.get('baseColorFactor', [1, 1, 1, 1])
bin_out = bytearray(); views = []; accs = []
def add_view(data, target=None):
    while len(bin_out) % 4: bin_out.append(0)
    o = len(bin_out); bin_out.extend(data); v = {'buffer': 0, 'byteOffset': o, 'byteLength': len(data)}
    if target: v['target'] = target
    views.append(v); return len(views) - 1
tex_map = {}; images = []; textures = []; mats = []; mat_map = {}
for p in out:
    m = p[3]
    if m in mat_map: continue
    ti, fac = base_tex(m); mm = {'pbrMetallicRoughness': {'baseColorFactor': fac, 'metallicFactor': 0.0, 'roughnessFactor': 0.9}, 'doubleSided': True}
    if ti is not None:
        if ti not in tex_map:
            im = J['images'][J['textures'][ti]['source']]; v = J['bufferViews'][im['bufferView']]
            img = Image.open(io.BytesIO(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
            img.thumbnail((a.tex, a.tex), Image.LANCZOS)
            if a.colorize:
                cc = [int(a.colorize.lstrip('#')[k:k+2], 16) for k in (0, 2, 4)]; g = np.asarray(img.convert('L'), float) / 255
                g = 0.55 + 0.45 * g / max(g.mean(), 1e-3)  # keep detail, same average tone for every model
                img = Image.fromarray(np.clip(np.stack([g * cc[k] for k in range(3)], -1), 0, 255).astype(np.uint8))
            bb = io.BytesIO(); img.save(bb, 'JPEG', quality=80)
            images.append({'bufferView': add_view(bb.getvalue()), 'mimeType': 'image/jpeg'}); textures.append({'source': len(images) - 1, 'sampler': 0}); tex_map[ti] = len(textures) - 1
        mm['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex_map[ti]}
    if a.colorize:
        cc = [int(a.colorize.lstrip('#')[k:k+2], 16) / 255 for k in (0, 2, 4)]
        mm['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1] if ti is not None else cc + [1]
    mats.append(mm); mat_map[m] = len(mats) - 1
prims_out = []; n_tris = 0
for pos, uv, t, m in out:
    if not len(t): continue
    used = np.unique(t); remap = np.full(len(pos), -1); remap[used] = np.arange(len(used)); P = pos[used].astype(np.float32); U = uv[used].astype(np.float32); I = remap[t].astype(np.uint32).reshape(-1)
    pa = add_view(P.tobytes(), 34962); accs.append({'bufferView': pa, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': P.min(0).tolist(), 'max': P.max(0).tolist()})
    ua = add_view(U.tobytes(), 34962); accs.append({'bufferView': ua, 'componentType': 5126, 'count': len(U), 'type': 'VEC2'})
    ia = add_view(I.tobytes(), 34963); accs.append({'bufferView': ia, 'componentType': 5125, 'count': len(I), 'type': 'SCALAR'})
    prims_out.append({'attributes': {'POSITION': len(accs) - 3, 'TEXCOORD_0': len(accs) - 2}, 'indices': len(accs) - 1, 'material': mat_map[m]}); n_tris += len(t)
G = {'asset': {'version': '2.0', 'generator': 'c4map glbopt', 'extras': J.get('asset', {}).get('extras', {})}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims_out}],
     'materials': mats, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': 0}]}
if images: G.update(images=images, textures=textures, samplers=[{'magFilter': 9729, 'minFilter': 9987}])
while len(bin_out) % 4: bin_out.append(0)
G['buffers'][0]['byteLength'] = len(bin_out)
js = json.dumps(G, separators=(',', ':')).encode()
while len(js) % 4: js += b' '
glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bin_out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_out), 0x004E4942) + bytes(bin_out)
open(a.dst, 'wb').write(glb)
ext = np.ptp(np.vstack([p[0][np.unique(p[2])] for p in out if len(p[2])]), axis=0)
print(f'tris {tot} -> {n_tris}, size {len(b)/1e6:.1f} MB -> {len(glb)/1e6:.2f} MB, extent x{ext[0]:.2f} y{ext[1]:.2f} z{ext[2]:.2f}')
