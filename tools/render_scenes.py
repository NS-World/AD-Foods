import bpy, sys, math, random, time, os
import numpy as np
from mathutils import Vector, noise, Euler, Matrix
pi, sin, cos = math.pi, math.sin, math.cos
argv = sys.argv[1:]
SCENE, FR, OUT = argv[0], argv[1], argv[2]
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

# ---------- studio ----------
bpy.ops.mesh.primitive_plane_add(size=120); fl = bpy.context.object; fl.data.materials.append(M['floor'])
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.05, .006, .009, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .55
def area(loc, tgt, size, e, c=(1, 1, 1), sy=None):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = e; L.color = c; L.size = size
    if sy: L.shape = 'RECTANGLE'; L.size_y = sy
    o = bpy.data.objects.new('a', L); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area((-5, 6, 8), (0, 0, .5), 5, 1500, (1, .86, .68)); area((7, 3, 4), (0, 0, .8), 1.2, 420, (1, .72, .45), 5); area((-3, -9, 9), (0, 0, .8), 5, 900, (1, .9, .8))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.dof.use_dof = True
def shoot(az, el, d, tgt, lens=62, f=1.6, focus=None):
    az, el = math.radians(az), math.radians(el); t = Vector(tgt); co.location = t + Vector((sin(az) * cos(el), -cos(az) * cos(el), sin(el))) * d
    co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; cam.dof.aperture_fstop = f / 10; cam.dof.focus_distance = (Vector(focus or tgt) - co.location).length

drops = []
def drop(o, t0, h=7, dur=.16, spin=None):
    drops.append((o, o.location.copy(), o.rotation_euler.copy(), t0, h, dur, spin or (R(-1, 1), R(-1, 1), R(-1, 1))))
def play(t):
    for o, L, Ro, t0, h, dur, sp in drops:
        k = (t - t0) / dur
        if k < 1: z = h * (1 - cl(k) ** 2); w = 1 - cl(k)
        else: q = (k - 1) * 2.4; z = h * .012 * abs(sin(pi * q)) * max(0, 1 - q / 2); w = .05 * max(0, 1 - q / 2)
        o.location = L + Vector((0, 0, z)); o.rotation_euler = (Ro.x + sp[0] * w, Ro.y + sp[1] * w, Ro.z + sp[2] * w)
ring = lambda n, r, a0=0: [(cos(a0 + i / n * 2 * pi) * r, sin(a0 + i / n * 2 * pi) * r, a0 + i / n * 2 * pi) for i in range(n)]

def s_thali():
    thali()
    for i, (x, y, a) in enumerate(ring(10, 2.05, .2)):
        [lambda: penda((x, y, .3), .57), lambda: kesar((x, y, .33), .55, (0, 0, a)), lambda: truffle((x, y, .58), .53, (a, 1, 0), n=300)][i % 3 if i < 9 else 1]()
    for x, y, a in ring(6, .82): katri((x, y, .17), .74, (0, 0, a))
    for x, y, a in ring(4, .5, .5): katri((x, y, .42), .74, (.03, .04, a))
    katri((0, 0, .68), .74, (0, 0, .5))
    diya((-3.5, 2.6, 0), .9); diya((3.9, 1.9, 0), .75); diya((1.5, 4.3, 0), .7)
    marigold((-3.3, -1.5, .05), .75, (.1, .1, 0)); marigold((3.5, -1.0, .05), .62, (-.1, .1, 1)); marigold((-4.4, .6, .05), .6); marigold((3.1, 3.4, .05), .7)
    scatter(PISTA, 'pista', 12, 3.3, 5, .7); scatter(ALMOND, 'almond', 7, 3.3, 5, .6); scatter(RP, None, 16, 3.3, 5.5, .8, .05)
    return lambda t: shoot(lerp(-34, 16, sm(t)), lerp(13, 36, sm(t)), lerp(9.5, 15.5, sm(t)), (0, 0, lerp(.5, .2, t)), 62, lerp(1.3, 2.6, t), (0, -1.2, .5))
