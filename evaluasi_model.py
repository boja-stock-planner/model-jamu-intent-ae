"""Reproduces the model comparison table in README.md.

Same split, same features and same metric as Klasifikasi_Intent.ipynb, plus two columns the
notebook does not have: latency and size. Run:  python evaluasi_model.py

Nothing here calls an LLM or the network. It takes about a minute on a laptop CPU.
"""
import io
import platform
import statistics
import time
import warnings
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold, cross_validate
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.svm import LinearSVC

from preprocessing import Preprocessor

warnings.filterwarnings("ignore", message="Unknown solver options")  # same filter as the notebook

ROOT = Path(__file__).parent
LATENCY_SAMPLE = 300   # how many test sentences are timed, one at a time like in production
LATENCY_ROUNDS = 3


def load_split():
  """Train and test exactly as the notebook makes them (sections 4.3 and 5)."""
  preprocessor = Preprocessor.dari_file()
  df = pd.read_csv(ROOT / "data" / "intent_dataset.csv")
  df["teks_bersih"] = df["teks"].apply(preprocessor.preprocess)

  # The CSV has its own "split" column, but the notebook ignores it and splits again,
  # keeping sentences of the same parent (induk_id) together so nothing leaks into test.
  splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
  train_index, test_index = next(splitter.split(df, y=df["intent"], groups=df["induk_id"]))
  train, test = df.iloc[train_index], df.iloc[test_index]

  train = train.drop_duplicates(subset="teks_bersih")
  train = train[~train["teks_bersih"].isin(test["teks_bersih"])]
  return train, test, preprocessor


def make_vectorizer():
  # Words (1-2 together) plus 3-5 letter pieces, so spelling variants still share features
  return FeatureUnion([
    ("kata", TfidfVectorizer(token_pattern=r"(?u)\b\w+\b", ngram_range=(1, 2))),
    ("huruf", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))),
  ])


def kilobytes(model):
  buffer = io.BytesIO()
  joblib.dump(model, buffer)
  return len(buffer.getvalue()) / 1024


def latency_ms(predict_one, sentences, rounds=LATENCY_ROUNDS):
  """Median and 95th percentile of one prediction on one sentence, in milliseconds."""
  timings = []
  for _ in range(rounds):
    for sentence in sentences:
      start = time.perf_counter()
      predict_one(sentence)
      timings.append((time.perf_counter() - start) * 1000)
  timings.sort()
  return statistics.median(timings), timings[int(len(timings) * 0.95)]


def main():
  train, test, preprocessor = load_split()
  print(f"train {len(train)} | test {len(test)} | python {platform.python_version()} | "
        f"scikit-learn {sklearn.__version__} | {platform.machine()}")

  candidates = {
    "Naive Bayes (ComplementNB)": ComplementNB(),
    "Logistic Regression (balanced)": LogisticRegression(max_iter=1000, class_weight="balanced"),
    "Linear SVM (balanced, C=1)": LinearSVC(class_weight="balanced", C=1),
  }
  cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
  sample = test["teks_bersih"].tolist()[:LATENCY_SAMPLE]

  rows = []
  for name, classifier in candidates.items():
    pipeline = make_pipeline(make_vectorizer(), classifier)
    cv_scores = cross_validate(pipeline, train["teks_bersih"], train["intent"],
                               groups=train["induk_id"], cv=cv, scoring="f1_macro")["test_score"]
    fitted = clone(pipeline).fit(train["teks_bersih"], train["intent"])
    predicted = fitted.predict(test["teks_bersih"])
    median, p95 = latency_ms(lambda text: fitted.predict([text]), sample)
    rows.append((name, cv_scores.mean(), cv_scores.std(), f1_score(test["intent"], predicted, average="macro"),
                 accuracy_score(test["intent"], predicted), median, p95, kilobytes(fitted)))

  # The model that is actually shipped: the calibrated SVM from model_intent.joblib
  shipped = joblib.load(ROOT / "model_intent.joblib")
  predicted = shipped.predict(test["teks_bersih"])
  median, p95 = latency_ms(lambda text: shipped.predict_proba([text]), sample)
  size = (ROOT / "model_intent.joblib").stat().st_size / 1024
  rows.append(("Linear SVM + kalibrasi (model_intent.joblib)", float("nan"), float("nan"),
               f1_score(test["intent"], predicted, average="macro"),
               accuracy_score(test["intent"], predicted), median, p95, size))

  # Preprocessing is the same for every model, so it is timed once. One round on a fresh
  # Preprocessor: it remembers every word it has fixed, so a second round would only time the cache.
  fresh = Preprocessor.dari_file()
  pre_median, pre_p95 = latency_ms(fresh.preprocess, test["teks"].tolist()[:LATENCY_SAMPLE], rounds=1)

  print("\n| Model | F1 makro CV (5-fold) | F1 makro test | Akurasi test | Latensi median (ms) | Latensi p95 (ms) | Ukuran (KB) |")
  print("|---|---|---|---|---|---|---|")
  for name, cv_mean, cv_std, test_f1, test_acc, median, p95, size in rows:
    cv_text = "-" if cv_mean != cv_mean else f"{cv_mean:.3f} ± {cv_std:.3f}"
    print(f"| {name} | {cv_text} | {test_f1:.3f} | {test_acc:.3f} | {median:.2f} | {p95:.2f} | {size:,.0f} |")
  print(f"\nPreprocessing (sama untuk semua model): median {pre_median:.2f} ms, p95 {pre_p95:.2f} ms per kalimat (cache kata kosong)")


if __name__ == "__main__":
  main()
