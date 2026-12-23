"""
True Armaments - Single-pass Blender batch reorientation of all 142 weapon FBXs
to 100% Native Bannerlord crafting coordinate convention:
  1. Rotate +90 deg around Z: our +Y (cutting edge / quillons) -> Native -X,
     our X (flat face / thickness) -> Native Y.
     Fixes swords/polearms stabbing into character's back AND ensures sharp edge strikes in combat!
  2. Center Z to [-L/2 .. +L/2] matching Native vlandian_noble_blade_4 / scabbard / pommel:
     - Blade:    dz = -length_m / 2
     - Scabbard: dz = -blade_length_m / 2
     - Pommel:   dz = +length_m / 2
     - Handle / Guard: dz = 0.0 (already centered)
     Fixes floating blades off icons and floating scabbards 45 cm below the belt!
  3. Recalculates outward normals cleanly while preserving 100% of existing UV maps
     (zero texture re-baking needed!).

Run:
  Z:\Blender\blender.exe -b --python tools\reorient_all_fbx.py

Author: demxzeth
"""

import glob
import json
import math
import os
import shutil

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
ASSETS_SRC = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
STAGE_DIR = os.path.join(ASSETS_SRC, "_reimport_all_142")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def collect_tasks():
    tasks = []
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        mf = json.load(open(mf_path, "r", encoding="utf-8"))
        for p in mf["pieces"]:
            pt = p["type"]
            mesh = p.get("mesh", p["id"])
            L = float(p["length_cm"]) / 100.0
            if pt == "Blade":
                dz = -L / 2.0
            elif pt == "Pommel":
                dz = +L / 2.0
            else:
                dz = 0.0
            tasks.append((cat, mesh, pt, dz))
            if p.get("holster_mesh"):
                # Scabbard matches its blade's exact -L/2 centering so mouth sits flush at -L/2!
                tasks.append((cat, p["holster_mesh"], "Scabbard", -L / 2.0))
    return tasks


def main():
    os.makedirs(STAGE_DIR, exist_ok=True)
    for old in glob.glob(os.path.join(STAGE_DIR, "*.fbx")):
        os.remove(old)

    tasks = collect_tasks()
    print(f"[START] Reorienting {len(tasks)} FBX files (+90 deg Z + Native Z-centering)...")

    rot_z_90 = Matrix.Rotation(math.radians(90.0), 4, "Z")
    ok = 0
    for cat, mesh_name, ptype, dz in tasks:
        fbx_path = os.path.join(ASSETS_SRC, cat, f"{mesh_name}.fbx")
        if not os.path.exists(fbx_path):
            print(f"[MISS] {fbx_path}")
            continue

        clear_scene()
        bpy.ops.import_scene.fbx(filepath=fbx_path)

        mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        if not mesh_objs:
            print(f"[ERR] No meshes in {fbx_path}")
            continue

        xform = Matrix.Translation(Vector((0.0, 0.0, dz))) @ rot_z_90

        for o in mesh_objs:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

            # Bake rotation (+90 Z) and Z-centering directly into mesh vertices (preserves UVs 100%)
            o.data.transform(xform)
            o.data.update()

            # Ensure clean outward normals
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.normals_make_consistent(inside=False)
            bpy.ops.object.mode_set(mode="OBJECT")

        # Export updated FBX overwriting category FBX + staging flat copy for batch Modding Kit Update
        bpy.ops.object.select_all(action="DESELECT")
        for o in mesh_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = mesh_objs[0]

        bpy.ops.export_scene.fbx(
            filepath=fbx_path,
            use_selection=True,
            global_scale=1.0,
            apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_ALL",
            axis_forward="-Z",
            axis_up="Y",
            mesh_smooth_type="FACE",
            add_leaf_bones=False,
            bake_anim=False,
            path_mode="RELATIVE",
        )
        shutil.copy2(fbx_path, os.path.join(STAGE_DIR, f"{mesh_name}.fbx"))
        ok += 1

    print(f"[DONE] Reoriented {ok}/{len(tasks)} FBX files -> staged in {STAGE_DIR}")


if __name__ == "__main__":
    main()
