from datetime import timedelta

# Pattern finding for /insight. Plain code, no LLM: the code decides WHICH pattern is
# worth saying, the LLM may only word it. Every threshold below is an AE decision
# (docs/spec-ae.md, Keputusan) because the spec only fixes "fewer than 4 points: say nothing".

MIN_RISES = 3            # 3 rises in a row = 4 weekly points
MIN_STREAK_CHANGE = 20   # percent, first to last week of the streak
MIN_ABS_CHANGE = 10      # sachet: below this a big percent is noise on small numbers
BASELINE_WEEKS = 4       # a spike is judged against the 4 weeks right before it
SPIKE_CHANGE = 50        # percent over (lonjakan) or under (anjlok) the baseline average
MAX_AGE_DAYS = 7         # the last finished week must end at most this many days ago
MAX_PATTERNS = 3

WEEK = timedelta(days=7)


def percent_change(start, end):
  return round((end / start - 1) * 100)


def finished_weeks(rows, today):
  """{produkId: {week start: qty}} with only weeks that ended before today.
  The week that holds today is unfinished: its low number would read as a drop."""
  seen = set()
  by_product = {}
  for row in rows:
    key = (row["produkId"], row["minggu"])
    if key in seen:
      raise ValueError(f"two rows for {row['produkId']} in the week of {row['minggu']}")
    seen.add(key)
    if row["minggu"] + timedelta(days=6) >= today:
      continue
    by_product.setdefault(row["produkId"], {})[row["minggu"]] = row["qty"]
  return by_product


def trailing_run(weeks):
  """Quantities of the unbroken run of weekly points that ends at the latest week.
  A week with no row breaks the run: a missing week is never guessed as zero."""
  ordered = sorted(weeks)
  run = [ordered[-1]]
  for week in reversed(ordered[:-1]):
    if run[0] - week != WEEK:
      break
    run.insert(0, week)
  return run


def streak_pattern(run, weeks):
  quantities = [weeks[week] for week in run]
  rises = 0
  while rises < len(quantities) - 1 and quantities[-1 - rises] > quantities[-2 - rises]:
    rises += 1
  falls = 0
  while falls < len(quantities) - 1 and quantities[-1 - falls] < quantities[-2 - falls]:
    falls += 1

  count, kind = (rises, "naik_beruntun") if rises >= falls else (falls, "turun_beruntun")
  if count < MIN_RISES:
    return None
  start, end = quantities[-1 - count], quantities[-1]
  if start == 0 or abs(end - start) < MIN_ABS_CHANGE:
    return None
  percent = percent_change(start, end)
  if abs(percent) < MIN_STREAK_CHANGE:
    return None
  return {"pola": kind, "angka": {"minggu": count, "dari": start, "ke": end, "persen": percent}}


def spike_pattern(run, weeks):
  if len(run) < BASELINE_WEEKS + 1:
    return None
  latest = weeks[run[-1]]
  baseline_values = [weeks[week] for week in run[-1 - BASELINE_WEEKS:-1]]
  average = round(sum(baseline_values) / BASELINE_WEEKS)
  if average == 0 or abs(latest - average) < MIN_ABS_CHANGE:
    return None
  percent = percent_change(average, latest)
  if percent >= SPIKE_CHANGE:
    kind = "lonjakan"
  elif percent <= -SPIKE_CHANGE:
    kind = "anjlok"
  else:
    return None
  return {"pola": kind, "angka": {"qty": latest, "rataRata": average, "persen": percent}}


def find_patterns(rows, today):
  """The patterns worth mentioning, strongest first, at most MAX_PATTERNS, one per product.

  rows: [{"minggu": date, "produkId": str, "qty": int, "nama": str (optional)}]
  Fewer than 4 weekly points in a row for a product: nothing is reported for it.
  """
  names = {}
  for row in rows:
    if row.get("nama") and row["produkId"] not in names:
      names[row["produkId"]] = row["nama"]

  found = []
  for produk_id, weeks in finished_weeks(rows, today).items():
    if not weeks:
      continue
    run = trailing_run(weeks)
    if (today - (run[-1] + timedelta(days=6))).days > MAX_AGE_DAYS:
      continue   # old news
    candidates = [p for p in (streak_pattern(run, weeks), spike_pattern(run, weeks)) if p]
    if not candidates:
      continue
    best = max(candidates, key=lambda p: abs(p["angka"]["persen"]))
    best["angka"]["mingguTerakhir"] = run[-1].isoformat()
    best["produkId"] = produk_id
    best["nama"] = names.get(produk_id, produk_id)
    found.append(best)

  found.sort(key=lambda p: (-abs(p["angka"]["persen"]), p["produkId"]))
  return found[:MAX_PATTERNS]
