# MoneyBuffer UK — Financial Resilience & Scam Risk Checker

**Created by:** Muhammad Shoaib Safridi  
**Freelance / collaboration enquiries:** [safridi@gmail.com](mailto:safridi@gmail.com)  
**GitHub:** [drmshoaib](https://github.com/drmshoaib)<br>
**Live app:** [moneybuffer-uk.streamlit.app](https://moneybuffer-uk.streamlit.app/)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Tests: 272](https://img.shields.io/badge/tests-272-blue.svg)](tests/)
[![Streamlit](https://img.shields.io/badge/streamlit-app-FF4B4B.svg)](https://streamlit.io/)

MoneyBuffer UK is a free educational tool for UK households. You enter a monthly budget and it shows a resilience score out of 100, what is behind the score, what a pay cut or a large bill would do to your savings, and which known warning signs a suspicious message carries.

The score is plain arithmetic on fixed scales, so every figure on the page can be checked by hand. The wording is cautious throughout: the app explains and signposts free help, and it does not make regulated recommendations.

For a deeper technical walkthrough of the architecture, tools, testing strategy, and engineering decisions, see [TECHNICAL_README.md](TECHNICAL_README.md).

## Disclaimer

MoneyBuffer UK is an educational prototype only. It is not financial advice, not debt advice, not investment advice, not a lending tool, not a credit decisioning system, and not a guaranteed scam detector.

Outputs should be treated as general educational information and prompts for reflection. Users should verify important information independently and contact qualified professionals, regulated firms, public services, or trusted support organisations where appropriate.

The deployed app opens on an example budget, which a visitor replaces with their own figures. It needs no secrets, API keys or external data services, and it does not save what is entered.

For a full discussion of intended uses, prohibited uses, fairness risks, data policy, model limitations, and planned mitigations, see [RESPONSIBLE_AI.md](RESPONSIBLE_AI.md).

## Why This Matters

Many UK households are navigating cost-of-living pressure, higher bills, rent or mortgage stress, limited emergency savings, and growing exposure to fraud and scams. Small shocks can quickly affect resilience, especially where savings are low or debt repayments already consume a large share of income.

At the same time, scam attempts often use pressure, impersonation, suspicious links, risky payment methods, or requests to move money quickly. MoneyBuffer UK explores how public-interest data science can support consumer protection by making these risks easier to understand in a clear, explainable way.

## Features

- **Resilience score**: a 0-100 score from five measures: emergency savings, essential costs, debt repayments, money left over, and overdraft and card balances. The page shows the marks and the scale for each.
- **A rating that cannot hide a weak spot**: a budget that spends more than comes in, or holds less than three months of essential costs in savings, is rated no higher than Fair whatever its score. The three-month figure follows MoneyHelper's guidance on emergency savings.
- **Stress test**: a fall in income for a chosen number of months, a rise in rent or mortgage, energy or repayments, and a one-off cost, alone or together. When savings cannot cover the shock, the rest is treated as borrowed and shown as such.
- **Savings over 12 months**: a chart of savings as things are and in the scenario, against three months of essential costs.
- **Scam message check**: rule-based checks for the wording and requests common in UK scams. It reports what it found and never describes a message as safe.
- **Next steps**: prompts triggered by the same sub-scores the score uses, with the free UK organisations that fit the result.
- **Reporting routes**: Report Fraud, 159, 7726 and report@phishing.gov.uk, kept in one module and used by the page and both reports.
- **Downloads**: a PDF and a plain-text summary.
- **CSV upload**: fill the form from a one-row CSV; a template is provided. Values are validated and clipped to sensible bounds.

## Front end

The app is one full-width page for visitors: a hero, the form with the result alongside, the five parts of the score, the stress test, the message check, next steps, the method and common questions. On a phone a bar at the foot of the screen keeps the score in view.

- The result is worked out from the form in the same run, so it never lags behind an edit.
- `app/streamlit_app.py` holds the page. `src/moneybuffer/ui/theme.py` holds the colours and CSS, and `src/moneybuffer/ui/charts.py` the savings chart.
- The page uses system fonts and the icon font that ships with Streamlit, so it loads nothing from a third party. Streamlit's usage statistics are switched off in `.streamlit/config.toml`.
- Ratings are shown to visitors as Stable, Fair, Stretched and Under strain. The internal names (Stable, Watch, Vulnerable, Critical) are unchanged in the package and the API; the mapping lives in `resilience/bands.py`.

## App Screenshots

![The score beside the form](screenshots/score.png)

![The five parts of the score](screenshots/score_parts.png)

![Stress test](screenshots/stress_test.png)

![Scam message check](screenshots/scam_check.png)

## Workflow

```mermaid
flowchart TD
    A["A monthly budget entered by the visitor"] --> B["Feature derivation and input validation"]
    B --> C["Financial resilience score and risk bands"]
    C --> D["Bill shock and income-stress simulations"]
    D --> E["Scam red-flag rules"]
    E --> F["Cross-feature alert and educational action plan"]
    F --> G["Streamlit app, PDF report, and technical docs"]
```

## Technical Architecture

The app uses a `src`-based Python project layout.

```text
src/moneybuffer/
|-- data_generation/
|   |-- households.py        # Synthetic UK-style household profiles
|   |-- transactions.py      # Synthetic monthly transaction generation
|   `-- scam_messages.py     # Synthetic scam and legitimate message examples
|-- resilience/
|   |-- features.py          # Derived household resilience metrics
|   |-- score.py             # 0-100 resilience scoring
|   |-- bands.py             # Stable, Watch, Vulnerable, Critical bands
|   `-- explanations.py      # Plain-English score explanations
|-- stress_testing/
|   |-- income_shocks.py     # Income drop scenarios
|   |-- bill_shocks.py       # Bill and one-off expense shocks
|   `-- scenario_engine.py   # Scenario orchestration and comparison outputs
|-- scams/
|   |-- rules.py             # Transparent scam red-flag rules
|   |-- classifier.py        # Rule-based risk score and scam type
|   |-- ml_model.py          # Optional TF-IDF + logistic regression classifier
|   `-- explanations.py      # Plain-English scam-risk explanations
|-- recommendations/
|   |-- action_engine.py     # Educational action-plan generation
|   `-- support_links.py     # UK support organisations and fraud reporting routes
|-- reporting/
|   |-- pdf_report.py        # PDF summary
|   `-- text_report.py       # Plain-text summary
|-- ui/
|   |-- theme.py             # Colours and page CSS
|   `-- charts.py            # Savings-over-time chart
`-- api/
    `-- main.py              # Optional FastAPI scoring backend (see docs/api.md)
```

The Streamlit interface is a single file:

```text
app/
`-- streamlit_app.py      # The whole page: form, result, stress test, message check
```

## Methodology

For a fuller explanation of the score rationale, assumptions, limitations, and future calibration plan, see [docs/scoring_rationale.md](docs/scoring_rationale.md). For the per-archetype fairness diagnostics (score distribution and risk-band mix per synthetic archetype, compared against the FCA's published low-resilience prevalence), see [docs/fairness_diagnostics.md](docs/fairness_diagnostics.md).

### Financial Resilience Score

The resilience engine derives household-level features including:

- essential spending
- essential spending ratio
- debt service ratio
- monthly surplus
- emergency runway months
- credit dependency ratio
- fixed cost burden

These features are converted into transparent sub-scores from 0 to 100:

- emergency runway score
- essential spending score
- debt service score
- surplus score
- credit dependency score

The overall resilience score is a weighted blend:

```text
0.32 * emergency_runway_score
+ 0.22 * essential_spending_score
+ 0.20 * debt_service_score
+ 0.18 * surplus_score
+ 0.08 * credit_dependency_score
```

Scores are clipped between 0 and 100.

A cost measured against no income takes the worst value of its scale, so a budget with no income entered cannot score as healthy.

### Risk Bands

Financial resilience scores are mapped to bands:

| Score | Band |
|---:|---|
| 75-100 | Stable |
| 55-74 | Watch |
| 35-54 | Vulnerable |
| 0-34 | Critical |

Two caps apply after the score. A budget with a negative monthly surplus, or with less than three months of essential costs in savings, is held at Watch even when its score is 75 or more. The page shows these bands as Stable, Fair, Stretched and Under strain.

Scam-check scores are mapped to:

| Score | Band |
|---:|---|
| 0 | No known warning signs |
| 1-34 | Some warning signs |
| 35-64 | Several warning signs |
| 65-100 | Strong warning signs |

The lowest band says only that no known pattern was found. The page states that this is not evidence the message is genuine.

### Scam Rules

The scam checker is rule-based and does not rely on an LLM. A warning is raised by a combination of signals in the message: who the sender claims to be, what is asked for, how payment is to be made and what pressure is applied. The rules cover the common UK families:

- family or friend impersonation ("Hi mum")
- bank and police impersonation, including "safe account" requests
- requests for passcodes or PINs
- account suspension and verification lures
- official refunds and fines, delivery fees, toll and parking charges
- investment, crypto and romance scams
- tech support, marketplace and rental, job and task offers, advance-fee loans and prizes
- payment by gift card or crypto, and invoice redirection

Each rule that fires is shown with the words that triggered it and a plain-English reason. On a held-out set of 30 messages the rules raised a warning on 13 of 15 scams and 1 of 15 ordinary messages; see [docs/scam_checker_validation.md](docs/scam_checker_validation.md) for the method and the limits of that figure.

### Optional ML Scam Classifier

The project also includes an optional lightweight machine-learning classifier:

- TF-IDF text features
- logistic regression binary label: `scam` or `legitimate`
- optional scam category estimate where feasible
- synthetic-demo evaluation metrics: accuracy, precision, recall, F1, and confusion matrix

The optional ML classifier is a proof of concept only and is not shown on the page; it remains in the package for the training script and its tests. It is not trained on a sufficiently large or representative real-world scam corpus and is not used as the primary scam-risk output. It does not replace the rule-based scam checker and should not be treated as a guaranteed scam detector.

### Stress Testing

The stress test applies changes to the budget and recalculates the score:

- a fall in income of 0 to 100% for 1 to 12 months
- a rise in rent or mortgage of 0 to 50%
- a rise in the energy bill or in debt repayments, in pounds a month
- a one-off cost

A one-off cost comes out of savings first. During a fall in income any monthly gap is drawn from savings. Whatever savings cannot cover is recorded as an unfunded shortfall and added to the card balance, on the assumption that it is borrowed; earlier versions dropped it, which made a larger shock look no worse than a smaller one once savings were gone. The 12-month chart follows savings with income back at its current level once the fall ends. Benefits, tax and interest are not modelled.

## Datasets

The repository contains synthetic data only: no real customer records, bank transactions, personal data or scam victim data. The synthetic households and messages are used by the tests, the fairness diagnostics and the validation scripts. The page itself opens on one of three made-up example budgets.

The project is informed by public context sources that could guide future validation and research:

- FCA Financial Lives Survey
- UK Finance Annual Fraud Report
- ONS household, inflation, and cost-of-living data
- Bank of England statistics

Future versions may use public aggregate datasets, open data, or user-uploaded local files with appropriate privacy safeguards.

For a full explanation of why synthetic data is used, what the archetypes cover, which public sources should anchor future calibration, and a structured benchmark gap table, see [docs/synthetic_data_benchmark.md](docs/synthetic_data_benchmark.md).

## Installation

Clone the repository:

```bash
git clone https://github.com/drmshoaib/moneybuffer-uk.git
cd moneybuffer-uk
```

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

`requirements.txt` is intentionally runtime-only for Streamlit Community Cloud.
Development tools such as pytest, ruff, and mypy live in the optional
`.[dev]` dependency group in `pyproject.toml`.

Run the Streamlit app:

```bash
streamlit run app/streamlit_app.py
```

Train and evaluate the optional synthetic scam classifier:

```bash
python scripts/train_scam_classifier.py
```

Run the fairness diagnostics and scam-checker validation reports:

```bash
python scripts/fairness_diagnostics.py
python scripts/scam_checker_validation.py
```

## Optional API

A minimal FastAPI backend exposes the same resilience-scoring and scam-risk logic as a JSON API, for programmatic or headless use:

```bash
pip install -e ".[api]"
uvicorn moneybuffer.api.main:app --reload
```

See [docs/api.md](docs/api.md) for the full endpoint reference, request/response shapes, and curl examples.

## Streamlit Community Cloud Deployment

MoneyBuffer UK can be deployed on Streamlit Community Cloud using the repository root and the following main file path:

```text
app/streamlit_app.py
```

The app reads no data files at start-up, so nothing private is needed for deployment. See [DEPLOYMENT.md](DEPLOYMENT.md) for the full deployment checklist.

## Developer Commands

Install the project and all development tools:

```bash
make install
# equivalent: pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `make install` | Install project + dev dependencies in editable mode |
| `make run` | Start the Streamlit app locally |
| `make test` | Run the full pytest suite |
| `make lint` | Check code style with ruff |
| `make format` | Auto-format code with ruff |
| `make typecheck` | Run mypy over `src/` |
| `make check` | Run lint + typecheck + test in sequence |

Run everything in one command before pushing:

```bash
make check
```

### Running steps individually

```bash
ruff check .           # lint
ruff format --check .  # format check (CI mode)
mypy src               # type check
pytest                 # tests
```

## Continuous Integration

The repository includes a GitHub Actions workflow at `.github/workflows/test.yml`.
It runs automatically on every push and pull request, executing ruff, mypy, and pytest
against Python 3.11.

## Roadmap

- Improved synthetic household and transaction generator.
- Further score calibration against FCA Financial Lives Survey and ONS distributions — initial anchoring is done (see [docs/scoring_rationale.md](docs/scoring_rationale.md) and [docs/synthetic_data_benchmark.md](docs/synthetic_data_benchmark.md)), but archetype sampling weights have not yet been re-fitted to match real-world prevalence.
- **Phase 2 — a real installable app.** The Streamlit page is phase 1.
  Phase 2 is a dedicated web/mobile frontend (React/Next.js as a PWA, or React
  Native) built on top of the FastAPI backend already shipped (see
  [docs/api.md](docs/api.md)), which cannot be a native/installable app on its
  own — Streamlit is web-only.

## Licence

Released under the [MIT Licence](LICENSE).
