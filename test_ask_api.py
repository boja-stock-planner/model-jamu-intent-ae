import os

# Same setup as test_api.py: these must be set BEFORE importing main.
os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

import pytest
from fastapi.testclient import TestClient

from ask_llm import AiError, AiQuotaError, AiTimeoutError, LlmAnswer
from main import app, get_llm

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
KONTEKS = {"saran": [{"produk": "Rempah Pagi", "buat": 2500, "stok": 800}]}
GOOD = "Menurut saran produksi, Rempah Pagi perlu dibuat **2.500 sachet**."


def body(**changes):
  data = {"pertanyaan": "Kenapa Rempah Pagi harus dibuat 2.500?", "halaman": "beranda",
          "intent": "data_produksi", "skor": 0.93, "konteks": KONTEKS}
  data.update(changes)
  return data


def use_llm(*outcomes):
  """Replace the LLM with a fake that plays the outcomes in order. Returns the call list."""
  calls = []
  queue = list(outcomes)

  def fake(messages):
    calls.append(messages)
    outcome = queue.pop(0)
    if isinstance(outcome, Exception):
      raise outcome
    return LlmAnswer(outcome, "fake-model")

  app.dependency_overrides[get_llm] = lambda: fake
  return calls


@pytest.fixture(autouse=True)
def reset_override():
  yield
  app.dependency_overrides.pop(get_llm, None)


def test_ask_success():
  use_llm(GOOD)
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json() == {"intent": "data_produksi", "skor": 0.93, "jawaban": GOOD,
                             "sumber": ["saran-produksi"], "status": "ok", "model": "fake-model", "template_guard": False}


def test_ask_foreign_number_falls_back_to_template():
  use_llm("Dibuat 9.999 sachet", "Dibuat 9.999 sachet")
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "template"
  assert "9.999" not in response.json()["jawaban"] and "2.500" in response.json()["jawaban"]


def test_ask_llm_error_falls_back_to_template_with_200():
  use_llm(AiError("boom"))
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 200 and response.json()["status"] == "template"


