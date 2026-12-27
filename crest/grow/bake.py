"""Photograph scanned trees from 12 sides and 3 heights: color, then surface direction with shade. Usage: bake.py variant [spp] [frames]"""
from bl import *
import json, numpy as np
EL = [6, 26, 52]; AZ = 12; FH = 256; O = '/home/claude/rc/imp/fr/'; os.makedirs(O, exist_ok=True)
P = 'pine_sapling_medium'; F = 'fir_sapling_medium'
V = {'p1': (P, [('a', 1, 0, 0, 0, 1), ('b', .93, 130, .55, .25, 1), ('c', .95, 250, -.3, .5, 1)]), 'p2': (P, [('c', 1, 0, 0, 0, 1.12), ('c', .97, 75, .25, -.2, 1.12), ('b', .70, 200, -.5, .1, 1.1)]), 'p3': (P, [('a', 1, 40, 0, 0, 1), ('a', .97, 160, .1, .1, .92)]),
     'k1': (P, [('c', .62, 0, 0, 0, 1.25), ('c', .50, 80, 1.5, .5, 1.3), ('b', .40, 160, -1.6, .3, 1.35), ('c', .46, 230, .4, -1.4, 1.3), ('b', .38, 300, -.6, 1.5, 1.35), ('c', .33, 20, 2.5, -.6, 1.4), ('c', .30, 120, -2.5, -.9, 1.4)]),
     'f1': (F, [('a', 1, 0, 0, 0, 1), ('a', .96, 47, 0, 0, .92)]), 'f2': (F, [('c', 1, 0, 0, 0, 1), ('b', .86, 60, .15, .1, 1), ('c', .9, 200, 0, 0, .95)]), 's1': ('bush', [(0, 1, 0, 0, 0, 1.05), (0, .8, 130, 1.5, .4, 1.1), (0, .72, 250, -1.2, .9, 1.1), (0, .6, 60, .2, -1.4, 1.15)]), 'a1': ('aspen', [(0, 1, 0, 0, 0, 1)]), 'a2': ('aspen', [(1, 1, 0, 0, 0, 1), (0, .86, 100, 1.5, .5, 1), (2, 1.2, 200, -1.3, .9, 1)])}
def aspen(parts, bush=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); J = json.load(open('/home/claude/rc/trees3d/' + ('bushes.json' if bush else 'aspens.json'))); A = '/home/claude/rc/trees3d/package/src/lib/assets/'; out = []
    def matl(nm, img, alpha):
        m = bpy.data.materials.new(nm); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); p = t.nodes.new('ShaderNodeBsdfPrincipled'); i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(img); t.links.new(i.outputs[0], p.inputs['Base Color']); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(p.outputs[0], o.inputs[0]); 
        if alpha: t.links.new(i.outputs[1], p.inputs['Alpha'])
        return m
    lm, bm = matl('leaf', '/home/claude/rc/imp/' + ('ash_leaf.png' if bush else 'aspen_leaf.png'), True), matl('bark', A + ('bark/oak_color_1k.jpg' if bush else 'bark/birch_color_1k.jpg'), False); s = .13
    for q, sc_, rot, dx, dy, wd in parts:
        for part, m in (('b', bm), ('l', lm)):
            g = J[q][part]; p = np.array(g['p']).reshape(-1, 3); v = np.c_[p[:, 0], -p[:, 2], p[:, 1]] * s; f = np.array(g['i']).reshape(-1, 3); uv = np.array(g['uv']).reshape(-1, 2); me = bpy.data.meshes.new(part); me.from_pydata(v.tolist(), [], f.tolist()); ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', uv[f.ravel()].ravel()); me.materials.append(m)
            if part == 'b': me.shade_smooth()
            o = bpy.data.objects.new(part, me); bpy.context.scene.collection.objects.link(o); o.scale = (sc_ * wd, sc_ * wd, sc_); o.rotation_euler = (0, 0, math.radians(rot)); o.location = (dx, dy, 0); out.append(o)
    return out
def scene(v):
    k, parts = V[v]
    if k in ('aspen', 'bush'): return aspen(parts, k == 'bush')
    openf(k); sc = bpy.context.scene; only(f'{k}_a_LOD0'); out = []
    for q, s, rot, dx, dy, wd in parts:
        src = sc.objects[f'{k}_{q}_LOD0']; o = bpy.data.objects.new('t', src.data); sc.collection.objects.link(o); o.scale = (s * wd, s * wd, s); o.rotation_euler = (0, 0, math.radians(rot)); o.location = (dx, dy, -.95 if v == 'k1' else 0); out.append(o)
    for o in sc.objects:
        if o not in out: o.hide_render = True
    return out
