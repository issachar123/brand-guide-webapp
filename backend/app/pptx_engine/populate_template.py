#!/usr/bin/env python3
"""
populate_template.py

Takes the Brand Guide template + a filled-in answers.json (field_id -> text,
matching the manifest from extract_placeholders.py) and produces the final
client-ready .pptx:

  1. Writes each answer into its run(s), preserving all other formatting,
     and strips the yellow highlight (a finished deck shouldn't look like
     it's still covered in "fill this in" marker pen).
  2. On the brand-colours slide, regenerates each colour swatch graphic to
     match its (possibly edited) hex code -- these swatches are drawn as
     a solid-colour image inside a rounded shape, not a native PPT fill,
     so "recolour" means swapping that image's pixels.
  3. Drops the two uploaded mood-board images into their slide 13 / 14
     placeholders, cropping (not stretching) each to match the
     placeholder's aspect ratio so nothing looks distorted. Optionally
     does the same for the slide 1 cover background photo.
  4. Deletes the slides that only existed as authoring examples (default:
     9 and 12) -- done last and via relationship removal so the unused
     part is actually dropped from the file, not just hidden.
  5. Saves as "Brand Guide Template - <Client Name>.pptx".

Usage:
    python populate_template.py \
        --template assets/"Brand Guide Template.pptx" \
        --manifest manifest.json \
        --answers answers.json \
        --cover-image cover_photo.jpg \
        --slide13-image1 board_a1.jpg --slide13-image2 board_a2.jpg \
        --slide14-image1 board_b1.jpg --slide14-image2 board_b2.jpg \
        --client-name "Shawn Yeo Digital" \
        --delete-slides 9,12 \
        --output-dir out/
"""
import argparse
import io
import json
import re
import sys

from pptx import Presentation
from pptx.util import Emu
from PIL import Image as PILImage

HIGHLIGHT_RE = re.compile(r'<a:highlight>\s*<a:srgbClr val="([0-9A-Fa-f]{6})"')
HEX_RE = re.compile(r'^#?([0-9A-Fa-f]{6})$')


def run_highlight_color(run):
    m = HIGHLIGHT_RE.search(run._r.xml)
    return m.group(1).upper() if m else None


def strip_highlight(run):
    rPr = run._r.find('{http://schemas.openxmlformats.org/drawingml/2006/main}rPr')
    if rPr is None:
        return
    hl = rPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}highlight')
    if hl is not None:
        rPr.remove(hl)


def sanitize_filename(name):
    name = re.sub(r'[\\/:*?"<>|]', '', name).strip()
    return name or "Untitled Client"


# ---------------------------------------------------------------------------
# Step 1: text substitution
# ---------------------------------------------------------------------------

def apply_answers(prs, fields, answers):
    warnings = []
    slides = list(prs.slides)

    for f in fields:
        slide = slides[f["slide"] - 1]
        shape = next((s for s in slide.shapes if s.shape_id == f["shape_id"]), None)
        if shape is None or not shape.has_text_frame:
            warnings.append(f"Could not find shape for field {f['id']} (slide {f['slide']})")
            continue

        paragraphs = shape.text_frame.paragraphs
        if f["paragraph_index"] >= len(paragraphs):
            warnings.append(f"Paragraph index out of range for field {f['id']}")
            continue
        runs = paragraphs[f["paragraph_index"]].runs
        group = runs[f["run_start"]:f["run_end"]]
        if not group:
            warnings.append(f"No runs found for field {f['id']}")
            continue

        answer = (answers.get(f["id"]) or "").strip()
        if not answer:
            warnings.append(f"No answer given for field {f['id']} ({f['label']}) -- kept example text")
        else:
            # Some fields sit inline between separators with no space of their
            # own (e.g. "Location:" + <field> + "| Company Size:") -- the
            # original example text supplied whatever leading/trailing space
            # made that read correctly. Preserve that padding around the new
            # answer so the same inline layout still reads correctly no
            # matter what whitespace the user's answer does or doesn't have.
            original_full = "".join(r.text for r in group)
            leading_ws = original_full[:len(original_full) - len(original_full.lstrip())]
            trailing_ws = original_full[len(original_full.rstrip()):] if original_full.strip() else ""
            group[0].text = f"{leading_ws}{answer}{trailing_ws}"
            for r in group[1:]:
                r.text = ""

        for r in group:
            strip_highlight(r)

    return warnings


# ---------------------------------------------------------------------------
# Step 2: brand colour swatch recolouring
# ---------------------------------------------------------------------------

def find_blip_shapes(shape):
    found = []
    if shape.shape_type == 6:  # MSO_SHAPE_TYPE.GROUP
        for sub in shape.shapes:
            found.extend(find_blip_shapes(sub))
    elif '<a:blipFill' in shape._element.xml:
        found.append(shape)
    return found


