# Pertanyaan AE untuk tim lain

Dibuat 20 Des 2026. Semua kontrak di bawah adalah **usul AE**; kode dan tesnya sudah jadi (744 tes lolos), tetapi bentuknya baru berlaku kalau tim lain setuju. Bentuk lengkap ada di `docs/rencana-teknis.md` A.14 dan contoh yang bisa dicoba ada di Swagger (`/docs`, mode development).

Cara pakai: kirim bagian untuk masing-masing tim, minta jawaban per nomor. Bila tidak dijawab, **usul bawaan** yang dipakai.

## Untuk FS (Express)

| # | Pertanyaan | Usul bawaan AE |
|---|---|---|
| FS-1 | Pengenalan entitas dipegang AE lewat `POST /extract`. Express memanggilnya, tidak membuat ulang logikanya. Setuju? (mengubah §6.2c dan task FS A2) | Setuju |
| FS-2 | `jumlah` dan `periode` berupa **list** (Express memakai item pertama). Cukup? ("60 kg isi 5 gram per bungkus" punya dua jumlah, "minggu ini dibanding minggu lalu" dua periode) | List |
| FS-3 | Bentuk `ambigu[]`: `[{ jenis: "produk"\|"pemesan", kandidat: [id, ...] }]`. Express yang menanyakan balik ke pengguna? | Seperti ini |
| FS-4 | Apakah `label` periode ("bulan lalu") ikut disimpan di `ai_riwayat.filter`? | Ikut disimpan |
| FS-5 | Aturan tanggal: minggu Senin–Minggu, "N bulan terakhir" selaras kalender, bulan tanpa tahun = tahun ini. Sama dengan perhitungan Express? | Seperti ini |
| FS-6 | Master untuk `/extract` (produk + alias, pemesan + area) dikirim di **setiap** request, tanpa resep. Ukuran wajar? (batas: 500 produk, 2.000 pemesan) | Dikirim tiap request |
| FS-7 | `/ask` menerima `skor` dari `/classify` (opsional) dan bisa membalas **`502 AI_ERROR`** (LLM gagal, `konteks` kosong). Express menanganinya? | Ya |
| FS-8 | Bentuk isi `konteks` per intent. Sekarang template membacanya generik ("label: nilai"). Kalau bentuknya dipastikan, template bisa dibuat rapi per intent (Tahap K) | Tunggu jawaban |
| FS-9 | **Endpoint baru** untuk tombol "Kenapa angkanya segini?" (`/explain`), misalnya `GET /perkiraan/:produkId/penjelasan`. Bentuk `tren` diambil dari `GET /perkiraan` (`{ arah, persen, label }`). Mau dibuat? Masuk MS1 atau MS2? | Dibuat |
| FS-10 | **Endpoint baru** untuk ringkasan pola di Beranda/Laporan (`/insight`). Express mengirim total per minggu per produk. **Minggu tanpa pesanan harus dikirim `qty: 0`**, karena minggu yang tidak ada barisnya dianggap putus, bukan nol. Mau dibuat? | Dibuat |
| FS-11 | Batas global: body maksimal 2 MB (`413`), `/classify` teks 1–500 huruf, `/docs` ditutup di production, `/health` mengembalikan `{ ok, modelIntent, modelForecast }`. Ada yang bentrok dengan Express? | Berlaku |
| FS-12 | Jalur klasifikasi `document` sekarang menanyakan balik bila kata asing ≥ 40% (bentuk respons tidak berubah, tanya balik naik dari 6,5% ke 9,2%). Express sudah menangani `aksi: "tanya_balik"` dengan baik? | Ya |
| FS-13 | **Bot Telegram:** Express perlu dua endpoint untuk bot, dengan kunci terpisah `X-Bot-Key` + header `X-Telegram-Chat-Id`: `GET /bot/ringkas` → `{ ringkasan: string }` dan `POST /bot/tanya { pertanyaan }` → `{ jawaban: string }`. Express mencatat ke `ai_riwayat` dengan pelaku `telegram:<chat_id>`. Mau dibuat (MS3)? | Dibuat bila waktu cukup |
| FS-14 | **Panduan `cara_sop`:** bila `konteks.potongan` kosong, FastAPI mencari sendiri di `panduan/` (TF-IDF). Cukup Express mengirim `konteks: {}` untuk intent `cara_sop`? Atau Express sendiri yang mau mencari? | FastAPI mencari |
| FS-15 | **Nama endpoint:** Project Plan menyebut `/intent` dan `/parse-order`; kode kita `/classify` dan `/extract`. Keduanya sekarang bisa dipanggil (alias, sama persis). Mana yang ditulis di `contracts/` dan dipakai Express? | Pilih satu nama, alias tetap hidup |
| FS-16 | **Penanda `template_guard`:** Plan memintanya untuk uji "penjaga angka". Sekarang `/ask`, `/explain`, dan `/insight` mengirim `template_guard: true` bila jawaban LLM dibuang karena angkanya tidak cocok (dan `false` pada semua kasus lain, termasuk LLM mati atau lambat). Field baru, tidak ada yang dihapus. UI perlu memakainya atau cukup `status`? | Field tambahan, boleh diabaikan |

