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

# ---------- one penda, from the table to your hand ----------
PORT = H > W
M['inside'] = mat('inside', (.42, .17, .045), .7, var=(.68, .34, .11), scale=7, flake=(.85, .52, .22), bump=.07, bscale=10)
M['wood'] = mat('wood', (.1, .035, .012), .42, var=(.2, .08, .028), scale=1.3, bump=.01, bscale=7, rvar=.1, coat=.12)
M['wall'] = mat('wall', (.34, .12, .06), .9, var=(.42, .17, .085), scale=.7, bump=.02, bscale=3)
M['clay'] = mat('clay', (.33, .1, .035), .72, var=(.43, .15, .06), scale=3, bump=.02, bscale=12)
M['cardamom'] = mat('cardamom', (.22, .33, .07), .6, var=(.4, .48, .16), scale=6, bump=.03, bscale=7)
M['linen'] = mat('linen', (.62, .5, .34), .95, var=(.7, .58, .42), scale=2, bump=.01, bscale=60)
M['tea'] = mat('tea', (.5, .2, .06), .2, coat=.4)
M['glass'] = mat('glass', (1, 1, 1), .03, trans=1); M['glass'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.25
# the wood gets long grain
n, l = M['wood'].node_tree.nodes, M['wood'].node_tree.links; mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.35, 5, 1); tc = [q for q in n if q.type == 'TEX_COORD'][0]
for q in [q for q in n if q.type in ('TEX_NOISE', 'TEX_VORONOI')]: l.new(mp.outputs[0], q.inputs['Vector'])
l.new(tc.outputs['Object'], mp.inputs[0])
# banana leaf: fine ribs running out from a pale middle
def leafmat():
    m = mat('banana', (.05, .15, .015), .36, var=(.1, .24, .03), scale=1.2, coat=.25); n, l = m.node_tree.nodes, m.node_tree.links; p = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); w = n.new('ShaderNodeTexWave'); w.bands_direction = 'X'; w.inputs['Scale'].default_value = 5; w.inputs['Distortion'].default_value = .6; l.new(tc.outputs['Object'], w.inputs['Vector'])
    b = n.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .03; b.inputs['Strength'].default_value = .7; l.new(w.outputs['Fac'], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal']); return m
M['banana'] = leafmat()
def bananaleaf(L_, B_, loc, rot):
    V, F, nx, ny = [], [], 90, 30
    for i in range(nx + 1):
        x = i / nx * 2 - 1; w = (1 - abs(x) ** 3.2) ** .55
        for j in range(ny + 1):
            y = j / ny * 2 - 1; V.append((x * L_, y * B_ * w, .05 + .06 * abs(y) ** 1.5 + .05 * abs(noise.noise(Vector((x * 4, y * 2, 1)))) + .06 * abs(y) * (1 + sin(x * 26 + y * 2))))
    for i in range(nx):
        for j in range(ny): k = i * (ny + 1) + j; F.append((k, k + ny + 1, k + ny + 2, k + 1))
    me = bpy.data.meshes.new('banana'); me.from_pydata(V, [], F); o = obj(smooth(me), 'banana', loc, rot); rib = ico('rib', 4, lambda v: Vector((v.x * L_, v.y * .07, v.z * .05))); obj(rib, 'cardamom', (0, 0, .03), parent=o); return o
def plate(r, loc): return obj(lathe('plate', [(0, .05), (1.3, .05), (1.62, .08), (1.85, .22), (2.0, .27), (2.02, .23), (1.88, .15), (1.66, 0), (1.3, -.02), (0, -.02)]), 'brass', loc, (0, 0, 0), r / 2.02)
# the hero: the same penda whole, or as two halves that share one broken edge
jag = lambda y, z: .09 * noise.noise(Vector((y * 2.3, z * 2.3, 7))) + .05 * noise.noise(Vector((y * 7, z * 7, 2)))
def hero(sub=7):
    f = puck(.43, .62, .07, .035, .1, 1); root = empty(); H_ = []
    for s in (-1, 1):
        def g(v):
            v = f(v); j = jag(v.y, v.z)
            if (v.x - j) * s < 0: v = Vector((j - s * .035 * abs(noise.noise(Vector((v.y * 15, v.z * 15, 3)))) - s * .02 * abs(noise.noise(Vector((v.y * 34, v.z * 34, 9)))), v.y, v.z))
            return v
        me = ico('half', sub, g); me.materials.append(M['penda']); me.materials.append(M['inside'])
        for p in me.polygons:
            c = p.center
            if (c.x - jag(c.y, c.z)) * s < .004: p.material_index = 1
        H_.append(obj(me, None, parent=root))
    rs = random.Random(4)
    for i in range(26):
        a, r = rs.uniform(0, 6.3), rs.uniform(0, .4); x, y = cos(a) * r, sin(a) * r; obj(CHIP[i % 3], None, (x, y, .345 + rs.uniform(0, .05)), (rs.uniform(-.5, .5), rs.uniform(-.5, .5), rs.uniform(0, 6)), rs.uniform(.05, .11), H_[int(x > jag(y, .3))])
    me = ico('whole', sub, f); me.materials.append(M['penda']); W_ = obj(me, None, parent=root); return root, H_ + [W_]
def area(loc, tgt, size, en, c=(1, 1, 1), sy=None):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = en; L.color = c; L.size = size
    if sy: L.shape = 'RECTANGLE'; L.size_y = sy
    o = bpy.data.objects.new('a', L); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return L
def sunlight(frm, en, c, ang=.02):
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = en; L.color = c; L.angle = ang; o = bpy.data.objects.new('sun', L); S.collection.objects.link(o); o.rotation_euler = (-Vector(frm)).to_track_quat('-Z', 'Y').to_euler(); return L
def palm(center, frm, n=3):   # leaves outside the picture that throw a shadow
    d = Vector(frm).normalized(); q = d.to_track_quat('Z', 'Y')
    for k in range(n):
        V, F = [], []; a0 = k * 1.1 + .5; o0 = Vector(center) + d * 9 + q @ Vector((cos(a0 * 2) * 2.6 - 3.5, sin(a0 * 2) * 2.2 + 2, 0))
        for i in range(26):
            t = i / 26; stem = Vector((cos(a0) * t * 7, sin(a0) * t * 7 - t * t * 1.4, 0))
            for s in (-1, 1):
                ang = a0 + s * (1.15 - .5 * t); ln = 2.3 * sin(pi * min(1, t * .85 + .15)); tip = stem + Vector((cos(ang), sin(ang), 0)) * ln; side = Vector((-sin(ang), cos(ang), 0)) * .11; mid = (stem + tip) / 2; b = len(V)
                V += [o0 + q @ p for p in (stem, mid + side, tip, mid - side)]; F.append((b, b + 1, b + 2, b + 3))
        me = bpy.data.meshes.new('palm'); me.from_pydata(V, [], F); o = obj(me, 'cardamom'); o.visible_camera = False; o.visible_glossy = False
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; BG = wd.node_tree.nodes['Background']
def sky(c, e): BG.inputs[0].default_value = (*c, 1); BG.inputs[1].default_value = e
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
cam.sensor_fit = 'VERTICAL' if PORT else 'HORIZONTAL'; cam.sensor_height = 36
def shoot(pos, tgt, lens, f=None, focus=None, roll=0):
    co.location = pos; d = Vector(tgt) - Vector(pos); q = d.to_track_quat('-Z', 'Y'); e = q.to_matrix() @ Euler((0, 0, roll)).to_matrix(); co.rotation_euler = e.to_euler(); cam.lens = lens
    cam.dof.use_dof = bool(f)
    if f: cam.dof.aperture_fstop = f / 10; cam.dof.focus_distance = (Vector(focus or tgt) - Vector(pos)).length
ring = lambda n, r, a0=0: [(cos(a0 + i / n * 2 * pi) * r, sin(a0 + i / n * 2 * pi) * r, a0 + i / n * 2 * pi) for i in range(n)]
def planks():
    for i in range(-6, 8):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((34, 1.92, .3, 1))); o.location = (i * 1.7 % 5, i * 1.95, -.15); o.data.materials.append(M['wood']); b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 2
