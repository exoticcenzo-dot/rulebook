"""THE RULE BOOK 3D specials (2026-12-07, first used for the chapter 4 finale, Ep 40).

A script with top-level "render": "3d" is rendered like any other episode (same voices, timing, captions,
watermark, hook, rule card, end card, secret frame), but the cast is built and animated in Blender and lit
by the painted background it stands in front of. The painted backgrounds are used exactly as they are:
the 3D cast is rendered on a transparent film with a shadow catcher, so its shadows fall onto the painting.

    python3 show.py render N        # detects "render": "3d" and calls this module first
    RB3D_FPS=12 (animation on twos), RB3D_RES=576x1024, RB3D_SAMPLES=12 tune speed/quality.

Pipeline: plan(show) samples the episode's state (who is on screen, where, mood, mouth, camera) at the 3D
frame rate; build() makes the cast; animate() keyframes it; render() writes RGBA frames; layer() is called by
show.py for every output frame and returns the painted plate with the 3D cast composited on it.
"""
import os, math, json, time
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
FPS3 = int(os.environ.get("RB3D_FPS", 10))
RES = tuple(int(v) for v in os.environ.get("RB3D_RES", "576x1024").split("x"))
SAMPLES = int(os.environ.get("RB3D_SAMPLES", 8))
W, H = 1080, 1920
PX = 180.0  # 2D pixels per 3D metre (cast x 540 -> X 0)


def bgr2rgb(c, k=1.0):
    b, g, r = [float(v) / 255 for v in c]
    lin = lambda u: (u / 12.92) if u <= .04045 else ((u + .055) / 1.055) ** 2.4  # sRGB -> linear for Blender
    return (lin(r) * k, lin(g) * k, lin(b) * k, 1)


# ---------------------------------------------------------------- planning (pure python, uses show.py state)
def plan(S, show):
    """Sample everything the 3D scene needs, at FPS3, from a show.Show instance."""
    D = S.D if hasattr(S, "D") else max(x["b"] for x in S.tl)
    n = int(D * FPS3) + 1
    frames = []
    for i in range(n):
        t = i / FPS3
        x = S.shot_at(t); sh = x["sh"]
        cur = None
        for a, b, ln in x["lines"]:
            if a <= t < b: cur = (a, b, ln)
        cast = {c["who"]: dict(c) for c in sh.get("cast", [])}
        for a, b, ln in x["lines"]:
            if a <= t and len(ln) > 2 and isinstance(ln[2], dict):
                who_ = ln[0] if ln[0] in cast else ln[2].get("on")
                if who_ in cast: cast[who_].update({k: v for k, v in ln[2].items() if k != "on"})
        spk = cur[2][0] if cur and cur[2][0] in cast else (cur[2][2].get("on") if cur and len(cur[2]) > 2 and isinstance(cur[2][2], dict) else None)
        talk = cur is not None and cur[2][0] in cast and t - cur[0] < S.info[cur[0]][0] + .08
        mo = 0.0
        if talk:
            env = S.info[cur[0]][1]; k = int(max(0.0, t - cur[0] - .08) * 30)
            mo = float(env[k]) if k < len(env) else 0.0
            mo = min(1.0, max(0.0, (mo - .03) / .16))
        card = x["card"] and x["card"][0] <= t
        end = x["end"] and x["end"][0] <= t
        # camera: close-up on the speaker, wide every 4th line / on cards / end card / hush / no line
        li = sum(len(y["lines"]) for y in S.tl if y["a"] < x["a"]) + ([l[0] for l in x["lines"]].index(cur[0]) if cur else 0)
        focus = spk if (spk in cast and not card and not end) else None
        if focus and cur:
            L_ = cur[1] - cur[0]; ca = cur[0] + max(1.0, L_ * .5)
            oc = cur[2][2] if len(cur[2]) > 2 and isinstance(cur[2][2], dict) else {}
            if oc.get("cut", True) is not False and len(cast) > 1 and L_ >= 2.6 and ca <= t < ca + .7:  # reaction cutaway
                oth = [w for w in cast if w != spk]; focus = min(oth, key=lambda w: abs(cast[w]["x"] - cast[spk]["x"]))
        wide = (focus is None) or (li % 4 == 3 and len(cast) > 1 and focus == spk and (cast[spk].get("mood") not in ("shock", "angry", "happy")))
        frames.append(dict(t=t, shot=S.tl.index(x), set=sh["set"], night=bool(sh.get("night")), cast=cast, spk=spk, talk=talk, mo=mo,
                           focus=None if wide else focus, line_t=(t - cur[0]) if cur else None, line_a=cur[0] if cur else None))
    return frames


