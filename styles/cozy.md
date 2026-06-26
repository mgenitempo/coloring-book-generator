# Style Template: COZY (cute cozy medium-detail adult line-art)
#
# bookgen.py parses the three marker blocks below. Edit freely between markers.
# The LLM writes scenes only; the script appends STYLE_TAIL to every [AR ..] line.

<!-- DEFAULT_AR -->
3:4
<!-- /DEFAULT_AR -->

<!-- STYLE_TAIL -->
Finished black-and-white coloring page in a cute cozy medium-detail adult aesthetic: clean bold outlines, large clear positive and negative spaces, easy to color. Vegetation and patterns use large simple stylized shapes with wide line spacing — no micro-veins, no fine-line textures, no dense clusters. Fully developed cozy scene with foreground, midground, and background, readable and uncluttered. No tiny details, no gradients, no shading, no realistic rendering, no text.
<!-- /STYLE_TAIL -->

<!-- INSTRUCTION -->
Generate a cozy, story-driven coloring book package for adults based on the theme: {THEME}. Output text only, no images.

Output in this exact order using these markdown headers:
## Title
## Subtitle
## Description   (3-5 sentences, commercial KDP/Etsy tone emphasizing cozy adult relaxation)
## SEO Keywords  (seven, comma-separated, one line)
## Cover
## Interior Pages

Under ## Cover, write ONE cover scene line. Under ## Interior Pages, write {COUNT} scene lines.

RULES for every Cover and Interior scene line:
- Begin the line with its aspect tag: {DEFAULT_AR_TAG} (use [AR 1:1] for a square spot scene, [AR 2:1] only for a true wide spread).
- Write a RICH 3-5 sentence scene: name specific props and WHERE they sit (a foreground object with items on/around it, a midground action, a background of bold distinct shapes). Model the richness on this reference:
  "A delightful scene of the cat sitting at a large flat wooden desk inside the lighthouse office. The cat holds a feather quill pen, writing in a large open logbook. On the desk sit a simple brass barometer, a globe, and a small inkwell. In the background, a cozy bookshelf holds neatly arranged thick books with bold, distinct spines."
- A recurring main character may appear alone or with one or more secondary characters in some scenes (not every scene); keep kawaii proportions and warm interactions.
- Do NOT include any style/medium wording (no mention of coloring page, line art, no-shading, etc.) — the script appends that automatically. Describe ONLY the scene content.
- Keep a consistent cast and world across pages.
<!-- /INSTRUCTION -->