def spread(k, mesh, m, pts, s, z=.1):
    for x, y in pts: k.append(obj(mesh, m, (x, y, z * s), (pi / 2 + R(-.1, .1), R(0, 6), R(0, 6)), s * R(.88, 1.1)))
def bowl(loc, s, fill, m, n):
    obj(lathe('bowl', [(0, .12), (.7, .14), (1.15, .5), (1.3, 1.0), (1.36, 1.02), (1.4, .98), (1.26, .42), (.8, .0), (0, -.01)], 90), 'brass', loc, (0, 0, 0), s)
    for i in range(n): a = i * 2.4; r = 1.02 * math.sqrt(i / n); obj(fill, m, (loc[0] + cos(a) * r * s, loc[1] + sin(a) * r * s, loc[2] + (.72 + .22 * (1 - r)) * s), (R(0, 6), R(0, 6), R(0, 6)), s * R(.5, .62))

def s_story():   # T: 0-1 the table, the penda lifts off and the light goes; 1-2 it turns in the dark; 2-3 it breaks open
    SUN = (-6, 5, 7); planks(); leaf = bananaleaf(5.4, 2.5, (.2, .1, .02), (0, 0, .5)); plate(1.75, (0, 0, .12))
    for x, y, s in ((3.9, 2.35, .78), (-3.8, -2.1, .72)): bowl((x, y, 0), s, PISTA if x > 0 else ALMOND, 'pista' if x > 0 else 'almond', 90)
    k = []; spread(k, PISTA, 'pista', [(2.3, 2.9), (2.7, 1.2), (4.9, .9), (5.3, 1.5), (-1.2, 2.9)], .75); spread(k, ALMOND, 'almond', [(-2.2, -2.9), (-5.3, -1.0), (-5, -1.7), (1.2, -2.9), (-2.8, 1.5)], .6); spread(k, ico('card', 4, nut(.14, .13, .32, .2, 0, .1, 6)), 'cardamom', [(3.3, -2.2), (3.9, -1.9), (3.6, -2.8), (-4.4, 2.2), (-4.0, 2.7), (-4.9, 2.6)], .95)
    marigold((-5.6, 3.1, .1), .95); marigold((5.3, -2.6, .1), 1.0, (.1, 0, 1)); marigold((6.4, -1.5, .1), .7, (0, .1, 1))
    for i in range(12): a = i * 2.4; strand((-1.8 + cos(a) * .7, -2.2 + sin(a) * .4, .06), a)
    table = [o for o in S.objects]; root, hv = hero(); whole = hv.pop(); crumbs = []
    for i in range(46): o = obj(CHIP[i % 4] if i % 3 == 0 else PENDA[0], None if i % 3 == 0 else 'penda', s=.05); o.parent = root; crumbs.append((o, Vector((R(-.1, .1), R(-.8, .8), R(-.3, .3))), Vector((R(-.5, .5), R(-1.1, 1.1), R(-.7, .9))), R(.028, .07)))
    palm((0, 0, 0), SUN); sun = sunlight(SUN, 5, (1, .83, .6)); fill = area((5, -6, 9), (0, 0, 0), 6, 500, (1, .9, .8))
    Z = 3.4; rim = [area((-5, 3.2, Z - 1.6), (0, 0, Z), 1.6, 1, (1, .5, .2), 4), area((4.6, 2.2, Z + .8), (0, 0, Z), 1.2, 1, (1, .85, .68), 4), area((-1.5, -4, Z + 5), (0, 0, Z), 2.5, 1, (1, .9, .78))]; P = [620, 420, 330]
    D = 12.5
    def f(T):
        a = cl(T); up = sm((a - .3) / .62); dark = sm((a - .34) / .5); b = cl(T - 1); c = cl(T - 2)
        for o in table: o.hide_render = dark >= 1
        sun.energy = 5 * (1 - dark); fill.energy = 500 * (1 - dark); sky((.9, .75, .6), .3 * (1 - dark))
        for L, e in zip(rim, P): L.energy = max(.001, e * sm((a - .45) / .5))
        root.location = (0, 0, lerp(.17 + .43, Z, up)); turnx = lerp(0, .5, up) + b * 2 * pi + sm(c * 1.6) * -1.15; root.rotation_euler = (turnx, .18 * sin(b * 2 * pi) + .12 * up, .35 + up * .5 + b * 1.5 - sm(c * 1.4) * 2.35)
        s = 1.12 * (1 + .08 * sm(b)); root.scale = (s, s, s); g = sm((c - .28) / .72); whole.hide_render = g > 0; [setattr(o, 'hide_render', g <= 0) for o in hv]
        for o, sgn in zip(hv, (-1, 1)): o.location = (sgn * .72 * g, 0, 0); o.rotation_euler = (0, sgn * -.1 * g, sgn * .95 * g)
        for o, A, v, q in crumbs: o.location = A + v * g * 1.5; o.scale = [q * sm(g * 8)] * 3; o.rotation_euler = (g * 3 + q * 50, g * 2, q * 90); o.hide_render = g <= 0
        d = lerp(D, 11.2, sm(a)) + (4.2 * g if PORT else 0); shoot((lerp(.0, 0, a), lerp(-2.2, -.02, sm(a / .9)), d), (0, lerp(-.0, 0, a), .4 * (1 - up)), (52 if not PORT else 46) * lerp(.96, 1.04, a), lerp(2.4, 4.5, up), root.location, roll=lerp(-.1, 0, sm(a)))
    return f
