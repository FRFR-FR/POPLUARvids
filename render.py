#!/usr/bin/env python3
"""Canonical rendering entry point: imported-asset faceless documentary scenes."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DOWNLOADER = ROOT / "tools" / "documentary_scene" / "download_assets.py"
RENDERER = ROOT / "tools" / "documentary_scene" / "render_scene.py"

subprocess.run([sys.executable, str(DOWNLOADER)], check=True)
subprocess.run(["blender", "-b", "--python", str(RENDERER)], check=True)
