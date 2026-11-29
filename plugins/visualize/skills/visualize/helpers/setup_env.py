#!/usr/bin/env python3
"""Set up everything /visualize needs on this computer. Safe to run again.

Runs with any Python 3.8+ (standard library only). Steps:
  1. uv: found, or downloaded from astral.sh into the user's home (no admin rights)
  2. system libraries: none on Windows; cairo + pkg-config on macOS (Homebrew);
     cairo + pango dev packages on Linux (needs sudo, so it prints the command)
  3. Python 3.12 venv in <data>/.venv (uv downloads Python itself if needed)
  4. pinned packages: manim, numpy, matplotlib
  5. picks a font that renders Hebrew, writes <data>/.viz_config.json
     (<data> = the skill folder, or a fixed folder for plugin installs: see vizpaths.py)
  6. runs doctor.py

usage: setup_env.py [--yes] [--lang he|en] [--venv PATH]
  --yes    do not ask before downloading (the skill passes it after the user agreed in chat)
  --lang   caption language, default he
  --venv   use or create the venv at PATH instead of <data>/.venv
Exit codes: 0 ready, 2 user declined, 3 a system step needs the user (command printed).
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "helpers"))
from vizpaths import CONFIG, DATA, VENV  # noqa: E402
PINS = ["manim==0.22.1", "numpy==2.5.4", "matplotlib==3.11.2"]
PY_VERSION = "3.12"
OS = platform.system()  # Darwin, Linux, Windows
FONTS = ["Arial Hebrew", "Arial", "David", "Noto Sans Hebrew", "Noto Sans", "DejaVu Sans",
         "Liberation Sans", "Segoe UI", "FreeSans"]


def say(msg):
    print(f"[visualize setup] {msg}", flush=True)


def ask(question, yes):
    if yes:
        return True
    try:
        return input(f"{question} [y/N] ").strip().lower() in ("y", "yes", "כ", "כן")
    except EOFError:
        return False


def run(cmd, env=None, check=True):
    say("$ " + " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], env=env, check=check)


# ---------------------------------------------------------------- 1. uv
def find_uv():
    exe = "uv.exe" if OS == "Windows" else "uv"
    found = shutil.which("uv")
    if found:
        return found
    for d in (Path.home() / ".local" / "bin", Path.home() / ".cargo" / "bin"):
        if (d / exe).exists():
            return str(d / exe)
    return None


def ensure_uv(yes):
    uv = find_uv()
    if uv:
        say(f"uv found: {uv}")
        return uv
    if not ask("uv (the Python installer this skill uses) is missing. Download it from astral.sh "
               "into your home folder?", yes):
        sys.exit(2)
    if OS == "Windows":
        run(["powershell", "-ExecutionPolicy", "ByPass", "-NoProfile", "-c",
             "irm https://astral.sh/uv/install.ps1 | iex"])
    else:
        run(["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"])
    uv = find_uv()
    if not uv:
        say("uv was installed but not found. Open a new terminal and run this again.")
        sys.exit(3)
    return uv


# ---------------------------------------------------------------- 2. system libraries
def has_pkgconfig(*mods, env=None):
    pc = shutil.which("pkg-config", path=(env or os.environ).get("PATH"))
    if not pc:
        return False
    return subprocess.run([pc, "--exists", *mods], env=env).returncode == 0


def system_libs(yes):
    """Returns extra env vars needed for building pycairo / manimpango."""
    env = dict(os.environ)
    if OS == "Windows":
        return env  # pycairo and manimpango ship ready-made wheels for Windows
    if OS == "Darwin":
        brew = shutil.which("brew") or next((p for p in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew")
                                             if Path(p).exists()), None)
        if not brew:
            say("macOS needs Homebrew to get the cairo graphics library, and installing Homebrew "
                "needs your password. Paste this in Terminal, then run /visualize again:")
            print('/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"')
            sys.exit(3)
        prefix = subprocess.run([brew, "--prefix"], capture_output=True, text=True).stdout.strip()
        env["PATH"] = f"{prefix}/bin:" + env.get("PATH", "")
        env["PKG_CONFIG_PATH"] = f"{prefix}/lib/pkgconfig:" + env.get("PKG_CONFIG_PATH", "")
        if not has_pkgconfig("cairo", env=env):
            if not ask("Install cairo and pkgconf with Homebrew?", yes):
                sys.exit(2)
            run([brew, "install", "cairo", "pkgconf"], env=env)
        return env
    # Linux: manimpango and pycairo build from source, which needs dev packages and sudo
    if not has_pkgconfig("cairo", "pangocairo"):
        say("Linux needs the cairo and pango development packages (requires sudo). Run one of these, "
            "then run /visualize again:")
        print("  Debian/Ubuntu: sudo apt-get install -y build-essential pkg-config libcairo2-dev libpango1.0-dev")
        print("  Fedora:        sudo dnf install -y gcc pkgconf cairo-devel pango-devel")
        print("  Arch:          sudo pacman -S --needed base-devel pkgconf cairo pango")
        sys.exit(3)
    return env


# ---------------------------------------------------------------- 3-4. venv and packages
def venv_python(venv):
    return venv / ("Scripts/python.exe" if OS == "Windows" else "bin/python")


def ensure_venv(uv, venv, env):
    py = venv_python(venv)
    if not py.exists():
        run([uv, "venv", "--python", PY_VERSION, str(venv)], env=env)
    run([uv, "pip", "install", "--python", str(py), *PINS], env=env)
    return py


# ---------------------------------------------------------------- 5. font and config
PROBE = r"""
import json, sys, warnings, tempfile
warnings.filterwarnings("ignore")
from manim import MarkupText, config
import manimpango
config.media_dir = tempfile.mkdtemp()
have = set(manimpango.list_fonts())
ok = []
for f in json.loads(sys.argv[1]):
    if f in have:
        try:
            if len(MarkupText("תוספת שלום", font=f).submobjects) >= 8:
                ok.append(f)
        except Exception:
            pass
print(json.dumps(ok))
"""


def pick_font(py):
    out = subprocess.run([str(py), "-c", PROBE, json.dumps(FONTS)], capture_output=True, text=True)
    lines = [ln for ln in out.stdout.splitlines() if ln.startswith("[")]
    ok = json.loads(lines[-1]) if lines else []
    if not ok:
        say("No installed font rendered Hebrew correctly. Hebrew captions will not work until a "
            "Hebrew font (for example Noto Sans Hebrew) is installed. English captions still work.")
        return None
    return ok[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--lang", choices=["he", "en"], default=None)
    ap.add_argument("--venv", default=None)
    a = ap.parse_args()

    old = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    venv = Path(a.venv).expanduser().resolve() if a.venv else VENV
    DATA.mkdir(parents=True, exist_ok=True)
    say(f"system: {OS} {platform.machine()}, skill folder: {SKILL}, data folder: {DATA}")

    uv = ensure_uv(a.yes)
    env = system_libs(a.yes)
    py = ensure_venv(uv, venv, env)
    font = pick_font(py)
    lang = a.lang or old.get("caption_lang", "he")
    if lang == "he" and not font:
        lang = "en"
        say("Falling back to English captions.")
    cfg = {"python": str(py), "heb_font": font or "Sans", "caption_lang": lang, "os": OS}
    CONFIG.write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
    say(f"config written: {CONFIG}")
    rc = subprocess.run([str(py), str(SKILL / "helpers" / "doctor.py")]).returncode
    say("READY" if rc == 0 else "doctor reported a problem (see above)")
    sys.exit(0 if rc == 0 else 1)


if __name__ == "__main__":
    main()
