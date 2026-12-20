import calendar
import re
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# PART 1. Spelling: turn messy words into standard words
# ---------------------------------------------------------------------------

# Short or very common misspellings. Each one comes from the slang dictionary,
# the dataset, or the examples we discussed. A value can be several words.
TIME_ALIASES = {
  # hari / ini
  "hri": "hari", "ni": "ini",
  # kemarin, besok, lusa
  "kmrn": "kemarin", "kmrin": "kemarin", "kmren": "kemarin", "kmaren": "kemarin",
  "kemaren": "kemarin", "kemarwn": "kemarin",
  "bsok": "besok", "bsk": "besok", "besoq": "besok", "esok": "besok",
  # minggu / pekan
  "mgg": "minggu", "mnggu": "minggu", "mingu": "minggu", "pekan": "minggu",
  # bulan
  "bln": "bulan", "bl": "bulan", "blan": "bulan", "blln": "bulan", "buln": "bulan",
  # tahun
  "thn": "tahun", "taon": "tahun", "taun": "tahun", "thun": "tahun",
  # kuartal
  "kwartal": "kuartal", "kuarter": "kuartal", "triwulan": "kuartal", "quarter": "kuartal",
  # depan / lalu / lagi / terakhir / mendatang
  "dpn": "depan", "dpan": "depan", "lg": "lagi", "lgi": "lagi",
  "trakhir": "terakhir", "terakir": "terakhir", "terkhir": "terakhir", "trkhr": "terakhir",
  "kedepan": "mendatang",
  "stgah": "setengah", "stengah": "setengah", "setgh": "setengah", "stngah": "setengah",
  "setngah": "setengah",
  # glued together
  "mingdep": "minggu depan", "buldep": "bulan depan",
  # number words
  "satu": "1", "dua": "2", "tiga": "3", "empat": "4", "lima": "5",
  "enam": "6", "tujuh": "7", "delapan": "8", "sembilan": "9", "sepuluh": "10",
}

# Long words: here a small edit distance is safe, so we fix them automatically.
# Short words (bulan, tahun, depan...) are NOT fixed this way, because a near word
# like "bulat" or "tahan" would be changed by mistake.
FUZZY_WORDS = ["kemarin", "terakhir", "mendatang", "kuartal", "setengah",
               "januari", "februari", "agustus", "september", "oktober", "november", "desember"]


def edit_distance(first, second):
  """How many single-letter changes turn one word into the other."""
  previous_row = list(range(len(second) + 1))
  for i, letter_a in enumerate(first, start=1):
    current_row = [i]
    for j, letter_b in enumerate(second, start=1):
      cost = 0 if letter_a == letter_b else 1
      current_row.append(min(
        previous_row[j] + 1,         # delete a letter
        current_row[j - 1] + 1,      # insert a letter
        previous_row[j - 1] + cost,  # change a letter
      ))
    previous_row = current_row
  return previous_row[-1]


def fix_word(word):
  """Return the standard form of one word."""
  if word in TIME_ALIASES:
    return TIME_ALIASES[word]
  if word in FUZZY_WORDS or len(word) < 6:
    return word

  # Words of 6-7 letters may differ by 1 letter, words of 8+ letters by 2.
  # "kemarau" (dry season) is 2 away from "kemarin", so it is left alone.
  allowed = 1 if len(word) <= 7 else 2
  scored = sorted((edit_distance(word, known), known) for known in FUZZY_WORDS)
  best_distance, best_word = scored[0]
  second_best_distance = scored[1][0]
  if best_distance <= allowed and best_distance < second_best_distance:
    return best_word
  return word


def normalize_time_text(text):
  """Lowercase, split into words and digits, fix spelling, then tidy common patterns."""
  pieces = re.findall(r"[a-z]+|\d+", text.lower())
  words = " ".join(fix_word(piece) for piece in pieces)

  words = re.sub(r"\bq (\d)\b", r"kuartal \1", words)        # "q2" -> "kuartal 2"
  words = re.sub(r"\bke depan\b", "mendatang", words)        # "ke depan" -> "mendatang"
  # "bulan kemarin" and "2 bulan kemarin" mean "lalu"
  words = re.sub(r"\b(minggu|bulan|tahun|kuartal) kemarin\b", r"\1 lalu", words)
  return words


