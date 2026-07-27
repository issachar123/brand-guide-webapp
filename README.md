# Brand Guide Generator (Web App)

A dashboard + guided 12-step wizard for producing client Brand Guide
PowerPoints, with everything saved locally so you can reopen, edit,
duplicate, or template a client's brand guide instead of starting from
scratch each time.

This reuses the exact same PowerPoint-generation logic as the Envis8ge
Claude skill of the same name -- `backend/app/pptx_engine/` is a verbatim
copy of that skill's `scripts/` (extract_placeholders.py,
generate_intake.py, parse_intake.py, populate_template.py). None of that
logic was rewritten; the FastAPI backend calls its functions directly.

## What's here

- **Dashboard** (`/`): New Brand Guide button, search, a card per client
  (draft/generated status, % of fields filled in, Edit / Duplicate / Save
  as Template / Download / Delete), and a Templates row for starting a
  new client pre-filled from a saved template.
- **Wizard** (`/wizard/[clientId]`): a 12-step flow -- Client Information,
  Company Overview, Mission/Vision/Values, Brand Personality, Target
  Audience, Competitors, Brand Identity, Brand Colours & Typography,
  Content Strategy, Mood Board Upload, Review, Generate. Previous/Next
  navigation, a sidebar progress tracker, a "Save Draft" button, and
  autosave (debounced ~2.5s after you stop typing, plus on every
  Previous/Next/Generate).
- **Persistence**: every client is a row in a local SQLite database
  (`backend/storage/db.sqlite3`) with uploaded images and generated
  decks stored alongside it in `backend/storage/clients/<id>/`. Nothing
  needs a server to run except the FastAPI app itself.
- **Templates**: saving a template snapshots the client's current
  answers + images into a new record flagged `is_template=True` --
  it doesn't touch the client you took it from. Starting a new client
  "from a template" or "from a previous client" both go through the same
  duplicate-on-create path (`POST /api/clients` with `source_client_id`).

### Why 12 wizard steps instead of the template's own slide groupings

The template's 101 yellow-highlighted fields don't split cleanly into the
requested step list -- two decisions worth knowing about:

- **Content Strategy** is its own step (fields from slides 15-17: content
  pillars, campaign ideas, inspiration accounts, bio/pinned posts) even
  though it wasn't in the original 11-step list, because those ~30 fields
  didn't fit anywhere else and every template field should stay editable
  somewhere in the wizard.
- **Brand Personality** vs. **Brand Identity**: the template's slide 10
  has two field groups -- personality adjectives (Authentic, Curious...)
  and voice/tone guidelines (story-telling format, subtle jokes...).
  Personality adjectives went to the "Brand Personality" step; the voice
  guidelines went to "Brand Identity", since tone-of-voice is naturally
  read as an identity/communication concern. If you'd rather split this
  differently, the mapping is one table:
  `backend/app/manifest_service.py: WIZARD_STEP_RULES`.
- **Competitors** has no matching slide in the current template, so it's
  collected as notes saved with the client record but never inserted
  into the generated deck.

## AI Assist

From the wizard header, "AI Assist" lets you enter a company website URL
and get drafted suggestions for mission, vision, core values, both
target audience personas, competitors, brand personality, tone of voice,
and brand keywords -- reviewed in a modal before anything is applied, and
fully editable afterward in the normal wizard fields.

How it works: `backend/app/website_extractor.py` does a plain HTTP GET
on the URL and pulls the title, meta description, headings, and body
text (no JavaScript execution -- it won't see much on a page that
renders its content client-side; point it at a static marketing or
About page for best results). That text goes to Claude
(`backend/app/ai_assist.py`) with a fixed JSON schema to fill in, and the
response gets mapped onto the exact manifest field ids for mission,
vision, the 3 core values, both personas' 18 fields each, the 4
personality adjectives, and the 5 voice guidelines. Competitors and
brand keywords are new DB-only fields (like internal notes) since the
template has no matching slide for either.

