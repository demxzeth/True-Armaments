"""
True Armaments - Link all 142 weapon *_geo.tpac meshes to shipping PBR materials:
  - 91 metal pieces (Blade, Guard, Pommel): linked DIRECTLY to Native TaleWorlds
    shipping pbr_shading materials from Native/AssetPackages/materials.tpac:
      * viking_swords_a_metal (guid=ca54dc001184db4ba8ea884a7a572dab) -> forged steel/iron
      * roman_hippodrome_brass (guid=11a339b3abb138409e886326a9be2744) -> eastern bronze/brass
    Both use exact shipping shader 71b6a0ce4f38 (pbr_shading), mflags=[], ab=no_alpha_blend,
    slots 0/2/4, zero custom texture bloat, 100% genuine Vanilla steel look.
  - 51 handle & scabbard pieces: linked to their baked wood/leather PBR *_mat.tpac.

Author: demxzeth
"""

import glob
import json
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
WEAPONS_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "Assets", "weapons")
FLOAT_ONE = b"\x00\x00\x80\x3f"

# Exact Native asset GUIDs from Native/AssetPackages/materials.tpac
# (both verified: shader=71b6a0ce4f38 pbr_shading, mflags=[], ab=no_alpha_blend, tc=3)
NATIVE_STEEL_GUID = bytes.fromhex("ca54dc001184db4ba8ea884a7a572dab")   # viking_swords_a_metal
NATIVE_BRASS_GUID = bytes.fromhex("11a339b3abb138409e886326a9be2744")   # roman_hippodrome_brass

BRONZE_ACCENT_CATS = {"kilij", "shamshir"}


def read_mat_guid(mat_tpac_path):
    with open(mat_tpac_path, "rb") as f:
        header = f.read(0x44)
    if header[:4] != b"TPAC":
        raise RuntimeError(f"Not a TPAC file: {mat_tpac_path}")
    return header[0x34:0x44]


def patch_geo(geo_path, base_name, mat_guid):
    data = bytearray(open(geo_path, "rb").read())
    if len(data) < 1000:
        return 0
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
            if after + 28 <= len(data) and data[after + 24 : after + 28] == FLOAT_ONE:
                data[after + 8 : after + 24] = mat_guid
                patched += 1
            pos = after
    if patched > 0:
        with open(geo_path, "wb") as f:
            f.write(data)
    return patched


def pick_native_mat_guid(cat, ptype):
    if ptype in ("Guard", "Pommel") and cat in BRONZE_ACCENT_CATS:
        return NATIVE_BRASS_GUID
    return NATIVE_STEEL_GUID


def main():
    # Remove unused custom metal wrapper mats/textures if present
    for pat in ("tv_*_geo.tpac", "ta_vanilla_*_mat.tpac", "ta_metal_*_tex.tpac"):
        for f in glob.glob(os.path.join(WEAPONS_DIR, pat)):
            os.remove(f)

    mesh_info = {}
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        mf = json.load(open(mf_path, "r", encoding="utf-8"))
        for p in mf["pieces"]:
            mesh = p.get("mesh", p["id"])
            mesh_info[mesh] = (cat, p["type"])
            if p.get("holster_mesh"):
                mesh_info[p["holster_mesh"]] = (cat, "Scabbard")

    linked_native = 0
    linked_baked = 0
    for mesh_name, (cat, ptype) in sorted(mesh_info.items()):
        geo_path = os.path.join(WEAPONS_DIR, f"{mesh_name}_geo.tpac")
        if not os.path.exists(geo_path) or os.path.getsize(geo_path) < 1000:
            continue
        if ptype in ("Blade", "Guard", "Pommel"):
            g = pick_native_mat_guid(cat, ptype)
            if patch_geo(geo_path, mesh_name, g) > 0:
                linked_native += 1
        else:
            mat_path = os.path.join(WEAPONS_DIR, f"{mesh_name}_mat.tpac")
            if os.path.exists(mat_path) and patch_geo(geo_path, mesh_name, read_mat_guid(mat_path)) > 0:
                linked_baked += 1

    print(f"[OK] Linked {linked_native} metal pieces directly to Native viking_swords_a_metal / roman_hippodrome_brass")
    print(f"[OK] Linked {linked_baked} handle/scabbard pieces to baked wood/leather PBR materials")


if __name__ == "__main__":
    main()
