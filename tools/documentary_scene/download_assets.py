#!/usr/bin/env python3
"""Fetch external CC0 assets; no generated geometry or textures."""
from __future__ import annotations
import hashlib, json, shutil, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSET_ROOT = ROOT / "assets" / "imported" / "fern_documentary"
ANIM_DIR = ASSET_ROOT / "kinemiq_cc0"
SOURCES = [
    ("grab3d_home_office_2k.glb",
     "https://grab3d.com/dl/home-office/home-office.glb",
     "Grab3D", "CC0 1.0", "Home-office room set; 48,380 triangles; full-quality 2K PBR textures."),
    ("tevy_office_desk.glb",
     "https://tevy.dev/models/office-desk/v2/lod0.glb",
     "tevy", "CC0 1.0", "Imported desk set with separate monitor, keyboard, mouse, mug and lamp meshes."),
    ("kinemiq_free_animations_cc0_glb.zip",
     "https://huggingface.co/datasets/Kinemiq/free-game-animations/resolve/main/KinemIQ_Free_Animations_CC0_GLB.zip",
     "KinemIQ / Quaternius", "CC0 1.0", "Rigged mannequin and humanoid motion clips, including a pick-up action."),
]

def fetch(url: str, dest: Path) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "POPLUARvids-DocumentaryRenderer/1.0"})
    error = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response, dest.open("wb") as out:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
            if dest.stat().st_size < 1024:
                raise RuntimeError("Download unexpectedly small.")
            digest = hashlib.sha256(dest.read_bytes()).hexdigest()
            return digest
        except Exception as exc:
            error = exc
            dest.unlink(missing_ok=True)
            if attempt == 3:
                raise RuntimeError(f"Download failed: {url}: {exc}") from exc
    raise RuntimeError(str(error))

def extract_safely(zip_path: Path, target: Path) -> list[str]:
    target.mkdir(parents=True, exist_ok=True)
    names = []
    with zipfile.ZipFile(zip_path) as zf:
        for item in zf.infolist():
            p = Path(item.filename)
            if p.is_absolute() or ".." in p.parts:
                raise RuntimeError(f"Unsafe path in archive: {item.filename}")
            if item.is_dir():
                continue
            output = target / p
            output.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(item) as src, output.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            names.append(item.filename)
    return names

def main():
    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    report = {"policy": "External imported assets only; no generated meshes, characters, props, rooms or textures.", "sources": []}
    for filename, url, publisher, license_name, details in SOURCES:
        dest = ASSET_ROOT / filename
        digest = fetch(url, dest)
        report["sources"].append({
            "file": str(dest.relative_to(ROOT)), "url": url, "publisher": publisher,
            "license": license_name, "details": details, "bytes": dest.stat().st_size,
            "sha256": digest
        })
        print(f"DOWNLOADED {filename}: {dest.stat().st_size} bytes sha256={digest}", flush=True)
        if dest.suffix.lower() == ".zip":
            names = extract_safely(dest, ANIM_DIR)
            report["animation_archive_files"] = names
            report["animation_glb_files"] = [n for n in names if n.lower().endswith(".glb")]
            print("ANIMATION_ARCHIVE_CONTENTS", flush=True)
            for name in names:
                print("  " + name, flush=True)
            if not report["animation_glb_files"]:
                raise RuntimeError("KinemIQ archive contains no GLB files.")
    (ASSET_ROOT / "asset_manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("ASSET_MANIFEST_WRITTEN", flush=True)

if __name__ == "__main__":
    main()
