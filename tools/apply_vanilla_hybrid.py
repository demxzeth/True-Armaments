"""
True Armaments - Apply Hybrid Vanilla PBR materials across all 142 weapon pieces:
  1. Extracts Native Bannerlord's weapon_steel, weapon_iron, and physically_based_bronze
     from Native/AssetPackages/materials.tpac and creates 3 standalone two_sided TPAC v2
     materials (ta_vanilla_steel_mat, ta_vanilla_iron_mat, ta_vanilla_bronze_mat) that
     reference TaleWorlds' original vanilla textures with zero custom texture bloat and
     zero backface-culling holes on mirrored guards.
  2. Links every Blade, Guard, and Pommel *_geo.tpac to the appropriate two_sided vanilla
     material, while keeping Handle and Scabbard pieces on their baked wood/leather PBR mats.
  3. Cleans up temporary tv_*_geo.tpac preview clones.

Author: demxzeth
"""

import glob
import json
import os
import struct
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
WEAPONS_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "Assets", "weapons")
NATIVE_MATS = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\Native\AssetPackages\materials.tpac"

TPAC_MATERIAL_TYPE_GUID = bytes.fromhex("9313b01d0269194f83bab37a39830717")
NS_VA = uuid.UUID("7c6b5a49-3827-1605-9a8b-7c6d5e4f3a2b")
FLOAT_ONE = b"\x00\x00\x80\x3f"

NATIVE_CLONE_MAP = {
    "weapon_steel": "ta_vanilla_steel_mat",
    "weapon_iron": "ta_vanilla_iron_mat",
    "physically_based_bronze": "ta_vanilla_bronze_mat",
}

DARK_IRON_CATS = {"dane_axe", "billhook", "flanged_mace"}
BRONZE_ACCENT_CATS = {"kilij", "shamshir"}


def pack_str(s):
    b = s.encode("utf-8")
    return struct.pack("<I", len(b)) + b


def extract_and_clone_native_mat(native_name, new_mat_name):
    """Clone exact Native TPAC v2 material metadata, injecting mat_flags=['two_sided']."""
    d = open(NATIVE_MATS, "rb").read()
    cnt, = struct.unpack_from("<I", d, 24)
    off = 0x24

    for _ in range(cnt):
        nlen, = struct.unpack_from("<I", d, off + 36)
        name = d[off + 40 : off + 40 + nlen].decode("utf-8", errors="replace")
        mlen, = struct.unpack_from("<I", d, off + 40 + nlen)
        mstart = off + 40 + nlen + 4
        mend = mstart + mlen
        if name == native_name:
            raw_meta = d[mstart:mend]
            raw_tail = d[mend : mend + 20]

            # Parse up to mat_flags so we can inject ["two_sided"], force opaque "no_alpha_blend",
            # and strip "use_vertex_colors" (prevents alpha-blend Z-sorting inside-out glitches!)
            prefix = raw_meta[:32]  # ver(4) + zeros(20) + rord(4) + u1(4)
            o = 32
            def rstr():
                nonlocal o
                slen, = struct.unpack_from("<I", raw_meta, o)
                o += 4
                s = raw_meta[o : o + slen].decode("utf-8")
                o += slen
                return s

            mf_cnt, = struct.unpack_from("<I", raw_meta, o); o += 4
            existing_mf = [rstr() for _ in range(mf_cnt)]
            if "two_sided" not in existing_mf:
                existing_mf.append("two_sided")

            u2, vlf_cnt = struct.unpack_from("<II", raw_meta, o); o += 8
            vflags = [rstr() for _ in range(vlf_cnt)]
            _old_ab = rstr()  # replace "factor" -> "no_alpha_blend" so opaque steel writes Z-buffer!

            shader_guid = raw_meta[o : o + 16]; o += 16
            tcnt, = struct.unpack_from("<I", raw_meta, o); o += 4
            tex_block = raw_meta[o : o + tcnt * 20]; o += tcnt * 20
            u3, sf_cnt = struct.unpack_from("<II", raw_meta, o); o += 8
            sflags = [rstr() for _ in range(sf_cnt)]
            sflags = [f for f in sflags if f != "use_vertex_colors"]
            scalars = raw_meta[o:]

            new_meta = bytearray(prefix)
            new_meta += struct.pack("<I", len(existing_mf))
            for f in existing_mf:
                new_meta += pack_str(f)
            new_meta += struct.pack("<II", u2, len(vflags))
            for f in vflags:
                new_meta += pack_str(f)
            new_meta += pack_str("no_alpha_blend")
            new_meta += shader_guid
            new_meta += struct.pack("<I", tcnt) + tex_block
            new_meta += struct.pack("<II", u3, len(sflags))
            for f in sflags:
                new_meta += pack_str(f)
            new_meta += scalars

            pkg_guid = uuid.uuid5(NS_VA, f"pkg:{new_mat_name}").bytes_le
            asset_guid = uuid.uuid5(NS_VA, f"mat:{new_mat_name}").bytes_le

            entry = bytearray()
            entry += TPAC_MATERIAL_TYPE_GUID
            entry += asset_guid
            entry += struct.pack("<I", 0)
            entry += pack_str(new_mat_name)
            entry += struct.pack("<I", len(new_meta))
            entry += new_meta
            entry += raw_tail

            out = bytearray()
            out += b"TPAC"
            out += struct.pack("<I", 2)
            out += pkg_guid
            out += struct.pack("<I", 1)
            out += struct.pack("<Q", len(entry))
            out += entry

            out_path = os.path.join(WEAPONS_DIR, f"{new_mat_name}.tpac")
            with open(out_path, "wb") as f:
                f.write(out)
            return asset_guid, existing_mf
        off = mend + 20

    raise RuntimeError(f"Native material not found: {native_name}")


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