def test_ask_luar_is_refused_without_the_llm():
  calls = use_llm()
  response = client.post("/ask", json=body(intent="luar", konteks={}), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "ditolak" and response.json()["model"] is None
  assert response.json()["jawaban"].startswith("Maaf, saya hanya bisa membantu")
  assert calls == []


def test_ask_data_resep_is_422():
  calls = use_llm()
  response = client.post("/ask", json=body(intent="data_resep", konteks={}), headers=HEADERS)
  assert response.status_code == 422
  assert calls == []


def test_ask_quota_is_429():
  use_llm(AiQuotaError("quota"))
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 429
  assert response.json() == {"error": {"code": "AI_QUOTA"}}


def test_ask_slow_llm_with_data_is_still_200_template():
  use_llm(AiTimeoutError("slow"))
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 200 and response.json()["status"] == "template"


def test_ask_slow_llm_without_data_is_504():
  use_llm(AiTimeoutError("slow"))
  response = client.post("/ask", json=body(konteks={}), headers=HEADERS)
  assert response.status_code == 504
  assert response.json() == {"error": {"code": "AI_TIMEOUT"}}


def test_ask_llm_error_without_data_is_502():
  use_llm(AiError("boom"))
  response = client.post("/ask", json=body(konteks={}), headers=HEADERS)
  assert response.status_code == 502
  assert response.json() == {"error": {"code": "AI_ERROR"}}


def test_ask_without_key_is_401():
  use_llm()
  assert client.post("/ask", json=body()).status_code == 401


def test_ask_with_wrong_key_is_401():
  use_llm()
  assert client.post("/ask", json=body(), headers={"X-Internal-Key": "salah"}).status_code == 401


def test_ask_with_non_ascii_key_is_401_not_500():
  use_llm()
  headers = {"X-Internal-Key": "kunciéé".encode("utf-8")}
  assert client.post("/ask", json=body(), headers=headers).status_code == 401


def test_question_in_the_url_is_not_accepted():
  assert client.get("/ask?pertanyaan=halo", headers=HEADERS).status_code == 405


def test_ask_rejects_odd_input_with_422_not_500():
  calls = use_llm()
  for bad in [
    body(pertanyaan=""),
    body(pertanyaan="   "),
    body(pertanyaan="x" * 501),
    body(intent="ngawur"),
    body(skor=1.5),
    body(halaman="x" * 51),
    body(konteks="bukan objek"),
    body(konteks={"a": "x" * 25000}),
    {"intent": "data_produksi"},
  ]:
    response = client.post("/ask", json=bad, headers=HEADERS)
    assert response.status_code == 422, bad
  assert calls == []


@pytest.mark.parametrize("konteks", [
  {"resep": [{"bahan": "jahe", "gram": 1.5}]},
  {"hitung": {"resep_bahan": []}},
  {"saran": [{"produk": "Rempah Pagi", "Resep": {"jahe": 1}}]},
])
def test_ask_never_accepts_recipes_in_the_konteks(konteks):
  calls = use_llm()
  response = client.post("/ask", json=body(konteks=konteks), headers=HEADERS)
  assert response.status_code == 422
  assert calls == []


def test_skor_and_halaman_are_optional():
  use_llm(GOOD)
  response = client.post("/ask", json={"pertanyaan": "halo", "intent": "data_produksi", "konteks": KONTEKS},
                         headers=HEADERS)
  assert response.status_code == 200 and response.json()["skor"] is None


def test_with_the_llm_switched_off_ask_answers_from_the_template():
  # No override here: LLM_FALLBACK_ENABLED=false makes get_llm return llm_disabled
  response = client.post("/ask", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "template"


def test_swagger_shows_the_ask_example_and_error_codes():
  schema = client.get("/openapi.json").json()
  assert schema["components"]["schemas"]["AskRequest"]["examples"][0]["intent"] == "data_produksi"
  responses = schema["paths"]["/ask"]["post"]["responses"]
  assert {"200", "422", "429", "502", "504"} <= set(responses)
  assert responses["429"]["content"]["application/json"]["example"] == {"error": {"code": "AI_QUOTA"}}


@pytest.mark.parametrize("konteks", [
  {"pesanan": [{"pemesan": "Pak Joko", "noHp": "081234567890"}]},
  {"pesanan": [{"catatan": "hubungi 081234567890"}]},
  {"pesanan": [{"telepon": "x"}]},
], ids=["hp_key", "number_value", "telepon_key"])
def test_ask_konteks_with_phone_data_is_422(konteks):
  response = client.post("/ask", json=body(intent="data_bisnis", konteks=konteks), headers=HEADERS)
  assert response.status_code == 422


# ---------------------------------------------------------------- cara_sop uses the real guide (Tahap L) and stays clean (Tahap M)
SOP_BODY = {"pertanyaan": "kenapa dibulatkan ke kelipatan 500", "halaman": "cara", "intent": "cara_sop", "konteks": {}}


def test_sop_question_is_answered_from_the_real_guide():
  use_llm("Menurut Cara menghitung saran produksi, hasilnya dibulatkan ke atas ke kelipatan 500.")
  response = client.post("/ask", json=SOP_BODY, headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "ok"
  assert response.json()["sumber"] and response.json()["sumber"][0].startswith("Cara menghitung")


def test_sop_question_outside_the_guide_is_belum_tahu_and_never_reaches_the_llm():
  calls = use_llm()   # no outcomes: any LLM call would crash the test
  response = client.post("/ask", json={**SOP_BODY, "pertanyaan": "harga bitcoin hari ini"}, headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["status"] == "template" and response.json()["sumber"] == []
  assert calls == []


def test_the_question_is_never_logged(caplog):
  import logging
  secret = "kenapa dibulatkan ke kelipatan 500 untuk pelanggan rahasia"
  use_llm("Menurut Cara menghitung saran produksi, hasilnya dibulatkan ke atas ke kelipatan 500.")
  with caplog.at_level(logging.DEBUG):
    client.post("/ask", json={**SOP_BODY, "pertanyaan": secret}, headers=HEADERS)
    use_llm()
    client.post("/ask", json={**SOP_BODY, "pertanyaan": "harga bitcoin rahasia hari ini"}, headers=HEADERS)
  assert "rahasia" not in caplog.text


def test_what_is_sent_to_the_llm_holds_no_recipe_words_for_sop_questions():
  # The system prompt names these words only to forbid them, so it is left out; the question,
  # the guide passages and the examples are what could carry recipe content.
  calls = use_llm("Menurut Cara menghitung saran produksi, hasilnya dibulatkan ke atas ke kelipatan 500.")
  client.post("/ask", json=SOP_BODY, headers=HEADERS)
  everything = " ".join(message["content"] for message in calls[0] if message["role"] != "system").lower()
  for word in ("takaran", "komposisi"):
    assert word not in everything
