"""
True Armaments - Modular Weapon Crafting Showcase GIF Generator
Demonstrates step-by-step modular part swapping (Guard / Handle / Pommel / Blade)
across 5 distinct weapon classes (Zweihander, Falchion, Halberd, Warhammer, Bardiche)
in the exact same dark medieval armory studio style as the flagship showcase GIF.

Usage:
  py tools/render_modularity_gif.py                 # Full 5-weapon, 26-step modularity GIF
  py tools/render_modularity_gif.py --composite-only  # Re-composite & rebuild GIF from cached PNGs
"""

import argparse
import glob
import json
import math
import os
import subprocess
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLENDER = r"Z:\Blender\blender.exe"
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
EXPORTS_DIR = os.path.join(SCULTA_DIR, "exports")
OUT_GIF = os.path.join(ROOT, "docs", "true_armaments_modularity.gif")
FRAMES_CACHE_DIR = os.path.join(ROOT, "previews", "modularity_gif_frames")

WIDTH = 800
HEIGHT = 450

# Rhythmic timing (ms) for crisp modular inspection
HOLD_STEP_MS = 650          # Pause on each swapped part so the eye reads the change cleanly
HOLD_FINAL_MS = 850         # Slightly longer pause on the final assembled weapon of each class
SWAP_FADE_FRAMES = 2        # Quick, snappy 2-frame morph between part swaps
SWAP_FADE_MS = 70           # 70 ms per crossfade frame (140 ms total morph)
WEAPON_FADE_FRAMES = 4      # Smooth 4-frame dissolve between weapon classes
WEAPON_FADE_MS = 70         # 70 ms per dissolve frame (280 ms total transition)

