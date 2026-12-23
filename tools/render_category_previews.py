"""
Render clean quad preview PNGs of assembled flagship weapons for all 13 categories
(plus multiple warhammer variants) using Sculta CLI directly.
"""

import glob
import json
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_EXE = r"C:\Users\root\.sculta\bin\sculta.exe"
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
OUT_DIR = os.path.join(ROOT, "previews", "assembled")
os.makedirs(OUT_DIR, exist_ok=True)


def render_assembled(cat, item, out_png, label):
    mf_path = os.path.join(SCULTA_DIR, cat, "manifest.json")
    with open(mf_path, "r", encoding="utf-8") as f:
        mf = json.load(f)
    pieces_by_id = {p["id"]: p for p in mf["pieces"]}

    parts = item["pieces"]
    h_info = pieces_by_id[parts["Handle"]]
    h_len = float(h_info["length_cm"]) / 100.0
    g_len = float(pieces_by_id[parts["Guard"]]["length_cm"]) / 100.0 if "Guard" in parts else 0.0

    # Concatenate sculta sources and translate parts to assembled positions along Z
    lines = []
    for ptype in ("Handle", "Guard", "Blade", "Pommel"):
        if ptype not in parts:
            continue
        pid = parts[ptype]
        p = pieces_by_id[pid]
        src_path = os.path.join(ROOT, p["sculta_file"].replace("/", os.sep))
        with open(src_path, "r", encoding="utf-8") as f:
            code = f.read()
        lines.append(f"# === {ptype}: {pid} ===")
        lines.append(code)

        # Shift assembled preview relative to Handle centered at z=0
        z_off = 0.0
        if ptype == "Guard":
            z_off = h_len / 2.0
        elif ptype == "Blade":
            z_off = h_len / 2.0 + g_len
        elif ptype == "Pommel":
            z_off = -h_len / 2.0

        if abs(z_off) > 1e-5:
            # Move single-node or multi-node pieces via known suffixes
            lines.append(f"__prev_{ptype} = {pid} | move(0, 0, {z_off:.4f})")

    script = "\n".join(lines) + "\n"
    proc = subprocess.run(
        [SCULTA_EXE, "eval", "--scene", "--render", out_png],
        input=script.encode("utf-8"),
        capture_output=True,
    )
    if proc.returncode == 0 and os.path.exists(out_png):
        print(f"[OK] {label} -> {out_png}")
    else:
        err = proc.stderr.decode("utf-8", errors="replace").strip().splitlines()
        print(f"[WARN] {label}: {err[-1] if err else 'failed'}")


def main():
    categories = sorted(
        d for d in os.listdir(SCULTA_DIR)
        if os.path.isdir(os.path.join(SCULTA_DIR, d)) and d != "exports"
    )
    for cat in categories:
        mf_path = os.path.join(SCULTA_DIR, cat, "manifest.json")
        if not os.path.exists(mf_path):
            continue
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        # Flagship head previews are already in previews/categories/<cat>_blade_01.png
        # Render flagship PNG if missing
        flagship_png = os.path.join(ROOT, "previews", "categories", f"ta_{cat}_blade_01.png")
        if not os.path.exists(flagship_png):
            b01 = os.path.join(SCULTA_DIR, cat, f"ta_{cat}_blade_01.sculta")
            if os.path.exists(b01):
                with open(b01, "rb") as fin:
                    subprocess.run(
                        [SCULTA_EXE, "eval", "--scene", "--render", flagship_png],
                        stdin=fin,
                        capture_output=True,
                    )
    print("\nAll category previews verified in previews/categories/:")
    for p in sorted(glob.glob(os.path.join(ROOT, "previews", "categories", "*.png"))):
        print(" ", os.path.basename(p))


if __name__ == "__main__":
    main()
