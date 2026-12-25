# Zippto Night Owl: are late-night orders making or losing money?

Data Analyst (Gen AI) Round 2 submission.

**Answer:** night orders lose **Rs 21.5 each** (day orders earn Rs 97.2). Free night delivery lifts night orders per user by 14.9% but the lift fades from +36.6% (week 9) to 0% (week 16) and costs the Rs 25 fee on every order. Recommendation: restore the fee, keep night in Bengaluru (Mumbai on probation), pause Gurugram and Hyderabad, retest in 4 weeks.

## Links
- Report (PDF): `reports/Zippto_Night_Owl_Report.pdf`   |   CFO memo: `reports/CFO_memo.pdf`
- Live dashboard: **<paste Streamlit URL>**

## Layout
| Path | What |
|---|---|
| `src/clean.py` | M1 cleaning; writes `data/clean/*.parquet` and `reports/dq_log.csv` |
| `sql/queries.sql`, `src/answers.py` | M3: the 12 questions as DuckDB SQL; writes `reports/answers.md` |
| `src/margin.py` | M2: margin build-up by hour band and city |
| `src/experiment.py` | M4: randomisation check, effects with CIs, novelty by week |
| `src/scenarios.py`, `src/bonus.py` | break-even and what-if scenarios; bonus (day halo, 4-week forecast) |
| `app/streamlit_app.py` | M5 dashboard (filters: city, hour band, week, experiment group; drill-down) |
| `src/build_report.py` | builds the PDFs from the CSV outputs |

## Run
```
pip install -r requirements.txt statsmodels scipy duckdb reportlab matplotlib
# unzip the dataset into data/raw/ (orders.csv, customers.csv, ... cost_sheet.json)
make run      # cleaning, answers, margin, experiment, report
make app      # dashboard
```
Deploy: push to GitHub, then Streamlit Community Cloud -> New app -> `app/streamlit_app.py`. `data/clean/` and `reports/*.csv` are committed so the app needs no raw data.

## Key decisions
- **Timezone:** `legacy_pos` timestamps end in `Z` = UTC; +5:30 applied before anything else. De-duplication happens after this, because the copies of an order differ by 5:30 until converted.
- **Refunds:** negative rows (`-R` ids, +6h timestamp) are linked to the original order by id, not by time.
- **Night store cost:** 16 stores x 56 nights x Rs 2,300, charged in full to night orders, pooled per city (per city-week in the dashboard).
- **Experiment:** intention-to-treat on all 42,000 assigned users; bootstrap clustered by user for per-order metrics.
