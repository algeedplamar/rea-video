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


def wood(base='#DEBF94', grain='#B98F62', scale=1.4):
    """Flat floor with wavy hand-drawn grain lines (about `scale` lines per metre)."""
    m, nt = _new('wood')
    w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'
    w.bands_direction = 'Y'
    w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 1.2
    w.inputs['Detail'].default_value = 0.0
    w.inputs['Detail Scale'].default_value = 0.8
    coord = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(coord.outputs['Object'], w.inputs['Vector'])
    return _finish(m, nt, _cel(nt, _lines(nt, base, grain, w, 0.03)))


def rings(base='#EAE0CC', line='#C9B79A', scale=2.0):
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


def cat(name, kind='tabby', loc=(0, 0, 0), heading=0.0, size=1.0):
    """A chunky cat facing +x in local space. kind: 'tabby' or 'tux'.
    Returns dict of parts: root, body, head, tail, legs, mouth."""
    root = empty(name, loc)
    root.rotation_euler = (0, 0, heading)
    root.scale = (size, size, size)
    if kind == 'tabby':
        fur, dark = stripes('#F08A3C', '#C9611F'), '#F08A3C'
        head_mat, belly = stripes('#F08A3C', '#C9611F', 9.0), None
    else:
        fur = dark = toon('#2A2A30', 0.8)
        head_mat, belly = fur, '#FFFFFF'
    contact_shadow((0, 0, 0), 0.42, 0.22, root)
    body_piv = empty(name + '_bodypiv', (0, 0, 0.30), root)
    body = ball((0, 0, 0), 0.2, fur, body_piv, scale=(1.55, 0.9, 0.85))
    if belly:
        ball((0.2, 0, -0.03), 0.12, belly, body_piv, scale=(1.0, 0.85, 1.0))
    legs = []
    for i, (lx, ly) in enumerate(((0.18, 0.09), (0.18, -0.09), (-0.18, 0.09), (-0.18, -0.09))):
        piv = empty(f'{name}_leg{i}', (lx, ly, 0.24), root)
        cyl((0, 0, -0.11), 0.045, 0.24, (belly if (belly and i < 2) else dark) if isinstance(dark, str) else dark, piv)
        legs.append(piv)
    head_piv = empty(name + '_headpiv', (0.3, 0, 0.46), root)
    head = ball((0, 0, 0), 0.15, head_mat, head_piv, scale=(1.0, 1.08, 0.95))
    if belly:
        ball((0.1, 0, -0.05), 0.085, belly, head_piv, scale=(0.8, 1.0, 0.8))
    for side in (1, -1):
        bpy.ops.mesh.primitive_cone_add(radius1=0.06, depth=0.11, location=(0, side * 0.085, 0.13), rotation=(side * -0.35, 0, 0))
        _place(bpy.context.object, head_mat if kind == 'tabby' else fur, head_piv)
        ball((0.135, side * 0.055, 0.03), 0.022, '#1A1210', head_piv)
    ball((0.15, 0, -0.02), 0.016, '#F3A6A0', head_piv)
    mouth = ball((0.135, 0, -0.065), 0.03, '#7A2A2A', head_piv, scale=(0.6, 1.0, 0.1))
    tail_piv = empty(name + '_tailpiv', (-0.3, 0, 0.36), root)
    tube([(0, 0, 0), (-0.12, 0, 0.12), (-0.14, 0, 0.3), (-0.06, 0, 0.42)], 0.04, fur, tail_piv)
    return dict(root=root, body=body_piv, head=head_piv, tail=tail_piv, legs=legs, mouth=mouth)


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
    """Fur up: bigger body, tail up and back, mouth open when hissing."""
    s = 1 + 0.28 * amount
    key_scale(c['body'], t, (s, s * 1.05, s * 1.15))
    key_rot(c['tail'], t, (0, -0.5 * amount, 0))
    key_loc(c['head'], t, (0.3 + 0.04 * amount, 0, 0.46 + 0.05 * amount))
    h = amount if hiss is None else hiss
    key_scale(c['mouth'], t, (0.6, 1.0, 0.1 + 0.9 * h))


def person(name, loc=(0, 0, 0), heading=0.0, shirt='#4FA89A', trousers='#2E3A4F', hair='#3A2A26', skin='#F2C9A5'):
    """A simple owner facing +x. Returns parts with pivots for pose keys."""
    root = empty(name, loc)
    root.rotation_euler = (0, 0, heading)
    contact_shadow((0, 0, 0), 0.38, 0.3, root)
    hip = empty(name + '_hip', (0, 0, 0.88), root)
    legs = []
    for side in (1, -1):
        th = empty(f'{name}_thigh{side}', (0, side * 0.11, 0), hip)
        cyl((0, 0, -0.22), 0.085, 0.46, trousers, th)
        kn = empty(f'{name}_knee{side}', (0, 0, -0.44), th)
        cyl((0, 0, -0.2), 0.075, 0.42, trousers, kn)
        ball((0.06, 0, -0.42), 0.075, '#FFFFFF', kn, scale=(1.6, 1.0, 0.7))
        legs.append((th, kn))
    torso = empty(name + '_torso', (0, 0, 0), hip)
    box((0, 0, 0.3), (0.32, 0.42, 0.62), shirt, torso, bevel=0.1)
    arms = []
    for side in (1, -1):
        sh = empty(f'{name}_shoulder{side}', (0, side * 0.25, 0.54), torso)
        cyl((0, 0, -0.13), 0.06, 0.28, shirt, sh)
        el = empty(f'{name}_elbow{side}', (0, 0, -0.26), sh)
        cyl((0, 0, -0.14), 0.05, 0.3, skin, el)
        arms.append((sh, el))
    head = empty(name + '_head', (0.02, 0, 0.86), torso)
    ball((0, 0, 0), 0.19, skin, head, scale=(1.0, 1.0, 1.02))
    ball((-0.04, 0, 0.04), 0.205, hair, head, scale=(1.0, 1.06, 1.0))
    box((0.1, 0, 0.12), (0.12, 0.36, 0.12), hair, head, bevel=0.05)     # fringe
    for side in (1, -1):
        ball((0.18, side * 0.065, -0.01), 0.022, '#1A1210', head)
    mouth = ball((0.18, 0, -0.08), 0.022, '#7A3A30', head, scale=(0.6, 1.0, 0.5))
    return dict(root=root, hip=hip, legs=legs, torso=torso, arms=arms, head=head, mouth=mouth)


def pose(p, t, hip_z=0.88, lean=0.0, thighs=(0, 0), knees=(0, 0), arms=((0, 0), (0, 0)), head_tilt=0.0):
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


KNEEL = dict(hip_z=0.5, lean=0.45, thighs=(1.45, 0.2), knees=(1.5, 1.7), head_tilt=0.15)
STAND = dict(hip_z=0.88, lean=0.0, thighs=(0, 0), knees=(0, 0))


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