# 5 Weapon Classes with step-by-step modular swaps (non-flagship progressions)
MODULAR_SEQUENCES = [
    {
        "name": "zweihander",
        "category": "zweihander",
        "tilt_deg": 11.5,
        "yaw_deg": -15.0,
        "roll_deg": 6.0,   # Subtle downward roll keeps broad blade bevels & fullers rich cold steel (no flat glare!)
        "steps": [
            {"Blade": "ta_zweihander_blade_01", "Guard": "ta_zweihander_guard_01", "Handle": "ta_zweihander_handle_01", "Pommel": "ta_zweihander_pommel_01"},
            {"Blade": "ta_zweihander_blade_01", "Guard": "ta_zweihander_guard_03", "Handle": "ta_zweihander_handle_01", "Pommel": "ta_zweihander_pommel_01"},
            {"Blade": "ta_zweihander_blade_01", "Guard": "ta_zweihander_guard_03", "Handle": "ta_zweihander_handle_03", "Pommel": "ta_zweihander_pommel_01"},
            {"Blade": "ta_zweihander_blade_01", "Guard": "ta_zweihander_guard_03", "Handle": "ta_zweihander_handle_03", "Pommel": "ta_zweihander_pommel_02"},
            {"Blade": "ta_zweihander_blade_03", "Guard": "ta_zweihander_guard_03", "Handle": "ta_zweihander_handle_03", "Pommel": "ta_zweihander_pommel_02"},
            {"Blade": "ta_zweihander_blade_04", "Guard": "ta_zweihander_guard_03", "Handle": "ta_zweihander_handle_03", "Pommel": "ta_zweihander_pommel_02"},
        ],
    },
    {
        "name": "falchion",
        "category": "falchion",
        "tilt_deg": 11.5,
        "yaw_deg": -16.0,
        "roll_deg": 6.0,   # Shows Venetian knuckle-bow & shell guard cleanly with rich sculpted blade steel
        "steps": [
            {"Blade": "ta_falchion_blade_01", "Guard": "ta_falchion_guard_01", "Handle": "ta_falchion_handle_01", "Pommel": "ta_falchion_pommel_01"},
            {"Blade": "ta_falchion_blade_01", "Guard": "ta_falchion_guard_02", "Handle": "ta_falchion_handle_01", "Pommel": "ta_falchion_pommel_01"},
            {"Blade": "ta_falchion_blade_01", "Guard": "ta_falchion_guard_03", "Handle": "ta_falchion_handle_01", "Pommel": "ta_falchion_pommel_01"},
            {"Blade": "ta_falchion_blade_01", "Guard": "ta_falchion_guard_03", "Handle": "ta_falchion_handle_03", "Pommel": "ta_falchion_pommel_01"},
            {"Blade": "ta_falchion_blade_03", "Guard": "ta_falchion_guard_03", "Handle": "ta_falchion_handle_03", "Pommel": "ta_falchion_pommel_01"},
            {"Blade": "ta_falchion_blade_04", "Guard": "ta_falchion_guard_03", "Handle": "ta_falchion_handle_03", "Pommel": "ta_falchion_pommel_01"},
        ],
    },
    {
        "name": "halberd",
        "category": "halberd",
        "tilt_deg": 10.5,
        "yaw_deg": -12.0,
        "roll_deg": 6.0,
        "steps": [
            {"Blade": "ta_halberd_blade_01", "Handle": "ta_halberd_handle_01", "Pommel": "ta_halberd_pommel_01"},
            {"Blade": "ta_halberd_blade_01", "Handle": "ta_halberd_handle_02", "Pommel": "ta_halberd_pommel_01"},
            {"Blade": "ta_halberd_blade_01", "Handle": "ta_halberd_handle_02", "Pommel": "ta_halberd_pommel_02"},
            {"Blade": "ta_halberd_blade_02", "Handle": "ta_halberd_handle_02", "Pommel": "ta_halberd_pommel_02"},
            {"Blade": "ta_halberd_blade_03", "Handle": "ta_halberd_handle_02", "Pommel": "ta_halberd_pommel_02"},
        ],
    },
    {
        "name": "warhammer",
        "category": "warhammer",
        "tilt_deg": 11.0,
        "yaw_deg": -15.0,
        "roll_deg": 5.0,
        "steps": [
            {"Blade": "ta_warhammer_blade_01", "Handle": "ta_warhammer_handle_01", "Pommel": "ta_warhammer_pommel_01"},
            {"Blade": "ta_warhammer_blade_01", "Handle": "ta_warhammer_handle_02", "Pommel": "ta_warhammer_pommel_01"},
            {"Blade": "ta_warhammer_blade_01", "Handle": "ta_warhammer_handle_03", "Pommel": "ta_warhammer_pommel_01"},
            {"Blade": "ta_warhammer_blade_03", "Handle": "ta_warhammer_handle_03", "Pommel": "ta_warhammer_pommel_01"},
            {"Blade": "ta_warhammer_blade_04", "Handle": "ta_warhammer_handle_03", "Pommel": "ta_warhammer_pommel_01"},
        ],
    },
    {
        "name": "bardiche",
        "category": "bardiche",
        "tilt_deg": 10.5,
        "yaw_deg": -13.0,
        "roll_deg": 6.0,
        "steps": [
            {"Blade": "ta_bardiche_blade_01", "Handle": "ta_bardiche_handle_01", "Pommel": "ta_bardiche_pommel_01"},
            {"Blade": "ta_bardiche_blade_01", "Handle": "ta_bardiche_handle_02", "Pommel": "ta_bardiche_pommel_01"},
            {"Blade": "ta_bardiche_blade_02", "Handle": "ta_bardiche_handle_02", "Pommel": "ta_bardiche_pommel_01"},
            {"Blade": "ta_bardiche_blade_03", "Handle": "ta_bardiche_handle_02", "Pommel": "ta_bardiche_pommel_01"},
        ],
    },
]


# ---------------------------------------------------------------------------
# Embedded Blender Render Script (Cycles CUDA, Bannerlord Cold Steel Shaders)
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
SAFE_X_FRAC = float(spec.get("safe_x_frac", 0.89))
SAFE_Y_FRAC = float(spec.get("safe_y_frac", 0.66))
# Shift weapon upward into the open studio space above the bottom footer (no top title!)
Y_SHIFT_PX = float(spec.get("y_shift_px", -34.0))