**Setup**: set `ANTHROPIC_API_KEY` in `backend/.env` (get one at
https://console.anthropic.com/settings/keys). Without it, AI Assist
returns a clear "not configured" error and everything else in the app
still works normally.

**Nothing is written to a client's saved record until you click "Apply
to Brand Guide"** in the review screen -- AI Assist never silently
overwrites existing answers.

## Project layout

```
brand-guide-webapp/
├── backend/
│   ├── app/
│   │   ├── main.py              FastAPI app + CORS + startup
│   │   ├── db.py                SQLite engine/session (SQLModel)
│   │   ├── models.py            Client table (answers, image paths, template flag, ...)
│   │   ├── storage.py           per-client file storage helpers
│   │   ├── manifest_service.py  the 101-fields -> 12-steps mapping
│   │   ├── website_extractor.py fetches + parses a company website's text
│   │   ├── ai_assist.py         Claude prompt + field-id mapping for AI Assist
│   │   ├── routers/clients.py   all CRUD + duplicate/template/generate endpoints
│   │   ├── routers/ai_assist.py POST /api/ai-assist
│   │   └── pptx_engine/         <- unchanged copy of the skill's scripts
│   ├── assets/                  the Brand Guide .pptx template
│   ├── references/              placeholder_manifest.json, slide_sections.json
│   ├── storage/                 sqlite db + per-client uploads/generated files (gitignored)
│   └── requirements.txt
└── frontend/
    ├── src/app/page.tsx                 dashboard
    ├── src/app/wizard/[clientId]/page.tsx  the 12-step wizard
    ├── src/components/                  ClientCard, StepSidebar, FieldInput,
    │                                     ImageDropzone, MoodBoardStepView,
    │                                     ReviewStepView, GenerateStepView, Dialogs,
    │                                     AiAssistModal
    └── src/lib/                         api.ts, types.ts, useAutosave.ts, format.ts
```

## Deploying to a permanent URL

See [`DEPLOYMENT.md`](./DEPLOYMENT.md) for a full click-by-click guide (no coding experience assumed) covering GitHub + Render (backend, with persistent storage) + Vercel (frontend).

## Running it locally

You need Python 3.10+ and Node 18+.

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # adjust FRONTEND_ORIGIN if needed
uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (interactive docs at
`http://localhost:8000/docs`). A `storage/db.sqlite3` file is created
automatically on first run.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
cp .env.local.example .env.local   # already points at localhost:8000 by default
npm run dev
```

Open `http://localhost:3000`.

## API reference

### `GET /api/manifest`

Returns the 12 wizard steps, each with its fields (`field_type` is
`text`, `textarea`, or `color`; `db_only: true` marks fields -- currently
just Client Information's internal notes and the Competitors step --
that get saved but never go into the .pptx).

### Clients

| Method & path | Purpose |
|---|---|
| `GET /api/clients?search=&is_template=` | List clients (dashboard) |
| `POST /api/clients` | Create a client. Body: `{client_name, source_client_id?}` -- pass `source_client_id` to duplicate or start from a template |
| `GET /api/clients/{id}` | Full client record |
| `PATCH /api/clients/{id}` | Autosave. Body: `{client_name?, answers?}` (answers are merged, not replaced) |
| `DELETE /api/clients/{id}` | Deletes the client row and its storage folder |
| `POST /api/clients/{id}/duplicate` | Body: `{new_client_name}` |
| `POST /api/clients/{id}/save-as-template` | Body: `{template_name}` -- creates a new template record, leaves the source client untouched |
| `POST /api/clients/{id}/images/{image_key}` | Multipart upload, one of `cover_image`, `slide13_image1/2`, `slide14_image1/2` |
| `GET /api/clients/{id}/images/{image_key}` | Streams the uploaded image back (for previews) |
| `POST /api/clients/{id}/generate` | Generates the .pptx from the client's stored answers + images. Returns `{filename, warnings}` |
| `GET /api/clients/{id}/download` | Downloads the most recently generated .pptx |

### AI Assist

| Method & path | Purpose |
|---|---|
| `POST /api/ai-assist` | Body: `{url}`. Returns `{source_url, company_summary, suggestions: {field_id: text}, suggestion_count}`. Doesn't touch any client record -- the frontend applies `suggestions` into the wizard's local state, which then autosaves normally. |

## Deploying

See [`DEPLOYMENT.md`](./DEPLOYMENT.md) for the full guide. Short version:
backend runs anywhere that hosts a Python ASGI app (`uvicorn app.main:app`
is the entrypoint) with a persistent volume for `STORAGE_DIR`; frontend
deploys to Vercel as-is with `NEXT_PUBLIC_API_URL` pointed at the backend.

## Updating the template

If the Brand Guide `.pptx` template itself changes (new placeholders,
different slides to delete, etc.):

1. Re-run the skill's extraction step against the new template:
   `python extract_placeholders.py new_template.pptx --skip-slides 9,12 -o placeholder_manifest.json`
2. Replace `backend/references/placeholder_manifest.json` and
   `backend/assets/Brand Guide Template.pptx` with the new versions.
3. Check `backend/app/manifest_service.py`'s `WIZARD_STEP_RULES` still
   makes sense for the new field set (it matches by slide number and, for
   slide 10, by label prefix -- if slide numbers shifted, update the
   rules).
4. Restart the backend. Existing clients keep whatever answers they
   already have for fields that still exist; the wizard form rebuilds
   itself from whatever `/api/manifest` now returns.
