"""Check that Blender works headless and renders the toon look (flat colour + ink outline).
Run with the bpy venv's python, or `blender -b --python check_blender.py`."""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import toon_kit as K  # noqa: E402

sc = K.new_scene()
K.setup_render(sc)
K.dollhouse(-2, 2, -2, 2)
K.wall((-2, 2), (2, 2), 2.4, '#BCCEAD')
c = K.cat('c', 'tabby', (0, 0, 0))
cam = K.Camera(sc)
cam.key(0, (2.5, -4.5, 2.2), (0, 0, 0.4))
out = os.path.join(tempfile.mkdtemp(), 'check.png')
sc.render.filepath = out
t = time.time()
bpy.ops.render.render(write_still=True)
dt = time.time() - t
ok = os.path.exists(out) and os.path.getsize(out) > 10000
print(f"Blender {bpy.app.version_string}: toon test frame {'OK' if ok else 'FAILED'} in {dt:.1f} s -> {out}")
sys.exit(0 if ok else 1)
