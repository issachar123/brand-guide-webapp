"""
CRUD + workflow endpoints for clients (in-progress/completed brand guides)
and templates (clients with is_template=True). Duplicating a client and
"starting a new brand guide from a previous client" are the same
operation (see create_client's source_client_id) -- templates are just
clients that show up in a separate list.
"""
import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import get_session
from app.models import Client, IMAGE_KEYS, REQUIRED_IMAGE_KEYS
from app import storage
from app.pptx_engine import populate_template as engine
from app.manifest_service import MANIFEST_PATH

router = APIRouter(prefix="/api")


def _now():
    return datetime.now(timezone.utc)


def get_client_or_404(client_id: str, session: Session) -> Client:
    client = session.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


def _summary(c: Client) -> dict:
    """Lightweight shape for list views (dashboard) -- skips the full
    answers blob, which the wizard fetches separately via GET /clients/{id}."""
    filled = sum(1 for v in c.answers.values() if str(v).strip())
    return {
        "id": c.id,
        "client_name": c.client_name,
        "status": c.status,
        "is_template": c.is_template,
        "template_name": c.template_name,
        "source_client_id": c.source_client_id,
        "answered_field_count": filled,
        "has_generated_file": bool(c.last_generated_filename),
        "created_at": c.created_at,
        "updated_at": c.updated_at,
    }


@router.get("/clients")
def list_clients(
    search: Optional[str] = None,
    is_template: Optional[bool] = None,
    session: Session = Depends(get_session),
):
    stmt = select(Client)
    if is_template is not None:
        stmt = stmt.where(Client.is_template == is_template)
    clients = session.exec(stmt).all()

    if search:
        needle = search.strip().lower()
        clients = [
            c
            for c in clients
            if needle in (c.client_name or "").lower()
            or needle in (c.template_name or "").lower()
        ]

    clients.sort(key=lambda c: c.updated_at, reverse=True)
    return [_summary(c) for c in clients]


class CreateClientBody(BaseModel):
    client_name: str = "Untitled Client"
    source_client_id: Optional[str] = None


@router.post("/clients")
def create_client(body: CreateClientBody, session: Session = Depends(get_session)):
    client = Client(client_name=body.client_name)

    if body.source_client_id:
        source = get_client_or_404(body.source_client_id, session)
        client.answers = dict(source.answers)
        client.image_paths = {}
        client.source_client_id = source.id
        session.add(client)
        session.commit()
        session.refresh(client)
        # copy image files on disk so edits to one don't affect the other
        present = [name for name in source.image_paths.values() if name]
        storage.copy_client_files(source.id, client.id, present)
        client.image_paths = dict(source.image_paths)
        session.add(client)
        session.commit()
        session.refresh(client)
    else:
        session.add(client)
        session.commit()
        session.refresh(client)

    return client


@router.get("/clients/{client_id}")
def get_client(client_id: str, session: Session = Depends(get_session)):
    return get_client_or_404(client_id, session)


class UpdateClientBody(BaseModel):
    client_name: Optional[str] = None
    answers: Optional[dict] = None  # merged into existing answers, not replaced


@router.patch("/clients/{client_id}")
def update_client(
    client_id: str, body: UpdateClientBody, session: Session = Depends(get_session)
):
    client = get_client_or_404(client_id, session)
    if body.client_name is not None:
        client.client_name = body.client_name
    if body.answers is not None:
        merged = dict(client.answers)
        merged.update(body.answers)
        client.answers = merged
    client.updated_at = _now()
    session.add(client)
    session.commit()
    session.refresh(client)
    return client


@router.delete("/clients/{client_id}")
def delete_client(client_id: str, session: Session = Depends(get_session)):
    client = get_client_or_404(client_id, session)
    storage.delete_client_dir(client_id)
    session.delete(client)
    session.commit()
    return {"deleted": True}


class DuplicateBody(BaseModel):
    new_client_name: str


@router.post("/clients/{client_id}/duplicate")
def duplicate_client(
    client_id: str, body: DuplicateBody, session: Session = Depends(get_session)
):
    source = get_client_or_404(client_id, session)
    new_client = Client(
        client_name=body.new_client_name,
        answers=dict(source.answers),
        source_client_id=source.id,
    )
    session.add(new_client)
    session.commit()
    session.refresh(new_client)

    present = [name for name in source.image_paths.values() if name]
    storage.copy_client_files(source.id, new_client.id, present)
    new_client.image_paths = dict(source.image_paths)
    session.add(new_client)
    session.commit()
    session.refresh(new_client)
    return new_client


