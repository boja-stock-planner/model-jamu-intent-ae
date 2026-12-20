# Boja Stock Planner — Analisis UX v1.0 (reset arah)

> 16 Des 2026 · Tim A26-CS232 · Dokumen kerja tunggal: analisis → konsep → (nanti) audit mockup → PRD.
> **Sumber:** Notula & Panduan Wawancara (22 Okt), Use Case, JTBD v0.3, PRD v0.6, **data asli `2026 _ CashFlow RumahProduksi.xlsx` sheet `Dtl_Pesanan`** (baru diperiksa hari ini), checklist capstone, 10 gambar referensi.
> Label: **[DATA]** = terbukti dari spreadsheet · **[WAWANCARA]** = kata klien · **[ASUMSI]** = belum dikonfirmasi.

---

## 0. Kenapa "reset arah"

PRD v0.6 tumbuh jadi aplikasi operasional penuh: pesanan + tempel chat WA + tagihan + kalender produksi dengan progres sebagian + batch + pengiriman sebagian + PIN bahan. Itu bagus secara UX, tapi:

1. **Tidak realistis untuk 4 minggu**, dengan 3 dari 6 anggota hanya 3–5 jam/minggu. Setiap modul transaksi (tagihan, kirim sebagian, progres produksi) menambah status, validasi, dan edge case yang harus dibangun benar.
2. **Data asli ternyata berbeda dari asumsi** (bagian 1). Beberapa fitur v0.6 berdiri di atas data yang tidak ada.
3. **Klien sendiri bilang** "user cukup admin karena sistem invoice sudah ada" dan minta "cakupan simpel, fokus ke output akhir" [WAWANCARA].

Arah baru: **alat bantu memutuskan** (apa, berapa, kapan produksi), bukan pengganti pencatatan. Yang dipertahankan dari v0.6: kamus bahasa admin, prinsip "jawab pertanyaan, bukan tampilkan data", tanda hasil AI (abu-abu + ikon kilau), dan larangan angka tanpa sumber.

## 1. Temuan dari data asli (paling menentukan desain)

| # | Temuan | Bukti | Dampak ke desain |
|---|---|---|---|
| D1 | Riwayat baru **±5,5 bulan** (16 Jun – 26 Nov 2026), 319 baris, **29 nota** | [DATA] | Perkiraan bulanan per racikan hanya punya 5 titik. Layar wajib jujur: "data baru 5 bulan, perkiraan masih kasar". Model perlu dihitung mingguan lalu dijumlah per bulan [ASUMSI DS]. |
| D2 | Satuan campur: **Pcs (sachet)** dan **Kg** (Detox ×3, Kopi Jamu Sehat, 12 jenis Add Ons) | 166 baris Pcs, 153 baris Kg | Ada dua jenis produk: **sachet** (racikan utama) dan **bubuk kiloan**. Kalkulator giling harus menjumlah keduanya. |
| D3 | 10 racikan utama sachet **sesuai klaim klien**: Areca Lanang, Original, Benalu, Saga, Bugar Vit, Jahe Susu, Areca Wedok, Uwuh, Sembukan, Pelangsing (+ Raga Prima baru muncul Nov) | [DATA] | Pakai nama asli ini di mockup, bukan nama dummy v0.6 (Beras Kencur dkk). Kode resep tetap tidak dipakai. |
| D4 | Total sachet/bulan: Jun 1.000 · Jul 11.235 · Agu 22.094 · **Sep 33.580** · **Okt 11.768** · Nov 27.190 | [DATA] | Naik-turun tajam. Kisaran perkiraan harus ditampilkan; satu angka pasti akan menyesatkan. |
| D5 | Jumlah per baris hampir selalu **kelipatan 500/1.000** | 1.000 ×69, 500 ×42 | Saran produksi dibulatkan ke 500 terdekat. Cocok dengan cara mitra memesan. |
| D6 | Pemesan = **6 titik di Sumatera/Kepri** (Batam ×2, Jambi, Pekanbaru, Tanjung Pinang, Medan) milik satu mitra + 3 kafe Boja (hampir tidak tercatat) | [DATA] | Nama mitra rahasia → tampil sebagai "Batam 1", "Jambi", dst. **Kebutuhan kafe sendiri (±5.000/bulan menurut wawancara) tidak ada di data**, jadi perkiraan hanya mewakili mitra. |
| D7 | Pola jarak pesan **terlihat jelas** untuk pemesan besar: Batam 1 tiap **11–20 hari** (11 nota), Jambi tiap **18–33 hari** | [DATA] | Bisa jadi insight "kapan kira-kira pesan lagi" tanpa ML, cukup rata-rata jarak. Ini yang selama ini klien rasa "bisa dilacak tapi belum sempat". |
| D8 | Ada harga per baris (racikan Rp 3.500/sachet, Original Rp 2.000) | [DATA] | Insight omzet per bulan/racikan/pemesan bisa diturunkan tanpa input baru. |
| D9 | **Tidak ada catatan stok gudang, produksi harian, atau barang dibuang** di file ini | Sheet lain: kas, gaji, hutang, konsinyasi | Stok harus diinput admin (hitung isi gudang). Tanpa itu, aplikasi hanya bisa memberi perkiraan, bukan saran produksi. |
| D10 | File juga berisi gaji karyawan, nomor HP, hutang-piutang | Sheet `R.Gaji`, `Cat`, `TangHu` | Hanya `Dtl_Pesanan` yang dipakai. Unggahan harus menolak/mengabaikan sheet lain. Nomor HP dan nama orang tidak boleh tampil. |

## 2. Batasan desain (Stage 0)

| Batasan | Nilai |
|---|---|
| Waktu | 4 minggu; alur utama jalan di minggu 3 |
| Tim | DS 2 (6–10 jam), FS 2 (6–10 & 3–5), Gen AI 2 (3–5) |
| Stack | React + Vite + Tailwind/shadcn + Axios → Express `/api/v1` + Joi → Postgres (Neon); FastAPI untuk model + Gen AI; deploy free tier |
| Perangkat | Laptop utama (admin di kantor produksi), HP untuk cek cepat [ASUMSI] |
| Rahasia | Kode resep & komposisi; nama mitra; nama pemesan perorangan; data gaji/hutang |
| Brand | Logo Boja Bhumi: hijau tua + aksen emas/cokelat |
| Mockup | 1 file HTML statis, data dummy diturunkan dari angka asli (bagian 1) |

## 3. Pengguna

**Pengguna utama: admin pabrik (saat ini Mas Ismail merangkap).** Bukan orang IT, tapi sudah biasa spreadsheet dan ChatGPT. Yang dibuka setiap hari sekarang: WhatsApp (pesanan masuk), spreadsheet `Dtl_Pesanan`, sistem invoice, ChatGPT (minta bantu hitung giling & rencana produksi).

**Rutinitas yang relevan** [WAWANCARA + ASUMSI]:
1. Pesanan masuk WA → buat invoice → catat di spreadsheet → kabari gudang.
2. Gudang cek stok sachet jadi. Cukup → kirim. Kurang → admin susun *production plan*: "hitung bahan yang harus digiling, kerjaan hari ini dan besok, jadwal kirim".
3. Langkah 2 inilah yang sekarang dibantu ChatGPT, dan dilakukan **setelah** pesanan masuk → telat.

**Kapan app dibuka** [ASUMSI]: (a) awal minggu / awal bulan untuk rencana; (b) saat pesanan besar masuk untuk hitung "bisa selesai kapan".

**Pengguna kedua:** tim produksi menerima hasil (rencana giling & kemas) lewat WA/cetak, tidak login. **Penerima manfaat:** mitra Sumatera.

### Kamus bahasa admin (wajib di semua layar)

| Pakai | Jangan pakai |
|---|---|
| Racikan, sachet, bubuk, kiloan | SKU, item, Pcs |
| Perkiraan pesanan | Prediksi, forecast |
| Isi gudang | Inventory, stok tersedia |
| Hitung isi gudang | Stock opname |
| Perlu dibuat | Rekomendasi produksi, reorder |
| Giling, kemas | Grinding, packing stage |
| Waktu bikin + kirim | Lead time |
| Paling lambat mulai | Reorder point |
| Bisa apek / lewat batas simpan | Expired risk, shelf-life breach |
| Biasanya meleset ±… sachet | WAPE, MAE, confidence |
| Pemesan / cabang | Customer, node |
| Unggah data pesanan | Import dataset |

Satuan: **sachet** (keputusan tim sebelumnya; di wawancara diucapkan "saset", di spreadsheet "Pcs").

## 4. JTBD → fitur (versi ramping)

| Job | Situasi → hambatan | Hasil yang diharapkan | Fitur |
|---|---|---|---|
| **J1 Perkiraan bulan depan** (inti) | Awal bulan, mau siapkan gudang → pola tidak sempat dianalisis | Per racikan: kira-kira berapa sachet bulan depan, dengan kisaran | Perkiraan per racikan (model DS) |
| **J2 Berapa yang perlu dibuat** (inti) | Lihat isi gudang → tidak ada acuan stok ideal | "Buat Saga 2.500 sachet" + alasannya | Saran produksi = perkiraan − isi gudang, dibatasi masa simpan |
| **J3 Kapan mulai & bisa selesai kapan** (inti, **baru dipertegas**) | Pesanan besar/rencana → hitung manual + ChatGPT | Total bubuk yang digiling, berapa hari giling & kemas, tanggal selesai & sampai | **Hitung produksi** (rumus pasti, bukan AI) |
| J4 Tidak ada yang apek (inti) | Takut stok numpuk → sengaja nyetok minim | Batas atas: jangan buat lebih dari yang terjual sebelum batas simpan | Aturan batas di saran produksi + peringatan |
| J5 Data masuk tanpa kerja dobel (pendukung) | Data sudah di spreadsheet | Unggah file yang sama, divalidasi | Unggah data pesanan |
| J6 Paham & percaya angka (pendukung) | Pakai ChatGPT tapi tidak berbasis data sendiri | Penjelasan sederhana yang hanya memakai angka sistem | Tanya AI (grounded) + "Kenapa angka ini?" |
| J7 Lihat kondisi usaha (pendukung, permintaan Fariq: "insight bisnis") | Belum ada ringkasan pola | Racikan naik/turun, siapa pesan kapan, omzet per bulan | Halaman Pola pesanan |

**Dikeluarkan dari v0.6** (tidak punya job yang diminta klien, atau datanya tidak ada): tagihan/invoice (sudah ada sistemnya), tempel chat WA (bonus Gen AI, mahal), kalender produksi dengan progres sebagian & batch, pengiriman sebagian, PIN komposisi bahan, laporan terlambat otomatis (butuh data kirim yang tidak ada). Semua bisa jadi "pengembangan berikutnya".

## 5. HMW dan pilihan ide

Skor: Paham + Dampak + Effort (1–3, effort 3 = mudah).

### H1. Bagaimana admin tahu "minggu ini bikin apa" dalam 10 detik?
| Ide | P | D | E | Σ |
|---|---|---|---|---|
| **a. Daftar "Perlu dibuat" berurut paling mendesak, satu kalimat per racikan** | 3 | 3 | 3 | **9 ✅** |
| b. Kartu KPI (total perkiraan, total stok, dll) | 2 | 1 | 3 | 6 (cukup 1 baris kecil) |
| c. Chatbot sebagai halaman utama | 1 | 2 | 1 | 4 |

