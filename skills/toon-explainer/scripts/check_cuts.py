#!/usr/bin/env python3
"""Tell hard cuts apart from fast camera moves.

A hard cut is one frame whose difference from the previous frame is large
and much larger than its neighbours'. A whip-pan, orbit or push-in spreads
the same change over several frames. On the 3D toon reference this finds
0 hard cuts in 162 s, so the whole video is one continuous camera.

Usage: check_cuts.py video.mp4 [--min-diff 12] [--isolation 2.5]
Needs ffmpeg and numpy.
"""
import argparse
import subprocess
import sys

import numpy as np

W, H = 72, 128


def frame_diffs(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
        capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    return np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))


def fps_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    n, d = out.split("/")
    return float(n) / float(d)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video")
    p.add_argument("--min-diff", type=float, default=12.0, help="mean grey-level change a cut must reach (0-255)")
    p.add_argument("--isolation", type=float, default=2.5, help="how many times larger than both neighbours")
    a = p.parse_args(argv)

    d = frame_diffs(a.video)
    fps = fps_of(a.video)
    cuts = [i for i in range(1, len(d) - 1)
            if d[i] > a.min_diff and d[i] / max(d[i - 1], d[i + 1], 0.5) > a.isolation]
    moving = float((d > 8).mean() * 100)
    dur = (len(d) + 1) / fps
    print(f"{a.video}: {dur:.1f} s, {len(cuts)} hard cut(s); camera moving fast on {moving:.0f}% of frames")
    for i in cuts:
        print(f"  cut at {(i + 1) / fps:.2f} s (change {d[i]:.1f})")
    if not cuts:
        print("  one continuous camera (a oner): plan camera beats, not shots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