def s_evening():   # u: the penda lands beside the chai in the sun, then evening falls and the diyas take over
    SUN = (-7, -1.5, 5); planks(); bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 9, 0), rotation=(pi / 2, 0, 0)); bpy.context.object.data.materials.append(M['wall'])
    bananaleaf(5.2, 2.2, (.2, -.1, .03), (0, 0, .12)); plate(1.85, (0, 0, .12)); root, hv = hero(); hv[0].hide_render = hv[1].hide_render = True; root.rotation_euler.z = .8
    # cutting chai
    gx, gy = (3.25, .75) if not PORT else (2.05, 1.9)
    obj(lathe('glass', [(0, .1), (.5, .1), (.56, .3), (.68, 1.75), (.72, 1.76), (.73, 1.72), (.62, .3), (.56, .02), (0, .0)], 120), 'glass', (gx, gy, 0)).visible_shadow = False; obj(lathe('tea', [(0, .13), (.47, .13), (.53, .32), (.63, 1.4), (.6, 1.43), (0, 1.42)], 90), 'tea', (gx, gy, 0))
    for i in range(70): a = i * 2.4; r = .57 * math.sqrt(R(.72, 1)); obj(BALL, 'linen', (gx + cos(a) * r, gy + sin(a) * r, 1.43), s=R(.015, .045))
    obj(lathe('lota', [(0, .05), (.8, .08), (1.35, .8), (1.3, 1.5), (.75, 2.05), (.62, 2.3), (.95, 2.6), (1.0, 2.58), (.72, 2.28), (.85, 2.0), (1.4, 1.4), (1.42, .7), (.85, 0), (0, 0)], 120), 'brass', (-4.1, 3.6, 0), (0, 0, 0), 1.05)
    obj(lathe('pot', [(0, .05), (.9, .08), (1.7, .9), (1.75, 1.7), (1.1, 2.4), (1.0, 2.6), (1.25, 2.85), (1.32, 2.8), (1.12, 2.55), (1.2, 2.35), (1.84, 1.7), (1.8, .8), (1, 0), (0, 0)], 120), 'clay', (5.2, 5, 0), (0, 0, 0), 1.0)
    for i, (x, y, z) in enumerate([(-2.9, 1.5, .42), (-2.2, 2.55, .42), (-3.5, 2.5, .42)][:2]): penda((x, y, z), .9)
    marigold((-2.2, -1.9, .1), .8, (.1, 0, 0)); marigold((2.9, -1.7, .1), .65, (0, .1, 2)); k = []; spread(k, PISTA, 'pista', [(1.2, -2.1), (1.7, -1.8), (.7, -2.5), (-1, -2.3)], .7); spread(k, ALMOND, 'almond', [(2.0, -2.5), (-3.2, -1.1)], .6)
    dy = [(-2.5, .1, 0), (4.6, -.5, 0), (1.5, 3.4, 0), (-1.0, 4.4, 0)] if not PORT else [(-1.9, 1.0, 0), (1.7, -1.2, 0), (.3, 3.2, 0), (-1.2, 3.9, 0)]
    for p in dy: diya(p, .62)
    fl = [o for o in S.objects if o.data and getattr(o.data, 'name', '').startswith('fl') and o.type == 'MESH']
    palm((0, 0, 1), SUN); sun = sunlight(SUN, 5.5, (1, .8, .55)); fill = area((5, -8, 7), (0, 0, 1), 6, 420, (1, .88, .76)); warm = [L.energy for L in FL]; key = area((-3.2, -3.6, 3.4), (0, 0, .7), 1.6, 1, (1, .55, .24))
    def f(u):
        key.energy = max(.001, 130 * sm((u - .5) / .4)); k = cl(u / .24); z = .6; y = z + 4.2 * (1 - k * k) if k < 1 else z + .16 * abs(sin(pi * min(1, (u - .24) / .09))) * (1 if u < .33 else 0)
        root.location = (0, 0, y); root.rotation_euler = ((1 - k) * 1.1, (1 - k) * .5, .8 + (1 - k) * 1.2); root.scale = (1.15,) * 3
        e = sm((u - .48) / .42); c = [lerp(a, b, sm((u - .42) / .3)) for a, b in zip((1, .8, .55), (1, .33, .1))]; sun.energy = 5.5 * (1 - e) + .25 * e; sun.color = c; fill.energy = lerp(420, 120, e); fill.color = (lerp(1, .5, e), lerp(.88, .6, e), lerp(.76, 1, e)); sky((lerp(.9, .1, e), lerp(.7, .16, e), lerp(.5, .42, e)), lerp(.35, .3, e))
        for L, w in zip(FL, warm): L.energy = max(.001, w * 6 * e)
        for o in fl: o.hide_render = e < .06; o.scale = [sm(e * 2)] * 3
        az = lerp(-.3, .16, sm(u)); d = lerp(13.2, 11.6, sm(u)); el = lerp(.34, .2, sm(u)); t = (0 if PORT else .25, .2, 1.05 if not PORT else 1.2); shoot((t[0] + sin(az) * cos(el) * d, t[1] - cos(az) * cos(el) * d, t[2] + sin(el) * d), t, 50 if not PORT else 44, 1.5, (0, -.5, .9))
    return f
