"""
True Armaments - Batch bake PBR (1024x1024) + LOD0/1/2 + FBX for all 142 compiled GLBs.
Author: demxzeth

Usage:
  py tools/build_all_fbx.py [--category bardiche] [--tex-size 1024]
"""

import argparse
import glob
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLENDER = r"Z:\Blender\blender.exe"
EXPORTS_DIR = os.path.join(ROOT, "src", "sculta", "exports")
ASSET_SOURCES = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
WORKER = os.path.join(ROOT, "tools", "build_bannerlord_asset.py")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--category", default="", help="Only build a single category")
    p.add_argument("--tex-size", type=int, default=1024)
    p.add_argument("--force", action="store_true", help="Rebuild even if FBX already exists")
    args = p.parse_args()

    cats = sorted(
        d for d in os.listdir(EXPORTS_DIR)
        if os.path.isdir(os.path.join(EXPORTS_DIR, d))
        and (not args.category or d == args.category)
    )

    total = 0
    built = 0
    skipped = 0
    failed = []

    for cat in cats:
        glbs = sorted(glob.glob(os.path.join(EXPORTS_DIR, cat, "*.glb")))
        out_dir = os.path.join(ASSET_SOURCES, cat)
        os.makedirs(out_dir, exist_ok=True)
        for glb in glbs:
            total += 1
            name = os.path.splitext(os.path.basename(glb))[0]
            fbx_path = os.path.join(out_dir, f"{name}.fbx")
            if os.path.exists(fbx_path) and not args.force:
                skipped += 1
                continue
            cmd = [
                BLENDER, "--background", "--python", WORKER, "--",
                "--input", glb,
                "--out-dir", out_dir,
                "--name", name,
                "--tex-size", str(args.tex_size),
            ]
            proc = subprocess.run(cmd, capture_output=True)
            if proc.returncode == 0 and os.path.exists(fbx_path):
                built += 1
                print(f"[OK] {cat}/{name} ({built + skipped}/{total})")
            else:
                failed.append(f"{cat}/{name}")
                print(f"[FAIL] {cat}/{name}")

    print(f"\n=== BATCH FBX SUMMARY: total={total}, built={built}, skipped={skipped}, failed={len(failed)} ===")
    if failed:
        for f in failed:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
