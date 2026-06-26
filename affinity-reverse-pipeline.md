# Affinity Script Spec — Reverse / Paper-cut Coloring Pipeline
# Hand this to the Affinity Claude scripting connector. Build in two scripts.
# Docs to read first: document.js (imageTrace), nodes.js + shapeinterface.js
# (PolyCurveNode), fills.js, colours.js, layereffects.js / layereffectsinterface.js,
# rasterselection.js / selections.js, exportconfig.js, adjustment_ranges, filter_ranges.

GOAL: BATCH-process a folder of line drawings into editable VECTOR Affinity documents
(trace -> classify -> reverse/paper-cut variants), saving an editable .af per image
PLUS exported PNGs, so the user can open any page and hand-edit before assembly.
The conversion itself is already proven (reversify.py / Leonardo masters) — Affinity's
job is batch + editability, not capability.

BATCH + EDITABILITY REQUIREMENTS:
- Loop over an input folder; per file: load -> process -> SAVE editable .af -> export PNGs.
- Keep results as editable layers / vector PolyCurveNodes (no destructive flatten) so
  the user can tweak shapes/fills by hand.
- Save at each stage (line-art / monochrome / variants) per the folder+suffix convention.

CONFIRMED COMMANDS (from SDK dump): createImageTrace(selection, edgeThreshold,
curveFittingTolerance); per-region fills createSetBrushFill(sel, colourOrDescriptor)
(auto-wraps a Colour); strokes createSetLineStyle / createSetStrokeAlignment; raster
createReplaceBitmap; CompoundCommandBuilder to batch region fills undoably; node
enumeration createTypedNode + node.children; classification via bbox
(getContentExtentsBox / spreadBaseBox) or polyCurve area. Effects fallback:
createSetOutlineLayerEffect, createSetColourOverlayLayerEffectColour.

## Script 1 — Vectorize + classify into fillable regions
1. (Optional) color-reduce the raster first (K-means / posterize) so flat regions
   trace cleanly. If no native K-means, posterize via adjustment, or pre-quantize.
2. doc.imageTrace(edgeThreshold, curveFittingTolerance):
   - clean silhouettes / bold pages: edgeThreshold ~0.55, curveFittingTolerance ~0.5
   - more detail: edgeThreshold ~0.2, lower tolerance
3. Classify each resulting PolyCurveNode by area fraction of the page:
   - >50% white  -> BACKGROUND  (delete or keep pure white = the "sky"/off-limit)
   - <1%  white  -> ARTIFACT    (remove)
   - large black -> CONTOUR     (keep black = the carved structure)
   - medium white-> FILLABLE     (these are the colorable regions)
   Tag/group FILLABLE separately so they can be filled independently later.
4. For photo sources where imageTrace is messy, fall back to adaptive threshold:
   build local brightness map (downsample 16x, max-filter r~5, box-blur 2x r~8),
   alpha = pow((local - V)/(local - DARK_FLOOR), GAMMA)*255; GAMMA<1 keeps shading,
   GAMMA>1 = crisp lines. Then treat black=lines.

## Script 2 — Variant fills + export (run on the classified doc)
The FILLABLE regions are the colorable mask; CONTOUR/lines stay; BACKGROUND stays white.
PREFER non-destructive LAYER EFFECTS on the FILLABLE group (toggle per export) over
destructive fills. Effects live in layereffects.js; attach via layereffectsinterface.js.
- finished -> ColourOverlayLayerEffect, colour = black
- gray     -> ColourOverlayLayerEffect, colour = #808080 (or #eeeeee color-over guide)
- reverse  -> GradientOverlayLayerEffect with a meshgrad.py gradient (or place the PNG
              clipped to the fillable regions)
- dotted   -> pattern fill on FILLABLE + OutlineLayerEffect on the line/contour layer:
              radius 2, alignment = StrokeAlignment.Outside, colour = black
Because regions are vector PolyCurveNodes, you fill/effect them DIRECTLY — no
select-by-color needed (that is raster-fallback only). Export each with exportconfig
(PNG, print DPI). save_script_to_library when working.

## Script 3 — Upscale / print resolution (CRITICAL before PDF assembly)
Print target ~300 DPI (letter 8.5x11 -> 2550x3300; square -> 3300x3300).
- VECTOR masters (imageTrace): resolution-independent — just export at print size, no
  upscaling. Generate gradients at print size too: meshgrad.py --size 3300.
- RASTER masters (reversify.py / AI raster): MUST upscale before assembly — AI upscaler
  (Real-ESRGAN local/free, Topaz, or an OpenART upscale) to >=300 DPI, then assemble.
Never assemble a 1-2K raster master straight into a print PDF.

## Notes
- Test Script 1 on a HARD case (the mushroom: D:\Tools\woodcut-tests\3.png) and an
  EASY case (a coloring page) to tune edgeThreshold / tolerance.
- meshgrad.py (in this folder) generates the gradient PNGs for the reverse variant.
- Assembly (later, separate script): artboardGrid.js / flexibleLayout.js + exportconfig
  PDF -> drop finished pages onto letter (3:4) or square (1:1) artboards -> print PDF.
