"""
Assemble LOD0 weapon parts (head + handle + pommel) into a full textured OBJ + MTL preview.
Usage:
  blender --background --python tools/export_preview_obj.py -- \
    --asset-dir Modules/TrueArmaments/AssetSources/warhammer_1h \
    --prefix ta_warhammer_1h \
    --half-handle 0.31 \
    --out previews/warhammer_1h/ta_warhammer_1h_full.obj
"""

import argparse
import os
import sys
import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--asset-dir", required=True)
    p.add_argument("--prefix", required=True)
    p.add_argument("--half-handle", type=float, required=True)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def import_lod0(fbx_path, lod0_name, tex_dir, z_offset):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    added = [o for o in bpy.context.scene.objects if o not in before]

    keep = None
    for o in added:
        if o.type == "MESH" and o.name == lod0_name:
            keep = o
        else:
            bpy.data.objects.remove(o, do_unlink=True)

    if keep is None:
        raise RuntimeError(f"LOD0 mesh '{lod0_name}' not found in {fbx_path}")

    keep.location.z += z_offset

    # Setup clean material pointing to baked _d and _n PNGs
    mat = bpy.data.materials.new(name=f"{lod0_name}_preview_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    d_path = os.path.join(tex_dir, f"{lod0_name}_d.png")
    if os.path.exists(d_path):
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = bpy.data.images.load(d_path)
        nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])

    n_path = os.path.join(tex_dir, f"{lod0_name}_n.png")
    if os.path.exists(n_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(n_path)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    keep.data.materials.clear()
    keep.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    keep.select_set(True)
    bpy.context.view_layer.objects.active = keep
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=0.663225)
    except Exception:
        pass
    return keep


def main():
    args = parse_args()
    asset_dir = os.path.abspath(args.asset_dir)
    tex_dir = os.path.join(asset_dir, "textures")
    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)

    parts = [
        (f"{args.prefix}_handle", 0.0),
        (f"{args.prefix}_head", args.half_handle),
        (f"{args.prefix}_pommel", -args.half_handle),
    ]
    objs = []
    for name, z_off in parts:
        fbx = os.path.join(asset_dir, f"{name}.fbx")
        objs.append(import_lod0(fbx, name, tex_dir, z_off))

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    bpy.ops.wm.obj_export(
        filepath=out_path,
        export_selected_objects=True,
        export_uv=True,
        export_normals=True,
        export_materials=True,
        path_mode="COPY",
        forward_axis="NEGATIVE_Z",
        up_axis="Y",
    )
    print(f"[OK] Exported full preview OBJ -> {out_path}")


if __name__ == "__main__":
    main()
