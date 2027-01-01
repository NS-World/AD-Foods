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

# ---------- studio: the page supplies the background, so scenes are rendered on transparency with a shadow ----------
M['clay'] = mat('clay', (.36, .12, .045), .75, var=(.46, .17, .07), scale=3, bump=.02, bscale=12)
M['cream'] = mat('cream', (.95, .62, .5), .22, sss=.4, sssr=(1, .5, .35), var=(.97, .7, .58), scale=1.2, coat=.35)
M['chena'] = mat('chena', (.95, .84, .7), .4, sss=.4, var=(.96, .72, .68), scale=3, bump=.02, bscale=7)
M['carton'] = mat('carton', (.9, .8, .62), .62, var=(.92, .83, .66), scale=30, bump=.0015, bscale=60)
M['inlay'] = mat('inlay', (.8, .5, .16), .3, 1, rvar=.05)
BACK = dict(thali=(.17, .006, .012), penda=(.88, .37, .011), katri=(.004, .09, .13), truffle=(.11, .21, .018), gulkand=(.87, .37, .43), box=(.007, .05, .145), trip=(.9, .6, .2), decor=(.5, .2, .1))[SCENE]
bpy.ops.mesh.primitive_plane_add(size=200); fl = bpy.context.object; fl.is_shadow_catcher = True
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wn, wl = wd.node_tree.nodes, wd.node_tree.links
# the room: soft cream ceiling, page colour around and below, so that metal picks up the page colour
wt = wn.new('ShaderNodeTexCoord'); ws = wn.new('ShaderNodeSeparateXYZ'); wr = wn.new('ShaderNodeValToRGB'); wl.new(wt.outputs['Generated'], ws.inputs[0]); wl.new(ws.outputs['Z'], wr.inputs['Fac']); wl.new(wr.outputs[0], wn['Background'].inputs[0])
e = wr.color_ramp.elements; e[0].position = .05; e[0].color = (*[.25 * c + .03 for c in BACK], 1); e[1].position = .75; e[1].color = (1, .9, .78, 1)
wn['Background'].inputs[1].default_value = float(os.environ.get('WL', .42))
def area(loc, tgt, size, en, c=(1, 1, 1), sy=None):
    L = bpy.data.lights.new('a', 'AREA'); L.energy = en; L.color = c; L.size = size
    if sy: L.shape = 'RECTANGLE'; L.size_y = sy
    o = bpy.data.objects.new('a', L); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
if SCENE != 'trip': area((-6, -4, 10), (0, 0, .5), 2.6, 1900, (1, .93, .82)); area((7, 3, 5), (0, 0, .8), 1.5, 700, (1, .84, .62), 5); area((-4, 8, 6), (0, 0, 1), 4, 700, (1, .9, .8))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co
def shoot(az, el, d, tgt, lens, f=None, focus=None):
    az, el = math.radians(az), math.radians(el); t = Vector(tgt); co.location = t + Vector((sin(az) * cos(el), -cos(az) * cos(el), sin(el))) * d
    co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens
    if f: cam.dof.use_dof = True; cam.dof.aperture_fstop = f / 10; cam.dof.focus_distance = (Vector(focus or tgt) - co.location).length
ring = lambda n, r, a0=0: [(cos(a0 + i / n * 2 * pi) * r, sin(a0 + i / n * 2 * pi) * r, a0 + i / n * 2 * pi) for i in range(n)]
def nutty(loc, s=1, rot=(0, 0, 0), parent=None):
    o = truffle(loc, s, rot, parent, 300); o.scale = (s * 1.25, s * .78, s * .74); return o
one = lambda mesh, m: obj(mesh, m)

