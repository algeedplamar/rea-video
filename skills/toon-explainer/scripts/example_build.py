"""Example build: a 10 s one-take toon short (new cat let loose -> hiss -> rewind -> own room -> door shut).
Usage:  python3 example_build.py [--out DIR] [--frames 1.0 3.5 ...] [--from T] [--to T] [--check]
(Split --from/--to across several processes to use every CPU core.)
Renders PNG frames to DIR/frames (default ./toon_out). See SKILL.md for the edit.

Original notes:: new cat let loose -> hiss -> (rewind) -> own room -> door shut.
Scene time (rendered): 0-9.0 s. Edit: scene[0,4.4) + reverse(scene[2.4,4.4)) at 2x + scene[4.4,9.0]."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toon_kit as K
import toon_chars as C
import bpy

OUT = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.abspath('toon_out')
os.makedirs(OUT, exist_ok=True)

sc = K.new_scene()
K.setup_render(sc)

# ---------------- set
K.dollhouse(-4, 4, -3, 3)
H = 2.6
K.wall((-4, 3), (0.5, 3), H, '#BCCEAD')
K.wall((0.5, 3), (4, 3), H, '#F1D9CF')
K.wall((-4, -3), (-4, 3), H, '#A8BEAF')
K.wall((0.5, 3), (0.5, -1.3), H, '#ECE0D0', doors=[(2.2, 1.0, 2.1)])      # door gap y 0.8 .. -0.2

# living room
K.box((-1.9, 2.92, 1.1), (2.2, 0.04, 2.2), '#D9876A', line=True)                      # terracotta arch panel
K.cyl((-1.9, 2.92, 2.2), 1.1, 0.04, '#D9876A', rot=(math.pi / 2, 0, 0), verts=64)
K.picture((-2.35, 2.88, 1.6), (0.42, 0.56), art='#8DAE7E'); K.picture((-1.5, 2.88, 1.65), (0.52, 0.4), art='#E9C25A')
sofa = K.empty('sofa', (-1.8, 2.35, 0))
K.box((0, 0.25, 0.62), (2.4, 0.35, 0.8), '#B2774E', sofa, bevel=0.08)
K.box((0, -0.05, 0.3), (2.4, 0.9, 0.45), '#B2774E', sofa, bevel=0.08)
for x in (-1.2, 1.2):
    K.box((x, 0, 0.42), (0.28, 1.0, 0.7), '#D59D74', sofa, bevel=0.08)
for i, c in enumerate(('#ECE0D0', '#E9C25A', '#8DAE7E')):
    K.box((-0.65 + i * 0.65, 0.12, 0.78), (0.55, 0.2, 0.42), c, sofa, bevel=0.08)
K.contact_shadow((-1.8, 2.2, 0), 1.4, 0.4)
rug = K.disc((-1.8, 0.2, 0.012), 1.0, K.rings(), line=True); rug.scale = (1.55, 1.15, 1)
tree = K.empty('tree', (-3.4, 2.2, 0))
K.box((0, 0, 0.05), (0.6, 0.6, 0.1), '#ECE0D0', tree, bevel=0.03)
K.cyl((0, 0, 0.8), 0.07, 1.5, '#D59D74', tree)
K.cyl((0, 0, 0.85), 0.3, 0.06, '#ECE0D0', tree); K.cyl((0, 0, 1.55), 0.34, 0.06, '#ECE0D0', tree)
K.side_table((-0.45, 2.6, 0), top='#26262B'); K.lamp((-0.45, 2.6, 0.59))
K.plant((-3.6, 0.9, 0))
K.picture((-3.93, 0.2, 1.5), (0.5, 0.4), wall_axis='x', art='#D9876A')
K.door_frame((0.5, 0.3), 1.0, 2.1, wall_axis='x')
K.mirror((-0.6, 2.9, 1.55), radius=0.28)

# carrier (door opens toward +x)
car = K.empty('carrier', (-2.65, 0.2, 0))
K.box((0, 0, 0.27), (0.75, 0.5, 0.5), '#24304A', car, bevel=0.05)
K.box((0, 0, 0.56), (0.78, 0.53, 0.1), '#F6F3EF', car, bevel=0.04)
K.box((0, 0, 0.66), (0.12, 0.3, 0.06), '#3F7FC1', car, bevel=0.02)
K.contact_shadow((-2.65, 0.2, 0), 0.5, 0.35)
cdoor = K.empty('cdoor', (0.38, -0.22, 0.05), car)
K.box((0, 0.22, 0.2), (0.03, 0.44, 0.4), '#3A3A40', cdoor)

# bedroom
K.window((1.7, 2.94, 1.5), 1.0, 1.1)
K.side_table((2.0, 2.65, 0)); K.lamp((2.0, 2.65, 0.59))
hour, minute = K.wall_clock((3.0, 2.92, 2.0))
bed = K.empty('bed', (3.1, 1.9, 0))
K.box((0, 0, 0.25), (1.6, 2.0, 0.4), '#B2774E', bed, bevel=0.04)
K.box((0, -0.05, 0.52), (1.55, 1.85, 0.2), '#E9C25A', bed, bevel=0.06)
K.box((0, 0.95, 0.65), (1.6, 0.12, 0.9), '#B2774E', bed, bevel=0.03)
K.box((0, 0.62, 0.68), (0.8, 0.35, 0.14), '#F6F3EF', bed, bevel=0.06)
K.contact_shadow((3.1, 1.9, 0), 1.0, 1.2)
K.bowl((1.25, 1.95), '#6FA8D6', '#C9A26B'); K.bowl((1.6, 1.95), '#F4F1EA', '#CFE6EE')
K.litter_box((3.3, -0.6, 0))
rug2 = K.disc((2.1, 0.5, 0.012), 0.9, K.rings()); rug2.scale = (1.3, 1.0, 1)
K.plant((3.7, 0.9, 0), height=0.7)

# room door: hinge on the living side at y=-0.2, panel along +y, opens into the living room
dh = K.empty('door_hinge', (0.38, -0.2, 0))
K.box((0, 0.5, 1.04), (0.06, 0.98, 2.06), '#2F7F7A', dh)
K.box((-0.035, 0.5, 1.5), (0.01, 0.7, 0.7), '#6DBFA6', dh); K.box((-0.035, 0.5, 0.6), (0.01, 0.7, 0.7), '#6DBFA6', dh)
K.ball((-0.06, 0.88, 1.0), 0.04, '#E9C25A', dh)
K.key_rot(dh, 0, (0, 0, 3.0)); K.key_rot(dh, 7.1, (0, 0, 3.0)); K.key_rot(dh, 7.7, (0, 0, 0))   # opens flat against the wall

# ---------------- characters
tab = C.cat('resident', 'orange', (0.2, -1.9, 0), heading=math.radians(140), size=1.1)
kit = C.cat('kit', 'grey', (-2.65, 0.2, 0), heading=0.0, size=0.85)
kit2 = C.cat('kit2', 'grey', (1.6, 0.6, 0), heading=math.radians(-120), size=0.85)
woman = C.person('owner', (-1.75, 0.05, 0), heading=math.pi, shirt='#E9A93A', trousers='#5B6472',
                 hair='#8A4B2A', hair_style='bob')

def cat_state(c, t, loc, heading, puff=0.0):
    K.key_loc(c['rig'], t, loc); K.key_rot(c['rig'], t, (0, 0, heading)); C.cat_puff(c, t, puff)

# B1 0-2.4: owner kneels by the carrier and opens it; the resident cat walks over
C.pose(woman, 0, **C.KNEEL, arms=((0.4, 0.3), (0.2, 0.2)))
C.pose(woman, 1.0, **C.KNEEL, arms=((1.2, 0.2), (0.3, 0.3)))
C.pose(woman, 1.6, **C.KNEEL, arms=((1.0, 0.1), (0.3, 0.3)))
K.key_rot(cdoor, 0, (0, 0, 0)); K.key_rot(cdoor, 1.2, (0, 0, 0)); K.key_rot(cdoor, 1.7, (0, 0, 1.9))     # swings back along the carrier's side
cat_state(tab, 0, (0.2, -1.9, 0), math.radians(150))
C.walk(tab, 0, 2.2, goal=(-0.95, -0.95), end_heading=math.radians(165), others=[woman])   # IK feet, no sliding
C.cat_puff(tab, 2.4, 0.0)
cat_state(kit, 0, (-2.65, 0.2, 0), 0.0)
cat_state(kit, 2.4, (-2.65, 0.2, 0), 0.0)
# B2 2.4-4.4: kitten steps out, both puff and hiss
C.walk(kit, 2.4, 3.0, goal=(-2.0, -0.4), end_heading=math.radians(-25), others=[woman])
for c in (kit, tab):
    C.cat_puff(c, 3.0, 0.0); C.cat_puff(c, 3.25, 1.0); C.cat_puff(c, 3.4, 1.0, 0.6); C.cat_puff(c, 3.55, 1.0, 1.0)
    C.cat_puff(c, 3.75, 1.0, 0.7); C.cat_puff(c, 4.3667, 1.0, 0.9)
C.pose(woman, 3.2, **C.KNEEL, arms=((0.9, 0.1), (0.3, 0.3)))
C.pose(woman, 3.6, **dict(C.KNEEL, lean=0.1, head_tilt=-0.2), arms=((0.6, 1.2), (0.6, 1.2)))
C.pose(woman, 4.3667, **dict(C.KNEEL, lean=0.1, head_tilt=-0.2), arms=((0.6, 1.2), (0.6, 1.2)))
K.key_loc(kit['rig'], 4.3667, (-2.0, -0.4, 0)); K.key_rot(kit['rig'], 4.3667, (0, 0, math.radians(-25)))  # hold
# reset at 4.4 to the 2.4 state (the edit rewinds to here)
cat_state(kit, 4.4, (-2.65, 0.2, 0), 0.0)
cat_state(tab, 4.4, (-0.95, -0.95, 0), math.radians(165))
C.walk(tab, 4.6, 6.0, goal=(-2.3, 1.4), end_heading=math.radians(110), others=[woman])
C.pose(woman, 4.4, **C.KNEEL, arms=((1.0, 0.1), (0.3, 0.3)))
# owner gets up and walks to the room door while the camera is in the bedroom
C.pose(woman, 4.9, **C.STAND)
K.key_loc(woman['rig'], 4.4, (-1.75, 0.05, 0)); K.key_rot(woman['rig'], 4.4, (0, 0, math.pi))
C.walk(woman, 5.0, 6.4, goal=(-0.6, -0.95), end_heading=math.radians(40))
C.pose(woman, 6.6, **C.STAND)
C.pose(woman, 7.1, **C.STAND, arms=((1.3, 0.1), (0.1, 0.1)))
C.pose(woman, 7.7, **C.STAND, arms=((0.7, 0.2), (0.1, 0.1)))
# kitten in its own room
cat_state(kit2, 4.4, (1.6, 0.6, 0), math.radians(-120))
C.walk(kit2, 4.6, 5.6, goal=(1.45, 1.35), end_heading=math.radians(-80))

# ---------------- one camera
cam = K.Camera(sc, lens=28)
cam.key(0.0, (1.6, -6.4, 3.2), (-1.8, 0.4, 0.5))
cam.key(2.4, (0.3, -4.7, 2.2), (-1.9, 0.1, 0.45))
cam.key(3.2, (-1.3, -3.5, 1.1), (-1.6, -0.5, 0.4))
cam.key(4.3667, (-1.45, -3.2, 0.95), (-1.6, -0.5, 0.4))
cam.key(4.4, (0.3, -4.7, 2.2), (-1.9, 0.1, 0.45))                # = 2.4, where the rewind lands
cam.key(5.2, (0.9, -3.0, 3.8), (1.6, 0.6, 0.6))                  # crane up over the wall
cam.key(6.0, (1.7, -1.3, 1.5), (1.5, 1.2, 0.3))                  # settle on the kitten
cam.key(6.3, (1.3, 0.3, 1.3), (2.4, 0.6, 0.6))
cam.key(6.65, (-0.95, 0.35, 1.4), (0.6, 0.3, 0.95))               # back out through the doorway, still facing the room
cam.key(7.05, (-2.0, -0.8, 1.5), (0.4, 0.25, 0.95))
cam.key(9.0, (-2.9, -1.3, 1.6), (0.3, 0.2, 1.0))

if __name__ == '__main__':
    if '--check' in sys.argv:                        # collisions of characters and camera, no render
        C.collision_report([tab, kit, kit2, woman], 0, 9.0, camera=cam.ob, allow=[('kit', 0, 2.7), ('kit', 4.4, 9.0)])  # in the carrier
        C.foot_slip_report([tab, kit, kit2, woman], 0, 9.0)
    elif '--frames' in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index('--frames') + 1:]]:
            sc.frame_set(round(t * K.FPS) + 1)
            sc.render.filepath = os.path.join(OUT, f'still_{t:.2f}.png')
            bpy.ops.render.render(write_still=True)
    else:
        os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
        t0 = float(sys.argv[sys.argv.index('--from') + 1]) if '--from' in sys.argv else 0.0
        t1 = float(sys.argv[sys.argv.index('--to') + 1]) if '--to' in sys.argv else 9.0
        K.render_frames(sc, os.path.join(OUT, 'frames'), t0, t1)
