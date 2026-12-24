"""Zippto Night Owl dashboard. Reads the files run_all.py saved in outputs/."""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

OUT = Path(__file__).resolve().parent / "outputs"
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
CITY_COLOURS = alt.Scale(domain=CITIES, range=["#257de0", "#f47230", "#00b894", "#f2a600"])
GAIN_LOSS = alt.condition(alt.datum.value < 0, alt.value("#ec4647"), alt.value("#257de0"))
INK = "#191919"

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")


@st.cache_data
def load():
    orders = pd.read_parquet(OUT / "orders.parquet")
    nights = pd.read_parquet(OUT / "store_nights.parquet")
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    nights["night_date"] = pd.to_datetime(nights["night_date"])
    orders["week"] = orders["order_date"].dt.to_period("W").dt.start_time
    nights["week"] = nights["night_date"].dt.to_period("W").dt.start_time
    return orders, nights


def deep_dive(name):
    return pd.read_csv(OUT / "deep_dives" / f"{name}.csv")


def rupees(value, decimals=0):
    return f"{'-' if value < 0 else ''}₹{abs(value):,.{decimals}f}"


def margin_parts(orders, store_cost):
    """Split the average order into what it earns and what it costs."""
    n = len(orders)
    parts = {
        "Margin on goods": (orders["net_revenue"] - orders["delivery_fee"]).sum() / n,
        "Delivery fee": orders["delivery_fee"].sum() / n,
        "Rider": -orders["rider_cost"].sum() / n,
        "Packaging": -orders["packaging_cost"].sum() / n,
        "Night store": -store_cost / n,
    }
    parts["Contribution"] = sum(parts.values())
    return pd.DataFrame({"part": parts.keys(), "value": parts.values()})


def signed_bars(data, category, order):
    """Horizontal bars, blue for a gain and red for a loss, with the value at the end."""
    data = data.assign(text=[rupees(v, 2) for v in data["value"]])
    base = alt.Chart(data).encode(
        y=alt.Y(f"{category}:N", sort=order, title=None),
        x=alt.X("value:Q", title="₹ per order", scale=alt.Scale(padding=45)),
        tooltip=[alt.Tooltip(f"{category}:N", title="Item"), alt.Tooltip("text:N", title="Per order")],
    )
    bars = base.mark_bar(size=18, cornerRadiusEnd=4).encode(color=GAIN_LOSS)
    gains = base.transform_filter("datum.value >= 0").mark_text(align="left", dx=5, color=INK).encode(text="text:N")
    losses = base.transform_filter("datum.value < 0").mark_text(align="right", dx=-5, color=INK).encode(text="text:N")
    return (bars + gains + losses).properties(height=40 * len(data) + 40)


def overview(orders, nights):
    a, b, c, d = st.columns([2.2, 1.4, 1.2, 1.4])
    cities = a.multiselect("City", CITIES, default=CITIES)
    first, last = orders["order_date"].min().date(), orders["order_date"].max().date()
    dates = b.date_input("Dates", (first, last), min_value=first, max_value=last)
    period = c.selectbox("Time of day", ["Night", "Day", "Night and day"])
    group = d.selectbox("Experiment group", ["Everyone", "Free delivery", "Control"])

    if len(dates) != 2:
        st.info("Pick an end date to update the charts.")
        return
    start, end = map(pd.Timestamp, dates)
    orders = orders[orders["city"].isin(cities) & orders["order_date"].between(start, end)]
    nights = nights[nights["city"].isin(cities) & nights["night_date"].between(start, end)]
    if group != "Everyone":
        orders = orders[orders["experiment_group"] == group.lower().replace(" ", "_")]
    if period != "Night and day":
        orders = orders[orders["period"] == period.lower()]
    if orders.empty:
        st.info("No orders match these filters.")
        return

    # Stores open for everybody, so their cost cannot be pinned on one experiment group.
    charge_store = group == "Everyone" and period != "Day"
    store_cost = nights["store_cost"].sum() if charge_store else 0
    total = orders["contribution_before_store"].sum() - store_cost
    label = "Contribution" if group == "Everyone" or period == "Day" else "Contribution before store cost"

    k = st.columns(6)
    k[0].metric("Delivered orders", f"{len(orders):,}")
    k[1].metric("Average order value", rupees(orders["gmv"].mean()))
    k[2].metric("On time", f"{orders['on_time'].mean():.1%}")
    k[3].metric("Refund rate", f"{orders['refund_gmv'].sum() / orders['gmv'].sum():.2%}")
    k[4].metric("Contribution per order", rupees(total / len(orders), 2))
    k[5].metric("Total contribution", f"{rupees(total / 1e5, 2)} lakh")
    if label != "Contribution":
        st.caption("With one experiment group selected, contribution leaves out night store cost, "
                   "because the stores serve both groups.")

    left, right = st.columns(2)
    with left:
        st.subheader("Where the money goes on an average order")
        parts = margin_parts(orders, store_cost)
        st.altair_chart(signed_bars(parts, "part", parts["part"].tolist()), width="stretch")
    with right:
        st.subheader(f"{label} per order, by city")
        by_city = orders.groupby("city")["contribution_before_store"].agg(["sum", "size"])
        costs = nights.groupby("city")["store_cost"].sum() if charge_store else 0
        by_city["value"] = (by_city["sum"] - costs) / by_city["size"]
        st.altair_chart(signed_bars(by_city.reset_index(), "city", CITIES), width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("Orders per week")
        weekly = orders.groupby(["week", "city"]).size().reset_index(name="orders")
        st.altair_chart(city_lines(weekly, "orders", "Orders"), width="stretch")
    with right:
        st.subheader("Night orders per store, per night")
        if period == "Day":
            st.info("Choose Night to see this chart.")
        else:
            at_night = orders[orders["period"] == "night"]
            if at_night.empty:
                st.info("No night orders match these filters.")
                return
            per_week = at_night.groupby(["week", "city"]).size()
            store_nights = nights.groupby(["week", "city"]).size()
            demand = (per_week / store_nights).dropna().reset_index(name="orders")
            chart = city_lines(demand, "orders", "Orders per store-night")
            if group == "Everyone":
                needed = nights["store_cost"].mean() / at_night["contribution_before_store"].mean()
                rule = alt.Chart(pd.DataFrame({"y": [needed], "text": [f"Break-even: {needed:.0f} orders"]}))
                chart += rule.mark_rule(color=INK, strokeWidth=1.5).encode(y="y:Q")
                chart += rule.mark_text(align="right", dy=-9, color=INK).encode(
                    y="y:Q", x=alt.value("width"), text="text:N")
            st.altair_chart(chart, width="stretch")

    with st.expander("See the numbers behind these charts"):
        table = by_city[["size", "value"]].rename(columns={"size": "orders", "value": "contribution per order"})
        st.dataframe(table.round(2))
        st.dataframe(weekly.pivot(index="week", columns="city", values="orders"))


def city_lines(data, column, title):
    weeks = [alt.DateTime(year=w.year, month=w.month, date=w.day) for w in sorted(data["week"].unique())]
    return alt.Chart(data).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=60)).encode(
        x=alt.X("week:T", title="Week starting", axis=alt.Axis(format="%d %b", grid=False, values=weeks)),
        y=alt.Y(f"{column}:Q", title=title, scale=alt.Scale(zero=True)),
        color=alt.Color("city:N", scale=CITY_COLOURS, title=None, legend=alt.Legend(orient="top", columns=2)),
        tooltip=["city:N", alt.Tooltip("week:T", format="%d %b"), alt.Tooltip(f"{column}:Q", format=",.1f")],
    ).properties(height=300)


