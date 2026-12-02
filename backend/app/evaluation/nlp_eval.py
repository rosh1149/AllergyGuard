"""Evaluate AI/ML ingredient detection (NER + Normalization + Semantic Matching)
on a documented labeled dataset.

Reports Precision, Recall, F1, False Positives, False Negatives, and average latency.
Run: python -m app.evaluation.nlp_eval
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from app.engine.assess import assess
from app.engine.ner import extract_entities
from app.engine.types import AllergyProfile, AnalysisContext, EvidenceSource, Outcome, SourceType
from app.evaluation.seed_kb import build_kb


@dataclass(frozen=True)
class LabeledCase:
    case_id: str
    text: str
    allergens: tuple[str, ...]
    expected_present: tuple[str, ...]
    expected_entities: tuple[str, ...]
    ocr: bool = False


DATASET: list[LabeledCase] = [
    LabeledCase("exact_milk_wheat", "wheat flour, skim milk powder, sugar", ("milk", "gluten"), ("milk", "gluten"), ("wheat flour", "skim milk powder", "sugar")),
    LabeledCase("ocr_casein_whey", "caseln, whey powcler, salt", ("milk",), ("milk",), ("caseln", "whey powcler", "salt"), ocr=True),
    LabeledCase("semantic_milk_solids", "sugar, dried milk solids, cocoa", ("milk",), ("milk",), ("sugar", "dried milk solids", "cocoa")),
    LabeledCase("semantic_soy_isolate", "water, soya protein isolate, oil", ("soy",), ("soy",), ("water", "soya protein isolate", "oil")),
    LabeledCase("derivative_gluten_milk", "sodium caseinate (2%), hydrolyzed wheat protein, E322", ("milk", "gluten"), ("milk", "gluten"), ("sodium caseinate", "2%", "hydrolyzed wheat protein", "E322")),
    LabeledCase("derivative_peanut", "roasted peanut flour, salt", ("peanuts",), ("peanuts",), ("roasted peanut flour", "salt")),
    LabeledCase("trap_coconut_cocoa", "coconut milk, cocoa butter, shea butter, nutmeg", ("milk", "tree_nuts"), (), ("coconut milk", "cocoa butter", "shea butter", "nutmeg")),
    LabeledCase("trap_buckwheat", "buckwheat flour, water, salt", ("gluten",), (), ("buckwheat flour", "water", "salt")),
    LabeledCase("additive_egg_lysozyme", "milk, lysozyme, salt", ("eggs", "milk"), ("eggs", "milk"), ("milk", "lysozyme", "salt")),
    LabeledCase("unknown_clean", "xylophos-99, water", ("milk",), (), ("xylophos-99", "water")),
]


def run_eval() -> dict:
    kb = build_kb()
    tp = fp = fn = 0
    ner_tp = ner_fp = ner_fn = 0
    latencies_ms: list[float] = []

    for case in DATASET:
        t0 = time.perf_counter()
        src = EvidenceSource(
            id=case.case_id,
            type=SourceType.label_ocr if case.ocr else SourceType.label_manual,
            name=case.case_id,
            ingredients_text=case.text,
            complete=True,
            confidence=1.0,
        )
        res = assess(kb, [src], AllergyProfile(allergen_codes=set(case.allergens)), AnalysisContext())
        ner = extract_entities(case.text, kb)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        predicted_present = {a.code for a in res.your_allergens if a.outcome == Outcome.PRESENT}
        expected_present = set(case.expected_present)
        tp += len(predicted_present & expected_present)
        fp += len(predicted_present - expected_present)
        fn += len(expected_present - predicted_present)

        found_ents = {e.text.lower() for e in ner.entities}
        exp_ents = {x.lower() for x in case.expected_entities}
        ner_tp += len(found_ents & exp_ents)
        ner_fp += len(found_ents - exp_ents)
        ner_fn += len(exp_ents - found_ents)

    def _prf(t_pos: int, f_pos: int, f_neg: int) -> dict[str, float]:
        p = t_pos / (t_pos + f_pos) if (t_pos + f_pos) else 1.0
        r = t_pos / (t_pos + f_neg) if (t_pos + f_neg) else 1.0
        f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
        return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "tp": t_pos, "fp": f_pos, "fn": f_neg}

    return {
        "dataset_size": len(DATASET),
        "allergen_detection": _prf(tp, fp, fn),
        "ner_entity_extraction": _prf(ner_tp, ner_fp, ner_fn),
        "avg_latency_ms": round(sum(latencies_ms) / len(latencies_ms), 2),
        "max_latency_ms": round(max(latencies_ms), 2),
    }


if __name__ == "__main__":
    print(json.dumps(run_eval(), indent=2))