def cam_for(f):
    """Camera for one sampled frame: (eye, target, lens). Shared by Blender and the plate crop."""
    cast = f["cast"]
    if not cast:
        return (0.0, -9.0, 1.9), (0.0, 0.0, 1.6), 32.0
    xs = [(c["x"] - 540) / PX for c in cast.values()]
    if f["focus"] and f["focus"] in cast:
        X = (cast[f["focus"]]["x"] - 540) / PX; side = 1 if cast[f["focus"]].get("face", "r") == "l" else -1
        lt = f["line_t"] or 0.0
        push = min(1.0, lt / 2.5) * .35  # slow push-in while they talk
        md = cast[f["focus"]].get("mood")
        if md in ("shock", "angry") and lt < .9: push += .6  # punch-in on the take
        return (X + .7 * side, -6.6 + push, 2.45), (X, 0.0, 1.95), 40.0
    cx = (min(xs) + max(xs)) / 2; span = max(xs) - min(xs)
    d = 10.5 + span * 1.1
    return (cx, -d, 2.0), (cx, 0.0, 1.5), 32.0


# ---------------------------------------------------------------- Blender scene
def _bpy():
    import bpy
    return bpy


def build_scene(show, frames):
    bpy = _bpy(); from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = {}

    def toon(name, col, rough=.75, emis=0.0):
        key = (name, tuple(col))
        if key in mats: return mats[key]
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
        p = nt.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value = col; p.inputs["Roughness"].default_value = rough
        try: p.inputs["Specular IOR Level"].default_value = .25
        except Exception: pass
        if emis:
            p.inputs["Emission Color"].default_value = col; p.inputs["Emission Strength"].default_value = emis
        mats[key] = m; return m

    INK = toon("ink", (0.01, 0.01, 0.012, 1), .6)

    def put(o, m, ink=True, smooth=True):
        o.data.materials.clear(); o.data.materials.append(m)
        if smooth:
            for p in o.data.polygons: p.use_smooth = True
        if ink and os.environ.get("RB3D_INK", "fs") == "hull":  # inverted-hull ink outline
            hull = mats.get("_hull")
            if hull is None:
                hull = bpy.data.materials.new("_hull"); hull.use_nodes = True; nt = hull.node_tree; nt.nodes.clear()
                out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
                em.inputs[0].default_value = (0.008, 0.008, 0.01, 1)
                geo = nt.nodes.new("ShaderNodeNewGeometry"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(geo.outputs["Backfacing"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], out.inputs[0])  # Cycles has no backface culling: hide the hull's near side
                hull.use_backface_culling = True; mats["_hull"] = hull
            o.data.materials.append(hull)
            sm = o.modifiers.new("ink", "SOLIDIFY"); sm.thickness = -.022; sm.use_flip_normals = True; sm.material_offset = 1
        return o

    def sphere(loc, r, m, scale=(1, 1, 1), seg=40, ink=True, parent=None):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
        o = bpy.context.object; o.scale = scale; put(o, m, ink)
        if parent: o.parent = parent
        return o

    def dome(loc, r, m, scale=(1, 1, 1), cut=0.0, parent=None):
        """Sphere with everything below local height cut*r removed (hats and hair that stay off the face)."""
        import bmesh
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(0, 0, 0))
        o = bpy.context.object; bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < cut * r], context="VERTS"); bm.to_mesh(o.data); bm.free()
        o.location = loc; o.scale = scale; put(o, m)
        if parent: o.parent = parent
        return o

    def cyl(r, m, ink=True, parent=None):
        """Unit-length capsule along local +Z from the origin (scaled in Z to the limb length each frame)."""
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=1.0, location=(0, 0, .5))
        o = bpy.context.object
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR"); put(o, m, ink)
        if parent: o.parent = parent
        return o

    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc
        if parent: e.parent = parent
        return e

    show.CURRENT_EP = show.CURRENT_EP if hasattr(show, "CURRENT_EP") else 40
    who_all = sorted({w for f in frames for w in f["cast"]})
    chars = {}
    for who in who_all:
        base = show.CAST.get(who) or json.load(open(os.path.join(HERE, "..", "series.json")))["characters"].get(who, {})
        L = show.glowup(who, base) if who in show.CAST else dict(base)
        top = bgr2rgb(L.get("top", L.get("suit", (200, 200, 200)))); pants = bgr2rgb(L.get("pants", (70, 62, 58)))
        acc = bgr2rgb(L.get("accent", (50, 190, 255))); hair_c = bgr2rgb(L.get("hair_col") or (36, 34, 40))
        skin = toon("skin_" + who, (0.93, 0.92, 0.9, 1), .6)
        sclera = toon("scl_" + who, (1, .86, .86, 1) if L.get("red_eyes") else (1, 1, 1, 1), .4, .15)
        topm = toon("top_" + who, top); pantm = toon("pant_" + who, pants); accm = toon("acc_" + who, acc)
        shoe = toon("shoe", (0.04, 0.035, 0.04, 1)); hairm = toon("hair_" + who, hair_c, .8)
        gold = toon("gold", (1.0, .65, .08, 1), .3)
        sc_ = float(L.get("scale") or 1.0)
        root = empty(who.upper())
        body = empty(who + "_body", (0, 0, 0), root)
        # legs + shoes
        for s in (-1, 1):
            lg = cyl(.085, pantm, parent=body); lg.location = (.14 * s, 0, .1); lg.scale = (1, 1, .85)
            sphere((.15 * s, -.07, .08), .12, shoe, (1, 1.6, .6), parent=body)
        # torso (bean) + gear
        torso = sphere((0, 0, 1.32), .37, topm, (1, .72, 1.12), parent=body)
        if "chain" in L.get("gear", []):
            bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.025, location=(0, -.2, 1.55), rotation=(math.radians(70), 0, 0))
            o = bpy.context.object; put(o, gold, ink=False); o.parent = body
        if "scarf" in L.get("gear", []):
            bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.07, location=(0, 0, 1.73))
            o = bpy.context.object; put(o, accm); o.parent = body
        if "tie" in L.get("gear", []):
            sphere((0, -.27, 1.35), .06, accm, (1, .4, 2.8), parent=body)
        # arms: shoulder -> hand capsules, re-aimed every frame
        arms = {}
        for s, nm in ((1, "F"), (-1, "B")):
            sh_ = empty(who + "_sh" + nm, (.33 * s, 0, 1.62), body)
            arm = cyl(.075, topm, parent=sh_)
            hand = sphere((0, 0, 0), .085, skin, parent=body)
            arms[nm] = (sh_, arm, hand, s)
        # head group
        neck = empty(who + "_neck", (0, 0, 1.78), body)
        head = empty(who + "_head", (0, 0, .48), neck)
        sphere((0, 0, 0), .52, skin, parent=head)
        hair = L.get("hair")
        if hair == "afro":
            sphere((0, .22, .26), .66, hairm, (1, .9, .92), parent=head)
        elif hair == "bun":
            dome((0, .03, .14), .545, hairm, cut=-.05, parent=head); sphere((0, .1, .66), .2, hairm, parent=head)
        elif hair == "neat":
            dome((0, .03, .14), .545, hairm, cut=-.05, parent=head)
        elif hair == "spiky":
            dome((0, .03, .16), .545, hairm, cut=-.05, parent=head)
            for k in range(-5, 6):  # Cenzo's spiky locs: thick spikes fanning over the crown
                a = math.radians(k * 16)
                for yy in (-.12, .18):
                    sp = sphere((.5 * math.sin(a), yy, .3 + .3 * math.cos(a)), .13, hairm, (1, 1, 2.4), parent=head); sp.rotation_euler = (0, a, 0)
        elif hair in ("beanie", "cap"):
            dome((0, 0, .2), .56, accm, cut=0.0, parent=head)
            bpy.ops.mesh.primitive_torus_add(major_radius=.55, minor_radius=.075, location=(0, 0, .22)); o = bpy.context.object; put(o, accm); o.parent = head
            if hair == "beanie": sphere((0, 0, .78), .12, accm, parent=head)
        elif hair == "bucket":  # the Prof's orange bucket hat
            hatm = toon("hat_" + who, bgr2rgb((40, 140, 245)))
            dome((0, 0, .2), .56, hatm, (1, 1, .9), parent=head)
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.82, depth=.05, location=(0, 0, .14)); o = bpy.context.object; put(o, hatm); o.parent = head
        if "headphones" in L.get("gear", []):
            for s in (-1, 1): sphere((.53 * s, 0, .02), .15, accm, (.55, 1, 1), parent=head)
        if "beard" in L.get("gear", []):
            sphere((0, -.32, -.32), .3, toon("beard", (0.8, .8, .8, 1)), (1, .6, .7), parent=head)
        # face (front is -Y)
        face = {}
        for s, nm in ((-1, "L"), (1, "R")):
            eye = empty(who + "_eye" + nm, (.18 * s, -.44, .02), head)
            scl = sphere((0, 0, 0), .11, sclera, (1, .55, 1.25), parent=eye)
            pup = sphere((0, -.06, 0), .05, INK, (1, .5, 1), ink=False, parent=eye)
            lid = sphere((0, .005, .07), .125, skin, (1.06, .62, .5), parent=eye)
            brow = cyl(.03, INK, ink=False, parent=head); brow.location = (.18 * s - .1, -.47, .2); brow.rotation_euler = (0, math.radians(90), 0); brow.scale = (1, 1, .2)
            face[nm] = (eye, scl, pup, lid, brow, s)
        mouth = sphere((.0, -.475, -.24), .1, toon("mouth", (0.09, 0.015, 0.02, 1), .5), (1, .22, .3), ink=False, parent=head)
        if "glasses" in L.get("gear", []) or who == "nia":
            for s in (-1, 1):
                bpy.ops.mesh.primitive_torus_add(major_radius=.15, minor_radius=.018, location=(.18 * s, -.5, .02), rotation=(math.radians(90), 0, 0))
                o = bpy.context.object; put(o, INK, ink=False); o.parent = head
        if who == "clyde":
            for s in (-1, 1): sphere((.3 * s, -.42, -.15), .06, toon("blush", (1, .5, .55, 1), .5, .3), (1.3, .4, .7), ink=False, parent=head)
        root.scale = (sc_, sc_, sc_)
        chars[who] = dict(root=root, body=body, neck=neck, head=head, arms=arms, face=face, mouth=mouth, L=L)
    return chars


