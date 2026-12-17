"""Cast sheet: close-up stills of the toon_chars characters (shows the model level).
Usage: python3 cast_sheet.py [--out DIR]   -> DIR/cast_1.png ... cast_4.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import toon_kit as K
import toon_chars as C

OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.abspath('cast_out')
os.makedirs(OUT, exist_ok=True)
sc = K.new_scene()
K.setup_render(sc)
K.dollhouse(-4, 4, -3, 3)
K.wall((-4, 3), (0, 3), 2.6, '#BCCEAD')
K.wall((0, 3), (4, 3), 2.6, '#F1D9CF')
K.side_table((-1.6, 2.6, 0), top='#B2774E'); K.lamp((-1.6, 2.6, 0.59))
K.plant((1.6, 2.5, 0))
rug = K.disc((0, 0.4, 0.012), 1.0, K.rings()); rug.scale = (1.6, 1.2, 1)

a = C.person('ana', (-0.3, 1.0, 0), heading=-math.pi / 2 + 0.35, shirt='#E9A93A', trousers='#5B6472',
             hair='#8A4B2A', hair_style='bob')
C.pose(a, 0, **C.STAND, arms=((0.15, 0.4), (-0.1, 0.2)), head_tilt=0.05)
C.mouth(a, 0, 0.6)
b = C.person('leo', (0.3, 1.1, 0), heading=-math.pi / 2 - 0.35, shirt='#5BA89A', trousers='#2E3448',
             hair='#3B2A22', hair_style='short')
C.pose(b, 0, **C.STAND, arms=((0.3, 0.9), (0.0, 0.2)), head_tilt=0.1)
cats = [('orange', (-0.55, 0.0, 0), -1.25, 0.0, 1.05), ('tux', (-0.1, -0.15, 0), -1.75, 0.0, 1.0),
        ('grey', (0.32, -0.1, 0), -1.9, 0.0, 0.85), ('calico', (0.75, 0.05, 0), -2.1, 1.0, 1.0)]
made = []
for i, (coat, loc, hd, puff, size) in enumerate(cats):
    c = C.cat(f'cat{i}', coat, loc, heading=hd, size=size)
    C.cat_pose(c, 0, tail=0.7, head=0.15)
    if puff:
        C.cat_puff(c, 0, puff)
    made.append(c)
cam = K.Camera(sc, lens=32)
shots = [((0.0, -1.9, 1.4), (0.0, 1.0, 1.15)),          # owners, faces
         ((-0.33, -1.5, 0.45), (-0.33, 0.0, 0.2)),      # orange + tux
         ((0.52, -1.35, 0.42), (0.52, 0.0, 0.18)),      # grey kitten + hissing calico
         ((0.1, -3.0, 1.6), (0.1, 0.6, 0.55))]          # everyone
sc.frame_set(1)
for i, (loc, tgt) in enumerate(shots, 1):
    cam.ob.location = loc
    cam.target.location = tgt
    sc.render.filepath = os.path.join(OUT, f'cast_{i}.png')
    bpy.ops.render.render(write_still=True)
