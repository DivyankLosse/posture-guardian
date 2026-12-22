"""Style C: the same pose and character as a sculpted 3D figure. blender -b -P sculpt.py -- out.png"""
import bpy, math, sys
from mathutils import Vector as V
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
P = lambda x, y, d=0: V((x / 60, d / 60, (187 - y) / 60))
def mat(name, hexc, rough=.75, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    c = [((int(hexc[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.12, .05, .03)
    return m
M = dict(top=mat("top", "#B5522F", .85), leg=mat("leg", "#4A2758", .7), skin=mat("skin", "#A96B48", .5, .15), hair=mat("hair", "#1E1114", .6), cuff=mat("cuff", "#F6E9D2", .85), grey=mat("grey", "#B9ABA0", .6), dark=mat("dark", "#24120F", .5), lip=mat("lip", "#8A3B2E", .45), floor=mat("floor", "#D9BE9C", .95), sun=mat("sun", "#EFD08E", .95))
balls = {}
def ball(part, p, r, s=(1, 1, 1)): balls.setdefault(part, []).append((p, r, s))
def chain(part, pts, prof, flat=1, n=46):
    seg = [(b - a).length for a, b in zip(pts, pts[1:])]; tot = sum(seg)
    for k in range(n + 1):
        t = k / n; s = t * tot; i = 0
        while i < len(seg) - 1 and s > seg[i]: s -= seg[i]; i += 1
        p = pts[i].lerp(pts[i + 1], s / seg[i])
        j = max(q for q in range(len(prof)) if prof[q][0] <= t); a = prof[j]; b = prof[min(j + 1, len(prof) - 1)]
        u = 0 if a is b else (t - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u)
        ball(part, p, (a[1] + (b[1] - a[1]) * u) / 60, (1, flat, 1))
LEG = [(0, 27), (.14, 29), (.3, 25), (.45, 18.5), (.52, 17), (.66, 18.5), (.82, 13), (.95, 9.5), (1, 9.5)]
ARM = [(0, 13), (.1, 14.5), (.3, 12.5), (.47, 10.5), (.6, 11), (.8, 8.5), (1, 7.5)]
chain("leg", [P(-19, 4), P(-126, 46, -6), P(-128, 158, -2)], LEG); chain("leg", [P(19, 4), P(102, 80), P(183, 158, 4)], LEG)
for x, y, r in ((0, -6, 31), (-17, 2, 29), (17, 2, 29), (0, -18, 31)): ball("leg", P(x, y), r / 60, (1, .82, 1))
TORSO = ((-14, 41, 29), (-26, 38, 27), (-40, 34, 25), (-56, 31.5, 23), (-72, 33, 24), (-88, 36, 26), (-102, 38.5, 27), (-116, 40, 26), (-128, 38, 22), (-138, 30, 18), (-146, 20, 15))
for (y0, a0, b0), (y1, a1, b1) in zip(TORSO, TORSO[1:]):
    for k in range(8):
        u = k / 8; rx = a0 + (a1 - a0) * u; ry = b0 + (b1 - b0) * u
        ball("top", P(0, y0 + (y1 - y0) * u), rx / 60, (1, ry / rx, .3))
for s in (-1, 1):
    chain("top", [P(s * 36, -133), P(s * 115, -137), P(s * 178, -138)], ARM)
    chain("skin", [P(s * 176, -138), P(s * 200, -139), P(s * 212, -139)], [(0, 6.5), (.35, 6.5), (.7, 9), (1, 8)], .62, 18)
    for k, (d, L) in enumerate(((-7, 18), (-2.4, 21), (2.4, 20), (7, 16))): chain("skin", [P(s * 208, -139, d), P(s * (214 + L * .5), -139.5, d * 1.05), P(s * (214 + L), -138.5, d * 1.05)], [(0, 3.1), (.6, 2.8), (1, 2.2)], 1, 10)
    chain("skin", [P(s * 192, -137, -6), P(s * 203, -134, -11), P(s * 212, -134, -13)], [(0, 4), (.5, 3.4), (1, 2.6)], 1, 10)
ball("cuff", P(174, -138), 9.4 / 60, (.62, 1, 1))
chain("skin", [P(0, -140), P(-1, -162), P(0, -184)], [(0, 17), (.4, 13.5), (1, 14)], 1, 14)
# head, turned towards the front hand
H = lambda x, y, d=0: P(x - 1, y + 9, d)
ball("skin", H(-3, -214), 24 / 60, (1.0, .86, 1.12)); ball("skin", H(-9, -199), 17 / 60, (1.0, .86, 1.0)); ball("skin", H(-17, -190), 8.5 / 60, (1, 1.15, .9))
chain("skin", [H(-25, -214), H(-30.5, -205)], [(0, 2.6), (1, 4)], 1, 8); ball("skin", H(-27.5, -203, -3), 3 / 60); ball("skin", H(-27.5, -203, 3), 3 / 60)
ball("skin", H(-24, -219), 6 / 60, (.6, 2.2, .6)); ball("skin", H(3, -208, -21), 7 / 60, (.8, .4, 1.15)); ball("skin", H(3, -208, 21), 7 / 60, (.8, .4, 1.15))
ball("lip", H(-26, -197.2), 3.3 / 60, (.8, 1.9, .55)); ball("lip", H(-25.6, -194.4), 3.5 / 60, (.8, 1.6, .62))
for d in (-9.5, 9.5):
    s = 1 if d > 0 else -1
    chain("dark", [H(-23.8, -212, d - s * 4), H(-23.4, -211, d), H(-20.6, -212, d + s * 5)], [(0, .9), (.5, 1.1), (1, .8)], 1, 14)
    chain("dark", [H(-26.2, -220, d - s * 5), H(-25.2, -222.5, d), H(-21, -221, d + s * 6.5)], [(0, 1), (.4, 1.5), (1, .8)], 1, 14)
import random; random.seed(7)
for k in range(340):
    z = random.uniform(-.75, 1); a = random.uniform(0, 2 * math.pi); q = math.sqrt(1 - z * z); dx, dy = q * math.cos(a), q * math.sin(a)
    if dx < -.35 and z < .62 or dx < .18 and z < -.05 or dx < .3 and z < -.5: continue
    ball("grey" if -.5 < dx < -.05 and dy < -.35 and z > .55 else "hair", H(3 + dx * 27, -218 - z * 29, dy * 25), random.uniform(5.4, 8.6) / 60)
for k in range(1): ball("hair", H(6, -218), 25 / 60, (.95, .9, 1))
# feet
chain("skin", [P(-124, 160, -2), P(-128, 172, -2)], [(0, 9), (1, 10)], 1, 8); ball("skin", P(-121, 177, -2), 9.5 / 60)
chain("skin", [P(-128, 172, -2), P(-150, 176, -2), P(-172, 181, -2)], [(0, 11), (.5, 8.5), (1, 5.5)], 1.15, 18)
for k, (d, L) in enumerate(((-9, 14), (-4, 12), (0, 10.5), (4, 9), (8, 7))): chain("skin", [P(-170, 182, d - 2), P(-174 - L, 183.4, d - 2)], [(0, 3.8 if k else 4.8), (1, 2.9 if k else 4)], 1, 8)
chain("skin", [P(183, 158, 4), P(186, 172, 4)], [(0, 9), (1, 10)], 1, 8); ball("skin", P(189, 177, 8), 9.5 / 60)
chain("skin", [P(186, 172, 2), P(178, 177, -20), P(171, 181, -40)], [(0, 11), (.5, 9), (1, 6)], 1, 18)
for k, (x, L) in enumerate(((-8, 14), (-3, 12), (1.5, 10.5), (6, 9), (10, 7))): chain("skin", [P(171 + x, 182, -40), P(169 + x, 183.4, -44 - L)], [(0, 4.6 if k == 0 else 3.6), (1, 2.9)], 1, 8)
VOX = dict(skin=.02, hair=.03, grey=.03, dark=.009, lip=.013, cuff=.02, top=.028, leg=.03)
for part, bs in balls.items():
    verts, faces = [], []; N, K = 18, 10
    for p, r, s in bs:
        o = len(verts)
        for i in range(K + 1):
            th = math.pi * i / K
            for j in range(N): ph = 2 * math.pi * j / N; verts.append((p.x + r * s[0] * math.sin(th) * math.cos(ph), p.y + r * s[1] * math.sin(th) * math.sin(ph), p.z + r * s[2] * math.cos(th)))
        faces += [(o + i * N + j, o + (i + 1) * N + j, o + (i + 1) * N + (j + 1) % N, o + i * N + (j + 1) % N) for i in range(K) for j in range(N)]
    me = bpy.data.meshes.new(part); me.from_pydata(verts, [], faces); ob = bpy.data.objects.new(part, me); bpy.context.collection.objects.link(ob); me.materials.append(M[part])
    r = ob.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = VOX[part]; r.use_smooth_shade = True
    sm = ob.modifiers.new("s", "SMOOTH"); sm.factor = .5; sm.iterations = {"top": 16, "leg": 18, "skin": 4, "hair": 3, "grey": 3}.get(part, 3)
def plane(size, loc, rot, m): bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot); bpy.context.object.data.materials.append(m)
plane(60, (0, 0, 0), (0, 0, 0), M["floor"]); plane(60, (0, 9, 0), (math.pi / 2, 0, 0), M["floor"])
bpy.ops.mesh.primitive_cylinder_add(radius=2.15, depth=.12, location=(1.2, 6, 4.9), rotation=(math.pi / 2, 0, 0), vertices=128); bpy.context.object.data.materials.append(M["sun"])
def area(loc, size, e, col):
    l = bpy.data.lights.new("a", "AREA"); l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (V((0, 0, 3)) - V(loc)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
area((-7, -8, 10), 5, 1900, (1, .88, .74)); area((9, -6, 5), 7, 260, (.82, .84, 1)); area((4, 5, 9), 3, 420, (1, .72, .5))
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (1, .9, .8, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .6
cam = bpy.data.cameras.new("c"); cam.lens = 85; co = bpy.data.objects.new("c", cam); co.location = (-.6, -20.6, 4.3); co.rotation_euler = (V((0, 0, 3.6)) - co.location).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(co)
s = bpy.context.scene; s.camera = co; s.render.engine = "CYCLES"; s.cycles.samples = 72; s.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(d, "use", True) for d in pr.devices]; s.cycles.device = "GPU"
except Exception as e: print("cpu", e)
s.view_settings.view_transform = "Standard"; s.render.resolution_x, s.render.resolution_y = 1040, 980; s.render.filepath = out; bpy.ops.render.render(write_still=True)
