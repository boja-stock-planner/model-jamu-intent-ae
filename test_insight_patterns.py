from datetime import date, timedelta

import pytest

from insight_patterns import find_patterns

TODAY = date(2026, 12, 20)           # a Sunday: the week of 2026-12-14 is not finished yet
LAST_WEEK = date(2026, 12, 7)        # latest finished week (Monday), ends 2026-12-13


def series(produk_id, quantities, last_week=LAST_WEEK, nama=None):
  """Rows for one product, oldest first, one per week, the last one on last_week."""
  rows = []
  for position, qty in enumerate(quantities):
    week = last_week - timedelta(weeks=len(quantities) - 1 - position)
    row = {"minggu": week, "produkId": produk_id, "qty": qty}
    if nama:
      row["nama"] = nama
    rows.append(row)
  return rows


def kinds(rows):
  return [(p["produkId"], p["pola"]) for p in find_patterns(rows, TODAY)]


@pytest.mark.parametrize("quantities, expected", [
  ([100, 150, 220, 300], ["naik_beruntun"]),              # 3 rises in a row, +200%
  ([300, 220, 150, 100], ["turun_beruntun"]),
  ([100, 150, 220], []),                                   # only 3 points: not reported
  ([100, 150, 140, 300], []),                              # the rise is broken in the middle
  ([100, 100, 150, 220], []),                              # a flat week is not a rise
  ([100, 101, 102, 103], []),                              # rising, but too small to mention
  ([4, 6, 8, 10], []),                                     # +150% but only 6 sachet: noise
  ([50, 60, 100, 150, 220, 300], ["naik_beruntun"]),       # a longer streak is one pattern
  ([100, 100, 100, 100, 400], ["lonjakan"]),               # 4x the average of the 4 weeks before
  ([100, 100, 100, 100, 140], []),                         # +40%: below the 50% line
  ([100, 100, 100, 100, 150], ["lonjakan"]),               # exactly +50% counts
  ([400, 400, 400, 400, 100], ["anjlok"]),                 # 75% under the average
  ([400, 400, 400, 400, 200], ["anjlok"]),                 # exactly -50% counts
  ([400, 400, 400, 400, 250], []),
  ([100, 100, 100, 400], []),                              # a spike needs 4 weeks before it
  ([0, 0, 0, 0, 40], []),                                  # baseline 0: no percent to speak of
  ([100, 100, 100, 100, 105], []),                         # flat
], ids=["rise", "fall", "three_points", "broken_rise", "flat_week", "tiny_rise", "tiny_numbers",
        "long_streak", "spike", "small_bump", "spike_boundary", "drop", "drop_boundary", "small_drop",
        "short_baseline", "zero_baseline", "flat"])
def test_pattern_table(quantities, expected):
  assert [pola for _, pola in kinds(series("AL", quantities))] == expected


def test_streak_numbers_come_from_the_series():
  (pattern,) = find_patterns(series("AL", [100, 150, 220, 300], nama="Rempah Pagi"), TODAY)
  assert pattern["nama"] == "Rempah Pagi"
  assert pattern["angka"] == {"minggu": 3, "dari": 100, "ke": 300, "persen": 200, "mingguTerakhir": "2026-12-07"}


def test_spike_numbers():
  (pattern,) = find_patterns(series("AL", [100, 120, 80, 100, 300]), TODAY)
  # baseline = mean of the 4 weeks before = 100
  assert pattern["pola"] == "lonjakan"
  assert pattern["angka"] == {"qty": 300, "rataRata": 100, "persen": 200, "mingguTerakhir": "2026-12-07"}


def test_name_falls_back_to_the_id():
  (pattern,) = find_patterns(series("AL", [100, 150, 220, 300]), TODAY)
  assert pattern["nama"] == "AL"


def test_unfinished_week_is_ignored():
  # The week of 2026-12-14 holds today. Its small number must not read as a drop.
  rows = series("AL", [400, 400, 400, 400, 400]) + [{"minggu": date(2026, 12, 14), "produkId": "AL", "qty": 20}]
  assert kinds(rows) == []


def test_future_weeks_are_ignored():
  rows = series("AL", [100, 150, 220, 300]) + [{"minggu": date(2027, 1, 4), "produkId": "AL", "qty": 1}]
  assert kinds(rows) == [("AL", "naik_beruntun")]


def test_old_series_is_not_news():
  # Last data is 5 weeks old: not reported as a current pattern
  rows = series("AL", [100, 150, 220, 300], last_week=LAST_WEEK - timedelta(weeks=5))
  assert kinds(rows) == []


def test_missing_week_breaks_the_streak():
  rows = series("AL", [100, 150, 220, 300])
  del rows[1]   # one week has no row: do not guess it
  assert kinds(rows) == []


def test_pattern_after_a_gap_still_counts_when_long_enough():
  rows = series("AL", [10, 20, 30, 40, 100, 150, 220, 300])
  del rows[3]
  # after the gap there are 4 consecutive weeks: 100, 150, 220, 300
  assert kinds(rows) == [("AL", "naik_beruntun")]


def test_one_pattern_per_product_strongest_wins():
  # rises 3 weeks in a row AND the last week is a spike over the 4 weeks before it
  rows = series("AL", [100, 100, 100, 150, 220, 600])
  patterns = find_patterns(rows, TODAY)
  assert len(patterns) == 1


def test_ranked_by_strength_and_cut_to_three():
  rows = (series("A", [100, 150, 220, 300])          # +200%
          + series("B", [100, 100, 100, 100, 400])   # +300%
          + series("C", [100, 130, 160, 200])        # +100%
          + series("D", [100, 140, 200, 300]))       # +200%, ties with A: id order
  assert kinds(rows) == [("B", "lonjakan"), ("A", "naik_beruntun"), ("D", "naik_beruntun")]


def test_empty_input():
  assert find_patterns([], TODAY) == []


def test_duplicate_week_for_one_product_is_an_error():
  rows = series("AL", [100, 150, 220, 300]) + [{"minggu": LAST_WEEK, "produkId": "AL", "qty": 5}]
  with pytest.raises(ValueError):
    find_patterns(rows, TODAY)


def test_same_week_for_two_products_is_fine():
  rows = series("A", [100, 150, 220, 300]) + series("B", [300, 220, 150, 100])
  # A: +200%, B: -67%, so A comes first
  assert kinds(rows) == [("A", "naik_beruntun"), ("B", "turun_beruntun")]
