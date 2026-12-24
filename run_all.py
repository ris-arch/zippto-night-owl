"""Run every SQL file in order and save the results the dashboard and report use."""
import json
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
RAW = Path(os.environ.get("ZIPPTO_RAW", ROOT / "data" / "raw"))
SQL = ROOT / "sql"
OUT = ROOT / "outputs"


def build(raw=RAW):
    """Load the raw files into an in-memory database, then clean and cost them."""
    con = duckdb.connect()
    con.execute(f"CREATE TABLE raw_orders AS FROM read_csv('{raw}/orders.csv', all_varchar = true)")
    con.execute(f"CREATE TABLE customers AS FROM read_csv('{raw}/customers.csv')")
    con.execute(f"CREATE TABLE stores AS FROM read_csv('{raw}/stores.csv')")
    con.execute(f"CREATE TABLE experiment AS FROM read_csv('{raw}/experiment_assignment.csv')")
    con.execute(f"CREATE TABLE rider_costs AS FROM read_csv('{raw}/cost_rider_by_hour.csv')")
    con.execute(f"CREATE TABLE cost_sheet AS FROM read_json('{raw}/cost_sheet.json')")
    con.execute((SQL / "01_clean.sql").read_text())
    con.execute((SQL / "02_economics.sql").read_text())
    return con


def question_of(sql):
    """The first line of each question file is '-- Q1. The question'."""
    return sql.splitlines()[0].removeprefix("-- ")


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "deep_dives").mkdir(exist_ok=True)
    con = build()

    answers = []
    for path in sorted(SQL.glob("q*.sql")):
        sql = path.read_text()
        result = con.sql(sql)
        rows = [dict(zip(result.columns, row)) for row in result.fetchall()]
        answers.append({"id": path.stem, "question": question_of(sql), "rows": rows, "sql": sql})
        print(question_of(sql), "\n   ", rows)
    (OUT / "answers.json").write_text(json.dumps(answers, indent=2, default=float))

    for path in sorted((SQL / "deep_dives").glob("*.sql")):
        result = con.sql(path.read_text())
        print(f"\n{path.stem}\n{result}")
        result.write_csv(str(OUT / "deep_dives" / f"{path.stem}.csv"))

    con.execute(f"""COPY (
        SELECT order_date, order_hour, period, city, store_id, experiment_group, customer_id,
               CAST(gmv AS DOUBLE) AS gmv, CAST(discount AS DOUBLE) AS discount,
               CAST(delivery_fee AS DOUBLE) AS delivery_fee, net_revenue, rider_cost,
               packaging_cost, contribution_before_store,
               delivered_minutes <= promised_minutes AS on_time,
               CAST(coalesce(refund_gmv, 0) AS DOUBLE) AS refund_gmv
        FROM order_economics
        LEFT JOIN (SELECT order_id, sum(refund_gmv) AS refund_gmv FROM refunds_clean GROUP BY order_id)
            USING (order_id)
        ORDER BY order_date, order_hour, order_id
    ) TO '{OUT}/orders.parquet' (COMPRESSION zstd)""")
    con.execute(f"COPY (FROM store_nights ORDER BY ALL) TO '{OUT}/store_nights.parquet' (COMPRESSION zstd)")


if __name__ == "__main__":
    main()
