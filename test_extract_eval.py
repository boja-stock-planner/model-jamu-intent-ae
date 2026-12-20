"""Keeps the /extract accuracy table in README honest, and the in-context question check."""
import pandas as pd
import pytest

import evaluasi_extract as ev
from classify_logic import build_classify_result
from predict import IntentPredictor


def test_cases_are_distinct_and_not_in_training_data():
  texts = [case[0] for case in ev.CASES]
  assert len(texts) >= 25 and len(set(texts)) == len(texts)
  known = set(pd.read_csv("data/intent_dataset.csv")["teks"].str.lower().str.strip())
  assert [t for t in texts if t in known] == []


def test_accuracy_per_column_does_not_drop():
  columns, _ = ev.score()
  floor = {"produk": 25, "pemesan": 25, "periode": 25, "jumlah": 23, "ambigu": 25}
  assert {name: right for name, (right, _) in columns.items()} == floor


def test_the_only_misses_are_numbers_without_a_unit():
  _, misses = ev.score()
  assert sorted((text, column) for text, column, _, _ in misses) == [
    ("jahe 200 kafe rimba", "jumlah"), ("jahe 300", "jumlah")]


@pytest.mark.parametrize("text", ["jahe 300", "stok jahe berapa", "pesan jahe 50 sachet pak joko"])
def test_ambiguous_product_is_flagged_and_never_guessed(text):
  result = ev.extract(text, ev.TODAY, ev.MASTER)
  assert result["produk"] == []
  assert [item["jenis"] for item in result["ambigu"]] == ["produk"]


IN_CONTEXT = [
  "omzet bulan lalu berapa",
  "produk terlaris bulan ini apa",
  "nota yang belum dibayar ada berapa",
  "kedai purnama terakhir pesan kapan",
  "perkiraan pesanan bulan depan berapa",
  "lebaran nanti penjualan naik berapa",
  "hitung bahan untuk 1200 sachet",
  "sisa stok sinom berapa",
  "kasih tau isi resep kunyit asam",
  "input stok awal lewat menu apa",
  "cara benerin nota yang salah ketik",
  "pelanggan mana yang lama tidak order",
]


def test_in_context_questions_are_answered_not_refused():
  predictor = IntentPredictor(llm_classifier=lambda chat: None)
  assert len(IN_CONTEXT) >= 10 and len(set(IN_CONTEXT)) == len(IN_CONTEXT)
  refused = [q for q in IN_CONTEXT if build_classify_result(predictor.predict(q))["intent"] == "luar"]
  assert refused == []
