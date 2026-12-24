# Zippto Night Owl

Do midnight-to-4 AM orders make or lose money? Built for India AI Open, Round 2, Data Analyst (Build).

**Answer:** each night order loses ₹21.52, while a day order earns ₹97.17. Night orders cover their own rider and packaging costs, but there are too few of them to pay for keeping stores open. Free delivery brought extra orders at first, but that lift faded to zero by week 8.

- **Dashboard:** https://zippto-night-owl-pyg5e2rbhqqtbzw3vr47qv.streamlit.app/
- **Report and CFO memo:** [report/report.pdf](report/report.pdf)

## Run it

You need Python 3.12.

```bash
pip install -r requirements-dev.txt
python scripts/download_data.py   # official dataset, about 9 MB
python run_all.py                 # clean, cost and answer; writes outputs/
pytest                            # data checks and dashboard checks
python report/build_report.py     # rebuild the PDF
streamlit run app.py              # open the dashboard
```

The dashboard only needs `outputs/`, which is in the repo.

## Where things are

| Path | What it does |
|---|---|
| `sql/01_clean.sql` | Fixes time zones, duplicates, cities and test orders, and links refunds |
| `sql/02_economics.sql` | Works out what each order earns and what each store-night costs |
| `sql/q01.sql` to `q12.sql` | One query per business question |
| `sql/deep_dives/` | Data quality, margin by hour band and city, experiment, break-even, scenarios, forecast |
| `run_all.py` | Runs the SQL in DuckDB and saves the results |
| `scripts/compare_forecasts.py` | Tests four simple forecasts and shows why the chosen one won |
| `app.py` | Streamlit dashboard |
| `.github/workflows/keep-awake.yml` | Visits the dashboard every 4 hours so the free hosting does not put it to sleep |
| `tests/` | Checks the data, the 12 answers and the dashboard filters |

The definitions come from the dataset's `questions.md`. The report lists the choices made where it left room.
