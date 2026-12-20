import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

# RAG for the cara_sop intent (rencana-teknis 6.6): find the guide passages that answer a
# question. Only three kinds of documents are allowed and recipe words are refused, so a
# recipe cannot get into the index by accident (project rule 2, Tahap M).
#
# Retrieval is TF-IDF, not embeddings or ChromaDB: the documents are small, it adds no
# dependency (scikit-learn is already here), needs no network or API key, and the index is
# rebuilt at start, which is what Render's free disk requires anyway. If the team's real
# documents make retrieval worse, swap `build_index` for embeddings; `search` stays the same.

ALLOWED_KINDS = {"cara_mencoba", "sop", "rumus"}
BANNED_WORDS = ("resep", "takaran", "komposisi")

MAX_WORDS = 300         # about 400 tokens
OVERLAP_WORDS = 40      # about 50 tokens
# A passage is relevant only if the question's content words are mostly in it. TF-IDF scores alone
# cannot tell: on the first 12 in-scope and 8 out-of-scope test questions they overlapped (0.05 to 0.27
# against 0.0 to 0.15), because words like "hari" and "cara" appear in both. The coverage rule separates
# them on those 20 questions. It was set looking at them, so treat it as a first setting, not proof.
MIN_SCORE = 0.03
MIN_COVERAGE = 0.6      # share of the question's content words found in the passage
STEM_LENGTH = 4         # crude Indonesian stemming: "dihitung" and "menghitung" are not equal, but "arti" and "artinya" are
STOPWORDS = frozenset(
  "apa yang dan di ke dari itu ini untuk dengan adalah atau bagaimana cara kapan berapa kenapa mengapa siapa mana "
  "jadi akan bisa dapat tidak tahu saya kamu kita ada oleh pada dalam sebagai juga sudah masih lebih".split())
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)


class DocumentError(Exception):
  """A guide file that must not be indexed (or cannot be read)."""


def chunk_text(text, max_words=MAX_WORDS, overlap_words=OVERLAP_WORDS):
  words = text.split()
  if not words:
    return []
  chunks, start = [], 0
  while True:
    chunks.append(" ".join(words[start:start + max_words]))
    if start + max_words >= len(words):
      return chunks
    start += max_words - overlap_words


def parse_document(path):
  match = FRONT_MATTER.match(Path(path).read_text(encoding="utf-8"))
  if not match:
    raise DocumentError(f"{path}: needs front matter with judul and jenis")
  header = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
  return {"judul": header.get("judul", "").strip(), "jenis": header.get("jenis", "").strip(), "isi": match.group(2).strip()}


def check_document(path, document):
  if not document["judul"]:
    raise DocumentError(f"{path}: judul is missing")
  if document["jenis"] not in ALLOWED_KINDS:
    raise DocumentError(f"{path}: jenis {document['jenis']!r} is not allowed, use one of {sorted(ALLOWED_KINDS)}")
  if not document["isi"]:
    raise DocumentError(f"{path}: the body is empty")
  text = f"{document['judul']} {document['isi']}".lower()
  for word in BANNED_WORDS:
    if word in text:
      raise DocumentError(f"{path}: contains {word!r}. Recipes never go into the guide index")


def load_documents(directory):
  paths = sorted(Path(directory).glob("*.md"))
  if not paths:
    raise DocumentError(f"no .md guide files in {directory}")
  documents = []
  for path in paths:
    document = parse_document(path)
    check_document(path, document)
    documents.append(document)
  return documents


def content_words(text):
  return [word for word in re.sub(r"[^a-z0-9\s]", " ", text.lower()).split() if word not in STOPWORDS]


def normalize(text):
  return " ".join(content_words(text))


def stems(words):
  return {word[:STEM_LENGTH] for word in words}


class GuideIndex:
  def __init__(self, chunks, vectorizer, matrix):
    self.chunks = chunks
    self.vectorizer = vectorizer
    self.matrix = matrix
    self.chunk_stems = [stems(content_words(f"{chunk['judul']} {chunk['isi']}")) for chunk in chunks]

  def coverage(self, query_words, chunk_number):
    if not query_words:
      return 0.0
    known = self.chunk_stems[chunk_number]
    return sum(word[:STEM_LENGTH] in known for word in query_words) / len(query_words)

  def search(self, question, k=3):
    """[{judul, isi, skor}] best first, only passages that are really about the question."""
    query_words = content_words(question)
    if not query_words:
      return []
    scores = (self.matrix @ self.vectorizer.transform([" ".join(query_words)]).T).toarray().ravel()
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [{"judul": self.chunks[i]["judul"], "isi": self.chunks[i]["isi"], "skor": round(float(scores[i]), 3)}
            for i in order if scores[i] >= MIN_SCORE and self.coverage(query_words, i) >= MIN_COVERAGE][:k]


def build_index(documents):
  chunks = [{"judul": document["judul"], "isi": text}
            for document in documents for text in chunk_text(document["isi"])]
  vectorizer = TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2), sublinear_tf=True)
  # The title is part of what is searched, so a question that names the topic finds it
  matrix = vectorizer.fit_transform([f"{chunk['judul']} {chunk['isi']}" for chunk in chunks])
  return GuideIndex(chunks, vectorizer, matrix)
