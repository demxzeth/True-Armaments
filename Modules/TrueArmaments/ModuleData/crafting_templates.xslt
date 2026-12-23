<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="xml" indent="yes" encoding="utf-8" />

  <!-- Identity transform: keep all native crafting templates intact -->
  <xsl:template match="@*|node()">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
    </xsl:copy>
  </xsl:template>

  <!-- 1H Mace / Warhammer smithing parts -->
  <xsl:template match="CraftingTemplate[@id='Mace']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_warhammer_1h_head" />
      <UsablePiece piece_id="ta_warhammer_1h_handle" />
      <UsablePiece piece_id="ta_warhammer_1h_pommel" />
    </xsl:copy>
  </xsl:template>

  <!-- 2H Mace / Lucerne Warhammer smithing parts -->
  <xsl:template match="CraftingTemplate[@id='TwoHandedMace']/UsablePieces">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
      <UsablePiece piece_id="ta_warhammer_2h_head" />
      <UsablePiece piece_id="ta_warhammer_2h_handle" />
      <UsablePiece piece_id="ta_warhammer_2h_pommel" />
    </xsl:copy>
  </xsl:template>
</xsl:stylesheet>
