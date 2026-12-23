<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="xml" indent="yes" encoding="utf-8" />

  <!-- Identity transform: keep all native crafting templates intact -->
  <xsl:template match="@*|node()">
    <xsl:copy>
      <xsl:apply-templates select="@*|node()" />
    </xsl:copy>
  </xsl:template>

  <!--
    Append True Armaments pieces into smithing templates without overwriting Native XML.
    Example for OneHandedSword:
    <xsl:template match="CraftingTemplate[@id='OneHandedSword']/UsablePieces">
      <xsl:copy>
        <xsl:apply-templates select="@*|node()" />
        <UsablePiece piece_id="ta_sword_blade_01" />
      </xsl:copy>
    </xsl:template>
  -->
</xsl:stylesheet>
