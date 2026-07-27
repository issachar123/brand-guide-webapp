"""
Database model for a "Client" -- one row per brand guide in progress,
completed, or saved as a reusable template. Templates are just clients
with is_template=True; duplicating a client and "starting a new brand
guide from a previous client" are the same operation under the hood
(see routers/clients.py: duplicate_client).
"""
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Column, JSON
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class Client(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)

    client_name: str = ""
    status: str = "draft"  # "draft" | "generated"

    is_template: bool = False
    template_name: Optional[str] = None
    source_client_id: Optional[str] = None

    # field_id -> answer text, for every manifest field the user has filled in,
    # plus two DB-only synthetic ids that never go into the .pptx:
    # "internal_notes" (Client Information step) and "competitor_notes"
    # (Competitors step) -- populate_template.py just ignores keys that
    # don't match one of its manifest field ids, so these can live in the
    # same dict without any special-casing.
    answers: dict = Field(default_factory=dict, sa_column=Column(JSON))

    # image_key -> stored filename (relative to storage/<client_id>/), or
    # None if that image hasn't been uploaded yet. image_key is one of:
    # cover_image, slide13_image1, slide13_image2, slide14_image1, slide14_image2
    image_paths: dict = Field(default_factory=dict, sa_column=Column(JSON))

    last_generated_filename: Optional[str] = None

    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


IMAGE_KEYS = (
    "cover_image",
    "slide13_image1",
    "slide13_image2",
    "slide14_image1",
    "slide14_image2",
)

REQUIRED_IMAGE_KEYS = (
    "slide13_image1",
    "slide13_image2",
    "slide14_image1",
    "slide14_image2",
)
