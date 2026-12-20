import re

# Which konteks fields each intent may carry (docs/rencana-teknis.md 6.2c). Express sends
# only these; anything else is dropped here so the LLM and the template never see it.
# The order below is the order a template prints them.
ALLOWED_KEYS = {
  "data_produksi": ("saran", "hitung", "pengaturan"),
  "data_perkiraan": ("perkiraan", "faktor", "polaPemesan"),
  "data_bisnis": ("ringkasan", "pesanan"),
  "cara_sop": ("potongan",),
}

# Words that mark a field as a phone number or contact (project rule: no phone numbers to the LLM)
PRIVATE_KEY_WORDS = {"hp", "wa", "telp", "telepon", "telpon", "phone", "whatsapp", "ponsel", "kontak"}
# 08xx..., 628xx..., +628xx... with at least 8 more digits
PHONE_VALUE_PATTERN = re.compile(r"(?<!\d)(?:\+?62|0)8\d{8,11}(?!\d)")
KEY_WORD_PATTERN = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+")


def filter_konteks(intent, konteks):
  """A new dict with only the fields this intent may carry, in template order."""
  allowed = ALLOWED_KEYS.get(intent)
  if allowed is None:
    return dict(konteks)
  return {key: konteks[key] for key in allowed if key in konteks}


def key_words(key):
  return {word.lower() for word in KEY_WORD_PATTERN.findall(str(key))}


def find_private_data(value):
  """Names of phone-like fields, plus "nomor di nilai" when a value looks like a phone number."""
  found = []
  if isinstance(value, dict):
    for key, item in value.items():
      if key_words(key) & PRIVATE_KEY_WORDS:
        found.append(key)
      found += find_private_data(item)
  elif isinstance(value, list):
    for item in value:
      found += find_private_data(item)
  elif isinstance(value, str) and PHONE_VALUE_PATTERN.search(value):
    found.append("nomor di nilai")
  return found
