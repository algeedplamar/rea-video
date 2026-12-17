"""toon_kit: building blocks for the 3D toon dollhouse look in Blender (bpy).

Import it from a build script that runs inside Blender's Python:
    python3 build.py            (with the pip `bpy` module)
    blender -b -P build.py      (with a Blender install)

It gives you:
  - setup_render(): fast CPU Cycles + Freestyle ink outlines + Standard colour
  - toon(): flat cel material with one hard shadow step; wood(), rings(), stripes(), tiles()
  - box(), ball(), cyl(), disc(), tube(): outlined primitives
  - dollhouse(): slab, tiled ground, floor and cut-away walls with doorways
  - cat(), person(): simple rigged-by-hierarchy characters with pose helpers
  - Camera: a single camera with key(t, loc, target) for one continuous move
  - render_frames(): renders the frame range to PNGs
Sizes are in metres; z is up; the open front of the dollhouse faces -y.
"""
import math

import bpy

FPS = 30
INK = (0.006, 0.003, 0.002)
LIGHT_DIR = (-0.35, -0.55, 0.76)     # the direction the cel step is lit from


def srgb(hexc):
    h = hexc.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


# ---------------------------------------------------------------- scene / render
def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in ('ink', 'noline'):
        col = bpy.data.collections.new(c)
        bpy.context.scene.collection.children.link(col)
    return bpy.context.scene


def setup_render(scene, width=720, height=1280, samples=3, line_px=2.6):
    scene.render.engine = 'CYCLES'
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_denoising = False
    cy.use_adaptive_sampling = False
    cy.max_bounces = 0
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.fps = FPS
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.film_transparent = False
    world = bpy.data.worlds.new('w')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = srgb('#E3DED6')
    scene.world = world
    # ink outlines
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = 'ABSOLUTE'
    fs = scene.view_layers[0].freestyle_settings
    fs.crease_angle = math.radians(140)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
    ls.select_by_collection = True
    ls.collection = bpy.data.collections['noline']
    ls.collection_negation = 'EXCLUSIVE'
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_external_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new('ink')
    ls.linestyle.color = INK[:3]
    ls.linestyle.thickness = line_px * width / 720
    ls.linestyle.caps = 'ROUND'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    return scene


# ---------------------------------------------------------------- materials
_mats = {}


def _cel(nt, colour_socket_or_value, shade=0.86):
    """Return a node output: colour with one hard shadow step from LIGHT_DIR."""
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = LIGHT_DIR
    nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (shade, shade, shade, 1)
    ramp.color_ramp.elements[1].position = 0.05
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(dot.outputs['Value'], ramp.inputs['Fac'])
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    if isinstance(colour_socket_or_value, tuple):
        mul.inputs['A'].default_value = colour_socket_or_value
    else:
        nt.links.new(colour_socket_or_value, mul.inputs['A'])
    nt.links.new(ramp.outputs['Color'], mul.inputs['B'])
    return mul.outputs['Result']


