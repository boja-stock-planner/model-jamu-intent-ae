"""Tahap I experiments: class balance, n-grams, C, thresholds, and a probe of regional-language chats.

Run:  python tuning_model.py        (about 2-4 minutes on a laptop CPU, no network, no LLM)

Every choice is made on the training data only: 5-fold grouped cross-validation is the "dev set".
The test set is read once, at the very end, to report the settings that are already chosen.
Tuning on the test set would make its score optimistic (overfitting to the test set).

Rule fixed BEFORE running, so the result cannot be bent to fit: the feature setting changes only
if a candidate beats the current one by at least 0.005 macro F1 in the mean of 3 CV seeds AND in
every seed. Otherwise the current one stays: a smaller gain is inside the fold-to-fold noise.
"""
import warnings

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import confusion_matrix, f1_score, recall_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, cross_validate
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.svm import LinearSVC

from evaluasi_model import load_split
from predict import CONFIDENCE_THRESHOLD, UNKNOWN_WORD_LIMIT, IntentPredictor

warnings.filterwarnings("ignore")

SEEDS = (42, 7, 2024)
MIN_GAIN = 0.005
CURRENT = {"word": (1, 2), "char": (3, 5)}


def make_vectorizer(word=(1, 2), char=(3, 5)):
  parts = []
  if word:
    parts.append(("kata", TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", ngram_range=word)))
  if char:
    parts.append(("huruf", TfidfVectorizer(analyzer="char_wb", ngram_range=char)))
  return FeatureUnion(parts)


def make_svm(c=1.0, balanced=True):
  return LinearSVC(C=c, class_weight="balanced" if balanced else None)


def cv_scores(train, seed, vectorizer, classifier):
  cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
  pipeline = make_pipeline(vectorizer, classifier)
  return cross_validate(pipeline, train["teks_bersih"], train["intent"], groups=train["induk_id"],
                        cv=cv, scoring="f1_macro")["test_score"]


def mean_over_seeds(train, make_pipeline_parts):
  per_seed = [cv_scores(train, seed, *make_pipeline_parts()).mean() for seed in SEEDS]
  return np.mean(per_seed), per_seed


# --------------------------------------------------------------------------- 1. class balance
def class_balance(train):
  print("\n## 1. Keseimbangan kelas dan class_weight (data dev)\n")
  print("Jumlah kalimat latih per intent:", train["intent"].value_counts().to_dict())
  cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
  print("\n| class_weight | F1 makro CV (3 seed) | recall data_resep (OOF) |\n|---|---|---|")
  for balanced in (False, True):
    mean, _ = mean_over_seeds(train, lambda b=balanced: (make_vectorizer(), make_svm(balanced=b)))
    predicted = cross_val_predict(make_pipeline(make_vectorizer(), make_svm(balanced=balanced)),
                                  train["teks_bersih"], train["intent"], groups=train["induk_id"], cv=cv)
    recall = recall_score(train["intent"], predicted, labels=["data_resep"], average="macro")
    print(f"| {'balanced' if balanced else 'tanpa'} | {mean:.3f} | {recall:.3f} |")


# --------------------------------------------------------------------------- 2. n-grams
def ngram_search(train):
  print("\n## 2. N-gram (data dev, SVM balanced C=1)\n")
  configs = {
    "kata 1 + huruf 3-5": {"word": (1, 1), "char": (3, 5)},
    "kata 1-2 + huruf 3-5 (sekarang)": CURRENT,
    "kata 1-3 + huruf 3-5": {"word": (1, 3), "char": (3, 5)},
    "kata 1-2 saja": {"word": (1, 2), "char": None},
    "huruf 3-5 saja": {"word": None, "char": (3, 5)},
    "kata 1-2 + huruf 2-4": {"word": (1, 2), "char": (2, 4)},
    "kata 1-2 + huruf 3-6": {"word": (1, 2), "char": (3, 6)},
    "kata 1-2 + huruf 4-6": {"word": (1, 2), "char": (4, 6)},
  }
  results = {}
  for name, setting in configs.items():
    results[name] = mean_over_seeds(train, lambda s=setting: (make_vectorizer(**s), make_svm()))

  base_mean, base_seeds = results["kata 1-2 + huruf 3-5 (sekarang)"]
  print(f"| Konfigurasi | F1 makro CV (rata-rata 3 seed) | per seed ({', '.join(map(str, SEEDS))}) | selisih vs sekarang | lolos aturan? |")
  print("|---|---|---|---|---|")
  winners = []
  for name, (mean, seeds) in results.items():
    gain = mean - base_mean
    passes = name != "kata 1-2 + huruf 3-5 (sekarang)" and gain >= MIN_GAIN and all(
      s - b >= MIN_GAIN for s, b in zip(seeds, base_seeds))
    if passes:
      winners.append(name)
    print(f"| {name} | {mean:.3f} | {' / '.join(f'{s:.3f}' for s in seeds)} | {gain:+.3f} | {'ya' if passes else 'tidak'} |")
  print("\nKeputusan:", f"ganti ke {winners}" if winners else "TIDAK diganti, tidak ada kandidat yang lolos aturan.")


# --------------------------------------------------------------------------- 3. C
def c_search(train):
  print("\n## 3. Nilai C (data dev, fitur sekarang)\n")
  print("| C | F1 makro CV (rata-rata 3 seed) |\n|---|---|")
  for c in (0.1, 0.5, 1, 2, 5):
    mean, _ = mean_over_seeds(train, lambda c=c: (make_vectorizer(), make_svm(c=c)))
    print(f"| {c} | {mean:.3f} |")


# --------------------------------------------------------------------------- 4. confusion matrix (dev)
def confusion(train):
  print("\n## 4. Confusion matrix (data dev, prediksi out-of-fold, seed 42)\n")
  cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
  predicted = cross_val_predict(make_pipeline(make_vectorizer(), make_svm()), train["teks_bersih"],
                                train["intent"], groups=train["induk_id"], cv=cv)
  labels = sorted(train["intent"].unique())
  matrix = confusion_matrix(train["intent"], predicted, labels=labels)
  print("| asli \\ tebakan | " + " | ".join(labels) + " |\n|---|" + "---|" * len(labels))
  for label, row in zip(labels, matrix):
    print(f"| {label} | " + " | ".join(str(n) for n in row) + " |")
  pairs = [(matrix[i, j], labels[i], labels[j]) for i in range(len(labels)) for j in range(len(labels)) if i != j]
  print("\nPertukaran terbanyak (asli -> tebakan):", [f"{a}->{b}: {n}" for n, a, b in sorted(pairs, reverse=True)[:5]])
  print(f"F1 makro out-of-fold: {f1_score(train['intent'], predicted, average='macro'):.3f}")


# --------------------------------------------------------------------------- 5. thresholds
def out_of_fold_scores(train, predictor):
  """Calibrated top-1/top-2 scores for every training sentence, from a model that never saw it.
  Calibration happens inside the learning part of each fold, like in the notebook."""
  outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
  texts, labels, groups = train["teks_bersih"].to_numpy(), train["intent"].to_numpy(), train["induk_id"].to_numpy()
  top1, top2, guess = np.zeros(len(train)), np.zeros(len(train)), np.empty(len(train), dtype=object)

  for learn, held in outer.split(texts, labels, groups=groups):
    inner = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42).split(
      texts[learn], labels[learn], groups=groups[learn]))
    model = CalibratedClassifierCV(make_pipeline(make_vectorizer(), make_svm()), cv=inner, ensemble=False)
    model.fit(texts[learn], labels[learn])
    probabilities = model.predict_proba(texts[held])
    order = np.argsort(-probabilities, axis=1)
    top1[held] = probabilities[np.arange(len(held)), order[:, 0]]
    top2[held] = probabilities[np.arange(len(held)), order[:, 1]]
    guess[held] = model.classes_[order[:, 0]]

  unknown = np.array([predictor.unknown_word_ratio(text) for text in texts])
  return pd.DataFrame({"top1": top1, "gap": top1 - top2, "unknown": unknown,
                       "correct": guess == labels, "intent": labels, "guess": guess})


