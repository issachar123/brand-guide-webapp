"""
FastAPI backend for the Brand Guide Generator web app.

This is a thin HTTP + persistence layer only -- every bit of the actual
PowerPoint population logic (text substitution, colour-swatch
recolouring, image crop-to-fit placement, slide deletion, filename
handling) lives untouched in app/pptx_engine/, copied verbatim from the
brand-guide-generator Claude skill's scripts/. See app/routers/clients.py
for where those functions get called.

Client records (answers, uploaded image paths, generated file names) are
persisted in a local SQLite database (app/db.py) so a brand guide can be
reopened and edited later instead of starting over -- see app/models.py.
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import manifest_service
from app.db import init_db
from app.routers.clients import router as clients_router
from app.routers.ai_assist import router as ai_assist_router

app = FastAPI(title="Brand Guide Generator API", version="2.0.0")


@app.on_event("startup")
def on_startup():
    init_db()


_frontend_origin = os.environ.get("FRONTEND_ORIGIN", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[_frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients_router)
app.include_router(ai_assist_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/manifest")
def get_manifest():
    """The 12-step wizard structure (see manifest_service.WIZARD_STEP_RULES
    for how the template's 101 fields get grouped) -- this is what the
    frontend uses to build the wizard without hardcoding any knowledge of
    the deck's content."""
    return manifest_service.load_manifest()
