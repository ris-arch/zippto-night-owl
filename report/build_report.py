"""Fill report.md with the saved answers and queries, then make report.pdf."""
import json
from pathlib import Path

import markdown
import pandas as pd
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
CSS = """
@page { size: A4; margin: 17mm 18mm; @bottom-right { content: counter(page); font: 9pt sans-serif; color: #666; } }
body { font: 9.8pt/1.42 'Noto Sans', 'DejaVu Sans', sans-serif; color: #191919; }
h1 { font-size: 17pt; margin: 0 0 8pt; } h1 ~ h1 { margin-top: 18pt; } h3 { font-size: 10.5pt; margin: 12pt 0 4pt; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; }
th, td { border-bottom: 1px solid #ddd; padding: 3.5pt 5pt; text-align: left; vertical-align: top; }
pre { background: #f5f5f5; padding: 7pt; font: 7.8pt/1.35 monospace; white-space: pre-wrap; }
.page { break-after: page; }
h1, h1 + p, p:has(+ table) { break-after: avoid; }
tr { break-inside: avoid; } table { break-inside: avoid; }
"""


def number(value):
    return f"₹{value:,.2f}".replace("₹-", "-₹")


def answer_rows(items):
    a = {item["id"]: item["rows"] for item in items}
    pair = lambda rows, key, show: "; ".join(f"{r['period'].title()} {show(r[key])}" for r in rows)
    percent = lambda v: f"{v:.2f}%"
    exp = a["q12"][0]
    return {
        "q01": f"{a['q01'][0]['delivered_orders']:,}",
        "q02": "; ".join(f"{r['city_rank']}. {r['city']} ₹{r['net_gmv'] / 1e7:.2f} crore" for r in a["q02"]),
        "q03": percent(a["q03"][0]["night_share_pct"]),
        "q04": pair(a["q04"], "avg_order_value", number),
        "q05": pair(a["q05"], "on_time_pct", percent),
        "q06": pair(a["q06"], "contribution_per_order", number),
        "q07": "; ".join(f"{r['city']} {number(r['contribution_per_night_order'])}" for r in a["q07"]),
        "q08": f"{percent(a['q08'][0]['repeat_rate_pct'])} of {a['q08'][0]['night_customers']:,} night customers",
        "q09": pair(a["q09"], "refund_rate_pct", percent),
        "q10": f"{a['q10'][0]['duplicate_rows_removed']:,}",
        "q11": f"{a['q11'][0]['utc_rows']:,}",
        "q12": f"Free delivery {exp['free_delivery_per_user']:.3f}; control {exp['control_per_user']:.3f}; "
               f"lift {exp['lift_pct']:.2f}%",
    }


items = json.loads((HERE.parent / "outputs" / "answers.json").read_text())
rows = answer_rows(items)
table = "| Question | Answer | Query |\n|---|---|---|\n" + "\n".join(
    f"| {i['question']} | **{rows[i['id']]}** | `{i['id']}.sql` |" for i in items)
queries = "\n\n".join(f"### {i['id']}.sql\n\n```\n{i['sql'].strip()}\n```" for i in items)


def deep_dive(name):
    return pd.read_csv(HERE.parent / "outputs" / "deep_dives" / f"{name}.csv")


def show(value):
    if isinstance(value, float):
        return f"{value:,.4f}" if abs(value) < 1 and round(value, 2) != value else f"{value:,.2f}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def to_table(data, text_columns=1):
    """Turn a data frame into a markdown table, with number columns on the right."""
    lines = ["| " + " | ".join(data.columns) + " |",
             "|" + "---|" * text_columns + "---:|" * (len(data.columns) - text_columns)]
    for row in data.itertuples(index=False):
        lines.append("| " + " | ".join(show(v) for v in row) + " |")
    return "\n".join(lines)


def supporting_tables():
    quality = deep_dive("data_quality").drop(columns="step")
    quality = quality[["issue", "fix", "rows_affected", "rows_before", "rows_after"]]
    quality.columns = ["Problem", "Fix", "Rows affected", "Rows before", "Rows after"]

    margins = deep_dive("margin_by_band_city")
    build_up = margins[margins["city"] == "All cities"].drop(columns=["city", "delivery_fee"])
    build_up.columns = ["Hours", "Orders", "GMV", "Discount", "Net revenue", "Rider", "Packaging",
                        "Night store", "Margin"]
    by_city = margins.pivot(index="hour_band", columns="city", values="contribution")
    by_city = by_city[["Bengaluru", "Mumbai", "Gurugram", "Hyderabad", "All cities"]].reset_index()
    by_city = by_city.rename(columns={"hour_band": "Hours"})

    balance = deep_dive("experiment_balance")
    for group in ("free_delivery", "control"):
        balance[group] = balance[group].map("{:,.10g}".format)
    balance.columns = ["Check", "Free delivery", "Control", "z-score"]

    names = {"conversion": "Share of users who ordered at night", "frequency": "Night orders per night buyer",
             "night_orders": "Night orders per user", "aov": "Average night order value (₹)",
             "margin_per_order": "Margin per night order (₹)", "margin_per_user": "Night margin per user (₹)",
             "day_orders": "Day orders per user"}
    effect = deep_dive("experiment")
    effect = pd.DataFrame({
        "Measure": effect["metric"].map(names),
        "Clear effect?": effect["significant"].map({True: "Yes", False: "No"}),
        "Free delivery": effect["free_delivery"].map("{:.3f}".format),
        "Control": effect["control"].map("{:.3f}".format),
        "Change": effect["change_pct"].map("{:+.2f}%".format),
        "95% range of difference": [f"{r.ci_low:+.3f} to {r.ci_high:+.3f}" for r in effect.itertuples()],
    })
    weekly = deep_dive("experiment_weekly")
    weekly = pd.DataFrame({
        "Week": weekly["week"], "Free delivery": weekly["free_delivery"], "Control": weekly["control"],
        "Lift": weekly["lift_pct"].map(lambda v: f"{v + 0:+.1f}%" if v else "0.0%"),
        "95% range": [f"{r.ci_low_pct:+.1f}% to {r.ci_high_pct:+.1f}%" for r in weekly.itertuples()],
    })
    habit = deep_dive("night_users_by_day")
    for column in habit.columns[2:]:
        habit[column] = habit[column].map("{:.3f}".format)
    habit.columns = ["Customers", "Users", "Day orders before", "Day orders after", "Change", "95% low", "95% high"]
    forecast = deep_dive("forecast")
    forecast = forecast[forecast["city"] == "All cities"].drop(columns="city")
    forecast["orders_per_store_night"] = forecast["orders_per_store_night"].map("{:.1f}".format)
    forecast.columns = ["Week starting", "Night orders", "Low", "High", "Orders per store-night"]
    return {
        "data_quality": to_table(quality, 2), "margin_build_up": to_table(build_up),
        "margin_by_city": to_table(by_city), "experiment_balance": to_table(balance),
        "experiment": to_table(effect, 2), "experiment_weekly": to_table(weekly),
        "night_users_by_day": to_table(habit), "forecast": to_table(forecast),
    }


text = (HERE / "report.md").read_text()
for name, content in {"ANSWERS": table, "QUERIES": queries, **supporting_tables()}.items():
    text = text.replace("{{" + name + "}}", content)
assert "{{" not in text, "report.md has a placeholder that was not filled"
html = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
HTML(string=f"<style>{CSS}</style>{html}").write_pdf(HERE / "report.pdf")