def pick_vanilla_mat_key(cat, ptype):
    if ptype in ("Guard", "Pommel") and cat in BRONZE_ACCENT_CATS:
        return "physically_based_bronze"
    if cat in DARK_IRON_CATS:
        return "weapon_iron"
    return "weapon_steel"


def main():
    # 1. Remove temporary tv_*_geo.tpac preview clones
    removed_tv = 0
    for tv in glob.glob(os.path.join(WEAPONS_DIR, "tv_*_geo.tpac")):
        os.remove(tv)
        removed_tv += 1
    if removed_tv:
        print(f"[OK] Removed {removed_tv} temporary tv_*_geo.tpac preview clones")

    # 2. Generate the 3 two_sided native-texture materials
    vanilla_guids = {}
    for nat_name, ta_name in NATIVE_CLONE_MAP.items():
        g, mflags = extract_and_clone_native_mat(nat_name, ta_name)
        vanilla_guids[nat_name] = g
        print(f"[OK] Created {ta_name}.tpac from Native '{nat_name}' (mflags={mflags}, guid={g.hex()[:12]})")

    # 3. Map every piece mesh -> (category, piece_type) from manifests
    mesh_info = {}
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        mf = json.load(open(mf_path, "r", encoding="utf-8"))
        for p in mf["pieces"]:
            mesh = p.get("mesh", p["id"])
            mesh_info[mesh] = (cat, p["type"])
            if p.get("holster_mesh"):
                mesh_info[p["holster_mesh"]] = (cat, "Scabbard")

    # 4. Patch all *_geo.tpac files
    linked_vanilla = 0
    linked_baked = 0
    missing_geo = 0
    for mesh_name, (cat, ptype) in sorted(mesh_info.items()):
        geo_path = os.path.join(WEAPONS_DIR, f"{mesh_name}_geo.tpac")
        if not os.path.exists(geo_path) or os.path.getsize(geo_path) < 1000:
            missing_geo += 1
            continue
        if ptype in ("Blade", "Guard", "Pommel"):
            vkey = pick_vanilla_mat_key(cat, ptype)
            n = patch_geo(geo_path, mesh_name, vanilla_guids[vkey])
            if n > 0:
                linked_vanilla += 1
        else:
            # Handle / Scabbard: keep our baked wood/leather/iron PBR material
            mat_path = os.path.join(WEAPONS_DIR, f"{mesh_name}_mat.tpac")
            if os.path.exists(mat_path):
                n = patch_geo(geo_path, mesh_name, read_mat_guid(mat_path))
                if n > 0:
                    linked_baked += 1

    print(f"[OK] Linked {linked_vanilla} metal pieces -> two_sided vanilla materials")
    print(f"[OK] Linked {linked_baked} handle/scabbard pieces -> baked wood/leather PBR materials")
    if missing_geo:
        print(f"[NOTE] {missing_geo} meshes still need FBX import (the 9 bardiche pieces)")


if __name__ == "__main__":
    main()
