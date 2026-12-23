"""
True Armaments - Promotional Showcase GIF Generator
Renders all 13 flagship weapons in Blender (Cycles OptiX studio lighting, transparent film)
and composites them onto a dark medieval armory studio backdrop with Bannerlord-inspired
gold/ivory typography into an optimized animated GIF for GitHub README & Nexus Mods.

Usage:
  py tools/render_showcase_gif.py               # Full 13-weapon showcase GIF
  py tools/render_showcase_gif.py --test        # Quick 3-weapon single-frame visual check
  py tools/render_showcase_gif.py --composite-only  # Re-composite & rebuild GIF from rendered PNGs
"""

import argparse
import glob
import json
import math
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLENDER = r"Z:\Blender\blender.exe"
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
EXPORTS_DIR = os.path.join(SCULTA_DIR, "exports")
OUT_GIF = os.path.join(ROOT, "docs", "true_armaments_showcase.gif")
FRAMES_CACHE_DIR = os.path.join(ROOT, "previews", "showcase_gif_frames")

WIDTH = 800
HEIGHT = 450
FPS = 10
FRAMES_PER_WEAPON = 26
CROSSFADE_FRAMES = 2  # Smooth 2-frame dissolve between consecutive weapons

FLAGSHIPS = [
    ("ta_zweihander_item_07", "Flagship", "Flamberge Zweihander"),
    ("ta_poleaxe_item_01", "Trebuchet", "Knightly Poleaxe"),
    ("ta_halberd_item_01", "Bastion", "Swiss Halberd"),
    ("ta_guisarme_item_01", "Bonebreaker", "Infantry Guisarme"),
    ("ta_glaive_item_01", "Reaver", "War Glaive"),
    ("ta_billhook_item_01", "Gaff", "English Billhook"),
    ("ta_bardiche_item_01", "Druzhinnik", "Eastern Bardiche"),
    ("ta_dane_axe_item_01", "Reaper", "Dane Axe"),
    ("ta_warhammer_item_01", "Ironclad", "Horseman's Warhammer"),
    ("ta_flanged_mace_item_01", "Thunderhead", "Flanged Mace"),
    ("ta_falchion_item_01", "Butcher", "Medieval Falchion"),
    ("ta_kilij_item_01", "Kilij", "Ottoman Kilij"),
    ("ta_shamshir_item_01", "Burr", "Persian Shamshir"),
]

# Per-weapon fine tuning for ideal heroic 360-degree presentation
# tilt_deg: upward angle from lower-left pommel to upper-right blade tip
# base_yaw_deg: subtle 3/4 studio angle so 3D depth/bevels/guards read clearly throughout the 360° spin
WEAPON_TUNING = {
    "ta_zweihander_item_07": {"tilt_deg": 12.0, "base_yaw_deg": -12.0},
    "ta_poleaxe_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -10.0},
    "ta_halberd_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -10.0},
    "ta_guisarme_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -10.0},
    "ta_glaive_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -10.0},
    "ta_billhook_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -10.0},
    "ta_bardiche_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -11.0},
    "ta_dane_axe_item_01": {"tilt_deg": 11.0, "base_yaw_deg": -11.0},
    "ta_warhammer_item_01": {"tilt_deg": 12.0, "base_yaw_deg": -12.0},
    "ta_flanged_mace_item_01": {"tilt_deg": 12.5, "base_yaw_deg": -13.0},
    "ta_falchion_item_01": {"tilt_deg": 12.0, "base_yaw_deg": -12.0},
    "ta_kilij_item_01": {"tilt_deg": 11.5, "base_yaw_deg": -12.0},
    "ta_shamshir_item_01": {"tilt_deg": 10.5, "base_yaw_deg": -12.0},
}