def solid_color_png_bytes(hex_color, size=(200, 200)):
    rgb = tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    img = PILImage.new("RGB", size, rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def recolor_swatches(prs, fields, answers, color_slide_hint=None):
    """Finds every field whose current value looks like a hex colour, and
    -- if it sits on a slide that also has a rounded swatch graphic
    positioned directly above it -- swaps that graphic's image to match."""
    warnings = []
    slides = list(prs.slides)

    for f in fields:
        answer = (answers.get(f["id"]) or "").strip()
        value = answer or f["example_text"].strip()
        m = HEX_RE.match(value)
        if not m:
            continue
        hex6 = m.group(1).upper()

        slide = slides[f["slide"] - 1]
        shape = next((s for s in slide.shapes if s.shape_id == f["shape_id"]), None)
        if shape is None:
            continue

        group_shapes = [s for s in slide.shapes if s.shape_type == 6]
        target_left, target_top = shape.left, shape.top
        best, best_dist = None, None
        for g in group_shapes:
            if abs(g.left - target_left) > Emu(int(0.3 * 914400)):
                continue
            dist = abs((g.top + g.height) - target_top)
            if best_dist is None or dist < best_dist:
                best, best_dist = g, dist

        if best is None:
            continue

        blips = find_blip_shapes(best)
        if not blips:
            continue

        for blip_shape in blips:
            m2 = re.search(r'r:embed="(rId\d+)"', blip_shape._element.xml)
            if not m2:
                continue
            rId = m2.group(1)
            image_part = slide.part.related_part(rId)
            try:
                cur = PILImage.open(io.BytesIO(image_part.blob))
                size = cur.size
            except Exception:
                size = (200, 200)
            image_part._blob = solid_color_png_bytes(hex6, size)
            warnings.append(f"Recoloured swatch for field {f['id']} -> #{hex6}")

    return warnings


# ---------------------------------------------------------------------------
# Step 3: mood board images (crop-to-fit, no distortion)
# ---------------------------------------------------------------------------

def compute_fill_rect(shape_w, shape_h, img_w, img_h):
    """Return (l, t, r, b) fillRect insets (in 1000ths of a percent) that
    crop the image to the shape's aspect ratio -- equivalent to CSS
    object-fit: cover, so the uploaded photo fills the placeholder without
    stretching."""
    shape_ratio = shape_w / shape_h
    img_ratio = img_w / img_h

    if img_ratio > shape_ratio:
        # image is relatively wider than the placeholder -> crop left/right
        crop_frac = 1 - (shape_ratio / img_ratio)
        l = r = int((crop_frac / 2) * 100000)
        t = b = 0
    else:
        # image is relatively taller -> crop top/bottom
        crop_frac = 1 - (img_ratio / shape_ratio)
        t = b = int((crop_frac / 2) * 100000)
        l = r = 0
    return l, t, r, b


def set_fill_rect(blip_shape, l, t, r, b):
    ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    blipFill = blip_shape._element.find(f'.//{ns}blipFill')
    stretch = blipFill.find(f'{ns}stretch')
    fillRect = stretch.find(f'{ns}fillRect')
    if fillRect is None:
        fillRect = stretch.makeelement(f'{ns}fillRect', {})
        stretch.append(fillRect)
    for attr, val in (('l', l), ('t', t), ('r', r), ('b', b)):
        if val:
            fillRect.set(attr, str(val))
        elif attr in fillRect.attrib:
            del fillRect.attrib[attr]


def find_mood_board_placeholders(slide):
    """Top-level shapes on the slide can include decorative full-bleed
    backgrounds and small logo badges that *also* use a:blipFill -- only
    the two large, roughly-centred freeform shapes are the actual photo
    placeholders. Filter out anything that's basically the whole slide
    (background) or tiny (a badge/logo)."""
    ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    p_ns = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
    slide_w = slide.part.package.presentation_part.presentation.slide_width
    slide_h = slide.part.package.presentation_part.presentation.slide_height

    candidates = []
    for s in slide.shapes:
        if s.shape_type == 6:  # skip groups, walked separately if ever needed
            continue
        el = s._element
        has_own_blip = el.find(f'.//{p_ns}spPr/{ns}blipFill') is not None
        if not has_own_blip:
            continue
        # exclude near-full-slide backgrounds and tiny badges/logos
        if s.width > slide_w * 0.8 or s.height > slide_h * 0.8:
            continue
        if s.width < slide_w * 0.15 or s.height < slide_h * 0.15:
            continue
        candidates.append(s)
    return candidates


def replace_blip_image(slide, shape, image_path):
    """Swap a blipFill shape's image for the one at image_path, cropping
    (not stretching) to the shape's aspect ratio. Shared by the mood board
    and cover photo placement, since both are the same operation."""
    m2 = re.search(r'r:embed="(rId\d+)"', shape._element.xml)
    if not m2:
        return False
    rId = m2.group(1)
    image_part = slide.part.related_part(rId)

    with PILImage.open(image_path) as im:
        im = im.convert("RGB")
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=92)
        image_part._blob = buf.getvalue()
        img_w, img_h = im.size

    shape_w, shape_h = shape.width, shape.height
    l, t, r, b = compute_fill_rect(shape_w, shape_h, img_w, img_h)
    set_fill_rect(shape, l, t, r, b)
    return True


