import re
from decimal import Decimal

# Fallback answers built from the konteks alone, with no LLM. Every value printed here
# comes from the konteks, so these answers always pass find_foreign_numbers().
#
# The inside of each konteks field is decided by Express (it is the JSON of the existing
# endpoints), so the templates describe it generically: "label: value, label: value".
# Tahap K can replace this with one tidy template per intent once the shapes are fixed.

SECTION_TITLES = {
  "saran": "Saran produksi",
  "hitung": "Hasil hitung",
  "pengaturan": "Pengaturan",
  "perkiraan": "Perkiraan",
  "faktor": "Faktor perkiraan",
  "polaPemesan": "Pola pemesan",
  "ringkasan": "Ringkasan",
  "pesanan": "Pesanan",
}

# Names shown in "sumber", the same style as the mockup ("saran-produksi", "pengaturan")
SOURCE_NAMES = {
  "saran": "saran-produksi",
  "hitung": "hitung-produksi",
  "pengaturan": "pengaturan",
  "perkiraan": "perkiraan",
  "faktor": "perkiraan",
  "polaPemesan": "pola-pemesan",
  "ringkasan": "laporan",
  "pesanan": "pesanan",
}

HEADERS = {
  "data_produksi": "Ini data produksi yang tercatat di aplikasi:",
  "data_perkiraan": "Ini perkiraan yang tercatat di aplikasi:",
  "data_bisnis": "Ini rekap yang tercatat di aplikasi:",
  "cara_sop": "Ini panduan yang paling dekat dengan pertanyaanmu:",
}
FOOTER = "Catatan: ini rangkuman otomatis dari data aplikasi, karena Tanya AI belum bisa merangkai jawaban."
EMPTY_ANSWER = "Maaf, data untuk pertanyaan ini belum tersedia di aplikasi."

MAX_LINES = 12   # a long list is cut here, the full data stays in the app
MAX_ITEMS = 5    # per list
MAX_TEXT = 200   # per text value


def has_data(value):
  """True if there is at least one real value somewhere inside. 0 and False count as data."""
  if value is None or value == "" or value == [] or value == {}:
    return False
  if isinstance(value, dict):
    return any(has_data(item) for item in value.values())
  if isinstance(value, (list, tuple)):
    return any(has_data(item) for item in value)
  return True


def is_scalar(value):
  return not isinstance(value, (dict, list, tuple))


def humanize(key):
  """"polaPemesan" / "total_bahan" -> "pola pemesan" / "total bahan"."""
  words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(key)).replace("_", " ").replace("-", " ")
  return words.strip().lower()


def format_value(value):
  """Numbers the Indonesian way: 2500 -> "2.500", 2.25 -> "2,25". Text is cut when long."""
  if isinstance(value, bool):
    return "ya" if value else "tidak"
  if isinstance(value, int):
    return f"{value:,}".replace(",", ".")
  if isinstance(value, float):
    whole, _, fraction = format(Decimal(str(value)), "f").partition(".")
    fraction = fraction.rstrip("0")
    return f"{int(whole):,}".replace(",", ".") + ("," + fraction if fraction else "")
  text = str(value)
  return text if len(text) <= MAX_TEXT else text[:MAX_TEXT].rstrip() + "..."


PASSAGE_LIMIT = 300


def tidy_passage(text, limit=PASSAGE_LIMIT):
  """A guide passage as plain sentences: no markdown marks, cut at a sentence end when too long."""
  pieces = []
  for line in str(text).replace("**", "").splitlines():
    line = line.strip()
    if not line:
      continue
    is_heading = line.startswith("#")
    line = re.sub(r"^(#+|[-*•])\s*", "", line)
    if is_heading and line and line[-1] not in ".!?:":
      line += "."
    pieces.append(line)
  clean = " ".join(" ".join(pieces).split())
  if len(clean) <= limit:
    return clean
  cut = max(clean.rfind(". ", 0, limit), clean.rfind("! ", 0, limit), clean.rfind("? ", 0, limit))
  if cut > 0:
    return clean[:cut + 1]
  return clean[:limit].rsplit(" ", 1)[0].rstrip() + "..."


def collect_lines(label, value, lines):
  if len(lines) >= MAX_LINES or not has_data(value):
    return

  if isinstance(value, dict):
    scalars = [f"{humanize(key)} {format_value(item)}" for key, item in value.items()
               if is_scalar(item) and has_data(item)]
    if scalars:
      lines.append(f"{label}: " + ", ".join(scalars))
    for key, item in value.items():
      if not is_scalar(item):
        collect_lines(f"{label}, {humanize(key)}", item, lines)
  elif isinstance(value, (list, tuple)):
    for item in value[:MAX_ITEMS]:
      collect_lines(label, item, lines)
    if len(value) > MAX_ITEMS:
      lines.append(f"{label}: masih ada yang lain, lihat di aplikasi")  # no count: it would be a new number
  else:
    lines.append(f"{label}: {format_value(value)}")


def sources_from_konteks(konteks):
  """Which data the answer is based on: derived from the konteks, never written by the LLM."""
  sources = []
  for key, value in (konteks or {}).items():
    if not has_data(value):
      continue
    if key == "potongan":
      names = [item.get("judul") for item in value if isinstance(item, dict) and item.get("judul")]
    else:
      names = [SOURCE_NAMES.get(key, key)]
    for name in names:
      if name not in sources:
        sources.append(name)
  return sources


def build_template_answer(intent, konteks):
  """(jawaban, sumber) built only from the konteks."""
  konteks = konteks or {}
  if not has_data(konteks):
    return EMPTY_ANSWER, []

  lines = []
  for key, value in konteks.items():
    if key == "potongan":
      for item in value[:MAX_ITEMS]:
        if isinstance(item, dict) and has_data(item.get("isi")):
          lines.append(f"{item.get('judul') or 'Panduan'}: {tidy_passage(item['isi'])}")
    else:
      collect_lines(SECTION_TITLES.get(key, humanize(key).capitalize()), value, lines)

  body = "\n".join(f"• {line}" for line in lines[:MAX_LINES])
  header = HEADERS.get(intent, "Ini data yang tercatat di aplikasi:")
  return f"{header}\n{body}\n\n{FOOTER}", sources_from_konteks(konteks)