def _finish(m, nt, colour_out):
    em = nt.nodes.new('ShaderNodeEmission')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(colour_out, em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    m.diffuse_color = em.inputs['Color'].default_value
    return m


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def toon(hexc, shade=0.86):
    key = ('toon', hexc, shade)
    if key not in _mats:
        m, nt = _new(f'toon_{hexc}')
        _mats[key] = _finish(m, nt, _cel(nt, srgb(hexc), shade))
    return _mats[key]


def _lines(nt, base, line, tex, thresh):
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = srgb(line)
    ramp.color_ramp.elements[1].position = thresh
    ramp.color_ramp.elements[1].color = srgb(base)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    return ramp.outputs['Color']


def wood(base='#DEBF94', grain='#B98F62', seam='#A9825A', plank=0.2, length=1.4, scale=5.0):
    """Wood floor: plank seams plus wavy hand-drawn grain lines, flat colours."""
    m, nt = _new('wood')
    coord = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'X'
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 2.5
    w.inputs['Detail'].default_value = 0.0
    w.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(coord.outputs['Object'], w.inputs['Vector'])
    grain_col = _lines(nt, base, grain, w, 0.035)
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.offset = 0.5
    br.offset_frequency = 1
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = length
    br.inputs['Row Height'].default_value = plank
    br.inputs['Mortar Size'].default_value = 0.006
    br.inputs['Mortar Smooth'].default_value = 0.0
    br.inputs['Mortar'].default_value = srgb(seam)
    nt.links.new(grain_col, br.inputs['Color1'])
    nt.links.new(grain_col, br.inputs['Color2'])
    rot = nt.nodes.new('ShaderNodeMapping')
    rot.inputs['Rotation'].default_value = (0, 0, math.pi / 2)      # planks run along y, into the room
    nt.links.new(coord.outputs['Object'], rot.inputs['Vector'])
    nt.links.new(rot.outputs['Vector'], br.inputs['Vector'])
    return _finish(m, nt, _cel(nt, br.outputs['Color']))


def rings(base='#EAE0CC', line='#B9A685', scale=1.1):
    """Round rug with ring lines (use on a disc)."""
    m, nt = _new('rug')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'RINGS'
    w.rings_direction = 'SPHERICAL'
    w.inputs['Scale'].default_value = scale
    coord = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(coord.outputs['Object'], w.inputs['Vector'])
    return _finish(m, nt, _cel(nt, _lines(nt, base, line, w, 0.03)))


def stripes(base='#F08A3C', stripe='#C9611F', scale=6.0):
    """Tabby stripes across the body."""
    m, nt = _new(f'stripes_{base}')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'X'
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 1.5
    coord = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(coord.outputs['Object'], w.inputs['Vector'])
    return _finish(m, nt, _cel(nt, _lines(nt, base, stripe, w, 0.18)))


def tiles(base='#E3DED6', grout='#CFC8BD', size=1.2):
    m, nt = _new('tiles')
    b = nt.nodes.new('ShaderNodeTexBrick')
    b.offset = 0.0
    b.inputs['Color1'].default_value = srgb(base)
    b.inputs['Color2'].default_value = srgb(base)
    b.inputs['Mortar'].default_value = srgb(grout)
    b.inputs['Scale'].default_value = 1 / size
    b.inputs['Mortar Size'].default_value = 0.012
    b.inputs['Row Height'].default_value = 1.0
    b.inputs['Brick Width'].default_value = 1.0
    return _finish(m, nt, b.outputs['Color'])


def shadow_mat(alpha=0.16):
    if 'shadow' not in _mats:
        m, nt = _new('shadow')
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs['Fac'].default_value = alpha
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = srgb('#5A3A20')
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
        _mats['shadow'] = m
    return _mats['shadow']


# ---------------------------------------------------------------- primitives
def _place(ob, mat, parent, line=True):
    if isinstance(mat, str):
        mat = toon(mat)
    ob.data.materials.append(mat)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    bpy.data.collections['ink' if line else 'noline'].objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def box(loc, size, mat, parent=None, rot=(0, 0, 0), bevel=0.0, line=True):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    ob = bpy.context.object
    ob.scale = [s / 2 for s in size]
    if bevel:
        bpy.ops.object.transform_apply(scale=True)
        mod = ob.modifiers.new('bev', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        bpy.ops.object.shade_smooth()
    return _place(ob, mat, parent, line)


def ball(loc, radius, mat, parent=None, scale=(1, 1, 1), line=True):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=radius, segments=32, ring_count=16)
    ob = bpy.context.object
    ob.scale = scale
    bpy.ops.object.shade_smooth()
    return _place(ob, mat, parent, line)


def cyl(loc, radius, depth, mat, parent=None, rot=(0, 0, 0), verts=32, line=True):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, radius=radius, depth=depth, rotation=rot, vertices=verts)
    ob = bpy.context.object
    bpy.ops.object.shade_smooth()
    return _place(ob, mat, parent, line)


def disc(loc, radius, mat, parent=None, height=0.01, line=True):
    return cyl(loc, radius, height, mat, parent, verts=64, line=line)


def contact_shadow(loc, rx, ry, parent=None):
    ob = disc((loc[0], loc[1], 0.004), 1.0, shadow_mat(), parent, height=0.002, line=False)
    ob.scale = (rx, ry, 1)
    return ob


