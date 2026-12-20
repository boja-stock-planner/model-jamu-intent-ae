import pytest

from answer_templates import (EMPTY_ANSWER, MAX_LINES, build_template_answer, format_value, has_data,
                              humanize, sources_from_konteks)
from grounding import find_foreign_numbers

PRODUKSI = {
  "saran": [{"produk": "Rempah Pagi", "buat": 2500, "satuan": "sachet", "stok": 800, "rasio": 2.25}],
  "hitung": {"totalBahan": {"jahe merah": 2.25, "kunyit": 1}},
  "pengaturan": {"stokMinimum": None, "hariPerkiraan": 30},
}
BISNIS = {
  "ringkasan": {"periode": "bulan ini", "omzet": 18450000, "jumlahNota": 14, "piutang": -3200000},
  "pesanan": [{"no": "027", "total": 7270000, "tanggal": "2026-12-15"}, {"no": "028", "total": 1500000}],
}
PERKIRAAN = {
  "perkiraan": {"produk": "Kunyit Asam", "nilai": 1234.5, "bawah": 1000, "atas": 1500, "mae": 0.125},
  "faktor": ["musim ramadan naik 20%", "promo"],
  "polaPemesan": [{"pemesan": "Warung Lentera", "rataRataHari": 21}],
}
SOP = {"potongan": [{"judul": "Cara koreksi nota", "isi": "Buka Pesanan, pilih nota, tekan Koreksi. Maksimal 2 kali."}]}


@pytest.mark.parametrize("intent, konteks", [
  ("data_produksi", PRODUKSI),
  ("data_bisnis", BISNIS),
  ("data_perkiraan", PERKIRAAN),
  ("cara_sop", SOP),
])
def test_template_never_contains_a_number_that_is_not_in_the_konteks(intent, konteks):
  jawaban, _ = build_template_answer(intent, konteks)
  assert find_foreign_numbers(jawaban, konteks) == []


def test_template_shows_the_numbers_the_indonesian_way():
  jawaban, sumber = build_template_answer("data_produksi", PRODUKSI)
  assert "2.500" in jawaban
  assert "2,25" in jawaban
  assert "800" in jawaban
  assert sumber == ["saran-produksi", "hitung-produksi", "pengaturan"]


def test_template_skips_empty_values():
  jawaban, _ = build_template_answer("data_produksi", PRODUKSI)
  assert "stok minimum" not in jawaban


def test_long_data_is_cut_without_inventing_a_count():
  konteks = {"pesanan": [{"no": str(i), "total": i * 1000} for i in range(1, 30)]}
  jawaban, _ = build_template_answer("data_bisnis", konteks)
  assert find_foreign_numbers(jawaban, konteks) == []
  assert jawaban.count("•") <= MAX_LINES
  assert "masih ada yang lain" in jawaban


@pytest.mark.parametrize("konteks", [{}, None, {"saran": []}, {"saran": None, "hitung": {}}, {"a": [{}]}])
def test_no_data_gives_the_fixed_sentence_and_no_sources(konteks):
  assert build_template_answer("data_produksi", konteks) == (EMPTY_ANSWER, [])


def test_zero_and_false_count_as_data():
  assert has_data({"stok": 0})
  assert has_data({"aktif": False})
  assert not has_data({"stok": None, "daftar": [], "x": {"y": ""}})


def test_sources_come_from_the_konteks_keys():
  assert sources_from_konteks(BISNIS) == ["laporan", "pesanan"]
  assert sources_from_konteks(PERKIRAAN) == ["perkiraan", "pola-pemesan"]   # faktor and perkiraan share one name
  assert sources_from_konteks(SOP) == ["Cara koreksi nota"]
  assert sources_from_konteks({"saran": [], "pengaturan": {"a": 1}}) == ["pengaturan"]
  assert sources_from_konteks({"lainnya": {"a": 1}}) == ["lainnya"]


@pytest.mark.parametrize("value, expected", [
  (2500, "2.500"), (1234567, "1.234.567"), (0, "0"), (-1500, "-1.500"),
  (2.25, "2,25"), (3.0, "3"), (1234.5, "1.234,5"), (0.125, "0,125"),
  (True, "ya"), (False, "tidak"), ("kata", "kata"),
])
def test_format_value(value, expected):
  assert format_value(value) == expected


def test_format_value_cuts_long_text():
  assert format_value("x" * 500).endswith("...")
  assert len(format_value("x" * 500)) < 210


@pytest.mark.parametrize("key, expected", [
  ("polaPemesan", "pola pemesan"), ("total_bahan", "total bahan"), ("perkiraan30hari", "perkiraan30hari"),
])
def test_humanize(key, expected):
  assert humanize(key) == expected


# ---------------------------------------------------------------- guide passages in the template
from answer_templates import tidy_passage


@pytest.mark.parametrize("text, expected", [
  ("## Alur singkat\n\nPertama, hitung. Kedua, kurangi.", "Alur singkat. Pertama, hitung. Kedua, kurangi."),
  ("- Aman: stok cukup.\n- Segera: dua hari lagi.", "Aman: stok cukup. Segera: dua hari lagi."),
  ("Angka **penting** di sini", "Angka penting di sini"),
  ("satu   dua\n\ntiga", "satu dua tiga"),
], ids=["heading", "bullets", "bold", "spaces"])
def test_tidy_passage_removes_markdown(text, expected):
  assert tidy_passage(text) == expected


def test_tidy_passage_cuts_at_a_sentence_end_not_in_the_middle():
  text = "Kalimat pertama yang cukup panjang. Kalimat kedua yang juga panjang sekali. Kalimat ketiga."
  assert tidy_passage(text, limit=60) == "Kalimat pertama yang cukup panjang."


def test_tidy_passage_cuts_a_single_long_sentence_with_dots():
  assert tidy_passage("kata " * 100, limit=40).endswith("...")
  assert len(tidy_passage("kata " * 100, limit=40)) <= 43


def test_tidy_passage_keeps_numbers_untouched():
  assert "2.500" in tidy_passage("Dibulatkan ke 2.500 sachet.")
