from extraction import extract

TODAY = "2026-12-20"
MASTER = {
  "produk": [
    {"id": "KA", "nama": "Kunyit Asam", "alias": []},
    {"id": "JM", "nama": "Jahe Merah", "alias": []},
    {"id": "JH", "nama": "Jahe Hangat", "alias": []},
  ],
  "pemesan": [{"id": "P3", "nama": "Pak Joko", "area": "Solo"}],
}


def test_sentence_with_every_kind_of_entity():
  result = extract("pesanan pak joko kunyit asam 40 bks bulan lalu", TODAY, MASTER)
  assert result["produk"] == [{"id": "KA", "nama": "Kunyit Asam"}]
  assert result["pemesan"] == [{"id": "P3", "nama": "Pak Joko"}]
  assert result["jumlah"] == [{"nilai": 40, "satuan": "bungkus"}]
  assert result["periode"][0]["mulai"] == "2026-11-01"
  assert result["periode"][0]["selesai"] == "2026-11-30"
  assert result["ambigu"] == []


def test_two_periods_and_two_products_keep_their_order():
  result = extract("omzet kunyit asam dan jahe merah minggu ini dibanding minggu lalu", TODAY, MASTER)
  assert [p["id"] for p in result["produk"]] == ["KA", "JM"]
  assert [p["label"] for p in result["periode"]] == ["minggu ini", "minggu lalu"]


def test_ambiguous_product_goes_to_ambigu_not_to_produk():
  result = extract("stok jahe berapa", TODAY, MASTER)
  assert result["produk"] == []
  assert result["ambigu"] == [{"jenis": "produk", "kandidat": ["JM", "JH"]}]


def test_nothing_found_gives_empty_lists():
  assert extract("halo apa kabar", TODAY, MASTER) == {
    "produk": [], "pemesan": [], "periode": [], "jumlah": [], "ambigu": [],
  }


def test_missing_master_parts_do_not_crash():
  assert extract("stok kunyit asam", TODAY, {})["produk"] == []
  assert extract("stok kunyit asam", TODAY, {"produk": None, "pemesan": None})["produk"] == []


def test_today_is_a_parameter():
  march = extract("omzet bulan ini", "2026-03-10", MASTER)["periode"][0]
  december = extract("omzet bulan ini", "2026-12-10", MASTER)["periode"][0]
  assert march["mulai"] == "2026-03-01"
  assert december["mulai"] == "2026-12-01"
