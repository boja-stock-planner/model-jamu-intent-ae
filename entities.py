import re

# Words that multiply the number: "3rb" = 3000, "3 ribu" = 3000, "2 jt" = 2.000.000
MULTIPLIER_WORDS = {"rb": 1000, "ribu": 1000, "jt": 1_000_000, "juta": 1_000_000}

# Unit spellings -> official unit name. Only spellings found in the data (or the slang
# dictionary) are here. Add a new line when a new spelling shows up in real chats.
UNIT_ALIASES = {
  "sachet": "sachet", "saset": "sachet",
  "bungkus": "bungkus", "bks": "bungkus", "bngks": "bungkus", "bgks": "bungkus",
  "kg": "kg", "kilo": "kg",
  "pcs": "pcs", "pc": "pcs",
}

# Longest words first, so "pcs" is tried before "pc" and no letters are left behind
ALL_WORDS = sorted(list(MULTIPLIER_WORDS) + list(UNIT_ALIASES), key=len, reverse=True)

# A number, then an optional space, then one multiplier or unit word.
#   number: "1.500" (dot = thousands separator) or plain digits like "20" and "1500"
#   \b at the end stops "3rbu" or "20kgx" from matching
QUANTITY_PATTERN = re.compile(
  # (?<!\d[.,]) and (?<!\d): never start in the middle of a number, so "2,5 kg" is not read as "5 kg"
  r"(?<!\d[.,])(?<!\d)(?P<number>\d{1,3}(?:\.\d{3})+|\d+)\s*"
  r"(?P<word>" + "|".join(ALL_WORDS) + r")\b",
  re.IGNORECASE,
)


def parse_quantity(text):
  """Return the first quantity in the text as an int, or None if there is none."""
  match = QUANTITY_PATTERN.search(text)
  if match is None:
    return None

  # "1.500" -> "1500" -> 1500
  number = int(match.group("number").replace(".", ""))

  # Multiplier words scale the number; unit words leave it as it is
  word = match.group("word").lower()
  return number * MULTIPLIER_WORDS.get(word, 1)

# After "3 ribu" a unit word may follow: "3 ribu sachet" is 3000 sachet.
UNIT_AFTER_MULTIPLIER = re.compile(r"\s*(?P<unit>" + "|".join(sorted(UNIT_ALIASES, key=len, reverse=True)) + r")\b", re.IGNORECASE)


def find_quantities(text):
  """Every quantity in the text, in order: [{"nilai": 1500, "satuan": "sachet" or None}]."""
  found = []
  for match in QUANTITY_PATTERN.finditer(text):
    number = int(match.group("number").replace(".", ""))
    word = match.group("word").lower()

    if word in MULTIPLIER_WORDS:
      unit_match = UNIT_AFTER_MULTIPLIER.match(text, match.end())
      unit = UNIT_ALIASES[unit_match.group("unit").lower()] if unit_match else None
      found.append({"nilai": number * MULTIPLIER_WORDS[word], "satuan": unit})
    else:
      found.append({"nilai": number, "satuan": UNIT_ALIASES[word]})
  return found
