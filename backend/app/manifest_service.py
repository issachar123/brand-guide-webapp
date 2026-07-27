"""
Loads the bundled placeholder manifest (produced ahead of time by the
brand-guide-generator skill's extract_placeholders.py) and reshapes it
into 12 curated wizard steps for the frontend.

The template's own slide grouping (from slide_sections.json) is a
reasonable *technical* grouping, but it doesn't match how someone
actually fills in a brand guide conversationally -- e.g. slide 10 mixes
two different concerns (personality adjectives and voice/tone
guidelines), and three slides of content-strategy fields (15-17) don't
belong under any of the "brand fundamentals" steps. WIZARD_STEP_RULES
below is the deliberate, hand-picked mapping from slide (and, for slide
10, label prefix) to the step a field belongs in -- see the "Content
Strategy" and "Brand Identity" comments for why those splits exist.

Two steps (Competitors, and the internal-notes part of Client
Information) have no corresponding template placeholder at all -- the
current template has no competitors slide. Those are represented as
"db_only" fields: they get collected and saved just like any other
field, but populate_template.py ignores any answer key that isn't one
of its own field ids, so they simply never make it into the .pptx.
"""
import json
import re
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
MANIFEST_PATH = BASE_DIR / "references" / "placeholder_manifest.json"

HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")
CLIENT_NAME_FIELD_ID = "s1-sh7-p0-g0"


def _field_type(example_text: str) -> str:
    text = example_text.strip()
    if HEX_RE.match(text):
        return "color"
    if len(text) > 60:
        return "textarea"
    return "text"


def _matches(field: dict, slides: tuple, label_prefix: str | None) -> bool:
    if field["slide"] not in slides:
        return False
    if label_prefix is not None and not field["label"].startswith(label_prefix):
        return False
    return True


# (key, title, description, slides, label_prefix)
# Order here is the order steps are shown in the wizard.
WIZARD_STEP_RULES: list[tuple[str, str, str, tuple, str | None]] = [
    (
        "client_information",
        "Client Information",
        "Who this brand guide is for.",
        (1,),
        None,
    ),
    (
        "company_overview",
        "Company Overview",
        "The founder/company story -- where the brand came from and why it does what it does.",
        (2, 3),
        None,
    ),
    (
        "mission_vision_values",
        "Mission, Vision & Values",
        "What the brand aims to achieve, and what it stands for.",
        (4, 5, 6),
        None,
    ),
    (
        "brand_personality",
        "Brand Personality",
        "The handful of traits that describe the brand's character.",
        (10,),
        "Brand Personality",
    ),
    (
        "target_audience",
        "Target Audience",
        "The two primary audience personas this brand speaks to.",
        (7, 8),
        None,
    ),
    (
        "competitors",
        "Competitors",
        "Reference notes on who this brand competes with. Saved with the client record for your team -- the template doesn't have a competitors slide yet, so this doesn't appear in the generated deck.",
        (),
        None,
    ),
    (
        "brand_identity",
        "Brand Identity",
        "How the brand's personality actually shows up in communication -- tone and voice guidelines.",
        (10,),
        "Brand Voice",
    ),
    (
        "brand_colours_typography",
        "Brand Colours & Typography",
        "The hex codes and fonts that define the brand's visual identity.",
        (11,),
        None,
    ),
    (
        "content_strategy",
        "Content Strategy",
        "Content pillars, campaign ideas, inspiration accounts, and bio/pinned-post copy.",
        (15, 16, 17),
        None,
    ),
    (
        "mood_board_upload",
        "Mood Board Upload",
        "Cover photo and the two mood board images.",
        (),
        None,
    ),
    ("review", "Review", "Double-check everything before generating.", (), None),
    ("generate", "Generate Brand Guide", "Create the finished PowerPoint.", (), None),
]

DB_ONLY_FIELDS = {
    "client_information": [
        {
            "id": "internal_notes",
            "label": "Internal Notes",
            "example_text": "",
            "field_type": "textarea",
            "db_only": True,
        },
        {
            "id": "company_summary",
            "label": "Company Summary (from AI Assist)",
            "example_text": "",
            "field_type": "textarea",
            "db_only": True,
        },
    ],
    "competitors": [
        {
            "id": "competitor_notes",
            "label": "Competitor Notes",
            "example_text": "",
            "field_type": "textarea",
            "db_only": True,
        }
    ],
    "brand_identity": [
        {
            "id": "brand_keywords",
            "label": "Brand Keywords",
            "example_text": "",
            "field_type": "text",
            "db_only": True,
        }
    ],
}


def load_manifest() -> dict[str, Any]:
    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)

    fields = manifest["fields"]
    for f in fields:
        f["field_type"] = _field_type(f["example_text"])
        f["db_only"] = False

    steps = []
    for key, title, description, slides, label_prefix in WIZARD_STEP_RULES:
        step_fields = [f for f in fields if _matches(f, slides, label_prefix)]
        step_fields += DB_ONLY_FIELDS.get(key, [])
        steps.append(
            {
                "key": key,
                "title": title,
                "description": description,
                "fields": step_fields,
            }
        )

    return {
        "field_count": len(fields),
        "client_name_field_id": CLIENT_NAME_FIELD_ID,
        "steps": steps,
    }
