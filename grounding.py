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


def find_foreign_numbers(answer, konteks):
  """Numbers in the answer that are not in the konteks, as written, in order, no repeats.

  Added or changed numbers are foreign. A number the answer leaves out is fine.
  Known limit: rounding ("sekitar 2,3" for 2,25) and sums the model computes itself
  count as foreign. That is on purpose: the safe answer is the template.
  """
  allowed = numbers_in_konteks(konteks)
  without_markers = LIST_MARKER_PATTERN.sub("", answer or "")

  foreign = []
  for token, value in numbers_in_text(without_markers):
    if value not in allowed and token not in foreign:
      foreign.append(token)
  return foreign
