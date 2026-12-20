import pytest

from periods import find_periods, normalize_time_text, parse_period

TODAY = "2026-12-19"  # a Saturday


def as_pair(text):
  period = parse_period(text, TODAY)
  return None if period is None else (period["mulai"], period["selesai"])


@pytest.mark.parametrize("text, expected", [
  # Days, with typos
  ("omzet hari ini", ("2026-12-19", "2026-12-19")),
  ("omzet hri ini", ("2026-12-19", "2026-12-19")),
  ("omzet hari ni", ("2026-12-19", "2026-12-19")),
  ("omzet kemarin", ("2026-12-18", "2026-12-18")),
  ("omzet kmrn", ("2026-12-18", "2026-12-18")),
  ("omzet kmrin", ("2026-12-18", "2026-12-18")),
  ("omzet kmren", ("2026-12-18", "2026-12-18")),
  ("perkiraan besok", ("2026-12-20", "2026-12-20")),
  ("perkiraan bsok", ("2026-12-20", "2026-12-20")),
  ("perkiraan lusa", ("2026-12-21", "2026-12-21")),
  # Weeks (Monday to Sunday), including "pekan" and glued words
  ("omzet minggu ini", ("2026-12-14", "2026-12-20")),
  ("omzet pekan lalu", ("2026-12-07", "2026-12-13")),
  ("perkiraan mnggu dpan", ("2026-12-21", "2026-12-27")),
  ("perkiraan mingdep", ("2026-12-21", "2026-12-27")),
  # Months, with typos
  ("omzet bulan ini", ("2026-12-01", "2026-12-31")),
  ("omzet bulan lalu", ("2026-11-01", "2026-11-30")),
  ("omzet bln lalu", ("2026-11-01", "2026-11-30")),
  ("omzet bl lalu", ("2026-11-01", "2026-11-30")),
  ("omzet blan lalu", ("2026-11-01", "2026-11-30")),
  ("omzet bulan kemarin", ("2026-11-01", "2026-11-30")),
  ("perkiraan bulan depan", ("2027-01-01", "2027-01-31")),
  ("perkiraan buldep", ("2027-01-01", "2027-01-31")),
  # Years
  ("omzet tahun ini", ("2026-01-01", "2026-12-31")),
  ("omzet thn lalu", ("2025-01-01", "2025-12-31")),
  ("omzet tahun 2025", ("2025-01-01", "2025-12-31")),
  # N units ago / ahead (one single unit)
  ("2 bulan lalu", ("2026-10-01", "2026-10-31")),
  ("2 bulan kmren", ("2026-10-01", "2026-10-31")),
  ("1 minggu kmren", ("2026-12-07", "2026-12-13")),
  ("2 bulan lagi", ("2027-02-01", "2027-02-28")),
  ("3 hari lalu", ("2026-12-16", "2026-12-16")),
  ("dua bulan lalu", ("2026-10-01", "2026-10-31")),
  # Last N units / next N units (a range)
  ("90 hari terakhir", ("2026-09-21", "2026-12-19")),
  ("7 hari terakhir", ("2026-12-13", "2026-12-19")),
  ("3 bulan terakhir", ("2026-10-01", "2026-12-19")),
  ("3 bulan terakir", ("2026-10-01", "2026-12-19")),
  ("tiga bulan terakhir", ("2026-10-01", "2026-12-19")),
  ("7 hari kedepan", ("2026-12-20", "2026-12-26")),
  ("2 minggu ke depan", ("2026-12-21", "2027-01-03")),
  ("30 hari dpn", ("2026-12-20", "2027-01-18")),
  ("2 minggu ke dpn", ("2026-12-21", "2027-01-03")),
  ("2 bulan depan", ("2027-01-01", "2027-02-28")),
  # Quarters
  ("kuartal ini", ("2026-10-01", "2026-12-31")),
  ("kuartal lalu", ("2026-07-01", "2026-09-30")),
  ("kuartal depan", ("2027-01-01", "2027-03-31")),
  ("kuartal 2", ("2026-04-01", "2026-06-30")),
  ("q2 2025", ("2025-04-01", "2025-06-30")),
  ("triwulan 3", ("2026-07-01", "2026-09-30")),
  # Specific months
  ("omzet maret", ("2026-03-01", "2026-03-31")),
  ("omzet bulan maret", ("2026-03-01", "2026-03-31")),
  ("omzet maret 2025", ("2025-03-01", "2025-03-31")),
  ("omzet bulan des", ("2026-12-01", "2026-12-31")),
  ("omzet des 2025", ("2025-12-01", "2025-12-31")),
  ("omzet desembr", ("2026-12-01", "2026-12-31")),
  ("4 minggu ini", ("2026-11-23", "2026-12-19")),
  ("empat minggu terakhir", ("2026-11-23", "2026-12-19")),
  ("3 bulan ini", ("2026-10-01", "2026-12-19")),
  ("minggu 4", ("2026-12-22", "2026-12-28")),
  ("minggu ke 4", ("2026-12-22", "2026-12-28")),
  ("minggu ke 2 bulan lalu", ("2026-11-08", "2026-11-14")),
  ("minggu ke 5 bulan ini", ("2026-12-29", "2026-12-31")),
  ("minggu 3 maret", ("2026-03-15", "2026-03-21")),
  ("minggu 5 februari", None),
  ("satu setengah bulan terakhir", ("2026-11-05", "2026-12-19")),
  ("1 stgah bulan terakhir", ("2026-11-05", "2026-12-19")),
  ("setengah bulan terakhir", ("2026-12-05", "2026-12-19")),
  ("setengah bulan depan", ("2026-12-20", "2027-01-03")),
  # Must NOT match
  ("produk terlaris", None),
  ("butuh 3 hari", None),
  ("tahan 90 hari", None),
  ("musim kemarau", None),
  ("omzet nov", None),  # short month without "bulan" or a year is too risky
  ("harga bulat", None),
])
def test_parse_period(text, expected):
  assert as_pair(text) == expected


def test_two_periods_in_one_sentence():
  periods = find_periods("selisih minggu ini dibanding minggu lalu", TODAY)
  assert [(p["mulai"], p["selesai"]) for p in periods] == [
    ("2026-12-14", "2026-12-20"),
    ("2026-12-07", "2026-12-13"),
  ]


def test_n_ago_is_not_also_read_as_plain_last():
  # "2 bulan lalu" must give ONE period, not also "bulan lalu"
  assert len(find_periods("2 bulan lalu", TODAY)) == 1


def test_accepts_a_date_object_too():
  from datetime import date
  assert parse_period("hari ini", date(2026, 12, 19))["mulai"] == "2026-12-19"


def test_normalize_keeps_unrelated_words():
  assert normalize_time_text("stok jahe") == "stok jahe"


def test_label_is_returned():
  periods = find_periods("omzet bln lalu", TODAY)
  assert periods[0]["label"] == "bulan lalu"  # the normalized matched text