### H2. Bagaimana menggantikan "tanya ChatGPT soal kapasitas giling" dengan sesuatu yang pasti?
| Ide | P | D | E | Σ |
|---|---|---|---|---|
| **a. Kalkulator rumus terbuka: pilih racikan + jumlah → bubuk (kg), hari giling, hari kemas, tanggal selesai, tanggal sampai. Langkah hitung ditampilkan** | 3 | 3 | 3 | **9 ✅** |
| b. Tanya AI menghitung kapasitas | 2 | 2 | 2 | 6 ✗ (AI bisa salah hitung; justru masalah yang mau dihilangkan) |
| c. Tabel kapasitas statis di Pengaturan | 2 | 1 | 3 | 6 |
| **d. Tombol "Hitung" langsung dari daftar Perlu dibuat (isi otomatis)** | 3 | 3 | 2 | **8 ✅** |

Prinsip: **angka dihitung rumus/model, AI hanya menjelaskan.**

### H3. Bagaimana perkiraan terasa bisa dipercaya padahal data baru 5 bulan?
| Ide | P | D | E | Σ |
|---|---|---|---|---|
| **a. Tampilkan kisaran + "biasanya meleset ±… sachet" + jumlah bulan data** | 3 | 3 | 3 | **9 ✅** |
| **b. "Bulan lalu diperkirakan X, kenyataan Y"** | 3 | 3 | 2 | **8 ✅** |
| c. Sembunyikan ketidakpastian | 3 | 1 | 3 | 7 ✗ (tidak jujur) |
| d. Racikan dengan data < 3 bulan diberi tanda "belum bisa diperkirakan" | 3 | 2 | 3 | **8 ✅** (Raga Prima) |

### H4. Bagaimana menunjukkan "kapan" tanpa prediksi per cabang (di luar scope)?
| Ide | P | D | E | Σ |
|---|---|---|---|---|
| **a. Pola jarak pesan per pemesan dari riwayat: "Batam 1 biasanya pesan tiap ±15 hari, terakhir 26 Nov → sekitar 11 Des"** (statistik deskriptif, bukan model) | 3 | 3 | 3 | **9 ✅** — butuh persetujuan (lihat pertanyaan) |
| b. Prediksi tanggal per cabang dengan ML | 2 | 3 | 1 | 6 ✗ (di luar scope use case) |
| c. Tidak ada info "kapan" | 3 | 1 | 3 | 7 |

### H5. Bagaimana mencegah kebanyakan stok?
| Ide | P | D | E | Σ |
|---|---|---|---|---|
| **a. Saran produksi tidak pernah melebihi perkiraan 30 hari (batas simpan)** | 3 | 3 | 3 | **9 ✅** |
| **b. Peringatan "isi gudang Uwuh cukup untuk 52 hari, lewat batas simpan 30 hari"** | 3 | 3 | 3 | **9 ✅** |
| c. Lacak umur tiap batch | 2 | 3 | 1 | 6 (ditunda, tidak ada data produksi) |

### Prinsip desain
1. **Satu halaman, satu pertanyaan admin.**
2. **Angka dari rumus atau model, kata-kata dari AI.** AI tidak pernah menghasilkan angka baru.
3. **Setiap angka bisa diklik "dari mana?"** (sumber + rumus).
4. **Jujur soal data:** jumlah bulan data dan kisaran selalu terlihat di dekat perkiraan.
5. **Bulatkan seperti cara mitra pesan** (kelipatan 500).
6. **Tidak menggantikan yang sudah jalan:** WA, invoice, spreadsheet tetap; app membaca hasilnya.

## 6. Arah platform

**Satu kalimat:** *Boja Stock Planner membaca riwayat pesanan, memperkirakan pesanan bulan depan per racikan, lalu memberi tahu admin berapa yang perlu dibuat, berapa bubuk yang harus digiling, dan kapan harus mulai.*

### Alur data
```
Spreadsheet Dtl_Pesanan ──unggah──> Riwayat pesanan ──model DS──> Perkiraan per racikan/bulan (+kisaran)
                                          │                                   │
                                          └─> Pola pesanan (deskriptif)       ├─(dikurangi) Isi gudang (input admin)
                                                                              ▼
                                                                     Perlu dibuat (dibatasi masa simpan)
                                                                              │
                                                     Pengaturan (5 g/sachet, kapasitas, lama kirim)
                                                                              ▼
                                                     Hitung produksi: bubuk kg → hari giling/kemas → tanggal
Tanya AI ← menerima JSON hasil di atas, menjelaskan, menolak di luar konteks, riwayat disimpan
```

### Menu (5 + panel AI)
| Menu | Pertanyaan admin | Isi utama | Aksi utama |
|---|---|---|---|
| **Beranda** | Minggu ini bikin apa? | Kalimat ringkas, daftar **Perlu dibuat** (urut mendesak), pemesan yang kemungkinan pesan 14 hari ke depan, 1 peringatan | Hitung produksi |
| **Perkiraan** | Bulan depan laku berapa? | Per racikan: perkiraan + kisaran, tren vs bulan lalu, grafik riwayat; detail: "kenapa", meleset berapa | Tanya AI tentang racikan ini |
| **Hitung produksi** | Bisa selesai kapan? | Daftar racikan + jumlah (isi otomatis dari Perlu dibuat atau manual) + kiloan; hasil: bubuk kg, hari giling, hari kemas, selesai, sampai Sumatera; langkah hitung | Salin rencana untuk WA tim |
| **Isi gudang** | Di rak ada berapa? | Form hitung isi gudang per racikan (sachet), tanggal hitung terakhir, "cukup untuk ±X hari" | Simpan hitungan |
| **Pola pesanan** (insight) | Usaha lagi gimana? | Filter bulan/pemesan/racikan; sachet & omzet per bulan, racikan naik/turun, jarak pesan per pemesan | — |
| Pengaturan (ikon) | — | Angka dasar + **Unggah data pesanan** + kualitas perkiraan (untuk juri) | Unggah |
| **Tanya AI** (panel kanan / sheet di HP) | Kenapa angkanya begini? | Chat grounded, saran pertanyaan, sumber data, tanda hasil AI | Kirim |

### Rumus (satu sumber, semua bisa diatur di Pengaturan)
```
perkiraan_bulan[r]      = keluaran model DS (+ batas bawah/atas)
pakai_per_hari[r]       = perkiraan_bulan[r] / 30
cukup_untuk_hari[r]     = isi_gudang[r] / pakai_per_hari[r]
target[r]               = min( pakai_per_hari[r] × (hari_bikin + hari_kirim) × (1 + cadangan),
                               pakai_per_hari[r] × masa_simpan )         ← batas apek
perlu_dibuat[r]         = bulatkan_ke_500( max(0, target[r] − isi_gudang[r]) )
paling_lambat_mulai[r]  = hari_ini + cukup_untuk_hari[r] − (hari_bikin + hari_kirim)

Hitung produksi (input: daftar racikan × sachet, + bubuk kiloan kg):
bubuk_kg                = Σ sachet × berat_per_sachet(5 g) / 1000 + Σ kiloan_kg
bahan_mentah_kg         = bubuk_kg / (1 − susut_giling)                  [ASUMSI: susut]
hari_giling             = ceil(bahan_mentah_kg / kapasitas_giling_kg_per_hari)
hari_kemas              = ceil(Σ sachet / kapasitas_kemas_sachet_per_hari)
selesai                 = hari_ini + hari kerja ( max(hari_giling, hari_kemas) atau jumlah keduanya )  [ASUMSI: urutan]
sampai_tujuan           = selesai + lama_kirim[tujuan]
```
Default: berat 5 g · kapasitas kemas 2.500/hari (rentang klien 2.000–3.000) · lama kirim Sumatera 14 hari · masa simpan 30 hari · cadangan 10% · hari kerja Sen–Sab · kapasitas giling **belum diketahui**.

Jika **isi gudang belum pernah dihitung**, Beranda dan Perkiraan hanya menampilkan perkiraan, dengan ajakan "Hitung isi gudang dulu supaya bisa tahu berapa yang perlu dibuat" (sesuai Use Case bagian I).

### Arah visual dari referensi
| Ambil | Dari | Untuk |
|---|---|---|
| Panel asisten di kanan dengan **sumber data** ("Dicek dari 312 nota") dan saran pertanyaan | Quire, Rekann | Tanya AI yang grounded; di HP jadi sheet dari bawah |
| Antrian keputusan + "Kenapa sistem menyarankan ini" berupa daftar centang + Undo | Gable | Daftar Perlu dibuat dan detail alasan |
| Sapaan + 1 kalimat ringkasan, latar hangat off-white, kartu lembut, tombol utama hitam/hijau tua | Planex, Quire | Beranda |
| Tab periode (Bulan ini / 3 bulan / Semua) + grafik batang | Quire, Midmind | Pola pesanan |
| Kartu "Insight" hijau tua dengan 2 angka pendukung | Fluxa | Satu temuan utama di Pola pesanan |
| Palet hijau + aksen emas | Logo Boja Bhumi, Midmind | Brand |

| Hindari | Alasan |
|---|---|
| Glassmorphism (Hourglass) | Kontras rendah, susah dibaca di gudang/HP |
| Heatmap & sparkline dekoratif (Fluxa) | Angka tanpa keputusan; data baru 5 bulan |
| Avatar & nama orang | Nama pemesan rahasia |
| Tampilan miring 3D, gradien besar | Tidak bisa dibuat ulang tim FS dengan shadcn dalam 4 minggu |
| Kotak "Upgrade Pro" | Tidak relevan |

## 7. Pemetaan ke checklist capstone

| Path | Butir | Dipenuhi oleh |
|---|---|---|
| FS | 1 masalah, pengguna spesifik | Admin pabrik, "telat atau buang" |
| FS | ≥2 fitur utama | (1) Perkiraan + Perlu dibuat, (2) Hitung produksi; plus Pola pesanan |
| FS | Tanda berhasil/gagal/proses | Unggah (validasi per baris), Hitung, Tanya AI (memuat, gagal, kuota habis) |
| FS | Panduan | Halaman "Cara pakai" + keadaan kosong pertama kali |
| FS | Online & bisa di HP | Layout responsif; panel AI jadi sheet bawah |
| FS side | Data persisten, Gen AI via backend, riwayat AI di DB, hasil DS tampil, Joi, pesan error | Semua ada tempatnya di menu di atas |
| Gen AI | Fitur generatif API proprietary | Tanya AI + "Kenapa angka ini?" |
| Gen AI | Bandingkan ≥2 model/konfigurasi | **Perlu disepakati** (lihat pertanyaan 4) |
| Gen AI side | Tolak di luar konteks (≥10 uji), prompt terstruktur | Tanya AI |
| DS | Pertanyaan bisnis, wrangling, analisis | Riwayat pesanan → Pola pesanan |
| DS | Dasbor interaktif + filter + unggah | **Pola pesanan** di dalam web app + Unggah data |
| DS | Model forecasting, uji data terpisah, ≥2 model | Perkiraan; ringkasan kualitas di Pengaturan → Kualitas perkiraan |

## 8. Risiko konsep (audit awal, sebelum membangun)

