import re
from decimal import Decimal, InvalidOperation

# "Angka datang dari sistem": every number in an LLM answer must also be in the konteks
# that Express sent. This is plain code, not a prompt rule, so it cannot be talked out of it.

# A number as people write it: 3, 3.000, 2,5, 1.500.000, 1.500,75
NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*")

# "1. " or "2) " at the start of a line is a list marker, not a quantity
LIST_MARKER_PATTERN = re.compile(r"^[ \t]*(?:[-*•][ \t]*)?\d{1,2}[.)][ \t]", re.MULTILINE)

THOUSANDS_PATTERN = re.compile(r"\d{1,3}(?:\.\d{3})+")


def canonical(number):
  """3000, 3000.0 and "3.000" all become "3000". The sign is ignored on purpose:
  a template may write a minus as words, and "-1.500" must match -1500."""
  text = format(abs(number).normalize(), "f")
  return text


def parse_token(token):
  """One written number -> Decimal, with Indonesian rules: "." = thousands, "," = decimal."""
  if "." in token and "," in token:
    decimal_separator = "." if token.rfind(".") > token.rfind(",") else ","
    thousands_separator = "," if decimal_separator == "." else "."
    token = token.replace(thousands_separator, "").replace(decimal_separator, ".")
  elif "." in token:
    if THOUSANDS_PATTERN.fullmatch(token):
      token = token.replace(".", "")
  elif "," in token:
    token = token.replace(",", ".")
  return Decimal(token)


def numbers_in_text(text):
  """[(original token, canonical value)] for every number written in the text."""
  found = []
  for token in NUMBER_PATTERN.findall(text):
    try:
      found.append((token, canonical(parse_token(token))))
    except InvalidOperation:
      # "1,2,3" or "1.2.3": not one number, so read the parts one by one
      for part in re.split(r"[.,]", token):
        found.append((part, canonical(Decimal(part))))
  return found


def numbers_in_konteks(value):
  """Canonical values of every number in the konteks: JSON numbers, numbers written in
  strings (dates, "30 hari"), and numbers in keys. All of it comes from the system."""
  allowed = set()
  if isinstance(value, bool) or value is None:
    return allowed
  if isinstance(value, (int, float)):
    allowed.add(canonical(Decimal(str(value))))
  elif isinstance(value, str):
    allowed.update(canonical_value for _, canonical_value in numbers_in_text(value))
  elif isinstance(value, dict):
    for key, item in value.items():
      allowed.update(canonical_value for _, canonical_value in numbers_in_text(str(key)))
      allowed.update(numbers_in_konteks(item))
  elif isinstance(value, (list, tuple)):
    for item in value:
      allowed.update(numbers_in_konteks(item))
  return allowed


# Numbers written in words ("dua ribu lima ratus") are numbers too, so they are checked the same way.
UNIT_WORDS = {"nol": 0, "dua": 2, "tiga": 3, "empat": 4, "lima": 5, "enam": 6, "tujuh": 7,
              "delapan": 8, "sembilan": 9, "sepuluh": 10, "sebelas": 11}
SCALE_WORDS = {"ribu": 1000, "juta": 1000000, "miliar": 1000000000}
# "satu" is left out on its own ("salah satu", "satu per satu"). It still counts inside a
# longer number ("dua puluh satu") and as the "se-" of seratus, seribu, sejuta.
WORD_PATTERN = re.compile(r"[a-z]+")


def number_word_parts(word):
  """The number words inside one word ("seratus" -> satu, ratus), or None if it is not one."""
  if word in UNIT_WORDS or word in ("belas", "puluh", "ratus") or word in SCALE_WORDS or word == "satu":
    return [word]
  if word.startswith("se") and word[2:] in ("puluh", "ratus", "belas") + tuple(SCALE_WORDS):
    return ["satu", word[2:]]
  return None


def words_value(parts):
  """Value of a run of number words, e.g. [dua, ribu, lima, ratus] = 2500.
  `last` is the unit just read: "lima puluh" multiplies only that 5, not what came before it."""
  total = current = last = 0
  for part in parts:
    if part in UNIT_WORDS or part == "satu":
      last = UNIT_WORDS.get(part, 1)
      current += last
    elif part == "belas":
      current += 10
      last = 0
    elif part in ("puluh", "ratus"):
      factor = 10 if part == "puluh" else 100
      current = current - last + (last or 1) * factor
      last = 0
    else:
      total += (current or 1) * SCALE_WORDS[part]
      current = last = 0
  return Decimal(total + current)


def numbers_in_words(text):
  """[(position, phrase, canonical value)] for every number written in words."""
  found, run, run_start, run_end = [], [], 0, 0

  def close_run():
    parts = [part for _, _, parts_of_word in run for part in parts_of_word]
    # A run needs a unit word. A bare "juta" after digits ("18,5 juta") belongs to those digits;
    # a lone "satu" is left out because of "salah satu" and "satu per satu"
    if parts and parts != ["satu"] and any(part in UNIT_WORDS or part == "satu" for part in parts):
      found.append((run[0][0], " ".join(word for _, word, _ in run), canonical(words_value(parts))))
    run.clear()

  last_end = None
  for match in WORD_PATTERN.finditer(text.lower()):
    parts = number_word_parts(match.group())
    adjacent = last_end is not None and text[last_end:match.start()].strip() == "" and "\n" not in text[last_end:match.start()]
    if parts is None or (run and not adjacent):
      close_run()
    if parts is not None:
      run.append((match.start(), match.group(), parts))
    last_end = match.end()
  close_run()
  return found


def find_foreign_numbers(answer, konteks):
  """Numbers in the answer that are not in the konteks, as written, in order, no repeats.

  Added or changed numbers are foreign. A number the answer leaves out is fine.
  Known limit: rounding ("sekitar 2,3" for 2,25) and sums the model computes itself
  count as foreign. That is on purpose: the safe answer is the template.
  """
  allowed = numbers_in_konteks(konteks)
  without_markers = LIST_MARKER_PATTERN.sub("", answer or "")

  # Digits and words together, in the order they are written
  candidates = [(match.start(), token, value) for match in NUMBER_PATTERN.finditer(without_markers)
                for token, value in numbers_in_text(match.group())]
  candidates += numbers_in_words(without_markers)

  foreign = []
  for _, token, value in sorted(candidates, key=lambda item: item[0]):
    if value not in allowed and token not in foreign:
      foreign.append(token)
  return foreign
