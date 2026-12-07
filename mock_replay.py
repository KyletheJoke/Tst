"""Replay synthetic survey fixtures against an in-memory mock form.
No external endpoints, network requests, or real participant records.
"""
import argparse
import json
from pathlib import Path
from collections import Counter
from validate_synthetic import validate

def replay(rows):
    counts, errors = validate(rows)
    if errors:
        raise ValueError("\n".join(errors))
    events = []
    for i, row in enumerate(rows, 1):
        consent = row["q1_consent"]
        event = {"test_case": i, "dataset_type": "synthetic test data",
                 "pages": ["consent"], "answers": {"q1_consent": consent}}
        if consent == "No, I do not agree":
            event["outcome"] = "mock_nonconsent_exit"
        else:
            event["pages"].append("language and writing")
            event["pages"].append("AI detection opinions")
            event["answers"].update({k: v for k, v in row.items() if k.startswith(("q2_", "q3_", "q4_", "q5_", "q6_", "q7_"))})
            event["outcome"] = "mock_accepted"
        events.append(event)
    return {"dataset_type": "synthetic test data", "environment": "in-memory mock",
            "total": len(events), "outcomes": dict(Counter(e["outcome"] for e in events)),
            "counts": dict(counts), "events": events}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture", type=Path)
    p.add_argument("--report", type=Path, default=Path("mock_replay_report.json"))
    args = p.parse_args()
    rows = json.loads(args.fixture.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        p.error("Expected JSON array")
    try:
        report = replay(rows)
    except ValueError as exc:
        p.exit(1, str(exc) + "\n")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for event in report["events"]:
        print(f'{event["test_case"]:03d}: {event["outcome"]}')
    print(json.dumps({k:v for k,v in report.items() if k != "events"}, indent=2))

if __name__ == "__main__":
    main()