| Kode | Temuan | Sev |
|---|---|---|
| R1 | Perkiraan bulanan per racikan dengan 5 titik data hampir pasti meleset besar; bila layar terlihat yakin, kepercayaan klien hilang di demo | 4 |
| R2 | Saran produksi bergantung pada isi gudang yang tidak pernah dicatat (D9); bila admin tidak mengisi, fitur inti kosong | 3 |
| R3 | Kebutuhan kafe sendiri (±5.000/bulan) tidak ada di data (D6); total perkiraan lebih kecil dari kenyataan | 3 |
| R4 | Kapasitas giling dan susut giling belum diketahui; kalkulator bisa terlihat pasti padahal parameternya tebakan | 3 |
| R5 | Spreadsheet asli berisi data sensitif (D10); unggahan yang membaca semua sheet berisiko menyimpan gaji/nomor HP | 3 |
| R6 | Produk kiloan (Detox, Add Ons) tidak cocok dengan logika "sachet + masa simpan 30 hari" (bubuk tahan ±1 tahun) | 2 |
| R7 | Insight "kapan pemesan pesan lagi" bisa dianggap prediksi per cabang yang dikeluarkan dari scope | 2 |

## 9. Pertanyaan terbuka (yang mengubah desain)

1. **"Kapasitas giling" yang dihitung pakai GPT itu persisnya apa?** Contoh satu percakapan GPT-nya ideal. Yang perlu diketahui: kapasitas mesin giling (kg/hari), susut bahan mentah → bubuk, apakah giling & kemas berjalan bersamaan atau berurutan, dan apakah klien butuh rincian per bahan (resep rahasia → hanya bisa total).
2. **Arah: reset ramping (dokumen ini) atau lanjutkan PRD v0.6?**
3. **Pola jarak pesan per pemesan (H4a) boleh masuk?** Statistik deskriptif, bukan prediksi per cabang.
4. **Fitur Gen AI yang wajib dibandingkan (≥2 model):** cukup bandingkan 2 konfigurasi prompt/LLM untuk Tanya AI (akurasi angka & tolak di luar konteks), atau tetap klasifikasi intent seperti v0.6?
5. **Produk kiloan** ikut diperkirakan, atau hanya dihitung di kalkulator giling?

---

## 10. Perluasan: pencatatan pesanan, nota, produksi, dan data master (analisis 16 Des 2026)

Pertanyaan tim: apakah sistem juga memuat pencatatan transaksi, invoice, dan kalender/riwayat produksi, supaya tidak input Excel terus dan pola pesanan terbaca otomatis?

### 10.1 Apa yang ada di Excel sekarang (struktur saja, isi sensitif tidak dipakai)

| Sheet | Status | Isi (kolom) | Pekerjaan yang diwakili |
|---|---|---|---|
| Dtl_Pesanan | tampil | Tanggal, Nama Pemesan, Area, Detail Pesanan, Qty, Unit, Nominal, Total, Kode Pemesan, No. Pesan, **Invoice**, Bulan, Tahun | Catat pesanan per baris barang |
| Cat | tampil | Daftar: Bahan Baku, Aset Tetap, Aset Berjalan, Packing, Beban/Biaya, Kas, Marketing, Pemesan + Kode + No. HP + Kafe + Area, List Pesanan (produk), Bulan | **Data master** (dropdown untuk sheet lain) |
| K.A.S | tersembunyi | Kas masuk/keluar: Tanggal, Divisi, Kategori, Item, Total | Pembukuan kas |
| TangHu | tersembunyi | Piutang/hutang: Pelanggan, Tanggal, Nominal, Status, Pelunasan | Tagihan belum lunas |
| Konsysi, Penjualan | tersembunyi | Barang titipan/konsinyasi: modal, harga jual, sisa | Penjualan titipan di kafe |
| R.Gaji, slip gaji | tersembunyi | Gaji per karyawan | Penggajian |
| Sheet17, RkpBgks | kosong | – | – |

Temuan:
- **T1.** Kolom Invoice di Dtl_Pesanan berisi `#N/A` di semua baris yang dicek: rumus mencari ke sheet yang sudah tidak ada. Jadi nota memang dibuat di tempat lain (notula: "sistem invoice sudah ada"), dan sambungan ke data pesanan putus.
- **T2.** Sheet Cat adalah master yang sebenarnya: daftar pemesan, produk, bahan baku, kemasan. Semua sheet lain bergantung pada dropdown dari sini.
- **T3.** Tidak ada sheet produksi maupun stok. Rencana produksi dibuat di kepala/ChatGPT (notula 2.2.3), tidak tercatat. Akibatnya stok tidak bisa dihitung dari data, hanya dari menghitung rak.
- **T4.** Separuh workbook adalah keuangan dan SDM (kas, gaji, hutang, konsinyasi). Itu pekerjaan berbeda dari "berapa yang harus diproduksi".

### 10.2 Kebutuhan (dari notula + data)

| Kebutuhan | Bukti | Kalau tidak dipenuhi |
|---|---|---|
| K1. Pesanan tercatat rapi tanpa ketik ulang | Pesanan masuk WA → diketik ke spreadsheet (notula 3.3) | Perkiraan harus menunggu admin unggah Excel; pola telat terbaca |
| K2. Tahu stok sekarang tanpa selalu hitung rak | T3; saran produksi butuh angka isi gudang | Saran produksi salah kalau hitung rak terlewat |
| K3. Rencana produksi tercatat dan jadi riwayat | Production plan manual tiap lonjakan (2.2.3) | Tidak bisa evaluasi "kemarin bikin berapa, cukup tidak" |
| K4. Nota/invoice nyambung ke pesanan | T1 | Dobel catat; status bayar terpisah dari pesanan |
| K5. Data master di satu tempat | T2 | Nama racikan/pemesan beda tulis, angka pecah (sudah terjadi: "Racikan Utama Saga" vs nama pendek) |

Batasan yang harus dihormati: klien minta cakupan simpel, pengguna cukup admin, dan "sistem invoice sudah ada" (notula baris 69, 237). Jadi invoice **tidak** boleh jadi fitur besar yang menggantikan alat mereka tanpa dicek dulu.

### 10.3 JTBD tambahan

- **J8. Catat pesanan.** Saat pesanan masuk lewat WA, saya ingin mencatatnya sekali dalam 1 menit, supaya stok, perkiraan, dan pola pesanan langsung terbarui tanpa unggah Excel. *Ukuran: 1 nota (5–10 baris racikan) tercatat < 2 menit.*
- **J9. Kirim dan tagih.** Saat pesanan siap, saya ingin menandainya dikirim dan mencetak notanya dari data yang sama, supaya tidak menulis dua kali. *Ukuran: nota keluar dari pesanan tanpa ketik ulang.*
- **J10. Jalankan produksi.** Saat memutuskan produksi, saya ingin rencananya tersimpan dengan tanggal, lalu ditandai selesai, supaya stok bertambah otomatis dan ada riwayat. *Ukuran: rencana dari "Hitung produksi" tersimpan 1 klik.*
- **J11. Rapikan daftar.** Saat ada pemesan/racikan baru, saya ingin menambahkannya sekali, supaya semua halaman memakai nama yang sama.

### 10.4 HMW dan pilihan

**H6. Bagaimana pesanan tercatat tanpa kerja dobel (WA → Excel → aplikasi)?**
| Ide | Mudah | Dampak | Usaha | Catatan |
|---|---|---|---|---|
| a. Tetap unggah Excel tiap minggu | ✓ | rendah | kecil | Sudah ada di mockup; pola telat sampai seminggu |
| **b. Form "Pesanan baru" di aplikasi (pilih pemesan, isi qty per racikan dalam satu tabel)** | ✓ | tinggi | sedang | Satu tabel seperti Dtl_Pesanan tapi per nota; nominal terisi dari harga master |
| c. Tempel teks chat WA → AI mengubah jadi baris pesanan | ± | tinggi | besar | Menarik untuk Gen AI, tapi salah baca = data kotor. Simpan sebagai fitur nanti |
| d. Integrasi WhatsApp API | ✗ | tinggi | sangat besar | Berbayar, butuh nomor bisnis. Tidak realistis untuk capstone |
→ **Pilih b**, pertahankan **a** untuk memasukkan riwayat lama sekali di awal.

**H7. Bagaimana stok selalu benar tanpa hitung rak tiap hari?**
| Ide | Catatan |
|---|---|
| a. Hanya hitung rak (sekarang) | Bergantung disiplin, rawan terlewat |
| **b. Stok dihitung dari kejadian: hitungan rak terakhir + produksi selesai − pesanan dikirim; hitung rak tetap dipakai sebagai koreksi** | Rumus sederhana, bisa diaudit, sesuai "satu sumber angka" |
| c. Scan barcode | Butuh alat dan label, di luar cakupan |
→ **Pilih b.** Rumus: `isi_gudang(racikan) = hitungan_rak_terakhir + Σ produksi selesai sesudahnya − Σ pesanan dikirim sesudahnya`. Kalau hitungan rak baru berbeda, selisihnya ditampilkan ("selisih −120, mungkin rusak/terpakai kafe").

**H8. Bagaimana rencana produksi jadi riwayat dan jadwal?**
| Ide | Catatan |
|---|---|
| a. Salin ke WA saja (sekarang di mockup) | Tidak ada jejak |
| **b. Tombol "Simpan jadi rencana" di Hitung produksi → daftar Produksi dengan status Direncanakan → Sedang dibuat → Selesai, tampil di kalender bulan** | Status "Selesai" menambah stok (H7b) |
| c. Gantt per mesin/orang | Terlalu rinci untuk 1 admin; tidak diminta |
→ **Pilih b.**

**H9. Bagaimana nota nyambung ke pesanan tanpa melanggar "sistem invoice sudah ada"?**
| Ide | Catatan |
|---|---|
| a. Tidak ada nota di aplikasi, cukup simpan nomor invoice dari alat lama | Paling aman terhadap batasan klien; sambungan T1 pulih |
| **b. a + tombol "Cetak nota" (halaman siap cetak/PDF dari browser) dan status bayar Belum/Lunas** | Kecil (satu template cetak), menggantikan hilangnya sheet invoice kalau ternyata alat lama juga spreadsheet |
| c. Invoice lengkap: pajak, termin, pengingat otomatis, pembukuan | Masuk wilayah akuntansi, di luar cakupan |
→ **Pilih b, dengan validasi dulu ke klien** (pertanyaan P-baru di 10.7). Kalau alat invoice mereka sudah enak, cukup a.

**H10. Bagaimana data master satu tempat?**
→ Halaman **Daftar** (di Pengaturan): Pemesan (kode, area, jenis mitra/kafe), Racikan & produk kiloan (harga, berat isi), Bahan (nama/kode, digiling atau luar kantong). Resep tetap di sini, hanya admin. No. HP pemesan opsional, tidak pernah dikirim ke AI.

### 10.5 Yang sengaja TIDAK dimasukkan

| Sheet/pekerjaan | Alasan |
|---|---|
| K.A.S (kas), Aset, Beban, Marketing | Pekerjaan pembukuan, bukan perencanaan produksi. Butuh aturan akuntansi; risiko angka salah tinggi |
| R.Gaji dan slip gaji | Data pribadi karyawan; tidak ada kaitan dengan stok |
| Konsinyasi/titipan kafe | Alur berbeda (barang orang lain di kafe) |
| Hutang/piutang penuh | Cukup status bayar per nota (H9b). Rekap piutang = filter "Belum lunas", tanpa modul terpisah |