def s_penda():
    thali(2.5)
    for i, (x, y, a) in enumerate(ring(6, 1.38, .3)): drop(penda((x, y, .4), .72, (0, 0, a)), -.35 + i * .01)
    for i, (x, y, z) in enumerate([(0.05, 0, .42), (-.05, .05, 1.07), (.08, 0, 1.73), (0, -.03, 2.38)]): drop(penda((x, y, z), .8, (R(-.05, .05), R(-.05, .05), 0)), [-.3, .02, .2, .38][i], 6)
    for i in range(46):
        a, r = R(0, 2 * pi), R(1.9, 4.6) ; on = r < 2.35; o = obj(PISTA, 'pista', (cos(a) * r, sin(a) * r, .14 if on else .1), (pi / 2, R(0, 6), R(0, 6)), R(.6, .85)); drop(o, R(.3, .74), 6, .16, (R(-6, 6), R(-6, 6), R(-6, 6)))
    diya((-3.6, 3, 0), .8); diya((3.4, 3.4, 0), .7)
    return lambda t: (play(t), shoot(lerp(-30, 24, t), lerp(9, 24, sm(t)), lerp(11.5, 14.2, sm(t)), (0, 0, lerp(1.15, 1.3, t)), 62, lerp(1.4, 2.2, t), (0, -.7, 1)))
def s_katri():
    thali(2.9); z = .18; n = 0
    for c, r in ((9, 1.72), (7, 1.18), (5, .68)):
        for x, y, a in ring(c, r, c * .2): drop(katri((x, y, z), .84, (0, .09, a)), -.3 + n * .035, 6, .15, (R(-.6, .6), R(-.6, .6), R(-.5, .5))); n += 1
        z += .3
    drop(katri((0, 0, z + .02), .84, (0, 0, .5)), .5, 6)
    for i in range(20): a, r = R(0, 6.3), R(3.1, 4.8); drop(obj(CASHEW, 'cashew', (cos(a) * r, sin(a) * r, .14), (pi / 2, R(0, 6), R(0, 6)), R(.6, .8)), R(.2, .7), 6, .16, (R(-5, 5), R(-5, 5), R(-5, 5)))
    for i in range(26): a, r = R(0, 6.3), R(.2, 2); s = strand((cos(a) * r, sin(a) * r, .36 + .34 * max(0, 2 - r)), R(0, 6), None, .9); drop(s, R(.55, .8), 5, .18)
    diya((-3.9, 2.8, 0), .8); diya((3.7, 3, 0), .7)
    return lambda t: (play(t), shoot(lerp(36, -22, t), lerp(38, 21, sm(t)), lerp(15.5, 11.8, sm(t)), (0, 0, lerp(.3, .55, t)), 62, lerp(2.4, 1.4, t), (0, -1.2, .6)))
def s_truffle():
    thali(2.5)
    for i, (x, y, a) in enumerate(ring(7, 1.5)): drop(truffle((x, y, .69), .64, (a, a, 0)), -.3)
    drop(truffle((0, 0, .69), .64), -.3)
    for i, (x, y, a) in enumerate(ring(3, .74, .4)): drop(truffle((x, y, 1.66), .64, (a, 1, a)), .03 + i * .1, 6)
    drop(truffle((0, 0, 2.66), .66, (1, 0, 1)), .42, 6)
    for i in range(60): a, r = R(0, 6.3), R(2.7, 4.8); drop(obj(random.choice([PISTA, CHIP[0], CHIP[1]]), None, (cos(a) * r, sin(a) * r, .09), (pi / 2, R(0, 6), R(0, 6)), R(.6, .8)), R(.25, .74), 6, .16, (R(-6, 6), R(-6, 6), R(-6, 6)))
    for o in S.objects:
        if o.data == PISTA: pass
    for o in S.objects:
        if o.data in CHIP and not o.parent: o.scale = (.13,) * 3; o.location.z = .05
    for d in drops:
        if d[0].data in CHIP: d[1].z = .05
    diya((-3.6, 3, 0), .8); diya((3.5, 3.3, 0), .7)
    return lambda t: (play(t), shoot(lerp(-26, 30, t), lerp(26, 14, sm(t)), lerp(13.5, 11, sm(t)), (0, 0, lerp(.9, 1.35, t)), 62, lerp(2.2, 1.5, t), (0, -1, 1)))
