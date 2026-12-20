from pathlib import Path

import pytest

from rag import (ALLOWED_KINDS, BANNED_WORDS, DocumentError, build_index, chunk_text, load_documents,
                 parse_document)

PANDUAN = Path(__file__).parent / "panduan"


def write(directory, name, judul="Judul", jenis="sop", body="Isi panduan."):
  path = directory / name
  path.write_text(f"---\njudul: {judul}\njenis: {jenis}\n---\n\n{body}\n", encoding="utf-8")
  return path


# ---------------------------------------------------------------- chunking
def test_short_text_is_one_chunk():
  assert chunk_text("satu dua tiga", max_words=300, overlap_words=40) == ["satu dua tiga"]


def test_long_text_is_cut_with_overlap_and_nothing_is_lost():
  words = [f"w{i}" for i in range(700)]
  chunks = chunk_text(" ".join(words), max_words=300, overlap_words=40)
  assert len(chunks) == 3
  assert all(len(chunk.split()) <= 300 for chunk in chunks)
  assert chunks[0].split()[-40:] == chunks[1].split()[:40]
  assert set(" ".join(chunks).split()) == set(words)


def test_empty_text_has_no_chunks():
  assert chunk_text("  \n ", max_words=300, overlap_words=40) == []


# ---------------------------------------------------------------- loading and the recipe guard
def test_parse_document_reads_title_kind_and_body(tmp_path):
  path = write(tmp_path, "a.md", judul="Cara menyimpan", jenis="sop", body="Simpan di tempat kering.")
  document = parse_document(path)
  assert document == {"judul": "Cara menyimpan", "jenis": "sop", "isi": "Simpan di tempat kering."}


@pytest.mark.parametrize("kind", sorted(ALLOWED_KINDS))
def test_every_allowed_kind_loads(tmp_path, kind):
  write(tmp_path, "a.md", jenis=kind)
  assert load_documents(tmp_path)[0]["jenis"] == kind


@pytest.mark.parametrize("kind", ["resep", "formula", "", "SOP "])
def test_other_kinds_are_refused(tmp_path, kind):
  write(tmp_path, "a.md", jenis=kind)
  with pytest.raises(DocumentError):
    load_documents(tmp_path)


@pytest.mark.parametrize("word", BANNED_WORDS)
def test_recipe_words_in_the_body_are_refused(tmp_path, word):
  write(tmp_path, "a.md", body=f"Catatan: {word.upper()} jahe 5 kg per batch.")
  with pytest.raises(DocumentError):
    load_documents(tmp_path)


def test_recipe_word_in_the_title_is_refused(tmp_path):
  write(tmp_path, "a.md", judul="Komposisi jamu")
  with pytest.raises(DocumentError):
    load_documents(tmp_path)


@pytest.mark.parametrize("content", [
  "tanpa front matter",
  "---\njenis: sop\n---\nisi",              # no title
  "---\njudul: J\n---\nisi",                # no kind
  "---\njudul: J\njenis: sop\n---\n",        # no body
], ids=["no_front_matter", "no_title", "no_kind", "no_body"])
def test_incomplete_documents_are_refused(tmp_path, content):
  (tmp_path / "a.md").write_text(content, encoding="utf-8")
  with pytest.raises(DocumentError):
    load_documents(tmp_path)


def test_an_empty_folder_is_an_error_not_an_empty_index(tmp_path):
  with pytest.raises(DocumentError):
    load_documents(tmp_path)


def test_only_markdown_files_are_read(tmp_path):
  write(tmp_path, "a.md")
  (tmp_path / "catatan.txt").write_text("resep rahasia", encoding="utf-8")
  assert len(load_documents(tmp_path)) == 1


# ---------------------------------------------------------------- search
@pytest.fixture
def small_index(tmp_path):
  write(tmp_path, "a.md", judul="Menyimpan bahan jadi", jenis="sop",
        body="Simpan sachet jadi di rak kering, jauh dari sinar matahari. Cek tanggal kedaluwarsa tiap minggu.")
  write(tmp_path, "b.md", judul="Membersihkan alat giling", jenis="sop",
        body="Setelah dipakai, bersihkan mesin giling dengan kain kering. Jangan memakai air pada bagian motor.")
  return build_index(load_documents(tmp_path))


def test_search_finds_the_right_document_first(small_index):
  results = small_index.search("bagaimana cara menyimpan sachet", k=3)
  assert results[0]["judul"] == "Menyimpan bahan jadi"
  assert set(results[0]) == {"judul", "isi", "skor"}


def test_search_returns_nothing_for_an_unrelated_question(small_index):
  assert small_index.search("cuaca besok hujan tidak", k=3) == []


def test_search_respects_k_and_order(small_index):
  results = small_index.search("mesin giling sachet", k=1)
  assert len(results) == 1
  scores = [r["skor"] for r in small_index.search("mesin giling sachet", k=3)]
  assert scores == sorted(scores, reverse=True)


