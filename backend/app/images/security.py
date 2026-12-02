"""Security validation for external image downloads (SSRF guard, Pillow decode/re-encode, safe paths)."""

from __future__ import annotations

import io
import ipaddress
import socket
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_RASTER_FORMATS = {"PNG", "JPEG", "WEBP"}
MAX_PIXELS = 25_000_000
MIN_SIDE = 64


class ImageSecurityError(ValueError):
    pass


def validate_external_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ImageSecurityError("Only HTTPS URLs with a valid hostname are permitted.")
    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1") or host.endswith(".local") or host.endswith(".internal"):
        raise ImageSecurityError("Internal or loopback host rejected.")
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ImageSecurityError(f"DNS resolution failed for {host}.") from exc
    for info in infos:
        ip_str = info[4][0]
        ip = ipaddress.ip_address(ip_str)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ImageSecurityError(f"Blocked non-public IP address for {host}.")


@dataclass(frozen=True)
class ValidatedImage:
    filename: str
    mime_type: str
    width: int
    height: int
    data: bytes


def validate_and_reencode_bytes(raw: bytes, *, max_bytes: int) -> ValidatedImage:
    if not raw:
        raise ImageSecurityError("Image payload is empty.")
    if len(raw) > max_bytes:
        raise ImageSecurityError(f"Image exceeds max size ({max_bytes} bytes).")

    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
        img = Image.open(io.BytesIO(raw))
        fmt = (img.format or "").upper()
        if fmt not in ALLOWED_RASTER_FORMATS:
            raise ImageSecurityError(f"Unsupported image format: {fmt or 'unknown'}.")
        if img.width * img.height > MAX_PIXELS:
            raise ImageSecurityError("Image dimensions exceed safety limit.")
        if min(img.width, img.height) < MIN_SIDE:
            raise ImageSecurityError("Image resolution too small.")
        img = ImageOps.exif_transpose(img)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ImageSecurityError("Could not read this image. Please use a clear PNG, JPEG, or WebP file.") from exc

    # Re-encode cleanly to strip any metadata/EXIF/polyglot payloads
    out_buf = io.BytesIO()
    if fmt == "PNG" or img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        img.save(out_buf, format="WEBP", quality=85)
        ext, mime = "webp", "image/webp"
    else:
        img = img.convert("RGB")
        img.save(out_buf, format="WEBP", quality=85)
        ext, mime = "webp", "image/webp"

    safe_name = f"{uuid.uuid4().hex}.{ext}"
    return ValidatedImage(
        filename=safe_name,
        mime_type=mime,
        width=img.width,
        height=img.height,
        data=out_buf.getvalue(),
    )


def download_and_validate_image(
    url: str,
    *,
    storage_dir: Path,
    timeout: float = 10.0,
    max_bytes: int = 5 * 1024 * 1024,
) -> ValidatedImage:
    validate_external_url(url)
    headers = {"User-Agent": "AllergyGuard/1.0 (food allergy safety app)"}
    with httpx.Client(timeout=timeout, follow_redirects=False, headers=headers) as client:
        current_url = url
        for _ in range(4):
            validate_external_url(current_url)
            with client.stream("GET", current_url) as resp:
                if resp.status_code in (301, 302, 303, 307, 308):
                    loc = resp.headers.get("location")
                    if not loc:
                        raise ImageSecurityError("Redirect without location.")
                    current_url = str(resp.url.join(loc))
                    continue
                if resp.status_code != 200:
                    raise ImageSecurityError(f"HTTP {resp.status_code} downloading image.")
                ctype = (resp.headers.get("content-type") or "").lower()
                if not ctype.startswith("image/") or "svg" in ctype:
                    raise ImageSecurityError(f"Invalid content-type: {ctype}")
                chunks: list[bytes] = []
                total = 0
                for chunk in resp.iter_bytes(65536):
                    total += len(chunk)
                    if total > max_bytes:
                        raise ImageSecurityError("Downloaded image exceeded max size.")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                break
        else:
            raise ImageSecurityError("Too many redirects.")

    validated = validate_and_reencode_bytes(raw, max_bytes=max_bytes)
    storage_dir.mkdir(parents=True, exist_ok=True)
    target = (storage_dir / validated.filename).resolve()
    if target.parent != storage_dir.resolve():
        raise ImageSecurityError("Path traversal blocked.")
    target.write_bytes(validated.data)
    return validated
