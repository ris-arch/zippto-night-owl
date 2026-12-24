"""Data checks, plus the 12 answers compared with a separate plain-Python calculation."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from run_all import build  # noqa: E402


@pytest.fixture(scope="module")
def con():
    return build()


def one(con, sql):
    return con.sql(sql).fetchall()[0][0]


def answer(con, number):
    return con.sql((ROOT / "sql" / f"q{number:02}.sql").read_text()).fetchall()


def test_one_row_per_order(con):
    assert one(con, "SELECT count(*) - count(DISTINCT order_id) FROM orders_clean") == 0


def test_copies_agree_after_timezone_fix(con):
    assert one(con, """SELECT count(*) FROM (SELECT order_id FROM orders_typed
        GROUP BY order_id HAVING count(DISTINCT (created_ist, gmv, status, store_id)) > 1)""") == 0


def test_four_cities_and_store_city_matches_customer_city(con):
    assert one(con, "SELECT count(DISTINCT city) FROM orders_clean") == 4
    assert one(con, """SELECT count(*) FROM orders_clean o JOIN customers c USING (customer_id)
        WHERE o.city <> c.city""") == 0


def test_no_night_orders_before_launch(con):
    assert one(con, "SELECT count(*) FROM orders_clean WHERE period = 'night' AND NOT since_launch") == 0


def test_every_refund_has_its_order(con):
    refunds = one(con, "SELECT count(*) FROM orders_dedup WHERE status = 'REFUNDED' AND NOT is_test")
    assert refunds == one(con, "SELECT count(*) FROM refunds_clean")


def test_store_nights(con):
    assert one(con, "SELECT count(*) FROM store_nights") == 16 * 56
    assert one(con, "SELECT sum(orders) FROM store_nights") == one(
        con, "SELECT count(*) FROM order_economics WHERE period = 'night'")


def test_no_orders_lost_in_joins(con):
    assert one(con, "SELECT count(*) FROM order_economics") == one(
        con, "SELECT count(*) FROM orders_clean WHERE since_launch")


# Expected values come from a separate calculation that used no SQL.
@pytest.mark.parametrize("number, expected", [
    (1, [(316981,)]),
    (3, [(16.89,)]),
    (4, [("night", 475.08), ("day", 575.30)]),
    (5, [("night", 80.31), ("day", 66.58)]),
    (6, [("night", -21.52), ("day", 97.17)]),
    (7, [("Hyderabad", -52.14), ("Gurugram", -50.65), ("Mumbai", -9.41), ("Bengaluru", -1.77)]),
    (8, [(8968, 85.72)]),
    (9, [("night", 2.72), ("day", 1.81)]),
    (10, [(3702,)]),
    (11, [(102224,)]),
    (12, [(0.7467, 0.6501, 14.85)]),
])
def test_answers(con, number, expected):
    for got, want in zip(answer(con, number), expected, strict=True):
        for g, w in zip(got, want, strict=True):
            assert g == w if isinstance(w, str) else float(g) == pytest.approx(w, abs=0.006)


def test_net_gmv_by_city(con):
    got = [(city, round(float(gmv))) for _, city, gmv in answer(con, 2)]
    assert got == [("Bengaluru", 32123772), ("Mumbai", 29164027),
                   ("Gurugram", 17017373), ("Hyderabad", 16815853)]


def deep_dive(con, name):
    return con.sql((ROOT / "sql" / "deep_dives" / f"{name}.sql").read_text()).df()


def test_cleaning_steps_join_up(con):
    steps = deep_dive(con, "data_quality")
    assert list(steps["rows_before"][1:]) == list(steps["rows_after"][:-1])
    assert steps["rows_before"][0] == 340249 and steps["rows_after"].iloc[-1] == 316981


def test_band_margins_match_the_answers(con):
    table = deep_dive(con, "margin_by_band_city")
    assert table["contribution"].tolist() == pytest.approx(
        (table["net_revenue"] - table["rider"] - table["packaging"] - table["night_store"]).tolist(), abs=0.03)
    everyone = table[table["city"] == "All cities"].set_index("hour_band")
    assert everyone.loc["00-04", "contribution"] == pytest.approx(-21.52)
    day = everyone.drop("00-04")
    assert (day["contribution"] * day["orders"]).sum() / day["orders"].sum() == pytest.approx(97.17, abs=0.01)


def test_weekly_lift_adds_up_to_q12(con):
    weekly = deep_dive(con, "experiment_weekly")
    assert weekly["free_delivery"].sum() == pytest.approx(0.7467, abs=0.001)
    assert weekly["control"].sum() == pytest.approx(0.6501, abs=0.001)


def test_experiment_confidence_intervals(con):
    """Rebuild one ratio metric (margin per order) by resampling customers at random."""
    import numpy as np
    users = con.sql("""SELECT x.experiment_group AS grp, count(e.order_id) AS n,
        coalesce(sum(e.contribution_before_store), 0)::DOUBLE AS margin
        FROM experiment x LEFT JOIN order_economics e ON e.customer_id = x.customer_id AND e.period = 'night'
        GROUP BY x.experiment_group, x.customer_id""").df()
    rng = np.random.default_rng(1)
    draws = {}
    for grp, part in users.groupby("grp"):
        n, margin = part["n"].to_numpy(), part["margin"].to_numpy()
        picks = rng.integers(0, len(part), (400, len(part)))
        draws[grp] = margin[picks].sum(axis=1) / n[picks].sum(axis=1)
    resampled = (draws["free_delivery"] - draws["control"]).std()
    row = deep_dive(con, "experiment").set_index("metric").loc["margin_per_order"]
    assert (row["ci_high"] - row["ci_low"]) / (2 * 1.96) == pytest.approx(resampled, rel=0.15)
