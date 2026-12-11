"""OCR evaluation on a folder of label photos with manually checked reference text (Stage 3, point 21).

Folder layout:
    <dir>/manifest.json   {"description": ..., "cases": [{"image": "p01.jpg", "reference": "<ingredient statement
                           as printed>", "allergens": ["milk", ...], "conditions": ["glare", "curved"], "notes": ""}]}
    <dir>/<images>

Metrics per photo and per condition: character error rate (CER) and word error rate (WER) of the
ingredient statement the pipeline extracted, ingredient extraction precision/recall (as normalized
items), and downstream allergen agreement (allergens linked from the OCR text vs from the reference).

    python -m app.evaluation.ocr_eval --generate DIR    # synthesize a controlled set (not real photos)
    python -m app.evaluation.ocr_eval DIR [--report out.md]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from rapidfuzz.distance import Levenshtein

_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
)
FONT = next((p for p in _FONT_CANDIDATES if Path(p).exists()), _FONT_CANDIDATES[0])


def _norm(t: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9%(),:;. ]", " ", t.lower()).split())


def cer(ref: str, hyp: str) -> float:
    r, h = _norm(ref), _norm(hyp)
    return Levenshtein.distance(r, h) / max(1, len(r))


def wer(ref: str, hyp: str) -> float:
    r, h = _norm(ref).split(), _norm(hyp).split()
    return Levenshtein.distance(r, h) / max(1, len(r))


def confusions(ref: str, hyp: str) -> Counter:
    r, h = _norm(ref), _norm(hyp)
    out: Counter = Counter()
    for op in Levenshtein.editops(r, h):
        if op.tag == "replace":
            out[f"{r[op.src_pos]}→{h[op.dest_pos]}"] += 1
    return out


def _items(kb, text: str) -> set[str]:
    from app.engine.normalize import normalize_ingredients

    return {n.text for n in normalize_ingredients(kb, text) if n.counts and n.text}


def _allergens(kb, text: str, ocr: bool) -> set[str]:
    from app.engine.assess import resolution_out
    from app.engine.normalize import normalize_ingredients

    out: set[str] = set()
    for n in normalize_ingredients(kb, text, ocr=ocr):
        r = resolution_out(kb, "e", n)
        out |= set(r.allergens) | set(r.possible_allergens)
    return out


def evaluate_dir(d: Path) -> dict:
    from app.evaluation.seed_kb import build_kb
    from app.packaged.images import load_image
    from app.packaged.ocr import extract_ingredient_section, run_ocr

    kb = build_kb()
    manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    cases = manifest.get("cases") or []
    if not cases:
        raise ValueError(f"{d / 'manifest.json'} has no cases to evaluate.")
    rows, by_cond, conf = [], defaultdict(list), Counter()
    for idx, c in enumerate(cases, 1):
        img_path = d / c["image"]
        if not img_path.is_file():
            raise FileNotFoundError(f"Case {idx} references missing image: {img_path}")
        ref = (c.get("reference") or "").strip()
        if not ref:
            raise ValueError(f"Case {idx} ({c['image']}) is missing ground-truth 'reference' text.")
        img = load_image(img_path.read_bytes(), 20 * 1024 * 1024)
        t0 = time.perf_counter()
        ocr = run_ocr(img.image)
        section = extract_ingredient_section(ocr.text) if ocr.text else None
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        hyp = section.ingredients_text if section else ""
        ri, hi = _items(kb, ref), _items(kb, hyp)
        truth = set(c.get("allergens") if "allergens" in c and c["allergens"] is not None else _allergens(kb, ref, False))
        got = _allergens(kb, hyp, True)
        tp = len(truth & got)
        fn = len(truth - got)
        fp = len(got - truth)
        allergen_recall = round(tp / len(truth), 4) if truth else None
        allergen_precision = round(tp / len(got), 4) if got else (1.0 if not truth else 0.0)
        row = {"image": c["image"], "conditions": c.get("conditions", []), "ocr_confidence": round(ocr.confidence, 3),
               "heading_found": bool(section and section.found_heading), "image_issues": img.issues,
               "latency_ms": latency_ms,
               "is_real_photo": bool(c.get("is_real_photo", False)),
               "verified_by_human": bool(c.get("verified_by_human", False)),
               "cer": round(cer(ref, hyp), 4), "wer": round(wer(ref, hyp), 4),
               "item_precision": round(len(ri & hi) / len(hi), 4) if hi else 0.0,
               "item_recall": round(len(ri & hi) / len(ri), 4) if ri else 1.0,
               "allergen_precision": allergen_precision,
               "allergen_recall": allergen_recall,
               "false_negatives": fn,
               "false_positives": fp,
               "allergens_missed": sorted(truth - got), "allergens_extra": sorted(got - truth)}
        rows.append(row)
        conf += confusions(ref, hyp)
        for cond in row["conditions"] or ["none"]:
            by_cond[cond].append(row)

    def agg(rs):
        n = len(rs)
        with_allergens = [r["allergen_recall"] for r in rs if r["allergen_recall"] is not None]
        lats = sorted(r["latency_ms"] for r in rs)
        p95_lat = lats[min(len(lats) - 1, int(len(lats) * 0.95))] if lats else 0.0
        return {"photos": n,
                "real_photos": sum(1 for r in rs if r["is_real_photo"]),
                "verified_photos": sum(1 for r in rs if r["verified_by_human"]),
                "cer": round(sum(r["cer"] for r in rs) / n, 4), "wer": round(sum(r["wer"] for r in rs) / n, 4),
                "item_precision": round(sum(r["item_precision"] for r in rs) / n, 4),
                "item_recall": round(sum(r["item_recall"] for r in rs) / n, 4),
                "allergen_precision": round(sum(r["allergen_precision"] for r in rs) / n, 4),
                "allergen_recall": round(sum(with_allergens) / len(with_allergens), 4) if with_allergens else None,
                "false_negatives": sum(r["false_negatives"] for r in rs),
                "false_positives": sum(r["false_positives"] for r in rs),
                "mean_latency_ms": round(sum(lats) / n, 2),
                "p95_latency_ms": round(p95_lat, 2),
                "photos_missing_an_allergen": sum(1 for r in rs if r["allergens_missed"])}
    return {"description": manifest.get("description", ""), "overall": agg(rows),
            "by_condition": {k: agg(v) for k, v in sorted(by_cond.items())},
            "top_confusions": conf.most_common(10), "photos": rows}


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _dhash_hex(img_path: Path) -> str:
    """Compute a 64-bit difference hash for near-duplicate detection."""
    with Image.open(img_path) as im:
        gray = im.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
        px = list(gray.getdata())
    bits = 0
    for row in range(8):
        off = row * 9
        for col in range(8):
            if px[off + col] > px[off + col + 1]:
                bits |= 1 << (row * 8 + col)
    return f"{bits:016x}"


def validate_manifest(d: Path) -> dict:
    """Validate manifest schema, image files, provenance flags, and duplicate/near-duplicate hashes."""
    manifest_path = d / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = manifest.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"{manifest_path} must contain a non-empty 'cases' list.")

    errors: list[str] = []
    sha_seen: dict[str, str] = {}
    dhash_seen: dict[str, str] = {}
    exact_dups: list[tuple[str, str]] = []
    near_dups: list[tuple[str, str]] = []
    real_count = 0
    synthetic_count = 0
    verified_count = 0
    provisional_count = 0

    for idx, c in enumerate(cases, 1):
        img_name = c.get("image")
        if not img_name:
            errors.append(f"Case {idx}: missing 'image' field.")
            continue
        img_path = d / img_name
        if not img_path.is_file():
            errors.append(f"Case {idx} ({img_name}): file not found.")
            continue
        if not (c.get("reference") or "").strip():
            errors.append(f"Case {idx} ({img_name}): missing ground-truth 'reference' text.")

        is_real = bool(c.get("is_real_photo", False))
        if is_real:
            real_count += 1
        else:
            synthetic_count += 1
        if bool(c.get("verified_by_human", False)):
            verified_count += 1
        else:
            provisional_count += 1

        digest = hashlib.sha256(img_path.read_bytes()).hexdigest()
        if digest in sha_seen:
            exact_dups.append((sha_seen[digest], img_name))
        else:
            sha_seen[digest] = img_name

        dh = _dhash_hex(img_path)
        if dh in dhash_seen and dhash_seen[dh] != img_name:
            near_dups.append((dhash_seen[dh], img_name))
        else:
            dhash_seen[dh] = img_name

    return {
        "total_cases": len(cases),
        "real_photos": real_count,
        "synthetic_or_fixture": synthetic_count,
        "verified_by_human": verified_count,
        "provisional_or_unverified": provisional_count,
        "meets_50_real_target": real_count >= 50 and verified_count >= 50 and not errors,
        "exact_duplicates": exact_dups,
        "near_duplicates": near_dups,
        "errors": errors,
        "valid": len(errors) == 0 and len(exact_dups) == 0,
    }


def init_manifest(d: Path) -> Path:
    """Scan a folder of real label photos and create a starter manifest.json for ground-truth transcription."""
    manifest_path = d / "manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"{manifest_path} already exists; refusing to overwrite.")
    images = sorted(p.name for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    if not images:
        raise FileNotFoundError(f"No .jpg/.jpeg/.png/.webp images found in {d}")
    payload = {
        "description": "Real-world packaged food label photographs (fill in reference text and allergens before evaluating).",
        "cases": [
            {
                "image": name,
                "reference": "",
                "allergens": [],
                "conditions": [],
                "is_real_photo": True,
                "source_url": "",
                "product_id": "",
                "license": "",
                "provisional_annotation": True,
                "verified_by_human": False,
                "notes": "",
            }
            for name in images
        ],
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return manifest_path


# ---- a controlled generated set (clearly not real photos) ----

LABELS = [
    ("Wholegrain oat flakes (38%), wheat flour, sugar, palm oil, butter (milk), golden syrup, salt", ["gluten", "wheat", "milk"]),
    ("Sugar, cocoa butter, whole milk powder, cocoa mass, hazelnuts, emulsifier: soya lecithin", ["milk", "tree_nuts", "soy"]),
    ("Rice, sunflower oil, salt, paprika, onion powder, garlic powder", []),
    ("Chickpeas, tahini (sesame), lemon juice, garlic, olive oil, salt", ["sesame"]),
    ("Wheat flour, water, egg, rapeseed oil, salt, mustard seeds", ["gluten", "wheat", "eggs", "mustard"]),
]
CONDITIONS = {
    "clean": lambda im: im,
    "blur": lambda im: im.filter(ImageFilter.GaussianBlur(1.2)),
    "rotated": lambda im: im.rotate(4, expand=True, fillcolor="white"),
    "low_light": lambda im: ImageEnhance.Brightness(im).enhance(0.45),
    "jpeg": lambda im: _jpeg(im, 25),
}


def _jpeg(im, q):
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).convert("RGB")


def _wrap(text: str, width: int = 44) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def generate(d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(FONT, 28)
    cases = []
    for i, (text, allergens) in enumerate(LABELS, 1):
        lines = ["INGREDIENTS: " + _wrap(text)[0], *_wrap(text)[1:]]
        base = Image.new("RGB", (1100, 120 + 52 * len(lines)), "white")
        dr = ImageDraw.Draw(base)
        for j, line in enumerate(lines):
            dr.text((40, 40 + j * 52), line, fill="black", font=font)
        for cond, fn in CONDITIONS.items():
            name = f"label{i}_{cond}.png"
            fn(base).save(d / name)
            cases.append({"image": name, "reference": text, "allergens": allergens, "conditions": [cond],
                          "notes": "generated image, not a real photo"})
    (d / "manifest.json").write_text(json.dumps({"description": "Generated labels under controlled conditions "
                                                 "(not real photos).", "cases": cases}, indent=1))


def render(r: dict) -> str:
    o = r["overall"]
    al_rec = f"{o['allergen_recall']:.3f}" if o.get("allergen_recall") is not None else "n/a"
    lines = ["# OCR evaluation", "", r["description"], "",
             f"{o['photos']} photos ({o.get('real_photos', 0)} real, {o.get('verified_photos', 0)} human-verified): "
             f"mean CER {o['cer']:.3f}, mean WER {o['wer']:.3f}, "
             f"ingredient precision {o.get('item_precision', 0.0):.3f}, ingredient recall {o['item_recall']:.3f}, "
             f"allergen precision {o.get('allergen_precision', 0.0):.3f}, allergen recall {al_rec}, "
             f"FN {o.get('false_negatives', 0)}, FP {o.get('false_positives', 0)}, "
             f"mean latency {o.get('mean_latency_ms', 0.0):.1f} ms (P95 {o.get('p95_latency_ms', 0.0):.1f} ms), "
             f"{o['photos_missing_an_allergen']} photo(s) where an allergen was missed.", "",
             "| Condition | Photos | CER | WER | Ingredient precision | Ingredient recall | Allergen recall | Photos missing an allergen |",
             "|---|---|---|---|---|---|---|---|"]
    for k, v in r["by_condition"].items():
        c_rec = f"{v['allergen_recall']:.3f}" if v.get("allergen_recall") is not None else "n/a"
        lines.append(
            f"| {k} | {v['photos']} | {v['cer']:.3f} | {v['wer']:.3f} | "
            f"{v.get('item_precision', 0.0):.3f} | {v['item_recall']:.3f} | {c_rec} | {v['photos_missing_an_allergen']} |"
        )
    lines += ["", "Most frequent character confusions: " + (", ".join(f"{k} ({n})" for k, n in r["top_confusions"]) or "none"), ""]
    misses = [p for p in r["photos"] if p["allergens_missed"]]
    if misses:
        lines += ["Photos where an allergen was missed:", ""] + [
            f"- {p['image']} ({', '.join(p['conditions'])}): missed {', '.join(p['allergens_missed'])}; "
            f"OCR confidence {p['ocr_confidence']}" for p in misses]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--init-manifest", action="store_true", help="Scaffold manifest.json from real photos in dir")
    ap.add_argument("--validate", action="store_true", help="Validate manifest, provenance, and duplicate hashes")
    ap.add_argument("--report", type=Path)
    ap.add_argument("--json", type=Path, help="Optional path to write raw JSON metrics")
    a = ap.parse_args(argv)
    if a.generate:
        generate(a.dir)
        print(f"Generated a controlled set in {a.dir}")
        return 0
    if a.init_manifest:
        out = init_manifest(a.dir)
        print(f"Created starter manifest at {out}")
        return 0
    if a.validate:
        report = validate_manifest(a.dir)
        print(json.dumps(report, indent=2))
        return 0 if report["valid"] else 1
    r = evaluate_dir(a.dir)
    text = render(r)
    if a.report:
        a.report.write_text(text, encoding="utf-8")
    if a.json:
        a.json.write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
