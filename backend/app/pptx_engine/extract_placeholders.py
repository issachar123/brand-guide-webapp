#!/usr/bin/env python3
"""
extract_placeholders.py

Reads a .pptx file and finds every yellow-highlighted (FFFF00) text run,
which is how the Brand Guide template marks "this needs client-specific
content." Adjacent highlighted runs within the same paragraph are merged
into one logical field (e.g. a font name split across three runs by the
original author becomes a single field, not three).

Each field gets:
  - a stable id you can hand back to populate_template.py
  - a slide number
  - an inferred label (pulled from the nearest plain-text run/paragraph,
    e.g. "Gender:", "Goals:", "Primary") so a human reading the manifest
    knows what the field is for
  - the current example text, which is real content from the sample brand
    guide this template was built from -- it's shown as a hint of the kind
    of answer expected, not a value to preserve

Usage:
    python extract_placeholders.py <template.pptx> [--skip-slides 9,12] > manifest.json
"""
import argparse
import json
import re
import sys
from pptx import Presentation

HIGHLIGHT_RE = re.compile(r'<a:highlight>\s*<a:srgbClr val="([0-9A-Fa-f]{6})"')
SEPARATORS = re.compile(r"[|:\-–—]+")


def clean_label(text):
    """A label pulled from surrounding plain text often carries separator
    junk from the layout, e.g. ' | Gender: ' or 'employees | Industry: '.
    Keep only the segment after the last separator, since that's the part
    that actually names the field the highlighted run sits next to."""
    if not text:
        return ""
    parts = SEPARATORS.split(text)
    for part in reversed(parts):
        cleaned = part.strip()
        if cleaned:
            return cleaned
    return text.strip()


def run_highlight_color(run):
    m = HIGHLIGHT_RE.search(run._r.xml)
    return m.group(1).upper() if m else None


def guess_slide_heading(slide, highlight_color):
    """Best-effort heading for a slide: the largest non-highlighted run
    that sits in the top third of the slide. Falls back to None."""
    candidates = []
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        try:
            top = shape.top
        except Exception:
            top = None
        for p in shape.text_frame.paragraphs:
            for run in p.runs:
                if run_highlight_color(run) == highlight_color:
                    continue
                text = run.text.strip()
                # skip empty, overly long, or purely decorative/punctuation runs
                # (dividers like "|" or "-" have big font sizes but aren't real headings)
                if not text or len(text) > 60 or not re.search(r"[A-Za-z]{2,}", text):
                    continue
                size = run.font.size.pt if run.font.size else 0
                candidates.append((size, top or 0, text))
    if not candidates:
        return None
    candidates.sort(key=lambda c: (-c[0], c[1] if c[1] is not None else 0))
    return candidates[0][2]


def extract(pptx_path, highlight_color="FFFF00", skip_slides=None):
    skip_slides = skip_slides or set()
    prs = Presentation(pptx_path)
    fields = []

    for slide_idx, slide in enumerate(prs.slides, start=1):
        if slide_idx in skip_slides:
            continue

        heading = guess_slide_heading(slide, highlight_color)
        current_section_label = None
        label_counter = {}

        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            shape_current_section_label = None
            shape_label_counter = {}

            for p_idx, p in enumerate(shape.text_frame.paragraphs):
                runs = p.runs
                has_highlight = any(run_highlight_color(r) == highlight_color for r in runs)
                plain_text = "".join(
                    r.text for r in runs if run_highlight_color(r) != highlight_color
                ).strip()

                if not has_highlight:
                    if plain_text:
                        shape_current_section_label = clean_label(plain_text)
                    continue

                # walk runs, collecting contiguous highlighted groups
                i = 0
                n = len(runs)
                while i < n:
                    if run_highlight_color(runs[i]) != highlight_color:
                        i += 1
                        continue
                    group_start = i
                    group_text = []
                    while i < n and run_highlight_color(runs[i]) == highlight_color:
                        group_text.append(runs[i].text)
                        i += 1
                    group_end = i  # exclusive

                    # inline label: nearest preceding plain run in this paragraph
                    inline_label = None
                    for j in range(group_start - 1, -1, -1):
                        if run_highlight_color(runs[j]) != highlight_color:
                            t = clean_label(runs[j].text)
                            if t:
                                inline_label = t
                            break

                    label = inline_label or shape_current_section_label or heading or f"Slide {slide_idx}"
                    shape_label_counter[label] = shape_label_counter.get(label, 0) + 1
                    occurrence = shape_label_counter[label]

                    field_id = f"s{slide_idx}-sh{shape.shape_id}-p{p_idx}-g{group_start}"
                    fields.append({
                        "id": field_id,
                        "slide": slide_idx,
                        "slide_heading": heading,
                        "shape_id": shape.shape_id,
                        "shape_name": shape.name,
                        "paragraph_index": p_idx,
                        "run_start": group_start,
                        "run_end": group_end,
                        "label": label if occurrence == 1 else f"{label} ({occurrence})",
                        "example_text": "".join(group_text),
                    })

    return fields


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx_path")
    ap.add_argument("--skip-slides", default="", help="comma-separated 1-indexed slide numbers to skip (e.g. slides you know will be deleted)")
    ap.add_argument("--highlight-color", default="FFFF00")
    ap.add_argument("-o", "--output", default=None, help="write JSON here instead of stdout")
    args = ap.parse_args()

    skip = set()
    if args.skip_slides.strip():
        skip = {int(x) for x in args.skip_slides.split(",") if x.strip()}

    fields = extract(args.pptx_path, args.highlight_color, skip)
    out = json.dumps({"source": args.pptx_path, "field_count": len(fields), "fields": fields}, indent=2)

    if args.output:
        with open(args.output, "w") as f:
            f.write(out)
        print(f"Wrote {len(fields)} fields to {args.output}", file=sys.stderr)
    else:
        print(out)


if __name__ == "__main__":
    main()