# ---------- plates: u runs from -0.42 (sweets arrive) through 0 (settled) to 0.9 (they fly apart) ----------
parts = []; turn = empty()
def put(o, d=None, far=1, loose=False):
    o.parent = turn; x, y, z = o.location; v = Vector((x, y, 0)); v = (v.normalized() if v.length > .01 else Vector((0, 0, 0))) * R(1, 2.4) * far; v.z = R(.8, 2.6) * far
    base = d == 0; v = Vector((0, 0, .6)) if base else v
    parts.append((o, o.location.copy(), o.rotation_euler.copy(), o.scale.copy(), v, [0, 0, 0] if base else [R(-3, 3) for _ in '123'], R(0, .6) if d is None else d, loose, R(0, 6))); return o
def floating(items):
    k = 0; n = sum(i[2] for i in items)
    for mesh, m, c, s in items:
        for _ in range(c):
            a = k * 2.4 + R(-.3, .3); k += 1; r = R(2.5, 3.9); put(obj(mesh, m, (cos(a) * r, sin(a) * r * .8, R(.9, 3.7)), (R(0, 6), R(0, 6), R(0, 6)), s * R(.85, 1.2)), loose=True)
def plates(u, last=False):
    enter = cl((u + .42) / (.9 if last else .42)); leave = 0 if last else cl((u - .45) / .45); x = leave * leave; turn.rotation_euler.z = -.35 + u * .9
    for o, L, Ro, Sc, v, sp, d, loose, ph in parts:
        e = 1 - (1 - cl(enter * 1.6 - d)) ** 3; w = (1 - e) * .8 + x * 1.2; f = u * 1.3 if loose else 0
        o.location = L + v * x * 1.5 + Vector((0, 0, 6.5 * (1 - e) + (sin(u * 4 + ph) * .13 if loose else 0))); o.rotation_euler = [Ro[i] + sp[i] * (w + f * .4) for i in range(3)]
        o.scale = Sc * max(.001, min(1, e * 3) * (1 - cl((leave - .5) / .5)))
    shoot(0, 25, 15.4, (0, 0, 1.45), 62, 3.2, (0, -1, .9)); return enter
def s_thali():
    put(thali(3.1), 0, .2)
    for i, (x, y, a) in enumerate(ring(10, 2.08, .3)): put([lambda: penda((x, y, .32), .57), lambda: truffle((x, y, .6), .53, (a, 1, 0), n=300), lambda: kesar((x, y, .35), .55, (0, 0, a)), lambda: nutty((x, y, .5), .5, (0, 0, a))][i % 4]())
    for x, y, a in ring(6, .8): put(katri((x, y, .2), .74, (0, 0, a)))
    for x, y, a in ring(4, .5, .5): put(katri((x, y, .46), .74, (.03, .04, a)))
    put(katri((0, 0, .72), .74, (0, 0, .5)), .6)
    put(marigold((-3.2, -2, .08), .75, (.1, .1, 0))); put(marigold((3.3, -1.7, .08), .62, (-.1, .1, 1)))
    floating([(ALMOND, 'almond', 5, .6), (CASHEW, 'cashew', 4, .6), (PISTA, 'pista', 7, .75), (RP, None, 7, .7)]); return plates
def s_penda():
    put(thali(2.4), 0, .2)
    for x, y, a in ring(6, 1.32, .5): put(penda((x, y, .4), .72, (0, 0, a)))
    for i, (x, y, z, t) in enumerate([(0, .05, 1.0, .06), (.1, 0, 1.78, -.16), (-.1, .05, 2.62, .24)]): put(penda((x, y, z), .84 - i * .04, (t, t * .7, i * 2)), .35 + i * .12)
    floating([(PISTA, 'pista', 14, .85), (ALMOND, 'almond', 4, .55), (RP, None, 4, .6)]); return plates
