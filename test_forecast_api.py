import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
FIRST_MONDAY = date(2026, 6, 1)


def weekly(produk_id, quantities, first_monday=FIRST_MONDAY):
  return [{"tanggal": (first_monday + timedelta(weeks=i, days=6)).isoformat(), "produk_id": produk_id, "qty": q}
          for i, q in enumerate(quantities)]


def body(**changes):
  data = {"orders": weekly("AL", [100] * 10) + weekly("RP", [50] * 3, FIRST_MONDAY + timedelta(weeks=7)),
          "horizon_hari": 28, "model": "ma3"}
  data.update(changes)
  return data


def test_forecast_follows_the_contract_shape():
  response = client.post("/forecast", json=body(), headers=HEADERS)
  assert response.status_code == 200
  data = response.json()
  assert data["model"] == "ma3"
  assert data["data_sampai"] == "2026-08-09"
  assert data["hasil"][0] == {"produk_id": "AL", "perkiraan": 400, "bawah": 400, "atas": 400,
                              "mae": 0, "tren": "stabil", "status": "ok"}
  # data_kurang keeps perkiraan as an explicit null and has no other number
  assert data["hasil"][1] == {"produk_id": "RP", "perkiraan": None, "status": "data_kurang"}
  assert set(data["metrik"]) == {"mae", "wape", "pembanding"}


def test_forecast_defaults_are_30_days_and_auto():
  data = client.post("/forecast", json={"orders": weekly("AL", [100] * 10)}, headers=HEADERS).json()
  assert data["hasil"][0]["perkiraan"] == 429
  assert data["model"] in ("ma3", "holt")


def test_forecast_requires_key():
  assert client.post("/forecast", json=body()).status_code == 401


def test_health_reports_the_forecast_model():
  assert client.get("/health").json()["modelForecast"] == "baseline-ma3-holt-v1"


@pytest.mark.parametrize("changes", [
  {"orders": []},
  {"horizon_hari": 0},
  {"horizon_hari": 91},
  {"horizon_hari": "sebulan"},
  {"model": "prophet"},
  {"orders": [{"tanggal": "2026-06-07", "produk_id": "AL", "qty": -1}]},
  {"orders": [{"tanggal": "kemarin", "produk_id": "AL", "qty": 1}]},
  {"orders": [{"tanggal": "2026-06-07", "produk_id": "", "qty": 1}]},
  {"orders": [{"tanggal": "2026-06-07", "produk_id": "AL"}]},
  {"orders": [{"tanggal": "2026-06-07", "produk_id": "AL", "qty": 1, "resep": "x"}]},
  {"orders": [{"tanggal": "2026-06-07", "produk_id": "AL", "qty": 1}] * 20001},
  {"extra": 1},
], ids=["no_orders", "zero_horizon", "long_horizon", "text_horizon", "bad_model", "negative_qty", "bad_date",
        "empty_id", "missing_qty", "extra_row_field", "too_many_rows", "extra_field"])
def test_forecast_odd_input_is_422_not_500(changes):
  assert client.post("/forecast", json=body(**changes), headers=HEADERS).status_code == 422
