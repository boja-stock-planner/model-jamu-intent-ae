import math
from collections import defaultdict
from datetime import timedelta

# Baseline forecast for /forecast (rencana-teknis 5.2 F1, 5.4): MA-3 and damped Holt on
# WEEKLY totals per product, compared by walk-forward one-step error.
#
# This is the AE stand-in behind the interface the DS function will have:
#   predict_baseline(orders, horizon_hari, model="auto") -> dict shaped like 5.4
# When DS delivers a better model, replace this module; main.py does not change.
# The model choices below (fixed smoothing numbers, interval width) are AE decisions.

MIN_WEEKS = 8           # fewer finished weeks: "data_kurang", never a guess
BURN_IN = 4             # weeks of history before the first scored one-step forecast
MAX_HORIZON_DAYS = 90
ALPHA, BETA, PHI = 0.5, 0.2, 0.9   # Holt level, trend, and trend damping (fixed: nothing is tuned on the data)
INTERVAL_WIDTH = 1.5    # bawah/atas = perkiraan -/+ 1.5 x the typical error (MAE) over the horizon
TREND_BAND = 0.10       # weekly average of the forecast within 10% of the last 4 weeks = "stabil"
MODELS = ("ma3", "holt")


def monday_of(day):
  return day - timedelta(days=day.weekday())


def weekly_series(rows, data_sampai):
  """Weekly totals from the first to the last FINISHED week. A week with no order inside that
  span is a real zero (no order means no sachet); the unfinished week at the end is dropped."""
  totals = defaultdict(int)
  for row in rows:
    totals[monday_of(row["tanggal"])] += row["qty"]
  last_finished = monday_of(data_sampai)
  if last_finished + timedelta(days=6) > data_sampai:
    last_finished -= timedelta(weeks=1)
  weeks = [week for week in totals if week <= last_finished]
  if not weeks:
    return []
  first = min(weeks)
  count = (last_finished - first).days // 7 + 1
  return [totals.get(first + timedelta(weeks=i), 0) for i in range(count)]


def holt_states(series):
  """Level and trend after each point, plus the one-step forecast made BEFORE each point."""
  level, trend = float(series[0]), float(series[1] - series[0])
  forecasts = [None, level + PHI * trend]
  for value in series[1:]:
    previous = level
    level = ALPHA * value + (1 - ALPHA) * (level + PHI * trend)
    trend = BETA * (level - previous) + (1 - BETA) * PHI * trend
    forecasts.append(level + PHI * trend)
  return level, trend, forecasts[:len(series)]


def one_step_forecasts(model, series):
  if model == "ma3":
    return [None] * 3 + [sum(series[t - 3:t]) / 3 for t in range(3, len(series))]
  return holt_states(series)[2]


def backtest(model, series):
  """(sum of absolute errors, sum of actuals, count) over the scored weeks."""
  forecasts = one_step_forecasts(model, series)
  errors = [abs(series[t] - forecasts[t]) for t in range(BURN_IN, len(series))]
  actual = sum(series[BURN_IN:])
  return sum(errors), actual, len(errors)


def future_weekly_levels(model, series, weeks):
  """Forecast for each of the next `weeks` weeks, never below zero."""
  if model == "ma3":
    level = sum(series[-3:]) / 3
    return [level] * weeks
  level, trend, _ = holt_states(series)
  levels, damped = [], 0.0
  for step in range(1, weeks + 1):
    damped += PHI ** step
    levels.append(max(0.0, level + damped * trend))
  return levels


def horizon_total(model, series, horizon_days):
  """Sum over the horizon: whole weeks plus the fraction of the last one."""
  weeks_float = horizon_days / 7
  levels = future_weekly_levels(model, series, math.ceil(weeks_float))
  whole = int(weeks_float)
  total = sum(levels[:whole])
  if weeks_float > whole:
    total += (weeks_float - whole) * levels[whole]
  return total


def trend_label(series, horizon_weekly_level):
  recent = sum(series[-4:]) / 4
  if recent == 0:
    return "naik" if horizon_weekly_level > 0 else "stabil"
  ratio = horizon_weekly_level / recent
  if ratio > 1 + TREND_BAND:
    return "naik"
  if ratio < 1 - TREND_BAND:
    return "turun"
  return "stabil"


def validate(rows, horizon_hari, model):
  if not rows:
    raise ValueError("orders is empty")
  if not 1 <= horizon_hari <= MAX_HORIZON_DAYS:
    raise ValueError(f"horizon_hari must be 1 to {MAX_HORIZON_DAYS}")
  if model not in ("auto",) + MODELS:
    raise ValueError(f"unknown model {model!r}")
  if any(row["qty"] < 0 for row in rows):
    raise ValueError("qty must not be negative")


def predict_baseline(orders, horizon_hari, model="auto"):
  """Forecast of the next `horizon_hari` days after the last order date, per product."""
  rows = list(orders)
  validate(rows, horizon_hari, model)
  data_sampai = max(row["tanggal"] for row in rows)

  by_product = defaultdict(list)
  for row in rows:
    by_product[row["produk_id"]].append(row)
  series_by_product = {produk_id: weekly_series(items, data_sampai) for produk_id, items in by_product.items()}
  ready = {produk_id: s for produk_id, s in series_by_product.items() if len(s) >= MIN_WEEKS}
  horizon_weeks = horizon_hari / 7

  # Score each model over all ready products together, then use one model for every product
  scores = {}
  for candidate in MODELS:
    error = actual = count = 0
    for series in ready.values():
      e, a, c = backtest(candidate, series)
      error, actual, count = error + e, actual + a, count + c
    scores[candidate] = (error, actual, count)
  if model == "auto":
    # ma3 is the baseline every other model has to beat, so a tie goes to ma3
    chosen = "holt" if ready and scores["holt"][0] < scores["ma3"][0] else "ma3"
  else:
    chosen = model

  def product_mae(candidate, series):
    error, _, count = backtest(candidate, series)
    return error / count * horizon_weeks

  hasil = []
  for produk_id in sorted(series_by_product):
    series = series_by_product[produk_id]
    if produk_id not in ready:
      hasil.append({"produk_id": produk_id, "perkiraan": None, "status": "data_kurang"})
      continue
    total = horizon_total(chosen, series, horizon_hari)
    mae = product_mae(chosen, series)
    spread = INTERVAL_WIDTH * mae
    hasil.append({
      "produk_id": produk_id,
      "perkiraan": round(total),
      "bawah": max(0, round(total - spread)),
      "atas": round(total + spread),
      "mae": round(mae),
      "tren": trend_label(series, total / horizon_weeks),
      "status": "ok",
    })

  def mean_mae(candidate):
    if not ready:
      return None
    return round(sum(product_mae(candidate, s) for s in ready.values()) / len(ready))

  error, actual, _ = scores[chosen]
  return {
    "model": chosen,
    "data_sampai": data_sampai.isoformat(),
    "metrik": {
      "mae": mean_mae(chosen),
      "wape": round(error / actual, 2) if ready and actual > 0 else None,
      "pembanding": [{"model": other, "mae": mean_mae(other)} for other in MODELS if other != chosen] if ready else [],
    },
    "hasil": hasil,
  }
