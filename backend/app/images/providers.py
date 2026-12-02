"""Image provider abstractions (Openverse & Wikimedia Commons) with mandatory license checks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import httpx

ALLOWED_LICENSE_TOKENS = ("cc0", "pdm", "public domain", "cc-by", "cc by", "by-sa", "cc-by-sa")
REJECTED_LICENSE_TOKENS = ("nc", "nd", "all rights reserved", "copyright", "unknown", "fair use")


def is_compatible_license(license_name: str) -> bool:
    low = (license_name or "").strip().lower()
    if not low:
        return False
    if any(bad in low for bad in REJECTED_LICENSE_TOKENS):
        return False
    return any(ok in low for ok in ALLOWED_LICENSE_TOKENS) or low in ("by", "by-sa")


@dataclass(frozen=True)
class ImageCandidate:
    provider: str
    image_url: str
    thumbnail_url: str
    source_page_url: str
    title: str
    creator: str
    license_name: str
    license_url: str
    license_version: str
    attribution: str
    width: int = 0
    height: int = 0
    image_type: str = "photo"
    description: str = ""


class IngredientImageProvider(Protocol):
    name: str

    def search(self, query: str, timeout: float = 10.0) -> list[ImageCandidate]: ...


class OpenverseProvider:
    name = "openverse"
    BASE_URL = "https://api.openverse.org/v1/images/"

    def search(self, query: str, timeout: float = 10.0) -> list[ImageCandidate]:
        params = {
            "q": query,
            "license_type": "commercial,modification",
            "mature": "false",
            "page_size": 8,
        }
        headers = {"User-Agent": "AllergyGuard/1.0 (food allergy safety app)"}
        with httpx.Client(timeout=timeout, headers=headers) as client:
            resp = client.get(self.BASE_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        out: list[ImageCandidate] = []
        for item in data.get("results", []):
            lic = str(item.get("license") or "")
            lic_ver = str(item.get("license_version") or "")
            title = str(item.get("title") or "")
            creator = str(item.get("creator") or "")
            url = str(item.get("url") or "")
            if not url:
                continue
            cat = str(item.get("category") or "")
            img_type = "illustration" if cat == "illustration" else "photo"
            out.append(
                ImageCandidate(
                    provider=self.name,
                    image_url=url,
                    thumbnail_url=str(item.get("thumbnail") or url),
                    source_page_url=str(item.get("foreign_landing_url") or url),
                    title=title,
                    creator=creator,
                    license_name=f"CC {lic.upper()} {lic_ver}".strip() if lic else "",
                    license_url=str(item.get("license_url") or ""),
                    license_version=lic_ver,
                    attribution=str(item.get("attribution") or f"{title} by {creator or 'Unknown'} ({lic.upper()})"),
                    width=int(item.get("width") or 0),
                    height=int(item.get("height") or 0),
                    image_type=img_type,
                )
            )
        return out


class WikimediaCommonsProvider:
    name = "wikimedia"
    BASE_URL = "https://commons.wikimedia.org/w/api.php"

    def search(self, query: str, timeout: float = 10.0) -> list[ImageCandidate]:
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": query,
            "gsrlimit": 8,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
        }
        headers = {"User-Agent": "AllergyGuard/1.0 (food allergy safety app)"}
        with httpx.Client(timeout=timeout, headers=headers) as client:
            resp = client.get(self.BASE_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        pages = data.get("query", {}).get("pages", {})
        out: list[ImageCandidate] = []
        for page in pages.values():
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            mime = str(info.get("mime") or "")
            if mime not in ("image/jpeg", "image/png", "image/webp"):
                continue
            meta = info.get("extmetadata") or {}
            lic_name = str((meta.get("LicenseShortName") or {}).get("value") or "")
            lic_url = str((meta.get("LicenseUrl") or {}).get("value") or "")
            creator = str((meta.get("Artist") or {}).get("value") or "")
            desc = str((meta.get("ImageDescription") or {}).get("value") or "")
            title = str(page.get("title") or "").replace("File:", "")
            url = str(info.get("url") or "")
            if not url:
                continue
            out.append(
                ImageCandidate(
                    provider=self.name,
                    image_url=url,
                    thumbnail_url=url,
                    source_page_url=str(info.get("descriptionurl") or url),
                    title=title,
                    creator=creator[:200],
                    license_name=lic_name,
                    license_url=lic_url,
                    license_version="",
                    attribution=f"{title} ({lic_name})",
                    width=int(info.get("width") or 0),
                    height=int(info.get("height") or 0),
                    image_type="illustration" if "illustration" in (title + desc).lower() else "photo",
                    description=desc[:400],
                )
            )
        return out


PROVIDERS: dict[str, IngredientImageProvider] = {
    "openverse": OpenverseProvider(),
    "wikimedia": WikimediaCommonsProvider(),
}
