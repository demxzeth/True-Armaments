"""
True Armaments - Create side-by-side Vanilla-Hybrid flagship comparison row in ta_weapon_showcase.

1. Clones flagship metal *_geo.tpac (Blade, Guard, Pommel) -> tv_*_geo.tpac (same byte length,
   fresh deterministic GUIDs, material GUIDs patched directly to Native Bannerlord materials:
   weapon_steel / weapon_iron / physically_based_bronze).
2. Preserves the user's saved scene.xscene, straightens Row 1 (Custom Baked PBR) at X=16.500,
   adds parallel Row 2 (Vanilla Hybrid) at X=18.000, and restores any bardiche invalid_mesh refs.

Author: demxzeth
"""

import glob
import json
import os
import struct
import uuid
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
WEAPONS_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "Assets", "weapons")
SCENE_FILE = os.path.join(ROOT, "Modules", "TrueArmaments", "SceneObj", "ta_weapon_showcase", "scene.xscene")
NATIVE_MATS = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\Native\AssetPackages\materials.tpac"

NS_TV = uuid.UUID("a3b2c1d0-4e5f-6a7b-8c9d-0e1f2a3b4c5d")
FLOAT_ONE = b"\x00\x00\x80\x3f"

# Exact order matching the user's flagship row (from kilij -> billhook + bardiche at end)
ROW_ORDER = [
    "kilij",
    "shamshir",
    "zweihander",
    "warhammer",
    "poleaxe",
    "halberd",
    "guisarme",
    "glaive",
    "flanged_mace",
    "falchion",
    "dane_axe",
    "billhook",
    "bardiche",
]

# Native material assignment per (category, piece_type) for Hybrid Variant 1
DARK_IRON_CATS = {"dane_axe", "billhook", "flanged_mace"}
BRONZE_ACCENT_CATS = {"kilij", "shamshir"}


def load_native_material_guids(names):
    d = open(NATIVE_MATS, "rb").read()
    cnt, = struct.unpack_from("<I", d, 24)
    off = 0x24
    out = {}
    for _ in range(cnt):
        aguid = d[off + 16 : off + 32]
        nlen, = struct.unpack_from("<I", d, off + 36)
        name = d[off + 40 : off + 40 + nlen].decode("utf-8", errors="replace")
        mlen, = struct.unpack_from("<I", d, off + 40 + nlen)
        if name in names:
            out[name] = aguid
        off += 40 + nlen + 4 + mlen + 20
    missing = set(names) - set(out.keys())
    if missing:
        raise RuntimeError(f"Missing native materials: {missing}")
    return out


def pick_native_mat(cat, ptype):
    if ptype in ("Guard", "Pommel") and cat in BRONZE_ACCENT_CATS:
        return "physically_based_bronze"
    if cat in DARK_IRON_CATS:
        return "weapon_iron"
    return "weapon_steel"


def clone_geo_to_tv(src_geo_path, base_name, native_mat_guid):
    """Clone ta_<x>_geo.tpac -> tv_<x>_geo.tpac with fresh GUIDs and native material GUID."""
    assert base_name.startswith("ta_")
    tv_name = "tv_" + base_name[3:]
    data = bytearray(open(src_geo_path, "rb").read())
    if len(data) < 1000:
        return None  # skip 381B stubs

    # 1. Replace package GUID (0x08..0x18)
    new_pkg_guid = uuid.uuid5(NS_TV, f"pkg:{tv_name}").bytes_le
    data[0x08:0x18] = new_pkg_guid

    # 2. Replace ALL asset GUIDs (MetaMesh & FBX, regardless of asset order in TPAC!)
    #    Asset header layout: <type_guid 16B><asset_guid 16B><ver 4B><name_len 4B><name>
    for tag, suffix in (("geo", ""), ("fbx", ".fbx")):
        aname = f"{base_name}{suffix}".encode("utf-8")
        needle = struct.pack("<I", len(aname)) + aname
        pos = data.find(needle, 0x24)
        if pos != -1 and pos >= 0x48:
            old_guid = bytes(data[pos - 20 : pos - 4])
            new_guid = uuid.uuid5(NS_TV, f"{tag}:{tv_name}").bytes_le
            if old_guid != new_guid:
                data = bytearray(bytes(data).replace(old_guid, new_guid))

    # 4. Replace mesh/fbx name bytes ta_<rest> -> tv_<rest> (identical byte length!)
    old_b = base_name.encode("utf-8")
    new_b = tv_name.encode("utf-8")
    data = bytearray(bytes(data).replace(old_b, new_b))

    # 5. Patch all LOD material GUID slots to native_mat_guid
    patched = 0
    for suffix in ("", ".lod1", ".lod2"):
        mname = f"{tv_name}{suffix}".encode("utf-8")
        needle = struct.pack("<I", len(mname)) + mname
        pos = 0
        while True:
            idx = data.find(needle, pos)
            if idx == -1:
                break
            after = idx + len(needle)
            if after + 28 <= len(data) and data[after + 24 : after + 28] == FLOAT_ONE:
                data[after + 8 : after + 24] = native_mat_guid
                patched += 1
            pos = after

    dst_path = os.path.join(WEAPONS_DIR, f"{tv_name}_geo.tpac")
    with open(dst_path, "wb") as f:
        f.write(data)
    return tv_name, patched


