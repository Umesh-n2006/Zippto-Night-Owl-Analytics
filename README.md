# Zippto Night Owl — Executive Analytics

**Decision:** Night orders are currently contribution-negative after night-store fixed costs. The blanket free-delivery offer increases night-order frequency, but it does not establish profitable or durable habit formation.

## Deliverables
- `analysis.sql` — SQLite cleaning and reproducible answers to all 12 business questions.
- `run.py` — load raw CSVs, execute cleaning/query pipeline, print answer tables.
- `report_stats.py` — data-quality audit, unit economics, user-level experiment readout, weekly novelty trend, bonus analysis, and dashboard export.
- `app.py` — executive-style Streamlit dashboard with city, hour band, week, and experiment filters; drill-down and experiment view.
- `experiment_summary.json` — assignment-level experiment results used in dashboard; generated from the supplied data and audited report output.
- `answers.md` — all 12 answers with SQL, plus cleaning and experiment checks.
- `CFO_memo.md` — one-page executive recommendation, evidence and risks.
- `dashboard_data.csv.gz` — cleaned dashboard facts. Rebuild this from raw data rather than manually editing it.

## Run locally
1. Extract the competition dataset into a folder named `data/` beside the project files.
2. Install dependencies: `pip install -r requirements.txt`
3. Reproduce the SQL answers: `python run.py data`
4. Run the statistical/data-quality report and rebuild dashboard data: `python report_stats.py data`
5. Run the dashboard: `streamlit run app.py`

The experiment analysis uses all assigned customers as the denominator (intent-to-treat), including zero-order users. Filtered dashboard order views do not change the experiment summary.

## Metric definitions
- Night: order placed from 00:00 through 03:59 IST.
- Launch: 28 September 2026 00:00 IST onward.
- Net GMV: delivered order GMV less linked refunds.
- Net revenue: 22% × (GMV − discount) + delivery fee.
- Variable cost: rider cost by order hour + ₹7 packaging.
- Contribution: net revenue − variable cost − allocated night-store fixed cost.
- Fixed store cost: ₹2,300 per night-enabled store per night, including nights with zero orders; spread across the relevant store/city night orders.

## AI judgment and validation
AI assistance was used for code review, SQL/Python drafting, dashboard layout and report structure. The final result was checked by executing the SQL against the provided raw dataset, reproducing the 12 answer tables, running the data-quality and experiment scripts, and cross-checking headline values. AI-generated assumptions are not treated as facts; fixed-cost allocation, refund sensitivity and experiment uncertainty are explicitly documented. A known first-draft error was a report script that accepted a dataset directory but hardcoded the customer CSV path; this was corrected and retested.

## Limitations / risks
- The provided cost sheet is a simplified contribution model; it does not include every potential operational or customer-lifetime cost.
- Refunds are linked and reported in net GMV/refund rate; the provided core contribution calculation follows the brief's stated net-revenue and cost formula, with refund-deducted margin shown as a sensitivity.
- Signup dates differ slightly between experiment groups (about 2.95 days, p≈0.009); randomization checks are broadly balanced, but this should be acknowledged and a pre-period adjustment used as a sensitivity check.
- The weekly novelty signal is descriptive. Eight post-launch weeks are not enough to prove long-term habit retention.
