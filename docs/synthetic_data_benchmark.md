# Synthetic Data Benchmark Reference — MoneyBuffer UK

This document explains why MoneyBuffer UK uses synthetic household data, what the synthetic dataset currently covers, which public sources should anchor future empirical calibration, and what steps are needed to close the gap between synthetic assumptions and real-world distributions.

## Status

The MVP uses synthetic household profiles and **does not yet claim empirical calibration**. All scoring thresholds, archetype distributions, and stress-test magnitudes are illustrative. They are based on public qualitative guidance (FCA, MoneyHelper, StepChange) and common financial rules of thumb, not on fitted parameters derived from representative survey microdata.

This document serves as the explicit record of that limitation and as a structured plan for future validation.

---

## 1. Why Synthetic Data Is Used

| Reason | Detail |
|---|---|
| **Privacy** | No real household records, bank transactions, or personal financial data are stored, processed, or transmitted. The MVP can be demonstrated publicly without any data-sharing agreements or privacy risk to individuals. |
| **Reproducibility** | All synthetic households are generated from a fixed random seed (`seed=42` by default). Every run of the pipeline produces the same households, scores, and stress-test outputs, making test suites deterministic and results auditable. |
| **Safe public demo** | Streamlit Community Cloud deployment requires no private data files. The app auto-generates its demo dataset at startup, removing deployment risk from misconfigured secrets or inadvertently committed data. |
| **Archetype control** | Synthetic generation gives precise control over the distribution of household types, income ranges, debt levels, and savings positions. This allows stress-test scenarios (income shocks, rent increases, energy bill rises) to be tested against households with known, reproducible characteristics rather than against opaque real-world samples. |

---

## 2. What the Synthetic Dataset Currently Covers

The generator produces households from six UK-style archetypes. Each archetype has its own income range, savings behaviour, debt profile, and spending pattern.

| Archetype | Key Characteristics | Intended Financial Pressure |
|---|---|---|
| **Stable Household** | Higher income, meaningful savings buffer, manageable debt, low credit dependency | Demonstrates the high-resilience end of the scoring range; expected to score Stable (75–100) |
| **Payday Pressure** | Near-minimum income, minimal or zero savings, relies on credit to bridge monthly shortfalls | Models acute month-to-month financial stress; expected Watch to Vulnerable (45–65) |
| **High Debt Burden** | Moderate income but high debt repayments consuming a large share of income, elevated DSR | Tests debt-service ratio sensitivity; expected Vulnerable to Critical (25–55) |
| **Irregular Income Worker** | Highly variable monthly income (gig, freelance, or zero-hours contract), limited savings | Tests income-volatility assumptions; resilience score fluctuates with income draw |
| **Low Savings Renter** | Moderate income but most of it consumed by high rent; emergency runway close to zero | Highlights the housing-cost dimension of financial vulnerability |
| **Mortgage Rate Shock Household** | Owner-occupier household whose mortgage payment has increased materially; moderate savings | Models rate-rise exposure; tests the stress-test simulator against a realistic scenario |

Synthetic households are generated with randomised individual parameters drawn from ranges calibrated per archetype. The generation logic is in [`src/moneybuffer/data_generation/households.py`](../src/moneybuffer/data_generation/households.py).

---

## 3. Public Sources for Future Benchmarking

The following publicly available UK data sources should be used when empirically calibrating archetype distributions, scoring thresholds, and risk weights in future versions.

### FCA Financial Lives Survey 2024
- **Publisher:** Financial Conduct Authority
- **URL:** fca.org.uk/data/financial-lives
- **Relevance:** Nationally representative survey of UK adults covering financial resilience, savings buffers, credit use, debt distress, vulnerability indicators, and scam exposure. The most directly relevant benchmark for this project. Key tables include: emergency savings coverage, credit product usage, over-indebtedness flags, and the FCA's own financial resilience indicator.

### ONS Household Expenditure / Family Spending Survey
- **Publisher:** Office for National Statistics
- **URL:** ons.gov.uk/peoplepopulationandcommunity/personalandhouseholdfinances/expenditure
- **Relevance:** Provides mean and distributional data on essential spending categories (food, energy, housing, transport) as a share of household income. Enables calibration of the essential spending ratio thresholds and identification of archetypes that match real expenditure percentiles.

