"""Offline validation of synthetic survey fixtures. No network requests."""
import argparse
import json
from collections import Counter
from pathlib import Path

def validate(rows):
    errors = []
    stats = Counter()
    seen = set()
    if len(rows) != 200:
        errors.append(f"Expected 200 records, got {len(rows)}")
    for i, row in enumerate(rows, 1):
        def fail(message):
            errors.append(f"Row {i}: {message}")
        if not isinstance(row, dict):
            fail("Expected an object")
            continue
        ident = row.get("id")
        if not ident or ident in seen:
            fail("Missing or duplicate ID")
        seen.add(ident)
        if row.get("dataset_type") != "synthetic test data":
            fail("Missing synthetic provenance")
        consent = row.get("q1_simulated_consent", "")
        if consent == "SIMULATED: No, I do not agree":
            stats["nonconsent"] += 1
            if any(row.get(k) for k in ("q2_language", "q3_proficiency", "q4_writing_sample", "q5_used_detector", "q6_trust", "q7_equal_accuracy")):
                fail("Nonconsent branch contains answers")
            continue
        if consent != "SIMULATED: Yes, I agree":
            fail("Invalid simulated consent")
            continue
        stats["consent"] += 1
        lang = row.get("q2_language")
        if lang not in ("English", "Spanish", "French"):
            fail("Invalid language")
        stats[str(lang)] += 1
        if row.get("q3_proficiency") not in ("Native or first-language speaker", "Fluent", "Intermediate", "Beginner"):
            fail("Invalid proficiency")
        for k in ("q5_used_detector", "q7_equal_accuracy"):
            if row.get(k) not in ("Yes", "No", "I'm not sure"):
                fail(f"Invalid {k}")
        if row.get("q6_trust") not in (1, 2, 3, 4, 5):
            fail("Invalid trust rating")
        sample = row.get("q4_writing_sample", "")
        if sample:
            stats["writing_samples"] += 1
            if not 80 <= len(sample.split()) <= 120:
                fail("Writing sample outside 80-120 words")
            if row.get("q4_sample_origin") != "AI-generated test text":
                fail("Missing AI provenance")
    return stats, errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.fixture.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        parser.error("Expected JSON array")
    stats, errors = validate(rows)
    print(json.dumps({"dataset_type": "synthetic test data", "total": len(rows), "counts": dict(stats), "errors": errors}, indent=2))
    return int(bool(errors))

if __name__ == "__main__":
    raise SystemExit(main())