def decision():
    st.caption("All customers and all 8 weeks. The filters on the first tab do not change this page.")
    st.subheader("Free delivery brings more night orders but earns less")
    x = deep_dive("experiment").set_index("metric")
    names = {"night_orders": "Night orders per user", "night_contribution": "Night contribution per user (₹)",
             "day_orders": "Day orders per user"}
    cols = st.columns(3)
    for col, (key, name) in zip(cols, names.items()):
        row = x.loc[key]
        col.metric(name, f"{row.free_delivery:.2f}", f"{row.difference:+.2f} vs control ({row.control:.2f})")
        clear = "a real difference" if row.ci_low * row.ci_high > 0 else "could be chance"
        col.caption(f"95% range of the difference: {row.ci_low:+.2f} to {row.ci_high:+.2f}, {clear}")
    st.caption("Per assigned user, including users who never ordered. Contribution is before night store cost.")

    st.subheader("Night orders each store needs to break even")
    st.dataframe(deep_dive("break_even").rename(columns={
        "city": "City", "orders_per_store_night": "Orders per store-night now",
        "contribution_now": "₹ per order now", "break_even_now": "Break-even now",
        "orders_with_fee": "Expected orders with fee",
        "contribution_with_fee": "₹ per order with fee", "break_even_with_fee": "Break-even with fee"}),
        hide_index=True, width="stretch")

    st.subheader("What the same 8 weeks would have earned (₹)")
    money = deep_dive("scenarios").rename(columns={
        "city": "City", "as_run": "As it ran", "fee_for_all": "Fee for everyone",
        "fee_2_stores_keep_100pct": "Fee, 2 stores, keep all orders",
        "fee_2_stores_keep_80pct": "Fee, 2 stores, keep 80%",
        "fee_2_stores_keep_60pct": "Fee, 2 stores, keep 60%"})
    st.dataframe(money.style.format(lambda v: rupees(v), subset=money.columns[1:]), hide_index=True, width="stretch")
    st.caption("Stopping night delivery in a city would earn ₹0. How many orders survive with fewer stores "
               "is an assumption, not something the data shows.")


def answers():
    st.caption("Final answers on cleaned data. The filters on the first tab do not change them.")
    for item in json.loads((OUT / "answers.json").read_text()):
        st.markdown(f"**{item['question']}**")
        st.dataframe(pd.DataFrame(item["rows"]), hide_index=True, width="content")
        with st.expander("SQL"):
            st.code(item["sql"], language="sql")


st.title("Zippto Night Owl: do late-night orders make money?")
st.markdown("**Not yet.** Each night order loses ₹21.52, while a day order earns ₹97.17. "
            "The orders cover their own costs, but there are too few of them to pay for keeping stores open.")
all_orders, all_nights = load()
tab_overview, tab_decision, tab_answers = st.tabs(["Explore", "The decision", "12 answers and SQL"])
with tab_overview:
    overview(all_orders, all_nights)
with tab_decision:
    decision()
with tab_answers:
    answers()