def animate(frames, chars, plate_info):
    bpy = _bpy(); from mathutils import Vector, Quaternion
    sc = bpy.context.scene
    side = plate_info["side"]
    for i, f in enumerate(frames):
        fr = i + 1; t = f["t"]
        for who, C in chars.items():
            c = f["cast"].get(who)
            vis = c is not None
            C["root"].hide_render = not vis; C["root"].keyframe_insert("hide_render", frame=fr)
            for o in C["root"].children_recursive:
                o.hide_render = not vis; o.keyframe_insert("hide_render", frame=fr)
            if not vis: continue
            X = (c["x"] - 540) / PX
            face_r = c.get("face", "r") == "r"
            yaw = math.radians(32 if face_r else -32)
            mood = c.get("mood") or "neutral"
            me = who == f["spk"]
            ls = f["line_t"] if me else None
            # body: idle breathing, squash & stretch take on shock
            sy = 1 + .012 * math.sin(t * 2.6 + hash(who) % 7)
            if me and ls is not None and ls < .6:
                if mood == "shock": sy *= (.86 if ls < .08 else (1.13 if ls < .42 else 1 + .13 * math.exp(-(ls - .42) * 14)))
                else: sy *= 1 - .06 * math.exp(-ls * 8) * math.cos(ls * 24)
            shiver = .025 * math.sin(t * 95) if (me and mood == "shock" and ls is not None and ls < .6) else 0.0
            C["root"].location = (X + shiver, 0, 0); C["root"].rotation_euler = (0, 0, yaw)
            C["root"].keyframe_insert("location", frame=fr); C["root"].keyframe_insert("rotation_euler", frame=fr)
            C["body"].scale = (1 / math.sqrt(sy), 1 / math.sqrt(sy), sy); C["body"].keyframe_insert("scale", frame=fr)
            # head: bob with the voice, look at the speaker, tilt on stressed syllables
            mo = f["mo"] if me else 0.0
            look = 0.0
            if f["spk"] and f["spk"] in f["cast"] and not me:
                look = .35 if f["cast"][f["spk"]]["x"] > c["x"] else -.35
                look = look if face_r else -look
            C["head"].location = (0, 0, .48 + .05 * mo)
            C["head"].rotation_euler = (math.radians(-6 * mo + (4 if mood == "sad" else 0)), math.radians(5 * math.sin(t * 1.7 + len(who))), look * .5)
            C["head"].keyframe_insert("location", frame=fr); C["head"].keyframe_insert("rotation_euler", frame=fr)
            # arms: gestures while talking, poses from "act", relaxed otherwise
            act = c.get("act"); g = int((f["line_a"] or 0) * 10) % 4
            for nm, (sh_, arm, hand, s) in C["arms"].items():
                rest = Vector((.42 * s, -.05, .95))
                tgt = rest
                if act == "hips": tgt = Vector((.45 * s, -.05, 1.12))
                elif act == "cross": tgt = Vector((-.12 * s, -.32, 1.4))
                elif act == "flex": tgt = Vector((.62 * s, -.05, 2.05))
                elif act == "shrug": tgt = Vector((.62 * s, -.2, 1.45))
                elif act == "facepalm" and nm == "F": tgt = Vector((.0, -.55, 2.25))
                elif act == "point" and nm == "F": tgt = Vector((.85, -.35, 1.75))
                elif me and f["talk"] and nm == "F":
                    tgt = [Vector((.75, -.35, 1.7)), Vector((.6, -.4, 1.35)), Vector((.15, -.38, 1.45)), Vector((.55, -.2, 2.05))][g]
                    tgt = tgt + Vector((0, 0, .06 * math.sin(t * 7) * mo))
                if mood == "shock" and me and ls is not None and ls < 1.2: tgt = Vector((.55 * s, -.25, 2.15))
                if not face_r: tgt = Vector((-tgt.x if nm == "F" else tgt.x, tgt.y, tgt.z)) if False else tgt
                shp = Vector((.33 * s, 0, 1.62)); d = tgt - shp
                arm.rotation_mode = "QUATERNION"; arm.rotation_quaternion = d.to_track_quat("Z", "Y")
                arm.scale = (1, 1, d.length); arm.keyframe_insert("rotation_quaternion", frame=fr); arm.keyframe_insert("scale", frame=fr)
                hand.location = tgt; hand.keyframe_insert("location", frame=fr)
            # face: eyes, lids, brows, mouth by mood
            red = bool(C["L"].get("red_eyes"))
            blink = mood not in ("shock",) and ((t + len(who) * .7) % 3.6) < .12
            big = 1.4 if mood == "shock" else 1.0
            lid_drop = {"smug": .45, "sideeye": .5, "focus": .3, "angry": .35, "determined": .35}.get(mood, .0)
            if red and mood != "shock": lid_drop = max(lid_drop, .4)
            if blink: lid_drop = 1.0
            br = {"angry": -28, "determined": -20, "focus": -12, "shock": 18, "sad": 22, "smug": 6, "sideeye": -8, "happy": 10}.get(mood, 0)
            for nm, (eye, scl, pup, lid, brow, s) in C["face"].items():
                eye.scale = (big, big, big); eye.keyframe_insert("scale", frame=fr)
                px = .035 * (-1 if mood == "sideeye" else 0) + .03 * (look / .35 if look else 0)
                pup.location = (px, -.06, 0); pup.scale = (.6 if mood == "shock" else 1, .5, .6 if mood == "shock" else 1)
                pup.keyframe_insert("location", frame=fr); pup.keyframe_insert("scale", frame=fr)
                lid.location = (0, .005, .14 - .14 * lid_drop); lid.scale = (1.06, .62, .5 + .45 * lid_drop * (1 if not blink else 1.4))
                lid.keyframe_insert("location", frame=fr); lid.keyframe_insert("scale", frame=fr)
                ang = br * (-s)
                if mood == "sad": ang = 22 * s
                brow.location = (.18 * s - .1 * math.cos(math.radians(ang)), -.47, .2 + (.08 if mood == "shock" else 0) + .1 * math.sin(math.radians(ang)) * 0)
                brow.rotation_euler = (0, math.radians(90 + ang), 0)
                brow.keyframe_insert("location", frame=fr); brow.keyframe_insert("rotation_euler", frame=fr)
            m = C["mouth"]
            if me and f["talk"]:
                m.scale = (.8 + .5 * mo + (.3 if mood == "happy" else 0), .22, .12 + .7 * mo + (.25 if mood == "shock" else 0))
            else:
                m.scale = {"happy": (1.5, .22, .35), "shock": (.8, .22, .9), "sad": (1.0, .22, .12), "smug": (1.1, .22, .1), "smirk": (1.1, .22, .1)}.get(mood, (.9, .22, .08))
            m.keyframe_insert("scale", frame=fr)
        # camera
        eye_, tgt_, lens = cam_for(f)
        cam = sc.camera
        cam.location = eye_; cam.data.lens = lens
        d = Vector(tgt_) - Vector(eye_); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
        cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr); cam.data.keyframe_insert("lens", frame=fr)
    # hard cuts / stepped animation (on twos): constant interpolation everywhere
    for a in bpy.data.actions:
        try:
            for fc in a.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
        except AttributeError:  # Blender 5 layered actions
            for lay in a.layers:
                for st in lay.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def lights_and_camera(plate_info):
    bpy = _bpy()
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    side = plate_info["side"]; key = plate_info["key"]; amb = plate_info["amb"]; bright = plate_info["bright"]
    sun_d = bpy.data.lights.new("key", "SUN"); sun_d.energy = 2.2 + 2.0 * bright; sun_d.angle = math.radians(8)
    sun_d.color = (float(key[2]), float(key[1]), float(key[0]))
    sun = bpy.data.objects.new("key", sun_d); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(55), 0, math.radians(-38 * side))  # comes from the painting's bright side
    rim_d = bpy.data.lights.new("rim", "SUN"); rim_d.energy = 1.2; rim_d.color = sun_d.color
    rim = bpy.data.objects.new("rim", rim_d); sc.collection.objects.link(rim); rim.rotation_euler = (math.radians(-60), 0, math.radians(160 * side))
    w = bpy.data.worlds.new("amb"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (float(amb[2]) * .55, float(amb[1]) * .55, float(amb[0]) * .55, 1); bg.inputs[1].default_value = .9
    # shadow catcher floor: the cast's shadows land on the painting
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 2, 0)); fl = bpy.context.object; fl.is_shadow_catcher = True
    fc = bpy.data.collections.new("floor"); sc.collection.children.link(fc)
    for c_ in list(fl.users_collection): c_.objects.unlink(fl)
    fc.objects.link(fl)
    r = sc.render; r.engine = "CYCLES"; r.film_transparent = True
    r.resolution_x, r.resolution_y = RES; r.resolution_percentage = 100; r.fps = FPS3
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"
    if os.environ.get("RB3D_INK", "fs") == "fs":  # Freestyle ink lines (Cycles has no backface culling for hulls)
        r.use_freestyle = True; r.line_thickness_mode = "ABSOLUTE"; r.line_thickness = 1.0
        vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings
        ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("ink")
        ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = False; ls.select_crease = False
        if "floor" in bpy.data.collections:  # no ink on the shadow-catcher floor's edge
            ls.select_by_collection = True; ls.collection = bpy.data.collections["floor"]; ls.collection_negation = "EXCLUSIVE"
        if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("ink")
        ls.linestyle.thickness = 4.5 * RES[0] / 576; ls.linestyle.color = (0.01, 0.01, 0.012)


