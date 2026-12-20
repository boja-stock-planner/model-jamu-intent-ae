from datetime import date, timedelta

import pytest

from forecast_baseline import MIN_WEEKS, predict_baseline

FIRST_MONDAY = date(2026, 6, 1)


def weekly_orders(produk_id, quantities, first_monday=FIRST_MONDAY):
  """One order per week, on the Sunday, so every week in the series is finished."""
  return [{"tanggal": first_monday + timedelta(weeks=i, days=6), "produk_id": produk_id, "qty": qty}
          for i, qty in enumerate(quantities)]


def item(result, produk_id):
  return next(row for row in result["hasil"] if row["produk_id"] == produk_id)


def test_constant_series_forecasts_the_same_level_with_no_error():
  result = predict_baseline(weekly_orders("AL", [100] * 10), 28, model="ma3")
  assert item(result, "AL") == {"produk_id": "AL", "perkiraan": 400, "bawah": 400, "atas": 400,
                                "mae": 0, "tren": "stabil", "status": "ok"}
  assert result["model"] == "ma3"


def test_thirty_days_is_four_weeks_and_two_days():
  # 100 a week for 30/7 weeks = 428.57
  assert item(predict_baseline(weekly_orders("AL", [100] * 10), 30, model="ma3"), "AL")["perkiraan"] == 429


def test_growing_series_goes_to_holt_and_is_called_naik():
  orders = weekly_orders("AL", [100 + 10 * i for i in range(12)])
  result = predict_baseline(orders, 28)   # model auto
  ma3 = item(predict_baseline(orders, 28, model="ma3"), "AL")
  row = item(result, "AL")
  assert result["model"] == "holt"
  assert row["tren"] == "naik"
  assert row["perkiraan"] > ma3["perkiraan"]
  assert [c["model"] for c in result["metrik"]["pembanding"]] == ["ma3"]


def test_falling_series_is_called_turun_and_never_goes_below_zero():
  orders = weekly_orders("AL", [400 - 40 * i for i in range(10)])   # 400 ... 40
  row = item(predict_baseline(orders, 90, model="holt"), "AL")
  assert row["tren"] == "turun"
  assert row["bawah"] >= 0 and row["perkiraan"] >= 0 and row["atas"] >= row["perkiraan"] >= row["bawah"]


def test_too_few_weeks_is_data_kurang_not_a_guess():
  result = predict_baseline(weekly_orders("RP", [50] * (MIN_WEEKS - 1)), 30)
  assert item(result, "RP") == {"produk_id": "RP", "perkiraan": None, "status": "data_kurang"}


def test_min_weeks_is_enough():
  assert item(predict_baseline(weekly_orders("RP", [50] * MIN_WEEKS), 30), "RP")["status"] == "ok"


def test_weeks_without_orders_inside_the_series_count_as_zero():
  # Orders of 200 in weeks 1,3,5,7,9,11. The last three weeks are 200, 0, 200 (week 10 has no order),
  # so the flat level is 133.33 a week and 4 weeks is 533. Skipping the empty week would give 800.
  orders = [o for i, o in enumerate(weekly_orders("AL", [200] * 12)) if i % 2 == 1]
  row = item(predict_baseline(orders, 28, model="ma3"), "AL")
  assert row["status"] == "ok"
  assert row["perkiraan"] == 533


def test_the_unfinished_last_week_is_ignored():
  orders = weekly_orders("AL", [100] * 10)
  # data runs to a Wednesday: the order that day belongs to an unfinished week and is tiny
  orders.append({"tanggal": FIRST_MONDAY + timedelta(weeks=10, days=2), "produk_id": "AL", "qty": 5})
  result = predict_baseline(orders, 28, model="ma3")
  assert item(result, "AL")["perkiraan"] == 400
  assert result["data_sampai"] == (FIRST_MONDAY + timedelta(weeks=10, days=2)).isoformat()


def test_products_are_sorted_by_id_and_judged_separately():
  # AA is new: its first order is only 3 weeks before the end of the data
  orders = weekly_orders("ZZ", [10] * 10) + weekly_orders("AA", [10] * 3, first_monday=FIRST_MONDAY + timedelta(weeks=7))
  result = predict_baseline(orders, 28)
  assert [row["produk_id"] for row in result["hasil"]] == ["AA", "ZZ"]
  assert item(result, "AA")["status"] == "data_kurang" and item(result, "ZZ")["status"] == "ok"


def test_metrics_shape_and_noisy_series_has_an_interval():
  quantities = [100, 140, 90, 130, 80, 150, 95, 135, 85, 145, 90, 140]
  result = predict_baseline(weekly_orders("AL", quantities), 28)
  row = item(result, "AL")
  assert row["mae"] > 0 and row["bawah"] < row["perkiraan"] < row["atas"]
  assert set(result["metrik"]) == {"mae", "wape", "pembanding"}
  assert 0 < result["metrik"]["wape"] < 1


def test_same_input_gives_the_same_output():
  orders = weekly_orders("AL", [100, 140, 90, 130, 80, 150, 95, 135, 85, 145])
  assert predict_baseline(orders, 30) == predict_baseline(list(reversed(orders)), 30)


def test_two_orders_in_one_week_are_added():
  split = weekly_orders("AL", [60] * 10) + weekly_orders("AL", [40] * 10, first_monday=FIRST_MONDAY - timedelta(days=1))
  assert item(predict_baseline(split, 28, model="ma3"), "AL")["perkiraan"] == 400


@pytest.mark.parametrize("orders, horizon", [
  ([], 30),
  (weekly_orders("AL", [100] * 10), 0),
  (weekly_orders("AL", [100] * 10), 91),
  ([{"tanggal": date(2026, 6, 7), "produk_id": "AL", "qty": -5}], 30),
], ids=["no_orders", "zero_horizon", "horizon_too_long", "negative_qty"])
def test_bad_input_is_a_value_error(orders, horizon):
  with pytest.raises(ValueError):
    predict_baseline(orders, horizon)


def test_unknown_model_is_a_value_error():
  with pytest.raises(ValueError):
    predict_baseline(weekly_orders("AL", [100] * 10), 30, model="prophet")