### Bank of England Statistics
- **Publisher:** Bank of England
- **URL:** bankofengland.co.uk/statistics
- **Relevance:** Publishes debt-to-income ratios, mortgage arrears data, household debt servicing costs, and aggregate household balance sheet statistics. The Mortgage and Consumer Lending data directly informs debt-service ratio assumptions. The Financial Stability Report contains household vulnerability metrics.

### UK Finance Annual Fraud Report
- **Publisher:** UK Finance
- **URL:** ukfinance.org.uk/data-and-research/data/fraud
- **Relevance:** Annual breakdown of fraud and scam losses by type (APP fraud, card fraud, impersonation, investment scams, invoice fraud). Provides category-level frequency data for calibrating the scam type distribution in the synthetic message generator and the red-flag weight assignments in the scam classifier.

### MoneyHelper Guidance
- **Publisher:** Money and Pensions Service (MaPS)
- **URL:** moneyhelper.org.uk
- **Relevance:** MoneyHelper publishes practical guidance on emergency savings targets (3–6 months), recommended debt-to-income ratios, and budgeting benchmarks. These qualitative thresholds inform the MoneyBuffer scoring rules and action-plan triggers and should be explicitly cited when publishing scoring assumptions.

---

## 4. Benchmark Table Template

The table below is a structured template for recording the gap between synthetic assumptions and public benchmarks. It should be completed as part of any future calibration exercise.

Values marked `[TBC]` require extraction from the sources listed in Section 3.

| Metric | Synthetic dataset value | Public benchmark source | Public benchmark value | Gap / comment | Action needed |
|---|---|---|---|---|---|
| **Emergency savings distribution** | ~30% of synthetic households have zero or near-zero savings; runway distribution spans 0–18 months by archetype | FCA Financial Lives Survey 2024 | 10% of UK adults hold no cash savings at all; a further 21% hold less than £1,000 (~31% combined below roughly one month of essential-spending runway) | Synthetic ~30% zero/near-zero is close to the FCA's ~31% combined figure — see [docs/fairness_diagnostics.md](fairness_diagnostics.md) for the measured per-archetype breakdown | Runway scoring breakpoints (Section 3 of [scoring_rationale.md](scoring_rationale.md)) now cite this figure directly; archetype sampling weights not yet separately re-fitted |
| **Essential spending ratio** | Ranges from ~35% (Stable) to ~75% (Payday Pressure / High Debt) | ONS Family Spending in the UK, FYE 2024/2025 | Housing (net)/fuel/power average 18% of expenditure nationally (27% for the poorest income quintile); transport averages 14% — combined essentials (housing+fuel+power+food+transport+communications) approximate 45-46% nationally | Synthetic range (35-75%) brackets the ONS national average (~45%) and poorest-quintile burden reasonably well | Essential-spending score breakpoints (Section 3 of [scoring_rationale.md](scoring_rationale.md)) now anchor the "100" and "35" points to these ONS figures |
| **Debt-service burden** | Ranges from ~5% (Stable) to ~35%+ (High Debt); DSR > 40% triggers Critical band | FCA Financial Lives Survey 2024 | 18% (9.5m) of UK adults are over-indebted; 14% feel heavily burdened by domestic bills and credit commitments | The 0.30 debt-service-ratio breakpoint (score 40) is now anchored to this self-reported "heavy burden" prevalence rather than an unattributed rule of thumb | Bank of England aggregate DSR distribution still not cross-checked; remains a future step |
| **Rent/mortgage share of income** | Housing costs range from ~20% (owner-occupier, low rate) to ~45% (high-rent renter) | ONS Family Spending / CPI housing costs | [TBC — mean housing cost share by tenure type] | Rent share for Low Savings Renter may be underestimated given 2023–24 rental market | Increase rent range ceiling for renter archetypes using ONS / Rightmove rental tracker |
| **Income volatility** | Irregular Income Worker archetype uses ±30–50% monthly income variation | No direct ONS equivalent; FCA Financial Lives has a "variable income" segment | [TBC — % of UK workforce on zero-hours / gig contracts; income SD estimate] | Volatility range is assumed; no empirical SD fitted | Cross-reference HMRC PAYE / LFS data on zero-hours prevalence; calibrate income SD |
| **Financial vulnerability distribution** | See [docs/fairness_diagnostics.md](fairness_diagnostics.md) for the measured Critical/Vulnerable proportion across the synthetic archetype population | FCA Financial Lives 2024 financial resilience indicator | 25% of UK adults (~13m) have low financial resilience (missed payments, struggling to keep up with commitments, or no savings buffer) | See [docs/fairness_diagnostics.md](fairness_diagnostics.md) for the direct comparison and any remaining gap | Archetype sampling weights not yet re-fitted to close any remaining gap — tracked as a follow-up |
| **Scam category coverage** | Synthetic messages cover: bank impersonation, investment, invoice, romance, delivery parcel, job offer, and lottery/prize | UK Finance Annual Fraud Report | [TBC — category breakdown of APP fraud and other scam types by volume] | Coverage appears broadly aligned; relative frequency of categories not calibrated | Extract UK Finance category proportions; adjust synthetic message generator weights |

