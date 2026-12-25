"""Evaluate the rule-based scam checker against an independent validation set."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

# A message is treated as "flagged" when the checker finds any warning sign,
# that is, when its band is above the first one in scams/classifier.py.
UNFLAGGED_BAND = "No known warning signs"


def main() -> None:
    """Score every validation message and print precision/recall metrics."""

    from moneybuffer.scams.classifier import calculate_scam_risk_score
    from moneybuffer.scams.validation_set import VALIDATION_MESSAGES

    true_positives = 0
    false_negatives = 0
    true_negatives = 0
    false_positives = 0
    missed_scams: list[dict[str, str]] = []
    flagged_legitimate: list[dict[str, str]] = []

    for message, is_scam, category in VALIDATION_MESSAGES:
        result = calculate_scam_risk_score(message)
        flagged = result["risk_band"] != UNFLAGGED_BAND

        if is_scam and flagged:
            true_positives += 1
        elif is_scam and not flagged:
            false_negatives += 1
            missed_scams.append(
                {
                    "category": category,
                    "message": message,
                    "risk_band": result["risk_band"],
                    "risk_score": result["risk_score"],
                }
            )
        elif not is_scam and not flagged:
            true_negatives += 1
        else:
            false_positives += 1
            flagged_legitimate.append(
                {
                    "message": message,
                    "risk_band": result["risk_band"],
                    "risk_score": result["risk_score"],
                }
            )

    total_scam = true_positives + false_negatives
    total_legit = true_negatives + false_positives
    recall = true_positives / total_scam if total_scam else 0.0
    precision = (
        true_positives / (true_positives + false_positives)
        if (true_positives + false_positives)
        else 0.0
    )
    false_positive_rate = false_positives / total_legit if total_legit else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    report = {
        "total_messages": len(VALIDATION_MESSAGES),
        "total_scam_messages": total_scam,
        "total_legitimate_messages": total_legit,
        "true_positives": true_positives,
        "false_negatives": false_negatives,
        "true_negatives": true_negatives,
        "false_positives": false_positives,
        "recall": round(recall, 3),
        "precision": round(precision, 3),
        "false_positive_rate": round(false_positive_rate, 3),
        "f1_score": round(f1, 3),
        "missed_scams": missed_scams,
        "flagged_legitimate_messages": flagged_legitimate,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
