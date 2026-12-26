"""Light the street in Cycles and bake it.

Outputs (raw .npy / .png in WORK/bake, packed for the web by tools/pack.py):
  lm_on, lm_off   irradiance for ground + walls (street lit / every sign out)
  probe_on/off    ambient-cube strips: light arriving from 5 directions along the street, for things that move
"""
import os, math, time
import bpy
import numpy as np
from kit import LAYERS

GEN = {**{n: "t-" + n for n in ("mosaic", "concrete", "pavers", "asphalt", "shutter", "windows", "bills")},
       "fascia1": "s-fascia1", "fascia2": "s-fascia2", "pier": "s-pier", "misc": "s-misc", "trade": "s-trade",
       **{n: "i-" + n for n in ("watch", "movers", "office", "umbrella", "seafood", "money", "karaoke", "tailor", "laundry", "cafe")}}
# how bright things are as lamps, relative to how bright they look. A shop is a bigger lamp than its picture.
GAIN = dict(relief=9.0, neon=30.0, walls=5.0, billboard=7.0, ground=0.0)


def obj_from(mesh, uv1):
    a = mesh.arrays(); n = mesh.n
    me = bpy.data.meshes.new(mesh.name)
    faces = np.arange(n, dtype=np.int32)
    me.vertices.add(n); me.vertices.foreach_set("co", a["P"].ravel())
    me.loops.add(n); me.loops.foreach_set("vertex_index", faces)
    me.polygons.add(n // 4); me.polygons.foreach_set("loop_start", np.arange(0, n, 4, dtype=np.int32))
    K = a["K"][::4].astype(int); used = sorted(set(K.tolist())); remap = {k: i for i, k in enumerate(used)}
    me.update(calc_edges=True)
    me.polygons.foreach_set("material_index", np.array([remap[k] for k in K], np.int32))
    l = me.uv_layers.new(name="uv0"); l.uv.foreach_set("vector", a["U"].ravel())
    if uv1 is not None:
        l = me.uv_layers.new(name="lm"); l.uv.foreach_set("vector", uv1.ravel())
        me.uv_layers.active = l; l.active_render = True
    t = me.attributes.new("tint", "FLOAT_COLOR", "POINT"); t.data.foreach_set("color", np.concatenate([a["C"], np.ones((n, 1), np.float32)], 1).ravel())
    e = me.attributes.new("emitk", "FLOAT", "POINT"); e.data.foreach_set("value", a["E"])
    s = me.attributes.new("sid", "FLOAT", "POINT"); s.data.foreach_set("value", a["S"])
    ob = bpy.data.objects.new(mesh.name, me); bpy.context.scene.collection.objects.link(ob)
    return ob, [LAYERS[k] for k in used]


def material(name, layer, gain, work, target):
    m = bpy.data.materials.new(f"{name}_{layer}"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; link = nt.links.new
    out = N("ShaderNodeOutputMaterial"); add = N("ShaderNodeAddShader"); dif = N("ShaderNodeBsdfDiffuse"); emi = N("ShaderNodeEmission")
    tint = N("ShaderNodeAttribute"); tint.attribute_name = "tint"; col = tint.outputs["Color"]
    if layer in GEN:
        tex = N("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f"{work}/gen/{GEN[layer]}.png", check_existing=True)
        uv = N("ShaderNodeUVMap"); uv.uv_map = "uv0"; link(uv.outputs[0], tex.inputs[0])
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1
        link(tex.outputs[0], mix.inputs[6]); link(col, mix.inputs[7]); col = mix.outputs[2]
    link(col, dif.inputs[0]); link(col, emi.inputs[0])
    e = N("ShaderNodeAttribute"); e.attribute_name = "emitk"; mul = N("ShaderNodeMath"); mul.operation = "MULTIPLY"
    link(e.outputs["Fac"], mul.inputs[0]); mul.inputs[1].default_value = gain; mul.name = "gain"
    link(mul.outputs[0], emi.inputs[1]); link(dif.outputs[0], add.inputs[0]); link(emi.outputs[0], add.inputs[1]); link(add.outputs[0], out.inputs[0])
    if target:
        t = N("ShaderNodeTexImage"); t.image = target; nt.nodes.active = t; t.select = True
        u = N("ShaderNodeUVMap"); u.uv_map = "lm"; link(u.outputs[0], t.inputs[0])
    return m


def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("CUDA",):
        try:
            p.compute_device_type = kind; p.get_devices()
            for d in p.devices: d.use = d.type == kind
            if any(d.use for d in p.devices): return kind
        except Exception as e: print(e)
    return None


def run(WORK, OUT, meshes, SIZE, QUICK, NOBAKE):
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    lm = bpy.data.images.new("lm", SIZE, SIZE, float_buffer=True, alpha=False); lm.colorspace_settings.name = "Non-Color"
    obs = {}
    for name, (mesh, uv1) in meshes.items():
        ob, layers = obj_from(mesh, uv1); obs[name] = ob
        for l in layers: ob.data.materials.append(material(name, l, GAIN[name], WORK, lm if uv1 is not None else None))
    for m in obs["billboard"].data.materials:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_DIFFUSE" or n.type == "EMISSION":
                for l in list(n.inputs[0].links): m.node_tree.links.remove(l)
                n.inputs[0].default_value = (1, .86, .35, 1)
    w = bpy.data.worlds.new("night"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (.20, .16, .30, 1); bg.inputs[1].default_value = .10
    sc.render.engine = "CYCLES"; kind = gpu(); sc.cycles.device = "GPU" if kind else "CPU"; print("device", kind)
    sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3
    sc.cycles.sample_clamp_indirect = 4; sc.cycles.sample_clamp_direct = 30
    os.makedirs(WORK + "/bake", exist_ok=True)

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    from mathutils import Vector
    def look(p, t, fov=50):
        cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); cam.data.angle = math.radians(fov)
    if NOBAKE or QUICK:
        sc.render.resolution_x, sc.render.resolution_y = 960, 600; sc.cycles.samples = 48; sc.cycles.use_denoising = True
        sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = -1.6
        for i, (p, t, f) in enumerate([((0, .6, 1.6), (0, 40, 5.0), 62), ((3.0, 9, 1.65), (-6, 9.4, 2.1), 58), ((-3.0, 19, 1.65), (6, 18.6, 2.1), 58), ((3.0, 69, 1.65), (-6, 70, 2.1), 58), ((0, 101, 1.7), (0, 60, 5.5), 62), ((3.0, 49, 1.65), (-6, 49, 2.1), 58)]):
            look(p, t, f); sc.render.filepath = f"{WORK}/bake/view{i}.png"; bpy.ops.render.render(write_still=True)
        if NOBAKE: return

    def set_off(off):
        for name, ob in obs.items():
            for m in ob.data.materials:
                g = m.node_tree.nodes["gain"]; nt = m.node_tree
                if name in ("neon", "relief", "billboard"): g.inputs[1].default_value = 0.0 if off else GAIN[name]
                else:   # walls: only sid 31 (street lamps, stairs, a few windows) survives
                    e = next(n for n in nt.nodes if n.type == "EMISSION")
                    if off:
                        s = nt.nodes.new("ShaderNodeAttribute"); s.attribute_name = "sid"
                        c = nt.nodes.new("ShaderNodeMath"); c.operation = "COMPARE"; c.inputs[1].default_value = 31; c.inputs[2].default_value = .5; nt.links.new(s.outputs["Fac"], c.inputs[0])
                        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; nt.links.new(g.outputs[0], k.inputs[0]); nt.links.new(c.outputs[0], k.inputs[1]); nt.links.new(k.outputs[0], e.inputs[1])
                    else: nt.links.new(g.outputs[0], e.inputs[1])

    def bake(objs, samples):
        sc.cycles.samples = samples
        for o in bpy.data.objects: o.select_set(False)
        for o in objs: o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=3, margin_type="EXTEND", use_clear=True)

    def grab(im):
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)[:, :, :3].astype(np.float16)

    # probe strips: thin planes that receive light and touch nothing else
    lanes = [-5.0, -2.6, 0.0, 2.6, 5.0]; NP = 220; Y0, Y1 = -6.0, 104.0
    pim = bpy.data.images.new("probe", NP, 25, float_buffer=True, alpha=False); pim.colorspace_settings.name = "Non-Color"
    pv, pu = [], []
    dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]
    strips = []
    for li, x in enumerate(lanes):
        for di, d in enumerate(dirs):
            row = li * 5 + di; V, F, U = [], [], []
            for k in range(NP):
                y = Y0 + (Y1 - Y0) * (k + .5) / NP; h = .22; z = 1.0; n = Vector(d)
                a = Vector((0, 1, 0)) if abs(n.y) < .5 else Vector((1, 0, 0)); b = n.cross(a); c = Vector((x, y, z))
                q = [c - a*h - b*h, c + a*h - b*h, c + a*h + b*h, c - a*h + b*h]; i = len(V); V += q; F.append((i, i+1, i+2, i+3))
                U += [((k + .1) / NP, (row + .1) / 25), ((k + .9) / NP, (row + .1) / 25), ((k + .9) / NP, (row + .9) / 25), ((k + .1) / NP, (row + .9) / 25)]
            me = bpy.data.meshes.new("strip"); me.from_pydata(V, [], F); l = me.uv_layers.new(name="lm"); l.uv.foreach_set("vector", np.array(U, np.float32).ravel())
            ob = bpy.data.objects.new("strip", me); sc.collection.objects.link(ob)
            for a in ("visible_diffuse", "visible_shadow", "visible_glossy", "visible_transmission", "visible_camera"): setattr(ob, a, False)
            strips.append(ob)
    pm = bpy.data.materials.new("strip"); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); nt.links.new(d.outputs[0], o.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = pim; nt.nodes.active = t
    for s in strips: s.data.materials.append(pm)

    S = int(os.environ.get("SAMPLES", 48 if QUICK else 1024))      # SAMPLES=160 is enough to look at
    for tag, off in (("on", False), ("off", True)):
        t0 = time.time(); set_off(off)
        bake([obs["ground"], obs["walls"]], S if not off else max(32, S // 2)); np.save(f"{WORK}/bake/lm_{tag}.npy", grab(lm))
        bake(strips, S * 2); np.save(f"{WORK}/bake/probe_{tag}.npy", grab(pim)); print("baked", tag, round(time.time() - t0), "s")
    # texel occupancy, so the denoiser never mixes neighbours that are not neighbours
    bpy.ops.wm.save_as_mainfile(filepath=WORK + "/street.blend", compress=True)
