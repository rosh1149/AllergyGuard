"""Image loading, validation and quality checks."""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field

from PIL import Image, ImageFilter, ImageOps, ImageStat, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
# A phone photo is 12-50 megapixels. Anything larger is refused before it is decoded, so a small
# compressed file cannot expand into gigabytes of memory (a "decompression bomb").
MAX_PIXELS = 60_000_000
MIN_SIDE = 300
BLUR_THRESHOLD = 60.0  # variance of the edge image; lower = blurrier
DARK_THRESHOLD = 70  # 99th-percentile brightness below this = too dark
MIN_CONTRAST = 80  # spread between 1st and 99th percentile brightness
GLARE_RATIO_THRESHOLD = 0.22  # fraction of near-saturated pixels (> 248)


class ImageError(ValueError):
    pass


@dataclass
class LoadedImage:
    image: Image.Image  # RGB, EXIF orientation applied
    format: str
    width: int
    height: int
    sharpness: float
    brightness: float
    issues: list[str] = field(default_factory=list)
    image_id: str = ""
    sha256: str = ""
    phash: str = ""
    index: int = 0
    contrast: float = 0.0
    glare_ratio: float = 0.0
    is_duplicate: bool = False
    duplicate_of_index: int | None = None
    near_duplicate_of_index: int | None = None
    quality_status: str = "good"


def _percentiles(gray: Image.Image, *pcts: int) -> list[int]:
    hist = gray.histogram()
    total = sum(hist)
    out = []
    for pct in pcts:
        target, running = total * pct / 100, 0
        for value, count in enumerate(hist):
            running += count
            if running >= target:
                out.append(value)
                break
    return out


def _compute_dhash(gray: Image.Image) -> str:
    """Compute a 64-bit perceptual difference hash (dhash) as a 16-char hex string."""
    small = gray.resize((9, 8), Image.Resampling.BILINEAR)
    px = list(getattr(small, "get_flattened_data", small.getdata)())
    bits = 0
    for row in range(8):
        base = row * 9
        for col in range(8):
            if px[base + col] > px[base + col + 1]:
                bits = (bits << 1) | 1
            else:
                bits <<= 1
    return f"{bits:016x}"


def _hamming_hex(a: str, b: str) -> int:
    if not a or not b or len(a) != len(b):
        return 64
    return (int(a, 16) ^ int(b, 16)).bit_count()


def load_image(data: bytes, max_bytes: int, index: int = 0) -> LoadedImage:
    if not data:
        raise ImageError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise ImageError(f"The image is larger than {max_bytes // (1024 * 1024)} MB.")
    sha256 = hashlib.sha256(data).hexdigest()
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        fmt = img.format or ""
        if img.width * img.height > MAX_PIXELS:  # checked before decoding: a small file can unpack huge
            raise ImageError(f"The image is too large ({img.width}x{img.height} pixels).")
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise ImageError("The file is not a readable image.") from e
    if fmt not in ALLOWED_FORMATS:
        raise ImageError("Only JPEG, PNG and WebP images are supported.")

    gray = img.convert("L")
    sample = gray.copy()
    sample.thumbnail((1000, 1000))
    edges = sample.filter(ImageFilter.FIND_EDGES)
    # FIND_EDGES marks the image border; crop it so it doesn't count as detail.
    edges = edges.crop((2, 2, edges.width - 2, edges.height - 2))
    sharpness = ImageStat.Stat(edges).var[0]
    brightness = ImageStat.Stat(sample).mean[0]
    dark_end, light_end = _percentiles(sample, 1, 99)
    contrast = float(light_end - dark_end)
    hist = sample.histogram()
    total_px = max(1, sum(hist))
    glare_ratio = sum(hist[249:]) / total_px

    issues = []
    if min(img.size) < MIN_SIDE:
        issues.append("The image resolution is low.")
    if sharpness < BLUR_THRESHOLD:
        issues.append("The image looks blurry.")
    if light_end < DARK_THRESHOLD:
        issues.append("The image is very dark.")
    elif contrast < MIN_CONTRAST:
        issues.append("The image has very low contrast (overexposed or washed out).")
    if glare_ratio > 0.85 and brightness > 245 and sharpness < BLUR_THRESHOLD:
        issues.append("Bright glare or reflection may hide part of the label.")
    quality_status = "poor" if len(issues) >= 2 or sharpness < (BLUR_THRESHOLD * 0.5) else ("fair" if issues else "good")
    phash = _compute_dhash(gray)
    return LoadedImage(
        img,
        fmt,
        img.width,
        img.height,
        round(sharpness, 1),
        round(brightness, 1),
        issues,
        image_id=f"img_{index}_{sha256[:12]}",
        sha256=sha256,
        phash=phash,
        index=index,
        contrast=round(contrast, 1),
        glare_ratio=round(glare_ratio, 3),
        quality_status=quality_status,
    )


