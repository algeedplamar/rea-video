"""toon_chars: rigged, skinned cartoon characters for the 3D toon look.

Every character is a Blender armature with smooth one-piece meshes (lofted along the
bones and skinned with blended weights), so knees, elbows and spines bend without seams.
Clothing and coat colours are material regions on the same mesh, and Freestyle draws a
line where the material changes (sleeve hems, collars, white bibs), like the reference.

    import toon_kit as K, toon_chars as C
    owner = C.person('owner', (0, 0, 0), heading=0, shirt='#5BA89A', hair_style='short')
    C.pose(owner, 0.0, **C.STAND)
    C.pose(owner, 1.0, **C.KNEEL, arms=((1.0, 0.3), (0.3, 0.2)))
    cat = C.cat('mia', 'tux', (1, 0, 0), heading=math.pi)
    C.walk(cat, 0, 2, goal=(2.5, 1.0))         # IK feet, routed around furniture

Angle convention for every pose key: positive rotates a limb's tip forward (+x of the
character); for horizontal bones (cat spine and tail) positive lifts the tip up.
"""
import math

import bpy
from mathutils import Matrix, Vector

import toon_kit as K

FPS = K.FPS


# ---------------------------------------------------------------- shading
def toon3(hexc, shade=0.84, mid=0.93):
    """Character material: lit, soft mid and shadow bands (the reference's 2-3 tone look)."""
    key = ('toon3', hexc, shade, mid)
    if key not in K._mats:
        m, nt = K._new(f'char_{hexc}')
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        dot = nt.nodes.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = K.LIGHT_DIR
        nt.links.new(geo.outputs['Normal'], dot.inputs[0])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        cr = ramp.color_ramp
        cr.interpolation = 'EASE'
        cr.elements[0].position = -0.05
        cr.elements[0].color = (shade, shade, shade, 1)
        cr.elements[1].position = 0.05
        cr.elements[1].color = (mid, mid, mid, 1)
        e = cr.elements.new(0.42)
        e.color = (mid, mid, mid, 1)
        e = cr.elements.new(0.55)
        e.color = (1, 1, 1, 1)
        nt.links.new(dot.outputs['Value'], ramp.inputs['Fac'])
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs['A'].default_value = K.srgb(hexc)
        nt.links.new(ramp.outputs['Color'], mul.inputs['B'])
        K._mats[key] = K._finish(m, nt, mul.outputs['Result'])
    return K._mats[key]