Semua ini tetap di Excel. Kalau nanti mau digabung, itu proyek lain ("Boja Workspace"), bukan capstone ini.

### 10.6 Alur objek dan status (yang benar-benar dibangun)

```
Pemesan ─┐
Racikan ─┼─> Pesanan (nota) ──[Dikirim]──> mengurangi isi gudang
         │      status: Baru → Dikirim ;  bayar: Belum → Lunas
         │      → sumber Pola pesanan + perkiraan (model membaca tabel ini)
Resep ───┴─> Produksi ──[Selesai]──> menambah isi gudang
                status: Direncanakan → Sedang dibuat → Selesai | Batal
Hitung rak (opname) ──> titik koreksi isi gudang
```

Kasus nyata yang ditangani:
- Kirim sebagian: per baris racikan ada "dikirim" ≤ "dipesan"; nota "Dikirim sebagian" sampai semua baris terpenuhi.
- Batal: pesanan/produksi bisa dibatalkan, tidak dihapus (riwayat tetap utuh untuk model).
- Salah ketik: edit pesanan dengan catatan waktu ubah; angka stok dan pola dihitung ulang otomatis.
- Produksi kurang dari rencana: saat "Selesai" admin isi jumlah jadi sebenarnya (default = rencana).

Tabel database (Postgres), realistis untuk Express + Joi:
`pemesan`, `produk` (racikan & kiloan, harga), `bahan`, `resep_bahan`, `pesanan`, `pesanan_baris`, `produksi`, `produksi_baris`, `hitung_rak`, `hitung_rak_baris`, `pengaturan`, `ai_riwayat`. Total 12 tabel, CRUD biasa, tanpa integrasi pihak ketiga.

### 10.7 Dampak ke menu, checklist, dan risiko

Menu baru (tetap 5 di navigasi utama):
1. **Beranda** (tetap)
2. **Pesanan** (baru: daftar nota + "Pesanan baru" + cetak nota + status kirim/bayar). Menggantikan unggah Excel sebagai jalur utama.
3. **Produksi** (gabungan Hitung produksi + daftar/kalender produksi + riwayat)
4. **Isi gudang** (sekarang angka otomatis; hitung rak = koreksi)
5. **Pola & perkiraan** (gabungan Perkiraan + Pola pesanan, karena keduanya membaca data yang sama)
Pengaturan: Angka dasar, Daftar (pemesan, racikan, bahan, resep), Unggah Excel (riwayat lama), Kualitas model.

Checklist capstone: makin kuat. Fitur utama jadi jelas (catat pesanan, rencana produksi, saran stok), data persisten nyata (bukan hanya unggahan), dan dasbor DS membaca data yang dicatat langsung.

Risiko baru:
- **R8. Kerja dobel selama transisi.** Kalau admin tetap isi Excel juga, data pecah. Mitigasi: unggah Excel sekali untuk riwayat, lalu aplikasi jadi satu-satunya tempat catat; tombol "Unduh Excel" (format sama dengan Dtl_Pesanan) supaya tim lain tetap bisa membuka data.
- **R9. Cakupan membengkak.** 12 tabel + 5 halaman masih wajar, tapi H6c (AI baca chat WA) dan modul kas jangan masuk sebelum inti jalan.
- **R10. Invoice bentrok dengan alat lama.** Validasi dulu (pertanyaan di bawah).

Pertanyaan ke klien (mengubah desain):
- P-baru-1. Invoice sekarang dibuat pakai apa? Kalau sudah enak, aplikasi cukup menyimpan nomornya.
- P-baru-2. Siapa yang mencatat pesanan dari WA: admin sendiri atau pemilik?
- P-baru-3. Apakah pesanan sering dikirim sebagian?
- P-baru-4. Produksi kafe Boja sendiri (±5.000 sachet/bulan) mau dicatat sebagai "pesanan" dari pemesan "Kafe Boja"? Ini sekaligus menutup lubang data di temuan D-kafe.

---

## 11. Tambahan: wawasan bisnis, catatan perubahan, kebiasaan lapangan (16 Des 2026)

### 11.1 JTBD dan HMW

- **J12. Pantau kesehatan usaha.** Saat akhir minggu/bulan, saya (pemilik) ingin tahu omzet, uang yang belum masuk, dan uang yang tertahan di gudang, supaya bisa memutuskan tanpa merekap spreadsheet.
- **J13. Percaya angka.** Saat angka stok/pesanan berubah, saya ingin tahu siapa, kapan, dan kenapa, supaya tidak ada yang "main kotor" dan salah catat bisa ditelusuri.

**H11. Bagaimana insight bisnis terasa berguna, bukan hiasan?** Aturan: setiap kartu = satu angka yang dihitung dari tabel yang ada + satu kalimat pembanding + tautan ke tempat bertindak. Kartu yang dipilih (semua bisa dihitung dengan SQL biasa dari tabel di 10.6):

| Kartu | Rumus | Tindakan |
|---|---|---|
| Omzet bulan ini | Σ nilai nota (tidak batal) per bulan; banding rata-rata 4 bulan sebelumnya | – |
| Belum lunas | Σ nilai nota `bayar = belum`, + tanggal nota tertua | ke Pesanan (saring Belum lunas) |
| Uang tertahan di gudang | Σ isi_gudang × harga; bagian "kelebihan" = stok di atas kebutuhan 1 siklus untuk racikan berstatus Kebanyakan | ke Isi gudang |
| Ketergantungan pemesan | omzet pemesan terbesar ÷ total omzet | ke Wawasan |
| Produksi vs terjual | Σ produksi selesai bulan itu vs Σ sachet dipesan | ke Produksi |

Ditolak: skor kesehatan bisnis, "prediksi omzet tahun depan", grafik dekoratif. Tidak punya data yang cukup atau tidak mengarah ke tindakan.

**H12. Bagaimana mencegah hapus/timpa tapi tetap bisa memperbaiki salah catat?**

| Ide | Catatan |
|---|---|
| a. Kunci semua, tidak bisa diubah | Salah ketik jadi permanen, admin akan menyiasati di luar sistem |
| **b. Tidak ada hapus/timpa; perbaikan lewat Koreksi atau Batalkan dengan alasan wajib; semua masuk tabel catatan yang hanya bisa ditambah** | Dipilih |
| c. Persetujuan pemilik untuk setiap koreksi | Pengguna cuma 1 admin; menambah langkah tanpa ada yang menyetujui. Simpan sebagai opsi kalau nanti ada akun pemilik |

Implementasi (bisa dibangun, tidak ada teknik aneh):
- `pesanan` punya `status_kirim` (baru/dikirim/batal), `status_bayar`, `revisi`. Tidak ada endpoint `DELETE`.
- Koreksi: `PATCH /api/v1/pesanan/:id` wajib `alasan` (Joi `required()`), server menulis baris ke `catatan` berisi nilai sebelum dan sesudah, lalu memperbarui pesanan. Dalam satu transaksi.
- `catatan` (audit log): `id, waktu, bagian, aksi, objek_id, sebelum JSONB, sesudah JSONB, alasan, oleh`. Di Postgres cukup `REVOKE UPDATE, DELETE ON catatan` untuk role aplikasi, atau trigger yang menolak UPDATE/DELETE.
- Nota menyimpan harga saat dicatat (`pesanan_baris.harga`), jadi ubah harga di daftar tidak mengubah nota lama.
- Batas: ini mencegah perubahan diam-diam lewat aplikasi, bukan dari orang yang memegang akses database. Itu wajar untuk skala ini.

**H13. Bagaimana pengguna cepat beradaptasi?** Aplikasi meniru urutan kerja mereka, bukan membuat cara baru:

| Kebiasaan sekarang (notula/Excel) | Di aplikasi |
|---|---|
| Pesanan WA → ketik ke Dtl_Pesanan | Pesanan baru: kolom sama (pemesan, kode, racikan, qty, unit, harga), satu tabel per nota |
| Nomor pesan 3 digit (030), kode pemesan 4 digit | Dipakai apa adanya |
| Kelipatan 500 sachet | Input jumlah naik per 500 |
| Invoice dikirim ke tim gudang | Nota siap cetak/PDF dari pesanan yang sama |
| "Kerjaan hari ini dan besok" | Kartu Hari ini & besok di Beranda |
| Tanya ChatGPT untuk hitung giling | Hitung produksi (rumus) → Simpan jadi rencana |
| Kirim rencana ke WA tim | Tombol Salin untuk WA tim tetap ada |
| Lihat rak | Isi gudang otomatis + hitung rak tiap Senin |
| Rekap pakai spreadsheet | Unduh Excel dengan kolom Dtl_Pesanan tetap tersedia |

Ini juga ada di halaman Cara mencoba sebagai tabel "Dari kebiasaan sekarang ke aplikasi".

### 11.2 Pemetaan checklist capstone (semua quest) → rencana nyata

Tanda: ✅ masuk rencana, ⚠️ masuk dengan catatan, ⏭️ sengaja dilewati.

**Full-stack: main quest**
| Item | Rencana |
|---|---|
| Satu masalah jelas, pengguna spesifik | ✅ Admin Boja Factory: berapa sachet harus diproduksi dan kapan |
| ≥2 fitur utama | ✅ Catat pesanan, saran produksi + hitung bahan, isi gudang otomatis |
| Hasil sesuai input | ✅ Semua angka dihitung ulang dari data |
| Tanda berhasil/gagal/proses | ✅ Toast, pesan salah di form (alasan wajib, stok tidak cukup), spinner unggah, AI gagal |
| Mudah + panduan | ✅ Halaman Cara mencoba + tabel kebiasaan → aplikasi |
| Online + ponsel | ✅ Vercel/Netlify (FE), Render (BE, FastAPI), Neon (DB); tata letak HP sudah ada |

**Full-stack: side quest**
| Item | Rencana |
|---|---|
| FE/BE terpisah, Vite, Express `/api/v1`, CSS framework, Axios | ✅ React + Vite + Tailwind/shadcn, Express + Joi, Axios |
| Data persisten | ✅ 12 tabel + `catatan` |
| Gen AI lewat backend | ✅ Express → FastAPI → API Gemini/OpenAI; kunci API hanya di server |
| Hasil DS tampil di fitur | ✅ Perkiraan → Perlu dibuat, Wawasan |
| Riwayat Gen AI di DB | ✅ `ai_riwayat` (pertanyaan, intent, jawaban, sumber, waktu) |
| Joi, penanganan gagal | ✅ Semua POST/PATCH divalidasi; error dengan pesan Indonesia |
| Mockup sebelum pengembangan, responsif | ✅ Mockup ini |
| Git/GitHub, kontrak API, deploy free tier | ✅ OpenAPI ditulis dulu di repo, disepakati 3 tim |

