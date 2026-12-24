"""Open the dashboard without a browser and check that the filters change the numbers."""
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def app():
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()


def metrics(app):
    assert not app.exception
    return {m.label: m.value for m in app.metric}


def pick(widgets, label, value):
    next(w for w in widgets if w.label == label).set_value(value).run()


def test_default_view_matches_the_answers(app):
    shown = metrics(app)
    assert shown["Delivered orders"] == "29,343"
    assert shown["Margin per order"] == "-₹21.52"
    assert shown["On time"] == "80.3%"
    assert shown["Refund rate"] == "2.72%"
    assert shown["Repeat rate"] == "85.7%"


def test_city_and_group_filters(app):
    pick(app.multiselect, "City", ["Hyderabad"])
    assert metrics(app)["Margin per order"] == "-₹52.14"
    pick(app.selectbox, "Experiment group", "Control")
    assert metrics(app)["Margin per order"] == "₹63.28"


def test_hour_band_filter(app):
    pick(app.multiselect, "Hour band (IST)", ["04-08", "08-12", "12-16", "16-20", "20-24"])
    assert metrics(app)["Margin per order"] == "₹97.17"
    assert metrics(app)["Delivered orders"] == "144,383"


def test_week_filter(app):
    orders = pd.read_parquet(ROOT / "outputs" / "orders.parquet")
    week_one = (orders["period"] == "night") & (pd.to_datetime(orders["order_date"]) <= "2026-10-04")
    pick(app.select_slider, "Weeks since launch", (1, 1))
    assert metrics(app)["Delivered orders"] == f"{week_one.sum():,}"


def test_drill_down_adds_up(app):
    def table():
        return next(d.value for d in app.dataframe if "Repeat rate %" in d.value.columns)

    cities = table()
    pick(app.selectbox, "Open a city", "Hyderabad")
    stores = table()
    assert stores["Orders"].sum() == cities.loc["Hyderabad", "Orders"]
    pick(app.selectbox, "Open a store", stores.index[0])
    days = table()
    assert len(days) == 56
    assert days["Orders"].sum() == stores["Orders"].iloc[0]
    metrics(app)


@pytest.mark.parametrize("label", ["City", "Hour band (IST)"])
def test_empty_filter_does_not_crash(app, label):
    pick(app.multiselect, label, [])
    assert not app.exception
