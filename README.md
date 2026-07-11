# MoneyBuffer UK — Financial Resilience & Scam Risk Checker

**Created by:** Muhammad Shoaib Safridi  
**Freelance / collaboration enquiries:** [safridi@gmail.com](mailto:safridi@gmail.com)  
**GitHub:** [drmshoaib](https://github.com/drmshoaib)<br>
**Live app:** [moneybuffer-uk.streamlit.app](https://moneybuffer-uk.streamlit.app/)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Tests: 169](https://img.shields.io/badge/tests-169-blue.svg)](tests/)
[![Streamlit](https://img.shields.io/badge/streamlit-app-FF4B4B.svg)](https://streamlit.io/)

MoneyBuffer UK is an educational public-interest fintech tool that helps households understand their financial buffer, simulate bill shocks, and identify scam-risk warning signs.

The project is designed as an explainable Streamlit MVP. It uses synthetic household data, transparent scoring rules, and cautious educational wording so that users can explore financial pressure and scam-risk signals without the app making regulated recommendations.

For a deeper technical walkthrough of the architecture, tools, testing strategy, and engineering decisions, see [TECHNICAL_README.md](TECHNICAL_README.md).

## Disclaimer

MoneyBuffer UK is an educational prototype only. It is not financial advice, not debt advice, not investment advice, not a lending tool, not a credit decisioning system, and not a guaranteed scam detector.

Outputs should be treated as general educational information and prompts for reflection. Users should verify important information independently and contact qualified professionals, regulated firms, public services, or trusted support organisations where appropriate.

The deployed app uses synthetic demo data by default and does not require secrets, API keys, or external data services.

For a full discussion of intended uses, prohibited uses, fairness risks, data policy, model limitations, and planned mitigations, see [RESPONSIBLE_AI.md](RESPONSIBLE_AI.md).

## Why This Matters

Many UK households are navigating cost-of-living pressure, higher bills, rent or mortgage stress, limited emergency savings, and growing exposure to fraud and scams. Small shocks can quickly affect resilience, especially where savings are low or debt repayments already consume a large share of income.

At the same time, scam attempts often use pressure, impersonation, suspicious links, risky payment methods, or requests to move money quickly. MoneyBuffer UK explores how public-interest data science can support consumer protection by making these risks easier to understand in a clear, explainable way.

## Features

- **Financial resilience score**: an explainable 0-100 score based on household budget pressure, debt service, savings runway, surplus, and credit dependency.
- **Emergency runway**: estimates how many months of essential spending could be covered by current savings.
- **Bill shock simulation**: models income drops, rent or mortgage increases, energy bill increases, unexpected expenses, and debt or mortgage payment increases.
- **Scam-risk checker**: applies transparent rule-based checks for urgency, secrecy, impersonation, suspicious links, risky payment methods, off-platform requests, investment scam phrases, and invoice redirection signals.
- **Experimental ML proof-of-concept**: optional TF-IDF + logistic regression scam probability trained only on synthetic examples and not used as the primary scam-risk output.
- **Action plan**: generates cautious educational prompts grouped into urgent, medium-term, and positive actions.
- **Cross-feature alert**: when financial vulnerability and high scam-risk indicators appear together, a combined notice highlights the compounded risk of a mistaken payment.
- **Synthetic household profiles**: includes UK-style fictional archetypes such as Stable Household, Payday Pressure, High Debt Burden, Irregular Income Worker, Low Savings Renter, and Mortgage Rate Shock Household.
- **CSV budget upload**: optionally upload your own monthly budget as a CSV instead of using a demo household — a downloadable template is provided, values are validated and clipped to sensible bounds, and the file is processed only for the current session (never stored).

## UI Design

The app uses a "Statement Rail" design system: a real multi-page `st.navigation`
sidebar app (dark by default, with a light toggle) rather than the original
single-page anchor-scroll layout.

- **Colour palette** — warm parchment/near-black grounds with a single
  disciplined gold/bronze accent (used only for the hero score ring, active
  nav indicator, and primary buttons); risk bands get their own dedicated
  colours (stable/watch/vulnerable/critical) so status and brand accent never
  compete. Both light and dark palettes are full first-class themes, resolved
  server-side (see `current_theme_mode()`/`palette()` in `theme.py`) rather
  than left to the browser's `prefers-color-scheme`, so the product's
  dark-by-default identity doesn't get silently overridden by a visitor's OS
  setting.
- **Typography** — Fraunces (serif, used narrowly for page titles, card group
  titles, and risk-band pills) paired with Inter for everything else,
  including all numeric data via `tabular-nums`.
- **Logo** — a minimal thin-stroke inline-SVG mark (`logo_mark_html()`),
  replacing the previous multi-colour shield/wallet/coin logo and all emoji
  section icons app-wide.
- **Charts** — a ring+numeral hero (replacing the old semicircular gauge), a
  donut + ranked-list spending breakdown, a dumbbell before/after comparison
  for the stress test, and a savings-runway line with a benchmark reference
  and an explicit depletion marker — see `src/moneybuffer/ui/charts.py`.
- **Theme module** — `src/moneybuffer/ui/theme.py` contains
  `inject_brand_css()`, the light/dark palette, and all HTML component
  helpers (hero, KPI tiles, cards, badges, action items).

## App Screenshots

The screenshots below are from the previous single-page UI and predate the
"Statement Rail" redesign — kept for now as a historical record of the MVP
build. Refreshed screenshots of the new multi-page dark-by-default UI are a
pending follow-up (see Roadmap).

![Financial Health Check](screenshots/health_check.png)

![Bill Shock Simulator](screenshots/bill_shock.png)

![Scam Checker](screenshots/scam_checker.png)

![Action Plan](screenshots/action_plan.png)

## Workflow

```mermaid
flowchart TD
    A["Synthetic household, transaction, and scam examples"] --> B["Feature derivation and input validation"]
    B --> C["Financial resilience score and risk bands"]
    C --> D["Bill shock and income-stress simulations"]
    D --> E["Scam red-flag rules and optional ML check"]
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
|   `-- action_engine.py     # Educational action-plan generation
|-- reporting/
|-- ui/
|   |-- theme.py             # "Statement Rail" design tokens + HTML components
|   `-- charts.py            # Themed Plotly figures (donut, dumbbell, runway)
`-- api/
    `-- main.py              # Optional FastAPI scoring backend (see docs/api.md)
```

The Streamlit interface is a real multi-page `st.navigation` app:

```text
app/
|-- streamlit_app.py      # Thin entrypoint: page config, sidebar chrome, routing
|-- shared.py             # Household selection, data loading, scenario controls
`-- sections/
    |-- overview.py        # Hero score, KPI tiles, spending breakdown
    |-- stress_test.py     # Bill shock simulator
    |-- scam_shield.py     # Scam-risk checker
    |-- action_plan.py     # Prioritised prompts, support links, exports
    `-- learn.py           # How-to-use, full disclaimer, fairness/validation detail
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

### Risk Bands

Financial resilience scores are mapped to bands:

| Score | Band |
|---:|---|
| 75-100 | Stable |
| 55-74 | Watch |
| 35-54 | Vulnerable |
| 0-34 | Critical |

Scam-risk scores are mapped to:

| Score | Band |
|---:|---|
| 0-20 | Low |
| 21-45 | Medium |
| 46-70 | High |
| 71-100 | Severe |

### Scam Rules

The scam checker is rule-based and does not rely on an LLM. It detects red flags such as:

- urgency language
- secrecy requests
- risky payment methods
- off-platform marketplace requests
- impersonation cues
- suspicious or shortened links
- investment scam phrases
- invoice or bank-detail change requests

Each detected red flag contributes to a transparent risk score and explanation.

### Optional ML Scam Classifier

The project also includes an optional lightweight machine-learning classifier:

- TF-IDF text features
- logistic regression binary label: `scam` or `legitimate`
- optional scam category estimate where feasible
- synthetic-demo evaluation metrics: accuracy, precision, recall, F1, and confusion matrix

The optional ML classifier is a proof of concept only. It is not trained on a sufficiently large or representative real-world scam corpus and is not used as the primary scam-risk output. It does not replace the rule-based scam checker and should not be treated as a guaranteed scam detector.

### Stress Testing

The bill shock simulator applies simple scenario transformations to a household profile, then recalculates resilience. Current scenarios include:

- income drops of 20%, 40%, or 100%, with 1, 3, 6, or 12 month duration options
- rent or mortgage increases of 5%, 10%, or 15%
- energy bill increases of GBP 50, GBP 100, or GBP 150
- one-off unexpected expenses of GBP 300, GBP 500, GBP 1,000, GBP 1,500, GBP 2,000, or GBP 3,000
- debt or mortgage payment increases
- compound scenarios combining income, rent or mortgage, energy, unexpected expense, and debt or mortgage payment shocks

The app compares baseline and stressed scores, bands, monthly surplus, and emergency runway.

## Datasets

The MVP uses synthetic data only. It does not contain real customer records, real bank transactions, real personal data, or real scam victim data.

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

The app creates deterministic synthetic demo CSV files if they are missing, so no private data files are required for deployment. See [DEPLOYMENT.md](DEPLOYMENT.md) for the full deployment checklist.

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
- Report export with clearer educational summaries — the text report now folds
  in the latest stress-test result; the PDF report does not yet.
- Further score calibration against FCA Financial Lives Survey and ONS distributions — initial anchoring is done (see [docs/scoring_rationale.md](docs/scoring_rationale.md) and [docs/synthetic_data_benchmark.md](docs/synthetic_data_benchmark.md)), but archetype sampling weights have not yet been re-fitted to match real-world prevalence.
- Refresh the app screenshots to reflect the "Statement Rail" redesign (see UI Design above).
- **Phase 2 — a real installable app.** The Streamlit "Statement Rail" redesign
  was phase 1, deliberately scoped to validate the design direction cheaply.
  Phase 2 is a dedicated web/mobile frontend (React/Next.js as a PWA, or React
  Native) built on top of the FastAPI backend already shipped (see
  [docs/api.md](docs/api.md)), which cannot be a native/installable app on its
  own — Streamlit is web-only.

## Licence

Released under the [MIT Licence](LICENSE).
