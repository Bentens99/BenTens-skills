#!/usr/bin/env python3
"""Preflight for /visualize. Run with the python named in .viz_config.json (see vizpaths.py).
Checks the packages, video decoding (PyAV), a mathtext equation, caption text in the
configured font, and a colored eqc. Prints one line per check; exit 1 on failure.
Writes only to a temporary folder. If it fails, run helpers/setup_env.py again.
"""
import os
import shutil
import sys
import tempfile
import warnings
from importlib.metadata import version
from pathlib import Path

warnings.filterwarnings("ignore")
WANT = {"manim": "0.22.1"}
results = []


def check(name, fn):
    try:
        info = fn()
        results.append((True, name, info or ""))
    except Exception as ex:  # report every failure, do not stop at the first
        results.append((False, name, f"{type(ex).__name__}: {ex}"))


def pkgs():
    got = {p: version(p) for p in ("manim", "numpy", "matplotlib", "manimpango", "Pillow", "av")}
    for p, v in WANT.items():
        if got[p] != v:
            raise RuntimeError(f"{p} {got[p]} installed, skill is verified on {v}")
    return ", ".join(f"{k} {v}" for k, v in got.items())


def config_file():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vizpaths import CONFIG as cfg
    if not cfg.exists():
        raise RuntimeError("no .viz_config.json: run helpers/setup_env.py")
    import json
    c = json.loads(cfg.read_text())
    return f"font {c.get('heb_font')!r}, captions {c.get('caption_lang')}, python {c.get('python')}"


def main():
    check("python packages", pkgs)
    check("machine config", config_file)
    tmp = Path(tempfile.mkdtemp(prefix="viz_doctor_"))
    os.environ["VIZ_CACHE"] = str(tmp)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from manim import config
        config.media_dir = str(tmp / "media")
        import vizkit as v
        check("equation (mathtext)", lambda: f"{len(v.eq(r'\frac{s_2-s_1}{c}').submobjects)} shapes")
        check("caption text (heb)", lambda: f"{len(v.heb('תוספת שלום' if v.CAPTION_LANG == 'he' else 'hello world').submobjects)} glyphs, font {v.HEB_FONT!r}")
        check("colored equation (eqc)",
              lambda: f"{len(v.eqc([('I_1', v.C1), '+', (r'2\sqrt{I_1I_2}', v.CX)]))} pieces")
        check("Hebrew glyph guard", lambda: _expect_error(v.heb, "זווית θ"))
    except Exception as ex:
        results.append((False, "import vizkit", f"{type(ex).__name__}: {ex}"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for ok, name, info in results:
        print(f"{'OK  ' if ok else 'FAIL'} {name}: {info}")
    bad = [r for r in results if not r[0]]
    print("DOCTOR:", "FAIL, see SKILL.md 'Environment repair'" if bad else "ALL OK")
    sys.exit(1 if bad else 0)


def _expect_error(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return "blocks Greek inside Hebrew"
    raise RuntimeError("guard did not fire")


if __name__ == "__main__":
    main()
