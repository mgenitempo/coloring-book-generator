/*
 * Affinity Script 1 — Vectorize + classify (the make-or-break step)
 *
 * Run from the paired Affinity chat / Scripting panel on an open document whose
 * line-art (or color) image is the selected raster node.
 *
 * It: imageTrace -> enumerate produced nodes -> bbox area % + fill luminance ->
 * classify each as background / contour / fillable / artifact -> log the breakdown.
 * Then render_spread to eyeball. No mutation beyond the trace yet.
 *
 * VERIFY against the preamble (signatures I inferred from the doc dump): the import
 * paths, the active-document accessor, the command-execute call, and the Colour
 * channel names/range. The classification logic is the part that matters.
 */

import { Application } from 'affinity:application';   // VERIFY path/accessor
import { DocumentCommand } from 'affinity:commands';
import { createTypedNode } from 'affinity:nodes';

// Trace params — tune these first. ~0.55 / 0.5 = clean bold; lower = more detail.
const EDGE_THRESHOLD = 0.55;
const CURVE_TOLERANCE = 0.5;

// Classification thresholds (fractions of spread area).
const ARTIFACT_MAX = 0.01;   // < 1%  -> noise
const BACKGROUND_MIN = 0.50; // > 50% white -> outer background/sky
const DARK_LUM = 0.30;       // fill luminance below this -> contour (the lines)

const app = Application.instance;          // VERIFY
const doc = app.activeDocument;            // VERIFY
const spread = doc.spreads[0];             // VERIFY
const selection = doc.selection;           // the selected raster node to trace

// --- 1) Vectorize (committed command) ---
const trace = DocumentCommand.createImageTrace(selection, EDGE_THRESHOLD, CURVE_TOLERANCE);
doc.execute(trace);                        // VERIFY execute pattern
const produced = trace.newNodes;           // nodes created by the trace

// --- 2) Spread area for area-percent math ---
const sBox = spread.spreadBaseBox || spread.getExactSpreadBaseBox(); // VERIFY
const spreadArea = sBox.width * sBox.height;

// Colour luminance, assuming 0..1 channels named red/green/blue. VERIFY range/names.
function lumOf(node) {
  const fill = node.brushFillDescriptor;   // VERIFY getter
  const c = fill && fill.colour ? fill.colour : null;
  if (!c) return 1.0;                       // no fill -> treat as white
  return 0.299 * c.red + 0.587 * c.green + 0.114 * c.blue;
}

function bboxAreaFrac(node) {
  const b = node.getContentExtentsBox ? node.getContentExtentsBox() : node.spreadBaseBox; // VERIFY
  return (b.width * b.height) / spreadArea;
}

// --- 3) Classify + log ---
const report = [];
let i = 0;
for (const handle of produced) {
  const node = createTypedNode(handle);
  const area = bboxAreaFrac(node);
  const lum = lumOf(node);
  let cls;
  if (area < ARTIFACT_MAX) cls = 'artifact';
  else if (lum < DARK_LUM) cls = 'contour';            // dark shapes = carved lines
  else if (area > BACKGROUND_MIN) cls = 'background';   // big white = outer/sky
  else cls = 'fillable';                                // medium white = colorable region
  report.push({ i: i++, areaPct: +(area * 100).toFixed(2), lum: +lum.toFixed(2), cls });
}

const counts = report.reduce((m, r) => ((m[r.cls] = (m[r.cls] || 0) + 1), m), {});
console.log('CLASS COUNTS:', JSON.stringify(counts));
console.log(JSON.stringify(report, null, 2));
