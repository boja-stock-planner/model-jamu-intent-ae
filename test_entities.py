import pytest

from entities import parse_quantity


@pytest.mark.parametrize("text, expected", [
  # Cases from the first table
  ("stok 1.500 sachet cukup?", 1500),
  ("pesan 3rb sachet", 3000),
  ("20 botol jahe", None),
  ("omzet 3 bulan lalu", None),
  ("omzet bulan ini", None),
  ("stok 1.500 saset", 1500),
  ("sisa 40 bks", 40),
  ("sisa 40 bngks", 40),
  ("kunyit 15 kilo", 15),
  ("pesan 12 pc", 12),
  ("pesan 12 pcs", 12),
  # What the preprocessor produces: "3rb" becomes "3 ribu"
  ("stok 1.500 sachet pesan 3 ribu", 1500),
  ("pesan 3 ribu", 3000),
  # Case and glued writing
  ("Stok 1500 SACHET", 1500),
  ("10kg gula", 10),
  # Must NOT match
  ("20kgx", None),
  ("harga 3rbu", None),
])
def test_parse_quantity(text, expected):
  assert parse_quantity(text) == expected

from entities import find_quantities


@pytest.mark.parametrize("text, expected", [
  ("stok 1.500 sachet cukup?", [{"nilai": 1500, "satuan": "sachet"}]),
  ("pesan 3rb sachet", [{"nilai": 3000, "satuan": "sachet"}]),
  ("pesan 3 ribu", [{"nilai": 3000, "satuan": None}]),
  ("kunyit 15 kilo dan 40 bks", [{"nilai": 15, "satuan": "kg"}, {"nilai": 40, "satuan": "bungkus"}]),
  ("pesan 2 jt pcs", [{"nilai": 2_000_000, "satuan": "pcs"}]),
  # Must NOT match
  ("20 botol jahe", []),
  ("omzet 3 bulan lalu", []),
  ("20kgx", []),
  ("", []),
  # A decimal is never cut in half: "2,5 kg" must not become 5 kg. The contract has integer
  # quantities, so a decimal is left out (nothing is guessed) instead of read as a wrong number.
  ("kopi jamu 2,5 kg", []),
  ("pesan 0.5 kg", []),
  ("pesan 12,5 kilo dan 40 bks", [{"nilai": 40, "satuan": "bungkus"}]),
  ("pesan 20, 5 kg", [{"nilai": 5, "satuan": "kg"}]),
])
def test_find_quantities(text, expected):
  assert find_quantities(text) == expected