def model_llm_row(scores, threshold):
  answered = (scores["top1"] >= threshold) & (scores["unknown"] < UNKNOWN_WORD_LIMIT)
  return answered.mean(), scores.loc[answered, "correct"].mean()


def document_row(scores, min_score, min_gap, with_unknown_rule=False):
  answered = (scores["top1"] >= min_score) & (scores["gap"] >= min_gap)
  if with_unknown_rule:
    answered &= scores["unknown"] < UNKNOWN_WORD_LIMIT
  return answered.mean(), scores.loc[answered, "correct"].mean()


def thresholds(dev):
  print("\n## 5. Ambang dari data dev (prediksi out-of-fold, model terkalibrasi)\n")
  print(f"{len(dev)} kalimat. Akurasi model pada semua kalimat: {dev['correct'].mean():.3f}\n")

  print("### Jalur `model_llm`: model menjawab bila skor >= ambang dan kata asing < 40%\n")
  print("| Ambang | Dijawab model | Akurasi yang dijawab model | Diteruskan ke LLM |\n|---|---|---|---|")
  for threshold in (0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.9):
    share, accuracy = model_llm_row(dev, threshold)
    mark = " (sekarang)" if threshold == CONFIDENCE_THRESHOLD else ""
    print(f"| {threshold:.2f}{mark} | {share:.1%} | {accuracy:.1%} | {1 - share:.1%} |")

  print("\n### Jalur `document`: model menjawab bila skor >= batas skor dan selisih >= batas selisih\n")
  print("| Batas skor | Batas selisih | Tanya balik | Akurasi yang dijawab |\n|---|---|---|---|")
  for min_score in (0.5, 0.6, 0.7):
    for min_gap in (0.05, 0.10, 0.15, 0.20, 0.30):
      share, accuracy = document_row(dev, min_score, min_gap)
      mark = " (sekarang)" if (min_score, min_gap) == (0.6, 0.15) else ""
      print(f"| {min_score:.2f}{mark} | {min_gap:.2f} | {1 - share:.1%} | {accuracy:.1%} |")

  share, accuracy = document_row(dev, 0.6, 0.15, with_unknown_rule=True)
  base_share, base_accuracy = document_row(dev, 0.6, 0.15)
  print(f"\n`document` sekarang (0,60 / 0,15): tanya balik {1 - base_share:.1%}, akurasi yang dijawab {base_accuracy:.1%}.")
  print(f"`document` + aturan kata asing < 40%: tanya balik {1 - share:.1%}, akurasi yang dijawab {accuracy:.1%}.")
  unknown_high = dev["unknown"] >= UNKNOWN_WORD_LIMIT
  print(f"Kalimat dev dengan kata asing >= 40%: {unknown_high.sum()} ({unknown_high.mean():.1%}); "
        f"akurasi model pada kalimat itu {dev.loc[unknown_high, 'correct'].mean():.1%}" if unknown_high.any()
        else "Tidak ada kalimat dev dengan kata asing >= 40%.")
  return dev


