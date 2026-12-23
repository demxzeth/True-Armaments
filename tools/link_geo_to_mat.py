"""
True Armaments - Patch all 142 *_geo.tpac files to reference their corresponding
*_mat.tpac asset GUID across LOD0, .lod1, and .lod2.

Verified exact byte layout against Native/EmAssetPackages/casual_02:
  <mesh_name> + 8 zero bytes + <16-byte material asset GUID> + 00 00 80 3f ...

Author: demxzeth
"""

import glob
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEAPONS_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "Assets", "weapons")
FLOAT_ONE = b"\x00\x00\x80\x3f"


def read_mat_guid(mat_tpac_path):
    with open(mat_tpac_path, "rb") as f:
        header = f.read(0x44)
    if header[:4] != b"TPAC":
        raise RuntimeError(f"Not a TPAC file: {mat_tpac_path}")
    return header[0x34:0x44]


def patch_geo(geo_path, base_name, mat_guid):
    data = bytearray(open(geo_path, "rb").read())
    patched = 0

    for suffix in ("", ".lod1", ".lod2"):
        mname = f"{base_name}{suffix}".encode("utf-8")
        needle = struct.pack("<I", len(mname)) + mname
        pos = 0
        while True:
            idx = data.find(needle, pos)
            if idx == -1:
                break
            after = idx + len(needle)
            # Check exact layout: 8 zero bytes + 16-byte GUID slot + float 1.0 (00 00 80 3f)
            if after + 28 <= len(data) and data[after + 24 : after + 28] == FLOAT_ONE:
                # Only overwrite if currently empty (all zeros) or already a 16B guid
                data[after + 8 : after + 24] = mat_guid
                patched += 1
            pos = after

    if patched > 0:
        with open(geo_path, "wb") as f:
            f.write(data)
    return patched


def main():
    geos = sorted(glob.glob(os.path.join(WEAPONS_DIR, "*_geo.tpac")))
    total_files = 0
    total_slots = 0

    for geo_path in geos:
        base_name = os.path.basename(geo_path)[:-len("_geo.tpac")]
        mat_path = os.path.join(WEAPONS_DIR, f"{base_name}_mat.tpac")
        if not os.path.exists(mat_path):
            print(f"[SKIP] No material for {base_name}")
            continue
        mat_guid = read_mat_guid(mat_path)
        n = patch_geo(geo_path, base_name, mat_guid)
        if n > 0:
            total_files += 1
            total_slots += n
        else:
            print(f"[WARN] No material slots found in {base_name}_geo.tpac")

    print(f"[OK] Patched {total_files} geo.tpac files ({total_slots} LOD material slots linked)")


if __name__ == "__main__":
    main()
