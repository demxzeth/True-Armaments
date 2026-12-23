# True Armaments

Vanilla-friendly weapon pack for **Mount & Blade II: Bannerlord** (`v1.5.7+`).

- **Author:** demxzeth
- **Version:** `v1.0.0`
- **Module ID:** `TrueArmaments`

## Structure

- `Modules/TrueArmaments/` — game module ready to drop into `Mount & Blade II Bannerlord/Modules/`
  - `SubModule.xml` — module manifest & XML registrations
  - `AssetPackages/` — compiled Bannerlord Modding Kit asset packages
  - `AssetSources/` — FBX meshes and PBR textures (`_d`, `_n`, `_s`) for Modding Kit import
  - `ModuleData/` — `ta_crafting_pieces.xml`, `ta_items.xml`, `crafting_templates.xslt`, localization
- `src/sculta/` — parametric 3D weapon scripts (Sculta)
- `tools/` — conversion, validation, and deployment scripts