# --------------------------------------------------------------------------- 6. regional probe
# Written for this probe by the assistant, NOT checked by a native speaker, and NOT part of the
# training data. It only shows how the two policies behave on Javanese chats; it is not a benchmark.
JAVANESE_PROBE = [
  ("piro stok jahe merah saiki", "data_produksi"),
  ("omzet sasi iki piro", "data_bisnis"),
  ("pesenan sasi ngarep bakal munggah ora", "data_perkiraan"),
  ("carane mbenakke nota sing salah", "cara_sop"),
  ("resep jamu kunyit asem isine opo wae", "data_resep"),
  ("aku arep gawe 1000 sachet butuh bahan piro", "data_produksi"),
  ("wingi sing durung mbayar sopo wae", "data_bisnis"),
  ("kepriye carane nambah stok awal", "cara_sop"),
  ("sesuk udan ora", "luar"),
  ("regane emas saiki piro", "luar"),
  ("jenenge presiden kuwi sopo", "luar"),
  ("kapan kafe rimba pesen maneh", "data_perkiraan"),
]


def regional_probe(predictor):
  from classify_logic import build_classify_result, build_document_result

  print("\n## 6. Uji awal kalimat bahasa Jawa (12 kalimat buatan, tanpa LLM)\n")
  print("| Kalimat | Label yang dimaksud | Skor | Kata asing | `model_llm` | `document` |\n|---|---|---|---|---|---|")
  rows = []
  for text, expected in JAVANESE_PROBE:
    prediction = predictor.predict(text)
    llm_policy, document = build_classify_result(prediction), build_document_result(prediction)
    llm_text = "tanya balik / LLM" if prediction.intent is None else f"menjawab `{prediction.intent}`"
    document_text = "tanya balik" if document["intent"] is None else f"menjawab `{document['intent']}`"
    rows.append((expected, prediction.intent, document["intent"], prediction.unknown_word_ratio))
    print(f"| {text} | {expected} | {prediction.model_confidence:.2f} | {prediction.unknown_word_ratio:.0%} | {llm_text} | {document_text} |")
  n = len(rows)
  document_answered = [r for r in rows if r[2] is not None]
  print(f"\n`document` menjawab {len(document_answered)} dari {n} kalimat; benar {sum(r[0] == r[2] for r in document_answered)} dari yang dijawab.")
  llm_answered = [r for r in rows if r[1] is not None]
  print(f"`model_llm` tanpa LLM menjawab sendiri {len(llm_answered)} dari {n}; benar {sum(r[0] == r[1] for r in llm_answered)}.")


