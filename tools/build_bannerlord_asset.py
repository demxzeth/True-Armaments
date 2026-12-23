"""
True Armaments - Headless Blender Pipeline (GLB -> UV + PBR Bake + LODs + Bannerlord FBX)
Author: demxzeth

Usage:
  blender --background --python tools/build_bannerlord_asset.py -- \
    --input src/sculta/exports/ta_warhammer_1h_head.glb \
    --out-dir Modules/TrueArmaments/AssetSources/warhammer_1h \
    --name ta_warhammer_1h_head \
    --tex-size 1024
"""

import argparse
import math
import os
import sys
import bpy
import numpy as np


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Input .glb path")
    parser.add_argument("--out-dir", required=True, help="Output directory for FBX and textures")
    parser.add_argument("--name", required=True, help="Asset / mesh base name (e.g. ta_warhammer_1h_head)")
    parser.add_argument("--tex-size", type=int, default=1024, help="Texture resolution (1024 or 2048)")
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def build_procedural_material(mat):
    """Replace flat Sculta material with rich procedural PBR shaders for baking."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    mname = mat.name.lower()

    if "ash_wood" in mname or "dark_wood" in mname or "wood" in mname:
        is_dark = "dark" in mname
        # Elongated grain along Z
        mapping.inputs["Scale"].default_value = (18.0, 18.0, 2.2)

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 6.0
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        noise.inputs["Distortion"].default_value = 1.6
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.rings_direction = "Z"
        wave.inputs["Scale"].default_value = 4.5
        wave.inputs["Distortion"].default_value = 6.0
        wave.inputs["Detail"].default_value = 5.0
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.45
        nt.links.new(noise.outputs["Fac"], mix_fac.inputs["A"])
        nt.links.new(wave.outputs["Fac"], mix_fac.inputs["B"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        if is_dark:
            ramp.color_ramp.elements[0].color = (0.07, 0.04, 0.022, 1.0)
            ramp.color_ramp.elements[1].color = (0.19, 0.11, 0.06, 1.0)
        else:
            # Light medieval ash wood (Photo 2)
            ramp.color_ramp.elements[0].color = (0.28, 0.20, 0.12, 1.0)
            ramp.color_ramp.elements[1].color = (0.50, 0.39, 0.25, 1.0)
        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["From Min"].default_value = 0.0
        rough_map.inputs["From Max"].default_value = 1.0
        rough_map.inputs["To Min"].default_value = 0.66
        rough_map.inputs["To Max"].default_value = 0.84
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

        bsdf.inputs["Metallic"].default_value = 0.0

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.18
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif "leather" in mname:
        mapping.inputs["Scale"].default_value = (12.0, 12.0, 18.0)

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 6.5
        wave.inputs["Distortion"].default_value = 0.8
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 55.0
        nt.links.new(mapping.outputs["Vector"], vor.inputs["Vector"])

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.35
        nt.links.new(wave.outputs["Fac"], mix_fac.inputs["A"])
        nt.links.new(vor.outputs["Distance"], mix_fac.inputs["B"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.045, 0.028, 0.020, 1.0)
        ramp.color_ramp.elements[1].color = (0.12, 0.075, 0.052, 1.0)
        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["To Min"].default_value = 0.72
        rough_map.inputs["To Max"].default_value = 0.90
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

        bsdf.inputs["Metallic"].default_value = 0.0

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    else:
        # Forged medieval steel with dark scale in crevices & worn bright edges
        mapping.inputs["Scale"].default_value = (18.0, 18.0, 18.0)

        noise_hammer = nt.nodes.new("ShaderNodeTexNoise")
        noise_hammer.inputs["Scale"].default_value = 9.0
        noise_hammer.inputs["Detail"].default_value = 12.0
        noise_hammer.inputs["Roughness"].default_value = 0.65
        nt.links.new(mapping.outputs["Vector"], noise_hammer.inputs["Vector"])

        noise_fine = nt.nodes.new("ShaderNodeTexNoise")
        noise_fine.inputs["Scale"].default_value = 48.0
        noise_fine.inputs["Detail"].default_value = 8.0
        nt.links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

        ao_node = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao_node.samples = 8
        ao_node.inputs["Distance"].default_value = 0.035

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.35
        nt.links.new(noise_hammer.outputs["Fac"], mix_fac.inputs["A"])
        nt.links.new(noise_fine.outputs["Fac"], mix_fac.inputs["B"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.26, 0.27, 0.30, 1.0)
        ramp.color_ramp.elements[1].color = (0.68, 0.70, 0.74, 1.0)
        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])

        # Multiply slight forge-scale darkening into crevices
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.55
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao_node.outputs["Color"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["To Min"].default_value = 0.22
        rough_map.inputs["To Max"].default_value = 0.45
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

        bsdf.inputs["Metallic"].default_value = 0.93

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def set_bake_target_all_materials(obj, img):
    """Ensure every material on obj has an active selected Image Texture node pointing to img."""
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        for n in nt.nodes:
            n.select = False
        tex_node = nt.nodes.get("__BAKE_TARGET__")
        if tex_node is None:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.name = "__BAKE_TARGET__"
        tex_node.image = img
        tex_node.select = True
        nt.nodes.active = tex_node


def bake_pass(obj, img, bake_type, pass_filter=None, samples=8, normal_g="NEG_Y"):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    set_bake_target_all_materials(obj, img)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    kwargs = {
        "type": bake_type,
        "margin": 8,
        "use_clear": True,
    }
    if pass_filter is not None:
        kwargs["pass_filter"] = pass_filter
    if bake_type == "NORMAL":
        kwargs["normal_space"] = "TANGENT"
        kwargs["normal_r"] = "POS_X"
        kwargs["normal_g"] = normal_g  # DirectX -Y for Bannerlord!
        kwargs["normal_b"] = "POS_Z"

    bpy.ops.object.bake(**kwargs)


def bake_socket_via_emit(obj, img, bsdf_input_name):
    """Bake any Principled BSDF input (Base Color, Metallic, Roughness) accurately via EMIT."""
    saved_links = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out or not bsdf:
            continue
        inp = bsdf.inputs[bsdf_input_name]
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.name = "__TMP_BAKE_EMIT__"
        emit.inputs["Strength"].default_value = 1.0
        if inp.is_linked:
            nt.links.new(inp.links[0].from_socket, emit.inputs["Color"])
        else:
            val = inp.default_value
            if isinstance(val, (float, int)):
                emit.inputs["Color"].default_value = (val, val, val, 1.0)
            else:
                emit.inputs["Color"].default_value = tuple(val)
        for link in list(out.inputs["Surface"].links):
            saved_links.append((nt, link.from_socket, out.inputs["Surface"]))
            nt.links.remove(link)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    bake_pass(obj, img, "EMIT", samples=1)

    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        emit = nt.nodes.get("__TMP_BAKE_EMIT__")
        if emit:
            nt.nodes.remove(emit)
    for nt, from_sock, to_sock in saved_links:
        nt.links.new(from_sock, to_sock)


def save_image(img, filepath):
    abs_path = os.path.abspath(filepath)
    img.filepath_raw = abs_path
    img.file_format = "PNG"
    img.save()
    if not os.path.exists(abs_path):
        raise RuntimeError(f"Failed to save baked texture: {abs_path}")


def create_lod(src_obj, lod_name, ratio, min_tris=28):
    lod = src_obj.copy()
    lod.data = src_obj.data.copy()
    lod.name = lod_name
    lod.data.name = lod_name
    bpy.context.collection.objects.link(lod)

    current_tris = len(lod.data.polygons)
    effective_ratio = max(ratio, min(1.0, min_tris / max(1, current_tris)))
    if effective_ratio < 0.98:
        mod = lod.modifiers.new(name="Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = effective_ratio
        bpy.ops.object.select_all(action="DESELECT")
        lod.select_set(True)
        bpy.context.view_layer.objects.active = lod
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return lod


def main():
    args = parse_args()
    args.input = os.path.abspath(args.input)
    args.out_dir = os.path.abspath(args.out_dir)
    os.makedirs(args.out_dir, exist_ok=True)
    tex_dir = os.path.join(args.out_dir, "textures")
    os.makedirs(tex_dir, exist_ok=True)

    clear_scene()

    # Configure Cycles CPU for baking
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_denoising = False

    # Import GLB
    bpy.ops.import_scene.gltf(filepath=args.input)

    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"No mesh objects found in {args.input}")

    # Apply transforms to all imported objects first, keeping origin at world (0,0,0)
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]

    # Clear parent keeping transform so world coordinates match Sculta exactly
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Join into single mesh object
    if len(mesh_objs) > 1:
        bpy.ops.object.join()

    obj = bpy.context.view_layer.objects.active
    obj.name = args.name
    obj.data.name = args.name

    # Delete leftover empties/cameras/lights
    for o in list(bpy.context.scene.objects):
        if o != obj:
            bpy.data.objects.remove(o, do_unlink=True)

    # Ensure origin is strictly at world (0,0,0) with identity transform
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    scene.cursor.location = (0.0, 0.0, 0.0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")

    # Ensure UV layer exists before unwrap
    if not obj.data.uv_layers:
        uv_layer = obj.data.uv_layers.new(name="UVMap")
        obj.data.uv_layers.active = uv_layer
        uv_layer.active_render = True

    # Clean topology: triangulate + recalculate normals outside + UV unwrap
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris(quad_method="BEAUTY", ngon_method="BEAUTY")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(66.0),
        island_margin=0.015,
        correct_aspect=True,
    )
    bpy.ops.object.mode_set(mode="OBJECT")

    # Smooth shading by angle (38 deg) + Weighted Normals for clean AAA highlights on bevels & rounds
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38.0))
    except Exception:
        bpy.ops.object.shade_smooth()
    try:
        wn = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
        wn.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=wn.name)
    except Exception:
        pass

    # Upgrade materials to procedural PBR for baking
    if len(obj.material_slots) == 0:
        default_mat = bpy.data.materials.new(name="ta_steel")
        obj.data.materials.append(default_mat)
    for slot in obj.material_slots:
        if slot.material:
            build_procedural_material(slot.material)

    size = args.tex_size

    # Bake Albedo / Diffuse (_d.png, sRGB) via EMIT so metallic Base Color bakes cleanly
    img_d = bpy.data.images.new(f"{args.name}_d", width=size, height=size, alpha=False)
    img_d.colorspace_settings.name = "sRGB"
    bake_socket_via_emit(obj, img_d, "Base Color")
    path_d = os.path.join(tex_dir, f"{args.name}_d.png")
    save_image(img_d, path_d)

    # Bake Normal (_n.png, DirectX -Y, Non-Color)
    img_n = bpy.data.images.new(f"{args.name}_n", width=size, height=size, alpha=False)
    img_n.colorspace_settings.name = "Non-Color"
    bake_pass(obj, img_n, "NORMAL", samples=2, normal_g="NEG_Y")
    path_n = os.path.join(tex_dir, f"{args.name}_n.png")
    save_image(img_n, path_n)

    # Bake Metallic, Roughness, AO -> Pack into Bannerlord _s.png (R=Metallic, G=1-Roughness, B=AO)
    img_met = bpy.data.images.new("__tmp_met", width=size, height=size, alpha=False)
    img_met.colorspace_settings.name = "Non-Color"
    bake_socket_via_emit(obj, img_met, "Metallic")

    img_rgh = bpy.data.images.new("__tmp_rgh", width=size, height=size, alpha=False)
    img_rgh.colorspace_settings.name = "Non-Color"
    bake_socket_via_emit(obj, img_rgh, "Roughness")

    img_ao = bpy.data.images.new("__tmp_ao", width=size, height=size, alpha=False)
    img_ao.colorspace_settings.name = "Non-Color"
    bake_pass(obj, img_ao, "AO", samples=16)

    met_px = np.array(img_met.pixels[:], dtype=np.float32).reshape((size, size, 4))
    rgh_px = np.array(img_rgh.pixels[:], dtype=np.float32).reshape((size, size, 4))
    ao_px = np.array(img_ao.pixels[:], dtype=np.float32).reshape((size, size, 4))

    spec_px = np.ones((size, size, 4), dtype=np.float32)
    spec_px[:, :, 0] = np.clip(met_px[:, :, 0], 0.0, 1.0)           # R = Metallic
    spec_px[:, :, 1] = np.clip(1.0 - rgh_px[:, :, 0], 0.0, 1.0)     # G = Smoothness (1 - Roughness)
    spec_px[:, :, 2] = np.clip(ao_px[:, :, 0], 0.0, 1.0)            # B = AO
    spec_px[:, :, 3] = 1.0

    img_s = bpy.data.images.new(f"{args.name}_s", width=size, height=size, alpha=False)
    img_s.colorspace_settings.name = "Non-Color"
    img_s.pixels.foreach_set(spec_px.ravel())
    path_s = os.path.join(tex_dir, f"{args.name}_s.png")
    save_image(img_s, path_s)

    # Replace multi-slot procedural materials with 1 clean unified Bannerlord material
    final_mat = bpy.data.materials.new(name=f"{args.name}_mat")
    final_mat.use_nodes = True
    fnt = final_mat.node_tree
    fbsdf = next(n for n in fnt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_d_node = fnt.nodes.new("ShaderNodeTexImage")
    tex_d_node.image = img_d
    fnt.links.new(tex_d_node.outputs["Color"], fbsdf.inputs["Base Color"])

    obj.data.materials.clear()
    obj.data.materials.append(final_mat)

    # Create LOD1 (~50%) and LOD2 (~25%)
    lod1 = create_lod(obj, f"{args.name}_lod1", 0.50)
    lod2 = create_lod(obj, f"{args.name}_lod2", 0.25)

    # Export FBX (LOD0 + LOD1 + LOD2)
    bpy.ops.object.select_all(action="DESELECT")
    for o in (obj, lod1, lod2):
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj

    fbx_path = os.path.join(args.out_dir, f"{args.name}.fbx")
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

    print(
        f"[OK] {args.name}: "
        f"LOD0={len(obj.data.polygons)} tris, "
        f"LOD1={len(lod1.data.polygons)} tris, "
        f"LOD2={len(lod2.data.polygons)} tris -> {fbx_path}"
    )


if __name__ == "__main__":
    main()
