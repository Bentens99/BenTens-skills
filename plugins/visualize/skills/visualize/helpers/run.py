#!/usr/bin/env python3
"""Render a /visualize scene, then run verify.py on the result.

usage: run.py SCENE_PY SCENE_CLASS (--draft | --final) [--expect-seconds N]

SCENE_PY lives in <project>/visualizations/YYYY-MM-DD_slug.py.
  draft -> <project>/visualizations/.cache/draft_<stem>.mp4   (480p15, for Claude only)
  final -> <project>/visualizations/<stem>.mp4               (1080p60, for the user)
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
HELPERS = SKILL / "helpers"
PY = sys.executable  # run.py is started with the skill's venv python (see .viz_config.json)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_py")
    ap.add_argument("scene_class")
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--draft", action="store_true")
    q.add_argument("--final", action="store_true")
    ap.add_argument("--expect-seconds", type=float, default=None)
    a = ap.parse_args()

    scene = Path(a.scene_py).resolve()
    outdir = scene.parent
    cache = outdir / ".cache"
    cache.mkdir(exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(HELPERS), VIZ_CACHE=str(cache), PYTHONWARNINGS="ignore")
    flag, res = ("-ql", "480p15") if a.draft else ("-qh", "1080p60")
    # --disable_caching: a cached animation skips its updaters, which silently corrupts
    # history-based drawings (traces, running averages) on re-renders. Found in cold-run test.
    cmd = [PY, "-m", "manim", flag, "--disable_caching", "--media_dir", str(cache / "media"),
           str(scene), a.scene_class]
    checks = cache / f"checks_{a.scene_class}.json"
    checks.unlink(missing_ok=True)  # never verify against a previous run's checks
    log = cache / f"render_{scene.stem}.log"
    with open(log, "w") as fh:
        rc = subprocess.run(cmd, env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
    if rc != 0:
        print(f"RENDER FAILED (exit {rc}). Last lines of {log}:")
        print("".join(open(log).readlines()[-25:]))
        sys.exit(rc)

    built = cache / "media" / "videos" / scene.stem / res / f"{a.scene_class}.mp4"
    if not built.exists() or not checks.exists():
        print(f"RENDER PRODUCED NO VIDEO/CHECKS (wrong scene class? not a VizScene?). See {log}:")
        print("".join(open(log).readlines()[-25:]))
        sys.exit(2)
    dest = (cache / f"draft_{scene.stem}.mp4") if a.draft else (outdir / f"{scene.stem}.mp4")
    shutil.copy2(built, dest)
    print(f"rendered: {dest}", flush=True)
    if a.final:  # partial movie files can reach hundreds of MB
        shutil.rmtree(built.parent / "partial_movie_files", ignore_errors=True)

    vcmd = [PY, str(HELPERS / "verify.py"), str(dest),
            str(checks), "--draft" if a.draft else "--final"]
    if a.expect_seconds:
        vcmd += ["--expect-seconds", str(a.expect_seconds)]
    sys.exit(subprocess.run(vcmd, env=env).returncode)


if __name__ == "__main__":
    main()