def run(show, S, outdir, f0=None, f1=None):
    import cine as C
    bpy = _bpy()
    os.makedirs(outdir, exist_ok=True)
    frames = plan(S, show)
    sets = [f["set"] for f in frames]; main = max(set(sets), key=sets.count)
    back, _ = show.get_set(main)
    side, key, amb, bright = C.plate_light(back)
    pinfo = dict(side=side, key=key, amb=amb, bright=bright)
    chars = build_scene(show, frames)
    lights_and_camera(pinfo)
    animate(frames, chars, pinfo)
    sc = bpy.context.scene
    n = len(frames); f0 = f0 or 1; f1 = min(n, f1 or n)
    t0 = time.time(); done = 0
    for fr in range(f0, f1 + 1):
        p = os.path.join(outdir, "f_%04d.png" % fr)
        if os.path.exists(p): continue
        sc.frame_set(fr); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); done += 1
    json.dump({"frames": [dict(t=f["t"], focus=f["focus"], cast={w: dict(x=c["x"]) for w, c in f["cast"].items()}, set=f["set"], night=f["night"]) for f in frames]},
              open(os.path.join(outdir, "plan.json"), "w"))
    return done, (time.time() - t0) / max(1, done)


# ---------------------------------------------------------------- compositing (called by show.py per output frame)
class Layer:
    def __init__(self, show, outdir):
        self.show = show; self.dir = outdir
        self.plan = json.load(open(os.path.join(outdir, "plan.json")))["frames"]
        self.cache = {}

    def frame3d(self, i):
        i = max(1, min(len(self.plan), i))
        if i not in self.cache:
            im = cv2.imread(os.path.join(self.dir, "f_%04d.png" % i), cv2.IMREAD_UNCHANGED)
            if im is None: return None
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
            if len(self.cache) > 8: self.cache.clear()
            self.cache[i] = im
        return self.cache[i]

    def __call__(self, t, sh):
        import cine as C
        i = int(t * FPS3) + 1
        f = self.plan[min(len(self.plan), i) - 1]
        back, _ = self.show.get_set(sh["set"])
        if sh.get("night"): back = self.show.night_plate(back, sh)
        # plate framing follows the 3D camera: zoom in on close-ups, slide with the subject (parallax)
        bh, bw = back.shape[:2]
        if f["focus"] and f["focus"] in f["cast"]:
            z = 1.32; fx = f["cast"][f["focus"]]["x"] / 1080
        else:
            xs = [c["x"] for c in f["cast"].values()] or [540]; z = 1.08; fx = (min(xs) + max(xs)) / 2 / 1080
        cw, ch = bw / z, bh / z
        x0 = min(max(0, fx * bw - cw / 2), bw - cw); y0 = (bh - ch) * .55
        bg = cv2.resize(back[int(y0):int(y0 + ch), int(x0):int(x0 + cw)], (W, H), interpolation=cv2.INTER_CUBIC)
        if f["focus"]: bg = cv2.GaussianBlur(bg, (0, 0), 2.2)  # depth of field on close-ups
        L = self.frame3d(i)
        if L is None: return bg
        a = (L[..., 3:4].astype(np.float32) / 255)
        rgb = L[..., :3].astype(np.float32)
        # Cycles shadow catcher: colour is premultiplied shadow; alpha carries both cast and shadow
        out = bg.astype(np.float32) * (1 - a) + rgb * a
        # one shared grain so cast and painting read as one picture
        g = np.random.default_rng(int(t * 24)).normal(0, 3.0, (H // 2, W // 2)).astype(np.float32)
        out = out + cv2.resize(g, (W, H))[..., None]
        return np.clip(out, 0, 255).astype(np.uint8)
