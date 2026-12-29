"""Media storage abstraction supporting local filesystem and future cloud providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Optional, Tuple
import uuid

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings
from app.core.exceptions import ValidationError
from app.models.media import MediaType


ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

ALLOWED_PDF_EXTENSIONS = {".pdf"}
ALLOWED_PDF_MIME_TYPES = {"application/pdf"}


@dataclass
class StoredFileResult:
    """Metadata returned after persisting a validated file in storage."""

    original_filename: str
    stored_filename: str
    mime_type: str
    file_size: int
    media_type: MediaType
    storage_provider: str
    storage_key: str
    public_url: str
    width: Optional[int] = None
    height: Optional[int] = None


class BaseStorageProvider(ABC):
    """Abstract storage interface so local and cloud backends are interchangeable."""

    provider_name: str

    @abstractmethod
    def save_bytes(
        self,
        content: bytes,
        subdir: str,
        stored_filename: str,
    ) -> Tuple[str, str]:
        """Persist bytes and return (storage_key, public_url)."""

    @abstractmethod
    def delete_file(self, storage_key: str) -> None:
        """Delete a stored object safely if it exists."""


class LocalStorageProvider(BaseStorageProvider):
    """Local filesystem storage provider with strict path-traversal protection."""

    provider_name = "local"

    def __init__(self, base_upload_dir: Path) -> None:
        self.base_dir = base_upload_dir.resolve()
        (self.base_dir / "images").mkdir(parents=True, exist_ok=True)
        (self.base_dir / "pdfs").mkdir(parents=True, exist_ok=True)

    def _safe_resolve(self, relative_key: str) -> Path:
        cleaned = relative_key.replace("\\", "/").lstrip("/")
        if ".." in Path(cleaned).parts:
            raise ValidationError("Invalid file path detected")
        target = (self.base_dir / cleaned).resolve()
        if not target.is_relative_to(self.base_dir):
            raise ValidationError("Path traversal attempt blocked")
        return target

    def save_bytes(
        self,
        content: bytes,
        subdir: str,
        stored_filename: str,
    ) -> Tuple[str, str]:
        if subdir not in {"images", "pdfs"}:
            raise ValidationError("Unsupported upload subdirectory")
        safe_name = Path(stored_filename).name
        storage_key = f"{subdir}/{safe_name}"
        target_path = self._safe_resolve(storage_key)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)
        public_url = f"/uploads/{storage_key}"
        return storage_key, public_url

    def delete_file(self, storage_key: str) -> None:
        try:
            target_path = self._safe_resolve(storage_key)
        except ValidationError:
            return
        if target_path.exists() and target_path.is_file():
            target_path.unlink()


class CloudinaryStorageProvider(BaseStorageProvider):
    """Placeholder adapter for future Cloudinary deployment."""

    provider_name = "cloudinary"

    def save_bytes(
        self,
        content: bytes,
        subdir: str,
        stored_filename: str,
    ) -> Tuple[str, str]:
        raise NotImplementedError(
            "Cloudinary provider is reserved for cloud deployment; configure credentials to enable."
        )

    def delete_file(self, storage_key: str) -> None:
        raise NotImplementedError(
            "Cloudinary provider is reserved for cloud deployment; configure credentials to enable."
        )


def get_storage_provider(provider_name: Optional[str] = None) -> BaseStorageProvider:
    """Return the configured storage provider instance without silent fallback."""
    settings = get_settings()
    selected = (provider_name if provider_name is not None else settings.STORAGE_PROVIDER).strip().lower()
    if selected == "local":
        return LocalStorageProvider(settings.upload_path)
    if selected == "cloudinary":
        return CloudinaryStorageProvider()
    raise ValueError(
        f"Unsupported STORAGE_PROVIDER '{selected}'. Allowed values: 'local', 'cloudinary'."
    )


@dataclass
class PreparedUploadBytes:
    """Validated metadata and bounded in-memory bytes read asynchronously from UploadFile."""

    raw_filename: str
    ext: str
    detected_type: MediaType
    content: bytes


async def read_and_precheck_upload(
    upload: UploadFile,
    expected_type: Optional[MediaType] = None,
) -> PreparedUploadBytes:
    """Perform extension/MIME checks and bounded chunked async read (no disk/DB I/O)."""
    settings = get_settings()
    if not upload.filename:
        raise ValidationError("Uploaded file must have a valid filename")

    raw_filename = Path(upload.filename).name
    ext = Path(raw_filename).suffix.lower()
    content_type = (upload.content_type or "").lower().split(";")[0].strip()

    if ext in ALLOWED_IMAGE_EXTENSIONS:
        detected_type = MediaType.IMAGE
    elif ext in ALLOWED_PDF_EXTENSIONS:
        detected_type = MediaType.PDF
    else:
        raise ValidationError(
            "Unsupported file extension. Allowed images: .jpg, .jpeg, .png, .webp; documents: .pdf"
        )

    if expected_type is not None and detected_type != expected_type:
        raise ValidationError(
            f"Invalid file type. Expected {expected_type.value}, received {detected_type.value}"
        )

    if detected_type == MediaType.IMAGE:
        max_bytes = settings.MAX_IMAGE_SIZE_MB * 1024 * 1024
        size_error = f"Image exceeds maximum allowed size of {settings.MAX_IMAGE_SIZE_MB} MB"
        if content_type and content_type not in ALLOWED_IMAGE_MIME_TYPES:
            raise ValidationError("Invalid image MIME type")
    else:
        max_bytes = settings.MAX_PDF_SIZE_MB * 1024 * 1024
        size_error = f"PDF exceeds maximum allowed size of {settings.MAX_PDF_SIZE_MB} MB"
        if content_type and content_type not in ALLOWED_PDF_MIME_TYPES:
            raise ValidationError("Invalid PDF MIME type")

    # Bounded chunked read prevents buffering oversized payloads into memory
    content = await _read_upload_bounded(
        upload=upload,
        max_bytes=max_bytes,
        chunk_size=settings.UPLOAD_READ_CHUNK_BYTES,
        error_message=size_error,
    )
    if len(content) == 0:
        raise ValidationError("Uploaded file is empty")

    return PreparedUploadBytes(
        raw_filename=raw_filename,
        ext=ext,
        detected_type=detected_type,
        content=content,
    )


def validate_and_persist_prepared(prepared: PreparedUploadBytes) -> StoredFileResult:
    """Synchronously verify binary content and write to storage (run off the event loop)."""
    content = prepared.content
    file_size = len(content)
    width: Optional[int] = None
    height: Optional[int] = None

    if prepared.detected_type == MediaType.IMAGE:
        try:
            with Image.open(BytesIO(content)) as img:
                img.verify()
            with Image.open(BytesIO(content)) as img_meta:
                width, height = img_meta.size
                image_format = (img_meta.format or "").upper()
                format_map = {
                    "JPEG": ("image/jpeg", ".jpg"),
                    "PNG": ("image/png", ".png"),
                    "WEBP": ("image/webp", ".webp"),
                }
                if image_format not in format_map:
                    raise ValidationError("Unsupported image binary format")
                canonical_mime, canonical_ext = format_map[image_format]
        except Image.DecompressionBombError as exc:
            raise ValidationError("Image dimensions exceed safe processing limits") from exc
        except (UnidentifiedImageError, OSError) as exc:
            raise ValidationError("Uploaded file is not a valid image") from exc

        subdir = "images"
    else:
        if not content.startswith(b"%PDF-"):
            raise ValidationError("Uploaded file does not have a valid PDF signature")

        canonical_mime = "application/pdf"
        canonical_ext = ".pdf"
        subdir = "pdfs"

    stored_filename = f"{uuid.uuid4().hex}{canonical_ext}"
    provider = get_storage_provider()
    storage_key, public_url = provider.save_bytes(content, subdir, stored_filename)

    return StoredFileResult(
        original_filename=prepared.raw_filename[:255],
        stored_filename=stored_filename,
        mime_type=canonical_mime,
        file_size=file_size,
        media_type=prepared.detected_type,
        storage_provider=provider.provider_name,
        storage_key=storage_key,
        public_url=public_url,
        width=width,
        height=height,
    )


async def _read_upload_bounded(
    upload: UploadFile,
    max_bytes: int,
    chunk_size: int,
    error_message: str,
) -> bytes:
    """Read an UploadFile in chunks, rejecting immediately if size exceeds max_bytes."""
    chunks = bytearray()
    total = 0
    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ValidationError(error_message)
        chunks.extend(chunk)
    return bytes(chunks)


async def validate_and_store_upload(
    upload: UploadFile,
    expected_type: Optional[MediaType] = None,
) -> StoredFileResult:
    """Validate extension, MIME type, bounded size, and binary signature before saving."""
    prepared = await read_and_precheck_upload(upload, expected_type=expected_type)
    return validate_and_persist_prepared(prepared)
