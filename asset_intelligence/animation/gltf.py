"""Pure-Python glTF 2.0 / GLB reader (no Blender needed): accessors, node tree, skins, animation sampling, forward kinematics and an asset summary."""
from __future__ import annotations
import base64, json, struct
from pathlib import Path
from urllib.parse import unquote
import numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp

DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}
NORM_DIV = {np.int8: 127.0, np.uint8: 255.0, np.int16: 32767.0, np.uint16: 65535.0}


class GltfError(Exception): pass


class Gltf:
    def __init__(self, path: str | Path):
        self.path = Path(path); raw = self.path.read_bytes(); self._glb_bin = None; self._bufs: dict[int, bytes] = {}
        if raw[:4] == b'glTF':
            ver, length = struct.unpack('<II', raw[4:12])
            if ver != 2: raise GltfError(f'glTF version {ver} not supported')
            if length != len(raw): raise GltfError(f'GLB length {length} != file size {len(raw)}')
            off, j = 12, None
            while off + 8 <= len(raw):
                clen, ctype = struct.unpack('<II', raw[off:off + 8]); chunk = raw[off + 8:off + 8 + clen]; off += 8 + clen
                if ctype == 0x4E4F534A: j = json.loads(chunk.decode('utf-8'))
                elif ctype == 0x004E4942 and self._glb_bin is None: self._glb_bin = chunk
            if j is None: raise GltfError('GLB has no JSON chunk')
            self.j = j
        else:
            try: self.j = json.loads(raw.decode('utf-8'))
            except Exception as e: raise GltfError(f'not valid glTF JSON: {e}')
        if 'asset' not in self.j: raise GltfError('missing asset block')
        self.nodes = self.j.get('nodes', [])
        self.parent: dict[int, int] = {}
        for i, n in enumerate(self.nodes):
            for c in n.get('children', []): self.parent[c] = i

    # ---- buffers / accessors
    def buffer(self, i: int) -> bytes:
        if i in self._bufs: return self._bufs[i]
        b = self.j['buffers'][i]; uri = b.get('uri')
        if uri is None:
            if self._glb_bin is None: raise GltfError('buffer without uri and no GLB bin chunk')
            data = self._glb_bin
        elif uri.startswith('data:'): data = base64.b64decode(uri.split(',', 1)[1])
        else:
            p = self.path.parent / unquote(uri)
            if not p.exists(): raise FileNotFoundError(f'missing buffer file {uri}')
            data = p.read_bytes()
        self._bufs[i] = data; return data

    def accessor(self, i: int) -> np.ndarray:
        a = self.j['accessors'][i]; dt = np.dtype(DT[a['componentType']]); n = NC[a['type']]; count = a['count']
        if 'bufferView' in a:
            bv = self.j['bufferViews'][a['bufferView']]; buf = self.buffer(bv['buffer'])
            off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); stride = bv.get('byteStride') or dt.itemsize * n
            arr = np.ndarray((count, n), dtype=dt, buffer=buf, offset=off, strides=(stride, dt.itemsize)).copy()
        else:
            arr = np.zeros((count, n), dtype=dt)
        sp = a.get('sparse')
        if sp:
            idx_v = self.j['bufferViews'][sp['indices']['bufferView']]; val_v = self.j['bufferViews'][sp['values']['bufferView']]
            idt = np.dtype(DT[sp['indices']['componentType']])
            idx = np.frombuffer(self.buffer(idx_v['buffer']), dtype=idt, count=sp['count'], offset=idx_v.get('byteOffset', 0) + sp['indices'].get('byteOffset', 0))
            vals = np.frombuffer(self.buffer(val_v['buffer']), dtype=dt, count=sp['count'] * n, offset=val_v.get('byteOffset', 0) + sp['values'].get('byteOffset', 0)).reshape(-1, n)
            arr[idx] = vals
        if a.get('normalized') and dt.type in NORM_DIV: arr = np.maximum(arr.astype(np.float32) / NORM_DIV[dt.type], -1.0)
        return arr

    # ---- nodes
    def node_name(self, i: int) -> str: return self.nodes[i].get('name') or f'node_{i}'

    def node_trs(self, i: int):
        n = self.nodes[i]
        if 'matrix' in n:
            M = np.array(n['matrix'], dtype=float).reshape(4, 4).T
            t = M[:3, 3]; s = np.linalg.norm(M[:3, :3], axis=0); s[s == 0] = 1
            return t, Rot.from_matrix(M[:3, :3] / s).as_quat(), s
        return np.array(n.get('translation', [0, 0, 0]), float), np.array(n.get('rotation', [0, 0, 0, 1]), float), np.array(n.get('scale', [1, 1, 1]), float)

    def depth(self, i: int) -> int:
        d = 0
        while i in self.parent: i = self.parent[i]; d += 1
        return d

    def ancestors(self, i: int) -> list[int]:
        out = []
        while i in self.parent: i = self.parent[i]; out.append(i)
        return out[::-1]

    # ---- animation
    def animations(self) -> list[dict]: return self.j.get('animations', [])

    def anim_duration(self, ai: int) -> float:
        d = 0.0
        for s in self.animations()[ai].get('samplers', []):
            t = self.accessor(s['input']); d = max(d, float(t.max()) if len(t) else 0.0)
        return d

    def sample(self, ai: int, fps: float = 30.0, nodes: set[int] | None = None) -> tuple[int, dict[int, dict[str, np.ndarray]]]:
        """Local TRS of every node at `fps`. Not-animated channels keep their rest value. Returns (frames, {node: {'t','r','s'}})."""
        anim = self.animations()[ai]; dur = self.anim_duration(ai); F = max(2, int(round(dur * fps)) + 1); ts = np.arange(F) / fps
        out: dict[int, dict[str, np.ndarray]] = {}
        want = nodes if nodes is not None else set(range(len(self.nodes)))
        for i in want:
            t0, r0, s0 = self.node_trs(i)
            out[i] = {'t': np.tile(t0, (F, 1)), 'r': np.tile(r0, (F, 1)), 's': np.tile(s0, (F, 1))}
        for ch in anim.get('channels', []):
            tgt = ch['target']; ni = tgt.get('node'); path = tgt.get('path')
            if ni is None or ni not in out or path not in ('translation', 'rotation', 'scale'): continue
            sm = anim['samplers'][ch['sampler']]; tin = self.accessor(sm['input'])[:, 0].astype(float); vin = self.accessor(sm['output']).astype(float)
            interp = sm.get('interpolation', 'LINEAR')
            if interp == 'CUBICSPLINE': vin = vin[1::3]
            if len(tin) == 0: continue
            if len(tin) == 1: vals = np.tile(vin[0], (F, 1))
            elif interp == 'STEP':
                idx = np.clip(np.searchsorted(tin, ts, side='right') - 1, 0, len(tin) - 1); vals = vin[idx]
            elif path == 'rotation':
                vin = vin / np.maximum(np.linalg.norm(vin, axis=1, keepdims=True), 1e-9)
                vals = Slerp(tin, Rot.from_quat(vin))(np.clip(ts, tin[0], tin[-1])).as_quat()
            else:
                vals = np.stack([np.interp(ts, tin, vin[:, k]) for k in range(vin.shape[1])], 1)
            out[ni][{'translation': 't', 'rotation': 'r', 'scale': 's'}[path]] = vals
        return F, out

    def rest_local(self, nodes: set[int]) -> dict[int, dict[str, np.ndarray]]:
        o = {}
        for i in nodes:
            t, r, s = self.node_trs(i); o[i] = {'t': t[None], 'r': r[None], 's': s[None]}
        return o

    def world(self, local: dict[int, dict[str, np.ndarray]], targets: list[int]) -> dict[int, np.ndarray]:
        """Forward kinematics: (F,4,4) world matrices for `targets` (ancestors are taken from `local`, falling back to rest)."""
        F = next(iter(local.values()))['t'].shape[0] if local else 1; cache: dict[int, np.ndarray] = {}
        def local_m(i):
            l = local.get(i)
            if l is None:
                t, r, s = self.node_trs(i); l = {'t': np.tile(t, (F, 1)), 'r': np.tile(r, (F, 1)), 's': np.tile(s, (F, 1))}
            M = np.zeros((F, 4, 4)); R = Rot.from_quat(l['r']).as_matrix() * l['s'][:, None, :]
            M[:, :3, :3] = R; M[:, :3, 3] = l['t']; M[:, 3, 3] = 1; return M
        def W(i):
            if i in cache: return cache[i]
            L = local_m(i); cache[i] = (W(self.parent[i]) @ L) if i in self.parent else L; return cache[i]
        return {i: W(i) for i in targets}

    # ---- summary
    def summary(self) -> dict:
        j = self.j; tris = verts = 0; missing = []; morph: dict[str, list[str]] = {}
        for mi, m in enumerate(j.get('meshes', [])):
            for p in m.get('primitives', []):
                mode = p.get('mode', 4); pa = p.get('attributes', {}).get('POSITION')
                if pa is None: continue
                vc = j['accessors'][pa]['count']; verts += vc
                n = j['accessors'][p['indices']]['count'] if 'indices' in p else vc
                tris += n // 3 if mode == 4 else max(0, n - 2) if mode in (5, 6) else 0
            names = (m.get('extras') or {}).get('targetNames') or next((((p.get('extras') or {}).get('targetNames')) for p in m.get('primitives', []) if (p.get('extras') or {}).get('targetNames')), None)
            nt = max((len(p.get('targets', [])) for p in m.get('primitives', [])), default=0)
            if nt: morph[m.get('name') or f'mesh_{mi}'] = list(names or [f'target_{k}' for k in range(nt)])
        for im in j.get('images', []):
            u = im.get('uri')
            if u and not u.startswith('data:') and not (self.path.parent / unquote(u)).exists(): missing.append(u)
        for b in j.get('buffers', []):
            u = b.get('uri')
            if u and not u.startswith('data:') and not (self.path.parent / unquote(u)).exists(): missing.append(u)
        mn, mx = self.bounds()
        anims = []
        for ai, a in enumerate(self.animations()):
            try: dur = self.anim_duration(ai)
            except Exception: dur = 0.0
            anims.append({'index': ai, 'name': a.get('name') or f'animation_{ai}', 'duration': round(dur, 3), 'channels': len(a.get('channels', []))})
        return {'generator': (j.get('asset') or {}).get('generator'), 'meshes': len(j.get('meshes', [])), 'triangles': int(tris), 'vertices': int(verts), 'materials': len(j.get('materials', [])),
                'textures': len(j.get('textures', [])), 'images': len(j.get('images', [])), 'skins': [{'name': s.get('name'), 'joints': len(s.get('joints', []))} for s in j.get('skins', [])],
                'animations': anims, 'morph_targets': morph, 'bounds_min': mn, 'bounds_max': mx, 'size': [round(b - a, 4) for a, b in zip(mn, mx)], 'missing_files': missing,
                'extensions_used': j.get('extensionsUsed', []), 'extensions_required': j.get('extensionsRequired', [])}

    def bounds(self) -> tuple[list[float], list[float]]:
        j = self.j; lo = np.full(3, np.inf); hi = np.full(3, -np.inf)
        mesh_nodes = [i for i, n in enumerate(self.nodes) if 'mesh' in n]
        if not mesh_nodes: return [0.0] * 3, [0.0] * 3
        W = self.world({}, mesh_nodes) if self.nodes else {}
        for i in mesh_nodes:
            m = j['meshes'][self.nodes[i]['mesh']]
            for p in m.get('primitives', []):
                pa = p.get('attributes', {}).get('POSITION')
                if pa is None: continue
                a = j['accessors'][pa]
                if 'min' not in a or 'max' not in a: continue
                c = np.array([[x, y, z, 1.0] for x in (a['min'][0], a['max'][0]) for y in (a['min'][1], a['max'][1]) for z in (a['min'][2], a['max'][2])])
                w = (W[i][0] @ c.T).T[:, :3]; lo = np.minimum(lo, w.min(0)); hi = np.maximum(hi, w.max(0))
        if not np.isfinite(lo).all(): return [0.0] * 3, [0.0] * 3
        return [round(float(v), 4) for v in lo], [round(float(v), 4) for v in hi]
