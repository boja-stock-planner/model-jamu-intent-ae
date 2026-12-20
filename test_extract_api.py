import os

# Same setup as test_api.py: these must be set BEFORE importing main.
os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
MASTER = {
  "produk": [
    {"id": "KA", "nama": "Kunyit Asam", "alias": ["ka"]},
    {"id": "JM", "nama": "Jahe Merah"},
    {"id": "JH", "nama": "Jahe Hangat"},
  ],
  "pemesan": [{"id": "P3", "nama": "Pak Joko", "area": "Solo"}],
}


def body(**changes):
  data = {"text": "pesanan pak joko kunyit asam 40 bks bulan lalu", "today": "2026-12-20", "master": MASTER}
  data.update(changes)
  return data


def test_extract_success():
  response = client.post("/extract", json=body(), headers=HEADERS)
  assert response.status_code == 200
  assert response.json() == {
    "produk": [{"id": "KA", "nama": "Kunyit Asam"}],
    "pemesan": [{"id": "P3", "nama": "Pak Joko"}],
    "periode": [{"mulai": "2026-11-01", "selesai": "2026-11-30", "dari": "2026-11-01", "sampai": "2026-11-30",
                 "label": "bulan lalu"}],
    "jumlah": [{"nilai": 40, "satuan": "bungkus"}],
    "ambigu": [],
    "produk_id": "KA", "pemesan_id": "P3", "area": "Solo",
  }


def test_extract_reports_ambiguous_product():
  response = client.post("/extract", json=body(text="stok jahe berapa"), headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["produk"] == []
  assert response.json()["ambigu"] == [{"jenis": "produk", "kandidat": ["JM", "JH"]}]


def test_extract_without_master_still_finds_period_and_quantity():
  response = client.post("/extract", json={"text": "omzet bulan ini 3rb sachet", "today": "2026-12-20"}, headers=HEADERS)
  assert response.status_code == 200
  assert response.json()["periode"][0]["mulai"] == "2026-12-01"
  assert response.json()["jumlah"] == [{"nilai": 3000, "satuan": "sachet"}]


def test_extract_without_key_is_401():
  assert client.post("/extract", json=body()).status_code == 401


def test_extract_with_wrong_key_is_401():
  assert client.post("/extract", json=body(), headers={"X-Internal-Key": "salah"}).status_code == 401


def test_extract_with_non_ascii_key_is_401_not_500():
  headers = {"X-Internal-Key": "kunciéé".encode("utf-8")}
  assert client.post("/extract", json=body(), headers=headers).status_code == 401


def test_text_in_the_url_is_not_accepted():
  response = client.get("/extract?text=stok kunyit asam", headers=HEADERS)
  assert response.status_code == 405


def test_extract_rejects_odd_input_with_422_not_500():
  for bad in [
    body(text=""),
    body(text="   "),
    body(text="x" * 501),
    body(today="besok"),
    body(today="2026-13-45"),
    body(master={"produk": [{"id": "", "nama": "Kunyit"}]}),
    body(master={"produk": "bukan list"}),
    {"today": "2026-12-20"},
  ]:
    response = client.post("/extract", json=bad, headers=HEADERS)
    assert response.status_code == 422, bad


def test_swagger_shows_an_example_for_extract():
  schema = client.get("/openapi.json").json()
  request_schema = schema["components"]["schemas"]["ExtractRequest"]
  assert request_schema["examples"][0]["today"] == "2026-12-20"