def deduplicate_loaded_images(images: list[LoadedImage]) -> tuple[list[LoadedImage], list[str]]:
    """Mark exact (SHA-256) and near-duplicate (perceptual dhash) images so they are not double-counted."""
    seen: dict[str, int] = {}
    seen_phashes: list[tuple[int, str, float]] = []
    unique: list[LoadedImage] = []
    notes: list[str] = []
    for i, img in enumerate(images):
        if not img.image_id:
            img.image_id = f"img_{i}"
        img.index = i
        digest = img.sha256
        if digest and digest in seen:
            first = seen[digest]
            img.is_duplicate = True
            img.duplicate_of_index = first
            notes.append(f"Photo {i + 1} is identical to photo {first + 1} and was skipped to avoid duplicate evidence.")
            continue
        near_dup_of = None
        if img.phash and img.sharpness >= 10.0:
            for prev_idx, prev_phash, prev_sharp in seen_phashes:
                if prev_sharp >= 10.0 and _hamming_hex(img.phash, prev_phash) <= 2:
                    near_dup_of = prev_idx
                    break
        if near_dup_of is not None:
            img.is_duplicate = True
            img.duplicate_of_index = near_dup_of
            img.near_duplicate_of_index = near_dup_of
            notes.append(
                f"Photo {i + 1} appears to be a near-duplicate of photo {near_dup_of + 1} and was skipped to avoid duplicate evidence."
            )
            continue
        if digest:
            seen[digest] = i
        if img.phash:
            seen_phashes.append((i, img.phash, img.sharpness))
        unique.append(img)
    return unique, notes


def estimate_skew(gray: Image.Image, max_angle: float = 8.0, step: float = 0.5) -> float:
    """Text-line angle in degrees, by maximising the variance of row sums of dark pixels (projection
    profile) over small rotations of a downscaled copy. 0 when no clear text lines are found."""
    import numpy as np

    small = gray.copy()
    small.thumbnail((600, 600))
    ink = (np.asarray(ImageOps.autocontrast(small)) < 128).astype(np.uint8)
    if ink.mean() < 0.005:
        return 0.0
    base = Image.fromarray(ink * 255)
    best_angle, best_score = 0.0, -1.0
    angle = -max_angle
    while angle <= max_angle + 1e-9:
        rows = np.asarray(base.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=0)).sum(axis=1)
        score = float(rows.astype(np.float64).var())
        if score > best_score:
            best_angle, best_score = angle, score
        angle += step
    return round(best_angle, 2)


def prepare_for_ocr(img: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(img)
    # Straighten slightly tilted photos: Tesseract misreads letters on skewed lines (Stage 3 OCR
    # evaluation: 4 degrees of tilt turned "INGREDIENTS" into "{NGREDIENTS" and "egg" into "299").
    angle = estimate_skew(gray)
    if abs(angle) >= 0.5:
        gray = gray.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=255)
    # Tesseract works best with text around 30px tall; upscale small images.
    if max(gray.size) < 1800:
        factor = 1800 / max(gray.size)
        gray = gray.resize((int(gray.width * factor), int(gray.height * factor)), Image.Resampling.LANCZOS)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    # Light unsharp mask sharpens small-print label text without binarization artifacts.
    return gray.filter(ImageFilter.UnsharpMask(radius=1.2, percent=120, threshold=3))


def to_jpeg_bytes(img: Image.Image, max_side: int = 1568) -> bytes:
    copy = img.copy()
    copy.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    copy.save(buf, format="JPEG", quality=88)
    return buf.getvalue()