def rewire(mode, C, R):                         # every material becomes a flat color: its own, or its direction and shade
    for m in bpy.data.materials:
        t = m.node_tree
        if not t: continue
        p = [n for n in t.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled']; out = [n for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial']
        if not p or not out: continue
        p, out = p[0], out[0]; L = t.links; N = t.nodes.new
        al = [n for n in t.nodes if n.bl_idname == 'ShaderNodeTexImage' and n.image and 'alpha' in n.image.name.lower()]; a = al[0].outputs[0] if al else (p.inputs['Alpha'].links[0].from_socket if p.inputs['Alpha'].is_linked else None)
        em = N('ShaderNodeEmission'); 
        if mode == 'c': L.new(p.inputs['Base Color'].links[0].from_socket, em.inputs[0])
        else:
            geo = N('ShaderNodeNewGeometry')
            def vm(op, x, y=None):
                n = N('ShaderNodeVectorMath'); n.operation = op; L.new(x, n.inputs[0])
                if y is not None:
                    i = n.inputs['Scale'] if op == 'SCALE' else n.inputs[1]
                    if isinstance(y, (int, float, tuple)): i.default_value = y
                    else: L.new(y, i)
                return n
            rel = vm('DIVIDE', vm('SUBTRACT', geo.outputs['Position'], tuple(C)).outputs[0], tuple(R)); cr = vm('NORMALIZE', rel.outputs[0]); n = vm('NORMALIZE', vm('ADD', vm('SCALE', geo.outputs['Normal'], .62).outputs[0], vm('SCALE', cr.outputs[0], .75).outputs[0]).outputs[0])
            tr = N('ShaderNodeVectorTransform'); tr.vector_type = 'NORMAL'; tr.convert_from = 'WORLD'; tr.convert_to = 'CAMERA'; L.new(n.outputs[0], tr.inputs[0]); hf = vm('ADD', vm('SCALE', tr.outputs[0], .5).outputs[0], (.5, .5, .5)); sp = N('ShaderNodeSeparateXYZ'); L.new(hf.outputs[0], sp.inputs[0])
            ao = N('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = 1.1; ln = vm('LENGTH', rel.outputs[0]); mr = N('ShaderNodeMapRange'); L.new(ln.outputs['Value'], mr.inputs['Value']); mr.inputs['From Min'].default_value = .1; mr.inputs['From Max'].default_value = .85; mr.inputs['To Min'].default_value = .35; mr.inputs['To Max'].default_value = 1.
            mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(ao.outputs['AO'], mu.inputs[0]); L.new(mr.outputs[0], mu.inputs[1]); sq = N('ShaderNodeMath'); sq.operation = 'SQRT'; L.new(mu.outputs[0], sq.inputs[0]); cb = N('ShaderNodeCombineXYZ'); L.new(sp.outputs[0], cb.inputs[0]); L.new(sp.outputs[1], cb.inputs[1]); L.new(sq.outputs[0], cb.inputs[2]); L.new(cb.outputs[0], em.inputs[0])
        if a is not None:
            tb = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); L.new(a, mx.inputs[0]); L.new(tb.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
        else: L.new(em.outputs[0], out.inputs[0])
if __name__ == '__main__':
    v = sys.argv[1]; spp = int(sys.argv[2]) if len(sys.argv) > 2 else 40; which = [int(q) for q in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(AZ * len(EL)); info = {}
    for mode in 'cn':
        obs = scene(v); bpy.context.view_layer.update(); H, R = 0, 0
        for o in obs:
            lo, hi = bbox(o); H = max(H, hi[2]); m = o.matrix_world; n = len(o.data.vertices); q = np.empty(n * 3, 'f4'); o.data.vertices.foreach_get('co', q); q = q.reshape(-1, 3); W = np.array(m); q = q @ W[:3, :3].T + W[:3, 3]; R = max(R, float(np.percentile(np.hypot(q[:, 0], q[:, 1]), 99.7)))
        sc, cam = setup(64, 64, spp if mode == 'c' else max(8, spp // 2)); sc.cycles.transparent_max_bounces = 64; sc.view_settings.view_transform = 'Standard' if mode == 'c' else 'Raw'; rewire(mode, (0, 0, H * .42), (R, R, H * .62)); info = dict(H=round(H, 3), R=round(R, 3)); print(v, mode, info, flush=True); t0 = time.time()
        for f in which:
            e = math.radians(EL[f // AZ]); az = math.radians(f % AZ * 360 / AZ); hx, hy = R * 1.03, (H / 2 * math.cos(e) + R * math.sin(e)) * 1.02; w = max(32, int(round(FH * 1.5 * hx / hy))); h = int(FH * 1.5); sc.render.resolution_x, sc.render.resolution_y = w, h; cam.data.ortho_scale = 2 * max(hx, hy)
            cam.location = Vector((math.sin(az) * math.cos(e), -math.cos(az) * math.cos(e), math.sin(e))) * 80 + Vector((0, 0, H / 2)); cam.rotation_euler = (math.pi / 2 - e, 0, az); sc.render.filepath = f'{O}{v}_{f:02d}_{mode}.png'; bpy.ops.render.render(write_still=True)
        print('  ', len(which), 'frames', round(time.time() - t0), 's', flush=True)
    json.dump(info, open(f'{O}{v}.json', 'w'))