**Gen AI**
| Item | Rencana |
|---|---|
| Masalah model di README | ✅ Penggolong pertanyaan admin agar Tanya AI menjawab lewat alur yang benar |
| Model dari data tim DS + preprocessing | ✅ Data: kumpulan pertanyaan admin (contoh dari notula + dibuat tim, **diberi label "buatan"**), preprocessing: lowercase, normalisasi singkatan ("brp", "stok"), stopword ringan, TF-IDF / tokenisasi |
| Fitur generatif API proprietary | ✅ Tanya AI menjelaskan angka |
| Bandingkan ≥2 model, metrik sama | ✅ TF-IDF + LogReg vs IndoBERT kecil (atau TF-IDF + SVM bila GPU terbatas), F1 makro |
| FastAPI serving | ✅ `/classify`, `/ask`, `/forecast` |
| Keseimbangan kelas | ✅ Cek distribusi; kalau timpang, class_weight atau tambah contoh |
| Tingkatkan kinerja | ✅ Penyetelan C/ngram; augmentasi parafrase sederhana |
| Uji data uji tersisih | ✅ Split stratified 80/20 sebelum augmentasi (cegah bocor) |
| **Intent ≥4 + routing** | ✅ 4 intent → 4 alur: **Data & angka** (perkiraan/stok/pesanan) → query DB + LLM merangkum; **Cara & SOP** (cara pakai, alur produksi) → RAG; **Masalah/keluhan** (mis. "mesin giling rusak") → dicatat ke Catatan + notifikasi pemilik; **Di luar konteks** → tolak sopan |
| **RAG** | ✅ Dokumen: panduan aplikasi, SOP produksi & penyimpanan (dari notula/kunjungan), penjelasan rumus. Embedding (mis. `text-embedding-004` / multilingual-e5-small) + ChromaDB. Resep **tidak** dimasukkan ke RAG |
| Prompt terstruktur | ✅ Template + few-shot gaya bahasa admin; jawaban wajib menyebut sumber angka |
| Tolak di luar konteks, uji ≥10 | ✅ Daftar 10+ pertanyaan uji di README |
| Kontrak API, input tidak valid, kuota habis | ✅ Kode error `AI_QUOTA`, `AI_TIMEOUT`, `INVALID_INPUT`; tampil seperti mockup |
| Swagger/OpenAPI | ✅ FastAPI bawaan `/docs` |
| Kanal Telegram/WhatsApp | ⚠️ Opsional di akhir: bot Telegram yang mengirim "Hari ini & besok" tiap pagi dan menerima pertanyaan ke `/ask`. Gratis dan sederhana. WhatsApp Cloud API ⏭️ kecuali waktu tersisa |
| Model tambahan (mis. sentimen) | ⏭️ Tidak ada data ulasan pelanggan. Diganti: intent + forecasting sudah 2 model berbeda. Jika juri mewajibkan, pilihan realistis = deteksi "pesanan tidak biasa" (anomali jumlah per nota) dari data pesanan |
| SLM lokal | ⏭️ Server gratis tidak kuat; disebut sebagai keterbatasan |

**Data Science**
| Item | Rencana |
|---|---|
| Masalah + pertanyaan bisnis | ✅ Contoh: Racikan apa yang paling naik? Seberapa tergantung pada satu pemesan? Berapa sering pemesan utama pesan? Ritme produksi berapa kali sebulan yang aman dari batas simpan? |
| Wrangling | ✅ Normalisasi nama racikan ("Racikan Utama Saga" → Saga), buang baris non-racikan (Apron/Celemek), gabung unit Pcs/Kg, perbaiki kolom Invoice `#N/A` |
| Analisis + temuan + rekomendasi | ✅ Notebook + halaman Wawasan |
| Data untuk tim lain + kamus data | ✅ CSV bersih + `data_dictionary.md` |
| Cek ketepatan | ✅ Total per bulan dicocokkan ke spreadsheet asli |
| Dasbor interaktif, indikator, filter, unggah | ✅ Halaman Wawasan di web (bukan Streamlit terpisah) + unggah Excel |
| Data primer | ✅ Dtl_Pesanan asli; data dummy diberi label + cara pembuatannya |
| Integrasi dasbor & prediksi ke web | ✅ |
| Model forecasting + feature engineering + perbandingan | ✅ Rata-rata 3 bulan vs Holt vs regresi mingguan (fitur: lag, jarak sejak pesanan terakhir pemesan utama, bulan); MAE/WAPE pada Okt–Nov tersisih. **Keterbatasan jujur**: data baru ±6 bulan, 30-an nota |

### 11.3 Yang ditambahkan ke mockup (versi 4)

- Menu utama: Beranda, **Pesanan**, **Produksi**, Isi gudang, **Wawasan**. Ikon daftar di kanan atas: **Catatan perubahan**.
- Pesanan: daftar nota, saring Belum dikirim/Belum lunas/Batal, Pesanan baru (salah kosong → pesan salah), nota siap cetak, Tandai dikirim (ditolak kalau isi gudang kurang), Tandai lunas, Koreksi (alasan wajib), Batalkan (alasan wajib).
- Produksi: kalender bulanan (hari produksi, pesanan masuk, kemungkinan pesan, libur), daftar produksi dengan status, Mulai dibuat → Tandai selesai (isi jumlah jadi; beda dari rencana wajib alasan) → isi gudang bertambah.
- Hitung produksi: tombol Simpan jadi rencana; "Perlu dibuat" memperhitungkan produksi yang sedang berjalan (status "Sudah direncanakan").
- Isi gudang: angka dari catatan; hitung rak = koreksi dengan selisih tercatat.
- Beranda: kartu Hari ini & besok.
- Wawasan: 5 kartu wawasan bisnis di atas pola pesanan.
- Pengaturan: tab Daftar pemesan & produk.
- Cara mencoba: tabel kebiasaan → aplikasi, tugas T7–T8.

## 12. Audit v4 dan perubahan v5

### Temuan audit v4
- U1 (tinggi): rekomendasi produksi tenggelam. Pertanyaan klien "pekan ini produksi X, idealnya nyetok berapa" baru terjawab setelah masuk Hitung.
- U2 (tinggi): navigasi membingungkan setelah nota, jadwal, catatan ditambah. Halaman sejenis (Hitung vs Produksi, Laporan vs Perkiraan) terpisah tanpa penghubung.
- U3 (sedang): produk dan resep di dua tab berbeda, padahal admin mengisinya bersamaan.
- U4 (sedang): tanggal mulai produksi berupa input mentah, tidak terbaca seperti cara orang menyebut hari.
- U5 (sedang): pengiriman hanya status, tanpa ekspedisi atau resi.
- U6 (rendah): Beranda tanpa jalan pintas ke tugas harian.

### Perubahan v5 (file mockup/index-v5.html, v4 tetap di index-v4.html)
- Beranda: judul berisi jawaban ("Pekan ini, buat N sachet"), tabel "Stok ideal pekan ini" per racikan (laku/pekan, di gudang, stok ideal, buat, kenapa), 4 shortcut: catat pesanan, rencana produksi, kirim, hitung rak.
- Sub-tab penghubung: Produksi = Rencana baru | Jadwal & riwayat; Laporan = Kondisi bisnis & pola | Perkiraan per racikan.
- Hitung: tiap racikan diberi baris "Stok ideal ±X · di gudang Y · saran buat Z".
- Tanggal mulai: tombol berteks "Kamis, 17 Desember 2026 (besok)", membuka date picker bawaan; chip Besok, Lusa, Senin depan.
- Pengaturan > Produk & resep: daftar produk, harga, dan resep di satu layar.
- Kirim: pilih ekspedisi, resi wajib kecuali "Diantar sendiri", cek isi gudang. Status "Dalam perjalanan" lalu "Sampai"; tombol Lacak.
- Copy: kalimat pendek, tanpa salam, tanpa em dash.

### Catatan implementasi pengiriman
- Lacak resi lewat API agregator cek resi (berbayar per request, ada kuota uji). Sifatnya opsional: bila API tidak dipakai, admin menandai "Sampai" manual. Data yang dikirim ke API hanya nomor resi dan kode kurir.

## 13. Masukan v5 dan perubahan v6 (index-v6.html)

Masukan: v5 terlalu ramai, hierarki tidak jelas, status pintasan tidak jelas, nav kehilangan tanda aktif di Rencana baru, tombol Rencana baru dobel, date picker tidak bisa ditekan, Kemungkinan pesan tidak bisa ditindaklanjuti, pesanan baru selalu "dari chat WA", tidak ada filter transaksi, grafik tanpa keterangan saat disorot, wawasan tidak perlu bisa diklik.

Perubahan:
- Beranda: satu jawaban ("Pekan ini, buat N sachet"), dua tombol (Jadikan rencana produksi, Catat pesanan). Tabel diganti daftar "Yang perlu dibuat"; racikan lain dilipat.
- Jadikan rencana: satu klik membuka ringkasan saran + tanggal mulai, lalu Simpan. Tidak perlu mengetik jumlah satu per satu.
- Pintasan jadi kartu status: jumlah nota belum dikirim, belum lunas, hari sejak hitung rak. Garis emas = perlu ditindak, hijau = beres.
- Kemungkinan pesan bisa diklik: perbandingan pesanan terakhir dengan isi gudang, lalu Catat pesanan (terisi seperti terakhir), Salin pesan WA, atau masuk saran produksi.
- Produksi: sub-tab "Saran produksi" | "Jadwal & riwayat", nav Produksi tetap aktif di keduanya, tombol dobel dihapus. Tombol Sinkron ke Google Calendar (mockup).
- Tanggal mulai: teks panjang + input tanggal bawaan yang terlihat (showPicker diblokir di iframe).
- Catat pesanan: barang ditambah per baris, pilihan "Pesan lewat" (Chat WA, Telepon, Datang langsung, Marketplace, Lainnya).
- Pesanan: saring per bulan, per pemesan, dan keadaan; judul kartu menampilkan jumlah nota dan total nilai.
- Grafik: keterangan muncul saat batang atau titik disorot.
- Wawasan bisnis: kartu biasa, tidak bisa diklik.

Integrasi (opsional, di luar mockup):
- Cek resi: API agregator, hanya nomor resi + kode kurir yang dikirim. Cadangan: tandai manual.
- Google Calendar: tulis satu arah dari aplikasi ke kalender tim lewat Google Calendar API (OAuth akun pabrik). Kalender di aplikasi tetap sumber utama.

## 14. Audit mendalam v6 (revisi 2, menunggu persetujuan)

Bagian ini hanya berisi temuan dan usulan arah. Mockup belum diubah.

**Cara audit**
- Membandingkan dengan versi awal (tangkapan Beranda, Hitung produksi, Pola pesanan sebelum ada nota).
- Menjalankan setiap tugas harian di v6 dan menghitung langkahnya.
- Menguji data lewat skrip: angka antar halaman, salah input, koreksi, batal.
- Menghitung isi tiap halaman: jumlah kata, tombol, kotak keterangan, chip.
- Memeriksa CSS untuk ukuran HP.
- Memakai kerangka ux-mockup-generator tahap 4, design-critique, dan unslop.

**Yang belum dicek:** tampilan HP belum dilihat langsung di layar, temuan HP disimpulkan dari CSS.

Tingkat: **Kritis** = admin salah ambil keputusan, buntu, atau data rusak. **Sedang** = lambat atau membingungkan. **Kecil** = kerapian.

