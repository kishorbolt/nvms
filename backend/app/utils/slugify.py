"""Slug generation utility for SEO-friendly notice and category identifiers."""

import re
import uuid


def slugify(text: str, max_length: int = 80) -> str:
    """Convert text into a clean lowercase URL slug."""
    normalized = text.lower().strip()
    normalized = re.sub(r"[^a-z0-9\s-]", "", normalized)
    normalized = re.sub(r"[\s_-]+", "-", normalized).strip("-")
    if not normalized:
        normalized = "notice"
    return normalized[:max_length].rstrip("-")


def generate_unique_slug(title: str, suffix_length: int = 6) -> str:
    """Create a unique slug from a notice title with a short random suffix."""
    base = slugify(title, max_length=240)
    suffix = uuid.uuid4().hex[:suffix_length]
    return f"{base}-{suffix}"
