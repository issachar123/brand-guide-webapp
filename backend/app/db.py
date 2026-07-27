"""
SQLite persistence, via SQLModel. Deliberately "lightweight database" as
the user asked for -- a single file (storage/db.sqlite3), no server to
run, trivial to inspect or back up.

Storage location defaults to backend/storage/ for local development, but
can be overridden with the STORAGE_DIR environment variable -- important
for hosts like Render where the app's own folder is wiped on every
deploy, so the database and uploaded files need to live on a separate
persistent disk mounted at a fixed path (see the deployment guide).
"""
import os
from pathlib import Path
from sqlmodel import SQLModel, Session, create_engine

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = Path(os.environ.get("STORAGE_DIR", str(BASE_DIR / "storage")))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = STORAGE_DIR / "db.sqlite3"
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})


def init_db():
    # Imported here (not at module top) so all SQLModel table classes are
    # registered on SQLModel.metadata before create_all runs.
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
