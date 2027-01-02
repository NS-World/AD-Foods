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
def heap(make, r0, n0, r1, n1, z0, z1, top=None, lean=.12):
    for x, y, a in ring(n0, r0, .2): make((x, y, z0), a, 0)
    for x, y, a in ring(n1, r1, .55): make((x, y, z1), a, lean)
    if top: make((0, .05, top), .4, lean * .6)

def t_thabdi_penda():
    thali(3); heap(lambda p, a, l: penda(p, .8, (l, l * .6, a)), 1.75, 7, .9, 4, .44, 1.1, 1.78)
def t_kesar_penda():
    thali(3); heap(lambda p, a, l: kesar(p, .78, (l, l, a)), 1.75, 7, .9, 4, .48, 1.2, 1.95)
def t_anjeer_katri():
    thali(3); A, B, C = block(1.05, 1.05, .2, 'lemon', .03, z=-.17), block(1.02, 1.02, .16, 'fig', .03, z=0), block(1.05, 1.05, .2, 'lemon', .03, z=.17); V = sheet(.74, .74); 
    def q(p, a, l):
        o = obj(C, None, p, (l, 0, a), 1); kids(o, A, None, (0, 0, 0)); kids(o, B, None, (0, 0, 0)); kids(o, V, None, (0, 0, .27), (0, 0, pi / 4)); nutstop(o, .3, .15, 5)
    for i in range(3):
        for j in range(3): q(((i - 1) * 1.24, (j - 1) * 1.24, .34), R(-.06, .06), 0)
    for i in range(4): q(((i % 2 - .5) * 1.25, (i // 2 - .5) * 1.25, .92), R(-.2, .2), 0)
    q((0, 0, 1.5), .7, 0)
def t_dry_fruit_roll():
    thali(3); D = drum(.62, .3, 'ivory'); P = drum(.3, .31, 'pistal', .03, .03)
    for c in range(4):
        n = (5, 7, 7, 5)[c]
        for i in range(n):
            o = obj(D, None, ((c - 1.5) * 1.28, (i - (n - 1) / 2) * .56 + .25, .5), (.95, 0, 0)); kids(o, P, None, (0, 0, .005)); nutstop(o, .31, .28, 12, (.05, .09))
            if i % 3 == 1: kids(o, flat(.42, .42), None, (0, 0, .31), (0, 0, R(0, 6)))
def t_nutty_roll():
    thali(3); D = bake(lathe('ring', [(.5, .44), (.66, .46), (.74, .38), (.74, .08), (.66, 0), (.5, .02), (.47, .2), (.5, .44)], 72, 5), [], 'yellow', .018); P = drum(.52, .42, 'ivory', .03, .04)
    for c in range(3):
        n = (4, 5, 4)[c]
        for i in range(n):
            o = obj(D, None, ((c - 1) * 1.55, (i - (n - 1) / 2) * .82 + .25, .58), (.85, 0, R(-.06, .06))); kids(o, P, None, (0, 0, .01)); nutstop(o, .43, .42, 16, (.06, .12), (0, 3, 3, 1)); kids(o, ALMOND, 'almond', (R(-.15, .15), R(-.15, .15), .43), (pi / 2, 0, R(0, 6)), .32)
def t_pista_truffle():
    thali(3); heap(lambda p, a, l: truffle(p, .7, (a, a, 0), n=330), 1.72, 7, .84, 4, .76, 1.62, 2.45)
def t_kaju_katri():
    thali(3)
    for c, r, z in ((11, 1.95, .22), (8, 1.35, .48), (6, .85, .78), (3, .4, 1.06)):
        for x, y, a in ring(c, r, c * .2): katri((x, y, z), .86, (0, .14, a))
def t_kesar_kaju_katri():
    thali(3); Y = KATRI.copy(); Y.materials.clear(); Y.materials.append(M['yellow'])
    for c, r, z in ((9, 1.85, .22), (9, 1.6, .5), (6, 1.1, .8), (4, .6, 1.1), (1, 0, 1.42)):
        for x, y, a in ring(c, r, c * .3): o = obj(Y, None, (x, y, z), (0, .1, a), .88); kids(o, VARQ, None, (0, 0, .172)); [strand((R(-.2, .2), R(-.15, .15), .2), R(0, 6), o, 1.2) for _ in range(2)]
def t_kaju_honey():
    thali(3); D = drum(.62, .95, 'kaju'); V = lathe('v', [(.626, .2), (.63, .5), (.626, .78)], 72, 8); V.materials.append(M['varq'])
    def q(p, a, l): o = obj(D, None, p, (0, 0, a)); kids(o, V, None, (0, 0, 0)); nutstop(o, .95, .42, 46, (.06, .13), (0, 1, 2, 3, 3))
    for x, y, a in ring(7, 1.8, .2): q((x, y, .05), a, 0)
    q((-.68, 0, .05), 1, 0); q((.68, 0, .05), 2, 0); q((0, .1, 1.0), 2, 0)
def t_kaju_kesar_jalebi():
    thali(3)
    def coil(m, rad, dz):
        c = bpy.data.curves.new('j', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = rad; c.bevel_resolution = 6; sp = c.splines.new('NURBS'); K = 46; sp.points.add(K - 1); sp.use_endpoint_u = True
        for i in range(K): t = i / (K - 1); a = t * 2.7 * 2 * pi; r = .04 + .68 * t; sp.points[i].co = (cos(a) * r, sin(a) * r, .2 + dz + .16 * (1 - t), 1)
        o = bpy.data.objects.new('j', c); S.collection.objects.link(o); e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); e.materials.clear(); e.materials.append(M[m]); return smooth(e)
    A, B = coil('yellow', .112, 0), coil('varq', .075, .05)
    def q(p, a, l): o = obj(A, None, p, (l, l, a), .98); kids(o, B, None, (0, 0, 0)); nutstop(o, .36, .5, 16, (.05, .09))
    heap(q, 1.85, 7, .95, 4, .04, .4, .78, .2)
def t_biscoff_exotica():
    thali(3); A = block(1.12, 1.12, .6, 'ivory', .05, .03); B = block(1.1, 1.1, .07, 'crumb', .03, .03, z=.33); CR = ico('cr', 2, lambda v: v * (1 + .5 * noise.noise(v * 2))); CR.materials.append(M['crumb'])
    def q(p, a, l):
        o = obj(A, None, p, (0, 0, a)); kids(o, B, None, (0, 0, 0))
        for i in range(60): kids(o, CR, None, (R(-.52, .52), R(-.52, .52), .37 + R(0, .05)), (R(0, 6), R(0, 6), 0), R(.03, .075))
        for i in range(7): s = random.choice((-1, 1)); kids(o, CHIP[3], None, (s * .56, R(-.4, .4), R(-.2, .2)), (0, pi / 2, R(0, 6)), R(.07, .12)) if i % 2 else kids(o, CHIP[1], None, (R(-.4, .4), -.56, R(-.2, .2)), (pi / 2, 0, R(0, 6)), R(.06, .11))
    for i in range(9): q(((i % 3 - 1) * 1.28, (i // 3 - 1) * 1.28, .36), R(-.08, .08), 0)
    for i in range(3): q(((i - 1) * 1.3, .3 - (i == 1) * .7, 1.06), R(-.3, .3), 0)
    q((0, .5, 1.76), .5, 0)
def t_gulkand_plaza():
    obj(lathe('bowl', [(0, .2), (1.5, .22), (2.5, .9), (2.75, 1.75), (2.9, 1.8), (2.98, 1.7), (2.72, .8), (1.7, .05), (1.5, .0), (0, 0)], 160), 'clay')
    obj(ico('top', 6, lambda v: Vector((v.x * 2.68, v.y * 2.68, v.z * .06 + .03 * noise.noise(Vector((v.x * 3, v.y * 3, 2)))))), 'rosemilk', (0, 0, 1.45)); ch = [ico(f'ch{i}', 5, puck(.5, .8, .09, .02, 0, 30 + i)) for i in range(3)]
    for i, (x, y, a) in enumerate(ring(6, 1.35, .4) + ring(2, .35)): obj(ch[i % 3], 'rosemilk', (x, y, 1.45), (R(-.2, .2), R(-.2, .2), a), (.62, .42, .42))
    for i in range(14): a, r = R(0, 6.3), R(.2, 2.3); obj(RP, None, (cos(a) * r, sin(a) * r, 1.62 + (r < 1.8) * .1), (R(.1, .5), R(-.3, .3), R(0, 6)), R(.5, .8))
    for i in range(50): a, r = R(0, 6.3), 2.4 * math.sqrt(R(0, 1)); obj(CHIP[i % 3], None, (cos(a) * r, sin(a) * r, 1.56 + (r < 1.7) * .12), (0, 0, R(0, 6)), R(.08, .17))

def s_scale():   # a brass balance: a kilo on the left, sweets arriving on the right until it levels
    obj(lathe('foot', [(0, .5), (.14, .5), (.3, .42), (.9, .3), (1.25, .2), (1.3, .08), (1.28, 0), (0, 0)]), 'brass'); obj(lathe('post', [(0, 6.3), (.1, 6.25), (.2, 6.0), (.1, 5.8), (.1, 3.2), (.19, 3.0), (.1, 2.8), (.12, .7), (.24, .5), (0, .45)], 64), 'brass')
    beam = empty((0, 0, 5.7)); bm = ico('beam', 6, lambda v: Vector((v.x * 3.5, v.y * .09, v.z * (.1 + .2 * (1 - abs(v.x)) ** 1.5) + .12 * cos(v.x * 3) ))); obj(bm, 'brass', parent=beam); obj(lathe('hub', [(0, .2), (.2, .18), (.3, .08), (.3, -.08), (.2, -.18), (0, -.2)], 48), 'brass', (0, 0, .05), (pi / 2, 0, 0), 1, beam)
    needle = obj(lathe('ndl', [(0, 1.0), (.03, .9), (.06, .2), (0, 0)], 20), 'brass', (0, -.05, .2), parent=beam)
    pans = []; dish = lathe('dish', [(0, .03), (1.0, .06), (1.5, .28), (1.62, .5), (1.7, .5), (1.58, .22), (1.05, -.02), (0, -.05)], 140); lk = None
    bpy.ops.mesh.primitive_torus_add(major_radius=.06, minor_radius=.016, major_segments=16, minor_segments=6); lk = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); smooth(lk); lk.materials.append(M['brass'])
    for s in (-1, 1):
        e = empty(); obj(dish, 'brass', (0, 0, -3.7), parent=e); pans.append(e)
        for k in range(3):
            a = k / 3 * 2 * pi + .5; A = Vector((0, 0, 0)); B = Vector((cos(a) * 1.64, sin(a) * 1.64, -3.2)); d = B - A; n = int(d.length / .1); q = d.to_track_quat('X', 'Z').to_euler()
            for i in range(n): r = q.copy(); r.rotate_axis('X', pi / 2 * (i % 2)); obj(lk, None, A + d * (i + .5) / n, r, (1.15, .8, 1), e)
    w = lathe('wt', [(0, 1.25), (.16, 1.22), (.2, 1.1), (.13, .98), (.2, .9), (.52, .84), (.6, .74), (.6, .06), (.54, 0), (0, 0)], 90); obj(w, 'iron', (-.15, 0, -3.66), parent=pans[0]); obj(w, 'iron', (.72, -.5, -3.62), (0, 0, 0), .55, pans[0])
    P = [(a[0], a[1], -3.28) for a in ring(6, .92)] + [(0, 0, -3.3)] + [(a[0], a[1], -2.78) for a in ring(4, .55, .5)] + [(0, 0, -2.3)]; it = []
    Y = KATRI.copy(); Y.materials.clear(); Y.materials.append(M['yellow'])
    for i, p in enumerate(P):
        o = [lambda: penda(p, .5, (0, .1, i)), lambda: truffle(p, .44, (i, 1, 0), n=220), lambda: kesar(p, .48, (0, .1, i)), lambda: katri(p, .55, (0, .3, i))][i % 4](); o.parent = pans[1]; it.append(o)
    def f(i):
        t = lerp(-.2, 0, sm(i / (N - 1)) ** .8); beam.rotation_euler = (0, t, 0)
        for s, e in zip((-1, 1), pans): e.location = (s * 3.4 * cos(t), 0, 5.7 - s * 3.4 * sin(t))
        for k, o in enumerate(it):
            for q in [o, *o.children_recursive]: q.hide_render = k >= i
        shoot(-.16, .2, 25, (.55, 0, 3.1), 60)
    return f
def s_cans():   # one can of milk a day in 1999, a hundred cans a day now
    C = lathe('can', [(0, 2.62), (.42, 2.6), (.5, 2.5), (.5, 2.36), (.42, 2.34), (.42, 2.16), (.5, 2.0), (.86, 1.72), (.92, 1.55), (.92, .12), (.88, .0), (0, 0)], 72, 6); H_ = None
    for z in (.3, 1.45): pass
    def can(x, y, a):
        o = obj(C, 'steel', (x, y, 0), (0, 0, a))
        for s in (-1, 1): h = obj(HN, None, (s * .9, 0, 1.55), (pi / 2, 0, 0), 1, o)
    bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.04, major_segments=24, minor_segments=8); HN = bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); smooth(HN); HN.materials.append(M['steel'])
    can(-10.2, -6.5, .4)
    for r in range(10):
        for c in range(10): can(-5.6 + c * 2.15 + (r % 2) * .5, -5.5 + r * 2.05, R(0, 3))
    def f(i): shoot(-.05, .4, 62, (-.2, 1.6, .6), 62)
    return f
def s_wall():   # the back of the shop: a niche shelf with jars and brass
    fl.hide_render = True; WM = 'mint'
    def bx(a, b, h, loc, m): bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.data.transform(Matrix.Diagonal((a, b, h, 1))); d = o.modifiers.new('b', 'BEVEL'); d.width = .06; d.segments = 3; o.data.materials.append(M[m]); return o
    bx(80, 1, 30, (0, 3.5, 5), WM); bx(80, 2.6, .28, (0, 2, 3.2), 'stone'); bx(80, 2.6, .28, (0, 2, 8.6), 'stone')
    jar = lathe('jar', [(0, .1), (1, .1), (1.12, .3), (1.12, 2.7), (.95, 3.1), (.95, 3.25), (1.05, 3.25), (1.04, 3.1), (1.2, 2.7), (1.2, .25), (1.05, 0), (0, 0)], 100); lid = lathe('lid', [(0, 1.0), (.16, .95), (.18, .75), (.1, .6), (.3, .42), (1.05, .25), (1.15, .1), (1.15, 0), (0, 0)], 90)
    lota = lathe('lota', [(0, .05), (.8, .08), (1.35, .8), (1.3, 1.5), (.75, 2.05), (.62, 2.3), (.95, 2.6), (1.0, 2.58), (.72, 2.28), (.85, 2.0), (1.4, 1.4), (1.42, .7), (.85, 0), (0, 0)], 120)
    for z, xs in ((3.34, range(-7, 8)), (8.74, range(-7, 8))):
        for i in xs:
            x = i * 2.9 + R(-.25, .25) + (z > 8) * 1.1; k = (i * 5 + int(z)) % 7
            if k in (2, 6): obj(lota, 'brass', (x, 1.9, z), (0, 0, R(0, 6)), R(.95, 1.15)); continue
            if k == 4 and z < 8:
                for q in range(3): obj(lathe('th', [(0, .03), (1.1, .05), (1.3, .3), (1.36, .3), (1.15, 0), (0, 0)], 90), 'brass', (x, 2.0, z + q * .16))
                continue
            o = obj(jar, 'jar', (x, 1.9, z)); o.visible_shadow = False; obj(lid, 'brass', (x, 1.9, z + 3.2)); me, m, s, n = [(PISTA, 'pista', .8, 150), (ALMOND, 'almond', .62, 150), (CASHEW, 'cashew', .6, 130), (BALL, 'kesar', .34, 60), (CASHEW, 'cashew', .6, 130)][k % 5]
            for j in range(n): a = j * 2.4; r = .88 * math.sqrt(R(.35, 1)); obj(me, m, (x + cos(a) * r, 1.9 + sin(a) * r, z + .3 + 2.1 * (j + .5) / n), (R(0, 6), R(0, 6), R(0, 6)), s * R(.85, 1.05))
    def f(i): shoot(0, .04, 30, (0, 2, 6.2), 36, 1.6)
    return f
def s_shutter():   # painted roll-down shutter, lettering is added by the page
    fl.hide_render = True; n = 26; V = []; F = []; seg = 14; X = 40
    for k in range(n):
        for j in range(seg + 1): t = j / seg; V += [(x * X / 8 - X / 2, -.34 * sin(pi * t) ** .55, 13 - (k + t) * 1.0) for x in range(9)]
    for r in range(len(V) // 9 - 1):
        for x in range(8): a = r * 9 + x; F.append((a, a + 9, a + 10, a + 1))
    me = bpy.data.meshes.new('sh'); me.from_pydata(V, [], F); obj(smooth(me), 'paint')
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.1, -10.6)); o = bpy.context.object; o.data.transform(Matrix.Diagonal((X, .9, 1.3, 1))); d = o.modifiers.new('b', 'BEVEL'); d.width = .1; d.segments = 4; o.data.materials.append(M['steel'])
    for x in (-5, 5): bpy.ops.mesh.primitive_torus_add(major_radius=.75, minor_radius=.1, location=(x, -.75, -10.5), rotation=(pi / 2, 0, 0)); t = bpy.context.object; smooth(t.data); t.data.materials.append(M['steel'])
    sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 5; sun.angle = .12; so = bpy.data.objects.new('s', sun); S.collection.objects.link(so); so.rotation_euler = (-.9, -.35, 0)
    def f(i):
        cam.type = 'ORTHO'; cam.ortho_scale = 36; co.location = (0, -40, 0); co.rotation_euler = (pi / 2, 0, 0)
    return f

# ---------- studio ----------
bpy.ops.mesh.primitive_plane_add(size=200); fl = bpy.context.object; fl.is_shadow_catcher = True
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wn, wl = wd.node_tree.nodes, wd.node_tree.links
wt = wn.new('ShaderNodeTexCoord'); ws = wn.new('ShaderNodeSeparateXYZ'); wr = wn.new('ShaderNodeValToRGB'); wl.new(wt.outputs['Generated'], ws.inputs[0]); wl.new(ws.outputs['Z'], wr.inputs['Fac']); wl.new(wr.outputs[0], wn['Background'].inputs[0])
e = wr.color_ramp.elements; e[0].position = .0; e[0].color = (.5, .55, .52, 1); e[1].position = .6; e[1].color = (1, .97, .92, 1); wn['Background'].inputs[1].default_value = .62
def area(loc, tgt, size, en, c=(1, 1, 1), sy=None):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = en; L.color = c; L.size = size
    if sy: L.shape = 'RECTANGLE'; L.size_y = sy
    o = bpy.data.objects.new('a', L); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return L
K = 9 if SCENE == 'cans' else 1
if SCENE == 'shutter': area = lambda *a, **k: None
if SCENE == 'wall': area((-9, -16, 16), (0, 2, 5), 9, 9000, (1, .95, .88)); area((9, -18, 6), (0, 2, 5), 10, 5000, (.95, 1, 1))
area((-7 * K ** .5, 4 * K ** .5, 10 * K ** .5), (0, 0, .5), 3.2, 1500 * K, (1, .93, .82)); area((8, -7, 7), (0, 0, .5), 6, 380 * K, (.9, .97, 1)); area((0, 9, 5), (0, 0, 1), 8, 300, (1, .95, .9), 2)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.clip_end = 400
def shoot(az, el, d, tgt, lens, f=None):
    t = Vector(tgt); co.location = t + Vector((sin(az) * cos(el), -cos(az) * cos(el), sin(el))) * d; co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    cam.dof.use_dof = bool(f)
    if f: cam.dof.aperture_fstop = f / 10; cam.dof.focus_distance = d + 3
if 's_' + SCENE in globals(): pose = globals()['s_' + SCENE]()
else:
    globals()['t_' + SCENE.replace('-', '_')]()
    def pose(i): shoot(lerp(.56, -.56, i / (N - 1)), .5, 21, (0, 0, .78), 92)
S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 4; c.min_light_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.render.film_transparent = True; S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = W, H; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4))
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Punchy'; S.view_settings.exposure = float(os.environ.get('EV', .25))
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
fr = range(N) if FR == 'all' else [int(x) for x in FR.split(',')]
for i in fr:
    p = f'{OUT}/{SCENE}-{i:02d}.png'
    if FR == 'all' and os.path.exists(p): continue
    t0 = time.time(); pose(i)
    for k, L in enumerate(FL): L.energy = L.energy
    S.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', p, round(time.time() - t0, 1), flush=True)
