"""Monthly forecast stand-in for the DS part of the Asah plan: two models, MAE / WAPE / MASE,
rolling origin, and "belum_bisa_diperkirakan" below 12 months. Data is synthetic and labelled DUMMY."""
import pytest

import forecast_bulanan as fb


@pytest.mark.parametrize("actual, predicted, mae, wape", [
  ([100, 200], [110, 180], 15.0, 30 / 300),
  ([50, 50, 50], [50, 50, 50], 0.0, 0.0),
  ([10], [0], 10.0, 1.0),
])
def test_mae_and_wape(actual, predicted, mae, wape):
  assert fb.mae(actual, predicted) == pytest.approx(mae)
  assert fb.wape(actual, predicted) == pytest.approx(wape)


def test_wape_of_all_zero_actuals_is_not_a_division_error():
  assert fb.wape([0, 0], [5, 5]) is None


def test_mase_is_scaled_by_the_in_sample_naive_error():
  train = [10, 20, 10, 20]        # naive one-step error is always 10
  assert fb.mase([30], [25], train) == pytest.approx(5 / 10)


def test_mase_with_a_flat_history_is_undefined_not_infinite():
  assert fb.mase([30], [25], [10, 10, 10]) is None


def test_seasonal_naive_repeats_the_same_month_last_year():
  series = list(range(100, 124))  # 24 months
  assert fb.seasonal_naive(series[:20]) == series[20 - 12]


def test_holt_on_a_constant_series_stays_constant():
  assert fb.holt_damped([300] * 14) == pytest.approx(300)


@pytest.mark.parametrize("model", fb.MODELS)
def test_a_forecast_never_sees_the_month_it_predicts(model):
  base = [100 + (i % 12) * 10 for i in range(20)]
  changed = base + [999999]       # a later month must not change the forecast of month 20
  assert fb.forecast_next(base, model) == fb.forecast_next(changed[:20], model)


@pytest.mark.parametrize("months", [0, 1, 6, 11])
def test_under_12_months_gives_no_number(months):
  result = fb.predict_monthly([100] * months)
  assert result["status"] == "belum_bisa_diperkirakan"
  assert "perkiraan" not in result and "12 bulan" in result["alasan"]


def test_12_months_is_enough_and_the_number_is_never_negative():
  result = fb.predict_monthly([5, 4, 3, 2, 1, 0, 0, 0, 0, 0, 0, 0], model="holt")
  assert result["status"] == "ok" and result["perkiraan"] >= 0


def test_rolling_origin_scores_the_last_three_months_with_only_earlier_data():
  series = [100 + i * 5 for i in range(24)]
  actual, predicted = fb.rolling_origin(series, "holt", tests=3)
  assert actual == series[21:] and len(predicted) == 3


def test_generator_is_deterministic_and_has_two_short_products():
  rows_a, rows_b = fb.generate_dummy(), fb.generate_dummy()
  assert rows_a == rows_b
  by_product = {}
  for row in rows_a:
    assert row["label"] == "DUMMY"
    by_product.setdefault(row["produk_id"], []).append(row["sachet"])
  lengths = sorted(len(v) for v in by_product.values())
  assert lengths == [6, 6] + [24] * 8
  assert all(value >= 0 for v in by_product.values() for value in v)


def test_the_csv_in_the_repo_is_what_the_generator_writes():
  import csv
  with open("data/dummy_bulanan.csv", newline="", encoding="utf-8") as f:
    on_disk = [{"produk_id": r["produk_id"], "bulan": r["bulan"], "sachet": int(r["sachet"]), "label": r["label"]}
               for r in csv.DictReader(f)]
  assert on_disk == fb.generate_dummy()


def test_evaluation_table_has_both_models_and_a_row_for_each_short_product():
  table = fb.evaluate(fb.generate_dummy())
  assert set(table["model"]) == set(fb.MODELS)
  assert table["belum_bisa"] == 2 and table["produk_dinilai"] == 8
  for scores in table["model"].values():
    assert scores["mae"] >= 0 and scores["wape"] >= 0 and scores["mase"] >= 0
