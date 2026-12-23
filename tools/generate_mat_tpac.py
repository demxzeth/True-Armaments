"""
True Armaments - Generate 142 native Bannerlord TPAC v2 PBR Material files (*_mat.tpac)
directly linking each weapon piece's _d, _n, and _s Texture GUIDs.

Byte-exact TPAC v2 Material layout verified against Native/EmAssetPackages/casual_02_mat.tpac.
Author: demxzeth
"""

import glob
import os
import struct
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEAPONS_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "Assets", "weapons")

TPAC_MATERIAL_TYPE_GUID = bytes.fromhex("9313b01d0269194f83bab37a39830717")
PBR_SHADER_GUID = bytes.fromhex("71b6a0ce4f381142a1a648a29a083c8f")
NS_TA = uuid.UUID("8f4e2b91-5c3a-4d7e-9a1b-2c3d4e5f6071")

# Exact 108-byte PBR scalar block from Native weapon material (axe_weapon_set_a in materials.tpac)
NATIVE_PBR_SCALARS_108 = bytes.fromhex(
    "0000803f6666263f0000803f0000803f"
    "00000000000000000000000000000000"
    "00000000000000000000000000000000"
    "0000803f0000803f0000803f0000803f"
    "0000803f0000803f0000803f0000803f"
    "00000000000000000000803f0000803f"
    "000000000000003f0000803f"
)
assert len(NATIVE_PBR_SCALARS_108) == 108


def read_tex_guid(tex_tpac_path):
    with open(tex_tpac_path, "rb") as f:
        header = f.read(0x44)
    if header[:4] != b"TPAC":
        raise RuntimeError(f"Not a TPAC file: {tex_tpac_path}")
    return header[0x34:0x44]


def pack_str(s):
    b = s.encode("utf-8")
    return struct.pack("<I", len(b)) + b


def build_material_tpac(base_name, guid_d, guid_n, guid_s):
    mat_name = f"{base_name}_mat"
    pkg_guid = uuid.uuid5(NS_TA, f"pkg:{mat_name}").bytes_le
    asset_guid = uuid.uuid5(NS_TA, f"mat:{mat_name}").bytes_le

    # Inner metadata block (byte-exact order from Native TPAC v2 Material)
    meta = bytearray()
    meta += struct.pack("<I", 0)              # ver = 0
    meta += b"\x00" * 20                      # 20B zero block
    meta += struct.pack("<I", 2)              # render_order = 2
    meta += struct.pack("<I", 0)              # flags_u32 = 0
    # mat_flags: ["two_sided"] (exact offset matching Native flag_b_mat.tpac)
    meta += struct.pack("<I", 1)              # mat_flags count = 1
    meta += pack_str("two_sided")
    meta += struct.pack("<I", 0)              # unknown_u32 after mat_flags = 0

    # vertex_layout_flags: ["bumpmap"] (static weapon mesh, no skinning)
    meta += struct.pack("<I", 1)
    meta += pack_str("bumpmap")

    # alpha_blend mode (no_alpha_blend / factor)
    meta += pack_str("no_alpha_blend")

    # shader GUID (standard PBR)
    meta += PBR_SHADER_GUID

    # Texture map slots (verified from Native materials.tpac: axe_weapon_set_a & viking_swords_a):
    #   0 = Diffuse (_d), 2 = Normal/Bumpmap (_n), 4 = Specular (_s)
    meta += struct.pack("<I", 3)
    meta += struct.pack("<I", 0) + guid_d
    meta += struct.pack("<I", 2) + guid_n
    meta += struct.pack("<I", 4) + guid_s

    # unknown uint32 after textures = 0
    meta += struct.pack("<I", 0)

    # shader_flags: ["use_specular", "do_not_use_alpha"] (matching Native viking_swords_a)
    meta += struct.pack("<I", 2)
    meta += pack_str("use_specular")
    meta += pack_str("do_not_use_alpha")

    # Exact 108-byte native PBR scalar block
    meta += NATIVE_PBR_SCALARS_108

    # 20-byte TPAC v2 Material trailer (float 1.0 + 8B hash/dep + 8B zero)
    tail = struct.pack("<f", 1.0) + struct.pack("<Q", 0) + struct.pack("<Q", 0)

    # Asset entry
    entry = bytearray()
    entry += TPAC_MATERIAL_TYPE_GUID
    entry += asset_guid
    entry += struct.pack("<I", 0)             # asset ver = 0
    entry += pack_str(mat_name)
    entry += struct.pack("<I", len(meta))
    entry += meta
    entry += tail

    out = bytearray()
    out += b"TPAC"
    out += struct.pack("<I", 2)               # TPAC v2
    out += pkg_guid
    out += struct.pack("<I", 1)               # asset count = 1
    out += struct.pack("<Q", len(entry))      # exact data_size == len(file) - 0x24
    out += entry
    return bytes(out)


def main():
    geos = sorted(glob.glob(os.path.join(WEAPONS_DIR, "*_geo.tpac")))
    created = 0
    missing_tex = 0

    for geo_path in geos:
        base_name = os.path.basename(geo_path)[:-len("_geo.tpac")]
        pd = os.path.join(WEAPONS_DIR, f"{base_name}_d_tex.tpac")
        pn = os.path.join(WEAPONS_DIR, f"{base_name}_n_tex.tpac")
        ps = os.path.join(WEAPONS_DIR, f"{base_name}_s_tex.tpac")
        if not (os.path.exists(pd) and os.path.exists(pn) and os.path.exists(ps)):
            print(f"[SKIP] Missing textures for {base_name}")
            missing_tex += 1
            continue

        mat_bytes = build_material_tpac(
            base_name,
            read_tex_guid(pd),
            read_tex_guid(pn),
            read_tex_guid(ps),
        )
        out_path = os.path.join(WEAPONS_DIR, f"{base_name}_mat.tpac")
        with open(out_path, "wb") as f:
            f.write(mat_bytes)
        created += 1

    print(f"[OK] Rebuilt {created} byte-exact PBR *_mat.tpac files (missing_tex={missing_tex})")


if __name__ == "__main__":
    main()