# ---------------------------------------------------------------------------
# PART 2. Dates: work out the range for one unit (day, week, month, quarter, year)
# ---------------------------------------------------------------------------

def unit_range(unit, today, offset):
  """Range of the unit that contains today, moved by offset (-1 = previous, +1 = next)."""
  if unit == "hari":
    day = today + timedelta(days=offset)
    return day, day

  if unit == "minggu":  # weeks run Monday to Sunday
    monday = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
    return monday, monday + timedelta(days=6)

  if unit == "bulan":
    year, month_index = divmod(today.year * 12 + today.month - 1 + offset, 12)
    return month_range(year, month_index + 1)

  if unit == "kuartal":
    year, quarter_index = divmod(today.year * 4 + (today.month - 1) // 3 + offset, 4)
    return quarter_range(year, quarter_index + 1)

  if unit == "tahun":
    year = today.year + offset
    return date(year, 1, 1), date(year, 12, 31)

  raise ValueError(f"unknown unit: {unit}")


def month_range(year, month):
  return date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])


def quarter_range(year, quarter):
  first_month = (quarter - 1) * 3 + 1
  return date(year, first_month, 1), month_range(year, first_month + 2)[1]


# ---------------------------------------------------------------------------
# PART 3. Rules: each rule is a pattern plus a small function that gives the range
# ---------------------------------------------------------------------------

MONTH_NUMBERS = {
  "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7,
  "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12,
}
# Short month names are risky ("mar", "jan"), so they only count after "bulan" or before a year
SHORT_MONTH_NUMBERS = {
  "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "agu": 8, "agt": 8,
  "sep": 9, "sept": 9, "okt": 10, "nov": 11, "des": 12,
}
UNITS = "hari|minggu|bulan|tahun|kuartal"
SHORT_MONTHS = "|".join(sorted(SHORT_MONTH_NUMBERS, key=len, reverse=True))
FULL_MONTHS = "|".join(MONTH_NUMBERS)


def rule_last_n(match, today):  # "3 bulan terakhir": the last N units, up to today
  count, unit = int(match.group(1)), match.group(2)
  return unit_range(unit, today, -(count - 1))[0], today


def rule_next_n(match, today):  # "2 minggu ke depan" / "30 hari dpn": from the next unit to the Nth unit
  count, unit = int(match.group(1)), match.group(2)
  return unit_range(unit, today, 1)[0], unit_range(unit, today, count)[1]


def rule_n_ago(match, today):  # "2 bulan lalu": the single unit N units back
  return unit_range(match.group(2), today, -int(match.group(1)))


def rule_n_ahead(match, today):  # "2 bulan lagi": the single unit N ahead
  return unit_range(match.group(2), today, int(match.group(1)))


def rule_this_last_next(match, today):  # "bulan ini", "minggu lalu", "kuartal depan"
  offset = {"ini": 0, "lalu": -1, "depan": 1}[match.group(2)]
  return unit_range(match.group(1), today, offset)


def rule_single_day_word(match, today):  # "hari ini", "kemarin", "besok", "lusa"
  offset = {"hari ini": 0, "kemarin": -1, "besok": 1, "lusa": 2}[match.group(1)]
  return unit_range("hari", today, offset)


def rule_quarter_number(match, today):  # "kuartal 2", "kuartal 3 2025"
  year = int(match.group(2)) if match.group(2) else today.year
  return quarter_range(year, int(match.group(1)))


def rule_full_month(match, today):  # "maret", "bulan maret", "maret 2025"
  year = int(match.group(2)) if match.group(2) else today.year
  return month_range(year, MONTH_NUMBERS[match.group(1)])


def rule_short_month_after_bulan(match, today):  # "bulan des"
  return month_range(today.year, SHORT_MONTH_NUMBERS[match.group(1)])


def rule_short_month_with_year(match, today):  # "des 2025"
  return month_range(int(match.group(2)), SHORT_MONTH_NUMBERS[match.group(1)])


def rule_year(match, today):  # "tahun 2025"
  year = int(match.group(1))
  return date(year, 1, 1), date(year, 12, 31)


DAYS_PER_UNIT = {"hari": 1, "minggu": 7, "bulan": 30, "tahun": 365}


