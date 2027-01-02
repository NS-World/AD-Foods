# The 3D scenes of mithai-town, mithai-mahal and mithai-drop. Needs Blender 4.5 as a module: pip install bpy==4.5.18
# W=width H=height SPP=quality N=pictures python render.py <scene> all <folder>
# Scenes: town (N=2, day and night), palace (N=121) and each sweet by its id (N=24, one full turn).
import bpy, sys, math, random, time, os
import numpy as np
from mathutils import Vector, noise, Euler, Matrix
pi, sin, cos = math.pi, math.sin, math.cos
argv = sys.argv[1:]
SCENE, FR, OUT = argv[0], argv[1], argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, SPP = int(os.environ.get('W', 640)), int(os.environ.get('H', 360)), int(os.environ.get('SPP', 32))
N = int(os.environ.get('N', 40))
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
random.seed(5)
R = random.uniform
lerp = lambda a, b, t: a + (b - a) * t
cl = lambda x, a=0., b=1.: max(a, min(b, x))
sm = lambda t: cl(t) ** 2 * (3 - 2 * cl(t))

# ---------- materials ----------
def mat(name, color, rough=.5, metal=0, sss=0, sssr=(1, .5, .25), coat=0, var=None, scale=6, bump=0, bscale=20, flake=None, sheen=0, trans=0, rvar=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; p = n['Principled BSDF']
    i = p.inputs; i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    i['Subsurface Weight'].default_value = sss if sss >= .35 else 0; i['Subsurface Radius'].default_value = sssr; i['Subsurface Scale'].default_value = .12
    i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .25; i['Sheen Weight'].default_value = sheen; i['Transmission Weight'].default_value = trans
    tc = n.new('ShaderNodeTexCoord'); co = tc.outputs['Object']
    def tex(kind, sc, detail=2):
        t = n.new(kind); t.inputs['Scale'].default_value = sc
        if 'Detail' in t.inputs: t.inputs['Detail'].default_value = detail
        l.new(co, t.inputs['Vector']); return t
    if var:
        t = tex('ShaderNodeTexNoise', scale); r = n.new('ShaderNodeValToRGB'); l.new(t.outputs['Fac'], r.inputs['Fac'])
        r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68
        r.color_ramp.elements[0].color = (*color, 1); r.color_ramp.elements[1].color = (*var, 1); out = r.outputs['Color']
        if flake:
            v = tex('ShaderNodeTexVoronoi', scale * 4); q = n.new('ShaderNodeValToRGB'); l.new(v.outputs['Color'], q.inputs['Fac'])
            q.color_ramp.elements[0].position = .72; q.color_ramp.elements[1].position = .8
            mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(q.outputs['Color'], mx.inputs['Factor']); l.new(out, mx.inputs['A']); mx.inputs['B'].default_value = (*flake, 1); out = mx.outputs[2]
        l.new(out, i['Base Color'])
    if rvar:
        t = tex('ShaderNodeTexNoise', 3); mr = n.new('ShaderNodeMapRange'); l.new(t.outputs['Fac'], mr.inputs['Value']); mr.inputs['To Min'].default_value = rough - rvar; mr.inputs['To Max'].default_value = rough + rvar; l.new(mr.outputs[0], i['Roughness'])
    if bump:
        t1 = tex('ShaderNodeTexNoise', bscale, 2); v = tex('ShaderNodeTexVoronoi', bscale * .8); a = n.new('ShaderNodeMath'); a.operation = 'ADD'
        l.new(t1.outputs['Fac'], a.inputs[0]); l.new(v.outputs['Distance'], a.inputs[1])
        b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 1; b.inputs['Distance'].default_value = bump; l.new(a.outputs[0], b.inputs['Height']); l.new(b.outputs[0], i['Normal'])
    return m
M = dict(
    penda=mat('penda', (.25, .07, .009), .46, var=(.5, .17, .025), scale=5, flake=(.68, .3, .06), bump=.05, bscale=9, coat=.12),
    kesar=mat('kesar', (.86, .33, .006), .5, var=(.95, .47, .015), scale=5, flake=(1, .6, .08), bump=.03, bscale=9, coat=.08),
    kaju=mat('kaju', (.84, .58, .28), .5, sss=.4, sssr=(1, .7, .4), var=(.92, .69, .38), scale=7, bump=.012, bscale=14),
    white=mat('white', (.9, .78, .56), .42, sss=.5, sssr=(1, .8, .5), var=(.92, .84, .68), scale=4, bump=.02, bscale=8, coat=.15),
    pista=mat('pista', (.3, .46, .05), .5, sss=.25, sssr=(.4, .8, .1), var=(.48, .58, .1), scale=5, flake=(.3, .14, .09), bump=.02, bscale=9),
    pistal=mat('pistal', (.45, .62, .08), .55, sss=.3, sssr=(.5, .9, .1), var=(.62, .7, .18), scale=9),
    almond=mat('almond', (.19, .065, .02), .55, var=(.34, .14, .045), scale=7, bump=.03, bscale=10),
    almin=mat('almin', (.84, .68, .44), .45, sss=.4, sssr=(1, .8, .5), var=(.9, .77, .56), scale=6),
    cashew=mat('cashew', (.74, .5, .26), .38, sss=.45, sssr=(1, .7, .4), var=(.84, .64, .4), scale=3, bump=.01, bscale=6, coat=.1),
    saffron=mat('saffron', (.5, .03, .004), .4, sss=.2),
    brass=mat('brass', (.83, .49, .15), .24, 1, var=(.74, .4, .1), scale=2, rvar=.09, bump=.0035, bscale=4),
    floor=mat('floor', (.028, .0035, .0055), .26, var=(.05, .006, .009), scale=.5, rvar=.08, bump=.004, bscale=1.2),
    petal=mat('petal', (.75, .22, .006), .6, sss=.3, sssr=(1, .5, .05), var=(.9, .36, .012), scale=3, sheen=.4),
    rose=mat('rose', (.42, .008, .03), .5, sss=.3, sssr=(1, .1, .1), var=(.58, .02, .06), scale=3, sheen=.5),
    card=mat('card', (.20, .009, .018), .55, var=(.23, .011, .021), scale=30, bump=.002, bscale=60),
    gold=mat('gold', (.86, .55, .2), .27, 1, rvar=.05),
    foil=mat('foil', (.95, .62, .24), .5, .75),
    wick=mat('wick', (.7, .6, .45), .8),
    oil=mat('oil', (.6, .3, .04), .05, coat=1),
)
# silver leaf: thin crumpled metal with torn edges
def leaf():
    m = bpy.data.materials.new('varq'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; p = n['Principled BSDF']
    p.inputs['Base Color'].default_value = (.93, .93, .94, 1); p.inputs['Metallic'].default_value = 1; p.inputs['Roughness'].default_value = .24
    g = n.new('ShaderNodeNewGeometry'); oi = n.new('ShaderNodeObjectInfo'); tc = n.new('ShaderNodeTexCoord'); ad = n.new('ShaderNodeVectorMath'); sc = n.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 40; cb = n.new('ShaderNodeCombineXYZ')
    l.new(oi.outputs['Random'], cb.inputs[0]); l.new(cb.outputs[0], sc.inputs[0]); l.new(tc.outputs['Object'], ad.inputs[0]); l.new(sc.outputs[0], ad.inputs[1]); co = ad.outputs[0]
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 2.6; t.inputs['Detail'].default_value = 4; t.inputs['Distortion'].default_value = .6; l.new(co, t.inputs['Vector'])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[1].position = .385; l.new(t.outputs['Fac'], r.inputs['Fac']); l.new(r.outputs['Color'], p.inputs['Alpha'])
    w = n.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 7; w.inputs['Detail'].default_value = 3; w.inputs['Distortion'].default_value = 2.5; l.new(co, w.inputs['Vector'])
    b = n.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .05; b.inputs['Strength'].default_value = .8; l.new(w.outputs['Fac'], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
    return m
M['varq'] = leaf()
def emis(c, s):
    m = bpy.data.materials.new('e'); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new('ShaderNodeEmission'); o = n.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = s; m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m
M['flame'] = emis((1, .5, .13), 16)

# ---------- meshes ----------
def obj(me, m, loc=(0, 0, 0), rot=(0, 0, 0), s=1, parent=None):
    o = bpy.data.objects.new(me.name, me); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = (s, s, s) if not hasattr(s, '__len__') else s
    if m and not me.materials: me.materials.append(M[m])
    if parent: o.parent = parent
    return o
def smooth(me): me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return me
def ico(name, sub, f):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.object; me = o.data; me.name = name
    for v in me.vertices: v.co = f(v.co.copy())
    bpy.data.objects.remove(o); return smooth(me)
def puck(h, edge, rough, grain, dim, seed):
    off = Vector((seed * 7.3, seed * 3.1, 0))
    def f(v):
        r = math.hypot(v.x, v.y); k = r ** edge / r if r > 1e-5 else 1
        v = Vector((v.x * k, v.y * k, math.copysign(abs(v.z) ** .72, v.z) * h))
        a = noise.fractal(v * 2.2 + off, 1, 2, 3) * rough + noise.fractal(v * 11 + off, .8, 2, 4) * grain
        # short cracks around the pressed edge
        a -= max(0, noise.noise(v * 4 + off * 2) - .28) * .22 * sm((r - .5) * 3)
        v *= 1 + a
        if v.z > 0: v.z -= dim * math.exp(-(v.x ** 2 + v.y ** 2) * 8)
        return v
    return f
PENDA = [ico(f'penda{i}', 7, puck(.43, .62, .07, .035, .1, i)) for i in range(4)]
KESAR = [ico(f'kesar{i}', 6, puck(.5, .7, .04, .016, .09, i + 9)) for i in range(2)]
def nut(sx, sy, sz, taper, bend=0, rough=.05, seed=0):
    def f(v):
        t = (v.z + 1) / 2; w = 1 - taper * t; q = 1 + rough * noise.fractal(v * 2.5 + Vector((seed, 0, 0)), 1, 2, 3)
        v = Vector((v.x * sx * w * q, v.y * sy * w * q, v.z * sz))
        if bend: a = v.z * bend; r = 1 / bend + v.x; v.x = r * cos(a) - 1 / bend; v.z = r * sin(a)
        return v
    return f
ALMOND = ico('almond', 5, nut(.3, .17, .52, .45)); SLIVER = ico('sliver', 4, nut(.24, .03, .42, .4)); SLIVER.materials.append(M['almin'])
CASHEW = ico('cashew', 5, nut(.21, .2, .62, .1, 1.9, .12)); PISTA = ico('pista', 5, nut(.15, .14, .33, .25, 0, .16, 3))
CHIP = [ico(f'chip{i}', 2, lambda v, i=i: Vector((v.x * 1.1, v.y * .55, v.z * .4)) * (1 + .7 * noise.noise(v * 1.6 + Vector((i * 5, 0, 0))))) for i in range(4)]
CHIP[0].materials.append(M['pistal']); CHIP[1].materials.append(M['pista']); CHIP[2].materials.append(M['pistal']); CHIP[3].materials.append(M['almin'])
BALL = ico('ball', 6, lambda v: v * (1 + .05 * noise.fractal(v * 2, 1, 2, 4)))
def lathe(name, pts, n=160, sub=10):
    P = [Vector((a, 0, b)) for a, b in pts]; prof = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(sub):
            t = k / sub; prof.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    prof.append(P[-1]); m = len(prof)
    V = [(max(0, p.x) * cos(2 * pi * j / n), max(0, p.x) * sin(2 * pi * j / n), p.z) for j in range(n) for p in prof]
    F = [(j * m + i, ((j + 1) % n) * m + i, ((j + 1) % n) * m + i + 1, j * m + i + 1) for j in range(n) for i in range(m - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.validate(); return smooth(me)
def rhomb(a, b, h, bev):
    me = bpy.data.meshes.new('katri'); me.from_pydata([(x, y, z) for z in (-h / 2, h / 2) for x, y in ((a, 0), (0, b), (-a, 0), (0, -b))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = obj(me, None); md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 4; s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = 5
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    nn = [v.normal.copy() for v in e.vertices]
    for v, q in zip(e.vertices, nn): v.co += q * (.018 * noise.fractal(v.co * 3.5, 1, 2, 4) + .008 * noise.noise(v.co * 16))
    e.materials.clear(); e.materials.append(M['kaju']); return smooth(e)
KATRI = rhomb(.95, .62, .34, .03)
def sheet(a, b):
    n = 44; V = []; F = []
    for i in range(n + 1):
        for j in range(n + 1):
            u, v = i / n * 2 - 1, j / n * 2 - 1; x, y = (u + v) / 2 * a * .985, (u - v) / 2 * b * .985
            V.append((x, y, .012 + .012 * noise.noise(Vector((x * 5, y * 5, 0))) + .018 * max(0, noise.noise(Vector((x * 9, y * 9, 4))))))
    for i in range(n):
        for j in range(n): k = i * (n + 1) + j; F.append((k, k + n + 1, k + n + 2, k + 1))
    me = bpy.data.meshes.new('varq'); me.from_pydata(V, [], F); me.materials.append(M['varq']); return smooth(me)
VARQ = sheet(.95, .62)
def petalmesh(w, l, cup):
    V = []; F = []; n = 10
    for i in range(n + 1):
        t = i / n
        for j in range(n + 1): u = j / n * 2 - 1; r = sin(pi * min(.97, t * .85 + .1)) ** .6; V.append((u * w * r, t * l, cup * u * u * w + .25 * l * t * t + .03 * noise.noise(Vector((u * 3, t * 4, w * 9)))))
    for i in range(n):
        for j in range(n): k = i * (n + 1) + j; F.append((k, k + 1, k + n + 2, k + n + 1))
    me = bpy.data.meshes.new('petal'); me.from_pydata(V, [], F); return smooth(me)
MP = petalmesh(.1, .36, .7); MP.materials.append(M['petal']); RP = petalmesh(.28, .55, .6); RP.materials.append(M['rose'])

def empty(loc=(0, 0, 0), rot=(0, 0, 0), s=1, parent=None):
    o = bpy.data.objects.new('e', None); S.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = (s, s, s); o.parent = parent; return o
k_ = [0]
def penda(loc, s=1, rot=(0, 0, 0), parent=None, nuts=True):
    k_[0] += 1; o = obj(PENDA[k_[0] % 4], 'penda', loc, (rot[0], rot[1], rot[2] + k_[0] * 1.3), s, parent)
    if nuts:
        for i in range(13): a, r = R(0, 6.3), R(0, .36); obj(CHIP[i % 3], None, (cos(a) * r, sin(a) * r, .345 + R(0, .05)), (R(-.5, .5), R(-.5, .5), R(0, 6)), R(.05, .11), o)
    return o
def kesar(loc, s=1, rot=(0, 0, 0), parent=None):
    k_[0] += 1; o = obj(KESAR[k_[0] % 2], 'kesar', loc, rot, s, parent)
    for q in (-1, 1): obj(SLIVER, None, (q * .13, 0, .46), (pi / 2 - .08, 0, q * .5), .8, o)
    for i in range(3): strand((R(-.2, .2), R(-.25, .25), .47), R(0, 6), o)
    return o
def strand(loc, a, parent=None, s=1):
    c = bpy.data.curves.new('s', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .011; sp = c.splines.new('BEZIER'); sp.bezier_points.add(2)
    for i, p in enumerate(sp.bezier_points): p.co = (i * .17 - .17, R(-.05, .05), R(0, .04)); p.handle_left_type = p.handle_right_type = 'AUTO'
    c.materials.append(M['saffron']); o = bpy.data.objects.new('s', c); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, a); o.scale = (s, s, s); o.parent = parent; return o
def katri(loc, s=1, rot=(0, 0, 0), parent=None):
    o = obj(KATRI, None, loc, rot, s, parent); obj(VARQ, None, (0, 0, .172), (0, 0, 0), 1, o); return o
def truffle(loc, s=1, rot=(0, 0, 0), parent=None, n=420):
    o = obj(BALL, 'white', loc, rot, s, parent)
    for i in range(n):
        z = 1 - 2 * (i + .5) / n; a = i * 2.39996 + R(-.3, .3); r = math.sqrt(1 - z * z); d = Vector((cos(a) * r, sin(a) * r, z))
        q = d.to_track_quat('Z', 'Y').to_euler(); q.rotate_axis('Z', R(0, 6)); obj(CHIP[random.choice((0, 0, 1, 2, 3))], None, d * R(.99, 1.04), q, R(.045, .1), o)
    return o
def marigold(loc, s=1, rot=(0, 0, 0)):
    e = empty(loc, rot, s)
    for i in range(130):
        t = i / 130; a = i * 2.4; r = .5 * math.sqrt(t); q = Euler((1.25 * (1 - t) ** .7 - .15, 0, a - pi / 2)); obj(MP, None, (cos(a) * r, sin(a) * r, .34 * (1 - t) ** .8), q, R(.75, 1.15) * (.7 + .5 * t), e)
    return e
def thali(r=3.05, loc=(0, 0, 0)):
    o = obj(lathe('thali', [(0, .03), (1.2, .03), (2.25, .04), (2.6, .09), (2.78, .34), (2.9, .47), (3.03, .49), (3.05, .45), (2.95, .38), (2.82, .1), (2.6, 0), (2.2, -.02), (0, -.02)]), 'brass', loc, (0, 0, 0), r / 3.05)
    for q in (.5, .56, 1.5, 2.2, 2.28): bpy.ops.mesh.primitive_torus_add(major_radius=q, minor_radius=.014, major_segments=160, minor_segments=8, location=(0, 0, .036)); t = bpy.context.object; smooth(t.data); t.data.materials.append(M['brass']); t.parent = o
    me = ico('bead', 3, lambda v: v * .042); me.materials.append(M['brass'])
    for i in range(64): a = i / 64 * 2 * pi; obj(me, None, (cos(a) * 2.97, sin(a) * 2.97, .5), parent=o)
    return o
FL = []
def diya(loc, s=1):
    o = obj(lathe('diya', [(0, .1), (.3, .1), (.5, .24), (.62, .42), (.66, .42), (.6, .24), (.34, 0), (0, 0)], 64), 'brass', loc, (0, 0, 0), s)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=.53, fill_type='NGON', location=(0, 0, .33)); c = bpy.context.object; c.data.materials.append(M['oil']); c.parent = o
    obj(ico('fl', 4, lambda v: Vector((v.x * .085 * (1 - .45 * v.z), v.y * .085 * (1 - .45 * v.z), v.z * .24))), 'flame', (.35, 0, .72), parent=o)
    obj(ico('wk', 2, lambda v: Vector((v.x * .03, v.y * .03, v.z * .12))), 'wick', (.35, 0, .42), parent=o)
    L = bpy.data.lights.new('f', 'POINT'); L.color = (1, .55, .2); L.energy = 30 * s * s; L.shadow_soft_size = .15; lo = bpy.data.objects.new('f', L); S.collection.objects.link(lo); lo.location = Vector(loc) + Vector((.35, 0, .85)) * s; FL.append(L)
    return o
def scatter(mesh, m, n, r0, r1, s, z=.14, avoid=None):
    for i in range(n):
        a, r = R(0, 2 * pi), R(r0, r1); obj(mesh, m, (cos(a) * r, sin(a) * r, z * s), (pi / 2 + R(-.1, .1), R(0, 6), R(0, 6)), s * R(.85, 1.1))

# ---------- the counter: one tray per sweet, seen from thirteen places along the counter ----------
M['clay'] = mat('clay', (.2, .07, .035), .6, var=(.27, .1, .05), scale=3, bump=.015, bscale=12)
M['yellow'] = mat('yellow', (.83, .4, .02), .48, sss=.4, sssr=(1, .6, .2), var=(.92, .55, .05), scale=6, bump=.012, bscale=13)
M['lemon'] = mat('lemon', (.72, .6, .05), .5, sss=.35, sssr=(1, .8, .2), var=(.6, .58, .08), scale=7, bump=.02, bscale=11)
M['fig'] = mat('fig', (.1, .03, .012), .45, var=(.2, .07, .02), scale=8, flake=(.6, .38, .14), bump=.03, bscale=14)
M['ivory'] = mat('ivory', (.88, .74, .46), .48, sss=.45, sssr=(1, .8, .5), var=(.92, .82, .58), scale=6, bump=.015, bscale=12)
M['crumb'] = mat('crumb', (.42, .15, .03), .7, var=(.58, .25, .06), scale=7, bump=.05, bscale=16)
M['rosemilk'] = mat('rosemilk', (.9, .42, .46), .22, sss=.5, sssr=(1, .5, .5), var=(.93, .5, .52), scale=2, coat=.4)
M['almin'].name; SLIVER.materials.clear(); SLIVER.materials.append(mat('sliv', (.86, .55, .24), .5, var=(.92, .66, .36), scale=6)); CHIP[3].materials.clear(); CHIP[3].materials.append(SLIVER.materials[0])
M['kesar'] = mat('kesar', (.88, .25, .002), .5, var=(.95, .37, .006), scale=5, flake=(1, .5, .03), bump=.03, bscale=9, coat=.08)
M['steel'] = mat('steel', (.72, .74, .76), .27, 1, rvar=.08, bump=.003, bscale=3)
M['iron'] = mat('iron', (.06, .065, .07), .5, .6, bump=.01, bscale=18)
M['mint'] = mat('mint', (.24, .5, .42), .75, var=(.29, .55, .46), scale=.6, bump=.02, bscale=2.2)
M['paint'] = mat('paint', (.5, .012, .1), .4, var=(.56, .02, .125), scale=.7, rvar=.1, coat=.25)
M['stone'] = mat('stone', (.8, .8, .78), .25, var=(.74, .75, .74), scale=.5, coat=.3)
M['jar'] = mat('jar', (.93, 1, .97), .03, trans=1); M['jar'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.2
def bake(me, mods, m, amp=.014):
    o = obj(me, None)
    for k, kw in mods:
        d = o.modifiers.new(k, k); [setattr(d, a, v) for a, v in kw.items()]
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); nn = [v.normal.copy() for v in e.vertices]
    for v, q in zip(e.vertices, nn): v.co += q * (amp * noise.fractal(v.co * 3.5, 1, 2, 4) + amp * .5 * noise.noise(v.co * 16))
    e.materials.clear(); e.materials.append(M[m]); return smooth(e)
def block(a, b, h, m, bev=.04, amp=.014, z=0):
    me = bpy.data.meshes.new('blk'); me.from_pydata([(x * a / 2, y * b / 2, z + w * h / 2) for w in (-1, 1) for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return bake(me, [('BEVEL', dict(width=bev, segments=4)), ('SUBSURF', dict(subdivision_type='SIMPLE', levels=4))], m, amp)
def drum(r, h, m, amp=.012, bev=.07): return bake(lathe('drum', [(0, h), (r - bev * 2, h), (r - bev, h), (r, h - bev), (r, bev), (r - bev, 0), (0, 0)], 72, 5), [], m, amp)
def kids(o, mesh, m, loc, rot=(0, 0, 0), s=1): return obj(mesh, m, loc, rot, s, o)
def nutstop(o, z, r, n, s=(.06, .12), ch=(0, 1, 2, 3)):
    for i in range(n): a, q = R(0, 6.3), r * math.sqrt(R(0, 1)); kids(o, CHIP[random.choice(ch)], None, (cos(a) * q, sin(a) * q, z + R(0, .04)), (R(-.5, .5), R(-.5, .5), R(0, 6)), R(*s))
ring = lambda n, r, a0=0: [(cos(a0 + i / n * 2 * pi) * r, sin(a0 + i / n * 2 * pi) * r, a0 + i / n * 2 * pi) for i in range(n)]
SQ = lambda a, h: [(-a, h), (a, h)]
def flat(a, b):
    me = sheet(a * .7071 * 2 / 1.0, b * .7071 * 2 / 1.0); return me
# ---------- one of each sweet, as a single mesh that can be used again and again ----------
M['dark'] = mat('dark', (.06, .02, .01), .5, bump=.02, bscale=12); M['window'] = mat('window', (.1, .04, .015), .3)
def fuse(build, name):
    old = set(bpy.data.objects); build(); new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V, F, MI, mats, n = [], [], [], [], 0
    for o in new:
        if o.type not in ('MESH', 'CURVE'): continue
        e = o.evaluated_get(dg); me = e.to_mesh(); W_ = o.matrix_world; co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ np.array(W_.to_3x3()).T + np.array(W_.translation); V.append(co)
        sl = [mats.index(x) if x in mats else (mats.append(x) or len(mats) - 1) for x in [q.original for q in me.materials]] or [0]
        for p in me.polygons: F.append([i + n for i in p.vertices]); MI.append(sl[p.material_index])
        n += len(co); e.to_mesh_clear()
    for o in new: bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(V).tolist(), [], F); [me.materials.append(x) for x in mats]; me.polygons.foreach_set('material_index', MI); return smooth(me)
def b_thabdi(): penda((0, 0, 0))
def b_kesar(): kesar((0, 0, 0))
def b_anjeer():
    for z, m, a, h in ((-.18, 'lemon', 1.5, .3), (.08, 'fig', 1.46, .24), (.34, 'lemon', 1.5, .3)): o = obj(block(a, a, h, m, .04), None, (0, 0, z))
    obj(sheet(1.05, 1.05), None, (0, 0, .5), (0, 0, pi / 4)); nutstop(empty((0, 0, 0)), .55, .25, 9, (.07, .13))
def b_roll(): o = obj(drum(.95, .46, 'ivory'), None, (0, 0, -.23)); kids(o, drum(.48, .47, 'pistal', .03, .03), None, (0, 0, .006)); nutstop(o, .475, .44, 30, (.05, .1))
def b_nutty():
    o = obj(bake(lathe('ring', [(.66, .6), (.88, .62), (.98, .5), (.98, .1), (.88, 0), (.66, .02), (.62, .3), (.66, .6)], 90, 6), [], 'yellow', .018), None, (0, 0, -.3))
    kids(o, drum(.69, .56, 'ivory', .03, .04), None, (0, 0, .01)); nutstop(o, .57, .56, 34, (.07, .14), (0, 3, 3, 1)); [kids(o, ALMOND, 'almond', (cos(a) * .3, sin(a) * .3, .57), (pi / 2, 0, a), .4) for a in (.5, 2.6, 4.7)]
def b_truffle(): truffle((0, 0, 0), .95, n=420)
def b_katri(): katri((0, 0, 0))
Y = KATRI.copy(); Y.materials.clear(); Y.materials.append(M['yellow'])
def b_ykatri(): o = obj(Y, None); kids(o, VARQ, None, (0, 0, .172)); [strand((q * .2, q * .1, .2), q * 2, o, 1.4) for q in (-1, .3, 1)]
def b_honey():
    o = obj(drum(.78, 1.25, 'kaju'), None, (0, 0, -.62)); v = lathe('v', [(.786, .22), (.79, .62), (.786, 1.0)], 90, 8); v.materials.append(M['varq']); kids(o, v, None, (0, 0, 0)); nutstop(o, 1.25, .54, 62, (.07, .15), (0, 1, 2, 3, 3))
def b_jalebi():
    for m, rad, dz in (('yellow', .15, 0), ('varq', .1, .068)):
        c = bpy.data.curves.new('j', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = rad; c.bevel_resolution = 6; sp = c.splines.new('NURBS'); K = 50; sp.points.add(K - 1); sp.use_endpoint_u = True
        for i in range(K): u = i / (K - 1); a = u * 2.7 * 2 * pi; r = .05 + .9 * u; sp.points[i].co = (cos(a) * r, sin(a) * r, dz + .2 * (1 - u), 1)
        o = bpy.data.objects.new('j', c); S.collection.objects.link(o); c.materials.append(M[m])
    nutstop(empty(), .22, .7, 20, (.06, .11))
def b_biscoff():
    o = obj(block(1.5, 1.5, .8, 'ivory', .05, .03), None); kids(o, block(1.48, 1.48, .09, 'crumb', .03, .03, z=.43), None, (0, 0, 0)); CR = ico('cr', 1, lambda v: v * (1 + .5 * noise.noise(v * 2))); CR.materials.append(M['crumb'])
    for i in range(120): kids(o, CR, None, (R(-.7, .7), R(-.7, .7), .48 + R(0, .06)), (R(0, 6), R(0, 6), 0), R(.03, .085))
    for i in range(16): s = (-1, 1)[i // 2 % 2]; kids(o, CHIP[3 if i % 3 else 1], None, *(((s * .75, R(-.6, .6), R(-.3, .3)), (0, pi / 2, R(0, 6))) if i % 2 else ((R(-.6, .6), s * .75, R(-.3, .3)), (pi / 2, 0, R(0, 6)))), R(.08, .15))
def b_gulkand():
    obj(lathe('bowl', [(0, -.5), (.5, -.5), (.85, -.2), (.95, .2), (1.0, .22), (1.03, .18), (.94, -.22), (.58, -.58), (.5, -.6), (0, -.6)], 100), 'clay'); obj(ico('top', 5, lambda v: Vector((v.x * .93, v.y * .93, v.z * .03 + .015 * noise.noise(Vector((v.x * 3, v.y * 3, 2)))))), 'rosemilk', (0, 0, .1)); ch = ico('ch', 4, puck(.5, .8, .09, .02, 0, 31))
    for x, y, a in ring(5, .5, .4) + [(0, 0, 0)]: obj(ch, 'rosemilk', (x, y, .1), (0, 0, a), (.22, .15, .15))
    for i in range(8): a, r = R(0, 6.3), R(.1, .75); obj(RP, None, (cos(a) * r, sin(a) * r, .19), (R(.1, .5), 0, R(0, 6)), R(.2, .3))
    for i in range(22): a, r = R(0, 6.3), R(.1, .85); obj(CHIP[i % 3], None, (cos(a) * r, sin(a) * r, .17), (0, 0, R(0, 6)), R(.035, .06))
IDS = {'thabdi-penda': b_thabdi, 'kesar-penda': b_kesar, 'anjeer-katri': b_anjeer, 'dry-fruit-roll': b_roll, 'nutty-roll': b_nutty, 'pista-truffle': b_truffle, 'kaju-katri': b_katri, 'kesar-kaju-katri': b_ykatri, 'kaju-honey': b_honey, 'kaju-kesar-jalebi': b_jalebi, 'biscoff-exotica': b_biscoff, 'gulkand-plaza': b_gulkand}
ONE = {}
def one(k, loc, s=1, rot=(0, 0, 0)):
    if k not in ONE: ONE[k] = fuse(IDS[k], k)
    return obj(ONE[k], None, loc, rot, s)
def area(loc, tgt, size, en, c=(1, 1, 1), sy=None):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = en; L.color = c; L.size = size
    if sy: L.shape = 'RECTANGLE'; L.size_y = sy
    o = bpy.data.objects.new('a', L); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return L
def sunlight(frm, en, c, ang=.02):
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = en; L.color = c; L.angle = ang; o = bpy.data.objects.new('sun', L); S.collection.objects.link(o); o.rotation_euler = (-Vector(frm)).to_track_quat('-Z', 'Y').to_euler(); return L
def bulb(loc, en, c=(1, .5, .18), r=.15):
    L = bpy.data.lights.new('b', 'POINT'); L.energy = en; L.color = c; L.shadow_soft_size = r; o = bpy.data.objects.new('b', L); S.collection.objects.link(o); o.location = loc; return L
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; BG = wd.node_tree.nodes['Background']
def sky(c, e): BG.inputs[0].default_value = (*c, 1); BG.inputs[1].default_value = e
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 900
def look(pos, tgt, lens, f=None, focus=None):
    co.location = pos; co.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.use_dof = bool(f)
    if f: cam.dof.aperture_fstop = f; cam.dof.focus_distance = (Vector(focus or tgt) - Vector(pos)).length
ALPHA = SCENE in IDS

def s_drop():   # a sweet turning on itself: 24 steps, one full turn about an axis close to the line of sight
    o = one(SCENE, (0, 0, 0)); tilt = {'kaju-katri': (.75, .1), 'kesar-kaju-katri': (.75, .1), 'gulkand-plaza': (.95, 0), 'kaju-kesar-jalebi': (1.05, 0), 'nutty-roll': (1.0, .15), 'dry-fruit-roll': (1.0, .15), 'kaju-honey': (.7, .2)}.get(SCENE, (.8, .1))
    base = Euler((tilt[0], tilt[1], .4)).to_matrix(); ax = Vector((.22, -1, .12)).normalized(); sky((1, .96, .92), .75); area((-5, -6, 7), (0, 0, 0), 3.5, 900, (1, .95, .87)); area((6, -2, -2), (0, 0, 0), 4, 200, (1, .9, .9)); area((2, 5, 5), (0, 0, 0), 3, 500)
    r = max(v.co.length for v in o.data.vertices); print('RADIUS', SCENE, round(r, 3), flush=True)
    def f(i): o.rotation_euler = (Matrix.Rotation(-i / 24 * 2 * pi, 3, ax) @ base).to_euler(); look((0, -11, 0), (0, 0, 0), 36 / (2 * r * 1.06) * 11 * .985)
    return f

def s_town():   # a landscape made of sweets. frame 0 by day, 1 by night
    SPOT = {}
    def spot(k, x, y, z): SPOT[k] = (x, y, z)
    hill = lambda x, y: 2.6 * math.exp(-((x + 13) ** 2 / 90 + (y - 15) ** 2 / 60)) + 2.0 * math.exp(-((x - 15) ** 2 / 70 + (y - 13) ** 2 / 60)) + .35 * noise.noise(Vector((x * .16, y * .16, 3)))
    rx = lambda y: 1.2 + 3.4 * sin(y * .22 + .4) - .06 * y      # the milk river
    wide = lambda y: 1.35 + .35 * sin(y * .5) + max(0, -y - 7) * .28
    V, F, n = [], [], 420
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = (i / n - .5) * 110, (j / n - .3) * 110; d = abs(x - rx(y)) - wide(y); z = hill(x, y); z = z * sm(cl(d / 3)) - .55 * (1 - sm(cl((d + .5) / 1.3))) + .05 * noise.noise(Vector((x * 1.7, y * 1.7, 0))) + .07 * abs(noise.noise(Vector((x * 4, y * 4, 1)))); V.append((x, y, z))
    for i in range(n):
        for j in range(n): k = i * (n + 1) + j; F.append((k, k + n + 1, k + n + 2, k + 1))
    me = bpy.data.meshes.new('ground'); me.from_pydata(V, [], F); M['meadow'] = mat('meadow', (.19, .3, .03), .8, var=(.29, .39, .045), scale=.5, flake=(.45, .52, .12), bump=.12, bscale=5); obj(smooth(me), 'meadow'); gz = lambda x, y: hill(x, y) * sm(cl((abs(x - rx(y)) - wide(y)) / 3))
    M['milk'] = mat('milk', (.93, .89, .8), .12, sss=.5, coat=.5, bump=.02, bscale=.7); bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -.25)); mk = bpy.context.object; mk.data.transform(Matrix.Diagonal((34, 62, 1, 1))); mk.data.materials.append(M['milk'])
    M['path'] = mat('path', (.6, .3, .1), .9, var=(.72, .42, .17), scale=3, bump=.06, bscale=14)
    def road(pts, w=.55):
        rs = random.Random(3); CR = ico('cr', 1, lambda v: v * (1 + .5 * noise.noise(v * 2)))
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            for i in range(int(L * 34)): u = rs.random(); q = rs.uniform(-w, w); x = lerp(x0, x1, u) + q * (y1 - y0) / L; y = lerp(y0, y1, u) - q * (x1 - x0) / L; obj(CR, 'path', (x, y, gz(x, y) + .05), (rs.random() * 6, 0, 0), rs.uniform(.05, .13))
    house_w = block(1.9, 2.3, 1.5, 'ivory', .06, .03); house_y = block(1.9, 2.3, 1.5, 'kaju', .06, .03); door = block(.5, .12, .85, 'dark', .04, .01); win = block(.34, .1, .36, 'window', .03, .005); GLOW = []
    def house(x, y, a, s=1, roof='kaju-katri', w=house_w):
        z = gz(x, y); e = obj(w, None, (x, y, z + .7 * s), (0, 0, a), s); obj(door, None, (.0, -1.17, -.32), parent=e); kids(e, win, None, (-.58, -1.16, .1)); kids(e, win, None, (.58, -1.16, .1)); kids(e, win, None, (.96, .2, .1), (0, 0, pi / 2)); kids(e, win, None, (-.96, .2, .1), (0, 0, pi / 2))
        for q in (-1, 1):
            for yy in (-.62, .62): r = one(roof, (q * .56, yy, 1.05), 1, (0, q * .72, pi / 2 * 0)); r.scale = (.98, 1.25, .8); r.parent = e
        p = e.matrix_basis @ Vector((0, -1.9, .1)); GLOW.append((p, s)); return e
    tr = mat('trunk', (.16, .06, .025), .8, bump=.04, bscale=9); M['trunk'] = tr; trunk = ico('tk', 4, lambda v: Vector((v.x * .13 * (1.3 - .4 * v.z), v.y * .13 * (1.3 - .4 * v.z), v.z * .8)))
    TREE = fuse(lambda: truffle((0, 0, 0), 1, n=520), 'tree'); TREE.materials[0] = mat('leafy', (.2, .33, .03), .6, var=(.38, .5, .07), scale=4, bump=.05, bscale=8)
    def tree(x, y, s=1): z = gz(x, y); obj(trunk, 'trunk', (x, y, z + .6 * s), (R(-.08, .08), R(-.08, .08), 0), s); obj(TREE, None, (x, y, z + 1.95 * s), (R(0, 6), R(0, 6), 0), s); R(0, 1) < .5 and obj(TREE, None, (x + .7 * s, y - .2, z + 1.35 * s), (R(0, 6), 0, 0), s * .6)
    def flower(x, y, s=1, h=1.6): z = gz(x, y); obj(trunk, 'cardamomg', (x, y, z + h * .45), (0, 0, 0), (.45, .45, h * .65)); one('kaju-kesar-jalebi', (x, y, z + h), s, (1.15, 0, R(-.4, .4)))
    M['cardamomg'] = mat('cg', (.13, .25, .03), .6)
    def lamp(x, y): z = gz(x, y); obj(lathe('post', [(0, 1.5), (.3, 1.5), (.12, 1.35), (.06, 1.2), (.06, .2), (.2, .05), (0, 0)], 32, 5), 'brass', (x, y, z)); DI.append((x, y, z + 1.5))
    DI = []
    # far back: the silver mountains of kaju katri
    for i, (x, y, s, a) in enumerate([(-15, 26, 6.5, .2), (-8, 29, 8.5, -.1), (0, 31, 7, .1), (7.5, 29, 9, .05), (15, 27, 6.8, -.25), (-22, 27, 7, .1), (22, 28, 8, 0), (-4, 25.5, 4.4, .15), (11.5, 25, 4.6, -.1), (3.5, 26, 3.8, 0)]): one('kaju-katri', (x, y, s * .28), s, (pi / 2 - .22, pi / 2, 0)).rotation_euler = (Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(pi / 2 - .2, 3, 'X') @ Matrix.Rotation(pi / 2, 3, 'Z')).to_euler()
    spot('kaju-katri', 7.5, 28, 7.6)
    # temple: honey pillars and a thabdi dome
    tx, ty = -11.5, 12; tz = gz(tx, ty); M['marb'] = mat('marb', (.85, .8, .72), .35, var=(.8, .74, .66), scale=1); obj(block(6.4, 5.4, .5, 'marb', .08, .01), None, (tx, ty, tz + .1)); obj(block(5.6, 4.6, .4, 'marb', .08, .01), None, (tx, ty, tz + .5))
    for x in (-2, 0, 2):
        for y in (-1.6, 1.6): [one('kaju-honey', (tx + x, ty + y, tz + 1.3 + k * 1.22), .97) for k in (0, 1)]
    obj(block(5.8, 4.8, .45, 'kaju', .08, .02), None, (tx, ty, tz + 3.6)); one('thabdi-penda', (tx, ty, tz + 4.7), 2.5).scale = (2.5, 2.5, 3.4); one('thabdi-penda', (tx, ty, tz + 6.5), .95)
    for x in (-2.2, 2.2): one('kesar-penda', (tx + x, ty - 1.5, tz + 4.2), .7)
    obj(lathe('kalash', [(0, 1.6), (.05, 1.2), (.16, 1.0), (.3, .8), (.34, .55), (.2, .3), (.3, .1), (0, 0)], 48), 'brass', (tx, ty, tz + 6.8)); spot('thabdi-penda', tx, ty - 1, tz + 5.2); spot('kaju-honey', tx - 2, ty - 2, tz + 2.2); [DI.append((tx + q * .9, ty - 2.55, tz + .72)) for q in range(-2, 3)]
    # village
    for x, y, a, s, r, w in [(-9.5, 1.6, .35, 1.15, 'kesar-kaju-katri', house_w), (-13.5, 3.6, .1, 1.1, 'kaju-katri', house_y), (-6.6, 5.2, -.2, 1.0, 'kesar-kaju-katri', house_y), (-15.5, -1.6, .5, 1.1, 'kesar-kaju-katri', house_w), (7.6, 6.4, -.3, 1.15, 'kesar-kaju-katri', house_w), (11.6, 4.6, -.1, 1.1, 'kaju-katri', house_y), (16, 7, -.4, 1.1, 'kesar-kaju-katri', house_y), (14.6, 15.5, -.2, 1.0, 'kaju-katri', house_w)]: house(x, y, a, s, r, w)
    spot('kesar-kaju-katri', -9.5, 1.2, 3.1)
    # anjeer steps, biscoff stacks, roll bridge, nutty wheel, gulkand pond, jalebi garden, kesar stacks
    for i in range(5):
        for j in range(4 - i // 2): z = gz(13 + j * 1.5, 11 + i * 1.5); one('anjeer-katri', (12.2 + j * 1.52, 10.6 + i * 1.52, z + .15 + i * .42), 1)
    spot('anjeer-katri', 14, 11.5, 2.6)
    bx, by = 9.4, -1.6
    for x, y, z in [(0, 0, 0), (1.6, .1, 0), (3.2, 0, 0), (.8, 0, 1), (2.4, .1, 1), (1.6, 0, 2), (.2, 1.6, 0), (1.8, 1.7, 0), (1.0, 1.6, 1)]: one('biscoff-exotica', (bx + x, by + y, gz(bx, by) + .42 + z * .88), 1, (0, 0, R(-.12, .12)))
    spot('biscoff-exotica', bx + 1.6, by, 3.0)
    yb = 1.2
    for i in range(13): u = i / 12 - .5; x = rx(yb) + u * 6.4; one('dry-fruit-roll', (x, yb, .15 + 1.0 * (1 - (2 * u) ** 2)), 1, (pi / 2, 0, 0)).scale = (.42, .42, 3.6)
    spot('dry-fruit-roll', rx(yb), yb, 1.7)
    wx, wy = 6.2, 11.2; wz = gz(wx, wy); WH = []
    for q in (-1, 1): obj(trunk, 'trunk', (wx + q * .9, wy, wz + 1.7), (0, -q * .42, 0), (1.1, 1.1, 2.5))
    one('nutty-roll', (wx, wy - .5, wz + 3.6), 2.1, (pi / 2, 0, .1)); spot('nutty-roll', wx, wy, wz + 4.4)
    g = one('gulkand-plaza', (13.8, -7.2, .55), 2.9); spot('gulkand-plaza', 13.8, -7.2, 1.7)
    for x, y, s, h in [(-12.6, -7.6, .85, 1.9), (-10.8, -6.6, 1.0, 2.5), (-9.2, -8.3, .75, 1.6), (-14.4, -6.2, .8, 2.1), (-11.3, -9.3, .6, 1.2), (-8.0, -6.7, .6, 1.5)]: flower(x, y, s, h)
    spot('kaju-kesar-jalebi', -10.8, -6.8, 3.0)
    for x, y, z, s in [(-3.6, -3.2, .5, 1.05), (-5.8, -3.6, .5, 1.0), (-4.7, -4.9, .5, 1.05), (-4.7, -3.8, 1.35, 1.0)]: one('kesar-penda', (x, y, gz(x, y) + z), s)
    spot('kesar-penda', -4.7, -3.9, 2.1)
    for x, y, s in [(-16.5, 7, 1.3), (-18.5, 3, 1.5), (-7.2, 9, 1.1), (-5.2, 14.5, 1.3), (-17.5, 15, 1.5), (-12, -2.9, 1), (-6.6, -.9, .9), (4.8, 8.2, 1.0), (9.6, 8.6, 1.2), (19, 3, 1.5), (18, 11.5, 1.3), (6.8, 3.2, 1.0), (15.4, 1.6, 1.3), (17.8, -3, 1.4), (19.5, -8, 1.3), (-17.5, -6, 1.3), (-6.4, -9.5, .9), (2.9, 17.5, 1.2), (9, 19, 1.4), (-9, 19.5, 1.4), (-1, 20, 1.2), (20, 19, 1.5), (-21, 11, 1.5), (-20, -2, 1.2), (21.5, 8, 1.4)]: tree(x, y, s)
    [one('pista-truffle', (x, y, gz(x, y) + z), s) for x, y, z, s in ((4.6, -8.2, .9, .95), (6.5, -8.8, .9, 1.0), (5.5, -7.2, .9, .95), (5.5, -8.1, 2.35, .95))]; spot('pista-truffle', 5.5, -8.1, 3.3)
    for i in range(170):
        x, y = R(-24, 24), R(-12, 22)
        if abs(x - rx(y)) < wide(y) + .5: continue
        q = i % 5; z = gz(x, y)
        if q == 0: marigold((x, y, z), R(.35, .55)) if i < 60 else None
        elif q < 3: obj(PISTA, 'pista', (x, y, z + .1), (pi / 2, R(0, 6), R(0, 6)), R(.5, .9))
        else: obj(ALMOND, 'almond', (x, y, z + .1), (pi / 2, R(0, 6), R(0, 6)), R(.4, .7))
    road([(rx(yb) - 3, yb), (-6.4, 2.6), (-9.6, 6.6), (-11.3, 9)]); road([(-6.4, 2.6), (-9, -.6), (-13.5, 1.2)]); road([(rx(yb) + 3, yb), (8.2, 3.2), (12.4, 2.4)]); road([(8.2, 3.2), (9.4, 7), (12, 9.6)]); road([(-9, -.6), (-9.6, -5.4)]); road([(12.4, 2.4), (13.6, -3.8)])
    lota = lathe('lota', [(0, .05), (.8, .08), (1.35, .8), (1.3, 1.5), (.75, 2.05), (.62, 2.3), (.95, 2.6), (1.0, 2.58), (.72, 2.28), (.85, 2.0), (1.4, 1.4), (1.42, .7), (.85, 0), (0, 0)], 120); lx = rx(21); obj(lota, 'brass', (lx - 3.4, 22.5, 2.6), (.35, 1.1, 0), 1.7)
    st = ico('stream', 5, lambda v: Vector((v.x * .5 + .5 * v.z * -abs(v.z) * .6, v.y * .5, v.z * 1.9))); obj(st, 'milk', (lx + .5, 21.6, 1.7), (0, 0, 0), 1)
    for i, (y, a) in enumerate([(-4.5, .4), (8, 1.9), (-8.5, 2.6)]): obj(CASHEW, 'cashew', (rx(y) + .2, y, -.12), (pi / 2, 0, a), 1.15)
    for x, y in [(rx(yb) - 3.3, yb - 1.5), (rx(yb) + 3.3, yb - 1.5), (-7.4, 1.6), (-10.6, 5), (9.4, 4.2), (12.8, .6), (-9.4, -3), (4.6, -4.8), (-2, -7), (11, -5), (10.6, 9.6), (-15, 1)]: lamp(x, y)
    for p in DI: diya((p[0], p[1], p[2] - .03), .5)
    fl = [o for o in S.objects if o.type == 'MESH' and o.data.name.startswith('fl')]; fw = [bulb(p + Vector((0, 0, .6)), 1, (1, .55, .2), .3) for p, s in GLOW]; sun = sunlight((-9, -3, 8), 4.5, (1, .84, .62), .03); moon = sunlight((6, 9, 9), .001, (.5, .65, 1), .05)
    def pose(i):
        night = i >= 1; sky((.02, .045, .12), .55) if night else sky((.6, .78, 1), .42); sun.energy = .0001 if night else 6.5; moon.energy = 1.5 if night else .0001
        for o in fl: o.hide_render = not night; o.scale = (1.6,) * 3
        for L in FL: L.energy = 42 if night else .001
        for L in fw: L.energy = 60 if night else .001
        e = M['window'].node_tree.nodes['Principled BSDF'].inputs; e['Emission Color'].default_value = (1, .5, .14, 1); e['Emission Strength'].default_value = 9 if night else 0
        look((1, -45, 31), (1, 5.6, 1.0), 45, .14, (1, 2, 0))
        import json; from bpy_extras.object_utils import world_to_camera_view as wc; bpy.context.view_layer.update(); json.dump({k: [round(c, 4) for c in (lambda q: (q.x, 1 - q.y))(wc(S, co, Vector(v)))] for k, v in SPOT.items()}, open(OUT + '/town.json', 'w'))
    return pose

ROOMS = [('thabdi-penda', (.62, .07, .2)), ('kaju-katri', (.03, .2, .38)), ('kesar-penda', (.82, .36, .03)), ('pista-truffle', (.1, .36, .2)), ('kaju-kesar-jalebi', (.5, .04, .05)), ('gulkand-plaza', (.78, .36, .42))]; LEN = 13
def s_palace():   # six painted rooms in a row, joined by carved arches
    M['stone'] = mat('stone', (.84, .79, .7), .3, var=(.78, .72, .62), scale=.5, coat=.2); M['lace'] = mat('lace', (.86, .8, .7), .55, bump=.01, bscale=6)
    fm = mat('check', (.8, .76, .68), .12, coat=.3); n, l = fm.node_tree.nodes, fm.node_tree.links; tc = n.new('ShaderNodeTexCoord'); ck = n.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = .5; ck.inputs['Color1'].default_value = (.82, .77, .68, 1); ck.inputs['Color2'].default_value = (.05, .06, .065, 1); l.new(tc.outputs['Object'], ck.inputs['Vector']); l.new(ck.outputs['Color'], n['Principled BSDF'].inputs['Base Color']); M['check'] = fm
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); fl = bpy.context.object; fl.data.transform(Matrix.Diagonal((16, 130, 1, 1))); fl.location = (0, 36, 0); fl.data.materials.append(fm)
    def bx(a, b, h, loc, m): bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.data.transform(Matrix.Diagonal((a, b, h, 1))); o.data.materials.append(M[m]); return o
    def foil(w, h, z0, lobes=9):   # a cusped arch outline
        P = [(-w, z0)]; pts = []
        for k in range(lobes):
            a0, a1 = pi - k * pi / lobes, pi - (k + 1) * pi / lobes; p0, p1 = Vector((cos(a0) * w, h + sin(a0) * w * 1.12)), Vector((cos(a1) * w, h + sin(a1) * w * 1.12)); mid = (p0 + p1) / 2; nn = Vector((mid.x, mid.y - h)).normalized(); r = (p1 - p0).length / 2
            for j in range(12): t = j / 12; b = pi * t; pts.append(mid + (p0 - p1).normalized() * r * cos(b) + nn * r * .72 * sin(b))
        return [(-w, z0)] + [(p.x, p.y) for p in pts] + [(w, h), (w, z0)]
    def cut(y, outer, holes, th, m, bev=.05, rot=0, x=0):
        c = bpy.data.curves.new('wall', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = th / 2; c.bevel_depth = bev; c.bevel_resolution = 2
        for P in [outer] + holes: s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True; [setattr(s.points[i], 'co', (p[0], p[1], 0, 1)) for i, p in enumerate(P)]
        c.materials.append(M[m]); o = bpy.data.objects.new('wall', c); S.collection.objects.link(o); o.location = (x, y, 0); o.rotation_euler = (pi / 2, 0, rot); return o
    MG = fuse(lambda: marigold((0, 0, 0), 1), 'mg'); ARCH = foil(3.3, 4.3, .02)
    ped = lathe('ped', [(0, 1.5), (1.35, 1.5), (1.5, 1.42), (1.45, 1.3), (1.1, 1.2), (.95, 1.0), (.85, .6), (1.0, .35), (1.45, .25), (1.55, .12), (1.55, 0), (0, 0)], 120)
    for k in range(len(ROOMS) + 1):
        y0 = k * LEN - LEN / 2
        col = ROOMS[min(k, len(ROOMS) - 1)][1]; M[f'p{k}'] = mat(f'p{k}', col, .7, var=tuple(min(1, c * 1.18) for c in col), scale=.5, bump=.015, bscale=3)
        cut(y0, [(-8, 0), (8, 0), (8, 11), (-8, 11)], [[(x, z + .01) for x, z in ARCH]], .5, f'p{k}', .0)
        big = foil(3.75, 4.3, .02); small = [(x * .985, z) for x, z in ARCH]; cut(y0 - .3, big, [small], .22, 'lace', .05)
        for x in (-3.55, 3.55): obj(lathe('col', [(0, 4.5), (.55, 4.5), (.5, 4.3), (.3, 4.15), (.3, 3.9), (.24, 3.7), (.27, 1.2), (.35, .9), (.3, .7), (.5, .5), (.55, .1), (.55, 0), (0, 0)], 40), 'lace', (x, y0 - .55, 0))
        for i in range(25): u = i / 24 * 2 - 1; obj(MG, None, (u * 3.5, y0 - .75, 8.25 - .9 * (1 - u * u) + .0), (pi / 2 * .8, 0, R(0, 6)), .36)
        for q in (-1, 1): [obj(MG, None, (q * 3.5, y0 - .75, 8.2 - j * .33), (pi / 2, 0, R(0, 6)), .34) for j in range(8)]
        if k == len(ROOMS): bx(16, .4, 11, (0, y0 + LEN, 5.5), 'p6'); obj(ped, 'stone', (0, y0 + 7, 0)); continue
        yc = k * LEN
        for q in (-1, 1):
            niche = foil(1.25, 3.0, 1.2, 7); cut(yc, [(-LEN / 2, 0), (LEN / 2, 0), (LEN / 2, 11), (-LEN / 2, 11)], [[(x + sx, z) for x, z in niche] for sx in (-3.4, 0, 3.4)], .4, f'p{k}', 0, pi / 2, q * 7)
            bx(.1, LEN, .5, (q * 6.75, yc, .25), 'lace'); bx(.12, LEN, .22, (q * 6.75, yc, 7.4), 'lace')
            L = area((q * 11, yc, 5.5), (0, yc, 1.5), LEN - 2, 1500 if q < 0 else 420, (1, .84, .62) if q < 0 else (.75, .88, 1), 6)
        bx(16, LEN, .3, (0, yc, 11), 'lace'); area((0, yc - 2, 10.5), (0, yc, 0), 5, 260, (1, .93, .84))
        obj(ped, 'stone', (0, yc, 0)); id = ROOMS[k][0]; s = 1.35
        if id == 'kaju-katri':
            for c, r, z in ((6, .78, 1.72), (5, .5, 2.02), (3, .25, 2.32)): [one(id, (x, yc + y, z), .8, (0, .12, a)) for x, y, a in ring(c, r, c * .3)]
            o = one(id, (0, yc, 3.3), 1.15, (pi / 2, pi / 2, .2))
        elif id == 'kaju-kesar-jalebi': o = one(id, (0, yc, 2.9), 1.5, (pi / 2 - .15, 0, 0)); [one(id, (x, yc + y, 1.66), .55, (0, 0, a)) for x, y, a in ring(5, .85)]
        elif id == 'gulkand-plaza': o = one(id, (0, yc, 2.35), 1.45)
        elif id == 'pista-truffle': [one(id, (x, yc + y, 2.15), .68, (a, a, 0)) for x, y, a in ring(4, .8)]; o = one(id, (0, yc, 3.1), .85)
        else: [one(id, (x, yc + y, 1.84), .72, (0, 0, a)) for x, y, a in ring(4, .78, .4)]; o = one(id, (0, yc, 2.75), 1.12, (.25, 0, 0))
        for x, y, a in ring(18, 1.9): obj(RP if k in (0, 4, 5) else MP, None, (x + R(-.5, .5), yc + y + R(-.5, .5), .04), (0, 0, R(0, 6)), R(.5, .9))
        for q in (-1, 1): diya((q * 2.3, yc - 1.2, 0), .7)
    gl = emis((.62, .86, 1), 1.7); [bx(.1, 100, 12, (q * 13, 33, 5), 'flame').data.materials.__setitem__(0, gl) for q in (-1, 1)]
    sky((1, .93, .85), .3)
    # the walk: pause before each sweet, pass it on one side, go through the next arch
    def at(T):
        k = min(int(T), len(ROOMS) - 1); u = T - k; yc = k * LEN; side = -1 if k % 2 else 1
        y = yc - 8.6 + 2.0 * sm(u / .5) + (LEN - 2.0) * sm((u - .42) / .58); d = (y - yc) / 4.2; x = side * 3.0 * math.exp(-d * d * 1.15) * sm((u - .3) / .3); w = sm((y - yc + 3.4) / 4.2); tg = Vector((0, yc, 2.45)).lerp(Vector((0, yc + LEN, 2.45)), w); return (x, y, 2.75 + .35 * sin(u * pi)), tg
    def pose(i): p, t = at(i / (N - 1) * len(ROOMS)); look(p, t, 24 if W > H else 19)
    return pose
pose = s_drop() if ALPHA else globals()['s_' + SCENE]()
print('BUILT', round(time.process_time()), len(S.objects), flush=True)
S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 4; c.min_light_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5; c.diffuse_bounces = 3 if SCENE == 'palace' else 2
S.render.film_transparent = ALPHA; S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = W, H; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4))
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Punchy'; S.view_settings.exposure = float(os.environ.get('EV', .25)) + (.75 if SCENE == 'palace' else 0)
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA' if ALPHA else 'RGB'
fr = range(N) if FR == 'all' else [int(x) for x in FR.split(',')]
for i in fr:
    p = f'{OUT}/{SCENE}-{i:03d}.png'
    if FR == 'all' and os.path.exists(p): continue
    t0 = time.time(); pose(i)
    for k, L in enumerate(FL): L.energy = L.energy
    S.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', p, round(time.time() - t0, 1), flush=True)
