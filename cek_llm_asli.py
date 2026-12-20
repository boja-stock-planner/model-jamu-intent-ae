"""One-command check against the REAL LLM providers. Run it on your own machine:

    python cek_llm_asli.py

Keys are read from .env (GEMINI_API_KEY, AI_API_KEY, GROQ_API_KEY), never printed.
The chat texts below are made-up examples. Providers without a key are skipped, and it
prints PASS or FAIL for each check, so you can paste the result to the team.
All the tests in this repo use a fake LLM; this is the only place a real one is called.
"""
import sys

from ask_llm import AiError, call_llm
from ask_logic import answer_question
from grounding import find_foreign_numbers
from llm_fallback import PROVIDERS, classify_with_llm

CLASSIFY_CASES = [
  ("pekan kmrn omzet dari dumi brp rupiah", "data_bisnis"),
  ("lebaran nanti penjualan naik berapa", "data_perkiraan"),
  ("hitung daun kelor buat 1200 sachet", "data_produksi"),
  ("input stok awal lewat menu apa", "cara_sop"),
  ("siapa presiden indonesia sekarang", "luar"),
]

KONTEKS = {"saran": [{"produk": "Rempah Pagi", "buat": 2500, "satuan": "sachet", "stok": 800,
                      "perkiraan30hari": 3300}]}


def check(name, ok, detail=""):
  print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))
  return ok


def main():
  active = [p.name for p in PROVIDERS if p.has_key()]
  if not active:
    print("Tidak ada kunci di .env (GEMINI_API_KEY / AI_API_KEY / GROQ_API_KEY). Isi dulu, lalu ulangi.")
    return 2
  print("Penyedia aktif:", ", ".join(active))
  results = []

  for provider in PROVIDERS:
    if not provider.has_key():
      continue
    print(f"\n== {provider.name} ({provider.model}) ==")
    for chat, expected in CLASSIFY_CASES:
      got = classify_with_llm(chat, providers=[provider])
      results.append(check(f"intent '{chat}'", bool(got) and got.intent == expected,
                           f"harapan {expected}, dapat {got.intent if got else 'tidak ada jawaban'}"))
    try:
      answer = answer_question("Kenapa Rempah Pagi harus dibuat 2.500?", "beranda", "data_produksi", KONTEKS,
                               lambda messages, p=provider: call_llm(messages, providers=[p]))
      results.append(check("/ask: dijawab LLM, bukan template", answer["status"] == "ok", f"status {answer['status']}"))
      results.append(check("/ask: tidak ada angka asing", not find_foreign_numbers(answer["jawaban"], KONTEKS)))
      print("Jawaban:", answer["jawaban"])
    except AiError as error:
      results.append(check("/ask", False, type(error).__name__))

  print(f"\n{sum(results)}/{len(results)} lolos")
  return 0 if all(results) else 1


if __name__ == "__main__":
  sys.exit(main())