def s_macro():   # the camera slides along the broken edge, very close
    root, hv = hero(8); hv.pop().hide_render = True; hv[0].hide_render = True; root.rotation_euler = (0, 0, 0); area((.5, 3.5, 1.6), (0, 0, .1), .8, 170, (1, .72, .42), 2.5); L = area((-3, -3.2, 1.8), (0, 0, 0), 1.2, 1, (1, .86, .7)); area((-2, .5, 4), (0, 0, 0), 1.5, 30, (1, .8, .6))
    for o in hv[0].children: o.hide_render = True
    def f(u):
        sky((.3, .16, .1), .05); L.energy = lerp(25, 170, sm(u)); y = lerp(-.45, .42, sm(u)); p = (lerp(-1.5, -2.25, sm(u)), y - .55, lerp(.35, .62, u)); shoot(p, (0, y, .06), 60 if not PORT else 46, 1.1, (0, y, .1))
    return f
pose = dict(story=s_story, evening=s_evening, macro=s_macro)[SCENE]()
SPAN = dict(story=3, evening=1, macro=1)[SCENE]
print('BUILT', time.process_time(), flush=True)
S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 4; c.min_light_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = W, H; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4))
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Punchy'; S.view_settings.exposure = float(os.environ.get('EV', .5))
S.render.image_settings.file_format = 'PNG'
fr = range(N) if FR == 'all' else [int(x) for x in FR.split(',')]
for i in fr:
    p = f'{OUT}/{SCENE}-{i:02d}.png'
    if FR == 'all' and os.path.exists(p): continue
    t0 = time.time(); pose(i / (N - 1) * SPAN)
    for k, L in enumerate(FL): L.energy = L.energy
    S.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', p, round(time.time() - t0, 1), flush=True)