# ---------------------------------------------------------------------------
# Embedded Blender Render Script (runs inside Blender 5.3.1 headless)
# ---------------------------------------------------------------------------
BLENDER_RENDER_SCRIPT = r'''
import json
import math
import os
import sys
import bpy
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
spec_path = argv[0]
with open(spec_path, "r", encoding="utf-8") as f:
    spec = json.load(f)

W = int(spec["width"])
H = int(spec["height"])
SAMPLES = int(spec["samples"])
SAFE_X_FRAC = float(spec.get("safe_x_frac", 0.87))
SAFE_Y_FRAC = float(spec.get("safe_y_frac", 0.56))
Y_SHIFT_PX = float(spec.get("y_shift_px", 4.0))


def setup_render_engine(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2

    # Prefer CUDA GPU (fast & instant on RTX 5060; avoids slow OptiX JIT stalls), fallback to CPU
    gpu_ready = False
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("CUDA",):
            try:
                cprefs.compute_device_type = backend
                cprefs.get_devices()
                gpu_devs = [d for d in cprefs.devices if d.type == backend]
                if gpu_devs:
                    for d in cprefs.devices:
                        d.use = (d.type == backend)
                    scene.cycles.device = "GPU"
                    gpu_ready = True
                    print(f"[Blender] Cycles GPU active: {backend} ({[d.name for d in gpu_devs]})")
                    break
            except Exception:
                pass
    except Exception as e:
        print(f"[Blender] GPU setup warning: {e}")

    if not gpu_ready:
        scene.cycles.device = "CPU"
        print("[Blender] Cycles fallback to CPU")

    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
    except Exception:
        try:
            scene.cycles.denoiser = "OPTIX"
        except Exception:
            pass

    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15

    # Color management: AgX Medium High Contrast for noble cold steel speculars without harsh clipping
    try:
        scene.view_settings.view_transform = "AgX"
        for look in ("AgX - Medium High Contrast", "AgX - High Contrast", "None"):
            try:
                scene.view_settings.look = look
                break
            except Exception:
                pass
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def build_studio_world(scene):
    """Dark studio reflection dome with high-contrast metallic softbox bands (transparent to camera)."""
    world = bpy.data.worlds.new("TA_Armory_Studio_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.15
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])

    # Horizontal studio softbox bands in elevation Z so glossy metal reflects dramatic strips
    # Map Z from [-1, 1] -> [0, 1]
    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -1.0
    map_z.inputs["From Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    ramp_z = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp_z.color_ramp
    cr.interpolation = "B_SPLINE"
    # Cool noble medieval armory reflection dome (clean slate-steel strips — zero brown/rust tint!)
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.025, 0.030, 0.040, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.16, 0.19, 0.24, 1.0)

    e1 = cr.elements.new(0.22)
    e1.color = (0.14, 0.17, 0.23, 1.0)    # Cool slate-silver under-bounce for clean lower bevels
    e2 = cr.elements.new(0.43)
    e2.color = (0.028, 0.034, 0.046, 1.0) # Deep dark slate horizon for gleaming steel contrast
    e3 = cr.elements.new(0.67)
    e3.color = (1.05, 1.12, 1.24, 1.0)    # Crisp neutral-cool studio overhead softbox reflection strip
    e4 = cr.elements.new(0.82)
    e4.color = (0.09, 0.11, 0.15, 1.0)

    nt.links.new(map_z.outputs["Result"], ramp_z.inputs["Fac"])

    # Modulate horizontally with X for studio side panels
    wave_x = nt.nodes.new("ShaderNodeTexWave")
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.inputs["Scale"].default_value = 1.4
    nt.links.new(tex_coord.outputs["Generated"], wave_x.inputs["Vector"])

    ramp_x = nt.nodes.new("ShaderNodeValToRGB")
    ramp_x.color_ramp.elements[0].position = 0.15
    ramp_x.color_ramp.elements[0].color = (0.55, 0.58, 0.65, 1.0)
    ramp_x.color_ramp.elements[1].position = 0.85
    ramp_x.color_ramp.elements[1].color = (1.35, 1.32, 1.28, 1.0)
    nt.links.new(wave_x.outputs["Fac"], ramp_x.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.blend_type = "MULTIPLY"
    mix_col.inputs["Factor"].default_value = 1.0
    nt.links.new(ramp_z.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(ramp_x.outputs["Color"], mix_col.inputs["B"])
    nt.links.new(mix_col.outputs["Result"], bg.inputs["Color"])


def create_area_light(name, loc, target, energy, color, size_x, size_y=None):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE" if size_y is not None else "SQUARE"
    ldata.size = size_x
    if size_y is not None:
        ldata.size_y = size_y
    try:
        ldata.spread = math.radians(105.0)
    except Exception:
        pass
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    bpy.context.collection.objects.link(lobj)
    lobj.location = Vector(loc)
    direction = Vector(target) - lobj.location
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def setup_studio_lights(scale=1.0):
    """3+1 dramatic medieval armory lighting rig calibrated for noble cold Bannerlord steel."""
    lights = []
    # 1. Hero Overhead-Front-Left Softbox (clean bright neutral-cool sheen gliding across steel)
    lights.append(create_area_light(
        "Key_Softbox",
        loc=(-1.35 * scale, -2.1 * scale, 1.95 * scale),
        target=(0.0, 0.0, 0.0),
        energy=195.0 * (scale ** 2),
        color=(0.94, 0.97, 1.00),
        size_x=2.5 * scale,
        size_y=0.80 * scale,
    ))
    # 2. Cool Dramatic Upper-Back Rim Light (razor-sharp silver outline on top edge of blade)
    lights.append(create_area_light(
        "Rim_Cool_Top",
        loc=(0.55 * scale, 1.65 * scale, 1.75 * scale),
        target=(0.0, 0.0, 0.0),
        energy=400.0 * (scale ** 2),
        color=(0.78, 0.88, 1.00),
        size_x=3.2 * scale,
        size_y=0.55 * scale,
    ))
    # 3. Clean Silver-Steel Lower-Back Rim Light (sculpts underside bevels without staining steel brown)
    lights.append(create_area_light(
        "Rim_Cool_Bottom",
        loc=(1.70 * scale, 1.05 * scale, -1.35 * scale),
        target=(0.0, 0.0, 0.0),
        energy=220.0 * (scale ** 2),
        color=(0.86, 0.91, 1.00),
        size_x=2.4 * scale,
        size_y=0.70 * scale,
    ))
    # 4. Gentle Neutral-Warm Front-Right Fill (keeps wood, leather & bronze rich without flattening steel)
    lights.append(create_area_light(
        "Fill_Front_Right",
        loc=(1.45 * scale, -2.40 * scale, -0.50 * scale),
        target=(0.0, 0.0, 0.0),
        energy=42.0 * (scale ** 2),
        color=(0.98, 0.96, 0.93),
        size_x=1.9 * scale,
        size_y=1.1 * scale,
    ))
    return lights


def build_showcase_material(mat, part_type, category):
    """Rich procedural PBR shaders tailored for studio promo renders."""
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
    is_eastern = category in ("kilij", "shamshir")

    if "wood" in mname:
        # Warm oiled seasoned ash / medieval hardwood
        mapping.inputs["Scale"].default_value = (20.0, 20.0, 2.5)

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 6.5
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.62
        noise.inputs["Distortion"].default_value = 1.5
        nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.rings_direction = "Z"
        wave.inputs["Scale"].default_value = 4.5
        wave.inputs["Distortion"].default_value = 5.5
        wave.inputs["Detail"].default_value = 5.0
        nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.45
        nt.links.new(noise.outputs["Fac"], mix_fac.inputs["A"])
        nt.links.new(wave.outputs["Fac"], mix_fac.inputs["B"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        if is_eastern:
            # Rich dark walnut grip for Ottoman/Persian sabres
            ramp.color_ramp.elements[0].color = (0.032, 0.014, 0.006, 1.0)
            ramp.color_ramp.elements[1].color = (0.105, 0.048, 0.020, 1.0)
        else:
            # Warm oiled seasoned medieval ash hardwood (rich amber-brown grain)
            ramp.color_ramp.elements[0].color = (0.055, 0.028, 0.012, 1.0)
            ramp.color_ramp.elements[1].color = (0.165, 0.092, 0.040, 1.0)
        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 2
        ao.inputs["Distance"].default_value = 0.04
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.45
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["To Min"].default_value = 0.48
        rough_map.inputs["To Max"].default_value = 0.70
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = 0.0

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.15
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif "leather" in mname:
        # Rich dark saddle/oxblood leather wrap
        mapping.inputs["Scale"].default_value = (14.0, 14.0, 22.0)

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 6.0
        wave.inputs["Distortion"].default_value = 0.7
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
        ramp.color_ramp.elements[0].color = (0.014, 0.007, 0.004, 1.0)
        ramp.color_ramp.elements[1].color = (0.052, 0.024, 0.013, 1.0)
        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["To Min"].default_value = 0.44
        rough_map.inputs["To Max"].default_value = 0.68
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = 0.0

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.22
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    else:
        # Metal: Bannerlord Native-style cold forged weapon_steel / dark weapon_iron / Eastern antique bronze
        is_bronze = is_eastern and part_type in ("Guard", "Pommel", "Handle")
        is_blade = (part_type == "Blade")

        if is_blade:
            # Fine directional brushed / honed micro-grain stretched along blade length Z (Bannerlord weapon_steel!)
            mapping.inputs["Scale"].default_value = (42.0, 42.0, 6.5)
        else:
            mapping.inputs["Scale"].default_value = (24.0, 24.0, 24.0)

        noise_broad = nt.nodes.new("ShaderNodeTexNoise")
        noise_broad.inputs["Scale"].default_value = 3.5 if is_blade else 6.0
        noise_broad.inputs["Detail"].default_value = 5.0
        noise_broad.inputs["Roughness"].default_value = 0.50
        nt.links.new(mapping.outputs["Vector"], noise_broad.inputs["Vector"])

        noise_fine = nt.nodes.new("ShaderNodeTexNoise")
        noise_fine.inputs["Scale"].default_value = 28.0 if is_blade else 36.0
        noise_fine.inputs["Detail"].default_value = 6.0
        noise_fine.inputs["Roughness"].default_value = 0.55
        nt.links.new(mapping.outputs["Vector"], noise_fine.inputs["Vector"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 2
        ao.inputs["Distance"].default_value = 0.035

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.55 if is_blade else 0.45
        nt.links.new(noise_broad.outputs["Fac"], mix_fac.inputs["A"])
        nt.links.new(noise_fine.outputs["Fac"], mix_fac.inputs["B"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        if is_bronze:
            # Burnished Ottoman / Persian antique brass-bronze
            ramp.color_ramp.elements[0].color = (0.38, 0.22, 0.075, 1.0)
            ramp.color_ramp.elements[1].color = (0.78, 0.54, 0.20, 1.0)
            r_min, r_max = 0.16, 0.30
            metallic = 0.96
            bump_str = 0.045
            ao_fac = 0.52
        elif is_blade:
            # Bannerlord Native weapon_steel: noble cool pewter-silver forged steel, subtle fine grain, zero mottling!
            ramp.color_ramp.elements[0].color = (0.42, 0.45, 0.50, 1.0)
            ramp.color_ramp.elements[1].color = (0.66, 0.69, 0.75, 1.0)
            r_min, r_max = 0.16, 0.27
            metallic = 0.96
            bump_str = 0.024
            ao_fac = 0.44
        else:
            # Bannerlord Native weapon_iron: dark noble charcoal-slate forged iron for guards, pommels & langets
            ramp.color_ramp.elements[0].color = (0.15, 0.17, 0.21, 1.0)
            ramp.color_ramp.elements[1].color = (0.29, 0.32, 0.37, 1.0)
            r_min, r_max = 0.24, 0.38
            metallic = 0.93
            bump_str = 0.045
            ao_fac = 0.54

        nt.links.new(mix_fac.outputs["Result"], ramp.inputs["Fac"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_fac
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["To Min"].default_value = r_min
        rough_map.inputs["To Max"].default_value = r_max
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

        bsdf.inputs["Metallic"].default_value = metallic
        if "Anisotropic" in bsdf.inputs and is_blade:
            bsdf.inputs["Anisotropic"].default_value = 0.45

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.001
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def assemble_weapon(weapon_spec):
    """Import all GLB parts, offset along Z, apply materials, smooth normals, center at origin."""
    root_empty = bpy.data.objects.new(f"root_{weapon_spec['id']}", None)
    bpy.context.collection.objects.link(root_empty)

    cat = weapon_spec["category"]
    mesh_objs = []

    for part in weapon_spec["parts"]:
        ptype = part["type"]
        glb_path = part["glb"]
        z_off = float(part["z_offset"])

        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        added = [o for o in bpy.context.scene.objects if o not in before]

        # Clear parent keeping transform and apply transforms so world coords are baked cleanly
        bpy.ops.object.select_all(action="DESELECT")
        part_meshes = [o for o in added if o.type == "MESH"]
        for o in part_meshes:
            o.select_set(True)
        if part_meshes:
            bpy.context.view_layer.objects.active = part_meshes[0]
            bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        # Remove non-mesh helper nodes from GLB
        for o in added:
            if o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)

        for o in part_meshes:
            o.location.z += z_off
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

            # Smooth shading by angle (38 deg) for crisp bevel highlights
            try:
                bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38.0))
            except Exception:
                bpy.ops.object.shade_smooth()

            # Unique material per slot so Blade vs Guard vs Handle can be styled independently
            for idx, slot in enumerate(o.material_slots):
                orig_name = slot.material.name if slot.material else "ta_steel"
                new_mat = bpy.data.materials.new(name=f"{orig_name}_{ptype}_{cat}_{idx}")
                build_showcase_material(new_mat, ptype, cat)
                slot.material = new_mat
            if len(o.material_slots) == 0:
                new_mat = bpy.data.materials.new(name=f"ta_steel_{ptype}_{cat}")
                build_showcase_material(new_mat, ptype, cat)
                o.data.materials.append(new_mat)

            mesh_objs.append(o)

    bpy.context.view_layer.update()

    # Center ONLY along Z (length), keeping X=0, Y=0 strictly on the weapon's true grip/shaft axis
    # so the 360-degree longitudinal rotation spins naturally around the shaft with ZERO wobble!
    zs = []
    for o in mesh_objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            zs.append(w.z)
    center = Vector((0.0, 0.0, (min(zs) + max(zs)) * 0.5))
    span_z = max(zs) - min(zs)

    # Shift objects so shaft midpoint sits at (0, 0, 0), then parent to root_empty
    for o in mesh_objs:
        o.location -= center
        o.parent = root_empty

    bpy.context.view_layer.update()
    return root_empty, mesh_objs, span_z


def compute_base_orientation(tilt_deg):
    """
    Map local weapon coordinates to horizontal hero studio view:
      local +Z (pommel -> tip) -> world +X (left -> right)
      local +Y (cutting edge)  -> world -Z (downward)
      local +X (thickness)     -> world -Y (toward camera)
    Then tilt around world Y by -tilt_deg so right side (blade tip) rises slightly upward!
    """
    m_horiz = Matrix((
        (0.0, 0.0, 1.0, 0.0),
        (-1.0, 0.0, 0.0, 0.0),
        (0.0, -1.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    m_tilt = Matrix.Rotation(math.radians(-tilt_deg), 4, "Y")
    return m_tilt @ m_horiz


def sample_weapon_points(mesh_objs, max_pts=2500):
    """Collect a representative subset of local-space vertices (all verts if small) for exact framing."""
    pts = []
    for o in mesh_objs:
        verts = o.data.vertices
        step = max(1, len(verts) // max_pts)
        # Store in root-local coordinates (o.matrix_local @ v.co)
        ml = o.matrix_local
        for i in range(0, len(verts), step):
            pts.append(ml @ verts[i].co)
    return pts


def frame_weapon_matrix(base_mat, yaw_deg, roll_deg):
    """Combine smooth world-Z yaw + axial roll around weapon's local Z spine."""
    m_roll = Matrix.Rotation(math.radians(roll_deg), 4, "Z")
    m_yaw = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    # Roll around weapon spine first (in local space), orient horizontally+tilt, then gentle studio yaw
    return m_yaw @ base_mat @ m_roll


def auto_fit_camera(cam_obj, pts, frame_mats):
    """
    Solve exact camera distance D and target offset (cx, cz) so that across ALL animation frames,
    the weapon fits inside SAFE_X_FRAC of width and SAFE_Y_FRAC of height with exact visual centering!
    """
    cam_data = cam_obj.data
    aspect = W / H
    # Camera sensor fit AUTO -> horizontal sensor width = 36mm when W > H
    fov_x = 2.0 * math.atan((cam_data.sensor_width * 0.5) / cam_data.lens)
    fov_y = 2.0 * math.atan(math.tan(fov_x * 0.5) / aspect)
    tan_x = math.tan(fov_x * 0.5)
    tan_y = math.tan(fov_y * 0.5)

    # First pass: estimate bounding center across all frames
    all_x, all_y, all_z = [], [], []
    for m in frame_mats:
        for p in pts:
            w = m @ p
            all_x.append(w.x)
            all_y.append(w.y)
            all_z.append(w.z)

    cx = 0.5 * (min(all_x) + max(all_x))
    cz = 0.5 * (min(all_z) + max(all_z))

    # Solve exact required camera distance D (camera at (cx, -D, cz) looking +Y)
    # For each point w = (wx, wy, wz), depth from camera is d = D + wy.
    # Screen normalized coords: u = (wx - cx) / (d * tan_x), v = (wz - cz) / (d * tan_y).
    # We need |u| <= SAFE_X_FRAC and |v| <= SAFE_Y_FRAC for every point across all frames!
    req_D = 0.25
    for m in frame_mats:
        for p in pts:
            w = m @ p
            d_x = abs(w.x - cx) / (SAFE_X_FRAC * tan_x) - w.y
            d_z = abs(w.z - cz) / (SAFE_Y_FRAC * tan_y) - w.y
            if d_x > req_D:
                req_D = d_x
            if d_z > req_D:
                req_D = d_z

    # Refine center offset in projected screen space so visual left/right and top/bottom margins match!
    us, vs = [], []
    for m in frame_mats:
        for p in pts:
            w = m @ p
            d = req_D + w.y
            us.append((w.x - cx) / (d * tan_x))
            vs.append((w.z - cz) / (d * tan_y))
    u_mid = 0.5 * (min(us) + max(us))
    v_mid = 0.5 * (min(vs) + max(vs))
    cx += u_mid * req_D * tan_x
    cz += v_mid * req_D * tan_y

    # Shift camera slightly in Z if desired to account for top title vs bottom footer heights
    # Positive Y_SHIFT_PX moves weapon slightly down (camera moves slightly up in +Z)
    cz += (Y_SHIFT_PX / (H * 0.5)) * req_D * tan_y

    cam_obj.location = Vector((cx, -req_D, cz))
    cam_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    return req_D


def main():
    os.makedirs(spec["out_dir"], exist_ok=True)
    for w_idx, w_spec in enumerate(spec["weapons"]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        setup_render_engine(scene)
        build_studio_world(scene)

        root_empty, mesh_objs, span_z = assemble_weapon(w_spec)

        # Camera with crisp 65mm telephoto lens (zero wide-angle distortion)
        cam_data = bpy.data.cameras.new("StudioCam")
        cam_data.lens = 65.0
        cam_data.sensor_width = 36.0
        cam_data.clip_start = 0.01
        cam_data.clip_end = 100.0
        cam_obj = bpy.data.objects.new("StudioCam", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        base_mat = compute_base_orientation(w_spec["tilt_deg"])
        base_yaw = float(w_spec["base_yaw_deg"])
        frame_indices = w_spec["frame_indices"]
        total_n = int(w_spec["total_frames"])

        # Smooth, constant-velocity 360-degree showcase rotation around the weapon's longitudinal shaft axis
        # combined with a subtle 3/4 studio yaw so bevels, crossguards, and heads read in full 3D at every angle!
        all_mats = []
        for fi in range(total_n):
            t = fi / max(1, total_n)  # [0, 1) -> full seamless 360° turn
            roll = 360.0 * t
            # Very gentle sinusoidal breath (±3°) on yaw to give life without distorting perspective
            yaw = base_yaw + 3.0 * math.sin(2.0 * math.pi * t)
            all_mats.append(frame_weapon_matrix(base_mat, yaw, roll))

        pts = sample_weapon_points(mesh_objs)
        cam_dist = auto_fit_camera(cam_obj, pts, all_mats)

        # Scale lights proportionally to weapon size so exposure is identical from Mace to Halberd!
        light_scale = max(0.55, span_z * 0.78)
        setup_studio_lights(scale=light_scale)

        print(
            f"[Blender] ({w_idx + 1}/{len(spec['weapons'])}) {w_spec['id']} "
            f"(span={span_z:.2f}m, cam_d={cam_dist:.2f}m, frames={len(frame_indices)})",
            flush=True,
        )

        for fi in frame_indices:
            root_empty.matrix_world = all_mats[fi]
            bpy.context.view_layer.update()
            out_png = os.path.join(spec["out_dir"], f"{w_spec['id']}_f{fi:02d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

    print("[Blender] ALL RENDERS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
'''


