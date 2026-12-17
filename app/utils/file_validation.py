"""Input validation for image and ZIP uploads."""

import io
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass
class ExtractedImage:
    filename: str
    content: bytes


def sanitize_filename(filename: str) -> str:
    """Strip directory components and reject empty names."""
    clean = Path(filename or "upload").name
    if not clean or clean in {".", ".."}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename",
        )
    return clean


def validate_image_bytes(
    filename: str,
    content: bytes,
    max_bytes: int,
) -> str:
    """Validate image extension, size, and actual image header via Pillow."""
    clean_name = sanitize_filename(filename)
    ext = Path(clean_name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image extension '{ext}'. Allowed: {sorted(ALLOWED_IMAGE_EXTENSIONS)}",
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Uploaded file '{clean_name}' is empty",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File '{clean_name}' exceeds max upload size ({max_bytes // (1024 * 1024)} MB)",
        )
    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File '{clean_name}' is not a valid image",
        ) from exc

    return clean_name


def extract_images_from_zip(
    zip_bytes: bytes,
    max_zip_bytes: int,
    max_files: int,
    max_uncompressed_bytes: int,
    max_single_image_bytes: int,
) -> Tuple[List[ExtractedImage], List[str]]:
    """Safely extract valid images from a ZIP archive with ZIP-bomb & traversal guards."""
    if not zip_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded ZIP archive is empty",
        )
    if len(zip_bytes) > max_zip_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="ZIP archive exceeds maximum allowed upload size",
        )

    extracted: List[ExtractedImage] = []
    skipped: List[str] = []
    total_uncompressed = 0

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            members = [m for m in zf.infolist() if not m.is_dir()]
            if len(members) > max_files:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"ZIP contains {len(members)} files; maximum allowed is {max_files}",
                )

            for member in members:
                # Guard against path traversal
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    skipped.append(f"{member.filename} (unsafe path)")
                    continue

                clean_name = member_path.name
                if not clean_name or clean_name.startswith("."):
                    continue

                ext = Path(clean_name).suffix.lower()
                if ext not in ALLOWED_IMAGE_EXTENSIONS:
                    skipped.append(f"{clean_name} (unsupported extension)")
                    continue

                total_uncompressed += member.file_size
                if total_uncompressed > max_uncompressed_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="ZIP uncompressed size exceeds safety limit",
                    )

                data = zf.read(member.filename)
                if len(data) > max_single_image_bytes:
                    skipped.append(f"{clean_name} (exceeds per-image limit)")
                    continue

                try:
                    with Image.open(io.BytesIO(data)) as img:
                        img.verify()
                    extracted.append(ExtractedImage(filename=clean_name, content=data))
                except (UnidentifiedImageError, OSError, ValueError):
                    skipped.append(f"{clean_name} (corrupt or invalid image)")
    except zipfile.BadZipFile as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted ZIP archive",
        ) from exc

    return extracted, skipped