## Untuk DS

| # | Pertanyaan | Usul bawaan AE |
|---|---|---|
| DS-1 | `/forecast` sudah jalan dengan **baseline sementara buatan AE** (`forecast_baseline.py`, MA-3 + Holt, fungsi `predict_baseline(orders, horizon_hari, model)`). Maukah DS membandingkan hasilnya dengan model DS pada data yang sama, lalu menyerahkan fungsi pengganti dengan tanda tangan yang sama? Bila ya, kirim kode atau notebook-nya ke AE | Baseline AE dipakai sampai ada |
| DS-2 | Batas pola untuk `/insight` pilihan AE, belum dari data: naik/turun beruntun ≥ 3 minggu dengan perubahan ≥ 20% dan ≥ 10 sachet; lonjakan/anjlok ≥ 50% dari rata-rata 4 minggu sebelumnya. Masuk akal untuk data Boja? Ada batas lain yang lebih cocok? | Pakai angka ini |
| DS-3 | Untuk `/insight`, apakah agregat per minggu per produk sudah bisa dihasilkan DS, atau Express yang menghitung dari pesanan? | Express |
| DS-4 | Bentuk faktor di `/explain`: `faktor` berupa kalimat siap tampil ("Mendekati Lebaran (3 minggu lagi): +12%"). Sesuai keluaran `/forecast` §5.5? | Kalimat siap tampil |
| DS-5 | **Perkiraan bulanan:** Plan meminta `/forecast` bulanan per jamu, minimal dua model (MAE, WAPE, MASE, rolling origin), dan < 12 bulan data = "Belum bisa diperkirakan". `/forecast` kita mingguan dengan batas 8 minggu (stand-in AE). Apakah model DS menggantikannya, dan bentuk respons mengikuti kontrak A.14? | Model DS menggantikan |

## Untuk seluruh tim

| # | Keputusan | Catatan |
|---|---|---|
| T-1 | Penyedia LLM = **GLM** (lewat router), Groq sebagai cadangan, batas waktu 8 detik. §6.1 rencana teknis masih menyebut Gemini | Perlu disesuaikan |
| T-2 | Jalur `document` sekarang ikut aturan kata asing < 40% | Sudah diterapkan, lihat README "Tuning" |
| T-3 | Paragraf "Keterbatasan" di README masih draf; perlu ditulis ulang dengan kata sendiri | Juri akan menanyakannya |
| T-4 | Sel 119 notebook model intent menulis akurasi LLM 81,5%, padahal keluaran selnya 78,5% (README memakai 78,5%) | Perlu dikoreksi pemilik notebook |
| T-5 | Branch ber-commit tanpa tanda tangan (GitHub "Unverified"). Bila `main` org mewajibkan commit bertanda tangan, merge akan ditolak | Cek aturan branch |
| T-7 | Dokumen panduan: ada 2 file rumus dan 2 **draf AE** (`cara-mencoba-aplikasi.md`, `sop-pencatatan-harian.md`, ditulis dari Project Plan). Ganti draf dengan dokumen resmi bila ada (SOP produksi/penyimpanan dari notula kunjungan), tanpa resep. Format dan cara menambah: lihat README bagian Panduan | Perlu tim |
| T-6 | Belum pernah dicoba dengan LLM sungguhan (`/ask`, `/explain`, `/insight`) dan belum ada uji ujung ke ujung dengan Express. Perlu kunci API di hosting dan satu sesi uji bersama | Dikerjakan manusia |