def s_katri():
    put(thali(2.8), 0, .2); z = .2
    for c, r in ((9, 1.7), (7, 1.16), (5, .68)):
        for x, y, a in ring(c, r, c * .2): put(katri((x, y, z), .86, (0, .1, a)))
        z += .32
    put(katri((0, 0, z + .03), .86, (0, 0, .5)), .6); put(katri((.15, -.1, z + 1.1), .86, (.75, .35, .6)), .6, 1, True)
    floating([(CASHEW, 'cashew', 13, .8), (ALMOND, 'almond', 3, .55)])
    for i in range(8): a = i * 2.4; s = strand((cos(a) * 2.6, sin(a) * 2, R(1, 3)), a, None, 1.4); put(s, loose=True)
    return plates
def s_truffle():
    put(thali(2.4), 0, .2)
    for x, y, a in ring(6, 1.35): put(truffle((x, y, .7), .68, (a, a, 0)))
    for x, y, a in ring(3, .66, .4): put(truffle((x, y, 1.66), .68, (a, 1, a)))
    put(truffle((0, 0, 2.62), .7, (1, 0, 1)), .6, 1)
    floating([(PISTA, 'pista', 18, .9), (ALMOND, 'almond', 3, .55)]); return plates
def s_gulkand():
    o = obj(lathe('bowl', [(0, .12), (1.1, .14), (1.85, .7), (2.1, 1.5), (2.0, 2.05), (2.12, 2.2), (2.24, 2.12), (2.24, 1.5), (1.98, .55), (1.25, .02), (1.1, -.01), (0, -.01)]), 'clay'); put(o, 0, .2)
    top = ico('top', 6, lambda v: Vector((v.x, v.y, v.z * .05 + .012 * noise.noise(Vector((v.x * 3, v.y * 3, 2)))))); liq = obj(top, 'cream', parent=turn)
    st = ico('stream', 5, lambda v: Vector((v.x * .2 * (1 + .25 * noise.noise(Vector((0, 0, v.z * 5)))) + .05 * sin(v.z * 5), v.y * .2, v.z)) if abs(v.z) < .97 else Vector((v.x * .2, v.y * .2, v.z))); pour = obj(st, 'cream', parent=turn); T = []
    for i in range(7): a = i * 2.4 + .6; r = .45 + 1.0 * math.sqrt(i / 7); q = obj(BALL, 'chena', (cos(a) * r, sin(a) * r, 0), (0, 0, a), .36, turn); q.scale = (.38, .38, .26); T.append((q, .0, .68))
    for i in range(34):
        a = i * 2.4; r = .2 + 1.45 * math.sqrt(i / 34); k = i % 3; q = obj([RP, PISTA, SLIVER][k], [None, 'pista', None][k], (cos(a) * r, sin(a) * r, 0), (0, R(-.1, .2), R(0, 6)) if k == 0 else (pi / 2, R(-.2, .2), R(0, 6)), [.72, .55, .55][k], turn); T.append((q, .07, R(.72, .88)))
    floating([(RP, None, 16, .9), (PISTA, 'pista', 7, .8), (ALMOND, 'almond', 3, .55)])
    def f(u):
        e = plates(u, True); lv = .4 + 1.35 * sm(e); liq.location.z = lv; liq.scale = [1.2 + .8 * sm(e * 1.5)] * 2 + [1]; liq.hide_render = e < .28
        th = sm((e - .25) * 6); pour.hide_render = th < .02; pour.location = (-.55, .35, lv + 4.5); pour.scale = (max(.01, th), max(.01, th), 4.5)
        for q, h, at in T: k = 1 - (1 - cl((e - at) * 8)) ** 3; q.hide_render = k <= 0; q.location.z = lv + h + 3 * (1 - k)
    return f
