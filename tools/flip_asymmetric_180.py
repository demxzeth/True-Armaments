"""
True Armaments - Flip all 11 asymmetric weapon categories by 180 degrees around Z
so cutting edges / axe blades / hammer striking faces point toward +X (matching
Native Bannerlord icon & combat orientation: blade down-right on icons, forward in swings).

Run ONCE via:
  Z:\Blender\blender.exe -b --python tools\flip_asymmetric_180.py
"""
import bpy
import math
import os
import shutil
from mathutils import Matrix

ROOT = r"Y:\True Armaments"
ASSETS_SRC = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
GAME_SRC_WEAPONS = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\TrueArmaments\AssetSources\weapons"

ASYMMETRIC_CATS = [
    "bardiche",
    "billhook",
    "dane_axe",
    "falchion",
    "glaive",
    "guisarme",
    "halberd",
    "kilij",
    "poleaxe",
    "shamshir",
    "warhammer",
]

ROT_180_Z = Matrix.Rotation(math.pi, 4, "Z")


def flip_fbx(fbx_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return False

    for obj in meshes:
        obj.data.transform(ROT_180_Z)
        obj.data.update()

    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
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
    return True


def main():
    os.makedirs(GAME_SRC_WEAPONS, exist_ok=True)
    count = 0
    for cat in ASYMMETRIC_CATS:
        cat_dir = os.path.join(ASSETS_SRC, cat)
        if not os.path.isdir(cat_dir):
            continue
        for fname in sorted(os.listdir(cat_dir)):
            if not fname.endswith(".fbx"):
                continue
            src = os.path.join(cat_dir, fname)
            if flip_fbx(src):
                shutil.copy2(src, os.path.join(GAME_SRC_WEAPONS, fname))
                count += 1
    print(f"[DONE] Flipped {count} asymmetric FBX files 180 deg around Z -> copied to {GAME_SRC_WEAPONS}")


if __name__ == "__main__":
    main()
