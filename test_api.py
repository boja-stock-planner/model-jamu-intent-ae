import os

# These must be set BEFORE importing scratch_api, because it reads them at import time.
# load_dotenv() does not override variables that are already set, so these win over .env.
os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

from fastapi.testclient import TestClient

from scratch_api import app

client = TestClient(app)

GOOD_HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
VALID_INTENTS = {"data_produksi", "data_bisnis", "data_perkiraan", "data_resep", "cara_sop", "luar"}


def test_health_is_open_without_key():
  response = client.get("/health")
  assert response.status_code == 200
  assert response.json() == {"status": "ok"}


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
