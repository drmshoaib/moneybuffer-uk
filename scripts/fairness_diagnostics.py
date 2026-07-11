"""Report resilience-score fairness diagnostics across synthetic archetypes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

SAMPLE_SIZE = 5_000
SEED = 42

# FCA Financial Lives Survey 2024: ~25% of UK adults (~13m) have low financial
# resilience (missed payments, struggling to keep up with commitments, or no
# savings buffer). Used here only as an external reference point, not a target
# the synthetic generator is fitted to.
FCA_LOW_RESILIENCE_PREVALENCE = 0.25


def main() -> None:
    """Score a large synthetic sample and report per-archetype diagnostics."""

    from moneybuffer.data_generation.households import generate_households
    from moneybuffer.resilience.score import calculate_resilience_score

    households = generate_households(n=SAMPLE_SIZE, seed=SEED)
    scored = calculate_resilience_score(households)

    by_archetype: dict[str, dict[str, object]] = {}
    for household_type, group in scored.groupby("household_type"):
        band_counts = group["risk_band"].value_counts(normalize=True)
        by_archetype[str(household_type)] = {
            "n": int(len(group)),
            "mean_score": round(float(group["resilience_score"].mean()), 1),
            "std_score": round(float(group["resilience_score"].std()), 1),
            "band_distribution": {
                band: round(float(band_counts.get(band, 0.0)), 3)
                for band in ["Stable", "Watch", "Vulnerable", "Critical"]
            },
        }

    overall_band_counts = scored["risk_band"].value_counts(normalize=True)
    overall_low_resilience = float(
        overall_band_counts.get("Vulnerable", 0.0)
        + overall_band_counts.get("Critical", 0.0)
    )

    report = {
        "sample_size": SAMPLE_SIZE,
        "seed": SEED,
        "by_archetype": by_archetype,
        "overall": {
            "mean_score": round(float(scored["resilience_score"].mean()), 1),
            "band_distribution": {
                band: round(float(overall_band_counts.get(band, 0.0)), 3)
                for band in ["Stable", "Watch", "Vulnerable", "Critical"]
            },
            "vulnerable_plus_critical_share": round(overall_low_resilience, 3),
            "fca_low_resilience_prevalence": FCA_LOW_RESILIENCE_PREVALENCE,
            "gap_vs_fca": round(
                overall_low_resilience - FCA_LOW_RESILIENCE_PREVALENCE, 3
            ),
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
