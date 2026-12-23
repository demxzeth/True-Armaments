"""
True Armaments - Generate Bannerlord XMLs, XSLT smithing patch, and EN/RU localization
from all src/sculta/<category>/manifest.json files.

Author: demxzeth
Usage:
  python tools/generate_mod_xml.py
"""

import glob
import json
import os
import xml.etree.ElementTree as ET
from xml.dom import minidom

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MANIFEST_GLOB = os.path.join(ROOT, "src", "sculta", "*", "manifest.json")
MODULE_DATA = os.path.join(ROOT, "Modules", "TrueArmaments", "ModuleData")


def pretty_xml(elem):
    rough = ET.tostring(elem, encoding="utf-8")
    parsed = minidom.parseString(rough)
    return parsed.toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def main():
    manifests = sorted(glob.glob(MANIFEST_GLOB))
    if not manifests:
        print("No manifests found under src/sculta/*/manifest.json")
        return

    pieces_root = ET.Element("CraftingPieces")
    items_root = ET.Element("Items")
    en_strings = []
    ru_strings = []
    template_pieces = {}  # template_id -> list of piece_ids

    total_pieces = 0
    total_items = 0
    merchant_items = 0
    # Curated flagship weapons that spawn in town shops (~20 total instead of flooding shops with 300+)
    CURATED_MERCHANT_IDS = {
        "ta_bardiche_item_01", "ta_bardiche_item_02",
        "ta_dane_axe_item_01", "ta_dane_axe_item_04",
        "ta_kilij_item_01", "ta_kilij_item_03",
        "ta_warhammer_item_01", "ta_warhammer_item_02",
        "ta_falchion_item_01", "ta_falchion_item_04",
        "ta_shamshir_item_01", "ta_shamshir_item_02",
        "ta_flanged_mace_item_01", "ta_flanged_mace_item_05",
        "ta_zweihander_item_01", "ta_zweihander_item_02",
        "ta_glaive_item_01",
        "ta_guisarme_item_01",
        "ta_halberd_item_01",
        "ta_billhook_item_01",
        "ta_poleaxe_item_01",
    }

    for mf_path in manifests:
        with open(mf_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        cat = data.get("category", os.path.basename(os.path.dirname(mf_path)))
        default_tpl = data.get("crafting_template", "OneHandedSword")

        for p in data.get("pieces", []):
            pid = p["id"]
            ptype = p["type"]
            attrib = {
                "id": pid,
                "name": f"{{={pid}}}{p['name_en']}",
                "tier": str(p.get("tier", 3)),
                "piece_type": ptype,
                "mesh": p.get("mesh", pid),
                "culture": p.get("culture", "Culture.empire"),
                "length": f"{float(p.get('length_cm', 10.0)):.1f}",
                "weight": f"{float(p.get('weight_kg', 0.5)):.2f}",
            }
            if p.get("full_scale") is not None:
                attrib["full_scale"] = "true" if p["full_scale"] else "false"
            if p.get("excluded_features"):
                attrib["excluded_item_usage_features"] = p["excluded_features"]
            if ptype == "Handle":
                attrib["CraftingCost"] = str(p.get("crafting_cost", 75))

            pe = ET.SubElement(pieces_root, "CraftingPiece", attrib)

            bd_attrib = {}
            if ptype == "Handle":
                bd_attrib["piece_offset"] = f"{float(p.get('piece_offset_cm', 0.0)):.1f}"
                bd_attrib["next_piece_offset"] = "0"
                bd_attrib["previous_piece_offset"] = "0"
            elif ptype == "Blade":
                bd_attrib["previous_piece_offset"] = f"{float(p.get('previous_piece_offset_cm', 0.0)):.1f}"
            elif ptype == "Guard":
                bd_attrib["previous_piece_offset"] = "0"
                bd_attrib["next_piece_offset"] = "0"
            elif ptype == "Pommel":
                bd_attrib["next_piece_offset"] = "0"
            ET.SubElement(pe, "BuildData", bd_attrib)

            if ptype == "Blade":
                raw_body = p.get("body_name", "bo_sword_one_handed")
                BODY_NAME_FIX = {
                    "bo_axe_two_handed": "bo_axe_longer_b",
                    "bo_sword_two_handed": "bo_sword_one_handed",
                }
                blade_attrib = {
                    "stack_amount": str(p.get("stack_amount", 1)),
                    "physics_material": p.get("physics_material", "metal_weapon"),
                    "body_name": BODY_NAME_FIX.get(raw_body, raw_body),
                }
                if p.get("holster_mesh"):
                    blade_attrib["holster_mesh"] = p["holster_mesh"]
                be = ET.SubElement(pe, "BladeData", blade_attrib)
                if p.get("swing"):
                    ET.SubElement(be, "Swing", {
                        "damage_type": p["swing"]["damage_type"],
                        "damage_factor": str(p["swing"]["damage_factor"]),
                    })
                if p.get("thrust"):
                    ET.SubElement(be, "Thrust", {
                        "damage_type": p["thrust"]["damage_type"],
                        "damage_factor": str(p["thrust"]["damage_factor"]),
                    })

            if p.get("flags"):
                fe = ET.SubElement(pe, "Flags")
                WEAPON_FLAGS = {
                    "BonusAgainstShield", "CanBreakThroughDefenses", "CanCrushThrough",
                    "CanDismount", "CanHook", "CanKnockDown", "CanPenetrateShield",
                    "MultiplePenetration", "WideGrip", "TwoHandIdleOnMount",
                }
                for fl in p["flags"]:
                    if fl in WEAPON_FLAGS:
                        ET.SubElement(fe, "Flag", {"name": fl})
                    else:
                        ET.SubElement(fe, "Flag", {"name": fl, "type": "ItemFlags"})

            if p.get("materials"):
                me = ET.SubElement(pe, "Materials")
                for mat in p["materials"]:
                    ET.SubElement(me, "Material", {"id": mat["id"], "count": str(mat["count"])})

            en_strings.append((pid, p["name_en"]))
            ru_strings.append((pid, p.get("name_ru", p["name_en"])))
            template_pieces.setdefault(p.get("crafting_template", default_tpl), []).append(pid)
            total_pieces += 1

        for it in data.get("items", []):
            iid = it["id"]
            tpl = it.get("crafting_template", default_tpl)
            # Always register pieces into every template they belong to (keeps all 130 smithing pieces available)
            for ptype, pid in it.get("pieces", {}).items():
                template_pieces.setdefault(tpl, []).append(pid)

            # Only emit curated flagship items (is_merchandise=true in manifest) into ta_items.xml
            if not it.get("is_merchandise", False):
                continue

            merchant_items += 1
            ie = ET.SubElement(items_root, "CraftedItem", {
                "id": iid,
                "name": f"{{={iid}}}{it['name_en']}",
                "crafting_template": tpl,
                "culture": it.get("culture", "Culture.empire"),
                "modifier_group": it.get("modifier_group", "sword"),
                "is_merchandise": "true",
            })
            pes = ET.SubElement(ie, "Pieces")
            for ptype, pid in it.get("pieces", {}).items():
                ET.SubElement(pes, "Piece", {
                    "id": pid,
                    "Type": ptype,
                    "scale_factor": str(it.get("scale_factor", 100)),
                })
            en_strings.append((iid, it["name_en"]))
            ru_strings.append((iid, it.get("name_ru", it["name_en"])))
            total_items += 1

    # Write ta_crafting_pieces.xml
    with open(os.path.join(MODULE_DATA, "ta_crafting_pieces.xml"), "w", encoding="utf-8") as f:
        f.write(pretty_xml(pieces_root))

    # Write ta_items.xml
    with open(os.path.join(MODULE_DATA, "ta_items.xml"), "w", encoding="utf-8") as f:
        f.write(pretty_xml(items_root))

    # Write crafting_templates.xslt (exact Bannerlord 1.5.7 / NavalDLC format)
    xslt_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns="">',
        '  <xsl:output omit-xml-declaration="no" indent="yes" />',
        '  <xsl:template match="@*|node()">',
        '    <xsl:copy>',
        '      <xsl:apply-templates select="@*|node()" />',
        '    </xsl:copy>',
        '  </xsl:template>',
    ]
    for tpl_id, pids in sorted(template_pieces.items()):
        seen = []
        for pid in pids:
            if pid not in seen:
                seen.append(pid)
        xslt_lines.append(f'  <xsl:template match="/CraftingTemplates[1]/CraftingTemplate[@id=\'{tpl_id}\']/UsablePieces[1]">')
        xslt_lines.append('    <xsl:copy>')
        xslt_lines.append('      <xsl:copy-of select="@*" />')
        xslt_lines.append('      <xsl:apply-templates select="node()" />')
        for pid in seen:
            xslt_lines.append(f'      <xsl:element name="UsablePiece"><xsl:attribute name="piece_id">{pid}</xsl:attribute></xsl:element>')
        xslt_lines.append('    </xsl:copy>')
        xslt_lines.append('  </xsl:template>')
    xslt_lines.append('</xsl:stylesheet>')
    with open(os.path.join(MODULE_DATA, "crafting_templates.xslt"), "w", encoding="utf-8") as f:
        f.write("\n".join(xslt_lines) + "\n")

    # Write weapon_descriptions.xslt (CRITICAL in Bannerlord 1.5.7+: without AvailablePiece
    # entries in WeaponDescriptions, CraftedItems generate 0 WeaponComponentData and stay invisible!)
    wd_lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns="">',
        '  <xsl:output omit-xml-declaration="no" indent="yes" />',
        '  <xsl:template match="@*|node()">',
        '    <xsl:copy>',
        '      <xsl:apply-templates select="@*|node()" />',
        '    </xsl:copy>',
        '  </xsl:template>',
    ]
    for wd_id, pids in sorted(template_pieces.items()):
        seen = []
        for pid in pids:
            if pid not in seen:
                seen.append(pid)
        wd_lines.append(f'  <xsl:template match="/WeaponDescriptions[1]/WeaponDescription[@id=\'{wd_id}\']/AvailablePieces[1]">')
        wd_lines.append('    <xsl:copy>')
        wd_lines.append('      <xsl:copy-of select="@*" />')
        wd_lines.append('      <xsl:apply-templates select="node()" />')
        for pid in seen:
            wd_lines.append(f'      <xsl:element name="AvailablePiece"><xsl:attribute name="id">{pid}</xsl:attribute></xsl:element>')
        wd_lines.append('    </xsl:copy>')
        wd_lines.append('  </xsl:template>')
    wd_lines.append('</xsl:stylesheet>')
    with open(os.path.join(MODULE_DATA, "weapon_descriptions.xslt"), "w", encoding="utf-8") as f:
        f.write("\n".join(wd_lines) + "\n")

    # Write EN/RU localization
    def write_loc(path, lang, pairs):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        root = ET.Element("base", {
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xmlns:xsd": "http://www.w3.org/2001/XMLSchema",
            "type": "string",
        })
        tags = ET.SubElement(root, "tags")
        ET.SubElement(tags, "tag", {"language": lang})
        strs = ET.SubElement(root, "strings")
        seen = set()
        for sid, text in pairs:
            if sid in seen:
                continue
            seen.add(sid)
            ET.SubElement(strs, "string", {"id": sid, "text": text})
        with open(path, "w", encoding="utf-8") as f:
            f.write(pretty_xml(root))

    write_loc(os.path.join(MODULE_DATA, "Languages", "std_module_strings_xml.xml"), "English", en_strings)
    write_loc(os.path.join(MODULE_DATA, "Languages", "RU", "std_module_strings_xml-rus.xml"), "Русский", ru_strings)

    print(f"[OK] Generated XMLs from {len(manifests)} manifests: {total_pieces} pieces, {total_items} items ({merchant_items} in shops)")


if __name__ == "__main__":
    main()
