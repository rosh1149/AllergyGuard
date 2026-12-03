"""Barcode detection (EAN/UPC/GTIN) from product photos with provenance."""

from __future__ import annotations

import re
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class BarcodeObservation:
    code: str
    format: str
    valid_check_digit: bool
    image_id: str
    image_index: int
    raw_text: str
    status: str  # "valid" | "invalid_check_digit" | "unreadable"
    position: str = ""
    decoder: str = "zxingcpp"


@dataclass(frozen=True)
class BarcodeScanResult:
    observations: tuple[BarcodeObservation, ...] = ()
    valid_codes: tuple[str, ...] = ()
    invalid_codes: tuple[str, ...] = ()
    available: bool = True
    error: str | None = None


def valid_gtin(code: str) -> bool:
    """EAN-8, UPC-A (12), EAN-13 or GTIN-14 with a correct check digit.

    Note: a valid check digit verifies structural GTIN validity, not product identity.
    """
    if not re.fullmatch(r"\d{8}|\d{12,14}", code):
        return False
    digits = [int(d) for d in code]
    body, check = digits[:-1], digits[-1]
    total = sum(d * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def normalize_barcode(code: str) -> str | None:
    code = re.sub(r"\D", "", code or "")
    return code if valid_gtin(code) else None


def _decode_with_zxing(zxingcpp, img: Image.Image) -> list:
    results = list(zxingcpp.read_barcodes(img))
    if results:
        return results
    # Retry 90 and 270 degree rotations for sideways/vertical barcodes
    for angle in (90, 270):
        rotated = img.rotate(angle, expand=True)
        results = list(zxingcpp.read_barcodes(rotated))
        if results:
            return results
    return []


def scan_image_barcodes(
    img: Image.Image,
    image_id: str = "",
    image_index: int = 0,
) -> BarcodeScanResult:
    try:
        import zxingcpp
    except ImportError:
        return BarcodeScanResult(available=False, error="zxingcpp is not installed")

    try:
        raw_results = _decode_with_zxing(zxingcpp, img)
    except Exception as exc:
        return BarcodeScanResult(available=False, error=type(exc).__name__)

    observations: list[BarcodeObservation] = []
    valid_codes: list[str] = []
    invalid_codes: list[str] = []

    for res in raw_results:
        raw_text = (getattr(res, "text", "") or "").strip()
        fmt = str(getattr(res, "format", "") or "")
        pos = str(getattr(res, "position", "") or "")
        digits = re.sub(r"\D", "", raw_text)
        if not digits:
            observations.append(
                BarcodeObservation(
                    code="",
                    format=fmt,
                    valid_check_digit=False,
                    image_id=image_id,
                    image_index=image_index,
                    raw_text=raw_text,
                    status="unreadable",
                    position=pos,
                )
            )
            continue

        is_valid = valid_gtin(digits)
        observations.append(
            BarcodeObservation(
                code=digits,
                format=fmt,
                valid_check_digit=is_valid,
                image_id=image_id,
                image_index=image_index,
                raw_text=raw_text,
                status="valid" if is_valid else "invalid_check_digit",
                position=pos,
            )
        )
        if is_valid and digits not in valid_codes:
            valid_codes.append(digits)
        elif not is_valid and digits not in invalid_codes:
            invalid_codes.append(digits)

    return BarcodeScanResult(
        observations=tuple(observations),
        valid_codes=tuple(valid_codes),
        invalid_codes=tuple(invalid_codes),
        available=True,
    )


def read_barcodes(img: Image.Image) -> list[str]:
    return list(scan_image_barcodes(img).valid_codes)
