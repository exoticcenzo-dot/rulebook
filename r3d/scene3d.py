"""THE RULE BOOK in genuine 3D (2026-12-01 prototype): Blender scene with a 3D Clyde at Victoria Falls.
Toon look: cel-shaded materials (Eevee Shader-to-RGB) or soft Principled (Cycles) + Freestyle ink outlines."""
import bpy, math, sys, os, time
from mathutils import Vector

ENGINE = os.environ.get("RB3D_ENGINE", "BLENDER_EEVEE")
RES = (int(os.environ.get("RB3D_W", 540)), int(os.environ.get("RB3D_H", 960)))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def rgb(b, g, r): return (r / 255, g / 255, b / 255, 1)  # series colours are stored BGR

def toon(name, col, shade=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if ENGINE == "BLENDER_EEVEE":
        d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = col
        s2r = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "CONSTANT"
        cr.elements[0].position = 0.0; cr.elements[0].color = (shade, shade, shade, 1)
        cr.elements[1].position = 0.32; cr.elements[1].color = (1, 1, 1, 1)
        mixc = nt.nodes.new("ShaderNodeMix"); mixc.data_type = "RGBA"; mixc.blend_type = "MULTIPLY"; mixc.inputs[0].default_value = 1
        mixc.inputs[6].default_value = col
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(d.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], mixc.inputs[7]); nt.links.new(mixc.outputs[2], em.inputs[0])
        nt.links.new(em.outputs[0], out.inputs[0])
    else:
        p = nt.nodes.new("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = col
        p.inputs["Roughness"].default_value = .9
        nt.links.new(p.outputs[0], out.inputs[0])
    return m

def emit(name, col, k=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = col; e.inputs[1].default_value = k; nt.links.new(e.outputs[0], o.inputs[0]); return m

_HULL = None
def hull_mat():
    global _HULL
    if _HULL is None:
        _HULL = emit("hull", (0.02, 0.02, 0.03, 1), 1.0); _HULL.use_backface_culling = True
    return _HULL

def obj_mat(o, m, outline=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    if outline and os.environ.get("RB3D_OUTLINE", "hull") == "hull":  # inverted-hull ink outline
        o.data.materials.append(hull_mat())
        sm = o.modifiers.new("ink", "SOLIDIFY"); sm.thickness = -.018; sm.use_flip_normals = True; sm.material_offset = 1
    return o

def sphere(loc, r, m, scale=(1, 1, 1), seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object; o.scale = scale; return obj_mat(o, m)

def limb(a, b, r, m):
    """Capsule from point a to point b."""
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=L, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    obj_mat(o, m); sphere(a, r, m, seg=24); sphere(b, r, m, seg=24); return o

def parent_all(objs, root):
    for o in objs:
        if o is not root: o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()

def clyde(x=0, y=0):
    """3D Clyde: big white head, blue beanie + pom-pom, blue headphones, red heavy-lidded eyes, blush,
    orange puffer jacket with yellow buttons, scarf, cream trousers, dark shoes."""
    ink = toon("ink", (0.02, 0.02, 0.03, 1), 1)
    skin = toon("skin", (0.97, 0.97, 0.98, 1), .72)
    blue = toon("blue", rgb(240, 150, 50)); orange = toon("orange", (0.95, 0.45, 0.08, 1)); yel = toon("yel", (1, .8, .1, 1))
    cream = toon("cream", (0.9, 0.88, 0.8, 1)); shoe = toon("shoe", (0.12, 0.11, 0.13, 1)); eyew = toon("eyew", (1, .85, .85, 1), .85)
    blush = emit("blush", (1, .55, .6, 1), .9); red = toon("red", (0.75, .1, .12, 1))
    objs = []
    root = bpy.data.objects.new("CLYDE", None); bpy.context.collection.objects.link(root); root.location = (x, y, 0)
    # legs and shoes
    for s in (-1, 1):
        objs.append(limb((x + .13 * s, y, .12), (x + .12 * s, y, .92), .085, cream))
        objs.append(sphere((x + .14 * s, y - .06, .07), .12, shoe, (1, 1.5, .6)))
    # body: puffer jacket
    objs.append(sphere((x, y, 1.32), .36, orange, (1, .78, 1.15)))
    for k in range(3): objs.append(sphere((x, y - .27, 1.18 + k * .15), .035, yel))
    objs.append(sphere((x, y, 1.72), .2, blue, (1.6, 1.25, .45)))  # scarf
    # arms (right arm waving)
    objs.append(limb((x - .34, y, 1.6), (x - .5, y - .05, 1.15), .075, orange)); objs.append(sphere((x - .52, y - .05, 1.1), .08, skin))
    objs.append(limb((x + .34, y, 1.6), (x + .62, y - .12, 2.0), .075, orange)); hand = sphere((x + .66, y - .13, 2.08), .08, skin)
    objs.append(hand)
    # head
    hz = 2.25; objs.append(sphere((x, y, hz), .52, skin))
    objs.append(sphere((x, y, hz + .06), .545, blue, (1, 1, .95)))  # beanie dome (top half shows above the head)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y - .02, hz - .17)); cut = bpy.context.object; cut.scale = (1.3, 1.3, .66)
    bd = objs[-1]; mod = bd.modifiers.new("cut", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = cut
    bpy.context.view_layer.objects.active = bd; bpy.ops.object.modifier_apply(modifier="cut"); bpy.data.objects.remove(cut)
    bpy.ops.mesh.primitive_torus_add(major_radius=.52, minor_radius=.065, location=(x, y, hz + .2)); rim = obj_mat(bpy.context.object, blue); objs.append(rim)
    objs.append(sphere((x, y, hz + .64), .11, blue))  # pom-pom
    for s in (-1, 1): objs.append(sphere((x + .53 * s, y, hz + .02), .14, blue, (.55, 1, 1)))  # headphones
    # face (looks at camera, -Y)
    for s in (-1, 1):
        e = sphere((x + .17 * s, y - .45, hz - .01), .1, eyew, (1, .6, 1.2)); objs.append(e)
        objs.append(sphere((x + .17 * s, y - .52, hz - .03), .045, red, (1, .5, 1)))
        objs.append(sphere((x + .17 * s, y - .5, hz + .085), .105, skin, (1.1, .45, .32)))  # heavy lid
        objs.append(sphere((x + .27 * s, y - .44, hz - .15), .06, blush, (1.2, .4, .7)))
    objs.append(limb((x - .09, y - .5, hz - .22), (x + .1, y - .49, hz - .2), .018, ink))  # smirk
    parent_all(objs, root)
    return root, hand

def falls_set():
    grass = toon("grass", (.25, .55, .22, 1)); rock = toon("rock", (.42, .36, .3, 1)); trunk = toon("trunk", (.35, .22, .12, 1))
    leaf = toon("leaf", (.2, .5, .18, 1)); rail = toon("rail", (.45, .3, .16, 1))
    water = emit("water", (.92, .96, 1, 1), 1.4)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); obj_mat(bpy.context.object, grass)
    bpy.ops.mesh.primitive_cube_add(location=(0, 16, 2.2)); c = obj_mat(bpy.context.object, rock); c.scale = (22, 2, 2.6)
    # the falls: a curtain of water with animated noise streaks
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 13.8, 2.6), rotation=(math.radians(90), 0, 0))
    wf = bpy.context.object; wf.scale = (16, 5.2, 1); wm = bpy.data.materials.new("falls"); wm.use_nodes = True; nt = wm.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); n = nt.nodes.new("ShaderNodeTexNoise")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (40, 1.5, 1)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (.55, .7, .8, 1); ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs[0]); nt.links.new(n.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); e.inputs[1].default_value = 1.2
    mp.inputs["Location"].default_value = (0, 0, 0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (0, 6, 0); mp.inputs["Location"].keyframe_insert("default_value", frame=241)
    wf.data.materials.append(wm)
    for x, y in ((-3.2, 4), (3.4, 5), (-6, 8), (6.5, 7.5), (-1.8, 9)):  # trees
        limb((x, y, 0), (x, y, 2.2), .14, trunk); sphere((x, y, 2.8), 1.1, leaf, (1, 1, .85)); sphere((x + .5, y, 2.4), .8, leaf)
    for k in range(-4, 5): limb((k * .9, 1.6, 0), (k * .9, 1.6, .9), .05, rail)  # viewpoint railing
    limb((-3.6, 1.6, .9), (3.6, 1.6, .9), .05, rail); limb((-3.6, 1.6, .55), (3.6, 1.6, .55), .04, rail)
    # sky
    w = bpy.data.worlds.new("sky"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (.55, .78, 1, 1); bg.inputs[1].default_value = 1.0

def camera_and_light(target):
    sc = bpy.context.scene
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 38; cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (1.2, -5.2, 1.9); tr = cam.constraints.new("TRACK_TO"); tr.target = target; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    cam.keyframe_insert("location", frame=1); cam.location = (-.4, -3.6, 2.0); cam.keyframe_insert("location", frame=72)
    sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 3.5; sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))

