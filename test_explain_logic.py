import pytest

from ask_llm import AiError, AiQuotaError, AiTimeoutError, LlmAnswer
from explain_logic import build_explain_template, explain_forecast
from grounding import find_foreign_numbers

# Synthetic numbers, shaped like GET /perkiraan/:produkId (rencana-teknis A.x)
DATA = {
  "produk": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000, "mae": 1300,
  "tren": {"arah": "naik", "persen": 50, "label": "naik dari biasanya"},
  "faktor": ["Mendekati Lebaran (3 minggu lagi): +12%", "Musim hujan di Area Demo B: +4%"],
}
GOOD = "Perkiraan Rempah Pagi **4.500 sachet**, kisaran 3.000 sampai 6.000, tren naik 50%."
BAD = "Perkiraan Rempah Pagi 4.700 sachet."


class FakeLlm:
  def __init__(self, *outcomes):
    self.outcomes = list(outcomes)
    self.calls = []

  def __call__(self, messages):
    self.calls.append(messages)
    outcome = self.outcomes.pop(0)
    if isinstance(outcome, Exception):
      raise outcome
    return LlmAnswer(outcome, "fake-model")


def test_good_answer_is_returned_as_ok():
  llm = FakeLlm(GOOD)
  result = explain_forecast(DATA, llm)
  assert result == {"penjelasan": GOOD, "sumber": ["perkiraan"], "status": "ok", "template_guard": False}
  assert len(llm.calls) == 1


def test_foreign_number_retries_once_then_ok():
  llm = FakeLlm(BAD, GOOD)
  result = explain_forecast(DATA, llm)
  assert result["status"] == "ok" and result["penjelasan"] == GOOD
  assert "4.700" in llm.calls[1][-1]["content"]


def test_foreign_number_twice_gives_template():
  result = explain_forecast(DATA, FakeLlm(BAD, BAD))
  assert result["status"] == "template"
  assert result["penjelasan"] == build_explain_template(DATA)


@pytest.mark.parametrize("error", [AiError("x"), AiTimeoutError("x")])
def test_llm_failure_gives_template_never_an_error(error):
  # The template needs only the request itself, so a slow or broken LLM is never a 5xx here
  result = explain_forecast(DATA, FakeLlm(error))
  assert result["status"] == "template"


def test_quota_is_raised_so_express_can_decide():
  with pytest.raises(AiQuotaError):
    explain_forecast(DATA, FakeLlm(AiQuotaError("x")))


def test_empty_answer_gives_template():
  assert explain_forecast(DATA, FakeLlm("  ", "")) ["status"] == "template"


@pytest.mark.parametrize("data", [
  DATA,
  {"produk": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000},
  {**DATA, "mae": 0, "faktor": []},
  {**DATA, "tren": {"arah": "turun", "persen": 12.5}},
  {**DATA, "perkiraan": 1234567, "bawah": 1000000, "atas": 1500000},
], ids=["full", "minimal", "zero_mae", "decimal_trend", "big_numbers"])
def test_template_never_contains_foreign_numbers(data):
  text = build_explain_template(data)
  assert find_foreign_numbers(text, data) == []
  assert data["produk"] in text


def test_template_has_every_given_number_in_indonesian_format():
  text = build_explain_template(DATA)
  for expected in ["4.500", "3.000", "6.000", "1.300", "50%"]:
    assert expected in text


def test_template_skips_what_is_missing():
  text = build_explain_template({"produk": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000})
  assert "MAE" not in text and "tren" not in text.lower()


def test_prompt_carries_data_but_the_system_prompt_forbids_recipes_and_new_numbers():
  llm = FakeLlm(GOOD)
  explain_forecast(DATA, llm)
  system = llm.calls[0][0]["content"]
  assert "DILARANG" in system and "resep" in system.lower()
  assert "4500" in llm.calls[0][-1]["content"]


@pytest.mark.parametrize("llm, guard", [
  (lambda: FakeLlm(BAD, BAD), True),
  (lambda: FakeLlm(BAD, GOOD), False),
  (lambda: FakeLlm(GOOD), False),
  (lambda: FakeLlm(AiError("x")), False),
  (lambda: FakeLlm(AiTimeoutError("x")), False),
], ids=["bad_twice", "repaired", "good", "down", "slow"])
def test_template_guard_only_when_the_number_check_rejected_the_answer(llm, guard):
  assert explain_forecast(DATA, llm())["template_guard"] is guard
