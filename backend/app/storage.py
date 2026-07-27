"""
Per-client file storage on local disk: storage/<client_id>/ holds
uploaded images and any generated .pptx files for that client. Kept
separate from the DB (which only stores filenames, not bytes) so large
binary files don't bloat the sqlite file.
"""
import shutil
from pathlib import Path

from app.db import STORAGE_DIR


def client_dir(client_id: str) -> Path:
    d = STORAGE_DIR / "clients" / client_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def delete_client_dir(client_id: str) -> None:
    d = STORAGE_DIR / "clients" / client_id
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)


def save_upload_bytes(client_id: str, filename: str, data: bytes) -> str:
    """Writes the bytes to storage/<client_id>/<filename> and returns the
    filename (what gets stored on the Client row's image_paths)."""
    path = client_dir(client_id) / filename
    with open(path, "wb") as f:
        f.write(data)
    return filename


def resolve_image_path(client_id: str, filename: str) -> Path:
    return client_dir(client_id) / filename


def copy_client_files(source_id: str, dest_id: str, filenames: list[str]) -> None:
    src_dir = client_dir(source_id)
    dst_dir = client_dir(dest_id)
    for name in filenames:
        src = src_dir / name
        if src.exists():
            shutil.copy2(src, dst_dir / name)
