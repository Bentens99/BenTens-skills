#!/usr/bin/env python3
"""Where /visualize keeps this computer's state: the venv, .viz_config.json and the user's
own lessons.

- $VIZ_DATA if set.
- A plugin install (the skill sits under .../plugins/cache/...) gets a fixed folder,
  <claude config dir>/visualize-data, because every plugin update unpacks a fresh copy of
  the skill and anything written inside it would be lost.
- Any other install (a copied or linked skill folder) keeps using the skill folder itself.

Standard library only: setup_env.py runs it before the venv exists.
usage: python3 vizpaths.py   ->  prints the data folder
"""
import os
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def _in_plugin_cache(path: Path) -> bool:
    parts = path.parts
    return any(a == "plugins" and b == "cache" for a, b in zip(parts, parts[1:]))


def data_dir() -> Path:
    env = os.environ.get("VIZ_DATA")
    if env:
        return Path(env).expanduser().resolve()
    if _in_plugin_cache(SKILL):
        base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
        return base / "visualize-data"
    return SKILL


DATA = data_dir()
CONFIG = DATA / ".viz_config.json"
VENV = DATA / ".venv"
LESSONS = DATA / "lessons.md"

if __name__ == "__main__":
    print(DATA)