---

## 5. Future Validation Plan

The following steps are needed to move from illustrative synthetic assumptions to empirically grounded benchmarks.

### Step 1 — Compare synthetic summary statistics against public sources

**Partially complete (July 2026).** Headline figures from the FCA Financial Lives 2024 key-findings publication and the ONS Family Spending in the UK FYE 2024/2025 bulletin have been extracted and recorded in the benchmark table above, and used to anchor the emergency-runway, essential-spending, and debt-service scoring breakpoints (see [scoring_rationale.md](scoring_rationale.md) Section 3). Bank of England household debt statistics and UK Finance fraud category breakdowns have not yet been extracted — the rent/mortgage share, income volatility, and scam category rows remain `[TBC]`.

### Step 2 — Adjust archetype distributions
Using the gap analysis from Step 1, update the income ranges, savings distributions, debt levels, and essential spending ratios in [`src/moneybuffer/data_generation/households.py`](../src/moneybuffer/data_generation/households.py). Re-run the full pipeline to confirm that the resulting score and band distributions shift in the expected direction. Document the before/after distributions in this file.

### Step 3 — Perform sensitivity analysis on scoring weights
The current resilience score uses fixed weights (30/20/20/20/10 for runway, essential spending, debt service, surplus, credit dependency). These were chosen judgementally. A sensitivity analysis should vary each weight ±5 percentage points and record the effect on band assignment across archetypes. Weights that produce large band-assignment changes for plausible input ranges warrant empirical justification or explicit disclosure.

### Step 4 — Create household percentile ranks
Once archetype distributions are calibrated against public data, compute a percentile rank for each scored household relative to the synthetic population. Surface this in the app as a plain-English statement: for example, "Your resilience score is in the bottom 20% of UK households in this model." This makes the score more interpretable without implying clinical precision.

### Step 5 — Document fairness by archetype
For each of the six archetypes, document:
- mean and standard deviation of the resilience score
- proportion scoring each band (Stable / Watch / Vulnerable / Critical)
- mean scam-risk score
- whether the action plan generates meaningfully different guidance across archetypes

This creates a per-archetype fairness record consistent with the commitments in [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) and provides a reproducible audit trail for future development.

**Status: done.** See [docs/fairness_diagnostics.md](fairness_diagnostics.md) and `scripts/fairness_diagnostics.py`.

---

## Notes

- This document should be updated whenever archetype parameters, scoring weights, or band thresholds are changed.
- No data scraping or automated data downloads are performed by this project. All public benchmark values must be extracted manually from the cited sources and recorded in the table above.
- The benchmark table is intentionally a template at this stage. Completing it is a prerequisite for any version of the app that claims empirical calibration or that is used in a regulated or advisory context.

---

*MoneyBuffer UK is an educational prototype. See [RESPONSIBLE_AI.md](../RESPONSIBLE_AI.md) for full scope, limitations, and prohibited uses.*
