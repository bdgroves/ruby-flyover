import bpy, math, sys, os, time
from mathutils import Vector
def openf(k): bpy.ops.wm.open_mainfile(filepath=f'/home/claude/rc/stone/m/{k}/{k}.blend', load_ui=False)
def only(name):
    sc = bpy.context.scene; ob = sc.objects[name]
    for o in sc.objects: o.hide_render = o is not ob; o.hide_viewport = o is not ob
    def show(lc):
        lc.exclude = False; lc.hide_viewport = False; lc.collection.hide_render = False
        for c in lc.children: show(c)
    show(bpy.context.view_layer.layer_collection)
    return ob
def setup(w, h, spp):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.film_transparent = True; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 3; c.transparent_max_bounces = 12; r.use_persistent_data = True; sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.get('icam') or bpy.data.objects.new('icam', bpy.data.cameras.new('icam')); 
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.clip_end = 500; sc.camera = cam; cam.hide_render = False; cam.hide_viewport = False; return sc, cam
def bbox(ob):
    d = bpy.context.evaluated_depsgraph_get(); m = ob.evaluated_get(d); P = [m.matrix_world @ Vector(c) for c in m.bound_box]; return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