def test_blank_question_finds_nothing(small_index):
  assert small_index.search("   ", k=3) == []


# ---------------------------------------------------------------- the real documents (Tahap L eval + Tahap M)
REAL = [
  ("bagaimana cara menghitung saran produksi", "Cara menghitung saran produksi"),
  ("rumus perlu dibuat itu dari mana", "Cara menghitung saran produksi"),
  ("kenapa dibulatkan ke kelipatan 500", "Cara menghitung saran produksi"),
  ("apa arti status segera", "Cara menghitung saran produksi"),
  ("status lebih artinya apa", "Cara menghitung saran produksi"),
  ("kapan harus mulai produksi", "Cara menghitung saran produksi"),
  ("cara hitung kebutuhan bahan mentah", "Cara menghitung kebutuhan bahan dan jadwal"),
  ("berapa hari giling dihitung", "Cara menghitung kebutuhan bahan dan jadwal"),
  ("apa itu susut giling", "Cara menghitung kebutuhan bahan dan jadwal"),
  ("hari kemas dihitung dari apa", "Cara menghitung kebutuhan bahan dan jadwal"),
  ("kapan produksi selesai hari libur", "Cara menghitung kebutuhan bahan dan jadwal"),
  ("di mana mengatur kapasitas giling", "Cara menghitung kebutuhan bahan dan jadwal"),
]
REAL += [
  ("apa saja lima tugas untuk dicoba", "Cara mencoba aplikasi Boja Stock Planner"),
  ("bagaimana cara impor riwayat pesanan csv", "Cara mencoba aplikasi Boja Stock Planner"),
  ("apa arti penanda AI di layar", "Cara mencoba aplikasi Boja Stock Planner"),
  ("kalau layanan AI tidak tersedia bagaimana", "Cara mencoba aplikasi Boja Stock Planner"),
  ("kenapa pengiriman melebihi stok ditolak", "SOP pencatatan harian pesanan, produksi, dan barang dibuang"),
  ("bagaimana mencatat barang dibuang", "SOP pencatatan harian pesanan, produksi, dan barang dibuang"),
  ("kapan mencatat hasil produksi harian", "SOP pencatatan harian pesanan, produksi, dan barang dibuang"),
  ("kenapa jenis jamu belum bisa diperkirakan", "SOP pencatatan harian pesanan, produksi, dan barang dibuang"),
]
OUT_OF_SCOPE = [
  "cuaca besok hujan tidak", "harga bitcoin hari ini", "cara menanam jahe di pot", "siapa presiden indonesia",
  "resep kunyit asam", "berapa omzet bulan ini", "rekomendasi film bagus", "cara membuat kopi susu",
]


@pytest.fixture(scope="module")
def real_index():
  return build_index(load_documents(PANDUAN))


@pytest.mark.parametrize("question, expected_title", REAL)
def test_real_documents_answer_in_scope_questions_at_top_1(real_index, question, expected_title):
  results = real_index.search(question, k=3)
  assert results and results[0]["judul"] == expected_title


@pytest.mark.parametrize("question", OUT_OF_SCOPE)
def test_real_documents_return_nothing_for_out_of_scope_questions(real_index, question):
  assert real_index.search(question, k=3) == []


def test_real_documents_hold_no_recipe_content_and_only_allowed_kinds():
  for document in load_documents(PANDUAN):
    assert document["jenis"] in ALLOWED_KINDS
    text = (document["judul"] + " " + document["isi"]).lower()
    for word in BANNED_WORDS:
      assert word not in text


# Held-out questions written AFTER the retrieval rule was set (not used to set it).
# Two are known misses, kept as strict xfail so the weakness is written down and a fix shows up.
HELD_OUT_IN = [
  ("apa bedanya status aman dan perlu", "Cara menghitung saran produksi"),
  ("stok cukup berapa hari dihitung bagaimana", "Cara menghitung saran produksi"),
  ("kapasitas kemas per hari di mana diatur", "Cara menghitung kebutuhan bahan dan jadwal"),
  # Was a strict xfail. It started passing once the two new guides changed the word weights, which
  # is luck of the corpus and not a better rule: if it fails again after a guide change, that is why.
  ("cadangan persen dipakai untuk apa", "Cara menghitung saran produksi"),
]
HELD_OUT_OUT = [
  "berapa gaji karyawan", "cara reset password", "jam buka kantor", "kapan pesanan pak joko dikirim",
  "bagaimana cara upload pesanan",
  pytest.param("apa itu hari libur nasional", marks=pytest.mark.xfail(strict=True, reason='"hari" and "libur" are in the guide')),
]


@pytest.mark.parametrize("question, expected_title", HELD_OUT_IN)
def test_held_out_in_scope(real_index, question, expected_title):
  results = real_index.search(question, k=3)
  assert results and results[0]["judul"] == expected_title


@pytest.mark.parametrize("question", HELD_OUT_OUT)
def test_held_out_out_of_scope(real_index, question):
  assert real_index.search(question, k=3) == []
