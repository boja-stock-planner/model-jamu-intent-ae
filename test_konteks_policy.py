import pytest

from konteks_policy import ALLOWED_KEYS, filter_konteks, find_private_data


@pytest.mark.parametrize("intent, konteks, expected_keys", [
  ("data_produksi", {"saran": [1], "hitung": {"a": 1}, "pengaturan": {"b": 2}}, ["saran", "hitung", "pengaturan"]),
  ("data_produksi", {"pengaturan": {"b": 2}, "saran": [1]}, ["saran", "pengaturan"]),          # fixed order
  ("data_produksi", {"saran": [1], "perkiraan": {"x": 1}}, ["saran"]),                       # another intent's key
  ("data_perkiraan", {"perkiraan": {"x": 1}, "faktor": ["f"], "polaPemesan": [1], "saran": [1]}, ["perkiraan", "faktor", "polaPemesan"]),
  ("data_bisnis", {"ringkasan": {"omzet": 1}, "pesanan": [1], "faktor": ["f"]}, ["ringkasan", "pesanan"]),
  ("cara_sop", {"potongan": [{"judul": "j", "isi": "i"}], "saran": [1]}, ["potongan"]),
  ("data_produksi", {}, []),
  ("data_produksi", {"asing": 1}, []),
], ids=["all", "order", "foreign_key", "perkiraan", "bisnis", "sop", "empty", "only_foreign"])
def test_filter_keeps_only_this_intents_fields_in_fixed_order(intent, konteks, expected_keys):
  assert list(filter_konteks(intent, konteks)) == expected_keys


def test_filter_does_not_change_values_or_the_input():
  konteks = {"saran": [{"buat": 2500}], "asing": 1}
  result = filter_konteks("data_produksi", konteks)
  assert result == {"saran": [{"buat": 2500}]}
  assert "asing" in konteks


def test_every_data_intent_has_allowed_keys():
  assert set(ALLOWED_KEYS) == {"data_produksi", "data_perkiraan", "data_bisnis", "cara_sop"}


@pytest.mark.parametrize("konteks, expected", [
  ({"pesanan": [{"pemesan": "Pak Joko", "noHp": "x"}]}, ["noHp"]),
  ({"telepon": "x"}, ["telepon"]),
  ({"kontak_wa": "x"}, ["kontak_wa"]),
  ({"phone": "x"}, ["phone"]),
  ({"pesanan": [{"catatan": "hubungi 081234567890 ya"}]}, ["nomor di nilai"]),
  ({"pesanan": [{"catatan": "WA +6281234567890"}]}, ["nomor di nilai"]),
  ({"pesanan": [{"catatan": "kirim 12 Des"}]}, []),
  ({"ringkasan": {"omzet": 18450000, "piutang": 3200000}}, []),
  ({"saran": [{"produk": "Shipping Box", "buat": 800}]}, []),    # "shipping" contains "hip", not the token "hp"
  ({"pesanan": [{"nomorPesanan": "PO-2026-0812"}]}, []),
], ids=["noHp", "telepon", "kontak_wa", "phone", "number_value", "plus62", "date_text", "money", "shipping", "order_no"])
def test_find_private_data(konteks, expected):
  assert find_private_data(konteks) == expected