# --------------------------------------------------------------------------- 7. test set, once
def test_report(test, predictor):
  import joblib
  from pathlib import Path

  print("\n## 7. Data uji (dilihat sekali, dengan pengaturan yang sudah dipilih di atas)\n")
  model = joblib.load(Path(__file__).parent / "model_intent.joblib")
  probabilities = model.predict_proba(test["teks_bersih"])
  order = np.argsort(-probabilities, axis=1)
  rows = np.arange(len(test))
  scores = pd.DataFrame({
    "top1": probabilities[rows, order[:, 0]],
    "gap": probabilities[rows, order[:, 0]] - probabilities[rows, order[:, 1]],
    "unknown": [predictor.unknown_word_ratio(text) for text in test["teks_bersih"]],
    "correct": model.classes_[order[:, 0]] == test["intent"].to_numpy(),
  })
  share, accuracy = model_llm_row(scores, CONFIDENCE_THRESHOLD)
  print(f"{len(test)} kalimat. `model_llm` (0,70): dijawab model {share:.1%} dengan akurasi {accuracy:.1%}, diteruskan ke LLM {1 - share:.1%}.")
  share, accuracy = document_row(scores, 0.6, 0.15)
  print(f"`document` (0,60 / 0,15): tanya balik {1 - share:.1%}, akurasi yang dijawab {accuracy:.1%}.")
  share, accuracy = document_row(scores, 0.6, 0.15, with_unknown_rule=True)
  print(f"`document` + kata asing < 40%: tanya balik {1 - share:.1%}, akurasi yang dijawab {accuracy:.1%}.")


def main():
  train, test, _ = load_split()
  predictor = IntentPredictor(llm_classifier=lambda chat: None)
  print(f"train {len(train)} | test {len(test)} (test tidak dipakai sampai bagian 7)")

  class_balance(train)
  ngram_search(train)
  c_search(train)
  confusion(train)
  dev = out_of_fold_scores(train, predictor)
  thresholds(dev)
  regional_probe(predictor)
  test_report(test, predictor)


if __name__ == "__main__":
  main()