# ---------------------------------------------------------------------------
# Manifest Loading
# ---------------------------------------------------------------------------
def load_manifests():
    pieces = {}
    items = {}
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        for p in mf["pieces"]:
            pieces[p["id"]] = (cat, p)
        for it in mf["items"]:
            items[it["id"]] = (cat, it)
    return pieces, items


def build_weapon_spec(item_id, pieces, items, frame_indices, total_frames):
    if item_id not in items:
        raise RuntimeError(f"Item ID not found in manifests: {item_id}")
    cat, it = items[item_id]
    p_map = it["pieces"]

    h_len = float(pieces[p_map["Handle"]][1]["length_cm"]) / 100.0
    g_len = float(pieces[p_map["Guard"]][1]["length_cm"]) / 100.0 if "Guard" in p_map else 0.0

    offsets = {
        "Handle": 0.0,
        "Guard": h_len / 2.0,
        "Blade": h_len / 2.0 + g_len,
        "Pommel": -h_len / 2.0,
    }

    parts = []
    for ptype in ("Handle", "Guard", "Blade", "Pommel"):
        if ptype not in p_map:
            continue
        pid = p_map[ptype]
        pcat, pdata = pieces[pid]
        mesh = pdata.get("mesh", pid)
        glb = os.path.join(EXPORTS_DIR, pcat, f"{mesh}.glb")
        if not os.path.exists(glb):
            raise FileNotFoundError(f"Missing GLB: {glb}")
        parts.append({
            "type": ptype,
            "mesh": mesh,
            "glb": glb,
            "z_offset": offsets[ptype],
        })

    tuning = WEAPON_TUNING.get(item_id, {"tilt_deg": 11.5, "base_yaw_deg": -11.0})
    return {
        "id": item_id,
        "category": cat,
        "parts": parts,
        "tilt_deg": tuning["tilt_deg"],
        "base_yaw_deg": tuning["base_yaw_deg"],
        "frame_indices": frame_indices,
        "total_frames": total_frames,
    }


