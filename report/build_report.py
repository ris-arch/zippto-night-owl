"""Fill report.md with the saved answers and queries, then make report.pdf."""
import json
from pathlib import Path

import markdown
from weasyprint import HTML

HERE = Path(__file__).resolve().parent
CSS = """
@page { size: A4; margin: 17mm 18mm; @bottom-right { content: counter(page); font: 9pt sans-serif; color: #666; } }
body { font: 10.3pt/1.45 'Noto Sans', 'DejaVu Sans', sans-serif; color: #191919; }
h1 { font-size: 17pt; margin: 0 0 8pt; } h1 ~ h1 { margin-top: 18pt; } h3 { font-size: 10.5pt; margin: 12pt 0 4pt; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; }
th, td { border-bottom: 1px solid #ddd; padding: 4pt 6pt; text-align: left; vertical-align: top; }
pre { background: #f5f5f5; padding: 7pt; font: 7.8pt/1.35 monospace; white-space: pre-wrap; }
.page { break-after: page; }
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
text = (HERE / "report.md").read_text().replace("{{ANSWERS}}", table).replace("{{QUERIES}}", queries)
html = markdown.markdown(text, extensions=["tables", "fenced_code"])
HTML(string=f"<style>{CSS}</style>{html}").write_pdf(HERE / "report.pdf")