# ---------- the gift box ----------
bw, bd, bh = 6.2, 4.7, 1.05
def slab(w, d, h, loc, m, par=None, bev=.03):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((w, d, h, 1))); o.location = loc; o.data.materials.append(M[m]); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3; o.parent = par; return o
KIND = {'penda': (penda, .36, .64), 'kesar': (kesar, .4, .64), 'katri': (katri, .27, .74), 'truffle': (truffle, .62, .52), 'nutty': (nutty, .5, .5)}
def s_box():   # frames 0-23: the lid opens. 24-28: every slot holds one kind. 29-33: the same sweets alone, for the drop.
    B = []
    B.append(slab(bw, bd, .1, (0, 0, .05), 'inlay'))
    for q in (-1, 1): B.append(slab(bw + .1, .1, bh, (0, q * bd / 2, bh / 2), 'carton')); B.append(slab(.1, bd, bh, (q * bw / 2, 0, bh / 2), 'carton'))
    for i in (1, 2, 3): B.append(slab(.045, bd - .1, .62, (-bw / 2 + i * bw / 4, 0, .36), 'inlay', bev=.01))
    for i in (1, 2): B.append(slab(bw - .1, .045, .62, (0, -bd / 2 + i * bd / 3, .36), 'inlay', bev=.01))
    h = empty((0, bd / 2, bh + .01)); B.append(slab(bw + .14, bd + .14, .12, (0, -bd / 2, .06), 'carton', h)); B.append(slab(bw - .1, bd - .1, .02, (0, -bd / 2, -.006), 'inlay', h))
    bpy.ops.mesh.primitive_plane_add(size=1); a = bpy.context.object; a.scale = (bw, bd, 1); a.location = (0, -bd / 2, .1215); a.parent = h; m = mat('art', (1, 1, 1), .55); t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(HERE + '/lid.png'); m.node_tree.links.new(t.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); a.data.materials.append(m); B.append(a)
    sets = []
    for name, (f, lift, s) in KIND.items():
        c = []
        for i in range(12):
            o = f((-bw / 2 + (i % 4 + .5) * bw / 4, bd / 2 - (i // 4 + .5) * bd / 3, lift), s, (0, 0, .5 if name == 'katri' else .3 if name == 'nutty' else i * 1.7)); c += [o, *o.children_recursive]
        sets.append(c)
    def f(i):
        op = 1 if i > 23 else i / 23; h.rotation_euler.x = -math.radians(110) * sm(op); shoot(lerp(-44, -20, sm(op)), 44, 25.5, (.1, .3, 1.75), 62)
        for k, c in enumerate(sets):
            for o in c: o.hide_render = not (i > 23 and (i - 24) % 5 == k)
        for o in B: o.hide_render = i > 28
        fl.hide_render = i > 28
    return f
if SCENE == 'trip': exec(open(HERE + '/trip.py').read())
def s_decor():   # 0 marigold, 1 diya, 2 rose petal: small pictures for the festival look
    fl.hide_render = True; k = [marigold((0, 0, 0), 1.0), diya((0, 0, 0), .8), obj(RP, None, (0, -.3, .1), (.5, 0, .3), 1.3)]
    def f(i):
        for j, o in enumerate(k):
            for q in [o, *o.children_recursive]: q.hide_render = i != j
        shoot(0, [84, 24, 62][i], 12, [(0, 0, .1), (.05, 0, .42), (0, 0, .15)][i], [225, 290, 330][i])
    return f
pose = dict(decor=s_decor, thali=s_thali, penda=s_penda, katri=s_katri, truffle=s_truffle, gulkand=s_gulkand, box=s_box).get(SCENE, lambda: s_trip())()
print('BUILT', time.process_time(), flush=True)
S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 4; c.min_light_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
S.render.film_transparent = True; S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = W, H; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('TH', 4))
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Punchy'; S.view_settings.exposure = .55 if SCENE == 'trip' else .25
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'
fr = range(N) if FR == 'all' else [int(x) for x in FR.split(',')]
for i in fr:
    p = f'{OUT}/{SCENE}-{i:02d}.png'
    if FR == 'all' and os.path.exists(p): continue
    t0 = time.time(); pose(i if SCENE in ('box', 'trip', 'decor') else lerp(-.42, .55 if SCENE == 'gulkand' else .9, i / (N - 1)))
    for k, L in enumerate(FL): L.energy = L.energy
    S.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', p, round(time.time() - t0, 1), flush=True)
