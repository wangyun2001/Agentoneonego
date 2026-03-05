---
name: ppt-production-studio
description: Build high-quality 16:9 PPT materials with strong logic consistency for promo decks, business research decks, product planning decks, and project planning decks. Use when user provides Word/TXT/PDF/PPT materials and wants end-to-end structuring, consistency checks, methodology-driven rewrite, and final .pptx generation via python-pptx.
---

# PPT Production Studio

## Workflow

1. Ingest source files
- Read user inputs from working directory (txt/docx/pdf/pptx notes).
- Normalize into: audience, goal, key message, evidence, requested action.

2. Build storyline first
- Use WHY → PAIN → WHAT → HOW → VALUE.
- Enforce one-slide-one-message.
- Place decision-critical conclusion early (top-down/inverted pyramid).

3. Generate slide draft
- Output slide-by-slide draft in markdown first.
- For each slide include: title, core conclusion, 3-5 bullets, evidence, transition.

4. Run consistency check
- Validate terminology, metrics, and claims across slides.
- Identify conflicts and provide fix suggestions.

5. Build 16:9 output
- Use `scripts/build_pptx_from_outline.py` to generate .pptx skeleton.
- Then refine visual hierarchy, spacing, and emphasis.

## Required output set
- `output/storyline.md`
- `output/slide-draft.md`
- `output/consistency-check.md`
- `output/ppt-methodology.md`
- `output/final-deck.pptx`

## Design principles (must apply)
- 3-second core conclusion visibility
- High signal-to-noise ratio
- Grid alignment + style token consistency
- Presented vs Read-only dual-track when needed
- End slide must include action owner + timeline

## References
- `references/ppt-methodology-summary.md`
- `references/consistency-rules.md`
- `references/deck-types.md`

## Build command
```bash
python scripts/build_pptx_from_outline.py --input output/slide-draft.md --output output/final-deck.pptx
```
