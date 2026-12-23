"""
True Armaments - Assemble any of the 310 CraftedItems into a full textured OBJ + MTL preview
(with baked _d and _n maps copied right next to the .obj).

Author: demxzeth
Usage:
  py tools/preview_weapon.py ta_kilij_item_01
  py tools/preview_weapon.py --list zweihander
  py tools/preview_weapon.py --blade ta_zweihander_blade_02
"""

import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLENDER = r"Z:\Blender\blender.exe"
SCULTA_DIR = os.path.join(ROOT, "src", "sculta")
ASSET_SOURCES = os.path.join(ROOT, "Modules", "TrueArmaments", "AssetSources")
PREVIEW_DIR = os.path.join(ROOT, "previews", "full_weapons")

BLENDER_SCRIPT = r"""
import json, os, sys, bpy

argv = sys.argv[sys.argv.index("--") + 1:]
spec_path = argv[0]
with open(spec_path, "r", encoding="utf-8") as f:
    spec = json.load(f)

bpy.ops.wm.read_factory_settings(use_empty=True)

objs = []
for part in spec["parts"]:
    fbx_path = part["fbx"]
    mesh_name = part["mesh"]
    tex_dir = part["tex_dir"]
    z_off = float(part["z_offset"])

    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=fbx_path)
    added = [o for o in bpy.context.scene.objects if o not in before]

    keep = None
    for o in added:
        if o.type == "MESH" and o.name == mesh_name:
            keep = o
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    if keep is None:
        raise RuntimeError(f"LOD0 mesh '{mesh_name}' not found in {fbx_path}")

    keep.location.z += z_off

    mat = bpy.data.materials.new(name=f"{mesh_name}_preview_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    d_path = os.path.join(tex_dir, f"{mesh_name}_d.png")
    if os.path.exists(d_path):
        td = nt.nodes.new("ShaderNodeTexImage")
        td.image = bpy.data.images.load(d_path)
        nt.links.new(td.outputs["Color"], bsdf.inputs["Base Color"])

    n_path = os.path.join(tex_dir, f"{mesh_name}_n.png")
    if os.path.exists(n_path):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(n_path)
        tn.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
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
    objs.append(keep)

bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]

out_obj = spec["out_obj"]
os.makedirs(os.path.dirname(out_obj), exist_ok=True)
bpy.ops.wm.obj_export(
    filepath=out_obj,
    export_selected_objects=True,
    export_uv=True,
    export_normals=True,
    export_materials=True,
    path_mode="COPY",
    forward_axis="NEGATIVE_Z",
    up_axis="Y",
)
print(f"[OK] Exported {out_obj}")
"""


def load_all():
    items = {}
    pieces = {}
    cats = {}
    for mf_path in sorted(glob.glob(os.path.join(SCULTA_DIR, "*", "manifest.json"))):
        cat = os.path.basename(os.path.dirname(mf_path))
        with open(mf_path, "r", encoding="utf-8") as f:
            mf = json.load(f)
        cats[cat] = mf
        for p in mf["pieces"]:
            pieces[p["id"]] = (cat, p)
        for it in mf["items"]:
            items[it["id"]] = (cat, it)
    return cats, pieces, items


def build_preview(item_id, cats, pieces, items):
    if item_id not in items:
        raise SystemExit(f"Unknown item_id: {item_id}")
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
        asset_dir = os.path.join(ASSET_SOURCES, pcat)
        parts.append({
            "type": ptype,
            "mesh": mesh,
            "fbx": os.path.join(asset_dir, f"{mesh}.fbx"),
            "tex_dir": os.path.join(asset_dir, "textures"),
            "z_offset": offsets[ptype],
        })

    out_dir = os.path.join(PREVIEW_DIR, item_id)
    os.makedirs(out_dir, exist_ok=True)
    out_obj = os.path.join(out_dir, f"{item_id}.obj")
    spec_path = os.path.join(out_dir, "_spec.json")
    with open(spec_path, "w", encoding="utf-8") as f:
        json.dump({"parts": parts, "out_obj": out_obj}, f, indent=2)

    proc = subprocess.run(
        [BLENDER, "--background", "--python-expr", BLENDER_SCRIPT, "--", spec_path],
        capture_output=True,
        text=True,
    )
    os.remove(spec_path)
    if proc.returncode != 0 or not os.path.exists(out_obj):
        print(proc.stdout[-800:])
        print(proc.stderr[-800:])
        raise SystemExit(1)
    print(f"[OK] {item_id} ({it['name_ru']}) -> {out_obj}")
    return out_obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("item_id", nargs="?", help="CraftedItem id (e.g. ta_kilij_item_01)")
    ap.add_argument("--list", dest="list_cat", help="List items in category")
    ap.add_argument("--blade", help="Pick first item using this blade id")
    args = ap.parse_args()

    cats, pieces, items = load_all()

    if args.list_cat:
        mf = cats.get(args.list_cat)
        if not mf:
            raise SystemExit(f"Unknown category: {args.list_cat}")
        for it in mf["items"]:
            print(f"{it['id']}: {it['name_ru']} | {it['pieces']}")
        return

    target = args.item_id
    if args.blade:
        for iid, (_, it) in items.items():
            if it["pieces"].get("Blade") == args.blade:
                target = iid
                break
        if not target:
            raise SystemExit(f"No item uses blade: {args.blade}")

    if not target:
        ap.print_help()
        return

    build_preview(target, cats, pieces, items)


if __name__ == "__main__":
    main()