def setup_render(out, f0, f1, fps=24):
    sc = bpy.context.scene; r = sc.render
    r.engine = ENGINE; r.resolution_x, r.resolution_y = RES; r.resolution_percentage = 100; r.fps = fps
    sc.frame_start, sc.frame_end = f0, f1
    r.use_freestyle = os.environ.get("RB3D_OUTLINE", "hull") == "freestyle"; fs = sc.view_layers[0].freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("ink")
    if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.thickness = 3.2 * RES[0] / 540; ls.linestyle.color = (0.02, 0.02, 0.03)
    if ENGINE == "CYCLES":
        sc.cycles.samples = int(os.environ.get("RB3D_SAMPLES", 16)); sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
    else:
        sc.eevee.taa_render_samples = int(os.environ.get("RB3D_SAMPLES", 8))
    sc.view_settings.view_transform = "Standard"
    r.filepath = out; r.image_settings.file_format = "PNG"

if __name__ == "__main__":
    reset(); falls_set(); root, hand = clyde(0, 0)
    tgt = bpy.data.objects.new("tgt", None); bpy.context.collection.objects.link(tgt); tgt.location = (0, 0, 1.7)
    camera_and_light(tgt)
    # simple animation: idle bob + wave
    for f in range(1, 73, 4):
        root.location.z = .03 * math.sin(f / 24 * 2 * math.pi * 1.2); root.keyframe_insert("location", frame=f)
        hand.location.x = .66 + .08 * math.sin(f / 24 * 2 * math.pi * 2.2); hand.keyframe_insert("location", frame=f)
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/r3d/f_"
    f0 = int(os.environ.get("RB3D_F0", 1)); f1 = int(os.environ.get("RB3D_F1", 1))
    setup_render(out, f0, f1); bpy.context.scene.frame_step = int(os.environ.get("RB3D_STEP", 1))
    t = time.time(); bpy.ops.render.render(animation=True); print("render s/frame", (time.time() - t) / (f1 - f0 + 1))