### 14.1 Kenapa versi awal terasa lebih enak (dipertahankan)
1. Satu header, lalu kartu "Perlu dibuat" dengan tombol aksi di pojok kartu. Urutan bacanya jelas: masalah, lalu tindakan.
2. Tiap racikan punya **tanggal mulai paling lambat** sendiri ("Mulai paling lambat Kam, 17 Des"), di samping angka besar. Di v6 tanggal ini hilang dan diganti satu tanggal saja di header.
3. Racikan Kebanyakan diberi kotak peringatan sendiri, dan daftar Aman tetap terlihat. Di v6 keduanya dilipat jadi "6 racikan lain".
4. Kemungkinan pesan menyebut pesanan terakhir dan racikan yang paling sering dipesan ("paling banyak Original & Areca Lanang"). Di v6 informasi ini hilang.
5. Saringan di Pola pesanan berupa satu kartu berlabel (Bulan, Pemesan, Jenis) dengan tinggi kontrol yang sama. Pola ini seharusnya dipakai juga di Pesanan.
6. Kartu perkiraan total ("±24.000 sachet, 10 racikan, dari 5 bulan data") dengan panah ke halaman Perkiraan.

Kekurangan versi awal hanya soal fitur: belum ada pesanan, nota, kiriman, kalender, catatan perubahan, dan saringan transaksi. Struktur layarnya tidak bermasalah.

### 14.2 Logika dan data (paling mendesak, membuat mockup terasa tidak realistis)
| Kode | Temuan | Tingkat | Bukti dari uji |
|---|---|---|---|
| D1 | Saran produksi menganggap semua isi gudang bebas dipakai, padahal sebagian sudah milik pesanan yang belum dikirim. | Kritis | Pesanan No. 031 butuh Original 1.000, gudang 800, tapi saran tetap menghitung dari 800 |
| D2 | Saran tidak memperhitungkan kemungkinan pesan terdekat. | Kritis | Jambi kemungkinan pesan besok (pesanan terakhirnya Original 1.000, Jahe Susu 500, Raga Prima 500). Produksi baru selesai Senin 21 Des. Setelah No. 031 dan Jambi, Original −1.200, Jahe Susu −100, Raga Prima −200 |
| D3 | Beranda menyuruh "Kirim pesanan No. 031", padahal begitu ditekan muncul "Isi gudang belum cukup". Tugas di Beranda pasti gagal. | Kritis | Hari ini & besok vs laci Kirim |
| D4 | Hitungan berbasis rata-rata per hari ("cukup ±5 hari"), padahal sachet keluar bergumpal 2.000–6.500 per nota. Yang menentukan kapan stok habis adalah pesanan mitra berikutnya, bukan hari. Ini inti permintaan klien: "idealnya nyetok berapa, biar bisa pas". | Kritis | Rumus `plan()` memakai fc/30 |
| D5 | Raga Prima tidak diberi saran apa pun karena datanya baru 1 bulan, padahal isi gudang 300 dan mitra besar biasa pesan 500. | Kritis | Status "Belum bisa diperkirakan" |
| D6 | Nota yang sudah sampai dan lunas bisa dikoreksi jumlahnya. Isi gudang tidak ikut berubah, dan nilai nota lunas ikut berubah. | Kritis | No. 029 dikoreksi Original jadi 3.000, isi gudang tetap 800, status tetap Lunas |
| D7 | Tidak bisa tandai lunas sebelum dikirim. Tidak ada bayar sebagian atau DP, dan tidak ada tanggal serta cara bayar. | Kritis | Tombol Tandai lunas baru muncul setelah dikirim |
| D8 | Tidak bisa kirim sebagian. Kalau satu racikan kurang, seluruh nota tertahan. | Sedang | Laci Kirim hanya menolak |
| D9 | Stok ideal Original tertulis ±3.100 di baris dan ±3.135 di Kenapa. Satuannya bergonta-ganti: per pekan, per hari, per 30 hari, hari cukup. | Sedang | Beranda vs Kenapa |
| D10 | Pesanan menulis Rp 428 jt, Laporan menulis Rp 374,4 jt untuk 31 nota yang sama. Laporan hanya menghitung sachet, tapi tidak memberi label. | Kritis | Uji: nilai sachet saja = Rp 374,4 jt |
| D11 | Pemesan yang pesannya belum teratur hilang dari Kemungkinan pesan, termasuk yang per notanya paling besar (Pekanbaru ±4.750, Medan 6.150). | Sedang | Next = kosong untuk "Belum teratur" |
| D12 | Tanggal pesan bisa diisi tanggal yang belum terjadi. Jumlah minus tidak tersimpan tapi juga tidak diberi pesan salah. | Sedang | Uji form pesanan |
| D13 | Catatan perubahan selalu menulis "Oleh: Admin". Tidak ada nama orang atau peran (admin, pemilik). Tujuan anti-main-kotor jadi lemah karena tidak terlihat siapa yang mengubah. | Kritis | Kolom Oleh |
| D14 | Pemilik dan admin melihat menu yang sama. Belum jelas siapa yang boleh mengubah harga, resep, dan angka dasar. | Sedang | Pengaturan terbuka untuk semua |

### 14.3 Uji tugas harian (langkah dihitung di v6)
| Tugas | Langkah sekarang | Hambatan |
|---|---|---|
| Catat pesanan mitra (biasanya 9 barang, contoh Jambi dan Batam 1) | Catat pesanan, pilih pemesan, lalu untuk setiap barang: Tambah barang, pilih dari 16 pilihan, ketik jumlah. Total ±27 aksi | Baris pertama otomatis "Raga Prima". Di v4 cukup 9 ketikan di tabel semua produk. Tidak ada "isi seperti pesanan terakhir" kecuali lewat Kemungkinan pesan. Isi gudang tidak dicek saat mencatat, jadi admin bisa menjanjikan barang yang belum ada |
| Kirim pesanan | Pesanan, Kirim, pilih ekspedisi, ketik resi, Simpan | Kalau kurang, hanya ditolak. Tidak ada kirim sebagian, tidak ada tautan ke saran produksi |
| Tagih pembayaran | Pesanan, saring Belum lunas, Tandai lunas | Tidak ada nominal, tanggal, cara bayar, atau bayar sebagian. Tidak ada salinan pesan tagihan untuk WA |
| Buat rencana produksi | Beranda, Jadikan rencana, pilih tanggal, Simpan (4 langkah, bagus) | Saran salah karena D1, D2, D4. Ada tiga tampilan saran (Beranda, laci, halaman Saran) dengan isi yang berbeda |
| Jalankan produksi | Produksi, Mulai dibuat, Tandai selesai, isi jumlah jadi | Baris produksi memakai kode (PR-2612-1), tidak menyebut isinya |
| Hitung rak | Isi gudang, ketik 11 angka, alasan, Simpan | Tidak ada "sama dengan catatan" per baris. Satu kolom alasan untuk semua selisih. Bubuk kiloan tidak bisa dihitung |
| Tindak lanjut kemungkinan pesan | Beranda: bisa diklik | Kalender dan tabel pola di Laporan tidak bisa diklik untuk hal yang sama |
| Cari nota lama | Pesanan, saring bulan, pemesan, keadaan | Tidak ada kotak cari nomor nota. Saringan berantakan (P3) |
| Lihat kondisi bisnis | Laporan | 10 blok dalam satu halaman tanpa yang paling utama (L1) |

### 14.4 Beranda
| Kode | Temuan | Tingkat |
|---|---|---|
| B1 | Pintasan kehilangan kata kerja. Angka menempel ke teks ("1nota belum dikirim"), dan kalau sudah beres diganti centang sehingga terlihat mati. Di v5 sebaliknya: aksi tanpa keadaan. | Kritis |
| B2 | Saran dan tombolnya ditaruh di header hijau yang terbaca sebagai hiasan. Tidak ada satu pun tombol primer di halaman (dihitung: 0). | Kritis |
| B3 | Tanggal mulai per racikan hilang (14.1 butir 2). | Kritis |
| B4 | Satu fakta muncul dua atau tiga kali (No. 031, Jambi besok, total 6.000). | Sedang |
| B5 | Kotak Kenapa terlalu padat: 4 poin, lipatan rumus bergaris emas, kode mono, tombol AI. Angka 2.500 melayang di tengah kanan, "Tutup" berupa tautan. | Sedang |
| B6 | Tanda "±" muncul 14 kali di Beranda, termasuk di angka hasil rumus. Semua angka jadi terasa tebakan. | Sedang |
| B7 | Kebanyakan dan Aman dilipat, padahal Kebanyakan perlu dikirim lebih dulu. | Sedang |
| B8 | Kemungkinan pesan kehilangan racikan yang biasa dipesan, dan tidak membandingkannya dengan isi gudang di tampilan utama. | Sedang |
| B9 | Konten mulai di y≈396 px di layar 1440×1000. Header memakan ±40% layar pertama. | Sedang |

### 14.5 Navigasi dan susunan informasi
| Kode | Temuan | Tingkat |
|---|---|---|
| N1 | Satu hal punya banyak nama (tabel 14.14). | Kritis |
| N2 | Ada dua jalan ke halaman yang sama: sidebar masih punya Perkiraan dan Hitung produksi, padahal keduanya sudah jadi sub-tab. | Kritis |
| N3 | Sidebar (10 item), nav atas (5), dan nav bawah HP (5) isinya berbeda. | Sedang |
| N4 | Empat ikon header tanpa label (bantuan, tema, daftar, gerigi). Ikon daftar untuk Catatan perubahan tidak bisa ditebak. | Sedang |
| N5 | Halaman Produksi buntu: menyuruh "buat dari saran" tapi tidak ada tombolnya. | Kritis |
| N6 | Ritme produksi ada di Laporan, padahal dipakai untuk keputusan produksi. Perkiraan ada di Laporan, padahal dipakai untuk saran. Data untuk satu keputusan tersebar di tiga halaman. | Sedang |
| N7 | Pesanan dibuka dari Beranda tidak menunjukkan saringan apa yang sedang aktif. Dari pintasan Kirim, saringan Belum dikirim menyala diam-diam. | Kecil |

### 14.6 Pesanan
| Kode | Temuan | Tingkat |
|---|---|---|
| P1 | "31 nota · Rp 428 jt" dijadikan judul kartu. | Sedang |
| P2 | Saringan campur aduk: dua dropdown bawaan, satu tombol segmen, satu tombol hapus saringan dalam satu baris yang membungkus. Tinggi dan gayanya berbeda, tanpa label. Versi awal sudah punya pola yang rapi (14.1 butir 5). | Kritis |
| P3 | Halaman berisi 41 tombol dan 62 chip untuk 31 baris. Tiap baris punya 1–3 tombol yang lebarnya berbeda, jadi tombol utama berpindah-pindah. | Sedang |
| P4 | Tabel 8 kolom. Di HP tabel bergeser ke samping, jadi tombol aksi tersembunyi di kanan (disimpulkan dari CSS). | Sedang |
| P5 | Tombol "Unduh Excel" memakai ikon unggah. Impor dan ekspor hanya untuk pesanan, dan letaknya terpisah. | Sedang |
| P6 | Tidak ada kotak cari nomor nota atau nama pemesan. | Sedang |
| P7 | Tabel tidak menunjukkan umur piutang (berapa hari belum lunas). Admin harus membuka nota satu per satu. | Sedang |
| P8 | Form punya tiga label untuk satu hal: "Catat pesanan", eyebrow "Pesanan baru", tombol "Simpan pesanan". | Kecil |

