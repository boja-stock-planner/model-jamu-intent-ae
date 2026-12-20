import pytest

from products import find_products

# Synthetic master list: the real one comes from Express in every request.
MASTER = [
  {"id": "KA", "nama": "Kunyit Asam", "alias": ["ka"]},
  {"id": "BK", "nama": "Beras Kencur", "alias": ["bk"]},
  {"id": "JM", "nama": "Jahe Merah", "alias": []},
  {"id": "JH", "nama": "Jahe Hangat", "alias": []},
  {"id": "TL", "nama": "Temulawak", "alias": []},
  {"id": "SM", "nama": "Secang Merah", "alias": []},
  {"id": "CP", "nama": "Cabe Puyang", "alias": []},
]


def ids(result):
  return [product["id"] for product in result["produk"]]


@pytest.mark.parametrize("text, expected", [
  # Full names and master aliases
  ("stok kunyit asam sisa berapa", ["KA"]),
  ("Stok KUNYIT ASAM sisa berapa", ["KA"]),
  ("stok ka tinggal berapa", ["KA"]),
  ("omzet beras kencur bulan ini", ["BK"]),
  ("stok temulawak", ["TL"]),
  # Spellings found in the dataset
  ("kunyit asem habis", ["KA"]),
  ("pesan temu lawak 20 bks", ["TL"]),
  # One word of a longer name, when only one product has it
  ("stok kencur tinggal berapa", ["BK"]),
  ("secang laku nggak pas ramadan", ["SM"]),
  ("puyang masih ada", ["CP"]),
  ("kunyit sisa berapa", ["KA"]),
  # Typos in long words only
  ("stok temulwak", ["TL"]),
  ("omzet beras kencr", ["BK"]),
  # Two products in one sentence, in the order they appear
  ("omzet jahe merah dibanding temulawak", ["JM", "TL"]),
  ("kunyit asam atau beras kencur lebih laku", ["KA", "BK"]),
  # The same product twice is listed once
  ("kunyit asam minggu ini dan kunyit asam minggu lalu", ["KA"]),
  # A longer name wins over its single word
  ("jahe merah habis", ["JM"]),
  # Must NOT match
  ("stok botol kosong berapa", []),
  ("berapa kebutuhan asam jawa untuk 750 sachet", []),   # asam jawa is an ingredient, not in master
  ("kepala saya pusing", []),                            # 2 edits from "puyang": too risky
  ("motor saya kencang", []),
  ("asam urat kambuh", []),                              # "asam" alone says nothing
  ("merah putih", []),
  ("", []),
])
def test_find_products(text, expected):
  assert ids(find_products(text, MASTER)) == expected


def test_one_word_shared_by_two_products_is_ambiguous():
  result = find_products("stok jahe berapa", MASTER)
  assert result["produk"] == []
  assert result["ambigu"] == [{"jenis": "produk", "kandidat": ["JM", "JH"]}]


def test_exact_one_word_name_beats_partial_of_longer_name():
  master = MASTER + [{"id": "JP", "nama": "Jahe", "alias": []}]
  assert ids(find_products("stok jahe berapa", master)) == ["JP"]
  assert ids(find_products("stok jahe merah berapa", master)) == ["JM"]


def test_result_has_id_and_name_from_master():
  assert find_products("stok ka", MASTER)["produk"] == [{"id": "KA", "nama": "Kunyit Asam"}]


def test_new_product_works_without_code_change():
  master = MASTER + [{"id": "SN", "nama": "Sinom", "alias": ["sinom segar"]}]
  assert ids(find_products("stok sinom segar", master)) == ["SN"]


def test_empty_or_odd_master_does_not_crash():
  assert find_products("stok kunyit asam", []) == {"produk": [], "ambigu": []}
  odd = [{"id": "X", "nama": "   ", "alias": None}]
  assert find_products("stok kunyit asam", odd) == {"produk": [], "ambigu": []}


# The typo rule only applies to a whole name made of one word, so it needs its own master.
# "pusing" is 2 edits from "puyang": allowed for 7+ letter words only, never for 6.
SINGLE_WORD_MASTER = [{"id": "PY", "nama": "Puyang", "alias": []}, {"id": "TL", "nama": "Temulawak", "alias": []}]


def test_typo_of_one_edit_is_fixed_for_6_letter_names():
  assert ids(find_products("stok puyng", SINGLE_WORD_MASTER)) == ["PY"]


def test_typo_of_two_edits_is_not_fixed_for_6_letter_names():
  assert ids(find_products("kepala pusing", SINGLE_WORD_MASTER)) == []


def test_typo_of_two_edits_is_fixed_for_7_plus_letter_names():
  assert ids(find_products("stok temulwk", SINGLE_WORD_MASTER)) == ["TL"]


def test_short_words_are_never_fixed():
  master = [{"id": "JH", "nama": "Jahe", "alias": []}]
  assert ids(find_products("stok jaha", master)) == []
