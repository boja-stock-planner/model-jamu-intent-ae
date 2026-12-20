import os

# These must be set BEFORE importing main, because it reads them at import time.
# load_dotenv() does not override variables that are already set, so these win over .env.
os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

GOOD_HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
VALID_INTENTS = {"data_produksi", "data_bisnis", "data_perkiraan", "data_resep", "cara_sop", "luar"}


def test_health_is_open_without_key_and_matches_a14():
  response = client.get("/health")
  assert response.status_code == 200
  # modelForecast stays null until Tahap F (the forecast wrapper) exists
  assert response.json() == {"ok": True, "modelIntent": "svm-calibrated-v1", "modelForecast": "baseline-ma3-holt-v1"}


def test_classify_text_is_limited_to_500_characters_like_express():
  too_long = client.post("/classify", json={"text": "a" * 501}, headers=GOOD_HEADERS)
  assert too_long.status_code == 422
  just_right = client.post("/classify", json={"text": "omzet " * 80 + "x"}, headers=GOOD_HEADERS)  # 481 characters
  assert just_right.status_code == 200


def test_body_over_2_mb_is_413_before_anything_else():
  big = '{"text": "' + "a" * (2 * 1024 * 1024) + '"}'
  response = client.post("/classify", content=big, headers={**GOOD_HEADERS, "Content-Type": "application/json"})
  assert response.status_code == 413
  assert response.json() == {"error": {"code": "PAYLOAD_TOO_LARGE"}}


def test_classify_without_key_is_401():
  response = client.post("/classify", json={"text": "omzet bulan ini"})
  assert response.status_code == 401


def test_classify_with_wrong_key_is_401():
  response = client.post("/classify", json={"text": "omzet bulan ini"}, headers={"X-Internal-Key": "salah"})
  assert response.status_code == 401


def test_classify_with_non_ascii_key_is_401_not_500():
  headers = {"X-Internal-Key": "kunciéé".encode("utf-8")}
  response = client.post("/classify", json={"text": "omzet bulan ini"}, headers=headers)
  assert response.status_code == 401


def test_classify_empty_text_is_422():
  response = client.post("/classify", json={"text": ""}, headers=GOOD_HEADERS)
  assert response.status_code == 422


def test_classify_spaces_only_is_422():
  response = client.post("/classify", json={"text": "     "}, headers=GOOD_HEADERS)
  assert response.status_code == 422


def test_classify_too_long_text_is_422():
  response = client.post("/classify", json={"text": "a" * 1001}, headers=GOOD_HEADERS)
  assert response.status_code == 422


def test_classify_response_has_the_agreed_shape():
  response = client.post("/classify", json={"text": "bagaimana cuaca hari ini"}, headers=GOOD_HEADERS)
  assert response.status_code == 200
  body = response.json()
  assert set(body.keys()) == {"intent", "skor", "model", "aksi", "pilihan"}
  assert body["aksi"] in ("jawab", "tanya_balik")
  assert body["intent"] is None or body["intent"] in VALID_INTENTS


# This test uses the REAL trained model (LLM is switched off above).
def test_real_model_knows_weather_question_is_outside_boja():
  response = client.post("/classify", json={"text": "bagaimana cuaca hari ini"}, headers=GOOD_HEADERS)
  body = response.json()
  assert body["intent"] == "luar"
  assert body["aksi"] == "jawab"
  assert body["model"] == "model"


def test_422_says_where_and_why_but_does_not_echo_the_input():
  secret = "teks rahasia " + "x" * 600     # too long for /classify
  response = client.post("/classify", json={"text": secret}, headers=GOOD_HEADERS)
  assert response.status_code == 422
  body = response.json()
  assert body["detail"][0]["loc"] == ["body", "text"]
  assert body["detail"][0]["msg"] and body["detail"][0]["type"]
  assert "rahasia" not in response.text and "input" not in body["detail"][0]


def test_422_for_a_huge_list_stays_small():
  rows = [{"tanggal": "2026-06-07", "produk_id": "AL", "qty": 1}] * 20001
  response = client.post("/forecast", json={"orders": rows}, headers=GOOD_HEADERS)
  assert response.status_code == 422 and len(response.content) < 2000