def place_mood_board_images(prs, slide_num, image_path_1, image_path_2):
    warnings = []
    slide = list(prs.slides)[slide_num - 1]
    blip_shapes = find_mood_board_placeholders(slide)
    blip_shapes.sort(key=lambda s: s.left)  # left-to-right = image1, image2

    paths = [image_path_1, image_path_2]
    if len(blip_shapes) != 2:
        warnings.append(f"Expected 2 image placeholders on slide {slide_num}, found {len(blip_shapes)}")

    for shape, path in zip(blip_shapes, paths):
        if not path:
            warnings.append(f"No image supplied for a placeholder on slide {slide_num}")
            continue
        replace_blip_image(slide, shape, path)

    return warnings


def find_cover_photo_placeholder(slide):
    """The cover slide's background photo is a large blipFill freeform
    (distinct from the small logo badge, which also uses blipFill). Picks
    the largest blipFill shape on the slide as the photo placeholder."""
    ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    p_ns = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
    slide_w = slide.part.package.presentation_part.presentation.slide_width
    slide_h = slide.part.package.presentation_part.presentation.slide_height

    candidates = []
    for s in slide.shapes:
        if s.shape_type == 6:
            continue
        el = s._element
        has_own_blip = el.find(f'.//{p_ns}spPr/{ns}blipFill') is not None
        if not has_own_blip:
            continue
        # skip tiny badges/logos -- the cover photo is a substantial chunk of the slide
        if s.width < slide_w * 0.3 or s.height < slide_h * 0.2:
            continue
        candidates.append(s)

    if not candidates:
        return None
    return max(candidates, key=lambda s: s.width * s.height)


def place_cover_image(prs, slide_num, image_path):
    warnings = []
    if not image_path:
        return warnings
    slide = list(prs.slides)[slide_num - 1]
    shape = find_cover_photo_placeholder(slide)
    if shape is None:
        warnings.append(f"Could not find a cover photo placeholder on slide {slide_num}")
        return warnings
    replace_blip_image(slide, shape, image_path)
    return warnings


# ---------------------------------------------------------------------------
# Step 4: delete example-only slides
# ---------------------------------------------------------------------------

def delete_slides(prs, slide_numbers):
    warnings = []
    xml_slides = prs.slides._sldIdLst
    all_ids = list(xml_slides)
    # delete in descending order so earlier indices stay valid
    for n in sorted(slide_numbers, reverse=True):
        idx = n - 1
        if idx < 0 or idx >= len(all_ids):
            warnings.append(f"Slide {n} out of range, skipped deletion")
            continue
        sldId = all_ids[idx]
        rId = sldId.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        xml_slides.remove(sldId)
        try:
            prs.part.drop_rel(rId)
        except KeyError:
            pass
        all_ids = list(xml_slides)
    return warnings


# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--answers", required=True)
    ap.add_argument("--cover-image", help="optional replacement photo for the slide 1 cover background")
    ap.add_argument("--cover-slide", type=int, default=1)
    ap.add_argument("--slide13-image1")
    ap.add_argument("--slide13-image2")
    ap.add_argument("--slide14-image1")
    ap.add_argument("--slide14-image2")
    ap.add_argument("--mood-board-slides", default="13,14")
    ap.add_argument("--client-name")
    ap.add_argument("--client-name-field", default="s1-sh7-p0-g0",
                     help="manifest field id to fall back on for the client name if --client-name isn't given")
    ap.add_argument("--delete-slides", default="9,12")
    ap.add_argument("-o", "--output-dir", default=".")
    args = ap.parse_args()

    with open(args.manifest) as f:
        manifest = json.load(f)
    with open(args.answers) as f:
        answers = json.load(f)

    fields = manifest["fields"]
    prs = Presentation(args.template)

    all_warnings = []
    all_warnings += apply_answers(prs, fields, answers)
    all_warnings += recolor_swatches(prs, fields, answers)
    all_warnings += place_cover_image(prs, args.cover_slide, args.cover_image)

    mb_slides = [int(x) for x in args.mood_board_slides.split(",") if x.strip()]
    if len(mb_slides) >= 1:
        all_warnings += place_mood_board_images(prs, mb_slides[0], args.slide13_image1, args.slide13_image2)
    if len(mb_slides) >= 2:
        all_warnings += place_mood_board_images(prs, mb_slides[1], args.slide14_image1, args.slide14_image2)

    delete_nums = {int(x) for x in args.delete_slides.split(",") if x.strip()}
    all_warnings += delete_slides(prs, delete_nums)

    client_name = args.client_name or answers.get(args.client_name_field) or "Untitled Client"
    client_name = sanitize_filename(client_name)
    out_name = f"Brand Guide Template - {client_name}.pptx"
    out_path = f"{args.output_dir.rstrip('/')}/{out_name}"

    prs.save(out_path)

    print(f"Saved: {out_path}", file=sys.stderr)
    for w in all_warnings:
        print(f"  ! {w}", file=sys.stderr)


if __name__ == "__main__":
    main()
