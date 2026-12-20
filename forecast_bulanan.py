"""Monthly demand forecast, two models, scored by rolling origin (MAE, WAPE, MASE).

AE stand-in for the DS part of the Asah plan. It is NOT behind /forecast (that endpoint is weekly,
see forecast_baseline.py): DS owns the real monthly model and may replace this file.
All data here is synthetic and labelled DUMMY, so the scores say how the two methods behave on data
made by this generator, not how Boja's real orders will behave.
"""
import csv
import math
import random

MIN_MONTHS = 12      # less than a year of history: no number, never a guess
TESTS = 3            # rolling origin: the last 3 months, each predicted from earlier months only
MODELS = ("seasonal_naive", "holt")
ALPHA, BETA, PHI = 0.4, 0.1, 0.9   # damped Holt, fixed: nothing is tuned on the scored months


def mae(actual, predicted):
  return sum(abs(a - p) for a, p in zip(actual, predicted)) / len(actual)


def wape(actual, predicted):
  """Total absolute error over total actual. Undefined (None) when nothing was ordered."""
  total = sum(abs(a) for a in actual)
  if total == 0:
    return None
  return sum(abs(a - p) for a, p in zip(actual, predicted)) / total


def mase(actual, predicted, train):
  """MAE divided by the one-step naive error of the history. Below 1 beats "same as last month"."""
  scale = sum(abs(train[i] - train[i - 1]) for i in range(1, len(train))) / (len(train) - 1)
  if scale == 0:
    return None
  return mae(actual, predicted) / scale


def seasonal_naive(history):
  """The same month one year ago."""
  return history[-12]


def holt_damped(history):
  level, trend = float(history[0]), float(history[1] - history[0])
  for value in history[1:]:
    previous = level
    level = ALPHA * value + (1 - ALPHA) * (level + PHI * trend)
    trend = BETA * (level - previous) + (1 - BETA) * PHI * trend
  return level + PHI * trend


def forecast_next(history, model):
  if model == "seasonal_naive":
    return seasonal_naive(history)
  if model == "holt":
    return holt_damped(history)
  raise ValueError(f"unknown model {model!r}")


def predict_monthly(history, model="holt"):
  if len(history) < MIN_MONTHS:
    return {"status": "belum_bisa_diperkirakan",
            "alasan": f"Riwayat baru {len(history)} bulan; butuh minimal {MIN_MONTHS} bulan."}
  return {"status": "ok", "perkiraan": max(0, round(forecast_next(history, model))), "model": model}


def rolling_origin(series, model, tests=TESTS):
  actual, predicted = [], []
  for t in range(len(series) - tests, len(series)):
    actual.append(series[t])
    predicted.append(max(0, forecast_next(series[:t], model)))
  return actual, predicted


# ---------------------------------------------------------------- synthetic data
MONTHS = [f"{2024 + (11 + i) // 12}-{(11 + i) % 12 + 1:02d}" for i in range(24)]   # 2024-12 .. 2026-11
PRODUCTS = [f"P{i:02d}" for i in range(1, 11)]
SHORT_PRODUCTS = {"P09", "P10"}   # only the last 6 months: "data terbatas"


def generate_dummy(seed=42):
  rng = random.Random(seed)
  rows = []
  for number, product in enumerate(PRODUCTS):
    base = 800 + 450 * number
    trend = rng.uniform(-0.004, 0.012)
    amplitude = rng.uniform(0.08, 0.25)
    phase = rng.uniform(0, 2 * math.pi)
    first_month = 18 if product in SHORT_PRODUCTS else 0
    for i in range(first_month, 24):
      season = 1 + amplitude * math.sin(2 * math.pi * i / 12 + phase)
      noise = rng.gauss(1, 0.07)
      rows.append({"produk_id": product, "bulan": MONTHS[i],
                   "sachet": max(0, round(base * (1 + trend * i) * season * noise)), "label": "DUMMY"})
  return rows


def series_by_product(rows):
  result = {}
  for row in rows:
    result.setdefault(row["produk_id"], []).append(row["sachet"])
  return result


def evaluate(rows):
  """Pooled MAE and WAPE over all scored products, MASE averaged per product."""
  scored, waiting = {}, 0
  for product, series in series_by_product(rows).items():
    if predict_monthly(series)["status"] != "ok":
      waiting += 1
      continue
    scored[product] = series
  table = {}
  for model in MODELS:
    all_actual, all_predicted, mases = [], [], []
    for series in scored.values():
      actual, predicted = rolling_origin(series, model)
      all_actual += actual
      all_predicted += predicted
      value = mase(actual, predicted, series[:-TESTS])
      if value is not None:
        mases.append(value)
    table[model] = {"mae": mae(all_actual, all_predicted), "wape": wape(all_actual, all_predicted),
                    "mase": sum(mases) / len(mases)}
  return {"model": table, "produk_dinilai": len(scored), "belum_bisa": waiting, "bulan_uji": TESTS}


def write_dummy_csv(path="data/dummy_bulanan.csv"):
  with open(path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["produk_id", "bulan", "sachet", "label"])
    writer.writeheader()
    writer.writerows(generate_dummy())


if __name__ == "__main__":
  write_dummy_csv()
  result = evaluate(generate_dummy())
  print(f"{result['produk_dinilai']} produk dinilai, {result['belum_bisa']} belum bisa diperkirakan, "
        f"{result['bulan_uji']} bulan uji (rolling origin)")
  for model, scores in result["model"].items():
    print(f"{model:15s} MAE {scores['mae']:8.1f}  WAPE {scores['wape']:.3f}  MASE {scores['mase']:.3f}")
