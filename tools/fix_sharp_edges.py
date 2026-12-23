"""
True Armaments - Fix puffy/balloon smooth shading on blades & axes (caused by welding vertices
across sharp cutting edges in fix_inverted_normals.py) by splitting edges with dihedral angle > 32 deg.
Preserves 100% of UVs and verified outward face normals while restoring crisp medieval forged edges!

Run via:
  Z:\Blender\blender.exe -b --python tools\fix_sharp_edges.py
"""
import bpy
import bmesh
import math
import os
import shutil

ROOT = r"Y:\True Armaments"
ASSETS_SRC = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
GAME_SRC_WEAPONS = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\TrueArmaments\AssetSources\weapons"

CATS = [
    "bardiche", "billhook", "dane_axe", "falchion", "flanged_mace",
    "glaive", "guisarme", "halberd", "kilij", "poleaxe",
    "shamshir", "warhammer", "zweihander",
]
ANGLE_RAD = math.radians(32.0)


def split_sharp_on_mesh(mesh_data):
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    sharp = []
    for e in bm.edges:
        if len(e.link_faces) == 2:
            if e.calc_face_angle(0.0) > ANGLE_RAD:
                sharp.append(e)
    if not sharp:
        bm.free()
        return 0
    bmesh.ops.split_edges(bm, edges=sharp)
    bm.normal_update()
    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()
    return len(sharp)


def main():
    os.makedirs(GAME_SRC_WEAPONS, exist_ok=True)
    fixed = 0
    for cat in CATS:
        cat_dir = os.path.join(ASSETS_SRC, cat)
        if not os.path.isdir(cat_dir):
            continue
        for fname in sorted(os.listdir(cat_dir)):
            if not fname.endswith(".fbx"):
                continue
            fpath = os.path.join(cat_dir, fname)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=fpath)
            meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
            tot_split = sum(split_sharp_on_mesh(o.data) for o in meshes)
            if tot_split > 0:
                bpy.ops.export_scene.fbx(
                    filepath=fpath,
                    use_selection=False,
                    global_scale=1.0,
                    apply_scale_options="FBX_SCALE_ALL",
                    axis_forward="-Z",
                    axis_up="Y",
                    mesh_smooth_type="FACE",
                    use_mesh_modifiers=True,
                    add_leaf_bones=False,
                    bake_anim=False,
                    path_mode="AUTO",
                )
                shutil.copy2(fpath, os.path.join(GAME_SRC_WEAPONS, fname))
                fixed += 1
                print(f"[SHARP] {fname:36s} split_edges={tot_split}")
    print(f"[DONE] Applied 32-deg Edge Split to {fixed} FBX files -> copied to game AssetSources/weapons")


if __name__ == "__main__":
    main()
