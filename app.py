"""Zippto Night Owl dashboard. Reads the files run_all.py saved in outputs/."""
import json
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

OUT = Path(__file__).resolve().parent / "outputs"
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
BANDS = ["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]
CITY_COLOURS = alt.Scale(domain=CITIES, range=["#257de0", "#f47230", "#00b894", "#f2a600"])
GAIN_LOSS = alt.condition(alt.datum.value < 0, alt.value("#ec4647"), alt.value("#257de0"))
INK = "#191919"

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")


@st.cache_data
def load():
    orders = pd.read_parquet(OUT / "orders.parquet")
    nights = pd.read_parquet(OUT / "store_nights.parquet").rename(columns={"night_date": "order_date"})
    for table in (orders, nights):
        table["order_date"] = pd.to_datetime(table["order_date"])
        table["week"] = (table["order_date"] - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
    orders["band"] = orders["order_hour"].map(lambda hour: BANDS[hour // 4])
    return orders, nights


def deep_dive(name):
    return pd.read_csv(OUT / "deep_dives" / f"{name}.csv")


def rupees(value, decimals=0):
    return f"{'-' if value < 0 else ''}₹{abs(value):,.{decimals}f}"


def repeat_rate(orders):
    """Of the customers in this selection, the share with 2 or more orders."""
    return (orders.groupby("customer_id").size() >= 2).mean()


def summary(orders, nights, by):
    """The main numbers for each city, store or date. Pass empty nights to leave out store cost."""
    groups = orders.groupby(by)
    table = pd.DataFrame({
        "Orders": groups.size(),
        "GMV": groups["gmv"].sum(),
        "Average order value": groups["gmv"].mean(),
        "On time %": 100 * groups["on_time"].mean(),
        "Repeat rate %": 100 * groups[["customer_id"]].apply(repeat_rate),
    })
    store_cost = nights.groupby(by)["store_cost"].sum().reindex(table.index, fill_value=0)
    table["Margin per order"] = (groups["contribution_before_store"].sum() - store_cost) / table["Orders"]
    return table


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
    parts["Margin per order"] = sum(parts.values())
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


def city_lines(data, column, title):
    return alt.Chart(data).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=60)).encode(
        x=alt.X("week:O", title="Week since launch", axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{column}:Q", title=title, scale=alt.Scale(zero=True)),
        color=alt.Color("city:N", scale=CITY_COLOURS, title=None, legend=alt.Legend(orient="top", columns=2)),
        tooltip=["city:N", "week:O", alt.Tooltip(f"{column}:Q", format=",.1f")],
    ).properties(height=300)


def explore(orders, nights):
    a, b, c, d = st.columns([2, 1.6, 1.4, 1.2])
    cities = a.multiselect("City", CITIES, default=CITIES)
    bands = b.multiselect("Hour band (IST)", BANDS, default=["00-04"])
    first, last = c.select_slider("Weeks since launch", options=range(1, 9), value=(1, 8))
    group = d.selectbox("Experiment group", ["Everyone", "Free delivery", "Control"])

    orders = orders[orders["city"].isin(cities) & orders["band"].isin(bands) & orders["week"].between(first, last)]
    if group != "Everyone":
        orders = orders[orders["experiment_group"] == group.lower().replace(" ", "_")]
    if orders.empty:
        st.info("No orders match these filters.")
        return
    nights = nights[nights["city"].isin(cities) & nights["week"].between(first, last)]
    # Night stores serve both experiment groups, so their cost cannot be pinned on one group.
    if group != "Everyone" or "00-04" not in bands:
        nights = nights.iloc[0:0]
    store_cost = nights["store_cost"].sum()
    total = orders["contribution_before_store"].sum() - store_cost

    k = st.columns(4)
    k[0].metric("Delivered orders", f"{len(orders):,}")
    k[1].metric("GMV", f"₹{orders['gmv'].sum() / 1e7:.2f} crore")
    k[2].metric("Average order value", rupees(orders["gmv"].mean()))
    k[3].metric("Margin per order", rupees(total / len(orders), 2))
    k = st.columns(4)
    k[0].metric("Repeat rate", f"{repeat_rate(orders):.1%}", help="Customers with 2 or more orders in this selection")
    k[1].metric("On time", f"{orders['on_time'].mean():.1%}")
    k[2].metric("Refund rate", f"{orders['refund_gmv'].sum() / orders['gmv'].sum():.2%}")
    k[3].metric("Total margin", f"{rupees(total / 1e5, 2)} lakh")
    if group != "Everyone" and "00-04" in bands:
        st.caption("Margin leaves out night store cost here, because the stores serve both experiment groups.")

    by_city = summary(orders, nights, "city")
    left, right = st.columns(2)
    with left:
        st.subheader("Where the money goes on an average order")
        parts = margin_parts(orders, store_cost)
        st.altair_chart(signed_bars(parts, "part", parts["part"].tolist()), width="stretch")
    with right:
        st.subheader("Margin per order, by city")
        bars = by_city["Margin per order"].rename("value").reset_index()
        st.altair_chart(signed_bars(bars, "city", CITIES), width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("Orders per week")
        weekly = orders.groupby(["week", "city"]).size().reset_index(name="orders")
        st.altair_chart(city_lines(weekly, "orders", "Orders"), width="stretch")
    with right:
        st.subheader("Night orders per store, per night")
        if nights.empty:
            st.info("Choose the 00-04 band and Everyone to see this chart.")
        else:
            at_night = orders[orders["period"] == "night"]
            demand = (at_night.groupby(["week", "city"]).size() / nights.groupby(["week", "city"]).size())
            chart = city_lines(demand.dropna().reset_index(name="orders"), "orders", "Orders per store-night")
            needed = nights["store_cost"].mean() / at_night["contribution_before_store"].mean()
            rule = alt.Chart(pd.DataFrame({"y": [needed], "text": [f"Break-even: {needed:.0f} orders"]}))
            chart += rule.mark_rule(color=INK, strokeWidth=1.5).encode(y="y:Q")
            chart += rule.mark_text(align="right", dy=-9, color=INK).encode(
                y="y:Q", x=alt.value("width"), text="text:N")
            st.altair_chart(chart, width="stretch")

    drill_down(orders, nights, by_city)


def drill_down(orders, nights, by_city):
    st.subheader("Drill down: city, then store, then day")
    a, b = st.columns(2)
    city = a.selectbox("Open a city", ["All cities", *[c for c in CITIES if c in by_city.index]])
    if city == "All cities":
        b.selectbox("Open a store", ["Choose a city first"], disabled=True)
        table = by_city
    else:
        orders, nights = orders[orders["city"] == city], nights[nights["city"] == city]
        store = b.selectbox("Open a store", ["All stores", *sorted(orders["store_id"].unique())])
        if store == "All stores":
            table = summary(orders, nights, "store_id")
        else:
            table = summary(orders[orders["store_id"] == store], nights[nights["store_id"] == store], "order_date")
            table.index = table.index.strftime("%a %d %b")
    st.dataframe(table.style.format({
        "Orders": "{:,}", "GMV": "₹{:,.0f}", "Average order value": "₹{:,.0f}",
        "On time %": "{:.1f}", "Repeat rate %": "{:.1f}", "Margin per order": lambda v: rupees(v, 2),
    }), width="stretch")
    st.caption("The table follows the filters at the top of the page.")


def experiment():
    st.caption("All customers and all 8 weeks. The filters on the first tab do not change this page.")
    st.subheader("Free delivery's extra orders faded to nothing by week 8")
    weekly = deep_dive("experiment_weekly")
    base = alt.Chart(weekly).encode(x=alt.X("week:O", title="Week since launch", axis=alt.Axis(labelAngle=0)))
    band = base.mark_area(color="#257de0", opacity=0.15).encode(
        y=alt.Y("ci_low_pct:Q", title="Extra night orders vs control (%)"), y2="ci_high_pct:Q")
    line = base.mark_line(color="#257de0", strokeWidth=2, point=alt.OverlayMarkDef(size=70, color="#257de0")).encode(
        y="lift_pct:Q", tooltip=["week:O", "lift_pct:Q", "ci_low_pct:Q", "ci_high_pct:Q"])
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=INK).encode(y="y:Q")
    labels = base.transform_filter("datum.week == 1 || datum.week == 8").mark_text(dy=-14, color=INK).encode(
        y="lift_pct:Q", text=alt.Text("lift_pct:Q", format=".0f"))
    st.altair_chart((band + zero + line + labels).properties(height=320), width="stretch")
    st.caption("The shaded area is the 95% range. In weeks 7 and 8 it includes zero.")

    st.subheader("Effect on each measure")
    names = {"conversion": "Users who ordered at night (share)", "frequency": "Night orders per night buyer",
             "night_orders": "Night orders per user", "aov": "Average order value (₹)",
             "margin_per_order": "Margin per night order (₹)", "margin_per_user": "Night margin per user (₹)",
             "day_orders": "Day orders per user"}
    table = deep_dive("experiment")
    st.dataframe(pd.DataFrame({
        "Measure": table["metric"].map(names),
        "Free delivery": table["free_delivery"].map("{:,.3f}".format),
        "Control": table["control"].map("{:,.3f}".format),
        "Change": table["change_pct"].map("{:+.2f}%".format),
        "95% range of the difference": [f"{r.ci_low:+,.3f} to {r.ci_high:+,.3f}" for r in table.itertuples()],
        "Clear effect?": table["significant"].map({True: "Yes", False: "No, could be chance"}),
    }), hide_index=True, width="stretch")
    st.caption("Margin is before night store cost, because both groups share the stores.")

    st.subheader("Was the split fair?")
    st.dataframe(deep_dive("experiment_balance").rename(columns={
        "check_name": "Before launch", "free_delivery": "Free delivery", "control": "Control",
        "z_score": "z-score"}), hide_index=True, width="stretch")
    lift = deep_dive("experiment_adjusted")["adjusted_lift_pct"][0]
    st.caption(f"Orders and spend match. Slightly more free-delivery users had ordered before (z above 1.96). "
               f"Adjusting for that gives a lift of {lift:.2f}%, almost the same as the 14.85% unadjusted.")


def decision():
    st.caption("All customers and all 8 weeks. The filters on the first tab do not change this page.")
    st.subheader("Margin per order, by hour band and city (₹)")
    margins = deep_dive("margin_by_band_city").pivot(index="hour_band", columns="city", values="contribution")
    st.dataframe(margins[[*CITIES, "All cities"]].rename_axis("Hour band").style.format("{:,.2f}"), width="stretch")
    st.caption("Only the midnight-to-4 AM band loses money. It includes night store cost.")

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

    st.subheader("Bonus: night orders expected in the next 4 weeks if nothing changes")
    ahead = deep_dive("forecast")
    ahead["range"] = [f"{r.forecast_orders:,} ({r.low:,} to {r.high:,})" for r in ahead.itertuples()]
    ahead = ahead.pivot(index="week_starting", columns="city", values="range")[[*CITIES, "All cities"]]
    st.dataframe(ahead.rename_axis("Week starting"), width="stretch")
    st.caption("Repeats the latest week, which was the most accurate of four simple methods on weeks 5 to 8. "
               "The range is the biggest miss in that test. It does not allow for holidays or a change in the fee.")

    st.subheader("Bonus: do night users order more during the day too?")
    st.markdown("**No sign of it.** Their day orders stayed flat after launch.")
    st.dataframe(deep_dive("night_users_by_day").rename(columns={
        "customers": "Customers", "users": "Users", "day_orders_before": "Day orders each, before",
        "day_orders_after": "Day orders each, after", "change": "Change", "ci_low": "95% low",
        "ci_high": "95% high"}), hide_index=True, width="stretch")


def data_quality():
    st.subheader("What was wrong with the data, and the fix")
    st.dataframe(deep_dive("data_quality").rename(columns={
        "step": "Step", "issue": "Problem", "rows_affected": "Rows affected", "fix": "Fix",
        "rows_before": "Rows before", "rows_after": "Rows after"}), hide_index=True, width="stretch")
    utc = deep_dive("utc_effect").iloc[0]
    st.markdown(f"**Why the time fix matters:** without it, {utc.orders_in_wrong_period:,} orders since launch "
                f"would be counted in the wrong period, and there would be {utc.night_orders_if_ignored:,} "
                f"night orders instead of {utc.night_orders_fixed:,}.")


def answers():
    st.caption("Final answers on cleaned data. The filters on the first tab do not change them.")
    for item in json.loads((OUT / "answers.json").read_text()):
        st.markdown(f"**{item['question']}**")
        st.dataframe(pd.DataFrame(item["rows"]), hide_index=True, width="content")
        with st.expander("SQL"):
            st.code(item["sql"], language="sql")


st.title("Zippto Night Owl: do late-night orders make money?")
st.markdown("**No.** Each night order loses ₹21.52, while a day order earns ₹97.17. There are too few night orders "
            "to pay for keeping stores open, and the lift from free delivery faded to nothing by week 8.")
all_orders, all_nights = load()
pages = st.tabs(["Explore", "Experiment", "The decision", "Data quality", "12 answers and SQL"])
with pages[0]:
    explore(all_orders, all_nights)
for tab, page in zip(pages[1:], [experiment, decision, data_quality, answers]):
    with tab:
        page()
