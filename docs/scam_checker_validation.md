# Scam Checker Validation — MoneyBuffer UK

This document records the measured precision/recall of the rule-based scam checker against an **independent** hand-authored validation set, referenced from [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) Section 7 and Section 9.

## Why an independent set is needed

`data_generation/scam_messages.py` (the synthetic training/demo generator) and `scams/rules.py` (the rule engine) were authored together and share a lot of vocabulary — phrases like "guaranteed returns", "trading platform", and "new bank details" appear in both. Testing the rule engine only against messages built from that same vocabulary would be circular: it would look far more accurate than it actually is against real, freely-worded scam messages.

[`src/moneybuffer/scams/validation_set.py`](../src/moneybuffer/scams/validation_set.py) is a separate, hand-authored set of 38 messages (18 scam, 20 legitimate) written independently, covering the same scam typologies (bank impersonation, HMRC/tax refund, delivery, marketplace, investment/crypto, romance, job/task, invoice redirection, APP fraud, suspicious link) using different phrasing, drawing only on publicly documented scam typologies (UK Finance Annual Fraud Report, Action Fraud, Take Five guidance) — not copied from any real complaint or victim report, and not copied from the synthetic generator's templates.

## Method

A message is counted as "flagged" if `calculate_scam_risk_score()` returns a risk band above "Low" (i.e. a score above 20), matching the band cut-offs already used in the app. Reproduce with:

```bash
python scripts/scam_checker_validation.py
```

## Results (38 messages: 18 scam, 20 legitimate)

| Metric | Value |
|---|---:|
| Recall (scam messages correctly flagged) | **22.2%** (4 / 18) |
| Precision (flagged messages that were actually scams) | 66.7% (4 / 6) |
| False-positive rate (legitimate messages flagged) | 10.0% (2 / 20) |
| F1 score | 0.333 |

## Interpretation

**Recall is low, and this is a genuine finding, not a test artefact.** The rule engine matches on near-exact phrases (e.g. `"guaranteed returns"`, `"new bank details"`). Real scam messages — and the independently-phrased ones in this validation set — vary their wording constantly. 14 of 18 scam messages in the validation set were missed entirely (scored "Low" risk), including messages that clearly describe bank impersonation, HMRC refund scams, delivery scams, investment scams, romance scams, and job scams, just phrased differently from the rule library's specific keyword list. This directly confirms the disclaimer already shown in the app ("this tool may flag legitimate messages and may miss real scams") with concrete numbers rather than only a qualitative caveat.

**The two false positives share a specific pattern.** Both flagged legitimate messages ("Can you send your half for the takeaway... bank transfer is fine" and "Sent you a little something by bank transfer") were flagged solely because they mention "bank transfer" in an entirely ordinary context — the `risky_payment_method` rule does not distinguish "transfer money between friends" from "transfer money to a stranger under pressure." Both scored exactly 38 (Medium band).

**This is not a reason to remove the disclaimer or hide the checker** — the recommended action text and the app's disclaimers already frame this as an illustrative early-warning prompt, not a guaranteed detector, and this validation now provides the evidence behind that framing.

## Follow-up (not implemented in this pass)

Deliberately out of scope here, to avoid overfitting improvements to this exact 38-message set rather than genuinely improving generalisation:

- Broadening rule patterns to catch common paraphrases (e.g. "verify your login", "confirm your account details") would likely improve recall, but should be validated against a *further, separate* held-out set to confirm it isn't just fitting to these specific examples.
- The `risky_payment_method` rule could require a second, independent cue (e.g. urgency or a stranger/off-platform context) before flagging plain "bank transfer" mentions, which would likely reduce the false-positive rate without materially hurting recall.
- The experimental ML classifier (`scams/ml_model.py`) was not evaluated here since it is already explicitly labelled experimental and is not the primary scam-risk output — a similar independent-set evaluation for it is a reasonable next step.

## Limitations

This is a small (38-message), UK-context, English-language validation set authored by one person. It is not a statistically representative sample of real scam traffic, and a low false-positive/recall count here should not be read as a precise population-level accuracy estimate — only as directional evidence that generalisation beyond the rule library's specific phrases is currently weak. See [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) for the project's full limitations statement.
