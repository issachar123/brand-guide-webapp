"""
AI Assist: given a company website's extracted text, asks Claude to
suggest mission, vision, core values, target audience personas,
competitors, brand personality, tone of voice, and brand keywords, then
maps that structured suggestion onto the exact manifest field ids those
concepts live at in the template (see extract_placeholders.py's output
for where these ids come from).

This never writes anything to the database itself -- it just returns
{field_id: suggested_text}. The frontend shows the suggestions for the
user to review, and only PATCHes them into the client record when the
user clicks "Apply to Brand Guide". That keeps AI Assist from silently
overwriting anything.
"""
import json
import os

from anthropic import Anthropic, APIError

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")

# --- exact field ids for this bundled template (see backend/references/placeholder_manifest.json) ---

MISSION_FIELD = "s4-sh14-p1-g0"
VISION_FIELD = "s4-sh14-p4-g0"

CORE_VALUE_FIELDS = [
    {"name": "s5-sh14-p0-g0", "description": "s5-sh14-p0-g2"},
    {"name": "s5-sh14-p2-g0", "description": "s5-sh14-p2-g2"},
    {"name": "s5-sh14-p4-g0", "description": "s5-sh14-p4-g3"},
]


def _persona_fields(prefix: str, use_business_size_label: bool) -> dict:
    return {
        "title": f"{prefix}-sh14-p0-g1",
        "age": f"{prefix}-sh14-p3-g1",
        "gender": f"{prefix}-sh14-p3-g3",
        "location": f"{prefix}-sh14-p3-g5",
        "company_size": f"{prefix}-sh14-p3-g7",
        "industry": f"{prefix}-sh14-p3-g9",
        "goals": [f"{prefix}-sh14-p6-g0", f"{prefix}-sh14-p7-g0", f"{prefix}-sh14-p8-g0"],
        "challenges": [f"{prefix}-sh14-p11-g0", f"{prefix}-sh14-p12-g0", f"{prefix}-sh14-p13-g0"],
        "objections": [f"{prefix}-sh15-p1-g0", f"{prefix}-sh15-p2-g0", f"{prefix}-sh15-p3-g0"],
        "fears": [f"{prefix}-sh15-p6-g0", f"{prefix}-sh15-p7-g0", f"{prefix}-sh15-p8-g0"],
    }


PERSONA_FIELDS = [_persona_fields("s7", False), _persona_fields("s8", True)]

BRAND_PERSONALITY_FIELDS = [
    "s10-sh14-p1-g0",
    "s10-sh14-p2-g0",
    "s10-sh14-p3-g0",
    "s10-sh14-p4-g0",
]
BRAND_VOICE_FIELDS = [
    "s10-sh14-p7-g0",
    "s10-sh14-p8-g0",
    "s10-sh14-p9-g0",
    "s10-sh14-p10-g0",
    "s10-sh14-p11-g0",
]

COMPETITORS_FIELD = "competitor_notes"  # db-only, see manifest_service.py
BRAND_KEYWORDS_FIELD = "brand_keywords"  # db-only
COMPANY_SUMMARY_FIELD = "company_summary"  # db-only


SYSTEM_PROMPT = """You are a senior brand strategist helping fill out a client's brand guide \
from their company website. You'll be given text scraped from their site. Infer sensible, \
specific, non-generic suggestions -- avoid vague filler like "high-quality products" or \
"passionate team". Ground everything in what the website text actually says where possible, \
and make reasonable, clearly-labeled inferences where it doesn't say enough. Output ONLY a \
single valid JSON object matching the exact schema you're given -- no prose before or after, \
no markdown code fences."""

