#!/usr/bin/env python3
"""
generate_intake.py

Turns a placeholder manifest (from extract_placeholders.py) into a
fill-in-the-blank Markdown intake document, grouped by slide/section.

Each field is tagged with its manifest id in square brackets, e.g.
"### [s7-sh14-p3-g3] Persona 1 -> Gender". Keep those [id] tags intact
when filling this out and sending it back -- parse_intake.py uses them
to map answers back to the exact spot in the deck, so the parsing is
robust even if you reorder, skip around, or edit the surrounding labels.

Usage:
    python generate_intake.py manifest.json --sections references/slide_sections.json -o intake.md
"""
import argparse
import json


def load_sections(path):
    if not path:
        return {}
    with open(path) as f:
        return json.load(f)


def build_intake(manifest, sections):
    fields = manifest["fields"]
    by_slide = {}
    for f in fields:
        by_slide.setdefault(f["slide"], []).append(f)

    lines = []
    lines.append("# Brand Guide Intake\n")
    lines.append(
        "Fill in an answer under each field below, replacing the example text. "
        "The example is real content from a previous client's brand guide -- it's "
        "there to show the *kind* of answer expected, not to be reused. Keep the "
        "`[id]` tag on each heading exactly as-is; that's how your answers get "
        "matched back to the right spot in the deck. If a field genuinely doesn't "
        "apply to this client, write `N/A`.\n"
    )

    for slide_num in sorted(by_slide.keys()):
        section = sections.get(str(slide_num), f"Slide {slide_num}")
        lines.append(f"\n## Slide {slide_num} — {section}\n")
        for f in by_slide[slide_num]:
            lines.append(f"### [{f['id']}] {f['label']}")
            lines.append(f"*Example: \"{f['example_text'].strip()}\"*  ")
            lines.append("Answer:\n")

    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest_path")
    ap.add_argument("--sections", default=None, help="path to slide_sections.json for friendlier headings")
    ap.add_argument("-o", "--output", default=None)
    args = ap.parse_args()

    with open(args.manifest_path) as f:
        manifest = json.load(f)
    sections = load_sections(args.sections)

    doc = build_intake(manifest, sections)

    if args.output:
        with open(args.output, "w") as f:
            f.write(doc)
    else:
        print(doc)


if __name__ == "__main__":
    main()