def s_box():
    bw, bd, bh, th = 6, 4.5, 1.15, .07
    def slab(w, d, h, loc, m, par=None, bev=.03):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((w, d, h, 1))); o.location = loc; o.data.materials.append(M[m]); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3; o.parent = par; return o
    slab(bw, bd, .08, (0, 0, .05), 'gold')
    for q in (-1, 1): slab(bw + th, th, bh, (0, q * bd / 2, bh / 2), 'card'); slab(th, bd, bh, (q * bw / 2, 0, bh / 2), 'card')
    for i in (1, 2, 3): slab(.035, bd - .1, .6, (-bw / 2 + i * bw / 4, 0, .36), 'gold', bev=.01)
    for i in (1, 2): slab(bw - .1, .035, .6, (0, -bd / 2 + i * bd / 3, .36), 'gold', bev=.01)
    k = [penda, katri, truffle, kesar]
    for j in range(3):
        for i in range(4):
            f = k[(i + j * 2 + (j == 1)) % 4]; x, y = -bw / 2 + (i + .5) * bw / 4, -bd / 2 + (j + .5) * bd / 3
            f((x, y, {penda: .36, katri: .26, truffle: .6, kesar: .4}[f]), {penda: .62, katri: .74, truffle: .5, kesar: .6}[f], (0, 0, .5 if f is katri else R(0, 6)))
    h = empty((0, bd / 2 + .03, bh + .01)); slab(bw + .2, bd + .2, .09, (0, -bd / 2 - .03, .05), 'card', h); slab(bw - .1, bd - .1, .02, (0, -bd / 2 - .03, -.005), 'gold', h)
    # gold foil on the lid: frame and the wordmark
    for q in (-1, 1): slab(bw - .5, .03, .012, (0, -bd / 2 - .03 + q * (bd / 2 - .28), .098), 'foil', h, .003); slab(.03, bd - .53, .012, (q * (bw / 2 - .25), -bd / 2 - .03, .098), 'foil', h, .003)
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logo-outline.svg') ):
        bpy.ops.import_curve.svg(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logo-outline.svg') ); cs = [o for o in S.objects if o.type == 'CURVE' and o.data.name.startswith(('path', 'Curve', 'mark'))]
        pts = [o.matrix_world @ Vector(c) for o in cs for c in o.bound_box]; lo = Vector((min(p.x for p in pts), min(p.y for p in pts), 0)); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), 0)); s = 3.4 / (hi.x - lo.x); mid = (lo + hi) / 2
        g = empty((0, -bd / 2 - .03, .098), (0, 0, 0), s, h)
        for o in cs: o.data.materials.clear(); o.data.materials.append(M['foil']); o.data.extrude = .004 / s; mw = o.matrix_world.copy(); o.parent = g; o.location = mw.translation - mid
    diya((-4.4, 2.6, 0), .9); diya((4.6, 1.8, 0), .8); marigold((-4.1, -1.3, .05), .7, (.1, .1, 0)); marigold((4.1, -1.5, .05), .6, (.1, -.1, 1)); scatter(RP, None, 14, 3.9, 5.6, .8, .05); scatter(PISTA, 'pista', 8, 3.9, 5.4, .7)
    def f(t):
        h.rotation_euler.x = -math.radians(112) * sm((t - .16) / .62)
        shoot(lerp(-40, -14, sm(t)), lerp(27, 41, sm(t)), lerp(17.5, 15.8, sm(t)), (0, lerp(0, .2, t), .5), 62, 2.6, (0, -1, .9))
    return f
pose = dict(thali=s_thali, penda=s_penda, katri=s_katri, truffle=s_truffle, box=s_box)[SCENE]()

print('BUILT', time.process_time(), flush=True)
S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 4; c.min_light_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = W, H; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4))
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Punchy'; S.view_settings.exposure = float(os.environ.get('EV', .6))
S.render.image_settings.file_format = 'PNG'
fr = range(N) if FR == 'all' else [int(x) for x in FR.split(',')]
for i in fr:
    p = f'{OUT}/{SCENE}-{i:02d}.png'
    if FR == 'all' and os.path.exists(p): continue
    t0 = time.time(); pose(i / (N - 1))
    for k, L in enumerate(FL): L.energy = L.energy
    S.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', p, round(time.time() - t0, 1), flush=True)
