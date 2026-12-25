# Scam Checker Validation — MoneyBuffer UK

This document records the measured precision/recall of the rule-based scam checker against an **independent** hand-authored validation set, referenced from [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) Section 7 and Section 9.

## Why an independent set is needed

`data_generation/scam_messages.py` (the synthetic training/demo generator) and `scams/rules.py` (the rule engine) were authored together and share a lot of vocabulary — phrases like "guaranteed returns", "trading platform", and "new bank details" appear in both. Testing the rule engine only against messages built from that same vocabulary would be circular: it would look far more accurate than it actually is against real, freely-worded scam messages.

[`src/moneybuffer/scams/validation_set.py`](../src/moneybuffer/scams/validation_set.py) is a separate, hand-authored set of 38 messages (18 scam, 20 legitimate) written independently, covering the same scam typologies (bank impersonation, HMRC/tax refund, delivery, marketplace, investment/crypto, romance, job/task, invoice redirection, APP fraud, suspicious link) using different phrasing, drawing only on publicly documented scam typologies (UK Finance Annual Fraud Report, Action Fraud, Take Five guidance) — not copied from any real complaint or victim report, and not copied from the synthetic generator's templates.

## Method

A message is counted as "flagged" when at least one rule fires, that is when `calculate_scam_risk_score()` returns any band other than "No known warning signs". Reproduce the 38-message figures with:

```bash
python scripts/scam_checker_validation.py
```

## The December 2026 rework

The first measurement on this set, in July 2026, found that the rule engine flagged 4 of 18 scams (22% recall), scored 11 of the 18 at zero and labelled them "Low", and flagged 2 of 20 ordinary messages. The cause was near-exact phrase matching: a message that said the same thing in other words passed through.

The rules were rewritten in December 2026. Matching now runs on normalised text with word boundaries, and a warning is raised by a combination of signals (who the sender claims to be, what is asked for, how payment is to be made, what pressure is applied) in place of a single phrase. The rule set covers the common UK families: family impersonation, bank and police impersonation, passcode requests, account suspension, official refunds and fines, delivery fees, toll and parking charges, investment and crypto, romance, tech support, marketplace and rental, job and task offers, advance-fee loans, prizes, gift-card payment and invoice redirection.

The bands were renamed so that the lowest one cannot be read as a clean bill of health: "No known warning signs", "Some warning signs", "Several warning signs" and "Strong warning signs". A message that matches nothing is reported as "Not recognised", with a statement that this is not evidence the message is genuine.

## Results

Two sets are reported, and they answer different questions.

| Set | Scams flagged | Scams scoring 0 | Ordinary messages flagged |
|---|---:|---:|---:|
| 38-message set, July 2026 rules | 4 / 18 | 11 / 18 | 2 / 20 |
| 38-message set, December 2026 rules (in-sample) | 18 / 18 | 0 / 18 | 0 / 20 |
| 30-message unseen set, December 2026 rules (held out) | 13 / 15 | 2 / 15 | 1 / 15 |

**The 38-message figures are in-sample.** The new rules were written with this set in view, so 18 of 18 shows that the rules cover these messages. It is not an estimate of accuracy on new messages.

**The 30-message figures are held out.** The messages in [`tests/test_scam_unseen.py`](../tests/test_scam_unseen.py) were written from a short brief by a separate author who had not seen the rules, and were run once after the rules were final. The three errors were a romance message about wages held up by customs paperwork, a lottery win asking for personal details by email, and an ordinary message about winning an office raffle, which was flagged. Two small rule changes were made afterwards for reasons unrelated to that set (a phrase removed from the bank context list, and two phrasings added to the invoice rule); the held-out results were re-run and did not change.

## Interpretation

On messages it has not seen, the checker raised a warning on 13 of 15 scams and on 1 of 15 ordinary messages. With 15 messages in each class, one message is worth about 7 percentage points, so these rates carry wide uncertainty and should be read as directional.

The checker is still a fixed list of patterns. It cannot read links, check senders or judge context, and a scam written in wording outside the list scores zero. For that reason the page never describes a message as safe, and the lowest band says only that no known warning signs were found.

## Limitations

Both sets are small, UK-context and English-language, and neither is a sample of real scam traffic. The figures are evidence that the rework generalises beyond its own examples, not population-level accuracy. The experimental ML classifier (`scams/ml_model.py`) was not evaluated and is not shown on the page. See [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) for the project's full limitations statement.
