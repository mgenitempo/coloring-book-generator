# Style Template: VELVET-REVERSE (reverse coloring / paper-cut linocut)
#
# Proven recipe (reverse-engineered in Leonardo + DALL-E):
#   "reverse coloring page, black filled silhouette, white carved linework,
#    paper-cut / linocut." Bold filled BLACK shapes carved apart by THICK WHITE
#    lines; high contrast; design fills the frame (no floating subject).
#
# In the variant pipeline: BLACK = colorable mask, WHITE carved lines = separators.
# bookgen.py parses the marker blocks. LLM writes scenes only; the script appends
# STYLE_TAIL to every [AR ..] line so each prompt is self-contained.

<!-- DEFAULT_AR -->
1:1
<!-- /DEFAULT_AR -->

<!-- STYLE_TAIL -->
A reverse coloring page in a bold paper-cut / linocut woodcut print style: black filled silhouettes and shapes with thick white carved linework, high contrast between black and white. All shapes, subjects and objects are filled solid black EXCEPT the sky; the detail outlines are thick white carved lines. Lower level of detail, smooth rounded vector lines, intricate but readable; no gray, no color, no shading. The composition FILLS the frame edge to edge with large, close subjects; keep negative space minimal — only small slivers of white sky, no large empty sky or blank background. Square framed printable coloring book interior page.
<!-- /STYLE_TAIL -->

<!-- NEGATIVE -->
gray shading, soft pencil sketch, realistic rendering, thin messy lines, color, gradients, watercolor, overly tiny details, cluttered unreadable shapes, open white background, floating subject, photorealism
<!-- /NEGATIVE -->

<!-- INSTRUCTION -->
Generate a story-driven reverse-coloring book package for adults based on the theme: {THEME}. Output text only, no images.

Output in this exact order using these markdown headers:
## Title
## Subtitle
## Description   (3-5 sentences, commercial KDP/Etsy tone, cozy/dramatic relaxation)
## SEO Keywords  (seven, comma-separated, one line)
## Cover
## Interior Pages

Under ## Cover, write ONE cover scene line. Under ## Interior Pages, write {COUNT} scene lines.

RULES for every Cover and Interior scene line:
- Begin the line with its aspect tag: {DEFAULT_AR_TAG} (use [AR 2:1] only for a true wide spread).
- Write a RICH 3-5 sentence scene: name specific props and WHERE they sit (a foreground object with items on/around it, a midground action, a background of bold distinct shapes). Model the richness on this reference:
  "A delightful scene of the cat sitting at a large flat wooden desk inside the lighthouse office. The cat holds a feather quill pen, writing in a large open logbook. On the desk sit a simple brass barometer, a globe, and a small inkwell. In the background, a cozy bookshelf holds neatly arranged thick books with bold, distinct spines."
- Compose FULL-FRAME: bring the main subject large and close, and fill the upper area with elements (banners, bunting, hanging lights, treetops, flags, more rides or structures) so only small slivers of sky remain. No large empty sky or blank background region. Use bold, large, readable shapes, no floating subject.
- Do NOT include any style/medium wording (no mention of black/white, carved lines, paper-cut, no-shading, etc.) - the script appends that automatically. Describe ONLY the scene content.
- Keep a consistent cast and world across pages.
<!-- /INSTRUCTION -->
