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
