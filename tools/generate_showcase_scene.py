"""
True Armaments - Generate Bannerlord Modding Kit showcase scene (scene.xscene)
with all weapon categories laid out in clean rows on a flat ground plane:
  - Row 0 (y=0): 13 assembled flagship weapons (Handle + Guard + Blade + Pommel)
  - Rows 1..13: every individual piece mesh laid out by category (including scabbards)

Author: demxzeth
"""

import glob
import json
import os
from xml.sax.saxutils import quoteattr

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
SCENE_DIR = os.path.join(ROOT, "Modules", "TrueArmaments", "SceneObj", "ta_weapon_showcase")
SCENE_FILE = os.path.join(SCENE_DIR, "scene.xscene")


def entity_xml(name, mesh_name, x, y, z, rx=0.0, ry=0.0, rz=0.0, sx=1.0, sy=1.0, sz=1.0):
    return (
        f'\t\t<game_entity name={quoteattr(name)}>\n'
        f'\t\t\t<transform position="{x:.3f}, {y:.3f}, {z:.3f}" rotation_euler="{rx:.3f}, {ry:.3f}, {rz:.3f}" scale="{sx:.3f}, {sy:.3f}, {sz:.3f}"/>\n'
        f'\t\t\t<components>\n'
        f'\t\t\t\t<meta_mesh_component name={quoteattr(mesh_name)}/>\n'
        f'\t\t\t</components>\n'
        f'\t\t</game_entity>\n'
    )


def main():
    os.makedirs(SCENE_DIR, exist_ok=True)
    manifests = sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json")))

    entities = []

    # Row 0 (y=0.0): Assembled flagship weapon for each of the 13 categories
    fx = 0.0
    for mf_path in manifests:
        cat = os.path.basename(os.path.dirname(mf_path))
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        pieces_by_id = {p["id"]: p for p in mf["pieces"]}
        # Prefer Flamberge for zweihander showcase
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
        for ptype in ("Handle", "Guard", "Blade", "Pommel"):
            if ptype not in p_map:
                continue
            pid = p_map[ptype]
            mesh = pieces_by_id[pid].get("mesh", pid)
            entities.append(entity_xml(f"flagship_{cat}_{ptype.lower()}", mesh, fx, 0.0, offsets[ptype]))
        fx += 1.4

    # Rows 1..13: Individual pieces grouped by category (laid flat along Y? upright at z=0.8 so easy to orbit)
    row_y = 3.5
    total_piece_entities = 0
    for mf_path in manifests:
        cat = os.path.basename(os.path.dirname(mf_path))
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        px = 0.0
        for p in mf["pieces"]:
            mesh = p.get("mesh", p["id"])
            entities.append(entity_xml(f"piece_{mesh}", mesh, px, row_y, 0.85))
            total_piece_entities += 1
            px += 0.95
            if p.get("holster_mesh"):
                entities.append(entity_xml(f"piece_{p['holster_mesh']}", p["holster_mesh"], px, row_y, 0.85))
                total_piece_entities += 1
                px += 0.95
        row_y += 2.2

    xml = (
        '<?xml version="1.0"?>\n'
        '<scene name="ta_weapon_showcase" version="2">\n'
        '\t<environment_properties>\n'
        '\t\t<property name="physics_world_min" value="-50.000, -50.000"/>\n'
        '\t\t<property name="physics_world_max_" value="80.000, 80.000"/>\n'
        '\t\t<property name="north_angle" value="0.000"/>\n'
        '\t\t<property name="is_indoors" value="false"/>\n'
        '\t\t<property name="is_fixed_atmosphere" value="false"/>\n'
        '\t\t<property name="horizon_material_name" value=""/>\n'
        '\t\t<property name="ground_color" value="0.250, 0.250, 0.250"/>\n'
        '\t\t<sound_properties>\n'
        '\t\t\t<property name="reverb_definition" value=""/>\n'
        '\t\t\t<property name="reverb_wetness" value="0.000"/>\n'
        '\t\t\t<property name="ambient_sound" value=""/>\n'
        '\t\t\t<property name="ambient_sound_uses_scene_params" value="false"/>\n'
        '\t\t</sound_properties>\n'
        '\t\t<atmosphere_properties>\n'
        '\t\t\t<property name="atmosphere_name" value="TOD_12_00_SemiCloudy"/>\n'
        '\t\t\t<property name="wind" value="0.000000, 0.000000"/>\n'
        '\t\t</atmosphere_properties>\n'
        '\t\t<water_properties>\n'
        '\t\t\t<property name="water_level" value="-100.000"/>\n'
        '\t\t\t<property name="water_texture_tile" value="1.000"/>\n'
        '\t\t\t<property name="water_normalmap_speed" value="1.000"/>\n'
        '\t\t\t<property name="water_detail_normalmap_scale" value="1.000"/>\n'
        '\t\t\t<property name="water_detail_normalmap_speed" value="1.000"/>\n'
        '\t\t\t<property name="water_detail_normalmap_power" value="1.000"/>\n'
        '\t\t\t<property name="water_material" value="river_flow"/>\n'
        '\t\t\t<property name="water_color" value="0.000, 0.000, 0.000"/>\n'
        '\t\t\t<property name="water_color_density" value="0.000"/>\n'
        '\t\t\t<property name="river_diffuse_color" value="0.000, 0.000, 0.000"/>\n'
        '\t\t\t<property name="river_transperancy" value="0.000"/>\n'
        '\t\t\t<property name="water_displacement" value="0.000"/>\n'
        '\t\t</water_properties>\n'
        '\t</environment_properties>\n'
        '\t<entities>\n'
        + "".join(entities)
        + '\t</entities>\n'
        '\t<terrain enabled="false"/>\n'
        '</scene>\n'
    )

    with open(SCENE_FILE, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"[OK] Generated showcase scene: {SCENE_FILE} (13 flagship assembled + {total_piece_entities} pieces)")


if __name__ == "__main__":
    main()
