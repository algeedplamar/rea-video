"""Export a toon-explainer scene to ONE interactive HTML preview (Three.js, opens on a phone).

It runs your build script (without rendering), exports the whole scene with its animation
as glTF, samples the camera on every frame, and writes a single self-contained .html with:
toon shading in the same palette, ink outlines, the one-take camera, a timeline to scrub,
the rewind ◀◀, word-by-word captions with yellow keywords, and a free orbit camera that
shows the camera path. Use it to approve blocking and camera before the long Cycles render.

Usage (same Python that runs the build, e.g. ~/.toon-blender/bin/python):
    python3 preview_export.py build.py --out preview.html \
        [--words words.json] [--keywords "porta fechada" ...] \
        [--edit "0-4.4,4.3667-2.4@2,4.4-9"] [--title "Meu vídeo"] [--start 0] [--end 9]

--edit lists the scene-time pieces in the order the final video plays them, comma separated.
"a-b" plays scene time a to b; when a > b it plays backwards and shows the ◀◀ icon; "@k" plays
it k times faster. Default: the whole frame range once. --words is the same words.json that
captions.py reads (times are in video time, after the edit).
The build script must keep its rendering under `if __name__ == '__main__':`.
"""
import argparse
import base64
import json
import math
import os
import runpy
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def lin2hex(c):
    def s(v):
        v = max(0.0, min(1.0, v)) ** (1 / 2.2)     # toon_kit.srgb() uses a 2.2 power
        return round(v * 255)
    return '#%02X%02X%02X' % (s(c[0]), s(c[1]), s(c[2]))


def describe(mat):
    """Turn a toon_kit/toon_chars node material into a small recipe the viewer can redraw."""
    name = mat.name
    nodes = mat.node_tree.nodes if mat.node_tree else []
    ramps = [n for n in nodes if n.type == 'VALTORGB']
    mixes = [n for n in nodes if n.type == 'MIX' and n.blend_type == 'MULTIPLY']

    def ramp_cols(r):
        return [lin2hex(e.color) for e in r.color_ramp.elements]

    if name.startswith('shadow'):
        return {'kind': 'shadow'}
    if name.startswith('toon_') or name.startswith('char_'):
        col = lin2hex(mixes[0].inputs['A'].default_value) if mixes else name.split('_', 1)[1][:7]
        return {'kind': 'char' if name.startswith('char_') else 'flat', 'color': col}
    if name.startswith('wood'):
        br = next(n for n in nodes if n.type == 'TEX_BRICK')
        line = next(r for r in ramps if r.color_ramp.interpolation == 'CONSTANT' and len(r.color_ramp.elements) == 2 and r.color_ramp.elements[1].position < 0.2)
        wv = next(n for n in nodes if n.type == 'TEX_WAVE')
        return {'kind': 'wood', 'base': ramp_cols(line)[1], 'grain': ramp_cols(line)[0],
                'seam': lin2hex(br.inputs['Mortar'].default_value), 'plank': br.inputs['Row Height'].default_value,
                'length': br.inputs['Brick Width'].default_value, 'scale': wv.inputs['Scale'].default_value}
    if name.startswith('rug'):
        wv = next(n for n in nodes if n.type == 'TEX_WAVE')
        c = ramp_cols(ramps[0])
        return {'kind': 'rings', 'base': c[1], 'line': c[0], 'scale': wv.inputs['Scale'].default_value}
    if name.startswith('tiles'):
        br = next(n for n in nodes if n.type == 'TEX_BRICK')
        return {'kind': 'tiles', 'base': lin2hex(br.inputs['Color1'].default_value),
                'grout': lin2hex(br.inputs['Mortar'].default_value), 'size': 1 / br.inputs['Scale'].default_value}
    if name.startswith('stripes_') or name.startswith('fur_'):
        wv = next(n for n in nodes if n.type == 'TEX_WAVE')
        r = ramps[0]
        c = ramp_cols(r)
        return {'kind': 'fur' if name.startswith('fur_') else 'stripes', 'base': c[1], 'stripe': c[0],
                'width': r.color_ramp.elements[1].position, 'scale': wv.inputs['Scale'].default_value}
    # unknown material: use its viewport colour
    return {'kind': 'flat', 'color': lin2hex(mat.diffuse_color)}