# ---------------------------------------------------------------------------
# Pillow Compositor: Dark Armory Backdrop + Bannerlord Typography + GIF Export
# ---------------------------------------------------------------------------
def load_font(candidates, size):
    from PIL import ImageFont
    fonts_dir = r"C:\Windows\Fonts"
    for name in candidates:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_tracked_text(draw, xy, text, font, fill, tracking=0, anchor="mm", shadow_color=None, shadow_offset=(0, 2)):
    """Draw horizontally centered text with custom letter spacing (tracking)."""
    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    bbox = font.getbbox("Ag")
    text_h = bbox[3] - bbox[1]

    cx, cy = xy
    if anchor.startswith("l"):
        x = cx
    elif anchor.startswith("r"):
        x = cx - total_w
    else:
        x = cx - total_w * 0.5

    y = cy - text_h * 0.5 - bbox[1]

    if shadow_color is not None:
        sx, sy = x + shadow_offset[0], y + shadow_offset[1]
        for ch, w in zip(text, widths):
            draw.text((sx, sy), ch, font=font, fill=shadow_color)
            sx += w + tracking

    cur_x = x
    for ch, w in zip(text, widths):
        draw.text((cur_x, y), ch, font=font, fill=fill)
        cur_x += w + tracking
    return total_w


def create_armory_backdrop(width, height):
    """
    Create a rich, moody dark charcoal/slate medieval armory studio backdrop with:
      - Deep slate-steel radial studio glow behind weapon
      - Subtle warm bronze atmospheric underglow
      - Smooth obsidian corner vignette
      - Delicate forged-stone micro-grain (subtle & GIF-friendly)
      - Thin gold-bronze hairline ornaments & permanent footer banner
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = (xx - width * 0.5) / (width * 0.5)
    ny = (yy - height * 0.48) / (height * 0.5)

    # Elliptical studio center glow
    r_center = np.sqrt((nx * 0.85) ** 2 + (ny * 1.15) ** 2)
    glow_main = np.exp(-(r_center ** 2) * 1.55)

    # Subtle upper-left cool studio rim haze
    r_cool = np.sqrt(((nx + 0.35) * 0.9) ** 2 + ((ny + 0.35) * 1.1) ** 2)
    glow_cool = np.exp(-(r_cool ** 2) * 2.2)

    # Subtle lower-right warm forge-bronze haze
    r_warm = np.sqrt(((nx - 0.40) * 0.95) ** 2 + ((ny - 0.35) * 1.1) ** 2)
    glow_warm = np.exp(-(r_warm ** 2) * 2.5)

    # Deep corner vignette
    r_vig = np.sqrt((nx * 0.95) ** 2 + (ny * 1.05) ** 2)
    vig = np.clip(1.0 - 0.62 * np.clip(r_vig - 0.45, 0.0, 1.5) ** 1.6, 0.22, 1.0)

    # Base obsidian-slate RGB
    base_r = 12.0 + 31.0 * glow_main + 10.0 * glow_cool + 16.0 * glow_warm
    base_g = 14.0 + 35.0 * glow_main + 14.0 * glow_cool + 10.0 * glow_warm
    base_b = 18.0 + 44.0 * glow_main + 22.0 * glow_cool + 5.0 * glow_warm

    # Very subtle smoky slate texture (band-limited smooth noise so GIF stays clean & crisp!)
    rng = np.random.default_rng(42)
    small_n = rng.normal(0.0, 1.0, (height // 10, width // 10)).astype(np.float32)
    noise_img = Image.fromarray(np.clip(small_n * 35.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
    noise_img = noise_img.resize((width, height), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(radius=6))
    smoke = (np.asarray(noise_img, dtype=np.float32) - 128.0) / 128.0

    r = np.clip((base_r + smoke * 8.5) * vig, 0, 255)
    g = np.clip((base_g + smoke * 9.0) * vig, 0, 255)
    b = np.clip((base_b + smoke * 10.5) * vig, 0, 255)

    # Subtle top & bottom dark theatrical letterbox shading so text pops with effortless readability
    top_shade = np.clip(yy / 76.0, 0.0, 1.0)
    bot_shade = np.clip((height - yy) / 92.0, 0.0, 1.0)
    band_mult = (0.58 + 0.42 * top_shade) * (0.52 + 0.48 * bot_shade)

    rgb = np.stack([r * band_mult, g * band_mult, b * band_mult], axis=-1).astype(np.uint8)
    bg = Image.fromarray(rgb, mode="RGB").convert("RGBA")

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Subtle museum-plate inner border
    draw.rectangle([10, 10, width - 11, height - 11], outline=(198, 158, 86, 48), width=1)
    # Corner L-accents in antique bronze-gold
    c_len = 16
    c_col = (212, 172, 96, 130)
    for (cx0, cy0, dx, dy) in (
        (10, 10, 1, 1),
        (width - 11, 10, -1, 1),
        (10, height - 11, 1, -1),
        (width - 11, height - 11, -1, -1),
    ):
        draw.line([(cx0, cy0), (cx0 + dx * c_len, cy0)], fill=c_col, width=2)
        draw.line([(cx0, cy0), (cx0, cy0 + dy * c_len)], fill=c_col, width=2)

    # Helper for fading antique-gold horizontal divider with center diamond ornament
    def draw_gold_rule(y_pos, half_span=280):
        cx = width // 2
        for x in range(cx - half_span, cx + half_span + 1):
            dist = abs(x - cx) / half_span
            alpha = int(170 * (1.0 - dist ** 1.7))
            if abs(x - cx) < 10:
                alpha = 0  # Leave clean gap for center diamond
            if alpha > 0:
                draw.point((x, y_pos), fill=(214, 174, 96, alpha))
        # Tiny Bannerlord-style diamond pip at center
        d = 4
        draw.polygon(
            [(cx, y_pos - d), (cx + d + 1, y_pos), (cx, y_pos + d), (cx - d - 1, y_pos)],
            fill=(222, 182, 102, 220),
        )

    draw_gold_rule(62, half_span=290)
    draw_gold_rule(366, half_span=310)

    # Permanent Bottom Banner: TRUE ARMAMENTS + 510+ POSSIBLE WEAPON COMBINATIONS
    font_brand = load_font(["georgiab.ttf", "cambriab.ttf", "timesbd.ttf"], 27)
    font_sub = load_font(["segoeuib.ttf", "segoeui.ttf", "calibrib.ttf"], 12)

    draw_tracked_text(
        draw,
        (width // 2, 394),
        "TRUE ARMAMENTS",
        font=font_brand,
        fill=(224, 184, 104, 255),
        tracking=6,
        shadow_color=(0, 0, 0, 195),
        shadow_offset=(0, 2),
    )
    draw_tracked_text(
        draw,
        (width // 2, 422),
        "510+ POSSIBLE WEAPON COMBINATIONS",
        font=font_sub,
        fill=(194, 200, 210, 235),
        tracking=3,
        shadow_color=(0, 0, 0, 185),
        shadow_offset=(0, 1),
    )

    bg = Image.alpha_composite(bg, overlay)
    return bg


def composite_weapon_frame(backdrop, weapon_rgba_path, flagship_name, hist_name, index_num, total_num):
    """Composite a rendered transparent weapon frame onto the dark armory backdrop with header text."""
    from PIL import Image, ImageDraw, ImageFilter

    width, height = backdrop.size
    canvas = backdrop.copy()

    # Load rendered transparent weapon PNG
    w_img = Image.open(weapon_rgba_path).convert("RGBA")
    if w_img.size != (width, height):
        w_img = w_img.resize((width, height), Image.Resampling.LANCZOS)

    # Subtle soft drop shadow behind weapon for physical depth
    alpha_mask = w_img.split()[3]
    shadow_alpha = alpha_mask.filter(ImageFilter.GaussianBlur(radius=10))
    # Reduce shadow opacity so it stays delicate & atmospheric
    shadow_alpha = shadow_alpha.point(lambda p: int(p * 0.48))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow_layer = Image.new("RGBA", (width, height), (3, 4, 7, 255))
    shadow.paste(shadow_layer, (0, 12), shadow_alpha)

    canvas = Image.alpha_composite(canvas, shadow)
    canvas = Image.alpha_composite(canvas, w_img)

    # Top Header Typography: "Flagship (Flamberge Zweihander)"
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_main = load_font(["georgiab.ttf", "cambriab.ttf", "timesbd.ttf"], 24)
    font_hist = load_font(["georgia.ttf", "cambria.ttc", "times.ttf"], 21)
    font_idx = load_font(["segoeuib.ttf", "segoeui.ttf"], 12)

    part1 = f"{flagship_name} "
    part2 = f"({hist_name})"
    w1 = draw.textlength(part1, font=font_main)
    w2 = draw.textlength(part2, font=font_hist)
    total_w = w1 + w2

    start_x = (width - total_w) * 0.5
    # Align baselines cleanly
    b1 = font_main.getbbox("Ag")
    y_base = 36
    y1 = y_base - (b1[3] - b1[1]) * 0.5 - b1[1]
    b2 = font_hist.getbbox("Ag")
    y2 = y_base - (b2[3] - b2[1]) * 0.5 - b2[1] + 1

    # Drop shadow
    draw.text((start_x, y1 + 2), part1, font=font_main, fill=(0, 0, 0, 195))
    draw.text((start_x + w1, y2 + 2), part2, font=font_hist, fill=(0, 0, 0, 195))
    # Main crisp ivory + warm antique bronze-gold
    draw.text((start_x, y1), part1, font=font_main, fill=(244, 238, 224, 255))
    draw.text((start_x + w1, y2), part2, font=font_hist, fill=(214, 174, 98, 255))

    # Discrete counter badge in top-right corner ("01 / 13")
    idx_text = f"{index_num:02d} / {total_num:02d}"
    draw.text((width - 68, 27), idx_text, font=font_idx, fill=(176, 152, 108, 175))

    canvas = Image.alpha_composite(canvas, overlay)
    return canvas.convert("RGB")


def save_optimized_gif(frames_rgb, out_path, fps):
    """
    Build a smooth, compact, cinema-grade animated GIF using:
      1. A balanced 255-color master palette (weighting weapon metals/wood/bronze + gold typography + dark studio slate).
      2. Deterministic 4x4 Bayer ordered dithering (eliminates dark gradient banding with ZERO temporal shimmer!).
      3. Index 255 reserved as delta transparency with disposal=1 (static backdrop/footer/header stay 100%
         unchanged across frames and delta-compress cleanly to ~4-7 MB for GitHub README & Nexus Mods).
    """
    import numpy as np
    from PIL import Image

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    duration_ms = int(round(1000.0 / fps))

    # Build a color-balanced training collage so steel, warm bronze, wood, leather, gold text,
    # and dark charcoal-slate gradients all receive generous color slots in the 255-color palette.
    sw, sh = frames_rgb[0].size
    sample_indices = sorted(set(
        int(round(i * (len(frames_rgb) - 1) / min(25, max(1, len(frames_rgb) - 1))))
        for i in range(min(26, len(frames_rgb)))
    ))

    # Collect pixel strips: (a) downsampled full frames, (b) high-contrast weapon & bronze regions,
    # (c) top/bottom typography bands — so gold/bronze/wood/steel are never starved by dark background.
    strips = []
    for fi in sample_indices:
        fr = frames_rgb[fi]
        # Full frame (dark backdrop + overall tones)
        strips.append(np.asarray(fr.resize((200, 112), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3))
        # Center weapon band (2x weight for steel, wood, leather, bronze details)
        mid = fr.crop((40, 75, sw - 40, sh - 90))
        mid_arr = np.asarray(mid.resize((240, 95), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3)
        # Keep brighter / warmer pixels (weapon body, bronze guards, highlights) at higher weight
        lum = mid_arr.mean(axis=1)
        sat = mid_arr.max(axis=1).astype(np.int16) - mid_arr.min(axis=1).astype(np.int16)
        interesting = mid_arr[(lum > 52) | (sat > 18)]
        if len(interesting) > 0:
            strips.append(interesting)
            strips.append(interesting)
        # Extra weight for rich saturated warm tones (Ottoman/Persian bronze guards & warm oiled ash wood)
        warm_rich = mid_arr[(sat > 38) & (mid_arr[:, 0] > mid_arr[:, 2] + 25)]
        if len(warm_rich) > 0:
            for _ in range(8):
                strips.append(warm_rich)
        # Header + footer typography strips (for crisp gold & ivory text)
        top_band = np.asarray(fr.crop((140, 12, sw - 140, 66)).resize((180, 24), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3)
        bot_band = np.asarray(fr.crop((140, 362, sw - 140, sh - 12)).resize((180, 30), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3)
        strips.append(top_band)
        strips.append(bot_band)

    all_px = np.concatenate(strips, axis=0)
    side = int(math.ceil(math.sqrt(len(all_px))))
    padded = np.zeros((side * side, 3), dtype=np.uint8)
    padded[: len(all_px)] = all_px
    train_img = Image.fromarray(padded.reshape((side, side, 3)), mode="RGB")

    # Reserve 255 colors (indices 0..254); index 255 = delta transparency
    master_pal = train_img.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal_data = list(master_pal.getpalette()[: 255 * 3])
    while len(pal_data) < 255 * 3:
        pal_data.append(0)
    pal_data.extend([0, 0, 0])  # Index 255 = transparency slot

    # Precompute 4x4 Bayer ordered-dither threshold matrix tiled to (HEIGHT, WIDTH)
    bayer4 = (np.array([
        [0,  8,  2, 10],
        [12, 4, 14,  6],
        [3, 11,  1,  9],
        [15, 7, 13,  5],
    ], dtype=np.float32) / 16.0 - 0.5)
    bayer_tile = np.tile(bayer4, (sh // 4 + 1, sw // 4 + 1))[:sh, :sw, None]

    def encode_ordered(dither_amp):
        arrs = []
        for f in frames_rgb:
            if dither_amp > 0.0:
                rgb_f = np.asarray(f, dtype=np.float32) + bayer_tile * dither_amp
                f_in = Image.fromarray(np.clip(rgb_f, 0.0, 255.0).astype(np.uint8), mode="RGB")
            else:
                f_in = f
            q = f_in.quantize(palette=master_pal, dither=Image.Dither.NONE)
            arrs.append(np.asarray(q, dtype=np.uint8))

        delta_frames = []
        # Frame 0: full opaque frame so loop wraparound resets cleanly
        f0 = Image.fromarray(arrs[0], mode="P")
        f0.putpalette(pal_data)
        delta_frames.append(f0)

        prev = arrs[0]
        for cur in arrs[1:]:
            diff = np.where(cur == prev, np.uint8(255), cur)
            im = Image.fromarray(diff, mode="P")
            im.putpalette(pal_data)
            delta_frames.append(im)
            prev = cur

        delta_frames[0].save(
            out_path,
            save_all=True,
            append_images=delta_frames[1:],
            duration=duration_ms,
            loop=0,
            optimize=True,
            disposal=1,
            transparency=255,
        )
        return os.path.getsize(out_path) / (1024 * 1024)

    # Gentle ordered dither (amplitude 6.0 RGB) smooths dark gradients with zero frame-to-frame shimmer!
    size_mb = encode_ordered(6.0)
    if size_mb > 9.5:
        print(f"[GIF] Ordered dither (6.0) size {size_mb:.2f} MB > 9.5 MB; tightening to 3.5...")
        size_mb = encode_ordered(3.5)
    if size_mb > 10.5:
        print(f"[GIF] Ordered dither (3.5) size {size_mb:.2f} MB > 10.5 MB; using crisp non-dithered delta...")
        size_mb = encode_ordered(0.0)

    return size_mb


def run_blender_render(weapon_specs, out_dir, samples):
    os.makedirs(out_dir, exist_ok=True)
    spec = {
        "width": WIDTH,
        "height": HEIGHT,
        "samples": samples,
        "safe_x_frac": 0.89,
        "safe_y_frac": 0.60,
        "y_shift_px": 4.0,
        "out_dir": out_dir,
        "weapons": weapon_specs,
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(spec, tf, indent=2)
        spec_path = tf.name
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as sf:
        sf.write(BLENDER_RENDER_SCRIPT)
        script_path = sf.name

    try:
        cmd = [BLENDER, "--background", "--python", script_path, "--", spec_path]
        proc = subprocess.run(cmd, capture_output=False, text=True)
        if proc.returncode != 0:
            raise SystemExit(f"Blender render failed with exit code {proc.returncode}")
    finally:
        for p in (spec_path, script_path):
            try:
                os.remove(p)
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser(description="Render True Armaments 13-flagship showcase GIF")
    ap.add_argument("--test", action="store_true", help="Render 3 hero weapons (1 mid frame each) for quick visual check")
    ap.add_argument("--composite-only", action="store_true", help="Skip Blender and rebuild composites + GIF from cached PNGs")
    ap.add_argument("--samples", type=int, default=24, help="Cycles samples per frame (default: 24)")
    ap.add_argument("--frames", type=int, default=FRAMES_PER_WEAPON, help="Frames per weapon (default: 28)")
    ap.add_argument("--fps", type=int, default=FPS, help="GIF frames per second (default: 11)")
    ap.add_argument("--out", default=OUT_GIF, help="Output GIF path")
    args = ap.parse_args()

    t0 = time.time()
    pieces, items = load_manifests()

    if args.test:
        selected = [
            FLAGSHIPS[0],   # Flamberge Zweihander
            FLAGSHIPS[1],   # Knightly Poleaxe
            FLAGSHIPS[11],  # Ottoman Kilij
        ]
        # Render 0° (broadside) and 90° (edge/3D profile) in test mode to verify steel & 360° framing!
        frame_indices = [0, args.frames // 4]
    else:
        selected = FLAGSHIPS
        frame_indices = list(range(args.frames))

    raw_dir = os.path.join(FRAMES_CACHE_DIR, "raw")
    comp_dir = os.path.join(FRAMES_CACHE_DIR, "composited")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(comp_dir, exist_ok=True)

    if not args.composite_only:
        weapon_specs = [
            build_weapon_spec(iid, pieces, items, frame_indices, args.frames)
            for (iid, _, _) in selected
        ]
        print(f"[Pipeline] Rendering {len(weapon_specs)} weapons x {len(frame_indices)} frames ({WIDTH}x{HEIGHT}, {args.samples} spp)...")
        run_blender_render(weapon_specs, raw_dir, samples=args.samples)

    print("[Pipeline] Building dark medieval armory studio backdrop...")
    backdrop = create_armory_backdrop(WIDTH, HEIGHT)

    # Composite per-weapon frames
    weapon_frame_groups = []
    total_weapons = len(FLAGSHIPS)
    flagship_index_map = {iid: idx + 1 for idx, (iid, _, _) in enumerate(FLAGSHIPS)}

    for (iid, fname, hname) in selected:
        idx_num = flagship_index_map[iid]
        group = []
        for fi in frame_indices:
            raw_png = os.path.join(raw_dir, f"{iid}_f{fi:02d}.png")
            comp_img = composite_weapon_frame(backdrop, raw_png, fname, hname, idx_num, total_weapons)
            group.append(comp_img)
            # Save hero 0° frame (and 90° frame during --test) for easy visual inspection
            if fi == 0 or (args.test and fi == args.frames // 4):
                suffix = "preview" if fi == 0 else "angle90"
                comp_path = os.path.join(comp_dir, f"{idx_num:02d}_{iid}_{suffix}.png")
                comp_img.save(comp_path)
                print(f"[Preview] Saved {comp_path}")
        weapon_frame_groups.append(group)

    if args.test:
        print(f"[Test] Completed 3 hero previews in {time.time() - t0:.1f}s -> {comp_dir}")
        return

    # Assemble full sequence with sleek 2-frame crossfade dissolve between consecutive weapons (and seamless loop!)
    from PIL import Image

    final_frames = []
    n_groups = len(weapon_frame_groups)
    for g_idx, grp in enumerate(weapon_frame_groups):
        next_grp = weapon_frame_groups[(g_idx + 1) % n_groups]
        # Keep core crisp frames, blend last CROSSFADE_FRAMES into next weapon's opening frames
        core_count = len(grp) - CROSSFADE_FRAMES
        final_frames.extend(grp[:core_count])
        for cf in range(CROSSFADE_FRAMES):
            alpha = (cf + 1) / (CROSSFADE_FRAMES + 1)
            blended = Image.blend(grp[core_count + cf], next_grp[cf], alpha)
            final_frames.append(blended)

    print(f"[GIF] Encoding {len(final_frames)} frames @ {args.fps} FPS -> {args.out} ...")
    size_mb = save_optimized_gif(final_frames, args.out, fps=args.fps)
    elapsed = time.time() - t0
    print(f"[DONE] {args.out} | {WIDTH}x{HEIGHT} | {len(final_frames)} frames @ {args.fps} FPS | {size_mb:.2f} MB | {elapsed:.1f}s")


if __name__ == "__main__":
    main()
