import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

import pytest
from fastapi.testclient import TestClient

from ask_llm import AiError, AiQuotaError, LlmAnswer
from main import app, get_llm

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
GOOD = "Perkiraan Rempah Pagi **4.500 sachet**, kisaran 3.000 sampai 6.000."


def body(**changes):
  data = {"produk": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000, "mae": 1300,
          "tren": {"arah": "naik", "persen": 50}, "faktor": ["Mendekati Lebaran: +12%"]}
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


def test_explain_ok():
  use_llm(GOOD)
  response = client.post("/explain", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json() == {"penjelasan": GOOD, "faktor": ["Mendekati Lebaran: +12%"], "sumber": ["perkiraan"], "status": "ok", "template_guard": False}


def test_explain_with_llm_switched_off_uses_template():
  response = client.post("/explain", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "template"


def test_explain_llm_error_is_still_200_template():
  use_llm(AiError("x"))
  assert client.post("/explain", json=body(), headers=HEADERS).json()["status"] == "template"


def test_explain_quota_is_429():
  use_llm(AiQuotaError("x"))
  response = client.post("/explain", json=body(), headers=HEADERS)
  assert response.status_code == 429
  assert response.json() == {"error": {"code": "AI_QUOTA"}}


def test_explain_requires_key():
  assert client.post("/explain", json=body()).status_code == 401
  assert client.post("/explain", json=body(), headers={"X-Internal-Key": "wrong"}).status_code == 401


@pytest.mark.parametrize("changes", [
  {"produk": ""},
  {"produk": "x" * 101},
  {"perkiraan": -1},
  {"perkiraan": "banyak"},
  {"bawah": 7000},                        # bawah > atas
  {"perkiraan": 9000},                    # outside the range
  {"mae": -5},
  {"tren": {"arah": "miring"}},
  {"faktor": ["x"] * 11},
  {"faktor": ["x" * 201]},
  {"faktor": [1, 2]},
  {"produk": None},
  {"resep": "jahe 5 kg"},                 # unknown field, and recipe-like
], ids=["empty_name", "long_name", "negative", "text_number", "low_above_high", "outside_range",
        "negative_mae", "bad_trend", "many_factors", "long_factor", "number_factor", "null_name", "extra_field"])
def test_explain_odd_input_is_422_not_500(changes):
  response = client.post("/explain", json=body(**changes), headers=HEADERS)
  assert response.status_code == 422


def test_explain_missing_required_field_is_422():
  data = body()
  del data["atas"]
  assert client.post("/explain", json=data, headers=HEADERS).status_code == 422