def tube(points, radius, mat, parent=None):
    """A smooth tube through points (tails, handles)."""
    cu = bpy.data.curves.new('tube', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new('tube', cu)
    bpy.context.scene.collection.objects.link(ob)
    return _place(ob, mat if not isinstance(mat, str) else toon(mat), parent)


def empty(name, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, None)
    bpy.data.collections['noline'].objects.link(ob)
    ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob


# ---------------------------------------------------------------- set
def dollhouse(x0=-4.0, x1=4.0, y0=-3.0, y1=3.0, wall_h=2.6, t=0.12, floor_mat=None):
    """Slab over tiled ground, a wood floor, and the back + left walls (front and right open)."""
    ground = box((0, 0, -0.32), (80, 80, 0.1), tiles(), line=False)
    box(((x0 + x1) / 2, (y0 + y1) / 2, -0.14), (x1 - x0, y1 - y0, 0.28), '#8A847D')
    box(((x0 + x1) / 2, (y0 + y1) / 2, -0.005), (x1 - x0, y1 - y0, 0.01), floor_mat or wood(), line=False)
    return ground


def wall(a, b, h, colour, t=0.12, doors=(), base_h=0.12):
    """Straight wall from a=(x,y) to b=(x,y). doors: list of (offset_from_a, width, height)."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    ang = math.atan2(by - ay, bx - ax)
    ux, uy = (bx - ax) / length, (by - ay) / length
    cuts = sorted(doors)
    segs, pos = [], 0.0
    for off, w, dh in cuts:
        segs.append((pos, off, 0, h))
        segs.append((off, off + w, dh, h))      # lintel
        pos = off + w
    segs.append((pos, length, 0, h))
    for s0, s1, z0, z1 in segs:
        if s1 - s0 < 1e-3 or z1 - z0 < 1e-3:
            continue
        mid = (s0 + s1) / 2
        box((ax + ux * mid, ay + uy * mid, (z0 + z1) / 2), (s1 - s0, t, z1 - z0), colour, rot=(0, 0, ang))
        if z0 == 0:
            box((ax + ux * mid, ay + uy * mid, base_h / 2), (s1 - s0, t + 0.03, base_h), '#F6F3EF', rot=(0, 0, ang))


# ---------------------------------------------------------------- characters
def _key(ob, path, t, value, idx=None):
    setattr(ob, path, value) if idx is None else getattr(ob, path).__setitem__(idx, value)
    ob.keyframe_insert(data_path=path, frame=round(t * FPS) + 1, index=-1 if idx is None else idx)


def key_loc(ob, t, loc):
    ob.location = loc
    ob.keyframe_insert('location', frame=round(t * FPS) + 1)


def key_rot(ob, t, rot):
    ob.rotation_euler = rot
    ob.keyframe_insert('rotation_euler', frame=round(t * FPS) + 1)


def key_scale(ob, t, s):
    ob.scale = s if isinstance(s, (tuple, list)) else (s, s, s)
    ob.keyframe_insert('scale', frame=round(t * FPS) + 1)


def cone(loc, r1, r2, depth, mat, parent=None, rot=(0, 0, 0), verts=24, line=True):
    bpy.ops.mesh.primitive_cone_add(location=loc, radius1=r1, radius2=r2, depth=depth, rotation=rot, vertices=verts)
    ob = bpy.context.object
    bpy.ops.object.shade_smooth()
    return _place(ob, mat, parent, line)


def tapered_tube(points, r0, r1, mat, parent=None):
    """Tube that thins from radius r0 at the first point to r1 at the last (tails)."""
    ob = tube(points, 1.0, mat, parent)
    pts = ob.data.splines[0].bezier_points
    n = len(pts)
    for i, bp in enumerate(pts):
        bp.radius = r0 + (r1 - r0) * i / max(1, n - 1)
    ob.data.bevel_depth = 1.0
    return ob


CAT_COATS = {
    'tabby': dict(fur='#F08A3C', stripe='#C9611F', white='#FBE3C8', white_paws=False),
    'grey': dict(fur='#A3A8AE', stripe='#6E747B', white='#F2F2F0', white_paws=True),
    'tux': dict(fur='#2A2A30', stripe=None, white='#FFFFFF', white_paws=True),
    'cream': dict(fur='#F3DDBB', stripe='#D9B486', white='#FFFFFF', white_paws=True),
    'black': dict(fur='#2A2A30', stripe=None, white='#3A3A40', white_paws=False),
}


def cat(name, kind='tabby', loc=(0, 0, 0), heading=0.0, size=1.0):
    """A slim cartoon cat facing +x (about 0.5 m nose to rump at size 1).
    kind: a key of CAT_COATS ('tabby', 'grey', 'tux', 'cream', 'black') or a dict with
    fur, stripe (or None), white, white_paws.
    Returns parts: root, body, head, tail, legs (4 pivots), mouth."""
    root = empty(name, loc)
    root.rotation_euler = (0, 0, heading)
    root.scale = (size, size, size)
    coat = CAT_COATS[kind] if isinstance(kind, str) else kind
    if coat.get('stripe'):
        fur = stripes(coat['fur'], coat['stripe'], 14.0)
        head_fur = stripes(coat['fur'], coat['stripe'], 22.0)
    else:
        fur = head_fur = toon(coat['fur'], 0.8 if coat['fur'] in ('#2A2A30', '#26262B') else 0.86)
    white = toon(coat['white'])
    paw = white if coat.get('white_paws') else fur
    contact_shadow((0, 0, 0), 0.3, 0.12, root)
    body = empty(name + '_bodypiv', (0, 0, 0.25), root)
    ball((0.09, 0, 0.01), 0.1, fur, body, scale=(1.35, 0.8, 0.98))           # chest
    ball((-0.1, 0, 0.0), 0.1, fur, body, scale=(1.35, 0.85, 0.95))          # hips
    ball((0.15, 0, -0.035), 0.06, white, body, scale=(1.0, 0.9, 1.0))       # chest bib
    legs = []
    for i, (lx, ly) in enumerate(((0.14, 0.045), (0.14, -0.045), (-0.15, 0.05), (-0.15, -0.05))):
        piv = empty(f'{name}_leg{i}', (lx, ly, 0.22), root)
        cone((0, 0, -0.1), 0.03, 0.022, 0.2, fur if i >= 2 or kind == 'tabby' else fur, piv)
        ball((0.015, 0, -0.205), 0.028, paw, piv, scale=(1.45, 1.0, 0.6))
        legs.append(piv)
    head = empty(name + '_headpiv', (0.23, 0, 0.39), root)
    cyl((-0.05, 0, -0.06), 0.05, 0.1, fur, head, rot=(0, 0.6, 0))           # neck
    ball((0, 0, 0), 0.085, head_fur, head, scale=(1.0, 1.08, 0.92))
    ball((0.06, 0, -0.03), 0.042, white, head, scale=(0.95, 1.25, 0.72))     # muzzle
    for side in (1, -1):
        cone((-0.005, side * 0.048, 0.072), 0.036, 0.004, 0.075, head_fur, head, rot=(side * -0.32, -0.1, 0))
        cone((0.008, side * 0.046, 0.068), 0.022, 0.003, 0.05, toon('#F3A6A0'), head, rot=(side * -0.32, -0.1, 0), line=False)
        ball((0.072, side * 0.036, 0.012), 0.016, toon('#1A1210'), head, scale=(0.55, 1.0, 1.35))
        ball((0.082, side * 0.031, 0.022), 0.0045, toon('#FFFFFF'), head, line=False)
    ball((0.1, 0, -0.012), 0.011, toon('#F3A6A0'), head, scale=(0.8, 1.2, 0.8))
    mouth = ball((0.095, 0, -0.05), 0.022, toon('#7A2A2A'), head, scale=(0.5, 1.0, 0.1))
    tail = empty(name + '_tailpiv', (-0.22, 0, 0.29), root)
    tapered_tube([(0, 0, 0), (-0.1, 0, 0.0), (-0.17, 0, 0.08), (-0.2, 0, 0.2)], 0.026, 0.016, fur, tail)
    return dict(root=root, body=body, head=head, tail=tail, legs=legs, mouth=mouth)


def cat_walk(c, t0, t1, step=0.16, swing=0.5):
    """Leg swing keys between t0 and t1."""
    t, k = t0, 0
    while t <= t1 + 1e-6:
        for i, leg in enumerate(c['legs']):
            sgn = 1 if (i in (0, 3)) == (k % 2 == 0) else -1
            key_rot(leg, t, (0, sgn * swing * (0 if t >= t1 else 1), 0))
        t += step
        k += 1


def cat_puff(c, t, amount, hiss=None):
    """Fur up: bigger arched body, tail up, head pulled back, mouth open when hissing."""
    s = 1 + 0.3 * amount
    key_scale(c['body'], t, (s, s * 1.1, s * 1.2))
    key_loc(c['body'], t, (0, 0, 0.25 + 0.04 * amount))
    key_rot(c['tail'], t, (0, -0.7 * amount, 0))
    key_loc(c['head'], t, (0.23 - 0.02 * amount, 0, 0.39 + 0.02 * amount))
    h = amount if hiss is None else hiss
    key_scale(c['mouth'], t, (0.5, 1.0, 0.1 + 0.9 * h))


def person(name, loc=(0, 0, 0), heading=0.0, shirt='#4FA89A', trousers='#2E3A4F', hair='#3A2A26', skin='#F2C9A5'):
    """A cartoon owner facing +x: big round head with a bob, T-shirt, jeans, white socks.
    Returns parts with pivots for pose keys."""
    root = empty(name, loc)
    root.rotation_euler = (0, 0, heading)
    contact_shadow((0, 0, 0), 0.34, 0.26, root)
    hip = empty(name + '_hip', (0, 0, 0.82), root)
    legs = []
    for side in (1, -1):
        th = empty(f'{name}_thigh{side}', (0, side * 0.1, 0), hip)
        cone((0, 0, -0.21), 0.088, 0.072, 0.44, toon(trousers), th)
        kn = empty(f'{name}_knee{side}', (0, 0, -0.42), th)
        ball((0, 0, 0), 0.072, toon(trousers), kn)
        cone((0, 0, -0.19), 0.07, 0.056, 0.38, toon(trousers), kn)
        ball((0.06, 0, -0.39), 0.06, toon('#FFFFFF'), kn, scale=(1.9, 1.05, 0.7))
        legs.append((th, kn))
    torso = empty(name + '_torso', (0, 0, 0), hip)
    ball((0, 0, 0.03), 0.18, toon(trousers), torso, scale=(0.78, 1.08, 0.55))
    ball((0, 0, 0.32), 0.2, toon(shirt), torso, scale=(0.72, 1.0, 1.55))
    cyl((0, 0, 0.64), 0.055, 0.12, toon(skin), torso)
    arms = []
    for side in (1, -1):
        sh = empty(f'{name}_shoulder{side}', (0, side * 0.2, 0.52), torso)
        ball((0, side * 0.01, -0.04), 0.075, toon(shirt), sh, scale=(1.0, 1.0, 1.25))
        cone((0, 0, -0.15), 0.045, 0.04, 0.24, toon(skin), sh)
        el = empty(f'{name}_elbow{side}', (0, 0, -0.27), sh)
        cone((0, 0, -0.12), 0.04, 0.034, 0.24, toon(skin), el)
        ball((0.01, 0, -0.26), 0.045, toon(skin), el, scale=(1.0, 0.8, 1.15))
        arms.append((sh, el))
    head = empty(name + '_head', (0.0, 0, 0.84), torso)
    ball((0, 0, 0), 0.2, toon(skin), head, scale=(0.95, 0.95, 1.0))
    for side in (1, -1):
        ball((0.0, side * 0.19, -0.02), 0.04, toon(skin), head, scale=(0.6, 0.6, 1.0))
        ball((-0.02, side * 0.165, -0.05), 0.1, toon(hair), head, scale=(0.95, 0.5, 1.25))   # bob sides
        ball((0.183, side * 0.066, 0.0), 0.018, toon('#1A1210'), head, scale=(0.5, 1.0, 1.4))
    ball((-0.03, 0, 0.05), 0.212, toon(hair), head, scale=(0.98, 1.02, 0.9))                  # crown
    ball((-0.11, 0, -0.06), 0.16, toon(hair), head, scale=(0.75, 1.05, 1.0))                  # back of the bob
    ball((0.12, 0.04, 0.1), 0.12, toon(hair), head, scale=(0.55, 1.25, 0.42))                 # fringe
    mouth = ball((0.19, 0, -0.09), 0.02, toon('#7A3A30'), head, scale=(0.5, 1.0, 0.55))
    return dict(root=root, hip=hip, legs=legs, torso=torso, arms=arms, head=head, mouth=mouth)


def pose(p, t, hip_z=0.82, lean=0.0, thighs=(0, 0), knees=(0, 0), arms=((0, 0), (0, 0)), head_tilt=0.0):
    """Key a pose. Angles in radians about the local y axis (+ = forward)."""
    key_loc(p['hip'], t, (0, 0, hip_z))
    key_rot(p['torso'], t, (0, lean, 0))
    for (th, kn), a, k in zip(p['legs'], thighs, knees):
        key_rot(th, t, (0, -a, 0))
        key_rot(kn, t, (0, k, 0))
    for (sh, el), (a, e) in zip(p['arms'], arms):
        key_rot(sh, t, (0, -a, 0))
        key_rot(el, t, (0, -e, 0))
    key_rot(p['head'], t, (0, head_tilt, 0))


KNEEL = dict(hip_z=0.46, lean=0.45, thighs=(1.45, 0.2), knees=(1.5, 1.75), head_tilt=0.15)
STAND = dict(hip_z=0.82, lean=0.0, thighs=(0, 0), knees=(0, 0))


# ---------------------------------------------------------------- props
def side_table(loc, parent=None, top='#B2774E'):
    root = empty('side_table', loc, parent)
    box((0, 0, 0.56), (0.5, 0.42, 0.06), top, root, bevel=0.01)
    box((0, -0.02, 0.45), (0.46, 0.36, 0.16), top, root, bevel=0.01)
    box((0, -0.205, 0.45), (0.3, 0.01, 0.08), '#D59D74', root)
    ball((0, -0.215, 0.45), 0.015, '#E9C25A', root)
    for x in (-0.21, 0.21):
        for y in (-0.17, 0.17):
            cyl((x, y, 0.19), 0.02, 0.38, top, root)
    contact_shadow(loc, 0.3, 0.25)
    return root


def lamp(loc, parent=None):
    root = empty('lamp', loc, parent)
    cyl((0, 0, 0.015), 0.08, 0.03, '#26262B', root)
    cyl((0, 0, 0.17), 0.012, 0.3, '#26262B', root)
    cone((0, 0, 0.38), 0.15, 0.1, 0.2, '#F3E6C8', root)
    return root


def plant(loc, parent=None, pot='#ECE0D0', leaf='#8DAE7E', height=0.9):
    root = empty('plant', loc, parent)
    cone((0, 0, 0.13), 0.12, 0.15, 0.26, pot, root)
    for i in range(7):
        a = i * 2 * math.pi / 7
        h = height * (0.7 + 0.3 * ((i * 37) % 5) / 4)
        cone((math.cos(a) * 0.05, math.sin(a) * 0.05, 0.26 + h / 2), 0.035, 0.002, h, leaf, root,
             rot=(math.sin(a) * 0.5, -math.cos(a) * 0.5, 0))
    contact_shadow(loc, 0.18, 0.16)
    return root


def picture(loc, size, wall_axis='y', frame='#F6F3EF', art='#E9C25A', parent=None):
    """A framed picture on a wall facing -y (wall_axis='y') or +x (wall_axis='x')."""
    w, h = size
    if wall_axis == 'y':
        box(loc, (w, 0.03, h), frame, parent)
        box((loc[0], loc[1] - 0.02, loc[2]), (w * 0.75, 0.01, h * 0.7), '#FBF7EF', parent, line=False)
        ball((loc[0], loc[1] - 0.03, loc[2]), min(w, h) * 0.18, art, parent, scale=(1, 0.2, 1))
    else:
        box(loc, (0.03, w, h), frame, parent)
        box((loc[0] + 0.02, loc[1], loc[2]), (0.01, w * 0.75, h * 0.7), '#FBF7EF', parent, line=False)
        ball((loc[0] + 0.03, loc[1], loc[2]), min(w, h) * 0.18, art, parent, scale=(0.2, 1, 1))


def wall_clock(loc, parent=None, face_dir=-1):
    """Round clock on a wall facing -y. Returns (hour_hand_pivot, minute_hand_pivot)."""
    root = empty('clock', loc, parent)
    cyl((0, 0, 0), 0.22, 0.05, '#26262B', root, rot=(math.pi / 2, 0, 0), verts=48)
    cyl((0, -0.03, 0), 0.19, 0.02, '#FFFFFF', root, rot=(math.pi / 2, 0, 0), verts=48)
    for i in range(12):
        a = i * math.pi / 6
        box((math.sin(a) * 0.16, -0.045, math.cos(a) * 0.16), (0.012, 0.005, 0.035), '#26262B', root, rot=(0, -a, 0), line=False)
    hands = []
    for length, col, w in ((0.1, '#26262B', 0.022), (0.15, '#C0392B', 0.012)):
        piv = empty('hand', (0, -0.05, 0), root)
        box((0, 0, length / 2), (w, 0.006, length), col, piv, line=False)
        hands.append(piv)
    return hands


def mirror(loc, parent=None, radius=0.32):
    cyl(loc, radius, 0.04, '#D9A441', parent, rot=(math.pi / 2, 0, 0), verts=64)
    cyl((loc[0], loc[1] - 0.025, loc[2]), radius * 0.82, 0.01, '#DCEBF0', parent, rot=(math.pi / 2, 0, 0), verts=64)


def window(center, width=1.0, height=1.1, parent=None, curtain='#8DAE7E'):
    """Window on a back wall (facing -y) with sill and two curtains with folds."""
    x, y, z = center
    box((x, y - 0.02, z), (width + 0.14, 0.05, height + 0.14), '#F6F3EF', parent)
    box((x, y - 0.03, z), (width, 0.02, height), '#CFE6EE', parent, line=False)
    box((x, y - 0.05, z), (0.04, 0.02, height), '#F6F3EF', parent)
    box((x, y - 0.05, z + height * 0.1), (width, 0.02, 0.04), '#F6F3EF', parent)
    box((x, y - 0.09, z - height / 2 - 0.06), (width + 0.3, 0.14, 0.05), '#F6F3EF', parent)
    box((x, y - 0.12, z + height / 2 + 0.18), (width + 0.8, 0.03, 0.03), '#26262B', parent)
    for side in (-1, 1):
        cx = x + side * (width / 2 + 0.12)
        for k in range(4):
            cyl((cx + (k - 1.5) * 0.06, y - 0.12, z + 0.05), 0.04, height + 0.35, curtain, parent, verts=16)


def bowl(loc, colour='#6FA8D6', food='#C9A26B', parent=None):
    cone((loc[0], loc[1], 0.04), 0.1, 0.13, 0.08, colour, parent, verts=32)
    cyl((loc[0], loc[1], 0.075), 0.1, 0.01, food, parent, line=False)


def litter_box(loc, parent=None, colour='#6DB39B'):
    loc = (loc[0], loc[1], 0.0)
    root = empty('litter', loc, parent)
    box((0, 0, 0.1), (0.7, 0.5, 0.2), colour, root, bevel=0.02)
    box((0, 0, 0.2), (0.6, 0.4, 0.01), '#E8D7A8', root, line=False)
    contact_shadow(loc, 0.42, 0.32)
    return root


def door_frame(center, width, height, wall_axis='x', parent=None, colour='#F6F3EF'):
    """White trim around a doorway in a wall along y (wall_axis='x' means the wall's normal is x)."""
    x, y = center
    for side in (-1, 1):
        if wall_axis == 'x':
            box((x, y + side * (width / 2 + 0.04), height / 2), (0.16, 0.08, height), colour, parent)
        else:
            box((x + side * (width / 2 + 0.04), y, height / 2), (0.08, 0.16, height), colour, parent)
    if wall_axis == 'x':
        box((x, y, height + 0.04), (0.16, width + 0.16, 0.08), colour, parent)
    else:
        box((x, y, height + 0.04), (width + 0.16, 0.16, 0.08), colour, parent)


# ---------------------------------------------------------------- camera
class Camera:
    """One camera for the whole video. key(t, loc, target) adds a beat."""

    def __init__(self, scene, lens=30):
        cam = bpy.data.cameras.new('cam')
        cam.lens = lens
        cam.sensor_fit = 'VERTICAL'
        self.ob = bpy.data.objects.new('cam', cam)
        scene.collection.objects.link(self.ob)
        scene.camera = self.ob
        self.target = empty('cam_target')
        c = self.ob.constraints.new('TRACK_TO')
        c.target = self.target
        c.track_axis = 'TRACK_NEGATIVE_Z'
        c.up_axis = 'UP_Y'

    def key(self, t, loc, target, lens=None):
        key_loc(self.ob, t, loc)
        key_loc(self.target, t, target)
        if lens:
            self.ob.data.lens = lens
            self.ob.data.keyframe_insert('lens', frame=round(t * FPS) + 1)


def render_frames(scene, out_dir, t0, t1):
    scene.frame_start = round(t0 * FPS) + 1
    scene.frame_end = round(t1 * FPS)
    scene.render.filepath = out_dir.rstrip('/') + '/f_'
    bpy.ops.render.render(animation=True)
