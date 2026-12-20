from datetime import date, timedelta

import pytest

from ask_llm import AiError, AiQuotaError, AiTimeoutError, LlmAnswer
from grounding import find_foreign_numbers
from insight_logic import build_insight_template, generate_insights

TODAY = date(2026, 12, 20)
LAST_WEEK = date(2026, 12, 7)


def series(produk_id, quantities, nama):
  return [{"minggu": LAST_WEEK - timedelta(weeks=len(quantities) - 1 - i), "produkId": produk_id,
           "qty": qty, "nama": nama} for i, qty in enumerate(quantities)]


ROWS = series("AL", [100, 150, 220, 300], "Rempah Pagi") + series("OR", [400, 400, 400, 400, 100], "Jahe Hangat")
# Ranked: OR anjlok (-75%) first, AL naik_beruntun (+200%) ... AL is stronger, so AL then OR
GOOD = ("1. Pesanan Rempah Pagi naik 3 minggu berturut-turut, dari 100 jadi 300 sachet.\n"
        "2. Pesanan Jahe Hangat anjlok ke 100 sachet, jauh di bawah rata-rata 400.")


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


def run(llm, rows=ROWS):
  return generate_insights(rows, TODAY, llm)


def test_good_answer_gives_one_insight_per_pattern_in_order():
  llm = FakeLlm(GOOD)
  result = run(llm)
  assert result["status"] == "ok"
  assert [i["produkId"] for i in result["insight"]] == ["AL", "OR"]
  assert result["insight"][0]["teks"].startswith("Pesanan Rempah Pagi naik 3 minggu")
  assert result["insight"][0]["pola"] == "naik_beruntun"
  assert result["insight"][0]["angka"]["ke"] == 300
  assert len(llm.calls) == 1


def test_no_pattern_means_no_llm_call():
  llm = FakeLlm()
  result = run(llm, rows=series("AL", [100, 101, 99, 100], "Rempah Pagi"))
  assert result == {"insight": [], "status": "ok", "template_guard": False}
  assert llm.calls == []


def test_fewer_than_four_points_says_nothing():
  assert run(FakeLlm(), rows=series("AL", [100, 150, 300], "Rempah Pagi"))["insight"] == []


@pytest.mark.parametrize("bad_answer", [
  "1. Pesanan Rempah Pagi naik 3 minggu berturut-turut, dari 100 jadi 350 sachet.\n2. Jahe Hangat anjlok ke 100 sachet.",   # changed number
  "1. Rempah Pagi naik.\n2. Jahe Hangat turun 80%.",                                                                         # added number
  "1. Rempah Pagi naik 3 minggu.",                                                                                           # one line short
  "Rempah Pagi naik 3 minggu, Jahe Hangat anjlok ke 100.",                                                                   # no list
  "",
], ids=["changed", "added", "short", "no_list", "empty"])
def test_bad_answer_retries_once_then_template(bad_answer):
  llm = FakeLlm(bad_answer, bad_answer)
  result = run(llm)
  assert result["status"] == "template"
  assert len(llm.calls) == 2
  assert [i["teks"] for i in result["insight"]] == [build_insight_template(i) for i in result["insight"]]


def test_retry_can_repair_the_answer():
  llm = FakeLlm("1. Rempah Pagi naik jadi 350 sachet.\n2. Jahe Hangat anjlok ke 100.", GOOD)
  result = run(llm)
  assert result["status"] == "ok"
  assert "350" in llm.calls[1][-1]["content"]


def test_numbers_of_another_pattern_do_not_count():
  # 300 belongs to line 1, but line 2 (Jahe Hangat) may not use it
  swapped = ("1. Pesanan Rempah Pagi naik 3 minggu, dari 100 jadi 300 sachet.\n"
             "2. Jahe Hangat anjlok ke 300 sachet.")
  assert run(FakeLlm(swapped, swapped))["status"] == "template"


@pytest.mark.parametrize("error", [AiError("x"), AiTimeoutError("x")])
def test_llm_failure_gives_template_never_an_error(error):
  result = run(FakeLlm(error))
  assert result["status"] == "template"
  assert len(result["insight"]) == 2


def test_quota_is_raised():
  with pytest.raises(AiQuotaError):
    run(FakeLlm(AiQuotaError("x")))


def test_template_numbers_all_come_from_the_pattern():
  result = run(FakeLlm(AiError("x")))
  for item in result["insight"]:
    assert find_foreign_numbers(item["teks"], {"produk": item["nama"], "angka": item["angka"]}) == []
    assert item["nama"] in item["teks"]


@pytest.mark.parametrize("quantities, expected_words", [
  ([100, 150, 220, 300], ["naik", "3 minggu berturut-turut", "100", "300"]),
  ([300, 220, 150, 100], ["turun", "3 minggu berturut-turut", "300", "100"]),
  ([100, 100, 100, 100, 400], ["melonjak", "400", "100"]),
  ([400, 400, 400, 400, 100], ["anjlok", "100", "400"]),
], ids=["rise", "fall", "spike", "drop"])
def test_template_wording(quantities, expected_words):
  (item,) = run(FakeLlm(AiError("x")), rows=series("AL", quantities, "Rempah Pagi"))["insight"]
  for word in expected_words:
    assert word in item["teks"]


def test_prompt_says_the_pattern_is_already_chosen():
  llm = FakeLlm(GOOD)
  run(llm)
  system = llm.calls[0][0]["content"]
  assert "DILARANG" in system and "resep" in system.lower()
  assert "naik_beruntun" in llm.calls[0][-1]["content"]


def test_template_guard_true_only_when_the_number_check_rejected_the_answer():
  bad = "1. Rempah Pagi naik jadi 999 sachet.\n2. Jahe Hangat anjlok ke 100."
  assert run(FakeLlm(bad, bad))["template_guard"] is True
  assert run(FakeLlm(AiError("x")))["template_guard"] is False
  assert run(FakeLlm(AiTimeoutError("x")))["template_guard"] is False