RESPONSE_SCHEMA_INSTRUCTIONS = """Return a JSON object with exactly this shape:

{
  "company_summary": "2-3 sentence summary of what this company does",
  "mission": "one sentence mission statement",
  "vision": "one sentence vision statement",
  "core_values": [
    {"name": "One word or short phrase", "description": "1 sentence explaining it"},
    {"name": "...", "description": "..."},
    {"name": "...", "description": "..."}
  ],
  "personas": [
    {
      "title": "short persona name, e.g. 'Marketing Manager'",
      "age": "age range, e.g. '30-45'",
      "gender": "e.g. 'M/F'",
      "location": "likely location(s)",
      "company_size": "e.g. '50-200 employees'",
      "industry": "likely industries",
      "goals": ["goal 1", "goal 2", "goal 3"],
      "challenges": ["challenge 1", "challenge 2", "challenge 3"],
      "objections": ["objection 1", "objection 2", "objection 3"],
      "fears": ["fear 1", "fear 2", "fear 3"]
    },
    { "...second persona, same shape..." }
  ],
  "competitors": "a short paragraph or a few bullet-style lines (as one string, newline-separated) naming likely competitors and how this brand differs",
  "brand_personality": ["adjective 1", "adjective 2", "adjective 3", "adjective 4"],
  "tone_of_voice": ["guideline 1", "guideline 2", "guideline 3", "guideline 4", "guideline 5"],
  "brand_keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"]
}

"personas" must have exactly 2 entries. "core_values" must have exactly 3 entries. \
"goals"/"challenges"/"objections"/"fears" must each have exactly 3 entries. \
"brand_personality" must have exactly 4 entries. "tone_of_voice" must have 4 or 5 entries."""


class AiAssistError(Exception):
    pass


def _client() -> Anthropic:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise AiAssistError(
            "AI Assist isn't configured yet -- set ANTHROPIC_API_KEY in backend/.env and restart the server."
        )
    return Anthropic(api_key=api_key)


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise AiAssistError("Claude's response didn't contain a JSON object.")
    return json.loads(text[start : end + 1])


def get_suggestions(site_title: str, site_url: str, site_text: str) -> dict:
    """Calls Claude once, returns the raw parsed suggestion JSON (before
    it's flattened into field ids -- see map_suggestions_to_fields)."""
    client = _client()

    user_message = (
        f"Company website: {site_url}\n"
        f"Page title: {site_title}\n\n"
        f"Extracted website text:\n{site_text}\n\n"
        f"{RESPONSE_SCHEMA_INSTRUCTIONS}"
    )

    try:
        resp = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
    except APIError as e:
        raise AiAssistError(f"Claude API error: {e}") from e

    raw_text = "".join(block.text for block in resp.content if hasattr(block, "text"))
    try:
        return _extract_json(raw_text)
    except json.JSONDecodeError as e:
        raise AiAssistError(f"Couldn't parse Claude's response as JSON: {e}") from e


def map_suggestions_to_fields(data: dict) -> dict[str, str]:
    """Flattens the schema in RESPONSE_SCHEMA_INSTRUCTIONS into
    {field_id: text}, ready to merge into a client's answers."""
    out: dict[str, str] = {}

    if data.get("company_summary"):
        out[COMPANY_SUMMARY_FIELD] = str(data["company_summary"]).strip()
    if data.get("mission"):
        out[MISSION_FIELD] = str(data["mission"]).strip()
    if data.get("vision"):
        out[VISION_FIELD] = str(data["vision"]).strip()

    for value, field_pair in zip(data.get("core_values", []), CORE_VALUE_FIELDS):
        if value.get("name"):
            out[field_pair["name"]] = str(value["name"]).strip()
        if value.get("description"):
            out[field_pair["description"]] = str(value["description"]).strip()

    for persona_data, field_map in zip(data.get("personas", []), PERSONA_FIELDS):
        for key in ("title", "age", "gender", "location", "company_size", "industry"):
            if persona_data.get(key):
                out[field_map[key]] = str(persona_data[key]).strip()
        for list_key in ("goals", "challenges", "objections", "fears"):
            values = persona_data.get(list_key, [])
            for text, field_id in zip(values, field_map[list_key]):
                if text:
                    out[field_id] = str(text).strip()

    for text, field_id in zip(data.get("brand_personality", []), BRAND_PERSONALITY_FIELDS):
        if text:
            out[field_id] = str(text).strip()
    for text, field_id in zip(data.get("tone_of_voice", []), BRAND_VOICE_FIELDS):
        if text:
            out[field_id] = str(text).strip()

    if data.get("competitors"):
        out[COMPETITORS_FIELD] = str(data["competitors"]).strip()
    if data.get("brand_keywords"):
        out[BRAND_KEYWORDS_FIELD] = ", ".join(str(k).strip() for k in data["brand_keywords"] if k)

    return out
