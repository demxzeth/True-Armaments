"""
True Armaments - Batch compile all src/sculta/<category>/*.sculta -> .glb
and render quad preview PNGs for each category's flagship blade/head.

Author: demxzeth
"""

import glob
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_EXE = r"C:\Users\root\.sculta\bin\sculta.exe"
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
EXPORTS_DIR = os.path.join(SCULTA_DIR, "exports")
PREVIEW_DIR = os.path.join(ROOT, "previews", "categories")


def main():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)

    categories = sorted(
        d for d in os.listdir(SCULTA_DIR)
        if os.path.isdir(os.path.join(SCULTA_DIR, d)) and d != "exports"
    )

    ok_count = 0
    fail_list = []

    for cat in categories:
        cat_in = os.path.join(SCULTA_DIR, cat)
        cat_out = os.path.join(EXPORTS_DIR, cat)
        os.makedirs(cat_out, exist_ok=True)

        files = sorted(glob.glob(os.path.join(cat_in, "*.sculta")))
        for fpath in files:
            name = os.path.splitext(os.path.basename(fpath))[0]
            glb_path = os.path.join(cat_out, f"{name}.glb")

            cmd = [SCULTA_EXE, "eval", "--scene", "--out", glb_path]
            # Render preview for flagship blade_01 of every category + all warhammer blades
            should_render = (
                name.endswith("_blade_01")
                or (cat == "warhammer" and "_blade_" in name)
            )
            if should_render:
                png_path = os.path.join(PREVIEW_DIR, f"{name}.png")
                cmd.extend(["--render", png_path])

            with open(fpath, "rb") as fin:
                proc = subprocess.run(cmd, stdin=fin, capture_output=True)

            if proc.returncode == 0 and os.path.exists(glb_path):
                ok_count += 1
            else:
                err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
                last_err = err[-1] if err else f"rc={proc.returncode}"
                fail_list.append((f"{cat}/{name}.sculta", last_err))
                print(f"[FAIL] {cat}/{name}.sculta -> {last_err}")

    print(f"\n=== COMPILE SUMMARY: OK={ok_count}, FAIL={len(fail_list)} ===")
    if fail_list:
        for f, e in fail_list:
            print(f"  - {f}: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
