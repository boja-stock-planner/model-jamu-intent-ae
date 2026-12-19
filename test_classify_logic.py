from classify_logic import build_document_result
from predict import Prediction


def make_prediction(top_choices):
  # Only top_choices matters for build_document_result, so other fields get dummy values
  return Prediction(
    clean_text="dummy",
    intent=None,
    source="ask_user",
    provider=None,
    model_confidence=top_choices[0][1],
    unknown_word_ratio=0.0,
    top_choices=top_choices,
    probabilities={},
  )


def test_document_answers_when_score_high_and_gap_wide():
  prediction = make_prediction([("data_bisnis", 0.80), ("data_perkiraan", 0.10)])
  result = build_document_result(prediction)
  assert result["aksi"] == "jawab"
  assert result["intent"] == "data_bisnis"
  assert result["pilihan"] == []


def test_document_asks_back_when_score_below_minimum():
  prediction = make_prediction([("data_bisnis", 0.55), ("data_perkiraan", 0.30)])
  result = build_document_result(prediction)
  assert result["aksi"] == "tanya_balik"
  assert result["intent"] is None
  assert result["pilihan"] == ["data_bisnis", "data_perkiraan"]


def test_document_asks_back_when_gap_too_small():
  prediction = make_prediction([("data_bisnis", 0.65), ("data_perkiraan", 0.58)])
  result = build_document_result(prediction)
  assert result["aksi"] == "tanya_balik"
  assert result["pilihan"] == ["data_bisnis", "data_perkiraan"]
  