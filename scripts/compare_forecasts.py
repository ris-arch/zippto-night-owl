"""Test four simple forecasts on weeks 5 to 8, which each one is not allowed to see."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from run_all import build  # noqa: E402

weekly = build().sql("""
    SELECT 1 + date_diff('day', DATE '2026-09-28', night_date) // 7 AS week, sum(orders)::DOUBLE AS orders
    FROM store_nights GROUP BY week ORDER BY week""").df()["orders"].to_numpy()

METHODS = {
    "last week": lambda past, ahead: past[-1],
    "2-week average": lambda past, ahead: past[-2:].mean(),
    "4-week average": lambda past, ahead: past[-4:].mean(),
    "straight line": lambda past, ahead: np.polyval(
        np.polyfit(range(len(past)), past, 1), len(past) - 1 + ahead),
}
for name, forecast in METHODS.items():
    misses = [abs(weekly[t] - forecast(weekly[:known], t - known + 1)) / weekly[t]
              for known in range(4, 8) for t in range(known, 8)]
    print(f"{name:15} average miss {np.mean(misses):.1%}, biggest miss {max(misses):.1%}")