### 14.7 Produksi dan kalender
| Kode | Temuan | Tingkat |
|---|---|---|
| K1 | Isi kalender (kemungkinan pesan, nota, produksi) tidak bisa diklik. | Kritis |
| K2 | Label produksi berupa potongan kode ("12-1 selesai"), berulang 5 hari berturut-turut. | Sedang |
| K3 | Keterangan warna ditulis sebagai kalimat, dan warna menjadi satu-satunya pembeda. | Kecil |
| K4 | Sinkron Google Calendar tanpa keterangan arah sinkron dan kalender mana yang dipakai. | Kecil |
| K5 | Daftar produksi tidak menunjukkan nota mana yang menunggu produksi itu. | Sedang |

### 14.8 Halaman Saran produksi
| Kode | Temuan | Tingkat |
|---|---|---|
| S1 | Tanggal mulai punya tiga kontrol untuk satu nilai (teks panjang, input 17/12/2026, chip cepat). | Sedang |
| S2 | Kolom kanan berisi 4 kotak keterangan dengan warna berbeda. Semuanya terlihat sama penting. | Sedang |
| S3 | Racikan bisa diganti per baris lewat dropdown 11 pilihan, padahal yang biasanya diubah hanya jumlah. "Isi ulang dari saran" tidak jelas maksudnya. | Kecil |
| S4 | Halaman sepanjang 1.850 px. Daftar bahan 11 baris mendorong jadwal ke bawah di HP. | Kecil |

### 14.9 Isi gudang
| Kode | Temuan | Tingkat |
|---|---|---|
| G1 | Judulnya "Isi gudang dihitung dari catatan", tapi isi halamannya formulir hitung rak. Dua tujuan berbeda (melihat dan mencocokkan) jadi satu. | Sedang |
| G2 | Kolom hasil hitung kosong semua, tanpa tombol "sama" per baris. Admin harus mengetik ulang 11 angka. | Sedang |
| G3 | Satu kolom alasan untuk semua selisih. Kalau tiga racikan beda, alasannya tercampur. | Sedang |
| G4 | Sachet yang sudah milik pesanan belum dikirim tidak dipisahkan dari sachet bebas (sama dengan D1). | Kritis |

### 14.10 Laporan dan Perkiraan
| Kode | Temuan | Tingkat |
|---|---|---|
| L1 | Satu halaman berisi saringan, 4 angka, 5 kartu kondisi bisnis, 2 grafik, tabel pola, Temuan, racikan terbanyak, dan tabel ritme. Panjang 1.869 px dan tidak ada yang paling utama. | Sedang |
| L2 | Rentang tanggal rusak: "Jul–Sab, 12 Des". | Kecil |
| L3 | Perkiraan memakai simbol teks ● ▲ ▼ dan "±" 21 kali. | Kecil |
| L4 | Kartu kondisi bisnis menghitung "Uang tertahan di gudang" dari harga jual, bukan modal. Angkanya terlihat lebih besar dari kenyataan. | Sedang |

### 14.11 Pengaturan dan data
| Kode | Temuan | Tingkat |
|---|---|---|
| A1 | Impor hanya untuk pesanan. Ekspor hanya di Pesanan. Isi gudang, produksi, produk dan harga, serta pemesan tidak bisa diimpor atau diekspor. | Sedang |
| A2 | Sepuluh tombol hanya menampilkan pesan mockup (Tambah produk, Tambah pemesan, Simpan harga, Simpan resep, dan lainnya). Alurnya belum dirancang. | Sedang |
| A3 | Tab "Kualitas perkiraan" ditujukan untuk orang data, bukan untuk admin. | Kecil |

### 14.12 Tanya AI dan Cara mencoba
| Kode | Temuan | Tingkat |
|---|---|---|
| C1 | Panduan Cara mencoba sudah basi. Tombol "Hitung bahan & jadwal" sudah tidak ada. "Simpan hitungan", "Pola pesanan", "Pesanan baru", dan "Hitung produksi" sudah berganti nama. Nomor T6 tidak ada. | Kritis untuk uji klien |
| C2 | Belum ada tugas uji untuk kirim dan resi, saringan, kemungkinan pesan, dan koreksi nota. | Sedang |
| C3 | Pertanyaan contoh Tanya AI tidak memakai fitur baru (pesanan, kiriman, piutang). | Kecil |

### 14.13 Copy (unslop)
- Hampir setiap kartu punya kalimat penjelas kedua. Beranda 3, Laporan 5. Usulan: subjudul hanya kalau mengubah keputusan.
- Rumus ditulis di kalimat utama ("Angka di bawah = hitung rak terakhir + …"). Usulan: pindah ke "Cara hitung" yang dilipat.
- Kalimat membela diri "bukan tebakan AI" diulang. Usulan: hapus.
- Catatan mockup bocor ke tampilan produk ("Di aplikasi asli…", "Nama asli disamarkan", label "contoh"). Usulan: pindah ke Cara mencoba.
- Ragam bahasanya bercampur ("jangan dulu", "nunggu", "Kira-kira", "biasanya meleset"). Usulan: bahasa kerja yang santun dan konsisten.
- Label pendek diakhiri titik. Usulan: label tanpa titik, paragraf tetap bertitik.
- Tanda "±" dipakai di angka pasti. Usulan: "±" hanya untuk perkiraan.

### 14.14 Diksi: satu konsep, satu kata
| Konsep | Yang muncul sekarang | Usulan |
|---|---|---|
| Halaman analisis | Laporan, Wawasan, Wawasan bisnis, Kondisi bisnis & pola, Pola pesanan | **Laporan**. Kartunya "Kondisi bisnis" dan "Pola pemesan" |
| Saran jumlah | Rekomendasi, saran buat, Perlu dibuat, Yang perlu dibuat, Hitung produksi, Rencana baru, Saran produksi | **Saran produksi**. Keadaan racikan tetap "Perlu dibuat" |
| Produksi terjadwal | Rencana, Jadwal, PR-2612-1 | **Rencana produksi**, dengan nama "Produksi 17 Des" |
| Data pesanan | Pesanan, nota, transaksi | **Pesanan**. "Nota" hanya untuk dokumen cetak |
| Stok sachet jadi | Isi gudang, gudang, Di gudang, stok | **Isi gudang**. Bagian yang sudah milik pesanan disebut "sudah dipesan" |
| Penanda | Keadaan, status | **Keadaan** |
| Membuat pesanan | Catat pesanan, Pesanan baru, Simpan pesanan | **Catat pesanan**, tombolnya "Simpan" |
| Kecepatan laku | per pekan, per hari, per 30 hari | **per pekan**. 30 hari hanya untuk perkiraan |

### 14.15 Tampilan (dicatat sekarang, dikerjakan di tahap UI)
- Header gradasi hijau tinggi di setiap halaman.
- Lima warna keadaan dan lima warna kotak keterangan.
- Angka mono hijau di tengah teks biasa.
- Garis fokus emas tebal di elemen lipatan.
- Di HP: 39 kontrol di Pesanan lebih pendek dari 36 px, dan kalender 7 kolom berisi label teks (disimpulkan dari CSS, belum dilihat di layar).

### 14.16 Usulan arah (urut prioritas, untuk disetujui)
**P0 · Logika yang membuat saran realistis**
1. **Isi gudang dipecah jadi dua.** "Di rak" dan "sudah dipesan" (pesanan belum dikirim). Saran dihitung dari yang bebas.
2. **Saran = cukup untuk pesanan yang sudah masuk + kemungkinan pesan sampai produksi berikutnya selesai + cadangan.** Hasilnya dibatasi umur simpan. Di Kenapa, tampilkan sebagai urutan kejadian, misalnya: "17 Des Jambi ±1.000 Original → 21 Des produksi selesai → 28 Des Batam 1 ±1.500".
3. **Racikan dengan data kurang tetap diberi saran minimum** dari ukuran pesanan biasa mitra, dengan label "data masih sedikit".
4. **Pintasan Kirim hanya menghitung pesanan yang bisa dikirim.** Pesanan yang kurang stok tampil sebagai "menunggu produksi", lengkap dengan tanggal produksinya.
5. **Nota yang sudah dikirim atau lunas tidak bisa diubah jumlahnya.** Perubahan dilakukan lewat nota retur atau nota tambahan. Pembayaran dicatat sebagai baris tersendiri: tanggal, nominal, dan cara bayar, dengan dukungan DP atau bayar sebagian, dan bisa sebelum kirim. Kirim sebagian diperbolehkan.
6. **Catatan perubahan menyimpan nama orang dan perannya.** Perannya admin dan pemilik. Harga, resep, dan angka dasar hanya bisa diubah pemilik.

**P1 · Susunan (kembali ke pola versi awal, fitur baru diselipkan)**

7. **Header hanya berisi judul halaman dan satu baris keadaan.**
8. **Beranda:**
   - (a) Pintasan dengan kata kerja dan keadaan: Catat pesanan · Kirim (1 siap, 1 menunggu produksi) · Tagih (3, tertua 25 hari) · Hitung rak (2 hari lalu).
   - (b) Kartu "Saran produksi pekan ini" ala versi awal: tanggal mulai per racikan, angka besar, Kenapa. Tombol primer "Jadikan rencana produksi" ada di pojok kartu.
   - (c) Kotak peringatan Kebanyakan dan daftar Aman tetap terlihat.
   - (d) Kemungkinan pesan dengan racikan yang biasa dipesan dan tanda cukup/kurang, bisa diklik.
   - (e) Kartu perkiraan total dengan panah ke Laporan.
   - Kartu "Hari ini & besok" dihapus karena isinya sudah ada di (a) dan (d).
9. **Nav lima item yang sama** di sidebar, atas, dan bawah HP: Beranda, Pesanan, Produksi, Isi gudang, Laporan. Catatan perubahan, Pengaturan, dan Cara mencoba masuk satu menu "Lainnya" yang berlabel.
10. **Produksi berisi tiga sub-tab:** Saran produksi (termasuk ritme) | Jadwal | Riwayat. Isi kalender bisa diklik. Label produksi berupa "Produksi 6.000 sachet".
11. **Pesanan:**
    - Kartu saringan berlabel ala versi awal: Cari, Bulan, Pemesan, Keadaan.
    - Tiga angka kecil di atasnya: Belum dikirim, Belum lunas (Rp, tertua), Bulan ini.
    - Satu tombol aksi per baris.
    - Di HP tampil sebagai daftar kartu, bukan tabel.
    - Form pesanan: tabel semua produk ala v4 + tombol "Isi seperti pesanan terakhir", baris yang kosong disembunyikan setelah disimpan, dan cek isi gudang langsung di form.
12. **Isi gudang:** kolom Di rak, Sudah dipesan, Bebas. Hitung rak per baris dengan tombol "sama" dan alasan per baris.
13. **Laporan:** urutannya Kondisi bisnis, lalu satu grafik utama, lalu Pola pemesan, lalu Perkiraan per racikan. Semua angka yang disaring diberi label saringannya. "Uang tertahan" dihitung dari modal kalau datanya ada, atau labelnya diganti "nilai jual".
14. **Pengaturan > Data:** impor dan ekspor per data (pesanan, hitung rak, produksi, produk & harga, pemesan). Templat, pratinjau, impor hanya menambah, dan tercatat.

**P2 · Copy dan panduan uji**