def rule_half_last(match, today):  # "satu setengah bulan terakhir", "setengah bulan terakhir"
  # A half unit cannot align with the calendar, so this is a rolling window of days
  whole = int(match.group(1)) if match.group(1) else 0
  days = round((whole + 0.5) * DAYS_PER_UNIT[match.group(2)])
  return today - timedelta(days=days - 1), today


def rule_half_next(match, today):  # "setengah bulan depan": rolling window starting tomorrow
  whole = int(match.group(1)) if match.group(1) else 0
  days = round((whole + 0.5) * DAYS_PER_UNIT[match.group(2)])
  return today + timedelta(days=1), today + timedelta(days=days)


def rule_week_of_month(match, today):  # "minggu 4", "minggu ke 4 bulan lalu", "minggu 2 maret"
  week = int(match.group(1))
  target = match.group(2)
  if target in MONTH_NUMBERS:
    year, month = today.year, MONTH_NUMBERS[target]
  else:
    offset = {"ini": 0, "lalu": -1, "depan": 1}.get(target, 0)
    year, month = divmod(today.year * 12 + today.month - 1 + offset, 12)
    month += 1
  last_day = calendar.monthrange(year, month)[1]
  first = 7 * (week - 1) + 1
  if first > last_day:
    return None  # this month has no such week
  return date(year, month, first), date(year, month, min(7 * week, last_day))


# Order matters: more specific rules first. A later rule cannot reuse words
# that an earlier rule already used.
RULES = [
  (re.compile(r"\b(?:(\d+) )?setengah (hari|minggu|bulan|tahun) terakhir\b"), rule_half_last),
  (re.compile(r"\b(?:(\d+) )?setengah (hari|minggu|bulan|tahun) (?:mendatang|depan)\b"), rule_half_next),
  (re.compile(r"\bminggu (?:ke )?([1-5])(?: (?:bulan )?(ini|lalu|depan|%s))?\b" % FULL_MONTHS), rule_week_of_month),
  (re.compile(rf"\b([2-9]|\d\d+) ({UNITS}) ini\b"), rule_last_n),
  (re.compile(rf"\b(\d+) ({UNITS}) terakhir\b"), rule_last_n),
  (re.compile(rf"\b(\d+) ({UNITS}) (?:mendatang|depan)\b"), rule_next_n),
  (re.compile(rf"\b(\d+) ({UNITS}) lalu\b"), rule_n_ago),
  (re.compile(rf"\b(\d+) ({UNITS}) lagi\b"), rule_n_ahead),
  (re.compile(r"\b(hari ini|kemarin|besok|lusa)\b"), rule_single_day_word),
  (re.compile(r"\b(minggu|bulan|tahun|kuartal) (ini|lalu|depan)\b"), rule_this_last_next),
  (re.compile(r"\bkuartal ([1-4])(?: (20\d\d))?\b"), rule_quarter_number),
  (re.compile(rf"\bbulan ({SHORT_MONTHS})\b"), rule_short_month_after_bulan),
  (re.compile(rf"\b({SHORT_MONTHS}) (20\d\d)\b"), rule_short_month_with_year),
  (re.compile(rf"\b({FULL_MONTHS})(?: (20\d\d))?\b"), rule_full_month),
  (re.compile(r"\btahun (20\d\d)\b"), rule_year),
]


# ---------------------------------------------------------------------------
# PART 4. The public functions
# ---------------------------------------------------------------------------

def find_periods(text, today):
  """Every period in the text, in the order they appear. today: a date or 'YYYY-MM-DD'."""
  if isinstance(today, str):
    today = date.fromisoformat(today)

  words = normalize_time_text(text)
  found = []        # (position, start, end, label)
  used_spans = []   # parts of the text already taken by an earlier rule

  for pattern, rule in RULES:
    for match in pattern.finditer(words):
      span = match.span()
      if any(span[0] < used_end and used_start < span[1] for used_start, used_end in used_spans):
        continue
      used_spans.append(span)  # taken even if the rule gives nothing, so its words are not reused
      result = rule(match, today)
      if result is None:
        continue
      start, end = result
      found.append((span[0], start, end, match.group(0)))

  found.sort()
  return [
    {"mulai": start.isoformat(), "selesai": end.isoformat(), "label": label}
    for _, start, end, label in found
  ]


def parse_period(text, today):
  """The first period in the text, or None."""
  periods = find_periods(text, today)
  return periods[0] if periods else None