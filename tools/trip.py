# The journey from village to shop, as a miniature model. Geometry comes from trip.glb.
# Renders: 0 = the whole model, 1 = the milk tanker alone with its shadow, 2 = things that stand in front of the road.
def s_trip():
    bpy.ops.import_scene.gltf(filepath=HERE + '/trip.glb')
    meshes = [o for o in S.objects if o.type == 'MESH' and o is not fl and o.data.materials and o.data.materials[0].name.startswith('#')]
    lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else .002 for i in (0, 2, 4))
    KEY = {o.name: o.data.materials[0].name.split('.')[0] for o in meshes}; key = lambda o: KEY[o.name]
    made = {}
    def alive(o):
        try: o.name; return True
        except ReferenceError: return False
    def new(k):
        h = k[1:7]; c = lin(h); dark = tuple(x * .68 for x in c)
        if k.endswith('_sign'): 
            m = mat(k, (1, 1, 1), .5); n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(HERE + '/sign.png'); p = n['Principled BSDF']; uv = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, -1, 1); mp.inputs['Location'].default_value = (0, 1, 0); m.node_tree.links.new(uv.outputs['UV'], mp.inputs[0]); m.node_tree.links.new(mp.outputs[0], t.inputs[0]); m.node_tree.links.new(t.outputs[0], p.inputs['Base Color']); m.node_tree.links.new(t.outputs[1], p.inputs['Alpha']); return m
        if '_glow' in k or h in ('ff8a1c', 'ffc23d'): return emis((1, .42, .12), 1.5 if '_glow' in k else 7)
        if '_clear' in k and h != 'ffffff': m = mat(k, (.9, .97, 1), .03); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .22; return m
        if '_metal' in k: return mat(k, (.72, .74, .76) if h == 'dfe6ea' else c, .28, 1, rvar=.1, bump=.004, bscale=5)
        if h in ('9c5a33', '7f4526'): return mat(k, (.16, .07, .03), .95, var=(.34, .17, .08), scale=3, flake=(.45, .3, .18), bump=.12, bscale=5)
        if h == '5b4a4a': return mat(k, (.05, .047, .048), .85, var=(.085, .08, .08), scale=1.5, bump=.02, bscale=40)
        if h in ('8cb84a',): return mat(k, (.07, .14, .02), .9, var=(.13, .2, .035), scale=2, bump=.05, bscale=10)
        if h == 'e3b64c': return mat(k, (.5, .3, .07), .9, var=(.72, .47, .14), scale=8, bump=.08, bscale=18)
        if h in ('ffffff', 'fff3df', 'f3dcb4', 'f6e6cf'): return mat(k, c, .8, var=tuple(x * .86 for x in c), scale=1.4, bump=.012, bscale=14)
        if h in ('a9d3d6', 'f0c987', 'e9a9a4'): return mat(k, c, .8, var=dark, scale=1.1, bump=.02, bscale=8)
        if h in ('8a4a2b', 'a66a3a', '6b3a24', 'd98a4a'): return mat(k, c, .6, var=dark, scale=5, bump=.02, bscale=9)
        if h in ('b3152b', '74101d', '9a1b2a', '7c1020'): return mat(k, c, .38, var=dark, scale=.7, coat=.3, bump=.004, bscale=20)
        return mat(k, c, .55, var=dark, scale=3, bump=.008, bscale=14)
    def world_join(obs, name):
        V, F = [], []
        for o in obs:
            n = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[i + n for i in p.vertices] for p in o.data.polygons]
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); return me
    def melt(obs, name, size, soft, m):
        o = obj(world_join(obs, name), None); o.data.materials.append(m); md = o.modifiers.new('w', 'WELD'); md.merge_threshold = .002
        r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = size; r.use_smooth_shade = True; k = o.modifiers.new('s', 'SMOOTH'); k.iterations = soft; k.factor = .5
        for q in obs: bpy.data.objects.remove(q)
        return o
    bpy.context.view_layer.update()
    groups = {}
    for o in meshes: groups.setdefault(o.parent, []).append(o)
    front, gone = [], set()
    # cows: soft bodies with patches
    for g, ms in list(groups.items()):
        if not g: continue
        ks = [key(o)[1:7] for o in ms]
        if any(key(o)[1:7] == '26130f' for o in ms) and g.parent in groups:
            body = groups[g.parent]; al = body + ms; skin = key(body[0]); gone.update(al); spot = {'#fff6ea': (.16, .05, .02), '#b8683a': (.62, .42, .27), '#4a2e27': (.75, .62, .48)}[skin[:7]]
            c = lin(skin[1:7]); m = mat('cow' + skin, c, .8, scale=1.7, var=spot, bump=.01, bscale=40, sheen=.3)
            rp = [n for n in m.node_tree.nodes if n.type == 'VALTORGB'][0]; rp.color_ramp.elements[0].position = .53; rp.color_ramp.elements[1].position = .56
            sk = [o for o in al if key(o) == skin]; low = (sum((o.matrix_world.translation.y for o in sk)) / len(sk)) < -2.2; cow = melt(sk, 'cow', .025, 9, m)
            if low: front.append(cow)
            for o in al:
                if not alive(o): continue
                h = key(o)[1:7]
                if o.type == 'MESH' and len(o.data.vertices) < 1500 and max(o.dimensions) > .28 and h in ('8a4a2b', 'f2e2cf') and abs(o.dimensions.x - o.dimensions.y) < .2: bpy.data.objects.remove(o); continue
                o.data.materials[0] = made.setdefault(key(o), None) or new(key(o)); 
                if low: front.append(o)
    # trees: a trunk and a few thousand leaves
    leafm = [mat('leaf%d' % i, c, .55, sss=.35, sssr=(.3, .8, .1), var=v, scale=9) for i, (c, v) in enumerate([((.05, .13, .018), (.1, .2, .03)), ((.09, .2, .03), (.16, .28, .05)), ((.035, .1, .016), (.07, .15, .025))])]
    def leaves(obs, count, size):
        V, F = [], []
        for o in obs:
            c = o.matrix_world.translation.copy(); r = max(o.dimensions) / 2
            for i in range(int(count * r * r * 4)):
                d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized(); p = c + d * r * R(.72, 1.12) * (1 + .18 * noise.noise(d * 3 + c)); q = Euler((R(-.9, .9), R(-.9, .9), R(0, 6))).to_matrix() @ d.to_track_quat('Z', 'Y').to_matrix(); s = size * R(.7, 1.3); n = len(V)
                V += [p + q @ Vector(t) * s for t in ((0, -1, 0), (.45, 0, .12), (0, 1, 0), (-.45, 0, .12))]; F.append((n, n + 1, n + 2, n + 3))
        me = bpy.data.meshes.new('leaves'); me.from_pydata(V, [], F); return me
    for g, ms in groups.items():
        if not all(alive(o) for o in ms) or any(o in gone for o in ms): continue
        balls = [o for o in ms if key(o)[1:7] in ('4f8f3a', '67a845', '3f7d35')]
        if balls:
            low = balls[0].matrix_world.translation.y < -2.2; out = []
            for i, o in enumerate(balls): l = obj(leaves([o], 1500, .05), None); l.data.materials.append(leafm[i % 3]); out.append(l); o.scale *= .8; o.data = o.data.copy(); o.data.materials[0] = leafm[2]
            if low: front.extend(out + ms)
    clouds = [ms for g, ms in groups.items() if g and len(ms) == 3 and all(alive(o) for o in ms) and all(key(o) == '#ffffff' for o in ms) and ms[0].matrix_world.translation.z > 3.5]
    cot = mat('cotton', (.95, .93, .9), 1, sss=.5, sssr=(1, .9, .8), bump=.06, bscale=6)
    for ms in clouds:
        gone.update(ms); o = melt(ms, 'cloud', .06, 4, cot); d = o.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('n', 'CLOUDS'); t.noise_scale = .28; t.noise_depth = 4; d.texture = t; d.strength = .32; d.texture_coords = 'GLOBAL'; o.visible_shadow = False
    for o in meshes:
        if not alive(o) or o in gone: continue
        k = key(o)
        if k[1:7] in ('4f8f3a', '67a845', '3f7d35'): continue
        if k == '#ffffff_clear': o.hide_render = True; gone.add(o); continue
        made[k] = made.get(k) or new(k); o.data.materials[0] = made[k]
        if k[1:7] == 'e3b64c' and o.matrix_world.translation.y < -2.2: front.append(o)
    # grass on the village, short and uneven, and taller rows in the field
    def blades(n, area_, h, w, m, ok=lambda x, y: True):
        V, F = [], []
        while len(F) < n:
            x, y = R(area_[0], area_[1]), R(area_[2], area_[3])
            if not ok(x, y) : n -= .3; continue
            a = R(0, pi); hh = h * R(.5, 1.3) * (.7 + .7 * (noise.noise(Vector((x, y, 0)) * 1.3) + .5)); dx, dy = cos(a) * w, sin(a) * w; lx, ly = R(-.5, .5) * hh, R(-.5, .5) * hh; k = len(V)
            V += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + lx, y + ly, hh)]; F.append((k, k + 1, k + 2))
        me = bpy.data.meshes.new('grass'); me.from_pydata(V, [], F); o = obj(me, None); me.materials.append(m); return o
    gm = mat('blade', (.09, .2, .02), .6, var=(.2, .32, .05), scale=.9); gm2 = mat('blade2', (.16, .3, .03), .6, var=(.32, .42, .07), scale=2)
    off = lambda x, y: abs(y + 1.75) > .6 and not (1 < x < 2.8 and 1.2 < y < 2.8)
    blades(26000, (-3.55, 3.55, -3.55, 3.55), .11, .012, gm, off)
    for i in range(5): blades(1300, (-3.25, -.95, 2.9 - i * .42, 3.1 - i * .42), .24, .014, gm2)
    truck = next(o for o in S.objects if o.name.startswith('truck')); truck.location.x = 0; tk = {o for o in truck.children_recursive}
    fl.location.z = -1.9; road = fl.copy(); S.collection.objects.link(road); road.location.z = .065
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = 6.5; S.view_settings.exposure = .55; L.color = (1, .9, .74); L.angle = .03; so = bpy.data.objects.new('sun', L); S.collection.objects.link(so); so.rotation_euler = (Vector((0, 0, 0)) - Vector((-9, -10, 18))).to_track_quat('-Z', 'Y').to_euler()
    cam.type = 'ORTHO'; every = [o for o in S.objects if o.type == 'MESH' and o not in (fl, road)]; hid = {o for o in every if o.hide_render}
    def f(i):
        # screen right is (cos 30.6, sin 30.6); the model is centred half way along the road
        shoot(30.6, 34, 60, (0 if i == 1 else 13.5, 0 if i != 1 else -1.75, .7 if i == 1 else 1.2), 50); cam.ortho_scale = 5 if i == 1 else 37
        for o in every: o.hide_render = o in hid or (o in tk) != (i == 1) or (i == 2 and o not in front)
        fl.hide_render = i != 0; road.hide_render = i != 1
    return f
