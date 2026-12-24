"""Open the dashboard without a browser and check that the filters change the numbers."""
from datetime import date
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def metrics(app):
    assert not app.exception
    return {m.label: m.value for m in app.metric}


def test_default_view_matches_the_answers():
    shown = metrics(AppTest.from_file(APP, default_timeout=60).run())
    assert shown["Delivered orders"] == "29,343"
    assert shown["Contribution per order"] == "-₹21.52"
    assert shown["On time"] == "80.3%"
    assert shown["Refund rate"] == "2.72%"


def test_filters_change_the_numbers():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.multiselect[0].set_value(["Hyderabad"]).run()
    assert metrics(app)["Contribution per order"] == "-₹52.14"
    app.selectbox[1].set_value("Control").run()
    assert metrics(app)["Contribution per order"] == "₹63.28"
    app.selectbox[1].set_value("Everyone").run()
    app.multiselect[0].set_value(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]).run()
    app.selectbox[0].set_value("Day").run()
    assert metrics(app)["Contribution per order"] == "₹97.17"


def test_no_city_selected_does_not_crash():
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.multiselect[0].set_value([]).run()
    assert not app.exception


def test_date_filter_keeps_only_the_chosen_days():
    orders = pd.read_parquet(Path(APP).parent / "outputs" / "orders.parquet")
    week_one = (orders["period"] == "night") & (pd.to_datetime(orders["order_date"]) <= "2026-10-04")
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.date_input[0].set_value((date(2026, 9, 28), date(2026, 10, 4))).run()
    assert metrics(app)["Delivered orders"] == f"{week_one.sum():,}"