15. Sapu copy dengan 14.13 dan 14.14.
16. Tulis ulang Cara mencoba sesuai alur baru, ditambah tugas kirim, tagih, saringan, dan kemungkinan pesan.

**P3 · Tampilan**

17. Kerjakan 14.15 setelah P0–P2 disetujui di mockup.

**Yang perlu ditanyakan ke klien sebelum P0**
- Apakah mitra biasa bayar di muka, DP, atau setelah barang sampai?
- Apakah pernah kirim sebagian?
- Siapa saja yang akan memakai aplikasi, dan apakah pemilik ikut mengisi?
- Apakah ada data harga modal per sachet?

### 14.17 Tampilan, spacing, dan letak informasi (prioritas sekarang)
Atas permintaan klien, urutan kerja diubah: **tampilan dan susunan dulu, logika (14.2, P0) di akhir.**

**Form Catat pesanan (laci)**
| Kode | Temuan | Bukti |
|---|---|---|
| V1 | Bagian form tidak dipisah. Pemesan, Barang, Total, dan tombol Simpan menempel tanpa garis atau jarak antar kelompok. Jarak di dalam kelompok sama dengan jarak antar kelompok (12–16 px semua). | Tangkapan layar laci |
| V2 | Tombol "Tambah barang" melayang: tidak sejajar dengan kolom input, tidak ada garis tepi, dan jaraknya ke Total terlalu lebar. | Tangkapan layar |
| V3 | Kolom barang terpotong ("Raga Prima · Rp 3.5…") karena harga dijejalkan ke dalam pilihan. Kolom jumlah tidak punya satuan. | Tangkapan layar |
| V4 | Total menampilkan "–" di pinggir kanan, jauh dari labelnya, tanpa garis pemisah di atasnya. Tidak ada rincian per baris (jumlah × harga). | Tangkapan layar |
| V5 | Ada 3 tinggi input (38, 39, 40 px) dan 2 tinggi tombol (34, 40 px). Input bersudut 10 px, tombol berbentuk pil. | Diukur |
| V6 | Judul laci 30 px dengan eyebrow "Pesanan baru" di atas "Catat pesanan", jadi dua judul untuk satu hal. Di satu laci ada 6–7 ukuran huruf. | Diukur |
| V7 | Tombol Simpan rata kanan, tapi di laci lain rata kiri (Kirim, Selesai, Batal). Posisi tombol utama berpindah-pindah. | Semua laci |
| V8 | Tombol di laci Kemungkinan pesan tingginya 61 px karena labelnya patah dua baris. | Diukur |

**Saringan Pesanan**
| Kode | Temuan |
|---|---|
| V9 | Dua dropdown bawaan berdampingan dengan kapsul segmen hijau. Bentuknya berbeda, tingginya berbeda, dan tidak ada label. Tombol segmen aktif berwarna hijau pekat, padahal itu hanya saringan, bukan aksi. |
| V10 | Saringan duduk di bawah judul + subjudul + ringkasan, jadi baris kontrol tidak punya tempat sendiri. Versi awal memakai satu kartu saringan berlabel, dan pola itu lebih rapi. |
| V11 | Judul kartu "31 nota · Rp 432 jt" adalah angka, bukan judul. Subjudul di bawahnya ("Terbaru di atas. Nota tidak bisa dihapus…") tidak membantu memilih saringan. |

**Informasi penting yang salah tempat**
| Kode | Temuan |
|---|---|
| V12 | "1 nota belum dikirim, 3 nota belum lunas (Rp 45,7 jt)" hanya disebut sebagai kalimat di header hijau, padahal ini angka kerja utama di halaman Pesanan. Seharusnya jadi kotak angka yang bisa diklik untuk menyaring tabel. |
| V13 | Pola yang sama berulang di halaman lain. Info penting jadi kalimat header, sedangkan info yang tidak penting jadi subjudul kartu. |

Daftar subjudul yang ada sekarang, dan nasibnya:

| Halaman | Teks | Nasib |
|---|---|---|
| Beranda | "Stok ideal = cukup sampai …" | Pindah ke Cara hitung |
| Beranda | "Klik untuk menyiapkan stok …" | Hapus (yang bisa diklik harus terlihat bisa diklik) |
| Pesanan | "1 nota belum dikirim, 3 belum lunas …" | Jadi kotak angka (V12) |
| Pesanan | "Terbaru di atas. Nota tidak bisa dihapus …" | Hapus, aturan cukup di Catatan perubahan |
| Produksi | "Belum ada produksi yang direncanakan …" | Jadi keadaan kosong di kartu, dengan tombol |
| Produksi | "Hijau = hari produksi …" | Jadi legenda bertanda warna |
| Produksi | "Tidak bisa dihapus. Jumlah jadi …" | Hapus, muncul di laci saat isi jumlah |
| Saran | Kalimat header 3 kalimat | Satu baris |
| Saran | "Dari stok ideal. Boleh diubah." | Hapus |
| Isi gudang | Rumus di header | Cara hitung |
| Isi gudang | "Kosongkan racikan yang tidak dihitung …" | Petunjuk pendek di kolom |
| Laporan | "… bukan tebakan AI" | Hapus |
| Laporan | "Sesuai filter" | Ganti dengan nama saringan yang aktif |
| Catatan | "Pemilik bisa membuka halaman ini kapan saja" | Hapus |

**Tampilan cetak nota**
| Kode | Temuan |
|---|---|
| V14 | Total di nota ditulis "Rp 21,8 jt". Nota harus memakai rupiah penuh (Rp 21.790.000). |
| V15 | Pratinjau ada di dalam laci 367 px, bukan di kertas A5/A4. Admin tidak bisa membayangkan hasil cetaknya. |
| V16 | Chip keadaan aplikasi ("Dalam perjalanan", "Belum lunas") ikut tercetak di nota untuk mitra. |
| V17 | Bagian yang biasa ada di nota tidak ada: jatuh tempo, rekening atau cara bayar, sudah dibayar / sisa, catatan, dan tanda terima. Kode internal ("kode 2052") ikut tercetak. Alamat "Salatiga" perlu dicek kebenarannya. |
| V18 | Satuan di nota "Pcs", padahal di aplikasi ditulis "sachet". |
| V19 | Tombol Cetak dan Koreksi sejajar dengan bobot yang hampir sama. Koreksi seharusnya aksi sekunder. |

**Pola umum spacing dan komponen**
| Kode | Temuan |
|---|---|
| V20 | Jarak tidak mengikuti satu skala. Ada 12, 14, dan 16 px untuk peran yang sama, dan nilai inline acak (margin 6, 10, 14 px). |
| V21 | Tidak ada pemisah antar kelompok di laci dan kartu panjang. Semuanya berupa tumpukan rata. |
| V22 | Tiga bentuk tombol (pil, kotak 10 px, tautan bergaris bawah "Kenapa?/Tutup") untuk peran yang mirip. |
| V23 | Header hijau setinggi 165–247 px di semua halaman. Konten mulai di y≈315–396 px. |
| V24 | Lima warna keadaan dan lima warna kotak keterangan. |

### 14.18 Urutan kerja baru
1. **Tampilan dan susunan:**
   - V1–V24
   - Susunan ala versi awal (14.16 butir 7–14)
   - Copy (14.13–14.14)
2. **Panduan uji** (Cara mencoba).
3. **Logika** (14.2 / P0), setelah pertanyaan ke klien terjawab.

### 14.19 Pintasan Beranda: dari JTBD, beberapa alternatif
Momen yang butuh cepat, diurutkan dari yang paling sering (sumber: notula, data Excel, J1–J13):

| Momen pemicu | Job | Pertanyaan di kepala admin |
|---|---|---|
| Chat mitra masuk: "pesan seperti biasa" | J8 | Isinya apa, dan stoknya cukup atau tidak? |
| Mitra bertanya "bisa kirim kapan?" | J3 | Kalau kurang, selesai produksi tanggal berapa, lalu sampai kapan? |
| Barang siap dan diangkut | J9 | Nota mana yang dikirim, resinya apa? |
| Tim produksi bilang "sudah jadi" | J10 | Berapa yang jadi? |
| Senin pagi | K2 | Rak cocok dengan catatan atau tidak? |
| Akhir minggu (pemilik) | J12 | Uang masuk berapa, yang belum masuk berapa? |

Temuan: dua momen teratas terjadi **saat mitra menunggu balasan di WA**. Yang dibutuhkan bukan "buka form", tapi **jawaban**: cukup atau tidak, dan bisa kirim kapan. v4–v6 memisahkan jawaban itu di tiga halaman.

**A. Tombol kata kerja, urut frekuensi**
`[+ Catat pesanan]  [Kirim pesanan]  [Catat hasil produksi]  [Hitung rak]`
- Paling mudah dipahami dan paling murah dibuat.
- Kelemahannya: tidak menjawab "bisa kirim kapan". Admin tetap harus membuka Saran produksi.

**B. Tombol berlabel momen**
`[Ada pesanan masuk]  [Mitra tanya kapan sampai]  [Produksi sudah jadi]  [Barang diangkut]`
- Cocok dengan cara admin berpikir ("ada kejadian apa").
- Kelemahannya: label panjang dan tidak umum untuk tombol, dan sulit diterjemahkan ke HP.

**C. Satu kotak "Mitra pesan apa?" (pesanan + jawaban sekaligus)**
Pilih pemesan → terisi seperti pesanan terakhir → ubah jumlah → langsung tampil:
- "Cukup, bisa kirim hari ini", atau "Original kurang 1.200, produksi selesai Sen 21 Des, sampai ±4 Jan"
- Nilai nota

Lalu ada tombol `[Simpan pesanan]`, `[Salin jawaban untuk WA]`, dan `[Masukkan ke rencana produksi]`.
- Menjawab dua momen teratas dalam satu tempat. Hitungan kapan selesai sudah ada di Hitung produksi.
- Kelemahannya: kotak besar di Beranda, dan perlu logika pemisahan stok (14.2 D1).

**D. Tombol yang muncul sesuai keadaan**
- "Kirim" hanya muncul kalau ada nota siap.
- "Catat hasil produksi" hanya kalau ada produksi berjalan.
- "Hitung rak" hanya di hari Senin atau kalau sudah lewat 7 hari.

Kelebihannya: sedikit tombol. Kelemahannya: posisi tombol berpindah-pindah, jadi admin tidak bisa mengandalkan memori otot.

**E. Satu tombol "+" tetap di header semua halaman**
Menu isinya: Catat pesanan / Catat hasil produksi / Hitung rak. Beranda tidak punya pintasan.
- Tersedia dari mana saja dan rapi.
- Kelemahannya: tersembunyi satu klik, dan tidak menjawab "kapan bisa kirim".

| | Mudah dipahami | Dampak ke job | Usaha |
|---|---|---|---|
| A | Tinggi | Sedang | Rendah |
| B | Sedang | Sedang | Rendah |
| C | Tinggi | **Tinggi** (J8 + J3 sekaligus) | Sedang–tinggi |
| D | Sedang | Sedang | Sedang |
| E | Sedang | Rendah | Rendah |

**Usulan:** C sebagai kartu utama Beranda (di atas Saran produksi), ditambah E untuk aksi lain dari halaman mana pun. Kalau C terlalu besar untuk capstone, pakai A, dengan "Catat pesanan" yang menampilkan cukup/kurang dan tanggal bisa kirim di dalam formnya.