class SaveAsTemplateBody(BaseModel):
    template_name: str


@router.post("/clients/{client_id}/save-as-template")
def save_as_template(
    client_id: str, body: SaveAsTemplateBody, session: Session = Depends(get_session)
):
    """Snapshots the client's current answers+images into a *new* template
    record, leaving the original client untouched -- saving a template is
    about reuse later, not converting the client you're working on."""
    source = get_client_or_404(client_id, session)
    template = Client(
        client_name=source.client_name,
        template_name=body.template_name,
        is_template=True,
        answers=dict(source.answers),
        source_client_id=source.id,
    )
    session.add(template)
    session.commit()
    session.refresh(template)

    present = [name for name in source.image_paths.values() if name]
    storage.copy_client_files(source.id, template.id, present)
    template.image_paths = dict(source.image_paths)
    session.add(template)
    session.commit()
    session.refresh(template)
    return template


@router.post("/clients/{client_id}/images/{image_key}")
async def upload_image(
    client_id: str,
    image_key: str,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    if image_key not in IMAGE_KEYS:
        raise HTTPException(status_code=400, detail=f"Unknown image field '{image_key}'")
    client = get_client_or_404(client_id, session)

    suffix = Path(file.filename or "").suffix or ".jpg"
    stored_name = f"{image_key}{suffix}"
    data = await file.read()
    storage.save_upload_bytes(client_id, stored_name, data)

    paths = dict(client.image_paths)
    paths[image_key] = stored_name
    client.image_paths = paths
    client.updated_at = _now()
    session.add(client)
    session.commit()
    session.refresh(client)
    return client


@router.get("/clients/{client_id}/images/{image_key}")
def get_image(client_id: str, image_key: str, session: Session = Depends(get_session)):
    client = get_client_or_404(client_id, session)
    filename = client.image_paths.get(image_key)
    if not filename:
        raise HTTPException(status_code=404, detail="No image uploaded for this field")
    path = storage.resolve_image_path(client_id, filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Image file missing on disk")
    media_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type)


@router.post("/clients/{client_id}/generate")
def generate(client_id: str, session: Session = Depends(get_session)):
    client = get_client_or_404(client_id, session)

    missing = [k for k in REQUIRED_IMAGE_KEYS if not client.image_paths.get(k)]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required mood board images: {', '.join(missing)}",
        )

    with open(MANIFEST_PATH) as f:
        fields = json.load(f)["fields"]

    from pptx import Presentation

    template_path = Path(__file__).resolve().parent.parent.parent / "assets" / "Brand Guide Template.pptx"
    prs = Presentation(str(template_path))

    def img_path(key: str):
        name = client.image_paths.get(key)
        return str(storage.resolve_image_path(client_id, name)) if name else None

    warnings: list[str] = []
    warnings += engine.apply_answers(prs, fields, client.answers)
    warnings += engine.recolor_swatches(prs, fields, client.answers)
    warnings += engine.place_cover_image(prs, 1, img_path("cover_image"))
    warnings += engine.place_mood_board_images(
        prs, 13, img_path("slide13_image1"), img_path("slide13_image2")
    )
    warnings += engine.place_mood_board_images(
        prs, 14, img_path("slide14_image1"), img_path("slide14_image2")
    )
    warnings += engine.delete_slides(prs, {9, 12})

    out_name = f"Brand Guide Template - {engine.sanitize_filename(client.client_name)}.pptx"
    out_path = storage.client_dir(client_id) / out_name
    prs.save(str(out_path))

    client.last_generated_filename = out_name
    client.status = "generated"
    client.updated_at = _now()
    session.add(client)
    session.commit()

    return {"filename": out_name, "warnings": warnings}


@router.get("/clients/{client_id}/download")
def download(client_id: str, session: Session = Depends(get_session)):
    client = get_client_or_404(client_id, session)
    if not client.last_generated_filename:
        raise HTTPException(status_code=404, detail="This client has no generated file yet")
    path = storage.resolve_image_path(client_id, client.last_generated_filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Generated file missing on disk")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=client.last_generated_filename,
    )
