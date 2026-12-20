import os

# Same setup as test_api.py: these must be set BEFORE importing main.
os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}

# Request bodies copied from the FS answer sheet (jawaban-fs-untuk-ae.md). The FS side is the
# caller, so AE must accept exactly what Express sends, next to the shape AE first proposed.
EXTRACT_FS = {
  "text": "Omzet Rempah Pagi bulan lalu di Kedai Purnama?",
  "hari_ini": "2026-12-20",
  "produk": [{"id": "AL", "nama": "Jamu Rempah Pagi", "alias": ["rempah pagi"]}],
  "pemesan": [{"id": "uuid-1", "nama": "Kedai Purnama", "area": "Palembang"}],
}
EXPLAIN_FS = {
  "produk_id": "AL", "nama": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000, "mae": 500,
  "tren": {"arah": "naik", "persen": 12, "label": "naik dari biasanya"},
  "riwayat": [{"bulan": "2026-11", "sachet": 4000}], "faktor": ["Tren naik: +12%"],
}
INSIGHT_FS = {"mingguan": [
  {"minggu": "2026-11-16", "produk_id": "AL", "nama": "Rempah Pagi", "qty": 100},
  {"minggu": "2026-11-23", "produk_id": "AL", "nama": "Rempah Pagi", "qty": 150},
  {"minggu": "2026-11-30", "produk_id": "AL", "nama": "Rempah Pagi", "qty": 220},
  {"minggu": "2026-12-07", "produk_id": "AL", "nama": "Rempah Pagi", "qty": 300},
]}


def post(path, body):
  return client.post(path, headers=HEADERS, json=body)


def test_extract_accepts_express_shape_and_returns_ids():
  response = post("/extract", EXTRACT_FS)
  assert response.status_code == 200
  data = response.json()
  assert data["produk_id"] == "AL"
  assert data["pemesan_id"] == "uuid-1"
  assert data["area"] == "Palembang"
  assert data["periode"][0]["dari"] == "2026-11-01"
  assert data["periode"][0]["sampai"] == "2026-11-30"
  assert data["periode"][0]["label"] == "bulan lalu"


def test_extract_old_shape_still_works_and_has_same_extras():
  body = {"text": EXTRACT_FS["text"], "today": "2026-12-20",
          "master": {"produk": EXTRACT_FS["produk"], "pemesan": EXTRACT_FS["pemesan"]}}
  data = post("/extract", body).json()
  assert data["produk"] == [{"id": "AL", "nama": "Jamu Rempah Pagi"}]
  assert data["periode"][0]["mulai"] == "2026-11-01"
  assert data["produk_id"] == "AL"


@pytest.mark.parametrize("text, expected", [
  ("berapa pesanan bulan lalu", {"produk_id": None, "pemesan_id": None, "area": None}),
  ("pesanan rempah pagi", {"produk_id": "AL", "pemesan_id": None, "area": None}),
])
def test_extract_ids_are_null_when_not_found(text, expected):
  data = post("/extract", {**EXTRACT_FS, "text": text}).json()
  assert {key: data[key] for key in expected} == expected


def test_extract_ambiguous_product_gives_no_id():
  body = {**EXTRACT_FS, "text": "pesanan jamu rempah",
          "produk": [{"id": "A1", "nama": "Jamu Rempah Pagi", "alias": []},
                     {"id": "A2", "nama": "Jamu Rempah Malam", "alias": []}]}
  data = post("/extract", body).json()
  assert data["produk_id"] is None
  assert data["ambigu"] and data["ambigu"][0]["jenis"] == "produk"


@pytest.mark.parametrize("body", [
  {**EXTRACT_FS, "hari_ini": "bukan tanggal"},
  {**EXTRACT_FS, "text": ""},
  {key: value for key, value in EXTRACT_FS.items() if key != "hari_ini"},
])
def test_extract_bad_express_body_is_422(body):
  assert post("/extract", body).status_code == 422


def test_explain_accepts_express_shape():
  response = post("/explain", EXPLAIN_FS)
  assert response.status_code == 200
  data = response.json()
  assert data["status"] in ("ok", "template")
  assert data["faktor"] == ["Tren naik: +12%"]
  assert "4.500" in data["penjelasan"]


def test_explain_still_rejects_unknown_fields_and_bad_range():
  assert post("/explain", {**EXPLAIN_FS, "asing": 1}).status_code == 422
  assert post("/explain", {**EXPLAIN_FS, "bawah": 5000}).status_code == 422


def test_insight_accepts_express_shape_without_today():
  response = post("/insight", INSIGHT_FS)
  assert response.status_code == 200
  data = response.json()
  assert data["status"] in ("ok", "template")
  assert set(data) >= {"insight", "ringkasan", "temuan", "template_guard"}


def test_insight_summary_and_findings_come_from_checked_sentences():
  data = post("/insight", {**INSIGHT_FS, "today": "2026-12-20"}).json()
  assert data["insight"], "four rising weeks must give a pattern"
  assert data["temuan"][0]["produk_id"] == "AL"
  assert data["temuan"][0]["jenis"] == "naik"
  assert data["temuan"][0]["pesan"] == data["insight"][0]["teks"]
  assert data["ringkasan"] == data["insight"][0]["teks"]


def test_insight_no_pattern_has_empty_summary():
  data = post("/insight", {"mingguan": INSIGHT_FS["mingguan"][:2], "today": "2026-12-20"}).json()
  assert data["insight"] == [] and data["temuan"] == [] and data["ringkasan"] == ""


def test_insight_duplicate_week_is_still_422():
  rows = INSIGHT_FS["mingguan"] + [INSIGHT_FS["mingguan"][0]]
  assert post("/insight", {"mingguan": rows}).status_code == 422
