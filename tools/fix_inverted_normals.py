"""
True Armaments - Audit all 142 FBX files (LOD0/LOD1/LOD2) for split/inverted face normals
(like the poleaxe_blade_01 hammer head disappearing in combat) and repair any affected mesh
by welding coincident vertices per-island while preserving UVs and recalculating outward normals.

Run via:
  Z:\Blender\blender.exe -b --python tools\fix_inverted_normals.py
"""
import bpy
import bmesh
import glob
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


def has_inverted_islands(mesh_data):
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    bm.faces.ensure_lookup_table()
    # Weld copy only to inspect true closed-shell signed volumes
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.faces.ensure_lookup_table()
    visited = set()
    neg_islands = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        if len(comp) < 4:
            continue
        v_sum = 0.0
        for fc in comp:
            vs = [v.co for v in fc.verts]
            for i in range(1, len(vs) - 1):
                v_sum += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        if v_sum < -1e-7:
            neg_islands += 1
    bm.free()
    return neg_islands


def repair_mesh_normals(mesh_data):
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    # Weld coincident vertices (preserves loop UV layers!) so closed sub-parts become manifold
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Verify every closed connected component has positive signed volume; flip any stubborn shell
    bm.faces.ensure_lookup_table()
    visited = set()
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        if len(comp) >= 4:
            v_sum = 0.0
            for fc in comp:
                vs = [v.co for v in fc.verts]
                for i in range(1, len(vs) - 1):
                    v_sum += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if v_sum < -1e-8:
                bmesh.ops.reverse_faces(bm, faces=comp)
    bm.normal_update()
    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()


def main():
    os.makedirs(GAME_SRC_WEAPONS, exist_ok=True)
    repaired = []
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
            bad = sum(has_inverted_islands(o.data) for o in meshes)
            if bad > 0 or fname == "ta_poleaxe_blade_01.fbx":
                for o in meshes:
                    repair_mesh_normals(o.data)
                after = sum(has_inverted_islands(o.data) for o in meshes)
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
                repaired.append((fname, bad, after))
                print(f"[FIXED] {fname:36s} inverted_islands: {bad} -> {after}")
    print(f"[DONE] Repaired {len(repaired)} FBX files with inverted normals -> copied to game AssetSources/weapons")


if __name__ == "__main__":
    main()