def get_flagship_spec(cat):
    mf_path = os.path.join(SCULTA_DIR, cat, "manifest.json")
    with open(mf_path, "r", encoding="utf-8") as f:
        mf = json.load(f)
    pieces_by_id = {p["id"]: p for p in mf["pieces"]}
    item = mf["items"][0]
    if cat == "zweihander":
        for it in mf["items"]:
            if it["pieces"].get("Blade") == "ta_zweihander_blade_02":
                item = it
                break
    p_map = item["pieces"]
    h_len = float(pieces_by_id[p_map["Handle"]]["length_cm"]) / 100.0
    g_len = float(pieces_by_id[p_map["Guard"]]["length_cm"]) / 100.0 if "Guard" in p_map else 0.0
    base_z = h_len / 2.0 + 0.35
    offsets = {
        "Handle": base_z,
        "Guard": base_z + h_len / 2.0,
        "Blade": base_z + h_len / 2.0 + g_len,
        "Pommel": base_z - h_len / 2.0,
    }
    res = {}
    for ptype in ("Handle", "Guard", "Blade", "Pommel"):
        if ptype in p_map:
            pid = p_map[ptype]
            mesh = pieces_by_id[pid].get("mesh", pid)
            res[ptype] = (mesh, offsets[ptype])
    return res


def make_entity_el(name, mesh_name, x, y, z):
    ge = ET.Element("game_entity", {"name": name, "old_prefab_name": ""})
    ET.SubElement(
        ge,
        "transform",
        {"position": f"{x:.3f}, {y:.3f}, {z:.3f}", "rotation_euler": "0.000, 0.000, 0.000"},
    )
    comps = ET.SubElement(ge, "components")
    ET.SubElement(comps, "meta_mesh_component", {"name": mesh_name})
    return ge


def main():
    native_guids = load_native_material_guids({"weapon_steel", "weapon_iron", "physically_based_bronze"})
    print("[OK] Loaded native GUIDs:", {k: v.hex()[:12] for k, v in native_guids.items()})

    # 1. Remove any leftover 381B bardiche stubs so they don't block re-import
    removed_stubs = 0
    for stub in glob.glob(os.path.join(WEAPONS_DIR, "ta_bardiche*_geo.tpac")):
        if os.path.getsize(stub) < 1000:
            os.remove(stub)
            removed_stubs += 1
    if removed_stubs:
        print(f"[OK] Removed {removed_stubs} broken bardiche stub *_geo.tpac files")

    # 2. Clone flagship metal parts -> tv_*_geo.tpac
    cloned = 0
    skipped = 0
    flagship_specs = {}
    tv_available = set()
    for cat in ROW_ORDER:
        spec = get_flagship_spec(cat)
        flagship_specs[cat] = spec
        for ptype, (mesh_name, _) in spec.items():
            if ptype == "Handle":
                continue
            src_geo = os.path.join(WEAPONS_DIR, f"{mesh_name}_geo.tpac")
            if not os.path.exists(src_geo) or os.path.getsize(src_geo) < 1000:
                skipped += 1
                continue
            mat_name = pick_native_mat(cat, ptype)
            res = clone_geo_to_tv(src_geo, mesh_name, native_guids[mat_name])
            if res:
                tv_name, nslots = res
                tv_available.add(tv_name)
                cloned += 1
    print(f"[OK] Cloned {cloned} vanilla-hybrid flagship metal meshes (skipped={skipped})")

    # 3. Update user's saved scene.xscene:
    #    - Remove old flagship_* and flagship_vanilla_* entities
    #    - Fix any individual piece_*_bardiche invalid_mesh back to real mesh names
    #    - Insert razor-aligned Row 1 (Custom Baked PBR, X=16.500)
    #    - Insert razor-aligned Row 2 (Hybrid Vanilla PBR, X=18.000)
    tree = ET.parse(SCENE_FILE)
    root = tree.getroot()
    entities_el = root.find("entities")

    to_remove = []
    fixed_bardiche_pieces = 0
    for ge in list(entities_el):
        ename = ge.get("name", "")
        if ename.startswith("flagship_"):
            to_remove.append(ge)
            continue
        if ename.startswith("piece_ta_bardiche_"):
            mc = ge.find("./components/meta_mesh_component")
            if mc is not None and mc.get("name") == "invalid_mesh":
                # piece_ta_bardiche_blade_01 -> ta_bardiche_blade_01
                real_mesh = ename[len("piece_"):]
                mc.set("name", real_mesh)
                fixed_bardiche_pieces += 1

    for ge in to_remove:
        entities_el.remove(ge)

    row1_x = 16.500
    row2_x = 18.000
    y_start = -2.700
    y_step = 0.450

    insert_idx = 0
    for i, cat in enumerate(ROW_ORDER):
        y = y_start + i * y_step
        spec = flagship_specs[cat]
        # Row 1: Custom Baked PBR
        for ptype, (mesh_name, z) in spec.items():
            el = make_entity_el(f"flagship_{cat}_{ptype.lower()}", mesh_name, row1_x, y, z)
            entities_el.insert(insert_idx, el)
            insert_idx += 1
        # Row 2: Hybrid Vanilla PBR (metal = tv_*, handle = ta_*)
        for ptype, (mesh_name, z) in spec.items():
            if ptype == "Handle":
                v_mesh = mesh_name
            else:
                cand = "tv_" + mesh_name[3:]
                v_mesh = cand if cand in tv_available else mesh_name
            el = make_entity_el(f"flagship_vanilla_{cat}_{ptype.lower()}", v_mesh, row2_x, y, z)
            entities_el.insert(insert_idx, el)
            insert_idx += 1

    ET.indent(tree, space="\t")
    tree.write(SCENE_FILE, encoding="utf-8", xml_declaration=True)
    print(f"[OK] Updated {SCENE_FILE}:")
    print(f"     Row 1 (Custom PBR):  X={row1_x:.2f}, 13 flagships evenly spaced ({y_step}m)")
    print(f"     Row 2 (Hybrid Van.): X={row2_x:.2f}, 13 flagships evenly spaced ({y_step}m)")
    print(f"     Restored {fixed_bardiche_pieces} bardiche individual piece refs")


if __name__ == "__main__":
    main()
