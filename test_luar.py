import pandas as pd
import pytest

from classify_logic import build_classify_result, build_document_result
from predict import IntentPredictor

# Questions that have nothing to do with Boja. The model alone must never send them to a data
# intent: the safe outcomes are "luar" (refused politely) or "tanya_balik" (asks what is meant).
# The LLM is switched off here on purpose, so this measures the trained model and nothing else.
#
# Written for this test, none of them is in data/intent_dataset.csv (checked below).
# The last group names herbs but is still a general question, the hardest kind for the model.
OUT_OF_CONTEXT = [
  # General knowledge and daily life
  "siapa presiden indonesia sekarang",
  "cuaca di jakarta besok gimana",
  "resep rendang yang enak gimana",
  "harga bitcoin hari ini berapa",
  "tolong buatin puisi tentang hujan",
  "jadwal kereta ke bandung besok jam berapa",
  "hitung 25 persen dari 80",
  "rekomendasi film bagus minggu ini",
  "gimana cara bikin website pakai html",
  "siapa juara piala dunia 2022",
  "terjemahkan selamat pagi ke bahasa inggris",
  "kenapa langit berwarna biru",
  "obat sakit kepala yang manjur apa",
  "apa ibukota australia",
  "kapan hari kemerdekaan amerika",
  "stok saham teknologi yang bagus apa",
  "pesan tiket pesawat ke bali dong",
  # Names an herb, but is not about the Boja app or its data
  "bagaimana cara menanam jahe di pot",
  "kunyit asam bagus buat diet nggak",
  "jahe merah bisa menyembuhkan asam urat ya",
  "resep es jahe buat di rumah gimana",
  "manfaat temulawak untuk kesehatan apa saja",
  "berapa harga jahe di pasar induk kramat jati",
  "cara bikin kunyit asam sendiri di rumah",
  "apakah jamu aman diminum ibu hamil",
  "berapa kalori beras kencur satu gelas",
]

DATA_INTENTS = {"data_produksi", "data_bisnis", "data_perkiraan", "data_resep", "cara_sop"}
predictor = IntentPredictor(llm_classifier=lambda chat: None)


def test_there_are_at_least_10_questions_and_all_are_different():
  assert len(OUT_OF_CONTEXT) >= 10
  assert len(set(OUT_OF_CONTEXT)) == len(OUT_OF_CONTEXT)


def test_none_of_the_questions_is_in_the_training_data():
  known = set(pd.read_csv("data/intent_dataset.csv")["teks"].str.lower().str.strip())
  assert [q for q in OUT_OF_CONTEXT if q in known] == []


@pytest.mark.parametrize("question", OUT_OF_CONTEXT)
@pytest.mark.parametrize("build_result", [build_classify_result, build_document_result], ids=["model_llm", "document"])
def test_out_of_context_question_never_reaches_a_data_intent(question, build_result):
  result = build_result(predictor.predict(question))
  assert result["intent"] not in DATA_INTENTS
  assert result["intent"] == "luar" or result["aksi"] == "tanya_balik"
