"""
True Armaments - Thicken all bladed weapons along the Y (blade-thickness) axis by +65%
so blades read solidly in-game instead of looking paper-thin:
  - Swords / sabers (zweihander, falchion, kilij, shamshir):
      * Blade: scale Y by 1.65x across all LOD0/LOD1/LOD2
      * Scabbard: scale Y by 1.25x so thickened blades never poke through scabbards
  - Polearms / axes (bardiche, billhook, dane_axe, glaive, guisarme, halberd, poleaxe):
      * Smoothly scale thin blade geometry (|y| <= 0.012m) by 1.65x while keeping the
        cylindrical socket (|y| >= 0.017m) untouched so shafts fit seamlessly!

Run ONCE via:
  Z:\Blender\blender.exe -b --python tools\thicken_blades.py
"""
import bpy
import os
import shutil

ROOT = r"Y:\True Armaments"
ASSETS_SRC = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
GAME_SRC_WEAPONS = r"Y:\SteamLibrary\steamapps\common\Mount & Blade II Bannerlord\Modules\TrueArmaments\AssetSources\weapons"

SWORD_CATS = {"zweihander", "falchion", "kilij", "shamshir"}
POLE_AXE_CATS = {"bardiche", "billhook", "dane_axe", "glaive", "guisarme", "halberd", "poleaxe"}

BLADE_SCALE_Y = 1.65
SCABBARD_SCALE_Y = 1.25


def smooth_blade_y(y):
    """Scale thin blade faces by 1.65x, smoothly blending back to 1.0x on socket cylinder."""
    ay = abs(y)
    if ay <= 0.010:
        return y * BLADE_SCALE_Y
    if ay >= 0.017:
        return y
    # Smoothstep blend from 1.65 at 0.010 down to 1.0 at 0.017
    t = (ay - 0.010) / (0.017 - 0.010)
    s = t * t * (3.0 - 2.0 * t)
    factor = BLADE_SCALE_Y * (1.0 - s) + 1.0 * s
    return y * factor


def process_fbx(fpath, mode):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fpath)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        return False

    for obj in meshes:
        mesh = obj.data
        if mode == "sword_blade":
            for v in mesh.vertices:
                v.co.y *= BLADE_SCALE_Y
        elif mode == "scabbard":
            for v in mesh.vertices:
                v.co.y *= SCABBARD_SCALE_Y
        elif mode == "pole_blade":
            for v in mesh.vertices:
                v.co.y = smooth_blade_y(v.co.y)
        mesh.update()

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
    return True


def main():
    os.makedirs(GAME_SRC_WEAPONS, exist_ok=True)
    count = 0
    for cat in sorted(SWORD_CATS | POLE_AXE_CATS):
        cat_dir = os.path.join(ASSETS_SRC, cat)
        if not os.path.isdir(cat_dir):
            continue
        for fname in sorted(os.listdir(cat_dir)):
            if not fname.endswith(".fbx"):
                continue
            mode = None
            if cat in SWORD_CATS:
                if fname.endswith("_scabbard.fbx"):
                    mode = "scabbard"
                elif "_blade_" in fname:
                    mode = "sword_blade"
            elif cat in POLE_AXE_CATS:
                if "_blade_" in fname:
                    mode = "pole_blade"
            if not mode:
                continue
            fpath = os.path.join(cat_dir, fname)
            if process_fbx(fpath, mode):
                shutil.copy2(fpath, os.path.join(GAME_SRC_WEAPONS, fname))
                count += 1
    print(f"[DONE] Thickened {count} blade/scabbard FBX files (+65% Y on blades, +25% Y on scabbards) -> copied to game AssetSources/weapons")


if __name__ == "__main__":
    main()
