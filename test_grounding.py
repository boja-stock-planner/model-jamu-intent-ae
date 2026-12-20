import pytest

from grounding import find_foreign_numbers

KONTEKS = {
  "saran": [{"produk": "Rempah Pagi", "buat": 2500, "stok": 800, "rasio": 2.25, "tanggal": "2026-12-15"}],
  "ringkasan": {"omzet": 18450000, "persen": 12.5},
}


@pytest.mark.parametrize("answer, expected", [
  # Same numbers, written the Indonesian way
  ("Rempah Pagi perlu dibuat 2.500 sachet", []),
  ("Rempah Pagi perlu dibuat **2.500 sachet**", []),
  ("Stok tinggal 800", []),
  ("Rasionya 2,25", []),
  ("Omzet Rp 18.450.000 bulan ini", []),
  ("Naik 12,5 persen", []),
  ("Per tanggal 15 Desember 2026", []),     # numbers inside a date string in the konteks
  # A number the answer leaves out is fine
  ("Rempah Pagi perlu dibuat", []),
  ("Tidak ada angka di sini", []),
  ("", []),
  # Added
  ("Rempah Pagi perlu dibuat 2.500 sachet dari 3 pemesan", ["3"]),
  ("Stok 800, kapasitas 1.200", ["1.200"]),
  # Changed
  ("Rempah Pagi perlu dibuat 3.000 sachet", ["3.000"]),
  ("Rasionya 2,5", ["2,5"]),
  ("Omzet Rp 18.450.001", ["18.450.001"]),
  # Rounded or summed by the model: foreign on purpose
  ("Omzet sekitar 18,5 juta", ["18,5"]),
  ("Total 3.300 sachet", ["3.300"]),
  # "3.000" is three thousand, not three: it must not match a konteks that has 3
  ("Dibuat 3.000", ["3.000"]),
  # Each foreign number once, in order of appearance
  ("Ada 7 dan 9 dan 7 lagi", ["7", "9"]),
  # List markers are not quantities
  ("Alasannya:\n1. Stok 800\n2. Dibuat 2.500", []),
  ("Alasannya:\n1) Stok 800", []),
  ("Alasannya:\n- 1. Stok 800", []),
  # But a number that starts a line is still a number
  ("2.500 sachet dibuat", []),
  ("9.999 sachet dibuat", ["9.999"]),
  # Punctuation after the number
  ("Dibuat 2.500.", []),
  ("Dibuat 7.", ["7"]),
  # Numbers separated by comma and space are separate numbers
  ("Stok 800, buat 2500", []),
  # "1,2,3" is not one number: it is read as 1, 2 and 3
  ("Nomor 1,2,3", ["1", "2", "3"]),
])
def test_find_foreign_numbers(answer, expected):
  assert find_foreign_numbers(answer, KONTEKS) == expected


def test_numbers_in_keys_and_nested_values_count_as_from_the_system():
  konteks = {"perkiraan30hari": {"bawah": 100, "atas": [150, {"mae": 7}]}}
  assert find_foreign_numbers("30 hari: 100 sampai 150, mae 7", konteks) == []


def test_json_numbers_match_any_way_of_writing_them():
  konteks = {"a": 3000, "b": 3000.0, "c": 0.5}
  assert find_foreign_numbers("3.000 dan 3000 dan 0,5 dan 0.5", konteks) == []


def test_minus_sign_is_ignored():
  assert find_foreign_numbers("Selisih 1.500", {"selisih": -1500}) == []


def test_booleans_and_none_are_not_numbers():
  assert find_foreign_numbers("Ada 1 hal", {"aktif": True, "kosong": None}) == ["1"]


def test_empty_konteks_allows_no_numbers():
  assert find_foreign_numbers("Ada 5 pesanan", {}) == ["5"]
