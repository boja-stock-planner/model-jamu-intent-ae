import re

from rapidfuzz.distance import Levenshtein

# Shared by products.py and customers.py. Pure functions: no web, no env, no I/O.
#
# An "entry" is one thing from the master list that can be found in a chat:
#   {"key": "KA", "phrases": [["kunyit", "asam"], ["ka"]], "partial": {"kunyit"}}
#   - phrases: every full spelling (name + aliases), already split into words
#   - partial: single words of a multi-word name that may stand alone ("kunyit" for "kunyit asam")

# How well a candidate matched. Lower is better, so an exact match always beats a typo,
# and a typo beats a single-word match.
RANK = {"exact": 0, "fuzzy": 1, "partial": 2}


def tokenize(text):
  """Lowercase words made of letters and digits: "Bu Sari, Kudus!" -> ["bu", "sari", "kudus"]."""
  return re.findall(r"[a-z0-9]+", str(text).lower())


def allowed_distance(word_length):
  # Short words are never fixed: one wrong letter in a 4-letter word is a different word.
  # Spec says distance <= 2 for words of 5+ letters. We tighten it for 5-6 letters
  # to 1, because "pusing" is 2 edits away from "puyang".
  if word_length >= 7:
    return 2
  if word_length >= 5:
    return 1
  return 0


def word_cost(text_word, name_word):
  """0 if the words are equal, the edit distance if it is a safe typo, None if no match."""
  if text_word == name_word:
    return 0
  if len(text_word) < 5 or len(name_word) < 5:
    return None
  distance = Levenshtein.distance(text_word, name_word)
  return distance if distance <= allowed_distance(len(name_word)) else None


def find_candidates(words, entries):
  """Every place where an entry could match: (start, end, key, kind, cost)."""
  found = []
  for entry in entries:
    for phrase in entry["phrases"]:
      size = len(phrase)
      for start in range(len(words) - size + 1):
        costs = [word_cost(w, p) for w, p in zip(words[start:start + size], phrase)]
        if None in costs:
          continue
        total = sum(costs)
        found.append((start, start + size, entry["key"], "exact" if total == 0 else "fuzzy", total))
    for word in entry["partial"]:
      for position, text_word in enumerate(words):
        if text_word == word:
          found.append((position, position + 1, entry["key"], "partial", 0))
  return found


def find_matches(text, entries):
  """The things found in the text, in the order they appear: a list of key lists.

  One inner list with one key = a clear match. One inner list with several keys = the
  same words fit several entries equally well (e.g. "jahe" vs "jahe merah" and
  "jahe hangat"). We never guess: the caller decides what to do with those.
  """
  words = tokenize(text)
  candidates = find_candidates(words, entries)

  # Longest span first, then the best kind, then the fewest typos. A span that is
  # taken cannot be used again, so "kunyit asam" is not also read as "kunyit".
  candidates.sort(key=lambda c: (-(c[1] - c[0]), RANK[c[3]], c[4], c[0]))

  taken = set()
  groups = []
  for start, end, _, kind, cost in candidates:
    if any(position in taken for position in range(start, end)):
      continue
    keys = []
    for other in candidates:
      if other[:2] == (start, end) and other[3] == kind and other[4] == cost and other[2] not in keys:
        keys.append(other[2])
    taken.update(range(start, end))
    groups.append((start, keys))

  groups.sort(key=lambda group: group[0])
  return [keys for _, keys in groups]
