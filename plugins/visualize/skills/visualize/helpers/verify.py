#!/usr/bin/env python3
"""Automated gate for a rendered /visualize video. Visual review comes after.

usage: verify.py VIDEO CHECKS_JSON (--draft | --final) [--expect-seconds N]

Does:
  1. probe (PyAV): resolution, fps, duration (vs --expect-seconds, +-20%)
  2. reads the scene's own checks (out-of-frame, possible caption overlaps)
  3. contact sheets: 1 frame / 3 s, 3x4 tiles, timestamp under each frame
  4. one full-size frame per beat (from self.beat() calls)
Writes everything to <VIDEO dir>/frames_<stem>/ and prints a report.
Exit 1 on a hard failure (wrong format, out-of-frame content, no frames).
"""
import argparse
import json
import sys
from pathlib import Path

import av  # PyAV ships with manim on every platform, so no ffmpeg binary is needed
from PIL import Image, ImageDraw


def probe(video):
    with av.open(str(video)) as c:
        s = c.streams.video[0]
        dur = c.duration / av.time_base if c.duration else float(s.duration * s.time_base)
        return s.width, s.height, round(float(s.average_rate)), float(dur)


def grab(video, times):
    """{t: PIL image} for each requested time, in one sequential decode."""
    want = sorted(set(round(t, 3) for t in times))
    got, i = {}, 0
    with av.open(str(video)) as c:
        last = None
        for fr in c.decode(video=0):
            last = fr
            while i < len(want) and fr.time is not None and fr.time >= want[i] - 1e-6:
                got[want[i]] = fr.to_image()
                i += 1
            if i == len(want):
                break
        while i < len(want) and last is not None:  # times past the end: use the last frame
            got[want[i]] = last.to_image()
            i += 1
    return got


def contact_sheets(video, duration, outdir, every=3.0, cols=3, rows=4, w=640):
    times, t = [], min(0.5, duration / 2)
    while t < duration:
        times.append(t)
        t += every
    imgs = grab(video, times)
    tiles = []
    for t in times:
        im = imgs[round(t, 3)].convert("RGB")
        tiles.append((t, im.resize((w, round(im.height * w / im.width)))))
    sheets = []
    per = cols * rows
    for s in range(0, len(tiles), per):
        chunk = tiles[s:s + per]
        tw, th = chunk[0][1].size
        lab = 22
        sheet = Image.new("RGB", (cols * tw, rows * (th + lab)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for k, (t, im) in enumerate(chunk):
            x, y = (k % cols) * tw, (k // cols) * (th + lab)
            sheet.paste(im, (x, y))
            d.text((x + 6, y + th + 4), f"{int(t // 60)}:{t % 60:04.1f}", fill=(255, 255, 0))
        p = outdir / f"sheet_{s // per + 1:02d}.png"
        sheet.save(p)
        sheets.append(p)
    return sheets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("checks")
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--draft", action="store_true")
    q.add_argument("--final", action="store_true")
    ap.add_argument("--expect-seconds", type=float)
    a = ap.parse_args()

    video = Path(a.video)
    # drafts already live in .cache; finals sit in the user's folder, so frames go to .cache
    base = video.parent if a.draft else video.parent / ".cache"
    outdir = base / ("frames_" + video.stem)
    outdir.mkdir(parents=True, exist_ok=True)
    fail, warn = [], []

    w, h, fps, dur = probe(video)
    want = (854, 480, 15) if a.draft else (1920, 1080, 60)
    if (w, h, fps) != want:
        fail.append(f"format {w}x{h}@{fps}, expected {want[0]}x{want[1]}@{want[2]}")
    if a.expect_seconds and not (0.8 * a.expect_seconds <= dur <= 1.2 * a.expect_seconds):
        warn.append(f"duration {dur:.1f}s vs planned {a.expect_seconds:.0f}s")

    checks = {"beats": [], "issues": []}
    cp = Path(a.checks)
    if cp.exists():
        checks = json.loads(cp.read_text())
    else:
        warn.append("no checks json (scene not a VizScene?)")
    for i in checks["issues"]:
        msg = f"{i['t']:6.2f}s {i['kind']} {i['mob']} {i.get('box', '')}"
        (fail if i["kind"] == "out_of_frame" else warn).append(msg)

    sheets = contact_sheets(video, dur, outdir)
    beat_frames = []
    bt = [max(min(b["t"], dur - 0.05) - 0.03, 0) for b in checks["beats"]]
    imgs = grab(video, bt)
    for k, (b, t) in enumerate(zip(checks["beats"], bt)):
        p = outdir / f"beat_{k + 1:02d}_{b['name']}.png"
        imgs[round(t, 3)].save(p)
        beat_frames.append(p)
    if not sheets:
        fail.append("no frames extracted")

    print(f"video   : {video}  {w}x{h}@{fps}  {dur:.1f}s")
    print(f"sheets  : {', '.join(str(s) for s in sheets)}")
    print(f"beats   : {len(beat_frames)} frames in {outdir}")
    for m in fail:
        print(f"FAIL    : {m}")
    for m in warn:
        print(f"WARN    : {m}")
    print("AUTOMATED GATE:", "FAIL" if fail else "PASS (now inspect sheets and beat frames)")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
