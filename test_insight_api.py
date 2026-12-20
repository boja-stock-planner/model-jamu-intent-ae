import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from ask_llm import AiQuotaError, LlmAnswer
from main import app, get_llm

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
LAST_WEEK = date(2026, 12, 7)
GOOD = "1. Pesanan Rempah Pagi naik 3 minggu berturut-turut, dari 100 jadi 300 sachet."


def rows(produk_id, quantities, nama=None):
  result = []
  for i, qty in enumerate(quantities):
    row = {"minggu": (LAST_WEEK - timedelta(weeks=len(quantities) - 1 - i)).isoformat(), "produkId": produk_id, "qty": qty}
    if nama:
      row["nama"] = nama
    result.append(row)
  return result


def body(**changes):
  data = {"today": "2026-12-20", "agregat": rows("AL", [100, 150, 220, 300], "Rempah Pagi")}
  data.update(changes)
  return data


def use_llm(*outcomes):
  queue = list(outcomes)

  def fake(messages):
    outcome = queue.pop(0)
    if isinstance(outcome, Exception):
      raise outcome
    return LlmAnswer(outcome, "fake-model")

  app.dependency_overrides[get_llm] = lambda: fake


@pytest.fixture(autouse=True)
def reset_override():
  yield
  app.dependency_overrides.pop(get_llm, None)


def test_insight_ok():
  use_llm(GOOD)
  response = client.post("/insight", json=body(), headers=HEADERS)
  assert response.status_code == 200
  data = response.json()
  assert data["status"] == "ok"
  assert data["insight"] == [{
    "teks": GOOD[3:], "pola": "naik_beruntun", "produkId": "AL", "nama": "Rempah Pagi",
    "angka": {"minggu": 3, "dari": 100, "ke": 300, "persen": 200, "mingguTerakhir": "2026-12-07"},
  }]


def test_insight_with_llm_off_uses_template():
  response = client.post("/insight", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "template"
  assert response.json()["insight"][0]["pola"] == "naik_beruntun"


def test_insight_no_pattern_is_empty_list():
  response = client.post("/insight", json=body(agregat=rows("AL", [100, 101, 99, 100])), headers=HEADERS)
  assert response.json() == {"insight": [], "ringkasan": "", "temuan": [], "status": "ok", "template_guard": False}


def test_insight_empty_agregat_is_fine():
  assert client.post("/insight", json=body(agregat=[]), headers=HEADERS).json() == {"insight": [], "ringkasan": "", "temuan": [], "status": "ok", "template_guard": False}


def test_insight_quota_is_429():
  use_llm(AiQuotaError("x"))
  response = client.post("/insight", json=body(), headers=HEADERS)
  assert response.status_code == 429
  assert response.json() == {"error": {"code": "AI_QUOTA"}}


def test_insight_requires_key():
  assert client.post("/insight", json=body()).status_code == 401


@pytest.mark.parametrize("changes", [
  {"today": "besok"},
  {"today": None},
  {"agregat": "banyak"},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL", "qty": -1}]},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL", "qty": "banyak"}]},
  {"agregat": [{"minggu": "kemarin", "produkId": "AL", "qty": 5}]},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "", "qty": 5}]},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL"}]},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL", "qty": 5, "resep": "jahe"}]},
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL", "qty": 5}] * 2},            # same week twice
  {"agregat": [{"minggu": "2026-12-07", "produkId": "AL", "qty": 5}] * 2001},
  {"extra": 1},
], ids=["bad_today", "null_today", "text_list", "negative_qty", "text_qty", "bad_week", "empty_id",
        "missing_qty", "extra_row_field", "duplicate_week", "too_many_rows", "extra_field"])
def test_insight_odd_input_is_422_not_500(changes):
  assert client.post("/insight", json=body(**changes), headers=HEADERS).status_code == 422
