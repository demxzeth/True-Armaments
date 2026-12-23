<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="xml" indent="yes" encoding="utf-8" />
  <xsl:template match="@*|node()">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
    </xsl:copy>
  </xsl:template>
  <xsl:template match="CraftingTemplate[@id='Mace']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_flanged_mace_blade_01" />
      <UsablePiece piece_id="ta_flanged_mace_blade_02" />
      <UsablePiece piece_id="ta_flanged_mace_blade_03" />
      <UsablePiece piece_id="ta_flanged_mace_blade_04" />
      <UsablePiece piece_id="ta_flanged_mace_blade_05" />
      <UsablePiece piece_id="ta_flanged_mace_handle_01" />
      <UsablePiece piece_id="ta_flanged_mace_handle_02" />
      <UsablePiece piece_id="ta_flanged_mace_handle_03" />
      <UsablePiece piece_id="ta_flanged_mace_pommel_01" />
      <UsablePiece piece_id="ta_flanged_mace_pommel_02" />
      <UsablePiece piece_id="ta_warhammer_blade_01" />
      <UsablePiece piece_id="ta_warhammer_blade_02" />
      <UsablePiece piece_id="ta_warhammer_blade_03" />
      <UsablePiece piece_id="ta_warhammer_blade_04" />
      <UsablePiece piece_id="ta_warhammer_handle_01" />
      <UsablePiece piece_id="ta_warhammer_handle_02" />
      <UsablePiece piece_id="ta_warhammer_handle_03" />
      <UsablePiece piece_id="ta_warhammer_pommel_01" />
      <UsablePiece piece_id="ta_warhammer_pommel_02" />
    </xsl:copy>
  </xsl:template>
  <xsl:template match="CraftingTemplate[@id='OneHandedSword']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_falchion_blade_01" />
      <UsablePiece piece_id="ta_falchion_blade_02" />
      <UsablePiece piece_id="ta_falchion_blade_03" />
      <UsablePiece piece_id="ta_falchion_blade_04" />
      <UsablePiece piece_id="ta_falchion_guard_01" />
      <UsablePiece piece_id="ta_falchion_guard_02" />
      <UsablePiece piece_id="ta_falchion_guard_03" />
      <UsablePiece piece_id="ta_falchion_handle_01" />
      <UsablePiece piece_id="ta_falchion_handle_02" />
      <UsablePiece piece_id="ta_falchion_handle_03" />
      <UsablePiece piece_id="ta_falchion_pommel_01" />
      <UsablePiece piece_id="ta_falchion_pommel_02" />
      <UsablePiece piece_id="ta_kilij_blade_01" />
      <UsablePiece piece_id="ta_kilij_blade_02" />
      <UsablePiece piece_id="ta_kilij_blade_03" />
      <UsablePiece piece_id="ta_kilij_blade_04" />
      <UsablePiece piece_id="ta_kilij_guard_01" />
      <UsablePiece piece_id="ta_kilij_guard_02" />
      <UsablePiece piece_id="ta_kilij_guard_03" />
      <UsablePiece piece_id="ta_kilij_handle_01" />
      <UsablePiece piece_id="ta_kilij_handle_02" />
      <UsablePiece piece_id="ta_kilij_handle_03" />
      <UsablePiece piece_id="ta_kilij_pommel_01" />
      <UsablePiece piece_id="ta_kilij_pommel_02" />
      <UsablePiece piece_id="ta_shamshir_blade_01" />
      <UsablePiece piece_id="ta_shamshir_blade_02" />
      <UsablePiece piece_id="ta_shamshir_blade_03" />
      <UsablePiece piece_id="ta_shamshir_blade_04" />
      <UsablePiece piece_id="ta_shamshir_guard_01" />
      <UsablePiece piece_id="ta_shamshir_guard_02" />
      <UsablePiece piece_id="ta_shamshir_guard_03" />
      <UsablePiece piece_id="ta_shamshir_handle_01" />
      <UsablePiece piece_id="ta_shamshir_handle_02" />
      <UsablePiece piece_id="ta_shamshir_handle_03" />
      <UsablePiece piece_id="ta_shamshir_pommel_01" />
      <UsablePiece piece_id="ta_shamshir_pommel_02" />
    </xsl:copy>
  </xsl:template>
  <xsl:template match="CraftingTemplate[@id='TwoHandedAxe']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_bardiche_blade_01" />
      <UsablePiece piece_id="ta_bardiche_blade_02" />
      <UsablePiece piece_id="ta_bardiche_blade_03" />
      <UsablePiece piece_id="ta_bardiche_blade_04" />
      <UsablePiece piece_id="ta_bardiche_handle_01" />
      <UsablePiece piece_id="ta_bardiche_handle_02" />
      <UsablePiece piece_id="ta_bardiche_handle_03" />
      <UsablePiece piece_id="ta_bardiche_pommel_01" />
      <UsablePiece piece_id="ta_bardiche_pommel_02" />
      <UsablePiece piece_id="ta_dane_axe_blade_01" />
      <UsablePiece piece_id="ta_dane_axe_blade_02" />
      <UsablePiece piece_id="ta_dane_axe_blade_03" />
      <UsablePiece piece_id="ta_dane_axe_blade_04" />
      <UsablePiece piece_id="ta_dane_axe_handle_01" />
      <UsablePiece piece_id="ta_dane_axe_handle_02" />
      <UsablePiece piece_id="ta_dane_axe_handle_03" />
      <UsablePiece piece_id="ta_dane_axe_pommel_01" />
      <UsablePiece piece_id="ta_dane_axe_pommel_02" />
    </xsl:copy>
  </xsl:template>
  <xsl:template match="CraftingTemplate[@id='TwoHandedPolearm']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_billhook_blade_01" />
      <UsablePiece piece_id="ta_billhook_blade_02" />
      <UsablePiece piece_id="ta_billhook_blade_03" />
      <UsablePiece piece_id="ta_billhook_blade_04" />
      <UsablePiece piece_id="ta_billhook_handle_01" />
      <UsablePiece piece_id="ta_billhook_handle_02" />
      <UsablePiece piece_id="ta_billhook_handle_03" />
      <UsablePiece piece_id="ta_billhook_pommel_01" />
      <UsablePiece piece_id="ta_billhook_pommel_02" />
      <UsablePiece piece_id="ta_glaive_blade_01" />
      <UsablePiece piece_id="ta_glaive_blade_02" />
      <UsablePiece piece_id="ta_glaive_blade_03" />
      <UsablePiece piece_id="ta_glaive_blade_04" />
      <UsablePiece piece_id="ta_glaive_handle_01" />
      <UsablePiece piece_id="ta_glaive_handle_02" />
      <UsablePiece piece_id="ta_glaive_handle_03" />
      <UsablePiece piece_id="ta_glaive_pommel_01" />
      <UsablePiece piece_id="ta_glaive_pommel_02" />
      <UsablePiece piece_id="ta_guisarme_blade_01" />
      <UsablePiece piece_id="ta_guisarme_blade_02" />
      <UsablePiece piece_id="ta_guisarme_blade_03" />
      <UsablePiece piece_id="ta_guisarme_blade_04" />
      <UsablePiece piece_id="ta_guisarme_handle_01" />
      <UsablePiece piece_id="ta_guisarme_handle_02" />
      <UsablePiece piece_id="ta_guisarme_handle_03" />
      <UsablePiece piece_id="ta_guisarme_pommel_01" />
      <UsablePiece piece_id="ta_guisarme_pommel_02" />
      <UsablePiece piece_id="ta_halberd_blade_01" />
      <UsablePiece piece_id="ta_halberd_blade_02" />
      <UsablePiece piece_id="ta_halberd_blade_03" />
      <UsablePiece piece_id="ta_halberd_blade_04" />
      <UsablePiece piece_id="ta_halberd_handle_01" />
      <UsablePiece piece_id="ta_halberd_handle_02" />
      <UsablePiece piece_id="ta_halberd_handle_03" />
      <UsablePiece piece_id="ta_halberd_pommel_01" />
      <UsablePiece piece_id="ta_halberd_pommel_02" />
      <UsablePiece piece_id="ta_poleaxe_blade_01" />
      <UsablePiece piece_id="ta_poleaxe_blade_02" />
      <UsablePiece piece_id="ta_poleaxe_blade_03" />
      <UsablePiece piece_id="ta_poleaxe_blade_04" />
      <UsablePiece piece_id="ta_poleaxe_handle_01" />
      <UsablePiece piece_id="ta_poleaxe_handle_02" />
      <UsablePiece piece_id="ta_poleaxe_handle_03" />
      <UsablePiece piece_id="ta_poleaxe_pommel_01" />
      <UsablePiece piece_id="ta_poleaxe_pommel_02" />
    </xsl:copy>
  </xsl:template>
  <xsl:template match="CraftingTemplate[@id='TwoHandedSword']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_zweihander_blade_01" />
      <UsablePiece piece_id="ta_zweihander_blade_02" />
      <UsablePiece piece_id="ta_zweihander_blade_03" />
      <UsablePiece piece_id="ta_zweihander_blade_04" />
      <UsablePiece piece_id="ta_zweihander_guard_01" />
      <UsablePiece piece_id="ta_zweihander_guard_02" />
      <UsablePiece piece_id="ta_zweihander_guard_03" />
      <UsablePiece piece_id="ta_zweihander_handle_01" />
      <UsablePiece piece_id="ta_zweihander_handle_02" />
      <UsablePiece piece_id="ta_zweihander_handle_03" />
      <UsablePiece piece_id="ta_zweihander_pommel_01" />
      <UsablePiece piece_id="ta_zweihander_pommel_02" />
    </xsl:copy>
  </xsl:template>
</xsl:stylesheet>