def fur_stripes(base, stripe, scale=9.0, width=0.22):
    """Tabby stripes painted in the rest pose (Generated coords), so they do not swim."""
    key = ('fur', base, stripe, scale, width)
    if key not in K._mats:
        m, nt = K._new(f'fur_{base}')
        coord = nt.nodes.new('ShaderNodeTexCoord')
        w = nt.nodes.new('ShaderNodeTexWave')
        w.wave_type = 'BANDS'
        w.bands_direction = 'X'
        w.wave_profile = 'SIN'
        w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 0.9
        w.inputs['Detail'].default_value = 0.0
        nt.links.new(coord.outputs['Generated'], w.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation = 'CONSTANT'
        ramp.color_ramp.elements[0].color = K.srgb(stripe)
        ramp.color_ramp.elements[1].position = width
        ramp.color_ramp.elements[1].color = K.srgb(base)
        nt.links.new(w.outputs['Fac'], ramp.inputs['Fac'])
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        dot = nt.nodes.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = K.LIGHT_DIR
        nt.links.new(geo.outputs['Normal'], dot.inputs[0])
        sh = nt.nodes.new('ShaderNodeValToRGB')
        sh.color_ramp.interpolation = 'EASE'
        sh.color_ramp.elements[0].position = -0.05
        sh.color_ramp.elements[0].color = (0.84, 0.84, 0.84, 1)
        sh.color_ramp.elements[1].position = 0.5
        sh.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(dot.outputs['Value'], sh.inputs['Fac'])
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        nt.links.new(ramp.outputs['Color'], mul.inputs['A'])
        nt.links.new(sh.outputs['Color'], mul.inputs['B'])
        K._mats[key] = K._finish(m, nt, mul.outputs['Result'])
    return K._mats[key]


def _mat(m):
    return toon3(m) if isinstance(m, str) else m


# ---------------------------------------------------------------- rig
def _rig(name, bones, loc, heading, scale=1.0):
    """bones: list of (name, head, tail, parent, roll_up). roll_up: the bone's local +z
    (forward for vertical bones, up for horizontal ones)."""
    arm = bpy.data.armatures.new(name + '_rig')
    ob = bpy.data.objects.new(name, arm)
    bpy.data.collections['noline'].objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for bn, head, tail, parent, up in bones:
        b = arm.edit_bones.new(bn)
        b.head, b.tail = head, tail
        b.align_roll(Vector(up))
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.location = loc
    ob.rotation_euler = (0, 0, heading)
    ob.scale = (scale, scale, scale)
    for pb in ob.pose.bones:
        pb.rotation_mode = 'XYZ'
    return ob


def socket(rig, bone, name=None):
    """An empty that follows a bone; its children are placed in the rig's rest coordinates."""
    e = bpy.data.objects.new(name or f'{rig.name}_{bone}_sock', None)
    bpy.data.collections['noline'].objects.link(e)
    e.parent = rig
    e.parent_type = 'BONE'
    e.parent_bone = bone
    b = rig.data.bones[bone]
    e.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    return e


def key_bone(rig, bone, t, rot=None, loc=None, scale=None):
    pb = rig.pose.bones[bone]
    f = round(t * FPS) + 1
    if rot is not None:
        pb.rotation_euler = rot
        pb.keyframe_insert('rotation_euler', frame=f)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert('location', frame=f)
    if scale is not None:
        pb.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        pb.keyframe_insert('scale', frame=f)


def _leg_ik(rig, chains, flat=()):
    """IK on each (end_bone, pole_offset) chain of 2 bones, with a world-space target empty.
    The influence starts at 0 (FK poses rule); walk() keys it to 1 while walking.
    flat: bones (feet) that copy the target's rotation so they stay level on the floor."""
    legs = []
    for end, pole_off, foot in chains:
        pb = rig.pose.bones[end]
        tail = rig.data.bones[end].tail_local
        tgt = K.empty(f'{rig.name}_{end}_ik')
        tgt.location = rig.matrix_world @ tail
        pole = K.empty(f'{rig.name}_{end}_pole', Vector(tail) + Vector(pole_off), rig)
        con = pb.constraints.new('IK')
        con.target, con.pole_target = tgt, pole
        con.chain_count = 2
        con.pole_angle = math.pi / 2
        con.influence = 0.0
        cons = [con]
        if foot:
            cr = rig.pose.bones[foot].constraints.new('COPY_ROTATION')
            cr.target = tgt
            cr.influence = 0.0
            cons.append(cr)
        legs.append(dict(bone=end, target=tgt, rest=Vector(tail), cons=cons,
                         foot_rest=rig.data.bones[foot].matrix_local.to_3x3() if foot else None))
    return legs


# ---------------------------------------------------------------- lofted, skinned meshes
def _cr(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def _lerpd(a, b, t):
    out = {}
    for k in set(a) | set(b):
        out[k] = a.get(k, 0) * (1 - t) + b.get(k, 0) * t
    return out


def loft(name, rig, ctrl, mats, side=(0, 1, 0), n=18, seg=5, caps=(True, True), regions=(), subsurf=1):
    """A smooth tube through control points, skinned to the rig.

    ctrl: list of (point, radius, weights, mat_index). radius is r or (r_side, r_other);
          weights is a bone name or {bone: weight}; mat_index colours the span after it.
    regions: list of (mat_index, test(x, y, z) -> bool) that recolour faces by position
             (white bibs, paws, muzzles).
    """
    P = [Vector(c[0]) for c in ctrl]
    R = [(c[1], c[1]) if isinstance(c[1], (int, float)) else c[1] for c in ctrl]
    W = [{c[2]: 1.0} if isinstance(c[2], str) else c[2] for c in ctrl]
    M = [c[3] for c in ctrl]
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    samples = []                                   # (pos, (rs, ru), weights, mat)
    for i in range(len(P) - 1):
        steps = seg if (P[i + 1] - P[i]).length > 0.012 else 1
        for s in range(steps):
            t = s / steps
            pos = _cr(ext[i], ext[i + 1], ext[i + 2], ext[i + 3], t)
            r = (R[i][0] * (1 - t) + R[i + 1][0] * t, R[i][1] * (1 - t) + R[i + 1][1] * t)
            samples.append((pos, r, _lerpd(W[i], W[i + 1], t), M[i]))
    samples.append((P[-1], R[-1], W[-1], M[-2]))
    sidev = Vector(side)
    rings, verts, vw, ring_mat = [], [], [], []

    def frame(k):
        a = samples[max(0, k - 1)][0]
        b = samples[min(len(samples) - 1, k + 1)][0]
        T = (b - a).normalized()
        S = sidev - T * sidev.dot(T)
        if S.length < 1e-4:
            S = Vector((0, 0, 1)) - T * T.z
        S.normalize()
        return T, S, T.cross(S)

    def ring(pos, rs, ru, T, S, U, w, m):
        idx = []
        for j in range(n):
            ph = 2 * math.pi * j / n
            idx.append(len(verts))
            verts.append(pos + S * rs * math.cos(ph) + U * ru * math.sin(ph))
            vw.append(w)
        rings.append(idx)
        ring_mat.append(m)

    poles = []
    T0, S0, U0 = frame(0)
    if caps[0]:
        pos, (rs, ru), w, m = samples[0]
        poles.append(('start', len(verts)))
        verts.append(pos - T0 * (rs + ru) * 0.45)
        vw.append(w)
        for a in (65, 35):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            ring(pos - T0 * (rs + ru) * 0.5 * s, rs * c, ru * c, T0, S0, U0, w, m)
    for k, (pos, (rs, ru), w, m) in enumerate(samples):
        T, S, U = frame(k)
        ring(pos, rs, ru, T, S, U, w, m)
    if caps[1]:
        T, S, U = frame(len(samples) - 1)
        pos, (rs, ru), w, m = samples[-1]
        for a in (35, 65):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            ring(pos + T * (rs + ru) * 0.5 * s, rs * c, ru * c, T, S, U, w, m)
        poles.append(('end', len(verts)))
        verts.append(pos + T * (rs + ru) * 0.45)
        vw.append(w)
    faces, fmat = [], []
    for r in range(len(rings) - 1):
        a, b = rings[r], rings[r + 1]
        for j in range(n):
            faces.append((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
            fmat.append(ring_mat[r])
    for kind, pv in poles:
        r = rings[0] if kind == 'start' else rings[-1]
        for j in range(n):
            faces.append((pv, r[(j + 1) % n], r[j]) if kind == 'start' else (pv, r[j], r[(j + 1) % n]))
            fmat.append(ring_mat[0] if kind == 'start' else ring_mat[-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    for m in mats:
        me.materials.append(_mat(m))
    for p, fm in zip(me.polygons, fmat):
        c = p.center
        for ri, test in regions:
            if test(c.x, c.y, c.z):
                fm = ri
        p.material_index = fm
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections['ink'].objects.link(ob)
    ob.parent = rig
    groups = {}
    for vi, w in enumerate(vw):
        tot = sum(w.values()) or 1.0
        for bn, val in w.items():
            if val <= 1e-4:
                continue
            if bn not in groups:
                groups[bn] = ob.vertex_groups.new(name=bn)
            groups[bn].add([vi], val / tot, 'REPLACE')
    mod = ob.modifiers.new('rig', 'ARMATURE')
    mod.object = rig
    if subsurf:
        ss = ob.modifiers.new('smooth', 'SUBSURF')
        ss.levels = ss.render_levels = subsurf
    return ob


def shell(name, centre, radius, z_top, z_tips, z_roots, ang0, ang1, teeth, mat, parent, scale=(1, 1, 1),
          thickness=0.012, rows=5):
    """A cap of hair that hugs a sphere, with a zig-zag lower edge (fringe/bangs)."""
    cx, cy, cz = centre
    sx, sy, sz = scale
    verts, faces = [], []
    cols = 2 * teeth + 1
    for i in range(cols):
        ang = ang0 + (ang1 - ang0) * i / (cols - 1)
        zb = z_tips if i % 2 else z_roots
        for j in range(rows):
            z = zb + (z_top - zb) * j / (rows - 1)
            h = max(0.0, 1 - ((z - cz) / (radius * sz)) ** 2)
            rr = radius * math.sqrt(h) + thickness * 1.2
            verts.append((cx + rr * sx * math.cos(ang), cy + rr * sy * math.sin(ang), z))
    for i in range(cols - 1):
        for j in range(rows - 1):
            a = i * rows + j
            faces.append((a, a + rows, a + rows + 1, a + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(_mat(mat))
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.data.collections['ink'].objects.link(ob)
    ob.parent = parent
    so = ob.modifiers.new('thick', 'SOLIDIFY')
    so.thickness = thickness
    so.offset = 0.0
    ss = ob.modifiers.new('smooth', 'SUBSURF')
    ss.levels = ss.render_levels = 1
    return ob


def _ball(loc, r, mat, parent, scale=(1, 1, 1), line=True, rot=(0, 0, 0)):
    ob = K.ball(loc, r, _mat(mat), parent, scale=scale, line=line)
    ob.rotation_euler = rot
    return ob


def _cone(loc, r1, r2, depth, mat, parent, rot=(0, 0, 0), line=True):
    ob = K.cone(loc, r1, r2, depth, _mat(mat), parent, rot=rot, line=line)
    ss = ob.modifiers.new('smooth', 'SUBSURF')
    ss.levels = ss.render_levels = 1
    return ob


# ---------------------------------------------------------------- person
HAIR_STYLES = ('short', 'bob', 'long')


def person(name, loc=(0, 0, 0), heading=0.0, shirt='#5BA89A', trousers='#2E3448', hair='#3B2A22',
           skin='#F4C9A6', shoes='#FFFFFF', hair_style='short', sleeves='short', height=1.0):
    """A cartoon owner facing +x: big round head, dot eyes, zig-zag fringe, T-shirt,
    long trousers, sneakers. About 1.55 m tall at height=1.
    hair_style: 'short' (mop with jagged fringe), 'bob' or 'long'. sleeves: 'short' or 'long'.
    Returns a dict for pose()/walk(): rig, mouth, eyes, legs, ..."""
    Y, SH = 0.078, 0.165
    fwd, up = (1, 0, 0), (0, 0, 1)
    bones = [
        ('root', (0, 0, 0), (0, 0, 0.15), None, fwd),
        ('hips', (0, 0, 0.78), (0, 0, 0.92), 'root', fwd),
        ('spine', (0, 0, 0.92), (0, 0, 1.1), 'hips', fwd),
        ('chest', (0, 0, 1.1), (0, 0, 1.23), 'spine', fwd),
        ('head', (0, 0, 1.23), (0, 0, 1.45), 'chest', fwd),
    ]
    for s, sd in (('L', 1), ('R', -1)):
        bones += [
            (f'thigh.{s}', (0, sd * Y, 0.78), (0.015, sd * Y, 0.43), 'hips', fwd),        # knees a touch forward so IK
            (f'shin.{s}', (0.015, sd * Y, 0.43), (0, sd * Y, 0.075), f'thigh.{s}', fwd),  # knows the bend
            (f'foot.{s}', (0, sd * Y, 0.075), (0.11, sd * Y, 0.03), f'shin.{s}', up),
            (f'upper_arm.{s}', (0, sd * SH, 1.17), (0, sd * 0.185, 0.93), 'chest', fwd),
            (f'forearm.{s}', (0, sd * 0.185, 0.93), (0, sd * 0.195, 0.72), f'upper_arm.{s}', fwd),
            (f'hand.{s}', (0, sd * 0.195, 0.72), (0, sd * 0.197, 0.63), f'forearm.{s}', fwd),
        ]
    rig = _rig(name, bones, loc, heading, height)
    rig['toon_char'] = 'person'
    K.contact_shadow((0, 0, 0), 0.3, 0.22, rig)
    bpy.context.view_layer.update()
    legs = _leg_ik(rig, [('shin.L', (0.6, 0, 0.38), 'foot.L'), ('shin.R', (0.6, 0, 0.38), 'foot.R')])
    SHIRT, TROU, SKIN = 0, 1, 2
    mats = [shirt, trousers, skin]
    loft(name + '_torso', rig, [
        ((0, 0, 0.72), (0.12, 0.085), 'hips', TROU),
        ((0, 0, 0.8), (0.132, 0.092), 'hips', TROU),
        ((0, 0, 0.885), (0.128, 0.088), {'hips': 0.7, 'spine': 0.3}, TROU),
        ((0, 0, 0.89), (0.137, 0.096), {'hips': 0.6, 'spine': 0.4}, SHIRT),
        ((0, 0, 1.0), (0.13, 0.088), 'spine', SHIRT),
        ((0, 0, 1.11), (0.148, 0.092), {'spine': 0.5, 'chest': 0.5}, SHIRT),
        ((0, 0, 1.18), (0.14, 0.086), 'chest', SHIRT),
        ((0, 0, 1.21), (0.118, 0.076), 'chest', SHIRT),
        ((0, 0, 1.228), (0.06, 0.052), 'chest', SHIRT),
        ((0, 0, 1.226), (0.044, 0.042), {'chest': 0.7, 'head': 0.3}, SKIN),
        ((0, 0, 1.33), (0.042, 0.04), 'head', SKIN),
    ], mats)
    for s, sd in (('L', 1), ('R', -1)):
        y = sd * Y
        loft(f'{name}_leg{s}', rig, [
            ((0, y * 0.85, 0.83), 0.074, 'thigh.' + s, TROU),
            ((0, y, 0.64), 0.07, f'thigh.{s}', TROU),
            ((0, y, 0.43), 0.06, {f'thigh.{s}': 0.5, f'shin.{s}': 0.5}, TROU),
            ((0, y, 0.25), 0.054, f'shin.{s}', TROU),
            ((0, y, 0.1), 0.052, f'shin.{s}', TROU),
            ((0, y, 0.085), 0.04, f'shin.{s}', SKIN),
            ((0, y, 0.06), 0.034, f'shin.{s}', SKIN),
        ], mats)
        sock = socket(rig, f'foot.{s}')
        _ball((0.05, y, 0.042), 0.052, shoes, sock, scale=(1.75, 1.0, 0.78))
        _ball((0.052, y, 0.012), 0.054, '#D9D4CC', sock, scale=(1.78, 1.04, 0.28))       # sole
        a0 = sd * SH
        sleeve_end = 1.06 if sleeves == 'short' else 0.75
        arm = [
            ((0, a0 * 0.88, 1.15), 0.05, f'upper_arm.{s}', SHIRT),
            ((0, a0 * 1.02, 1.11), 0.056, f'upper_arm.{s}', SHIRT),
        ]
        if sleeves == 'short':
            arm += [((0, sd * 0.175, 1.06), 0.058, f'upper_arm.{s}', SHIRT),
                    ((0, sd * 0.176, 1.056), 0.038, f'upper_arm.{s}', SKIN),
                    ((0, sd * 0.185, 0.93), 0.035, {f'upper_arm.{s}': 0.5, f'forearm.{s}': 0.5}, SKIN),
                    ((0, sd * 0.192, 0.79), 0.031, f'forearm.{s}', SKIN)]
        else:
            arm += [((0, sd * 0.185, 0.93), 0.045, {f'upper_arm.{s}': 0.5, f'forearm.{s}': 0.5}, SHIRT),
                    ((0, sd * 0.192, sleeve_end), 0.04, f'forearm.{s}', SHIRT),
                    ((0, sd * 0.193, sleeve_end - 0.005), 0.03, f'forearm.{s}', SKIN)]
        arm += [((0, sd * 0.195, 0.73), 0.03, {f'forearm.{s}': 0.6, f'hand.{s}': 0.4}, SKIN),
                ((0.005, sd * 0.197, 0.69), 0.038, f'hand.{s}', SKIN),
                ((0.008, sd * 0.197, 0.645), 0.033, f'hand.{s}', SKIN)]
        loft(f'{name}_arm{s}', rig, arm, mats, side=(1, 0, 0))
        hs = socket(rig, f'hand.{s}')
        _ball((0.032, sd * 0.188, 0.69), 0.016, skin, hs, scale=(1.0, 0.9, 1.6), rot=(0, 0.35, 0))   # thumb
    # head
    hd = socket(rig, 'head')
    C0 = Vector((0.0, 0.0, 1.43))
    HR = 0.175
    _ball(C0, HR, skin, hd, scale=(0.97, 1.0, 0.98))
    for sd in (1, -1):
        _ball((C0.x - 0.005, sd * HR * 0.98, C0.z - 0.02), 0.032, skin, hd, scale=(0.55, 0.5, 0.9))   # ears
    eyes = []
    for sd in (1, -1):
        e = _ball((C0.x + HR * 0.93, sd * 0.062, C0.z - 0.035), 0.019, '#1C1412', hd, scale=(0.45, 1.0, 1.15),
                  line=False)
        eyes.append(e)
    mouth = _ball((C0.x + HR * 0.93, 0, C0.z - 0.09), 0.022, '#6B2A26', hd, scale=(0.4, 1.0, 0.75),
                  line=False)
    mouth.scale = (0.4, 0.6, 0.12)
    hair_m = toon3(hair, 0.8, 0.9)
    # crown that covers the top and back, plus a zig-zag fringe hugging the forehead
    _ball((C0.x - 0.03, 0, C0.z + 0.035), HR + 0.016, hair_m, hd, scale=(1.0, 1.04, 0.96))
    shell(name + '_fringe', (C0.x - 0.008, 0, C0.z), HR + 0.006, C0.z + 0.17, C0.z + 0.005, C0.z + 0.045,
          -1.35, 1.35, 8, hair_m, hd, scale=(1.0, 1.05, 1.0))
    if hair_style in ('bob', 'long'):
        drop = 0.16 if hair_style == 'bob' else 0.34
        for sd in (1, -1):
            _ball((C0.x - 0.045, sd * (HR - 0.012), C0.z - drop * 0.35), 0.1, hair_m, hd,
                  scale=(0.95, 0.5, 0.5 + drop * 2.0))
        _ball((C0.x - 0.09, 0, C0.z - drop * 0.4), 0.15, hair_m, hd, scale=(0.75, 1.15, 0.7 + drop * 1.6))
    else:
        _ball((C0.x - 0.07, 0, C0.z - 0.02), HR * 0.97, hair_m, hd, scale=(0.9, 1.04, 0.92))     # back
    return dict(rig=rig, mouth=mouth, eyes=eyes, head=hd, kind='person', legs=legs)


def pose(p, t, hip_z=0.78, lean=0.0, thighs=(0, 0), knees=(0, 0), arms=((0, 0), (0, 0)), head_tilt=0.0,
         spread=(0.06, 0.06), turn=0.0, head_turn=0.0, feet=None):
    """Key a person pose at time t (seconds).
    thighs/arms: forward swing (rad). knees: bend (rad, + = shin goes back).
    arms: ((upper, elbow) left, (upper, elbow) right). spread: arms out to the sides.
    turn: twist the upper body. head_tilt/head_turn: nod down / look sideways.
    feet: tip the feet (rad, + = toes up)."""
    rig = p['rig']
    key_bone(rig, 'hips', t, rot=(0, 0, 0), loc=(0, hip_z - 0.78, 0))
    key_bone(rig, 'spine', t, rot=(lean, turn, 0))
    key_bone(rig, 'chest', t, rot=(0, 0, 0))
    key_bone(rig, 'head', t, rot=(head_tilt, head_turn, 0))
    for s, th, kn in zip('LR', thighs, knees):
        key_bone(rig, f'thigh.{s}', t, rot=(th, 0, 0))
        key_bone(rig, f'shin.{s}', t, rot=(-kn, 0, 0))
        key_bone(rig, f'foot.{s}', t, rot=(feet or 0.0, 0, 0))
    for s, sd, (a, e), sp in zip('LR', (1, -1), arms, spread):
        key_bone(rig, f'upper_arm.{s}', t, rot=(a, 0, sd * sp))
        key_bone(rig, f'forearm.{s}', t, rot=(e, 0, 0))
        key_bone(rig, f'hand.{s}', t, rot=(0, 0, 0))


def mouth(p, t, open_=0.0):
    """0 = closed smile line, 1 = round 'o'."""
    m = p['mouth']
    K.key_scale(m, t, (0.4, 0.6 + 0.4 * open_, 0.12 + 0.88 * open_))


KNEEL = dict(hip_z=0.47, lean=0.45, thighs=(1.45, 0.2), knees=(1.5, 1.75), head_tilt=0.15)
CROUCH = dict(hip_z=0.42, lean=0.6, thighs=(1.6, 1.6), knees=(2.2, 2.2), head_tilt=0.2)
STAND = dict(hip_z=0.78, lean=0.0, thighs=(0, 0), knees=(0, 0))


# ---------------------------------------------------------------- cat
CAT_COATS = {
    'orange': dict(fur='#F0913A', stripe='#D06A22', white='#FCE6CF', muzzle=True, chest=True, paws=False,
                   eye='#9BC64A', nose='#E88A84'),
    'tux': dict(fur='#2C2C34', stripe=None, white='#F5EEE4', muzzle=True, chest=True, paws=True,
                eye='#E6CF3A', nose='#EFA0A6'),
    'grey': dict(fur='#9DA3AB', stripe='#737A84', white='#F3F2EE', muzzle=True, chest=True, paws=True,
                 eye='#8FC0D9', nose='#E8A0A4'),
    'cream': dict(fur='#F2DDBA', stripe='#DDB98A', white='#FFF8EE', muzzle=True, chest=True, paws=True,
                  eye='#5FA7D9', nose='#F0A3A0'),
    'black': dict(fur='#26262C', stripe=None, white='#26262C', muzzle=False, chest=False, paws=False,
                  eye='#E6CF3A', nose='#5A4A4E'),
    'calico': dict(fur='#F6EFE4', stripe=None, white='#F6EFE4', muzzle=True, chest=True, paws=True,
                   eye='#D9A13A', nose='#F0A3A0', patches=('#E08A3C', '#2E2C30')),
}
CAT_COATS['tabby'] = CAT_COATS['orange']


def cat(name, kind='orange', loc=(0, 0, 0), heading=0.0, size=1.0):
    """A cartoon cat facing +x, about 0.48 m nose to rump and 0.24 m at the shoulder at size 1.
    One skinned body (spine, legs, tail) plus a head with almond eyes, slit pupils, pink nose,
    white muzzle, ear insides and cheek tufts. kind: a CAT_COATS key or a dict like them.
    Returns a dict for walk()/cat_puff()/cat_sit(): rig, mouth, ears, eyes, legs."""
    coat = dict(CAT_COATS[kind]) if isinstance(kind, str) else kind
    up, fwd = (0, 0, 1), (1, 0, 0)
    bones = [
        ('root', (0, 0, 0), (0.1, 0, 0), None, up),
        ('hips', (-0.13, 0, 0.19), (-0.01, 0, 0.195), 'root', up),
        ('chest', (-0.01, 0, 0.195), (0.1, 0, 0.21), 'hips', up),
        ('head', (0.1, 0, 0.21), (0.165, 0, 0.3), 'chest', up),
        ('tail1', (-0.15, 0, 0.2), (-0.24, 0, 0.2), 'hips', up),
        ('tail2', (-0.24, 0, 0.2), (-0.31, 0, 0.25), 'tail1', up),
        ('tail3', (-0.31, 0, 0.25), (-0.33, 0, 0.34), 'tail2', up),
    ]
    for s, sd in (('L', 1), ('R', -1)):
        y = sd * 0.046
        bones += [
            (f'arm.{s}', (0.085, y, 0.19), (0.078, y, 0.1), 'chest', fwd),
            (f'fore.{s}', (0.078, y, 0.1), (0.092, y, 0.022), f'arm.{s}', fwd),
            (f'fpaw.{s}', (0.092, y, 0.022), (0.125, y, 0.016), f'fore.{s}', up),
            (f'thigh.{s}', (-0.1, y * 1.05, 0.18), (-0.07, y * 1.05, 0.1), 'hips', fwd),
            (f'shank.{s}', (-0.07, y * 1.05, 0.1), (-0.115, y * 1.05, 0.03), f'thigh.{s}', fwd),
            (f'hpaw.{s}', (-0.115, y * 1.05, 0.03), (-0.085, y * 1.05, 0.016), f'shank.{s}', up),
        ]
    rig = _rig(name, bones, loc, heading, size)
    rig['toon_char'] = 'cat'
    K.contact_shadow((-0.02, 0, 0), 0.24, 0.1, rig)
    bpy.context.view_layer.update()
    legs = _leg_ik(rig, [('fore.L', (-0.25, 0, 0.05), None), ('fore.R', (-0.25, 0, 0.05), None),
                         ('shank.L', (0.25, 0, 0.05), None), ('shank.R', (0.25, 0, 0.05), None)])
    fur = fur_stripes(coat['fur'], coat['stripe'], 0.9, 0.2) if coat.get('stripe') else \
        toon3(coat['fur'], 0.72 if _dark(coat['fur']) else 0.84, 0.86 if _dark(coat['fur']) else 0.93)
    white = toon3(coat['white'], 0.86)
    FUR, WHITE, P1, P2 = 0, 1, 2, 3
    mats = [fur, white]
    regions = []
    if coat.get('chest'):
        regions.append((WHITE, lambda x, y, z: x > 0.02 and z < 0.2 - 0.25 * max(0, 0.1 - x) and abs(y) < 0.05))
    patches = coat.get('patches')
    if patches:
        mats += [toon3(patches[0]), toon3(patches[1], 0.75, 0.88)]
        regions.append((P1, lambda x, y, z: z > 0.2 and -0.13 < x < 0.03 and y > -0.02))
        regions.append((P2, lambda x, y, z: z > 0.18 and x < -0.13))
    loft(name + '_body', rig, [
        ((-0.185, 0, 0.19), (0.05, 0.055), 'hips', FUR),
        ((-0.13, 0, 0.195), (0.07, 0.072), 'hips', FUR),
        ((-0.04, 0, 0.19), (0.062, 0.066), {'hips': 0.5, 'chest': 0.5}, FUR),
        ((0.05, 0, 0.2), (0.066, 0.075), 'chest', FUR),
        ((0.1, 0, 0.225), (0.05, 0.06), {'chest': 0.5, 'head': 0.5}, FUR),
        ((0.125, 0, 0.255), (0.042, 0.048), 'head', FUR),
        ((0.15, 0, 0.29), (0.035, 0.04), 'head', FUR),
    ], mats, regions=regions)
    paw_reg = [(WHITE, lambda x, y, z: z < 0.05)] if coat.get('paws') else []
    for s, sd in (('L', 1), ('R', -1)):
        y = sd * 0.046
        loft(f'{name}_fleg{s}', rig, [
            ((0.08, y * 0.9, 0.21), 0.034, f'arm.{s}', FUR),
            ((0.09, y, 0.1), 0.026, {f'arm.{s}': 0.5, f'fore.{s}': 0.5}, FUR),
            ((0.092, y, 0.035), 0.022, f'fore.{s}', FUR),
            ((0.1, y, 0.018), 0.025, {f'fore.{s}': 0.3, f'fpaw.{s}': 0.7}, FUR),
            ((0.122, y, 0.017), 0.023, f'fpaw.{s}', FUR),
        ], mats, side=(1, 0, 0), regions=paw_reg)
        y *= 1.05
        loft(f'{name}_hleg{s}', rig, [
            ((-0.11, y * 0.85, 0.2), (0.042, 0.05), f'thigh.{s}', FUR),
            ((-0.07, y, 0.1), 0.03, {f'thigh.{s}': 0.5, f'shank.{s}': 0.5}, FUR),
            ((-0.11, y, 0.04), 0.022, f'shank.{s}', FUR),
            ((-0.112, y, 0.02), 0.024, {f'shank.{s}': 0.4, f'hpaw.{s}': 0.6}, FUR),
            ((-0.088, y, 0.017), 0.023, f'hpaw.{s}', FUR),
        ], mats, side=(1, 0, 0), regions=paw_reg)
    tail_reg = [(P2, lambda x, y, z: True)] if patches else []
    loft(name + '_tail', rig, [
        ((-0.15, 0, 0.2), 0.026, 'tail1', FUR),
        ((-0.24, 0, 0.2), 0.022, {'tail1': 0.5, 'tail2': 0.5}, FUR),
        ((-0.31, 0, 0.25), 0.02, {'tail2': 0.5, 'tail3': 0.5}, FUR),
        ((-0.335, 0, 0.35), 0.018, 'tail3', FUR),
    ], mats, side=(0, 1, 0), regions=tail_reg)
    # head
    hd = socket(rig, 'head')
    hc = Vector((0.185, 0, 0.315))
    head_m = toon3(coat['fur']) if coat.get('stripe') else fur
    if patches:
        head_m = toon3(coat['fur'])
    _ball(hc, 0.082, head_m, hd, scale=(0.92, 1.1, 0.9))
    for sd in (1, -1):                                                     # cheek tufts
        _cone((hc.x - 0.013, sd * 0.078, hc.z - 0.033), 0.028, 0.002, 0.05, head_m, hd,
              rot=(sd * -1.9, 0, 0))
    if patches:
        _ball((hc.x - 0.012, 0.035, hc.z + 0.03), 0.058, toon3(patches[0]), hd, scale=(0.9, 0.85, 0.8))
        _ball((hc.x - 0.015, -0.04, hc.z + 0.032), 0.054, toon3(patches[1], 0.75, 0.88), hd,
              scale=(0.9, 0.85, 0.75))
    if coat.get('stripe'):                                                 # forehead "M" marks
        for dy, dz in ((0.0, 0.0), (0.02, -0.006), (-0.02, -0.006)):
            _ball((hc.x + 0.05, dy, hc.z + 0.045 + dz), 0.022, coat['stripe'], hd, scale=(0.5, 0.18, 0.9),
                  rot=(0, -0.6, 0), line=False)
    muzzle_m = white if coat.get('muzzle') else head_m
    for sd in (1, -1):
        _ball((hc.x + 0.058, sd * 0.018, hc.z - 0.03), 0.021, muzzle_m, hd, scale=(0.85, 1.0, 0.82))
    _ball((hc.x + 0.05, 0, hc.z - 0.047), 0.018, muzzle_m, hd, scale=(0.9, 1.1, 0.7))       # chin
    _ball((hc.x + 0.075, 0, hc.z - 0.014), 0.0095, coat['nose'], hd, scale=(0.6, 1.35, 0.75), line=False)
    eyes = []
    for sd in (1, -1):
        ex, ey, ez = hc.x + 0.058, sd * 0.032, hc.z + 0.012
        tilt = (sd * -0.25, 0, sd * 0.35)
        e = _ball((ex, ey, ez), 0.021, coat['eye'], hd, scale=(0.5, 1.15, 0.92), rot=tilt)
        _ball((ex + 0.0075, ey, ez), 0.013, '#141010', hd, scale=(0.4, 0.3, 0.95), rot=tilt, line=False)
        _ball((ex + 0.009, ey - sd * 0.005, ez + 0.007), 0.0028, '#FFFFFF', hd, line=False)
        eyes.append(e)
    ears = []
    for sd in (1, -1):
        ep = K.empty(f'{name}_ear{sd}', (hc.x - 0.013, sd * 0.047, hc.z + 0.056), hd)
        _cone((0, 0, 0.028), 0.03, 0.003, 0.06, head_m, ep, rot=(0, 0, 0))
        _cone((0.012, 0, 0.024), 0.019, 0.002, 0.042, '#F2A9A8', ep, rot=(0, 0, 0), line=False)
        ep.rotation_euler = (sd * -0.38, -0.12, 0)
        ears.append(ep)
    mouth_ = _ball((hc.x + 0.06, 0, hc.z - 0.05), 0.015, '#5A2226', hd, scale=(0.5, 1.0, 0.1), line=False)
    return dict(rig=rig, mouth=mouth_, ears=ears, eyes=eyes, head=hd, kind='cat', legs=legs)


def _dark(hexc):
    h = hexc.lstrip('#')
    return sum(int(h[i:i + 2], 16) for i in (0, 2, 4)) < 240


def cat_pose(c, t, arch=0.0, tail=0.0, head=0.0, legs=(0, 0, 0, 0), crouch=0.0):
    """Key a cat pose. legs: forward swing for (front L, front R, back L, back R).
    arch: back up (puff). tail: lift. head: look up (+) or down (-). crouch: lower the body."""
    rig = c['rig']
    key_bone(rig, 'hips', t, rot=(0.2 * arch, 0, 0), loc=(0, 0, -0.06 * crouch))
    key_bone(rig, 'chest', t, rot=(-0.35 * arch, 0, 0))
    key_bone(rig, 'head', t, rot=(head + 0.2 * arch, 0, 0))
    key_bone(rig, 'tail1', t, rot=(0.5 * tail, 0, 0))
    key_bone(rig, 'tail2', t, rot=(0.4 * tail, 0, 0))
    key_bone(rig, 'tail3', t, rot=(0.1 * tail, 0, 0))
    for (s, front), a in zip((('L', 1), ('R', 1), ('L', 0), ('R', 0)), legs):
        if front:
            key_bone(rig, f'arm.{s}', t, rot=(a + 0.4 * crouch, 0, 0))
            key_bone(rig, f'fore.{s}', t, rot=(-0.25 * max(0, -a) - 0.8 * crouch, 0, 0))
            key_bone(rig, f'fpaw.{s}', t, rot=(0.4 * crouch, 0, 0))
        else:
            key_bone(rig, f'thigh.{s}', t, rot=(a + 0.5 * crouch, 0, 0))
            key_bone(rig, f'shank.{s}', t, rot=(0.3 * max(0, a) - 0.6 * crouch, 0, 0))
            key_bone(rig, f'hpaw.{s}', t, rot=(0.1 * crouch, 0, 0))


def cat_puff(c, t, amount, hiss=None):
    """Fur up: arched back, puffed body, tail straight up, ears flat, mouth open (hiss)."""
    rig = c['rig']
    cat_pose(c, t, arch=amount, tail=2.2 * amount + 0.6 * (1 - amount))
    s = 1 + 0.18 * amount
    key_bone(rig, 'hips', t, scale=(s, 1, s))
    key_bone(rig, 'chest', t, scale=(s, 1, s))
    for sd, ep in zip((1, -1), c['ears']):
        K.key_rot(ep, t, (sd * (-0.38 - 0.9 * amount), -0.12 - 0.5 * amount, 0))
    h = amount if hiss is None else hiss
    K.key_scale(c['mouth'], t, (0.5, 1.0, 0.1 + 0.9 * h))


def cat_sit(c, t):
    """Sitting: hips down, front legs straight, tail curled forward."""
    rig = c['rig']
    key_bone(rig, 'hips', t, rot=(-0.75, 0, 0), loc=(0, -0.04, 0))
    key_bone(rig, 'chest', t, rot=(0.35, 0, 0))
    key_bone(rig, 'head', t, rot=(-0.25, 0, 0))
    for s in 'LR':
        key_bone(rig, f'arm.{s}', t, rot=(-0.35, 0, 0))
        key_bone(rig, f'fore.{s}', t, rot=(0.0, 0, 0))
        key_bone(rig, f'thigh.{s}', t, rot=(1.4, 0, 0))
        key_bone(rig, f'shank.{s}', t, rot=(-1.2, 0, 0))
    key_bone(rig, 'tail1', t, rot=(-0.4, 0, 0.6))
    key_bone(rig, 'tail2', t, rot=(-0.2, 0, 0.8))


# ---------------------------------------------------------------- obstacles, paths, walking
def _char_root(ob):
    while ob is not None:
        if ob.get('toon_char'):
            return ob
        ob = ob.parent
    return None


def floor_obstacles(min_h=0.04, max_z=0.6, skip=()):
    """Footprints (x0, y0, x1, y1) of everything outlined that stands on the floor:
    walls, furniture, bowls, boxes. Characters, rugs and the floor itself are skipped.
    Evaluated at the current frame (doors where they are now)."""
    bpy.context.view_layer.update()
    obs = []
    for ob in bpy.data.collections['ink'].all_objects:
        if ob.type not in ('MESH', 'CURVE') or _char_root(ob) is not None or ob.name in skip:
            continue
        pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
        if z1 < min_h or z0 > max_z or z1 - z0 < 0.02:
            continue
        obs.append((min(p.x for p in pts), min(p.y for p in pts), max(p.x for p in pts), max(p.y for p in pts)))
    return obs


def plan_path(start, goal, radius=0.15, obstacles=None, cell=0.05, margin=0.03):
    """Shortest walkable path from start to goal (x, y) around floor obstacles, kept
    `radius` + margin away from them, smoothed. Obstacles that contain the start or the
    goal (a cat leaving its carrier) are ignored. Returns a list of (x, y)."""
    import heapq
    obs = floor_obstacles() if obstacles is None else obstacles
    sx, sy = start
    gx, gy = goal
    obs = [o for o in obs if not (o[0] <= sx <= o[2] and o[1] <= sy <= o[3])
           and not (o[0] <= gx <= o[2] and o[1] <= gy <= o[3])]
    r = radius + margin
    x0 = min([sx, gx] + [o[0] for o in obs]) - 1
    y0 = min([sy, gy] + [o[1] for o in obs]) - 1
    x1 = max([sx, gx] + [o[2] for o in obs]) + 1
    y1 = max([sy, gy] + [o[3] for o in obs]) + 1
    nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
    blocked = bytearray(nx * ny)
    for a, b, c, d in obs:
        for i in range(max(0, int((a - r - x0) / cell)), min(nx, int((c + r - x0) / cell) + 2)):
            for j in range(max(0, int((b - r - y0) / cell)), min(ny, int((d + r - y0) / cell) + 2)):
                px, py = x0 + i * cell, y0 + j * cell
                dx = max(a - px, 0, px - c)
                dy = max(b - py, 0, py - d)
                if dx * dx + dy * dy < r * r:
                    blocked[i * ny + j] = 1

    def free(px, py):
        i, j = int(round((px - x0) / cell)), int(round((py - y0) / cell))
        return 0 <= i < nx and 0 <= j < ny and not blocked[i * ny + j]

    def sight(p, q):
        n = max(2, int(math.dist(p, q) / (cell * 0.5)))
        return all(free(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n + 1))

    if sight((sx, sy), (gx, gy)):
        return [(sx, sy), (gx, gy)]
    S = (int(round((sx - x0) / cell)), int(round((sy - y0) / cell)))
    G = (int(round((gx - x0) / cell)), int(round((gy - y0) / cell)))
    for (ci, cj) in (S, G):
        for di in range(-2, 3):
            for dj in range(-2, 3):
                if 0 <= ci + di < nx and 0 <= cj + dj < ny:
                    blocked[(ci + di) * ny + cj + dj] = 0
    openq, came, cost = [(0, S)], {S: None}, {S: 0.0}
    while openq:
        _, cur = heapq.heappop(openq)
        if cur == G:
            break
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nb = (cur[0] + di, cur[1] + dj)
            if not (0 <= nb[0] < nx and 0 <= nb[1] < ny) or blocked[nb[0] * ny + nb[1]]:
                continue
            nc = cost[cur] + math.hypot(di, dj)
            if nc < cost.get(nb, 1e9):
                cost[nb] = nc
                came[nb] = cur
                heapq.heappush(openq, (nc + math.hypot(G[0] - nb[0], G[1] - nb[1]), nb))
    if G not in came:
        print(f'plan_path: no free path from {start} to {goal}; walking straight (check the layout)')
        return [(sx, sy), (gx, gy)]
    cells, c = [], G
    while c is not None:
        cells.append((x0 + c[0] * cell, y0 + c[1] * cell))
        c = came[c]
    pts = [(sx, sy)] + cells[::-1][1:-1] + [(gx, gy)]
    out, i = [pts[0]], 0                                  # string-pulling
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not sight(pts[i], pts[j]):
            j -= 1
        out.append(pts[j])
        i = j
    return out


def _resample(path, step=0.02):
    """Rounded corners (Chaikin) and points every `step` metres with their distance."""
    pts = [Vector((p[0], p[1], 0)) for p in path]
    for _ in range(3):
        if len(pts) < 3:
            break
        new = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            new += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        new.append(pts[-1])
        pts = new
    dist = [0.0]
    for a, b in zip(pts[:-1], pts[1:]):
        dist.append(dist[-1] + (b - a).length)
    return pts, dist


def _at(pts, dist, d):
    d = min(max(d, 0.0), dist[-1])
    for k in range(1, len(dist)):
        if dist[k] >= d:
            seg = dist[k] - dist[k - 1] or 1.0
            return pts[k - 1].lerp(pts[k], (d - dist[k - 1]) / seg)
    return pts[-1].copy()


def _heading_at(pts, dist, d, ahead=0.08):
    a, b = _at(pts, dist, d - ahead), _at(pts, dist, d + ahead)
    v = b - a
    return math.atan2(v.y, v.x) if v.length > 1e-5 else None


GAITS = {
    # phase offsets per leg, fraction of the cycle a foot is on the floor, lift height (m)
    'person': dict(offsets=(0.0, 0.5), stance=0.62, lift=0.07, stride=0.8, drop=0.055, reach=0.19),
    'cat': dict(offsets=(0.25, 0.75, 0.0, 0.5), stance=0.65, lift=0.025, stride=0.24, drop=0.038, reach=0.07),
}


def walk(c, t0, t1, goal=None, path=None, avoid=True, end_heading=None, radius=None, others=()):
    """Walk character c from where it is at t0 to `goal` (x, y), arriving at t1.
    Feet are planted on the floor with IK while the body moves (no sliding): each foot
    stays fixed in the world while it carries weight and steps to its next spot while
    the others hold. The stride follows the speed. With avoid=True the route goes around
    furniture, walls and doors (plan_path) and around the characters in `others` (where
    they stand at t0 and t1). Keys the rig's location and heading itself:
    do not key them inside [t0, t1]. Returns the path used."""
    rig = c['rig']
    sc = bpy.context.scene
    f0, f1 = round(t0 * FPS) + 1, round(t1 * FPS) + 1
    sc.frame_set(f0)
    start = (rig.location.x, rig.location.y)
    h0 = rig.rotation_euler.z
    size = rig.scale.x
    if path is None:
        r = radius or (0.2 if c['kind'] == 'person' else 0.13) * size
        obs = None
        if avoid and others:
            obs = floor_obstacles()
            for o in others:
                for tt in (t0, t1):
                    sc.frame_set(round(tt * FPS) + 1)
                    q = o['rig'].location
                    orad = (0.18 if o['kind'] == 'person' else 0.1) * o['rig'].scale.x
                    obs.append((q.x - orad, q.y - orad, q.x + orad, q.y + orad))
            sc.frame_set(f0)
        path = plan_path(start, goal, r, obs) if avoid else [start, goal]
    else:
        path = [start] + list(path)
    pts, dist = _resample(path)
    L = dist[-1]
    gait = dict(GAITS[c['kind']])
    T = max(t1 - t0, 0.2)
    acc = min(0.35, T / 3)
    vmax = L / (T - acc) if T > acc else L / T

    def s_of(t):                                        # distance along the path, eased start/stop
        t = min(max(t - t0, 0.0), T)
        if t < acc:
            return 0.5 * vmax / acc * t * t
        if t > T - acc:
            u = T - t
            return L - 0.5 * vmax / acc * u * u
        return 0.5 * vmax * acc + vmax * (t - acc)

    vref = (1.0 if c['kind'] == 'person' else 0.5) * size
    fast = min(1.0, max(0.0, vmax / vref - 1.0))               # 0 = walk, 1 = trot / brisk walk
    stride = gait['stride'] * size * min(1.0 + 0.3 * fast, max(0.6, vmax / vref))
    st, lift = gait['stance'] - 0.18 * fast, gait['lift'] * size     # faster: feet spend less time down
    reach = gait['reach'] * size                                  # how far ahead/behind the hip a foot can sit
    stride = min(stride, 2 * reach / st)
    n_cycles = max(1, round(L / stride + 0.5))
    stride = L / n_cycles if L > 1e-3 else stride

    heading = h0

    def head_at(d):
        h = _heading_at(pts, dist, d)
        return heading if h is None else h

    def ang(a, b):                                       # shortest signed turn from b to a
        return math.atan2(math.sin(a - b), math.cos(a - b))

    turn = (0.6 if c['kind'] == 'person' else 0.3) * size        # distance over which the body turns

    def body_h(d):
        """Body heading as a function of distance: turns from the start heading over the
        first `turn` metres and into end_heading over the last `turn` metres, so feet and body agree."""
        h = head_at(d) if L > 1e-3 else h0
        h = h0 + ang(h, h0) * (min(1.0, d / turn) if L > 1e-3 else 0.0)
        if end_heading is not None:
            k = min(1.0, max(0.0, (d - (L - turn)) / turn)) if L > turn else 1.0
            h = h + ang(end_heading, h) * k
        return h

    # body: location and heading per frame
    headings = {}
    prev = h0
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        d = s_of(t)
        p = _at(pts, dist, d)
        h = body_h(d)
        h = prev + ang(h, prev)
        prev = h
        headings[f] = h
        K.key_loc(rig, t, (p.x, p.y, rig.location.z))
        K.key_rot(rig, t, (0, 0, h))

    def plant(leg, d, h):
        base = _at(pts, dist, d)
        off = leg['rest'] * size
        ca, sa = math.cos(h), math.sin(h)
        return Vector((base.x + ca * off.x - sa * off.y, base.y + sa * off.x + ca * off.y, off.z))

    def foot_rot(leg, h):
        from mathutils import Matrix as M
        return (M.Rotation(h, 3, 'Z') @ leg['foot_rest']).to_euler() if leg['foot_rest'] is not None else None

    R = min(reach, st / 2 * stride * 1.15)         # the farthest a planted foot may sit from its hip

    def footfalls(off):
        """[(land_d, leave_d, plant_d)] for one leg: each foot lands under the hip at
        mid-stance; it starts planted at the start spot (lifting before it falls behind)
        and ends planted at the end spot (landing once the hip is close enough)."""
        falls = []
        for k in range(-2, n_cycles + 3):
            land, leave = (k - off) * stride, (k + st - off) * stride
            if leave > 1e-6 and land < L - 1e-6:
                falls.append([land, leave, min(max((land + leave) / 2, 0.0), L)])
        if not falls or falls[0][0] > 1e-6:
            falls.insert(0, [-1e9, 0.0, 0.0])                  # starts mid-swing: lift at once
        else:
            falls[0] = [-1e9, min(falls[0][1], R), 0.0]
        if falls[-1][1] < L - 1e-6:
            falls.append([L, 1e9, L])                          # lands as the body stops
        else:
            falls[-1] = [max(falls[-1][0], L - R), 1e9, L]
        gap = 0.6 * (1 - st) * stride                          # shortest swing, in path distance
        while len(falls) > 2 and falls[-1][0] - falls[-2][1] < gap:
            prev = falls[-2]
            prev[1] = falls[-1][0] - gap                       # lift the previous foot earlier
            if prev[1] <= max(prev[0], 0.0) + 1e-3:
                falls.pop(-2)                                  # no room for that step: skip it
                falls[-1][0] = max(falls[-1][0], falls[-2][1] + gap)
            else:
                break
        if len(falls) == 2 and falls[1][0] - falls[0][1] < 1e-3:
            falls[1][0] = falls[0][1] + 1e-3
        return falls

    def foot_at(falls, d):
        """(path distance of the spot, swing weight 0..1 or None when planted, next spot)."""
        for a, b in zip(falls, falls[1:] + [None]):
            if d <= a[1]:
                return a[2], None, None
            if b is not None and d < b[0]:
                w = (d - a[1]) / max(b[0] - a[1], 1e-6)
                return a[2], w, b[2]
        return falls[-1][2], None, None

    # feet: planted during stance, lifted arc during swing
    for leg, off in zip(c['legs'], gait['offsets']):
        tgt = leg['target']
        falls = footfalls(off)
        for f in range(f0 - 1, f1 + 2):
            t = (f - 1) / FPS
            d = s_of(t)
            if L < 1e-3 or f < f0 or f > f1:
                hh = body_h(d)
                pos, up = plant(leg, d, hh), 0.0
            else:
                da, w, db = foot_at(falls, d)
                if w is None:                              # planted: the foot sits where it landed
                    hh = body_h(da)
                    pos, up = plant(leg, da, hh), 0.0
                else:                                      # swinging to the next spot
                    ws = w * w * (3 - 2 * w)
                    pa, pb = plant(leg, da, body_h(da)), plant(leg, db, body_h(db))
                    pos = pa.lerp(pb, ws)
                    hh = body_h(da + (db - da) * ws)
                    up = lift * math.sin(math.pi * w) * (1 if (db - da) > 0.01 * size else 0)
            pos.z += up
            K.key_loc(tgt, t, tuple(pos))
            r = foot_rot(leg, hh)
            if r is not None:
                K.key_rot(tgt, t, tuple(r))
        for con in leg['cons']:
            for tt, v in ((t0 - 2 / FPS, 0.0), (t0, 1.0), (t1, 1.0), (t1 + 2 / FPS, 0.0)):
                con.influence = v
                con.keyframe_insert('influence', frame=round(tt * FPS) + 1)
    # upper body: arm swing and a small bob (person), tail sway (cat)
    for f in range(f0, f1 + 1):
        t = (f - 1) / FPS
        d = s_of(t)
        ph = 2 * math.pi * (d / stride)
        moving = min(1.0, (min(d, L - d) / (0.3 * stride + 1e-6))) if L > 1e-3 else 0.0
        v = (s_of(t + 0.5 / FPS) - s_of(t - 0.5 / FPS)) * FPS / max(vmax, 1e-6)
        drop = gait['drop'] * min(1.0, max(0.0, v)) ** 0.5     # bend the knees while moving (legs reach)
        if c['kind'] == 'person':
            a = 0.32 * moving * math.sin(ph)
            key_bone(rig, 'upper_arm.L', t, rot=(-a, 0, 0.06))
            key_bone(rig, 'upper_arm.R', t, rot=(a, 0, -0.06))
            key_bone(rig, 'forearm.L', t, rot=(0.15 + 0.15 * moving, 0, 0))
            key_bone(rig, 'forearm.R', t, rot=(0.15 + 0.15 * moving, 0, 0))
            key_bone(rig, 'hips', t, loc=(0, -drop - 0.015 * moving * abs(math.cos(ph)), 0),
                     rot=(0, 0, 0.05 * moving * math.sin(ph)))
            key_bone(rig, 'spine', t, rot=(0.05 * moving, -0.06 * moving * math.sin(ph), 0))
        else:
            key_bone(rig, 'tail2', t, rot=(0.3, 0, 0.25 * moving * math.sin(ph * 0.5)))
            key_bone(rig, 'hips', t, loc=(0, 0, -drop - 0.005 * moving * abs(math.cos(ph))))   # cat hips: local z is up
            key_bone(rig, 'head', t, rot=(0.04 * moving * math.sin(ph), 0, 0))
    return path


def collision_report(chars, t0, t1, camera=None, step=2, near=0.06, allow=()):
    """Print where characters overlap furniture or each other, or the camera is inside
    or too close to geometry, between t0 and t1. allow: (character name, t0, t1) spans
    where being inside an object is intended (a cat in its carrier). Returns the problems."""
    sc = bpy.context.scene
    problems = []
    for f in range(round(t0 * FPS) + 1, round(t1 * FPS) + 1, step):
        sc.frame_set(f)
        obs = floor_obstacles()
        t = (f - 1) / FPS
        bodies = []
        for c in chars:
            rig = c['rig']
            if any(n == rig.name and a <= t <= b for n, a, b in allow):
                continue
            r = (0.16 if c['kind'] == 'person' else 0.09) * rig.scale.x
            fwd = Vector((math.cos(rig.rotation_euler.z), math.sin(rig.rotation_euler.z), 0))
            centres = [rig.location.copy()] if c['kind'] == 'person' else \
                [rig.location + fwd * 0.12 * rig.scale.x, rig.location - fwd * 0.1 * rig.scale.x]
            bodies.append((rig.name, centres, r))
            for p in centres:
                for o in obs:
                    dx = max(o[0] - p.x, 0, p.x - o[2])
                    dy = max(o[1] - p.y, 0, p.y - o[3])
                    if dx * dx + dy * dy < (r * 0.8) ** 2:
                        problems.append((t, f'{rig.name} inside furniture/wall at ({p.x:.2f}, {p.y:.2f})'))
                        break
        for i in range(len(bodies)):
            for j in range(i + 1, len(bodies)):
                ni, ci, ri = bodies[i]
                nj, cj, rj = bodies[j]
                if min((a - b).length for a in ci for b in cj) < (ri + rj) * 0.8:
                    problems.append((t, f'{ni} overlaps {nj}'))
        if camera is not None:
            cp = camera.matrix_world.translation
            for ob in bpy.data.collections['ink'].all_objects:
                if ob.type != 'MESH':
                    continue
                inv = ob.matrix_world.inverted()
                lp = inv @ cp
                bb = ob.bound_box
                lo = Vector((min(v[0] for v in bb), min(v[1] for v in bb), min(v[2] for v in bb)))
                hi = Vector((max(v[0] for v in bb), max(v[1] for v in bb), max(v[2] for v in bb)))
                sx, sy, sz = ob.matrix_world.to_scale()
                pad = Vector((near / max(sx, 1e-6), near / max(sy, 1e-6), near / max(sz, 1e-6)))
                if all(lo[k] - pad[k] < lp[k] < hi[k] + pad[k] for k in range(3)):
                    problems.append((t, f'camera inside/too close to {ob.name}'))
    seen, out = set(), []
    for t, msg in problems:
        if msg not in seen:
            seen.add(msg)
            out.append((t, msg))
            print(f'  {t:5.2f}s  {msg}')
    print(f'collision_report: {len(out)} problem(s) between {t0:.2f}s and {t1:.2f}s')
    return out


def foot_slip_report(chars, t0, t1, tol=0.004):
    """Measure how far planted feet slide per frame (IK end vs floor) between t0 and t1.
    Prints the worst slide and IK miss per character; more than ~5 mm per frame shows."""
    sc = bpy.context.scene
    worst = {}
    for c in chars:
        rig = c['rig']
        prev = {}
        miss = slip = 0.0
        for f in range(round(t0 * FPS) + 1, round(t1 * FPS) + 1):
            sc.frame_set(f)
            for leg in c['legs']:
                if leg['cons'][0].influence < 0.99:
                    prev.pop(leg['bone'], None)
                    continue
                end = rig.matrix_world @ rig.pose.bones[leg['bone']].tail
                tgt = leg['target'].matrix_world.translation
                miss = max(miss, (end - tgt).length)
                down = tgt.z < leg['rest'].z * rig.scale.x + 0.002
                if down and leg['bone'] in prev:
                    slip = max(slip, (end.xy - prev[leg['bone']]).length)
                if down:
                    prev[leg['bone']] = end.xy.copy()
                else:
                    prev.pop(leg['bone'], None)
        worst[rig.name] = (slip, miss)
        flag = '  <-- check' if slip > tol else ''
        print(f'  {rig.name}: planted-foot slide {slip * 1000:.1f} mm/frame, IK miss {miss * 1000:.1f} mm{flag}')
    return worst
