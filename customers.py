from matching import find_matches, tokenize

# Titles and shop words are not names: "bu" or "toko" alone must never pick a customer.
GENERIC_WORDS = {"bu", "ibu", "pak", "bapak", "mas", "mbak", "kak", "kakak", "toko", "warung",
                 "kios", "cv", "pt", "ud", "agen", "reseller"}

MIN_PARTIAL_LENGTH = 4


def build_entries(master):
  entries = []
  for item in master:
    name_words = tokenize(item["nama"])
    if not name_words:
      continue
    partial = set()
    if len(name_words) > 1:
      partial = {w for w in name_words if len(w) >= MIN_PARTIAL_LENGTH and w not in GENERIC_WORDS}
    entries.append({"key": item["id"], "phrases": [name_words], "partial": partial})
  return entries


def pick_by_area(keys, text_words, areas):
  """Two customers share a name: keep the one whose area is also in the text, if only one is."""
  in_text = []
  for key in keys:
    area_words = tokenize(areas.get(key, ""))
    if area_words and all(word in text_words for word in area_words):
      in_text.append(key)
  return in_text[0] if len(in_text) == 1 else None


def find_customers(text, master):
  """Customers named in the text.

  master: [{"id", "nama", "area"}]
  Returns {"pemesan": [{"id", "nama"}], "ambigu": [{"jenis": "pemesan", "kandidat": [id, ...]}]}.
  Names are never logged or printed here: they are customer data.
  """
  names = {item["id"]: item["nama"] for item in master}
  areas = {item["id"]: item.get("area") or "" for item in master}
  text_words = set(tokenize(text))
  found = []
  unclear = []

  for keys in find_matches(text, build_entries(master)):
    if len(keys) > 1:
      chosen = pick_by_area(keys, text_words, areas)
      if chosen is None:
        unclear.append({"jenis": "pemesan", "kandidat": keys})
        continue
      keys = [chosen]
    if keys[0] not in [customer["id"] for customer in found]:
      found.append({"id": keys[0], "nama": names[keys[0]]})

  return {"pemesan": found, "ambigu": unclear}
