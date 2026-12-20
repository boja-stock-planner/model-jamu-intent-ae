import pytest

from customers import find_customers

MASTER = [
  {"id": "P1", "nama": "Bu Sari", "area": "Semarang"},
  {"id": "P2", "nama": "Bu Sari", "area": "Kudus"},
  {"id": "P3", "nama": "Pak Joko", "area": "Solo"},
  {"id": "P4", "nama": "Toko Makmur", "area": "Demak"},
]


def ids(result):
  return [customer["id"] for customer in result["pemesan"]]


@pytest.mark.parametrize("text, expected", [
  ("pesanan pak joko minggu ini", ["P3"]),
  ("PESANAN PAK JOKO", ["P3"]),
  ("pesanan joko", ["P3"]),
  ("toko makmur pesan berapa", ["P4"]),
  ("makmur pesan berapa", ["P4"]),
  # Same name, the area in the text decides
  ("pesanan bu sari kudus", ["P2"]),
  ("pesanan bu sari dari semarang", ["P1"]),
  # Two customers in one sentence
  ("pak joko dan toko makmur pesan apa", ["P3", "P4"]),
  # Must NOT match
  ("bu guru pesan jamu", []),          # a title alone is not a name
  ("toko sebelah tutup", []),
  ("pesanan minggu ini", []),
  ("jokowi datang", []),                # looks like "joko", but is another word
  ("", []),
])
def test_find_customers(text, expected):
  assert ids(find_customers(text, MASTER)) == expected


def test_same_name_without_area_is_ambiguous():
  result = find_customers("pesanan bu sari", MASTER)
  assert result["pemesan"] == []
  assert result["ambigu"] == [{"jenis": "pemesan", "kandidat": ["P1", "P2"]}]


def test_same_name_with_an_area_that_is_not_theirs_is_ambiguous():
  # "solo" is Pak Joko's area, not either Sari's, so it must not settle the choice
  result = find_customers("pesanan bu sari dari solo", MASTER)
  assert result["pemesan"] == []
  assert result["ambigu"] == [{"jenis": "pemesan", "kandidat": ["P1", "P2"]}]


def test_empty_master_does_not_crash():
  assert find_customers("pak joko", []) == {"pemesan": [], "ambigu": []}