def parse_edit(spec, t0, t1):
    if not spec:
        return [[t0, t1, 1.0]]
    out = []
    for part in spec.split(','):
        part = part.strip()
        speed = 1.0
        if '@' in part:
            part, sp = part.split('@')
            speed = float(sp)
        a, b = part.split('-')
        out.append([float(a), float(b), speed])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('build')
    ap.add_argument('--out', default='preview.html')
    ap.add_argument('--words')
    ap.add_argument('--keywords', nargs='*', default=[])
    ap.add_argument('--edit')
    ap.add_argument('--title', default='Prévia toon')
    ap.add_argument('--start', type=float)
    ap.add_argument('--end', type=float)
    args, rest = ap.parse_known_args()

    import bpy
    sys.argv = [args.build] + rest
    sys.path.insert(0, os.path.dirname(os.path.abspath(args.build)))
    runpy.run_path(args.build, run_name='toon_preview')
    import toon_kit as K

    from mathutils import Quaternion
    TO_YUP = Quaternion((1, 0, 0), -math.pi / 2)
    sc = bpy.context.scene
    fps = sc.render.fps or K.FPS
    # frame range: from the camera's keys unless given
    cam = sc.camera
    keys = []
    if cam and cam.animation_data and cam.animation_data.action:
        try:
            curves = cam.animation_data.action.fcurves
        except AttributeError:                       # Blender 4.4+ layered actions
            curves = [fc for l in cam.animation_data.action.layers for s in l.strips
                      for cb in s.channelbags for fc in cb.fcurves]
        for fc in curves:
            keys += [k.co[0] for k in fc.keyframe_points]
    f0 = int(round(args.start * fps)) + 1 if args.start is not None else int(min(keys)) if keys else sc.frame_start
    f1 = int(round(args.end * fps)) + 1 if args.end is not None else int(max(keys)) if keys else sc.frame_end
    sc.frame_start, sc.frame_end = f0, f1

    # materials -> recipes; give every object a stable id so the viewer can draw object outlines
    recipes = {}
    noline = set(o.name for o in bpy.data.collections['noline'].all_objects) if 'noline' in bpy.data.collections else set()
    for i, ob in enumerate(o for o in sc.objects if o.type in ('MESH', 'CURVE')):
        ob['toon_line'] = 0 if ob.name in noline else 1
        ob['toon_id'] = i + 1
        for slot in ob.material_slots:
            m = slot.material
            if m and m.name not in recipes:
                recipes[m.name] = describe(m)

    # sample the camera (world matrix + vertical fov) on every frame
    cam_frames = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        mw = cam.matrix_world
        loc = mw.to_translation()
        q = TO_YUP @ mw.to_quaternion()
        d = cam.data
        aspect = sc.render.resolution_x / sc.render.resolution_y
        if d.sensor_fit == 'VERTICAL' or (d.sensor_fit == 'AUTO' and aspect < 1):
            vfov = 2 * math.atan((d.sensor_height if d.sensor_fit == 'VERTICAL' else d.sensor_width) / 2 / d.lens)
        else:
            vfov = 2 * math.atan(d.sensor_width / 2 / d.lens / aspect)
        # Blender z-up -> three y-up: (x, y, z) -> (x, z, -y); both cameras look down their local -z
        cam_frames.append([round(loc.x, 4), round(loc.z, 4), round(-loc.y, 4),
                           round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5), round(math.degrees(vfov), 3)])
    sc.frame_set(f0)

    tmp = tempfile.mkdtemp()
    glb = os.path.join(tmp, 'scene.glb')
    cam.hide_render = True
    exp = dict(filepath=glb, export_format='GLB', export_extras=True, export_animations=True,
               export_force_sampling=True, export_frame_range=True, export_cameras=False, export_lights=False,
               export_apply=True, export_yup=True, export_skins=True, export_morph=True,
               export_animation_mode='SCENE', export_materials='EXPORT', export_image_format='NONE')
    try:
        bpy.ops.export_scene.gltf(**exp)
    except TypeError:
        exp.pop('export_animation_mode', None)
        bpy.ops.export_scene.gltf(**exp)
    with open(glb, 'rb') as fh:
        glb_b64 = base64.b64encode(fh.read()).decode()

    words = []
    if args.words:
        with open(args.words) as fh:
            data = json.load(fh)
        data = data.get('words', data) if isinstance(data, dict) else data
        words = [[w.get('word', w.get('text', '')), float(w['start']), float(w['end'])] for w in data]

    meta = {
        'title': args.title, 'fps': fps, 'f0': f0, 'f1': f1,
        'w': sc.render.resolution_x, 'h': sc.render.resolution_y,
        'bg': lin2hex(sc.world.node_tree.nodes['Background'].inputs['Color'].default_value) if sc.world and sc.world.node_tree else '#E3DED6',
        'cam': cam_frames, 'materials': recipes,
        'edit': parse_edit(args.edit, (f0 - 1) / fps, (f1 - 1) / fps),
        'words': words, 'keywords': args.keywords,
    }
    with open(os.path.join(HERE, 'preview_template.html')) as fh:
        html = fh.read()
    html = html.replace('__TITLE__', args.title.replace('<', '&lt;'))
    html = html.replace('/*__META__*/null', json.dumps(meta, separators=(',', ':')).replace('</', '<\\/'))
    html = html.replace('__GLB__', glb_b64)
    with open(args.out, 'w') as fh:
        fh.write(html)
    print(f'Preview written: {args.out} ({os.path.getsize(args.out) / 1e6:.1f} MB, frames {f0}-{f1})')


if __name__ == '__main__':
    main()
