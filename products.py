from matching import find_matches, tokenize

# Spellings seen in the dataset that the master list may not have as aliases.
# Key = the product name as the master writes it (lowercase). The master list comes from
# the caller, so a product added by the admin works without redeploying AE.
DEFAULT_ALIASES = {
  "kunyit asam": ["kunyit asem", "kunir asem"],
  "temulawak": ["temu lawak"],
}

# Words that appear inside several product names or in everyday sentences ("asam urat",
# "jamu merah"). Alone they say nothing about which product is meant.
GENERIC_WORDS = {"asam", "merah", "hangat", "jamu", "botol", "sachet", "bungkus"}

MIN_PARTIAL_LENGTH = 4


def build_entries(master):
  entries = []
  for item in master:
    name_words = tokenize(item["nama"])
    if not name_words:
      continue

    aliases = DEFAULT_ALIASES.get(" ".join(name_words), []) + list(item.get("alias") or [])
    phrases = [name_words] + [words for words in (tokenize(alias) for alias in aliases) if words]

    # One word of a multi-word name may stand alone ("kencur" for "beras kencur").
    # A one-word name already matches as itself.
    partial = set()
    if len(name_words) > 1:
      partial = {w for w in name_words if len(w) >= MIN_PARTIAL_LENGTH and w not in GENERIC_WORDS}

    entries.append({"key": item["id"], "phrases": phrases, "partial": partial})
  return entries


def find_products(text, master):
  """Products named in the text.

  master: [{"id", "nama", "alias": [...]}]
  Returns {"produk": [{"id", "nama"}], "ambigu": [{"jenis": "produk", "kandidat": [id, ...]}]}.
  If the words fit more than one product equally well, nothing is picked: the ids go to ambigu.
  """
  names = {item["id"]: item["nama"] for item in master}
  found = []
  unclear = []

  for keys in find_matches(text, build_entries(master)):
    if len(keys) == 1:
      if keys[0] not in [product["id"] for product in found]:
        found.append({"id": keys[0], "nama": names[keys[0]]})
    else:
      unclear.append({"jenis": "produk", "kandidat": keys})

  return {"produk": found, "ambigu": unclear}