def setup_render_engine(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 1
    scene.cycles.transparent_max_bounces = 2

    gpu_ready = False
    try:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        cprefs.compute_device_type = "CUDA"
        cprefs.get_devices()
        gpu_devs = [d for d in cprefs.devices if d.type == "CUDA"]
        if gpu_devs:
            for d in cprefs.devices:
                d.use = (d.type == "CUDA")
            scene.cycles.device = "GPU"
            gpu_ready = True
            print(f"[Blender] Cycles GPU active: CUDA ({[d.name for d in gpu_devs]})")
    except Exception as e:
        print(f"[Blender] GPU setup warning: {e}")

    if not gpu_ready:
        scene.cycles.device = "CPU"

    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_use_gpu = True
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
    scene.view_settings.exposure = -0.08
    scene.view_settings.gamma = 1.0


def build_studio_world(scene):
    """Cool noble medieval armory reflection dome matching the flagship showcase GIF."""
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

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -1.0
    map_z.inputs["From Max"].default_value = 1.0
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])

    ramp_z = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp_z.color_ramp
    cr.interpolation = "B_SPLINE"
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.025, 0.030, 0.040, 1.0)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.16, 0.19, 0.24, 1.0)

    e1 = cr.elements.new(0.22)
    e1.color = (0.14, 0.17, 0.23, 1.0)
    e2 = cr.elements.new(0.43)
    e2.color = (0.028, 0.034, 0.046, 1.0)
    e3 = cr.elements.new(0.67)
    e3.color = (1.05, 1.12, 1.24, 1.0)
    e4 = cr.elements.new(0.82)
    e4.color = (0.09, 0.11, 0.15, 1.0)

    nt.links.new(map_z.outputs["Result"], ramp_z.inputs["Fac"])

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
    """Exact same 4-light noble medieval armory rig as the flagship showcase GIF."""
    lights = []
    lights.append(create_area_light(
        "Key_Softbox",
        loc=(-1.35 * scale, -2.1 * scale, 1.95 * scale),
        target=(0.0, 0.0, 0.0),
        energy=195.0 * (scale ** 2),
        color=(0.94, 0.97, 1.00),
        size_x=2.5 * scale,
        size_y=0.80 * scale,
    ))
    lights.append(create_area_light(
        "Rim_Cool_Top",
        loc=(0.55 * scale, 1.65 * scale, 1.75 * scale),
        target=(0.0, 0.0, 0.0),
        energy=400.0 * (scale ** 2),
        color=(0.78, 0.88, 1.00),
        size_x=3.2 * scale,
        size_y=0.55 * scale,
    ))
    lights.append(create_area_light(
        "Rim_Cool_Bottom",
        loc=(1.70 * scale, 1.05 * scale, -1.35 * scale),
        target=(0.0, 0.0, 0.0),
        energy=220.0 * (scale ** 2),
        color=(0.86, 0.91, 1.00),
        size_x=2.4 * scale,
        size_y=0.70 * scale,
    ))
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
    """Bannerlord Native-style cold weapon_steel / weapon_iron + ash/dark oak wood + leather."""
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

    if "wood" in mname:
        is_dark = "dark" in mname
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
        if is_dark:
            # Dark seasoned medieval oak / walnut (contrasts crisply with ash wood on handle swaps!)
            ramp.color_ramp.elements[0].color = (0.020, 0.010, 0.005, 1.0)
            ramp.color_ramp.elements[1].color = (0.068, 0.036, 0.017, 1.0)
        else:
            # Warm oiled seasoned medieval ash hardwood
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
        rough_map.inputs["To Min"].default_value = 0.46
        rough_map.inputs["To Max"].default_value = 0.68
        nt.links.new(mix_fac.outputs["Result"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value = 0.0

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.15
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(mix_fac.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif "leather" in mname:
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
        # Pure noble Bannerlord cold forged steel (Blade) & dark charcoal forged iron (Guard/Pommel/Handle metal)
        is_blade = (part_type == "Blade")
        if is_blade:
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
        if is_blade:
            ramp.color_ramp.elements[0].color = (0.42, 0.45, 0.50, 1.0)
            ramp.color_ramp.elements[1].color = (0.66, 0.69, 0.75, 1.0)
            r_min, r_max = 0.16, 0.27
            metallic = 0.96
            bump_str = 0.024
            ao_fac = 0.44
        else:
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


def import_step_weapon(step_parts, category, root_name, orient_mat, shared_z_center):
    """
    Assemble a weapon step using exact Bannerlord/Sculta Z offsets, then shift by shared_z_center
    so unchanged parts stay 100% PIXEL-LOCKED across swaps!
    """
    root_empty = bpy.data.objects.new(root_name, None)
    bpy.context.collection.objects.link(root_empty)

    mesh_objs = []
    for part in step_parts:
        ptype = part["type"]
        glb_path = part["glb"]
        z_off = float(part["z_offset"])

        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        added = [o for o in bpy.context.scene.objects if o not in before]

        bpy.ops.object.select_all(action="DESELECT")
        part_meshes = [o for o in added if o.type == "MESH"]
        for o in part_meshes:
            o.select_set(True)
        if part_meshes:
            bpy.context.view_layer.objects.active = part_meshes[0]
            bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        for o in added:
            if o.type != "MESH":
                bpy.data.objects.remove(o, do_unlink=True)

        for o in part_meshes:
            o.location.z += z_off
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

            try:
                bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38.0))
            except Exception:
                bpy.ops.object.shade_smooth()

            for idx, slot in enumerate(o.material_slots):
                orig_name = slot.material.name if slot.material else "ta_steel"
                new_mat = bpy.data.materials.new(name=f"{orig_name}_{ptype}_{category}_{root_name}_{idx}")
                build_showcase_material(new_mat, ptype, category)
                slot.material = new_mat
            if len(o.material_slots) == 0:
                new_mat = bpy.data.materials.new(name=f"ta_steel_{ptype}_{category}_{root_name}")
                build_showcase_material(new_mat, ptype, category)
                o.data.materials.append(new_mat)

            o.location.z -= shared_z_center
            o.parent = root_empty
            mesh_objs.append(o)

    root_empty.matrix_world = orient_mat
    bpy.context.view_layer.update()
    return root_empty, mesh_objs


def compute_weapon_orient_matrix(tilt_deg, yaw_deg, roll_deg):
    """Horizontal hero orientation (+Z -> +X, +Y -> -Z, +X -> -Y) + heroic 3/4 tilt/yaw/roll."""
    m_horiz = Matrix((
        (0.0, 0.0, 1.0, 0.0),
        (-1.0, 0.0, 0.0, 0.0),
        (0.0, -1.0, 0.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))
    m_tilt = Matrix.Rotation(math.radians(-tilt_deg), 4, "Y")
    m_roll = Matrix.Rotation(math.radians(roll_deg), 4, "Z")
    m_yaw = Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
    return m_yaw @ m_tilt @ m_horiz @ m_roll


def auto_fit_camera_union(cam_obj, world_pts):
    """Lock ONE camera for all steps of a weapon class so every step fits with zero clipping & zero jitter."""
    cam_data = cam_obj.data
    aspect = W / H
    fov_x = 2.0 * math.atan((cam_data.sensor_width * 0.5) / cam_data.lens)
    fov_y = 2.0 * math.atan(math.tan(fov_x * 0.5) / aspect)
    tan_x = math.tan(fov_x * 0.5)
    tan_y = math.tan(fov_y * 0.5)

    xs = [p.x for p in world_pts]
    zs = [p.z for p in world_pts]
    cx = 0.5 * (min(xs) + max(xs))
    cz = 0.5 * (min(zs) + max(zs))

    req_D = 0.25
    for p in world_pts:
        d_x = abs(p.x - cx) / (SAFE_X_FRAC * tan_x) - p.y
        d_z = abs(p.z - cz) / (SAFE_Y_FRAC * tan_y) - p.y
        if d_x > req_D:
            req_D = d_x
        if d_z > req_D:
            req_D = d_z

    us = [(p.x - cx) / ((req_D + p.y) * tan_x) for p in world_pts]
    vs = [(p.z - cz) / ((req_D + p.y) * tan_y) for p in world_pts]
    cx += 0.5 * (min(us) + max(us)) * req_D * tan_x
    cz += 0.5 * (min(vs) + max(vs)) * req_D * tan_y

    # Shift weapon upward into the generous open showcase area above the bottom footer
    cz += (Y_SHIFT_PX / (H * 0.5)) * req_D * tan_y

    cam_obj.location = Vector((cx, -req_D, cz))
    cam_obj.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    return req_D


def main():
    os.makedirs(spec["out_dir"], exist_ok=True)
    for seq_idx, seq in enumerate(spec["sequences"]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        setup_render_engine(scene)
        build_studio_world(scene)

        orient_mat = compute_weapon_orient_matrix(seq["tilt_deg"], seq["yaw_deg"], seq["roll_deg"])

        # Pre-calculate shared_z_center from the first step's Z range (keeps handle/guard rock-solid across swaps)
        # First pass: build all steps temporarily to collect union world points for locked camera framing
        step_roots = []
        step_meshes_list = []

        # Estimate shared_z_center from union of step Z extents in pre-oriented space
        est_z_min = min(s["z_min_est"] for s in seq["steps"])
        est_z_max = max(s["z_max_est"] for s in seq["steps"])
        shared_z_center = 0.5 * (est_z_min + est_z_max)
        union_span = est_z_max - est_z_min

        all_world_pts = []
        for s_idx, s_data in enumerate(seq["steps"]):
            root, meshes = import_step_weapon(
                s_data["parts"],
                seq["category"],
                f"step_{s_idx:02d}",
                orient_mat,
                shared_z_center,
            )
            step_roots.append(root)
            step_meshes_list.append(meshes)
            for o in meshes:
                verts = o.data.vertices
                step_v = max(1, len(verts) // 1200)
                mw = o.matrix_world
                for vi in range(0, len(verts), step_v):
                    all_world_pts.append(mw @ verts[vi].co)
            # Hide all steps initially
            for o in meshes:
                o.hide_render = True
                o.hide_viewport = True

        # Locked 65mm telephoto studio camera covering the union of all modular states
        cam_data = bpy.data.cameras.new("StudioCam")
        cam_data.lens = 65.0
        cam_data.sensor_width = 36.0
        cam_data.clip_start = 0.01
        cam_data.clip_end = 100.0
        cam_obj = bpy.data.objects.new("StudioCam", cam_data)
        bpy.context.collection.objects.link(cam_obj)
        scene.camera = cam_obj

        cam_d = auto_fit_camera_union(cam_obj, all_world_pts)
        setup_studio_lights(scale=max(0.60, union_span * 0.78))

        print(
            f"[Blender] ({seq_idx + 1}/{len(spec['sequences'])}) {seq['name']} "
            f"(steps={len(seq['steps'])}, span={union_span:.2f}m, cam_d={cam_d:.2f}m)",
            flush=True,
        )

        # Render each step with the exact same locked camera & lighting!
        for s_idx, meshes in enumerate(step_meshes_list):
            for o in meshes:
                o.hide_render = False
                o.hide_viewport = False
            bpy.context.view_layer.update()

            out_png = os.path.join(spec["out_dir"], f"{seq['name']}_step{s_idx:02d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)

            for o in meshes:
                o.hide_render = True
                o.hide_viewport = True

    print("[Blender] ALL MODULARITY RENDERS COMPLETE", flush=True)


if __name__ == "__main__":
    main()
'''


# ---------------------------------------------------------------------------
# Manifest & Assembly Spec Builder
# ---------------------------------------------------------------------------
def load_pieces():
    pieces = {}
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        for p in mf["pieces"]:
            pieces[p["id"]] = (cat, p)
    return pieces


def build_sequence_specs(pieces):
    seq_specs = []
    for seq in MODULAR_SEQUENCES:
        steps_out = []
        for p_map in seq["steps"]:
            h_len = float(pieces[p_map["Handle"]][1]["length_cm"]) / 100.0
            g_len = float(pieces[p_map["Guard"]][1]["length_cm"]) / 100.0 if "Guard" in p_map else 0.0
            b_len = float(pieces[p_map["Blade"]][1]["length_cm"]) / 100.0
            p_len = float(pieces[p_map["Pommel"]][1]["length_cm"]) / 100.0 if "Pommel" in p_map else 0.0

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
            steps_out.append({
                "parts": parts,
                "z_min_est": -h_len / 2.0 - p_len,
                "z_max_est": h_len / 2.0 + g_len + b_len,
            })

        seq_specs.append({
            "name": seq["name"],
            "category": seq["category"],
            "tilt_deg": seq["tilt_deg"],
            "yaw_deg": seq["yaw_deg"],
            "roll_deg": seq["roll_deg"],
            "steps": steps_out,
        })
    return seq_specs


# ---------------------------------------------------------------------------
# Pillow Compositor: Clean Dark Armory Backdrop (NO Top Header!) + Footer + GIF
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
    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    bbox = font.getbbox("Ag")
    text_h = bbox[3] - bbox[1]

    cx, cy = xy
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


def create_clean_armory_backdrop(width, height):
    """
    Identical dark charcoal/slate studio backdrop, gold-bronze museum frame & bottom footer
    as the flagship showcase GIF — with ZERO top header, divider, or counter!
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = (xx - width * 0.5) / (width * 0.5)
    # Center radial studio glow slightly higher into the open weapon stage above the footer
    ny = (yy - height * 0.41) / (height * 0.5)

    r_center = np.sqrt((nx * 0.85) ** 2 + (ny * 1.12) ** 2)
    glow_main = np.exp(-(r_center ** 2) * 1.50)

    r_cool = np.sqrt(((nx + 0.35) * 0.9) ** 2 + ((ny + 0.32) * 1.1) ** 2)
    glow_cool = np.exp(-(r_cool ** 2) * 2.2)

    r_warm = np.sqrt(((nx - 0.40) * 0.95) ** 2 + ((ny - 0.38) * 1.1) ** 2)
    glow_warm = np.exp(-(r_warm ** 2) * 2.5)

    r_vig = np.sqrt((nx * 0.95) ** 2 + ((yy - height * 0.48) / (height * 0.5) * 1.05) ** 2)
    vig = np.clip(1.0 - 0.62 * np.clip(r_vig - 0.45, 0.0, 1.5) ** 1.6, 0.22, 1.0)

    base_r = 12.0 + 31.0 * glow_main + 10.0 * glow_cool + 14.0 * glow_warm
    base_g = 14.0 + 35.0 * glow_main + 14.0 * glow_cool + 9.0 * glow_warm
    base_b = 18.0 + 44.0 * glow_main + 22.0 * glow_cool + 5.0 * glow_warm

    rng = np.random.default_rng(42)
    small_n = rng.normal(0.0, 1.0, (height // 10, width // 10)).astype(np.float32)
    noise_img = Image.fromarray(np.clip(small_n * 35.0 + 128.0, 0, 255).astype(np.uint8), mode="L")
    noise_img = noise_img.resize((width, height), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(radius=6))
    smoke = (np.asarray(noise_img, dtype=np.float32) - 128.0) / 128.0

    r = np.clip((base_r + smoke * 8.5) * vig, 0, 255)
    g = np.clip((base_g + smoke * 9.0) * vig, 0, 255)
    b = np.clip((base_b + smoke * 10.5) * vig, 0, 255)

    # Subtle bottom theatrical vignette behind footer (light soft top edge vignette only)
    top_shade = np.clip(yy / 42.0, 0.0, 1.0)
    bot_shade = np.clip((height - yy) / 96.0, 0.0, 1.0)
    band_mult = (0.76 + 0.24 * top_shade) * (0.50 + 0.50 * bot_shade)

    rgb = np.stack([r * band_mult, g * band_mult, b * band_mult], axis=-1).astype(np.uint8)
    bg = Image.fromarray(rgb, mode="RGB").convert("RGBA")

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Identical museum-plate inner border & corner L-accents
    draw.rectangle([10, 10, width - 11, height - 11], outline=(198, 158, 86, 48), width=1)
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

    # Bottom antique-gold divider rule with center diamond ornament ONLY (NO top divider!)
    y_pos = 366
    half_span = 310
    cx = width // 2
    for x in range(cx - half_span, cx + half_span + 1):
        dist = abs(x - cx) / half_span
        alpha = int(170 * (1.0 - dist ** 1.7))
        if abs(x - cx) < 10:
            alpha = 0
        if alpha > 0:
            draw.point((x, y_pos), fill=(214, 174, 96, alpha))
    d = 4
    draw.polygon(
        [(cx, y_pos - d), (cx + d + 1, y_pos), (cx, y_pos + d), (cx - d - 1, y_pos)],
        fill=(222, 182, 102, 220),
    )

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

    return Image.alpha_composite(bg, overlay)


def composite_step(backdrop, weapon_rgba_path):
    """Composite transparent weapon onto backdrop with soft studio drop shadow."""
    from PIL import Image, ImageFilter

    width, height = backdrop.size
    canvas = backdrop.copy()
    w_img = Image.open(weapon_rgba_path).convert("RGBA")
    if w_img.size != (width, height):
        w_img = w_img.resize((width, height), Image.Resampling.LANCZOS)

    alpha_mask = w_img.split()[3]
    shadow_alpha = alpha_mask.filter(ImageFilter.GaussianBlur(radius=10)).point(lambda p: int(p * 0.48))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow.paste(Image.new("RGBA", (width, height), (3, 4, 7, 255)), (0, 12), shadow_alpha)

    canvas = Image.alpha_composite(canvas, shadow)
    canvas = Image.alpha_composite(canvas, w_img)
    return canvas.convert("RGB")


def save_variable_duration_gif(frames_rgb, durations_ms, out_path):
    """
    Encode a crisp, ultra-compact GIF with:
      - Balanced 255-color global palette (cold steel, dark iron, warm ash/dark oak, gold footer, dark slate)
      - Deterministic 4x4 Bayer ordered dither (zero banding, zero temporal shimmer)
      - disposal=1 + transparency=255 pixel-delta compression (static parts & backdrop cost ~0 bytes!)
      - Per-frame exact durations (smooth 70ms morphs + crisp 650ms/850ms holds)
    """
    import numpy as np
    from PIL import Image

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sw, sh = frames_rgb[0].size

    # Sample all key hold frames (every frame with duration >= 500ms) for optimal global palette
    key_frames = [f for f, d in zip(frames_rgb, durations_ms) if d >= 500]
    if not key_frames:
        key_frames = frames_rgb

    strips = []
    for fr in key_frames:
        strips.append(np.asarray(fr.resize((200, 112), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3))
        mid = fr.crop((30, 20, sw - 30, sh - 92))
        mid_arr = np.asarray(mid.resize((240, 110), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3)
        lum = mid_arr.mean(axis=1)
        sat = mid_arr.max(axis=1).astype(np.int16) - mid_arr.min(axis=1).astype(np.int16)
        interesting = mid_arr[(lum > 48) | (sat > 16)]
        if len(interesting) > 0:
            strips.append(interesting)
            strips.append(interesting)
        warm_rich = mid_arr[(sat > 35) & (mid_arr[:, 0] > mid_arr[:, 2] + 22)]
        if len(warm_rich) > 0:
            for _ in range(5):
                strips.append(warm_rich)
        bot_band = np.asarray(fr.crop((140, 362, sw - 140, sh - 12)).resize((180, 30), Image.Resampling.BILINEAR), dtype=np.uint8).reshape(-1, 3)
        strips.append(bot_band)

    all_px = np.concatenate(strips, axis=0)
    side = int(math.ceil(math.sqrt(len(all_px))))
    padded = np.zeros((side * side, 3), dtype=np.uint8)
    padded[: len(all_px)] = all_px
    train_img = Image.fromarray(padded.reshape((side, side, 3)), mode="RGB")

    master_pal = train_img.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal_data = list(master_pal.getpalette()[: 255 * 3])
    while len(pal_data) < 255 * 3:
        pal_data.append(0)
    pal_data.extend([0, 0, 0])  # Index 255 = delta transparency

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
            duration=durations_ms,
            loop=0,
            optimize=True,
            disposal=1,
            transparency=255,
        )
        return os.path.getsize(out_path) / (1024 * 1024)

    size_mb = encode_ordered(6.0)
    if size_mb > 7.5:
        print(f"[GIF] Ordered dither (6.0) size {size_mb:.2f} MB > 7.5 MB; tightening to 3.5...")
        size_mb = encode_ordered(3.5)
    return size_mb


def run_blender_render(seq_specs, out_dir, samples):
    os.makedirs(out_dir, exist_ok=True)
    spec = {
        "width": WIDTH,
        "height": HEIGHT,
        "samples": samples,
        "safe_x_frac": 0.89,
        "safe_y_frac": 0.66,
        "y_shift_px": -34.0,
        "out_dir": out_dir,
        "sequences": seq_specs,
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
    ap = argparse.ArgumentParser(description="Render True Armaments modular crafting showcase GIF")
    ap.add_argument("--composite-only", action="store_true", help="Skip Blender and rebuild composites + GIF from cached PNGs")
    ap.add_argument("--samples", type=int, default=32, help="Cycles samples per step (default: 32)")
    ap.add_argument("--out", default=OUT_GIF, help="Output GIF path")
    args = ap.parse_args()

    t0 = time.time()
    pieces = load_pieces()
    seq_specs = build_sequence_specs(pieces)

    raw_dir = os.path.join(FRAMES_CACHE_DIR, "raw")
    comp_dir = os.path.join(FRAMES_CACHE_DIR, "composited")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(comp_dir, exist_ok=True)

    total_steps = sum(len(s["steps"]) for s in seq_specs)
    if not args.composite_only:
        print(f"[Pipeline] Rendering {len(seq_specs)} weapon classes ({total_steps} modular states, {WIDTH}x{HEIGHT}, {args.samples} spp)...")
        run_blender_render(seq_specs, raw_dir, samples=args.samples)

    print("[Pipeline] Building clean dark armory studio backdrop (no top header)...")
    backdrop = create_clean_armory_backdrop(WIDTH, HEIGHT)

    # Composite every modular state and save inspection PNGs
    seq_images = []
    for seq in seq_specs:
        imgs = []
        for s_idx in range(len(seq["steps"])):
            raw_png = os.path.join(raw_dir, f"{seq['name']}_step{s_idx:02d}.png")
            comp = composite_step(backdrop, raw_png)
            out_comp = os.path.join(comp_dir, f"{seq['name']}_step{s_idx:02d}.png")
            comp.save(out_comp)
            imgs.append(comp)
        print(f"[Composited] {seq['name']}: {len(imgs)} steps -> {comp_dir}")
        seq_images.append(imgs)

    # Build timeline: crisp holds + quick 2-frame part-swap morphs + smooth 4-frame weapon-class dissolves
    from PIL import Image

    timeline_frames = []
    timeline_durations = []
    n_seqs = len(seq_images)

    for q_idx, imgs in enumerate(seq_images):
        next_first = seq_images[(q_idx + 1) % n_seqs][0]
        for s_idx, img in enumerate(imgs):
            is_last = (s_idx == len(imgs) - 1)
            timeline_frames.append(img)
            timeline_durations.append(HOLD_FINAL_MS if is_last else HOLD_STEP_MS)

            if not is_last:
                nxt = imgs[s_idx + 1]
                for cf in range(SWAP_FADE_FRAMES):
                    alpha = (cf + 1) / (SWAP_FADE_FRAMES + 1)
                    timeline_frames.append(Image.blend(img, nxt, alpha))
                    timeline_durations.append(SWAP_FADE_MS)
            else:
                # Smooth cross-dissolve to next weapon class (loops seamlessly back to Zweihander!)
                for cf in range(WEAPON_FADE_FRAMES):
                    alpha = (cf + 1) / (WEAPON_FADE_FRAMES + 1)
                    timeline_frames.append(Image.blend(img, next_first, alpha))
                    timeline_durations.append(WEAPON_FADE_MS)

    total_sec = sum(timeline_durations) / 1000.0
    print(f"[GIF] Encoding {len(timeline_frames)} frames ({total_sec:.1f}s loop) -> {args.out} ...")
    size_mb = save_variable_duration_gif(timeline_frames, timeline_durations, args.out)
    elapsed = time.time() - t0
    print(f"[DONE] {args.out} | {WIDTH}x{HEIGHT} | {len(timeline_frames)} frames ({total_sec:.1f}s) | {size_mb:.2f} MB | {elapsed:.1f}s")


if __name__ == "__main__":
    main()
