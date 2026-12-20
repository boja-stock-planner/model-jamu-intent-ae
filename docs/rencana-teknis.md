# Rencana Pengembangan Boja Stock Planner

> **Keputusan terbaru tentang data:** seluruh dataset yang dipakai proyek dibuat sintetis berdasarkan pemahaman struktur dan pola data yang tersedia. Instruksi lama di bawah yang meminta memakai atau menyerahkan baris data asli, mencocokkan total persis dengan data asli, atau menyebut hasil sintetis sebagai data primer tidak berlaku. Gunakan [prompt dataset sintetis](prompt-dataset-sintetis.md) dan [checklist pengembangan](checklist-pengembangan.md). Rincian teknis lainnya tetap menjadi bahan diskusi tim.

> 16 Des 2026 · Tim A26-CS232 · Turunan dari `mockup/index.html` + `docs/analisis-ux.md`
> Tim: **FS** 2 orang · **AE (Gen AI)** 2 orang · **DS** 2 orang · durasi ±4 minggu
> Urutan prioritas: **MVP (semua main quest)** → **MS1** → **MS2** → **MS3** → Backlog

---

## Cara membaca dokumen ini

Dokumen ini menjadi pegangan bersama untuk membangun aplikasi dan menyiapkan data contoh. Mulai dari gambaran alur di bawah, lalu baca bagian sesuai pekerjaanmu: database dan aturan data (§2), backend (§3), tampilan (§4), data science (§5), AI (§6), serta urutan pengerjaan (§8). Contoh data dummy ada di §2.5.

Lampiran: **A** contoh request/response semua API (termasuk saat gagal) · **B** integrasi ongkir & cek resi · **C** spesifikasi data yang disiapkan DS · **D** tips memakai mockup v13 saat membangun.

**Istilah yang sering muncul:**

- **MVP**: versi awal yang sudah bisa menjalankan alur utama. MS1–MS3 adalah tahap pengembangan setelahnya.
- **FS**: tim full-stack yang mengerjakan tampilan, backend, dan database. **DS**: tim data science. **AE**: tim AI.
- **Frontend / FE**: tampilan yang dipakai admin. **Backend**: bagian server yang menerima permintaan, memeriksa data, dan menjalankan aturan aplikasi.
- **API / endpoint**: pintu komunikasi antarbagian aplikasi. Misalnya `GET /gudang` meminta daftar stok; `POST` biasanya mengirim data baru.
- **Database / DB**: tempat menyimpan data aplikasi. **Seed**: data awal yang dimasukkan agar aplikasi siap digunakan atau dicoba.
- **Forecast**: perkiraan berdasarkan riwayat, bukan angka pasti. **Intent**: maksud pertanyaan pengguna. **RAG**: cara AI mencari bagian dokumen yang relevan sebelum menjawab.
- **Mockup**: contoh tampilan dan alur, bukan aplikasi yang sudah menyimpan data sungguhan.

## 0. Gambaran aplikasi

Admin Boja Factory mengunggah/mencatat pesanan. **DS** mengolah riwayat itu jadi **perkiraan pesanan 30 hari per racikan** (+ kisaran). **Backend** menggabungkan perkiraan dengan **isi gudang** dan **angka dasar** (kapasitas giling/kemas, masa simpan) lewat rumus menjadi **"Perlu dibuat"** dan **"Hitung bahan & jadwal"**. **Gen AI** menyediakan **Tanya AI**: menggolongkan pertanyaan (intent), menjawab dengan angka dari sistem (bukan mengarang), dan menolak pertanyaan di luar konteks.

Bayangkan admin ingin tahu apakah racikan Rempah Pagi perlu dibuat lagi:

1. Admin mengunggah riwayat pesanan. Tim DS membersihkan data dan membuat perkiraan kebutuhan 30 hari ke depan.
2. Admin menghitung stok di rak dan memasukkannya ke aplikasi.
3. Backend membandingkan perkiraan dengan stok, produksi yang sedang berjalan, dan angka dasar seperti kapasitas produksi.
4. Aplikasi menampilkan jumlah yang disarankan. Admin bisa mengubah jumlahnya di halaman Hitung produksi untuk melihat kebutuhan bahan dan jadwal.
5. Jika admin bertanya alasannya, AI menjelaskan angka yang sudah diberikan sistem.

**Pegangan utama:** angka berasal dari data, rumus, atau model yang disediakan sistem. AI membantu menjelaskan; AI tidak boleh menciptakan angka sendiri. Perkiraan tetap ditampilkan sebagai perkiraan, bukan janji bahwa pesanan akan sebanyak itu.

---

## 1. Bagian aplikasi dan cara berkomunikasi

Secara sederhana, browser menampilkan halaman dan mengirim permintaan ke Express. Express membaca atau menyimpan data di Postgres dan, bila perlu, meminta hasil perkiraan atau jawaban AI ke FastAPI. FastAPI mengurus model DS dan AI. Diagram berikut menunjukkan jalurnya:

```
 [Browser / HP]
  React + Vite + Tailwind + shadcn/ui + Axios
        │  HTTPS (JSON)
        ▼
 [Express API  /api/v1]  ── Joi validation, error format seragam
        │  pg (SQL)                     │ HTTP (internal, API key)
        ▼                               ▼
 [Neon Postgres]                [FastAPI  "boja-ml"]
  tabel master, pesanan,          /forecast   (model DS, artefak .pkl/.json)
  produksi, stok, catatan,        /classify   (intent model)
  ai_riwayat, forecast            /ask        (router → DB-context / RAG / tolak)
                                       │
                                       ▼
                                 Gemini API (generation + embedding)
                                 ChromaDB (persist di disk service)
```

| Komponen | Deploy (free tier) | Pemilik |
|---|---|---|
| Frontend | Netlify / Cloudflare Pages / Vercel | FS |
| Express API | Render (web service) | FS |
| Postgres | Neon | FS (skema), DS (seed data) |
| FastAPI ML + AI | Render (web service, Python) atau HF Spaces | AE + DS |
| Notebook & dataset | GitHub repo `/ds` | DS |

Aturan: **frontend tidak pernah memanggil FastAPI/Gemini langsung.** Semua lewat Express (kunci API hanya di server).

Pemasangan (K7): browser hanya memanggil domain FE; hosting FE meneruskan `/api/*` ke Express di Render, jadi cookie satu domain dan CORS tidak dipakai. Konfigurasi rewrite ada di §3.2.

Catatan Render free: service tidur setelah ±15 menit → request pertama lambat (±30–50 dtk). Tangani di FE dengan loading "Menyiapkan server…" dan di Express timeout ke ML 20 dtk → error `ML_TIMEOUT`.

---

## 2. Data & ERD

### 2.1 Sumber data

| Sumber | Isi | Dipakai untuk |
|---|---|---|
| **Primer:** `2026 _ CashFlow RumahProduksi.xlsx` sheet `Dtl_Pesanan` (Jun–Nov 2026, 319 baris, 29 nota) | Tanggal, Nama Pemesan, Area, Detail Pesanan, Qty, Unit (Pcs/Kg), Nominal, Total, Kode Pemesan, No. Pesan | Riwayat pesanan → forecasting, pola pesanan, dasbor |
| **Primer:** sheet `Cat` (struktur saja) | master pemesan, produk, bahan, kemasan | Seed tabel master |
| **Input admin** | Isi gudang (hitung rak), resep, angka dasar | Saran produksi, hitung bahan |
| **Buatan tim (berlabel)** | Kumpulan pertanyaan admin berlabel intent; dokumen SOP/panduan untuk RAG | Model intent, RAG |
| **Dummy (berlabel)** | Resep contoh (komposisi asli rahasia), stok awal | Mockup & demo |

Yang **tidak** dipakai sama sekali: sheet gaji, kas, hutang, konsinyasi, nomor HP, nama asli mitra (tampil dengan nama fiktif, mis. "Kedai Purnama").

### 2.2 Hubungan data

Diagram berikut adalah peta tabel dan hubungannya. Contohnya, satu `pesanan` dapat mempunyai beberapa `pesanan_baris`; setiap baris menyimpan produk dan jumlah yang dipesan. `PK` berarti identitas unik dalam tabel, sedangkan `FK` menunjuk ke data di tabel lain. `null` berarti nilai boleh belum tersedia.

```mermaid
erDiagram
  pemesan ||--o{ pesanan : membuat
  pesanan ||--|{ pesanan_baris : berisi
  produk  ||--o{ pesanan_baris : dipesan
  pesanan ||--o{ pembayaran : dibayar
  produk  ||--o{ resep_bahan : punya
  bahan   ||--o{ resep_bahan : dipakai
  produksi ||--|{ produksi_baris : berisi
  produk  ||--o{ produksi_baris : dibuat
  hitung_rak ||--|{ hitung_rak_baris : berisi
  produk  ||--o{ hitung_rak_baris : dihitung
  produk  ||--o{ forecast : diperkirakan
  forecast_run ||--|{ forecast : menghasilkan
  unggahan ||--o{ pesanan : mengimpor
  area_lokasi ||--o{ cuaca_mingguan : punya

  pemesan { uuid id PK; text kode "2052"; text nama "Kedai Purnama"; text area; text tipe "mitra|kafe"; bool aktif }
  produk { text id PK "AL"; text nama; text jenis "sachet|kiloan"; int harga; bool aktif }
  bahan { uuid id PK; text nama; text cara "giling|luar" }
  resep_bahan { text produk_id FK; uuid bahan_id FK; numeric jumlah "g/sachet atau kg/kg" }
  pesanan { uuid id PK; text no "030"; uuid pemesan_id FK; date tanggal; text status_kirim "baru|dikirim|batal"; text status_bayar "belum|sebagian|lunas"; int diskon; int ongkir; text kurir; int revisi; uuid unggahan_id FK "null jika input manual" }
  pesanan_baris { uuid pesanan_id FK; text produk_id FK; numeric qty; text unit "pcs|kg"; int harga "dibekukan saat dicatat" }
  pembayaran { uuid id PK; uuid pesanan_id FK; date tanggal; int nominal; text cara }
  produksi { uuid id PK; text kode "PR-2612-1"; date mulai; date selesai; text status "direncanakan|dibuat|selesai|batal" }
  produksi_baris { uuid produksi_id FK; text produk_id FK; int rencana; int jadi "null sampai selesai" }
  hitung_rak { uuid id PK; timestamptz waktu; text oleh }
  hitung_rak_baris { uuid hitung_rak_id FK; text produk_id FK; int catatan_sistem; int hitungan; text alasan }
  pengaturan { text kunci PK; jsonb nilai }
  forecast_run { uuid id PK; timestamptz waktu; text model "holt|ma3|ridge"; jsonb metrik; date data_sampai }
  forecast { uuid run_id FK; text produk_id FK; date periode_mulai; int perkiraan; int bawah; int atas; int mae }
  unggahan { uuid id PK; timestamptz waktu; text nama_file; int baris_ok; int baris_gagal; jsonb galat }
  catatan { bigserial id PK; timestamptz waktu; text bagian; text aksi; text objek_id; jsonb sebelum; jsonb sesudah; text alasan; text oleh }
  kalender_kejadian { uuid id PK; text nama; text jenis "ramadan|idulfitri|libur_nasional|..."; date mulai; date selesai; text area "semua|<area>"; text sumber }
  area_lokasi { text area PK; text kota_acuan; numeric lat; numeric lon }
  cuaca_mingguan { text area FK; date minggu_mulai; numeric hujan_mm; int hari_hujan; numeric suhu_maks_rata; text sumber "aktual|ramalan|normal" }
  ai_riwayat { uuid id PK; timestamptz waktu; text halaman; text pertanyaan; text intent; numeric skor; text jawaban; jsonb sumber; jsonb filter; text status "ok|template|tanya_balik|ditolak|gagal"; int latensi_ms }
```

### 2.3 Aturan data yang harus dijaga

| Aturan | Di mana ditegakkan |
|---|---|
| **Isi gudang tidak disimpan sebagai angka**, tapi dihitung: `hitung rak terakhir + Σ produksi selesai sesudahnya − Σ pesanan dikirim sesudahnya` | View SQL `v_isi_gudang` |
| Tidak ada `DELETE` untuk pesanan/produksi. Salah catat → **Koreksi** atau **Batalkan** dengan alasan wajib | Express (tidak ada route DELETE) + Joi `alasan.required()` |
| Setiap koreksi menulis ke `catatan` (sebelum/sesudah) dalam **satu transaksi** | Service layer Express |
| `catatan` append-only | Postgres trigger tolak UPDATE/DELETE |
| Harga dibekukan di `pesanan_baris.harga` | Insert pesanan |
| Qty sachet kelipatan 500 (saran), input bebas tapi diberi peringatan | FE + Joi (warning, bukan error) |
| `pengaturan` default: `gramPerSachet 5, kemasPerHari 2500, gilingKgPerHari 30, susutGiling 10, kirimHari 14, masaSimpan 30, cadangan 10, jarakProduksi 15, hariBikin 4, hariKerja [1..6], libur []` | Seed migration |

### 2.4 Data yang diserahkan DS ke tim lain

DS menyerahkan di `ds/output/`:
- `pesanan_bersih.csv`: satu baris per `pesanan_baris`, nama produk sudah dinormalisasi
- `bulanan_per_racikan.csv`: `bulan, produk_id, sachet, nilai`
- `data_dictionary.md`: kolom, tipe, satuan, asal, keterbatasan
- `forecast.json` (lihat §5.4) atau langsung lewat FastAPI `/forecast`


### 2.5 Acuan data dummy untuk pengembangan dan demo

Data dummy adalah data buatan, bukan data pelanggan atau resep asli. Gunakan data ini untuk mengerjakan dan mencoba alur sebelum data sebenarnya siap. Tandai sebagai **DUMMY** di file dan dokumentasi; jangan campurkan dengan data produksi tanpa persetujuan tim. Angka di bawah hanya contoh, bukan rekomendasi produksi untuk Boja.

Contoh satu skenario yang saling berkaitan:

| Data | Contoh | Kegunaan |
|---|---|---|
| Produk | `id=AL`, nama `Rempah Pagi`, jenis `sachet` | Produk yang muncul di pesanan, stok, perkiraan, dan resep |
| Pemesan | `kode=D001`, nama `Kedai Purnama`, area `Palembang`, tipe `mitra` | Identitas contoh tanpa nama mitra asli |
| Pesanan | No. `D-001`, tanggal `2026-11-26`, pemesan `D001` | Nota contoh; satu nota dapat berisi beberapa baris |
| Baris pesanan | produk `AL`, `qty=1000`, `unit=pcs`, harga contoh per sachet | Riwayat yang dapat dibaca laporan dan model |
| Hitung rak | produk `AL`, hitungan `1000` sachet | Titik awal stok untuk contoh ini |
| Perkiraan 30 hari | produk `AL`, `perkiraan=3000`, `bawah=2400`, `atas=3600` sachet | Angka contoh untuk mencoba halaman perkiraan dan saran |
| Resep dummy | produk `AL`, bahan `Jahe Dummy`, `jumlah=5` gram/sachet | Mencoba perhitungan bahan tanpa membuka resep asli |

Untuk contoh saran, gunakan pengaturan default di §2.3, anggap belum ada produksi dalam proses dan belum ada transaksi setelah hitung rak. Kebutuhan per hari = 3.000 ÷ 30 = **100 sachet**. Target sebelum pembulatan = 100 × (15 + 4) × 1,10 = **2.090 sachet**, masih di bawah batas masa simpan 100 × 30 = 3.000. Setelah dikurangi stok 1.000, kebutuhan 1.090 dibulatkan ke atas ke kelipatan 500 menjadi **1.500 sachet**. Dengan resep contoh 5 gram per sachet, 1.500 sachet membutuhkan 7,5 kg bahan bubuk sebelum menghitung susut giling. Ini hanya ilustrasi; aturan lengkap tetap mengacu ke §3.1.

Saat membuat kumpulan dummy yang lebih lengkap:

1. Buat beberapa produk, pemesan, dan tanggal pesanan yang konsisten. Pastikan setiap kode produk dan pemesan yang dipakai dalam pesanan memang ada di data master.
2. Sertakan contoh stok kosong, stok cukup, produk dengan riwayat kurang dari dua bulan, dan pesanan dengan beberapa baris. Beri contoh satuan `pcs` dan `kg` secara terpisah; jangan menjumlahkannya tanpa aturan konversi.
3. Siapkan resep, stok, pengaturan, dan hasil perkiraan contoh yang cocok dengan produk tersebut. Catat satuan, tanggal, asumsi, serta hasil yang diharapkan agar tim bisa memeriksa perhitungan.
4. Pisahkan data dummy dari hasil pembersihan data primer. Jangan menyebut contoh buatan sebagai data asli atau hasil evaluasi model. Untuk mencoba forecasting, siapkan riwayat yang cukup dan beri label bahwa seluruh riwayat itu buatan.
5. Sepakati lokasi file, format, dan cara memuatnya bersama tim sebelum implementasi. Format keluaran DS di §2.4 tetap menjadi acuan pertukaran data; contoh di atas tidak menggantikan kontrak tersebut.

---

## 3. Modul backend & endpoint (Express `/api/v1`)

Setiap modul mengurus satu bagian pekerjaan, misalnya `gudang` untuk stok dan `pesanan` untuk nota. Endpoint di tabel adalah alamat yang dipanggil frontend. `:id` berarti bagian alamat itu diisi dengan ID data yang dipilih. Prioritas menunjukkan kapan fitur dikerjakan, bukan urutan pemanggilan.

Format respons seragam:
```json
{ "data": ..., "meta": {...} }                                  // sukses
{ "error": { "code": "VALIDATION_ERROR", "message": "Alasan wajib diisi", "fields": {"alasan": "wajib"} } }
```
Kode error: `VALIDATION_ERROR` 400 · `NOT_FOUND` 404 · `CONFLICT` 409 (mis. stok tidak cukup saat kirim) · `UPLOAD_INVALID` 422 · `ML_UNAVAILABLE` / `ML_TIMEOUT` 503 · `AI_QUOTA` 429 · `AI_TIMEOUT` 504 · `INTERNAL` 500.

Struktur folder (per modul: `routes`, `schema` (Joi), `service`, `repo` (SQL)):
```
api/src/
  db/            pool + migrations (node-pg-migrate)
  ml-client/     satu-satunya modul yang memanggil FastAPI
  modules/
    master/ pesanan/ produksi/ gudang/ saran/ hitung/ laporan/ unggah/ ai/ catatan/ pengaturan/
```

| Modul | Endpoint | Fungsi | Prioritas |
|---|---|---|---|
| **pengaturan** | `GET /pengaturan` · `PATCH /pengaturan` (alasan wajib) | Angka dasar, hari kerja, libur | MVP |
| **master** | `GET /produk` · `POST /produk` · `PATCH /produk/:id` | Racikan & kiloan, harga | MVP |
| | `GET /pemesan` · `POST /pemesan` · `PATCH /pemesan/:id` | Pemesan | MVP |
| | `GET /bahan` · `GET /produk/:id/resep` · `PUT /produk/:id/resep` | Resep (gram/sachet) | MVP |
| **unggah** | `POST /unggahan` (multipart xlsx/csv) · `GET /unggahan` | Impor `Dtl_Pesanan`, validasi baris judul & kolom, laporan baris gagal | MVP |
| **gudang** | `GET /gudang` (isi + cukup untuk X hari + tgl hitung terakhir) | Dari view `v_isi_gudang` | MVP |
| | `POST /gudang/hitung-rak` (selisih → alasan wajib) · `GET /gudang/hitung-rak` | Opname | MVP |
| **perkiraan** | `GET /perkiraan` · `GET /perkiraan/:produkId` (riwayat, kisaran, MAE, novFc vs aktual) | Membaca tabel `forecast` run terbaru | MVP |
| | `POST /perkiraan/refresh` | Panggil FastAPI `/forecast`, simpan `forecast_run` | MVP |
| **saran** | `GET /saran-produksi` | Status per racikan: `segera / perlu / aman / lebih / belum / belum-hitung`, perlu dibuat, paling lambat mulai, alasan (untuk tombol "Kenapa?") | **MVP (fitur inti 1)** |
| **hitung** | `POST /hitung-produksi` `{sachet:[{produkId,qty}], kiloan:[{produkId,kg}], mulai?}` | Bahan giling (kg mentah & bubuk), bahan luar, kemasan, hari giling/kemas, tanggal selesai, teks WA | **MVP (fitur inti 2)** |
| **laporan** | `GET /laporan/ringkasan?dari&sampai&jenis` | Omzet, sachet/bulan, belum lunas, ketergantungan pemesan | MVP (dasbor DS) |
| | `GET /laporan/pola-pemesan` | Jarak pesan min/max/rata-rata, perkiraan pesan berikutnya | MVP |
| | `GET /laporan/produk-teratas` · `GET /laporan/ritme-produksi` | Grafik di Laporan | MS1 |
| **ai** | `POST /ai/tanya` `{pertanyaan, halaman}` → `{intent, jawaban, sumber, status}` | Proxy ke FastAPI `/ask` + simpan `ai_riwayat` | MVP |
| | `GET /ai/riwayat` | Riwayat chat | MS1 |
| **pesanan** | `GET /pesanan?kirim&bayar&pemesan&dari&sampai&urut` · `GET /pesanan/:id` | Daftar nota + filter | MS1 |
| | `POST /pesanan` · `PATCH /pesanan/:id` (koreksi, alasan wajib) · `POST /pesanan/:id/batal` | Catat/koreksi/batal | MS1 |
| | `POST /pesanan/:id/kirim` (409 jika stok kurang) · `POST /pesanan/:id/pembayaran` | Status kirim & bayar | MS1 |
| | `GET /pesanan/saran?pemesanId` (rata-rata 3 nota terakhir) · `GET /pesanan/export.xlsx` | Isi dari saran, unduh Excel format Dtl_Pesanan | MS1 |
| **produksi** | `GET /produksi?bulan` · `POST /produksi` (dari hasil hitung) · `PATCH /produksi/:id` | Rencana produksi | MS1 |
| | `POST /produksi/:id/mulai` · `POST /produksi/:id/selesai` `{jadi, alasan jika < rencana}` · `POST /produksi/:id/batal` · `POST /produksi/:id/catatan` | Alur status | MS1 |
| **catatan** | `GET /catatan?bagian` | Catatan perubahan (audit log) | MS1 |
| **ongkir** | `GET /ongkir/tujuan?cari` · `GET /ongkir?pemesanId&beratGram` | Tarif kurir (API ekspedisi, lihat Lampiran B) | MS3 |
| **lacak** | `POST /pesanan/:id/resi` · `GET /pesanan/:id/lacak` | Simpan nomor resi & cek status kiriman (Lampiran B) | MS3 |
| **docs** | `GET /api/docs` (Swagger UI dari `openapi.yaml`) | Kontrak API | MVP (ditulis duluan) |

Auth: MVP cukup **satu akun admin** (bcrypt + JWT di cookie httpOnly) supaya data tidak terbuka publik. Rincian dan keputusan keamanan ada di §3.2. Multi-user/role → Backlog.

### 3.2 Autentikasi & keamanan

Tujuannya sederhana: **orang yang tidak punya akun tidak bisa membaca atau mengubah data**, juri tetap bisa mencoba aplikasi, dan kunci rahasia tidak pernah sampai ke browser. Di luar itu, tidak perlu keamanan berlebihan untuk satu admin.

#### Keputusan

| # | Hal | Keputusan | Alasan |
|---|---|---|---|
| K1 | Jumlah akun | **Satu akun admin per deployment.** Tidak ada tabel `pengguna` | Pengguna cuma admin (wawancara). Tabel baru menyusul kalau multi-user masuk |
| K2 | Simpan akun di mana | Env Express: `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH` (bcrypt, cost 12) | Tidak perlu migrasi & form ganti sandi. Ganti sandi = ganti env lalu redeploy |
| K3 | Akses juri/penguji | Deployment publik **memang** deployment demo: semua data sintetis, username & sandi ditulis di README | Checklist wajib "dapat diakses publik". Akun asli Boja nanti = deployment terpisah dengan env sendiri |
| K4 | Reset demo | Skrip `npm run seed:demo` (hapus semua tabel transaksi, isi ulang data sintetis). Dijalankan cron harian 02.00 WIB (Render Cron Job / GitHub Actions) | Penguji bisa mencoba koreksi, batal, unggah file salah tanpa merusak demo berikutnya |
| K5 | Bentuk sesi | JWT HS256 di cookie `sid`: `HttpOnly; Secure; SameSite=Lax; Path=/`, kedaluwarsa **7 hari**. Payload: `{ sub: "admin", iat, exp, ver }` | Stateless, cukup untuk 1 akun |
| K6 | Keluar & cabut sesi | Keluar = hapus cookie. Cabut semua sesi = naikkan env `SESSION_VERSION` (dicek ke `ver` di token) atau ganti `JWT_SECRET` | JWT tidak bisa dicabut satu per satu; cara ini cukup tanpa tabel sesi |
| K7 | FE & BE satu domain (**DIPUTUSKAN 17 Des 2026**) | **Rewrite `/api/*` dari hosting FE ke Render** (Netlify `_redirects` / Vercel `rewrites`). Browser hanya melihat satu origin | Cookie bisa `SameSite=Lax`, CORS tidak perlu, risiko CSRF hilang hampir seluruhnya |
| K8 | ~~Beda domain~~ (tidak dipakai) | Cookie `SameSite=None; Secure`, CORS `origin` = URL FE persis + `credentials: true`, Axios `withCredentials: true`, dan **cek header `Origin`** di semua request selain GET/HEAD → tolak `403 ORIGIN_DENIED` | Pengganti perlindungan CSRF |
| K9 | Tebak sandi | `express-rate-limit` di `POST /auth/masuk`: maks **5 gagal / 15 menit / IP** → `429 LOGIN_LOCKED` (+ header `Retry-After`). Bandingkan username juga pakai waktu konstan; pesan salah selalu sama | Mencegah brute force; tidak membocorkan username mana yang benar |
| K10 | Rate limit umum | Semua `/api/v1`: 300 req / 5 menit / IP. `/ai/tanya`: 20 / menit. `/unggahan`: 10 / jam | Melindungi kuota Gemini & API ongkir di deployment publik |
| K11 | Siapa pelaku perubahan | `catatan.oleh` & `ai_riwayat` diisi dari `req.user.sub` (middleware), **tidak pernah dari body** | Catatan perubahan harus bisa dipercaya |
| K12 | Express ↔ FastAPI | Header `X-Internal-Key` (env `ML_INTERNAL_KEY`, ≥32 karakter acak). FastAPI menolak tanpa key → `401`. `/docs` FastAPI ikut dikunci di produksi (atau `docs_url=None`) | FastAPI publik di Render; tanpa key, siapa pun bisa menghabiskan kuota Gemini |
| K13 | Bot Telegram (MS3) | Hanya membalas `chat_id` di env `TELEGRAM_ALLOWED_CHAT_IDS`; lainnya diabaikan diam-diam. Webhook memakai `secret_token` dan dicek di header `X-Telegram-Bot-Api-Secret-Token`. Bot memanggil Express dengan kunci internal sendiri (`BOT_INTERNAL_KEY`), pelaku dicatat `telegram:<chat_id>` | Siapa pun bisa mengirim pesan ke bot |
| K14 | Header & transport | `helmet()` (CSP default, `frame-ancestors 'none'`), `app.set('trust proxy', 1)` di Render (rate limit pakai IP asli), HTTPS otomatis dari hosting | Dasar yang murah |
| K15 | Input & file | Joi di semua body/query; batas body JSON 100 kb; unggahan maks 5 MB, hanya `.xlsx/.csv` (cek ekstensi **dan** magic bytes), file diproses di memori lalu dibuang | Mencegah file aneh & payload raksasa |
| K16 | Data sensitif | Hash sandi, JWT, kunci API tidak pernah ditulis ke log. Error 500 ke klien hanya `requestId`, detail di log server | |
| K17 | Lupa sandi | Tidak ada alur reset di aplikasi. Prosedurnya di README: buat hash baru (`npm run hash-password`), ganti env, naikkan `SESSION_VERSION` | Satu admin; alur email reset = pekerjaan besar tanpa manfaat sekarang |

#### Daftar env yang berhubungan

| Env | Di mana | Contoh/aturan |
|---|---|---|
| `ADMIN_USERNAME` | Express | `admin` |
| `ADMIN_PASSWORD_HASH` | Express | hasil `npm run hash-password` (bcrypt cost 12) |
| `JWT_SECRET` | Express | ≥32 byte acak (`openssl rand -base64 48`), beda tiap deployment |
| `SESSION_VERSION` | Express | angka, default `1` |
| `SESSION_TTL_DAYS` | Express | `7` |
| `ML_INTERNAL_KEY` | Express **dan** FastAPI | sama di keduanya |
| `GEMINI_API_KEY`, `ONGKIR_API_KEY`, `TELEGRAM_BOT_TOKEN` | Server saja | **tidak pernah** berawalan `VITE_` |
| `DEMO_MODE` | Express | `true` di deployment publik: tampilkan banner "Data contoh, direset tiap hari 02.00" |

Aturan cepat: **variabel apa pun yang berawalan `VITE_` akan terlihat di browser.** Karena K7, FE **tidak butuh env apa pun**: Axios memanggil path relatif `/api/v1`.

#### Alur di frontend

1. Saat aplikasi dibuka: `GET /auth/saya`. `200` → masuk ke halaman; `401` → `/masuk?lanjut=<path asal>`.
2. Interceptor Axios: setiap `401` (kecuali dari `/auth/masuk`) → hapus cache TanStack Query → arahkan ke `/masuk` dengan toast "Sesi berakhir, silakan masuk lagi." Isian form yang sedang diketik disimpan di `sessionStorage` agar tidak hilang.
3. Setelah masuk → kembali ke `lanjut` (hanya path internal yang diawali `/`, supaya tidak bisa dipakai redirect ke situs lain).
4. Tombol **Keluar** ada di menu akun (header). Setelah keluar, cache query dibersihkan.
5. Halaman `/masuk` di deployment demo menampilkan kotak "Akun demo" berisi username & sandi (dari README), dengan tombol isi otomatis.

#### Middleware Express (urutan)

```
helmet → trust proxy → requestId → express.json({limit:'100kb'}) → cookieParser
→ rateLimit umum
→ /api/v1/auth  (rateLimit login khusus untuk POST /masuk)
→ requireAuth   (semua route lain; isi req.user)
→ routes modul → errorHandler (format A.0)
```
`GET /api/docs` dan `GET /api/v1/health` **tidak** butuh sesi.

#### Konfigurasi rewrite (K7)

Netlify, file `frontend/public/_redirects` (urutan penting: API dulu, baru fallback SPA):
```
/api/*   https://<api>.onrender.com/api/:splat   200
/*       /index.html                             200
```
Vercel, `vercel.json`:
```json
{ "rewrites": [
    { "source": "/api/(.*)", "destination": "https://<api>.onrender.com/api/$1" },
    { "source": "/(.*)", "destination": "/index.html" } ] }
```
Lokal (`vite.config.js`): `server.proxy = { '/api': 'http://localhost:3000' }`, jadi perilaku lokal sama dengan produksi.

Hal yang wajib dicek setelah rewrite jalan:
- **IP pengguna untuk rate limit.** Request ke Render sekarang datang dari server hosting FE. Cek header yang membawa IP asli (`X-Forwarded-For`, atau `X-Nf-Client-Connection-Ip` di Netlify), lalu atur `trust proxy` / `keyGenerator` rate limit supaya tidak semua pengguna dihitung sebagai satu IP.
- **Batas waktu proxy.** Hosting FE punya batas waktu untuk rewrite ke luar. Render yang sedang tidur bisa butuh ±30–50 dtk, jadi request pertama bisa gagal di proxy. FE cukup menampilkan "Menyiapkan server…" lalu mencoba lagi `GET /health` beberapa kali sebelum menampilkan error.
- **Cookie.** `Set-Cookie` dari Render diteruskan apa adanya. Jangan isi atribut `Domain`, supaya cookie otomatis milik domain FE.
- **Upload 5 MB** lewat proxy tetap lolos (uji dengan file terbesar).

### 3.1 Cara menghitung saran dan kebutuhan produksi

Simpan aturan perhitungan di satu tempat di backend agar hasil di semua halaman sama. Nama variabel berikut dipakai untuk memperjelas rumus: `r` adalah produk/racikan, `isiGudang` adalah stok saat ini, dan `dalamProses` adalah jumlah produksi yang sudah direncanakan atau sedang dibuat. `ceil` membulatkan ke atas; `floor` membulatkan ke bawah; `ceil500` membulatkan ke atas ke kelipatan 500. Persentase diubah menjadi pecahan saat dihitung: 10% menjadi 0,10.

Alurnya: hitung kebutuhan harian dari perkiraan, tentukan target dengan mempertimbangkan jadwal dan masa simpan, kurangi stok serta produksi yang sudah direncanakan, lalu bulatkan hasilnya. Setelah admin memilih jumlah produksi, hitung kebutuhan bahan dan hari kerja. Contoh angka ada di §2.5.

```
perHari      = perkiraan30[r] / 30
cukupHari    = isiGudang[r] / perHari
target       = min( perHari × (jarakProduksi + hariBikin) × (1 + cadangan%),  perHari × masaSimpan )
dalamProses  = Σ produksi_baris.rencana (status direncanakan|dibuat)
perlu        = ceil500( max(0, target − isiGudang − dalamProses) )
mulai        = hariIni + floor(cukupHari − hariBikin)
status       = belum-hitung | lebih (cukupHari > masaSimpan) | segera (perlu>0 & mulai ≤ 2 hari) | perlu | rencana | aman | belum (data < 2 bulan)

bubukKg      = Σ sachet × gramPerSachet × porsiGiling / 1000 + Σ kiloan
mentahKg     = bubukKg / (1 − susutGiling%)
hariGiling   = ceil(mentahKg / gilingKgPerHari)
hariKemas    = ceil(Σ sachet / kemasPerHari)
selesai      = hari kerja ke-n dari mulai (kemas mulai H+1 setelah giling pertama), lewati libur
```
Wajib ada unit test (Vitest/Jest) untuk `saran` dan `hitung`: ini logika uang/produksi.

---

## 4. Halaman & komponen (React)

Stack: React + Vite + React Router + Tailwind + shadcn/ui + Axios + TanStack Query (cache & status loading/error gratis) + Recharts.

### 4.1 Komponen bersama

| Komponen | Dipakai di |
|---|---|
| `AppShell` (sidebar desktop / bottom nav HP, header, tombol Tanya AI) | semua |
| `StatusChip` (segera/perlu/aman/lebih/belum) + legenda warna | Beranda, Perkiraan, Gudang |
| `Drawer` (sheet kanan / bawah di HP) | detail perkiraan, form pesanan, nota, filter |
| `Toast` + `InlineError` + `Skeleton` + `EmptyState` | semua (checklist "tanda berhasil/gagal/proses") |
| `NumberInput` (format id-ID, step 500), `MoneyInput` | form |
| `ReasonDialog` (alasan wajib untuk koreksi/batal/selisih) | Pesanan, Produksi, Gudang, Pengaturan |
| `AiBadge` ("Hasil AI, bisa saja keliru" + sumber angka) | Tanya AI, Kenapa? |
| `TrendChart`, `RangeBar` (perkiraan + kisaran) | Perkiraan, Laporan |
| `FilterChips` | Pesanan, Laporan |

### 4.2 Halaman

| Halaman (route) | Komponen utama | API | Prioritas |
|---|---|---|---|
| **Beranda** `/` | `GreetingSummary` (kalimat "minggu ini bikin apa"), `PlanList` Perlu dibuat / Aman, `WhyPanel` ("Kenapa?" + "Tanya AI soal ini"), `UpcomingOrders` (kemungkinan pesan 14 hari), CTA Hitung bahan | `/saran-produksi`, `/laporan/pola-pemesan` | MVP |
| **Perkiraan** `/perkiraan` | `ForecastTotal` (30 hari ±X), `ForecastRow` per racikan, `ForecastDrawer` (kenapa angkanya, seberapa bisa dipercaya, di gudang) | `/perkiraan`, `/perkiraan/:id` | MVP |
| **Hitung produksi** `/hitung` | `PlanRowsEditor` (racikan + kiloan, "Isi ulang dari saran"), `MaterialTable` (giling / luar kantong / kemasan), `ScheduleTimeline`, `CopyWaButton`, `SavePlanButton` (MS1) | `/hitung-produksi` | MVP |
| **Isi gudang** `/gudang` | `StockCountForm` ("Di rak ada berapa?"), `LastCountInfo`, selisih → `ReasonDialog` | `/gudang`, `/gudang/hitung-rak` | MVP |
| **Laporan** `/laporan` | `RangeFilter`, `JenisToggle` (sachet/kiloan), `MonthlyBarChart`, `OrderGapDots` (jarak pesan per pemesan), `TopProducts`, `ConcentrationCard`, `ProductionRhythm` | `/laporan/*` | MVP (indikator + filter) |
| **Pengaturan** `/pengaturan` | Tab: `BaseNumbers`, `WorkdayPicker`, `RecipeEditor`, `UploadPanel` (benar/salah + laporan baris), `ForecastQuality` (tabel model & MAE), `IntentInfo` | `/pengaturan`, `/produk/:id/resep`, `/unggahan`, `/perkiraan` | MVP |
| **Tanya AI** (panel kanan / sheet HP) | `ChatPanel`, `SuggestedQuestions` per halaman, `IntentTag`, `TypingIndicator`, `AiErrorCard` (Coba lagi) | `/ai/tanya` | MVP |
| **Cara mencoba** `/cara` | Panduan, arti warna, tabel kebiasaan → aplikasi, daftar tugas uji | statis | MVP (panduan wajib) |
| **Login** `/masuk` | form sederhana | `/auth/*` | MVP |
| **Pesanan** `/pesanan` | `OrderList` + `FilterDrawer`, `OrderForm` (pemesan baru, barang, isi dari saran, sama seperti No. X, pengiriman, pembayaran), `InvoiceView` (cetak/PDF via `window.print`), `PaymentForm`, `CancelDialog` | `/pesanan/*` | MS1 |
| **Produksi** `/produksi` | `ProductionCalendar` (bulan), `ProductionList`, `FinishForm` ("Berapa yang jadi?"), `ProductionNotes` | `/produksi/*` | MS1 |
| **Catatan perubahan** `/catatan` | `AuditTimeline` | `/catatan` | MS1 |

Halaman uji/usability (`Cara mencoba` versi tugas + rating) cukup dipakai saat sesi uji; tidak perlu backend (salin ke WA).

---

## 5. Perkiraan permintaan (DS)

### 5.1 Pertanyaan bisnis (untuk README/notebook DS)

1. Racikan mana yang permintaannya naik/turun dibanding 3 bulan terakhir?
2. Berapa sachet per racikan yang kira-kira dipesan 30 hari ke depan, dan seberapa yakin?
3. Seberapa tergantung usaha pada satu pemesan (Kedai Purnama)?
4. Tiap pemesan biasanya pesan lagi setelah berapa hari?
5. Berapa kali produksi per bulan yang aman terhadap masa simpan 30 hari?
6. Berapa omzet per bulan/racikan/pemesan, dan berapa yang belum lunas?

### 5.2 Model yang dibuat

Model di sini adalah cara menghitung perkiraan dari data sebelumnya. **Baseline** adalah cara sederhana yang menjadi pembanding; model yang lebih rumit harus dibuktikan hasilnya lebih baik. **MAE** menunjukkan rata-rata selisih perkiraan dan kenyataan dalam sachet; semakin kecil semakin baik. **WAPE** menunjukkan total kesalahan dibanding total aktual dalam bentuk proporsi. **Backtest walk-forward** berarti mencoba memperkirakan periode berikutnya memakai data yang tersedia sebelum periode tersebut, lalu membandingkannya dengan angka sebenarnya.

| # | Model | Jenis | Output dipakai di | Prioritas |
|---|---|---|---|---|
| F1 | **Perkiraan 30 hari per racikan** | Forecasting | Beranda, Perkiraan, Saran produksi | **MVP: baseline** · MS1: perbandingan penuh |
| F2 | **Pola jarak pesan per pemesan** | Statistik deskriptif (bukan ML) | "Kemungkinan pesan 14 hari", Laporan, Tanya AI | MVP |
| F3 | **Kisaran perkiraan** (bawah–atas) | Interval dari residual backtest | `RangeBar`, "Seberapa bisa dipercaya" | MVP |
| F4 | Isi pesanan otomatis ("Isi dari saran") | Rata-rata 3 nota terakhir pemesan | OrderForm | MS1 |
| F5 | Deteksi pesanan tidak biasa | Anomali (z-score / IQR per pemesan × racikan) | Peringatan di OrderForm | MS3 (opsional, kalau juri minta model tambahan) |

**F1 detail.** Data hanya ±5,5 bulan (Jun–Nov 2026) → **bulanan cuma 5–6 titik per racikan**. Jadi:
- Agregasi **mingguan** per racikan (±24 titik), forecast 4–5 minggu, lalu dijumlah jadi 30 hari.
- Kandidat (dibandingkan dengan metrik sama):
  1. **Naive/MA-3** (rata-rata 3 bulan) = baseline wajib
  2. **Holt / Simple Exponential Smoothing** (statsmodels)
  3. **Regresi (Ridge / LightGBM kecil) mingguan** dengan fitur: lag 1–4, rolling mean, minggu ke-n dalam bulan, `hari_sejak_pesan_terakhir_pemesan_terbesar`, jumlah pemesan aktif, share racikan
  4. (Opsional) model **global** semua racikan sekaligus dengan `produk_id` sebagai fitur supaya data tidak terlalu tipis
- **Evaluasi:** backtest walk-forward; holdout **Okt–Nov** (tidak dipakai training). Metrik: **MAE (sachet)** dan **WAPE**. Simpan juga `novFc` vs aktual November untuk ditampilkan di drawer.
- **Racikan baru** (Raga Prima, < 2 bulan data) → status `belum` ("Belum bisa diperkirakan"), tidak dipaksa.
- **Keterbatasan jujur** di README & UI: data pendek, kebutuhan kafe sendiri tidak tercatat, lonjakan Sep/Okt.

**F2 detail.** Per pemesan: urutkan tanggal nota → selisih hari → min, max, rata-rata, median → `berikutnya = terakhir + median`. Pemesan dengan < 3 nota → "belum ada pola".

### 5.3 Membersihkan dan menyiapkan data (tugas utama DS)

- Ambil hanya sheet `Dtl_Pesanan`, header di baris 3
- Normalisasi nama ("Racikan Utama Saga" → `SA`), mapping ke `produk.id`
- Buang baris non-produk (Apron/Celemek, dst.)
- Pisah unit Pcs (sachet) vs Kg (kiloan), 12 jenis Add Ons → `AO`
- Abaikan kolom Invoice (`#N/A`); bangun `no_pesan` dari No. Pesan
- Anonimkan pemesan → kode + nama area
- **Validasi:** total per bulan dicocokkan ke spreadsheet asli (Jun 1.000 · Jul 11.235 · Agu 22.094 · Sep 33.580 · Okt 11.768 · Nov 27.190)

### 5.4 Kontrak FastAPI `/forecast`

```http
POST /forecast
{ "orders": [{"tanggal":"2026-11-26","produk_id":"AL","qty":1000}], "horizon_hari": 30, "model": "auto" }
→ 200
{ "model":"holt", "data_sampai":"2026-12-12",
  "metrik": {"mae": 640, "wape": 0.21, "pembanding": [{"model":"ma3","mae":910},{"model":"ridge","mae":700}]},
  "hasil": [{"produk_id":"AL","perkiraan":3500,"bawah":2800,"atas":4300,"mae":600,"tren":"naik","status":"ok"},
            {"produk_id":"RP","perkiraan":null,"status":"data_kurang"}] }
```
Express memanggil endpoint ini saat `POST /perkiraan/refresh` (dipicu setelah unggah sukses, atau tombol manual), lalu menyimpan hasilnya ke `forecast_run` + `forecast`. Halaman membaca dari DB, jadi **app tetap jalan saat FastAPI tidur/gagal** (pakai run terakhir + label tanggal).

---

### 5.5 Kalender kejadian & cuaca (faktor luar)

**Tujuan:** perkiraan ikut mempertimbangkan hal di luar riwayat pesanan, yaitu **kejadian** (Ramadan, Lebaran, libur sekolah, akhir tahun) dan **cuaca** di area pemesan (hujan, suhu). Hasilnya juga dipakai untuk menjelaskan angka ke admin, misalnya "Mendekati Ramadan, perkiraan +12%".

**Prioritas:** kalender kejadian dulu (MS1), cuaca menyusul (MS1 akhir, atau MS3 kalau waktu habis). Kejadian lebih mudah dijelaskan, tidak butuh API, dan efeknya kemungkinan lebih besar daripada cuaca untuk pemesan mitra yang restock tiap 2–4 minggu.

**Aturan kejujuran (wajib ditulis di README DS):** dataset proyek sintetis. Kalau efek kejadian/cuaca ditanam oleh generator, model pasti bisa menemukannya kembali. Jadi hasil di data sintetis hanya membuktikan **pipeline berjalan dan model mampu menangkap pola yang ditanam**, bukan bukti bahwa cuaca atau Ramadan berpengaruh pada pesanan Boja. Pengaruh nyata baru bisa diuji dengan data asli yang mencakup ≥1 tahun penuh.

#### 5.5.1 Data yang dibutuhkan

| Data | Sumber | Bentuk | Catatan |
|---|---|---|---|
| Kalender kejadian | Dibuat manual oleh DS dari SKB 3 Menteri (libur nasional & cuti bersama), kalender Kemenag (Ramadan/Idulfitri/Iduladha), kalender pendidikan | `kalender_kejadian.csv` | Rentang = seluruh periode data sintetis + 6 bulan ke depan |
| Lokasi area | Ditentukan tim | `area_lokasi.csv` | Data sintetis memakai enam kota acuan (Palembang, Padang, Bengkulu, Dumai, Tanjungpinang, Bukittinggi) yang dipilih karena tidak muncul di workbook sumber. Cuaca diambil dari koordinat kota tersebut dan diberi label "lokasi acuan, bukan lokasi pemesan" |
| Cuaca historis | [Open-Meteo Historical API](https://open-meteo.com/en/docs/historical-weather-api), gratis, tanpa API key | `cuaca_harian.csv` → `cuaca_mingguan.csv` | `GET https://archive-api.open-meteo.com/v1/archive?latitude=..&longitude=..&start_date=..&end_date=..&daily=precipitation_sum,temperature_2m_max,temperature_2m_min&timezone=Asia/Jakarta` |
| Ramalan cuaca | [Open-Meteo Forecast API](https://open-meteo.com/en/docs) | disimpan ke DB | `GET https://api.open-meteo.com/v1/forecast?...&daily=...&forecast_days=16`. Lewat 16 hari → pakai **normal iklim** (rata-rata minggu yang sama tahun-tahun sebelumnya) |

Open-Meteo gratis untuk pemakaian non-komersial dengan batas pemanggilan harian. Kita cukup memanggilnya **sekali sehari per area** (4–6 area), jauh di bawah batas. Cantumkan sumbernya di README (syarat checklist Gen AI/DS).

Perkiraan tanggal Ramadan & Idulfitri untuk rentang data (cek ulang ke tanggal resmi sebelum dipakai):

| Tahun | Ramadan (±) | Idulfitri (±) |
|---|---|---|
| 2024 | 11 Mar – 9 Apr | 10 Apr |
| 2025 | 1 Mar – 30 Mar | 31 Mar |
| 2026 | 18 Feb – 19 Mar | 20 Mar |
| 2027 | 8 Feb – 9 Mar | 10 Mar |

#### 5.5.2 Fitur untuk model (mingguan, per racikan)

| Fitur | Cara hitung | Alasan |
|---|---|---|
| `minggu_ramadan` | 1 jika ≥4 hari minggu itu jatuh di Ramadan | Pola konsumsi berubah |
| `minggu_ke_lebaran` | jarak (minggu) ke Idulfitri berikutnya, dipotong di 0–8; di luar itu 9 | Mitra biasanya stok **2–4 minggu sebelum** Lebaran, bukan pada minggunya |
| `minggu_setelah_lebaran` | 1 untuk 1–2 minggu sesudah Idulfitri | Biasanya sepi |
| `minggu_libur` | jumlah hari libur nasional/cuti bersama di minggu itu (0–7) | Hari kerja pemesan & produksi berkurang |
| `akhir_tahun` | 1 untuk minggu 50–52 | Liburan & tutup buku |
| `hujan_mm_w` | Σ hujan seminggu per area, ditimbang porsi sachet area itu untuk racikan tsb. | Satu angka cuaca per racikan |
| `hari_hujan_w` | jumlah hari dengan hujan ≥1 mm, ditimbang sama | Lebih stabil daripada total mm |
| `suhu_maks_w` | rata-rata suhu maksimum, ditimbang sama | |
| lag cuaca | fitur cuaca digeser 1, 2, 3 minggu | Efek ke pesanan mitra datang terlambat |

Aturan anti-bocor: fitur untuk minggu *t* hanya boleh memakai cuaca **sampai minggu t−1** (atau ramalan, bukan cuaca aktual minggu t). Saat backtest, cuaca masa depan diganti normal iklim/ramalan supaya evaluasi sama dengan kondisi produksi.

#### 5.5.3 Eksperimen yang wajib dilaporkan

| Varian | Fitur | Dibandingkan dengan |
|---|---|---|
| A | Fitur dasar F1 saja | – (pembanding) |
| B | A + kalender kejadian | A |
| C | B + cuaca | B |

Metrik dan periode uji sama dengan F1 (backtest walk-forward, MAE & WAPE), ditambah **MAE khusus minggu kejadian** (minggu Ramadan & 4 minggu sebelum Lebaran), karena di situlah fitur kejadian seharusnya membantu. Varian dipakai di produksi **hanya kalau MAE keseluruhan tidak memburuk dan MAE minggu kejadian membaik**. Kalau cuaca tidak membantu, tetap ditulis di README sebagai "dicoba, tidak dipakai, alasannya".

Tambahan khusus data sintetis: bandingkan efek yang ditemukan model (koefisien / feature importance / selisih prediksi dengan-tanpa fitur) dengan **`efek_tertanam.json`** yang ditulis generator. Cocok = pipeline benar.

#### 5.5.4 Generator data sintetis

`ds/scripts/buat_sintetis.py` membuat riwayat Des 2023 – Des 2026 (3× Ramadan) dan **sudah menanam efek kejadian** (stok sebelum Lebaran, sepi sesudahnya, Desember, tren per racikan; parameter di `pola_tanam.json`, tanggal di `kalender_kejadian.csv`). **Cuaca belum ditanam.** Rumus acuan bila cuaca ditambahkan:

```
sachet[racikan, pemesan, minggu] =
    dasar[racikan, pemesan] × tren
  × efek_kejadian(minggu, racikan)          ← mis. 3 minggu sebelum Lebaran +X%, Ramadan +Y%, sesudah Lebaran −Z%
  × efek_cuaca(hujan area pemesan, lag 1–2) ← mis. per 50 mm hujan/minggu +W% untuk racikan "hangat"
  × noise
→ dipecah jadi nota sesuai pola jarak pesan pemesan, qty kelipatan 500
```
- Cuaca yang dipakai generator adalah **cuaca historis asli** Open-Meteo untuk kota acuan area, supaya pola musim realistis.
- Nilai X, Y, Z, W ditanyakan dulu ke klien ("biasanya ramai kapan, racikan apa?"). Kalau belum ada jawaban, pakai angka kecil yang masuk akal dan tandai **[ASUMSI]**.
- Efek dibedakan per racikan (mis. Jahe Hangat/Temulawak lebih peka hujan; Kunyit Asam lebih naik sebelum Lebaran), supaya model tidak sekadar belajar "semua naik".
- Generator menulis `efek_tertanam.json` (nilai efek, racikan yang terkena, seed). Seed tetap; jalankan ulang harus menghasilkan file yang sama.

#### 5.5.5 Penyimpanan, alur, dan tampilan

Tabel baru (lihat ERD §2.2): `kalender_kejadian`, `area_lokasi`, `cuaca_mingguan`.

```
Cron harian 03.00 (Express, Render Cron Job / GitHub Actions)
  → Open-Meteo forecast per area_lokasi → upsert cuaca_mingguan (sumber=ramalan)
  → minggu yang sudah lewat diganti cuaca aktual (sumber=aktual) dari archive API
Express POST /perkiraan/refresh
  → kirim ke FastAPI: orders + kejadian (≤ 6 bulan ke depan) + cuaca_mingguan
FastAPI /forecast
  → hasil per produk + faktor[] (kejadian/cuaca mana yang menggeser perkiraan, berapa persen)
```

| Bagian | Yang ditambahkan |
|---|---|
| Express | `GET /kalender-kejadian`, `POST /kalender-kejadian`, `PATCH /kalender-kejadian/:id` (alasan wajib), `GET /cuaca?area&dari&sampai`, job `cuaca:tarik` |
| FastAPI `/forecast` | request menerima `kejadian[]` dan `cuaca[]` (opsional; tanpa itu model varian A dipakai); response `hasil[].faktor[]` |
| Halaman Perkiraan (drawer "Kenapa angkanya segini") | baris faktor: "Mendekati Lebaran (3 minggu lagi): +12%", "Musim hujan di Area Demo B: +4%" |
| Beranda | satu peringatan kalau ada kejadian dalam 6 minggu: "Ramadan mulai ±8 Feb. Biasanya pesanan naik 2–4 minggu sebelumnya." |
| Pengaturan | tab **Kalender kejadian**: daftar, tambah, ubah (misal tanggal resmi Lebaran berubah); lokasi acuan per area |
| Produksi | hari libur di `kalender_kejadian` (jenis `libur_nasional`) otomatis jadi `pengaturan.libur` untuk hitung jadwal |
| Tanya AI | konteks perkiraan ikut membawa `faktor[]`, jadi AI bisa menjawab "kenapa bulan depan naik?" tanpa mengarang. Tambah contoh intent `data_perkiraan` soal kejadian/cuaca |

Kalau Open-Meteo gagal: pakai cuaca terakhir yang tersimpan + normal iklim, tandai `meta.cuacaBasi=true`, perkiraan tetap jalan. Cuaca tidak boleh membuat fitur utama berhenti.

## 6. AI (Gen AI)

### 6.1 Daftar fitur AI

| # | Fitur | Teknik | Prioritas |
|---|---|---|---|
| A1 | **Klasifikasi intent pertanyaan admin** (model yang dilatih) | TF-IDF + LogReg **vs** IndoBERT-lite / TF-IDF + SVM, F1 makro | **MVP** (main: model + preprocessing + bandingkan ≥2) |
| A2 | **Tanya AI: penjelas angka** | Gemini + prompt terstruktur; konteks = JSON dari `/saran-produksi`, `/perkiraan`, `/hitung`, `/laporan` | **MVP** (main: generatif API proprietary) |
| A3 | **Tolak di luar konteks** | Intent `luar` + guard di prompt; uji ≥10 pertanyaan | MVP (murah, sekalian) |
| A4 | **Routing intent → alur** | 6 intent → 6 jalur (§6.2, §6.2c) | MS2 |
| A5 | **RAG** panduan & SOP | Gemini `text-embedding-004` (atau `multilingual-e5-small`) + ChromaDB | MS2 |
| A6 | Riwayat AI di DB | tabel `ai_riwayat` | MVP (Express yang simpan) |
| A7 | Ringkasan pagi "Hari ini & besok" via bot Telegram | Telegram Bot API + `/ask` | MS3 |
| A8 | Tempel chat WA → draf pesanan | LLM structured output (JSON schema) → user konfirmasi | Backlog |

### 6.2 Intent (minimal 4)

Mockup v13 memakai 4 golongan. Untuk memenuhi side quest "≥4 intent + routing", petakan begini:

| Intent | Contoh | Alur |
|---|---|---|
| `data_produksi` (saran produksi & bahan) | "Kenapa Rempah Pagi harus dibuat 3.000?", "Jahe merah perlu berapa kg?" | Ambil JSON saran/hitung dari Express → LLM merangkum |
| `data_perkiraan` (perkiraan & pola) | "Racikan apa yang paling naik?", "Kapan Warung Lentera pesan lagi?" | Ambil JSON perkiraan/pola → LLM merangkum |
| `data_bisnis` (riwayat & keuangan) | "Omzet bulan ini berapa?", "Siapa yang belum bayar?" | Ambil JSON laporan/pesanan/pembayaran → LLM merangkum |
| `cara_sop` (cara pakai, SOP) | "Gimana cara koreksi nota?", "Bubuk tahan berapa lama?" | **RAG** |
| `data_resep` (minta resep/takaran) | "Resep Rempah Pagi apa?", "Takaran jahe per sachet berapa?" | Jawaban template dari `resep_bahan`, tanpa LLM (§6.2a) |
| `luar` (di luar konteks) | "Resep rendang", "Harga bitcoin" | Tolak sopan + contoh pertanyaan |

Aturan batas `data_bisnis` vs `data_perkiraan`: jawaban yang dihitung langsung dari nota/catatan (riwayat, rekap, rata-rata, pelanggan terbesar/lama tidak order) = `data_bisnis`; jawaban yang butuh keluaran model (ke depan, kapan pesan lagi, musim yang akan datang, akurasi perkiraan) = `data_perkiraan`.

Keputusan: intent `masalah` (pencatatan keluhan) diganti `data_bisnis`; aplikasi belum mencatat keluhan lewat Tanya AI. Keluhan yang berbentuk pertanyaan cara ("sealer nggak rata, harus gimana?") masuk `cara_sop`.

### 6.2a Pertanyaan resep (dijawab tanpa LLM)

Untuk saat ini resep boleh ditanyakan lewat Tanya AI karena pemakainya owner. Resep tetap **tidak dikirim ke LLM**: jawaban disusun aplikasi langsung dari `resep_bahan`.

- **Intent `data_resep`:** pertanyaan komposisi, takaran per sachet/kg, atau perbandingan bahan dirutekan ke jawaban template dari database, misalnya "Rempah Pagi per sachet: jahe merah 1,5 g, kunyit 1 g, kayu manis 0,5 g, gula aren 2 g." Tidak memanggil Gemini; `sumber` diisi `["resep"]`.
- **Aturan data:** `resep_bahan` tidak pernah masuk prompt LLM maupun dokumen RAG. Untuk pertanyaan produksi, LLM hanya menerima total hasil `hitung` (mis. "jahe merah 2,25 kg").
- **Alasan:** prompt di Gemini API tier gratis dapat dipakai penyedia untuk pengembangan produk (cek ulang ketentuan terbaru sebelum resep asli dimasukkan). Selama memakai tier gratis, resep asli tidak boleh lewat LLM.
- **Nanti, bila akun lebih dari satu:** tambahkan PIN owner yang diperiksa backend di jendela terpisah (bukan diketik di chat), akses terbuka sementara, dan tercatat di `catatan`.
- **Uji:** recall `data_resep` di test set tinggi; pastikan log permintaan ke Gemini tidak pernah memuat isi `resep_bahan`.

### 6.2b Pertanyaan ambigu

Tidak ada kelas "ambigu". Keputusan diambil dari skor model:

| Kondisi | Tindakan |
|---|---|
| Skor intent teratas ≥ 0,60 | Jalankan alur intent itu. |
| Skor teratas < 0,60, atau selisih dua teratas < 0,15 | Tanya balik dengan 2 pilihan tombol dari dua intent teratas, mis. "Maksudnya: *Saran produksi* atau *Perkiraan pesanan*?" Tidak memanggil LLM. |
| Skor `luar` teratas dan ≥ 0,60 | Tolak sopan + contoh pertanyaan. |

- Kalimat pendek tapi masih bisa ditebak ("omset?", "bikin brp") tetap diberi label kelasnya di dataset, supaya model belajar menebak.
- Kalimat yang sama sekali tidak jelas ("itu gimana", "yang tadi") tidak dimasukkan ke `luar`; biarkan ambang skor yang memicu tanya balik. Bila ada `halaman` aktif, pilihan tombol bisa diurutkan sesuai halaman itu.
- Angka 0,60/0,15 adalah titik awal; setel ulang dari kurva skor di test set dan catat di README AE.

### 6.2c Data per intent dan pengenalan isi pertanyaan

Model intent hanya memilih jalur. Express yang mengambil data lewat endpoint/query yang sudah ada, lalu mengirim **hanya** field untuk intent itu ke `/ask`. LLM tidak pernah menulis SQL.

| Intent | Sumber data di Express | Field `konteks` ke `/ask` | Penyusun jawaban |
|---|---|---|---|
| `data_produksi` | `GET /saran-produksi`, `POST /hitung-produksi` (bila ada jumlah di pertanyaan), `GET /pengaturan` | `saran`, `hitung` (total bahan saja), `pengaturan` | Gemini merangkum; fallback template |
| `data_perkiraan` | `GET /perkiraan[/:produkId]`, `GET /laporan/pola-pemesan` | `perkiraan`, `faktor[]`, `polaPemesan` | Gemini merangkum; fallback template |
| `data_bisnis` | `GET /laporan?dari&sampai`, `GET /pesanan?pemesanId&dari&sampai&kirim&bayar` | `ringkasan` (omzet, nota, piutang), `pesanan[]` (maks 20 baris, tanpa nomor telepon) | Gemini merangkum; fallback template |
| `cara_sop` | RAG ChromaDB atas dokumen panduan/SOP | `potongan[]` + judul sumber | Gemini menjawab dari potongan |
| `data_resep` | `GET /produk/:id/resep` | — (tidak dikirim) | Template di Express, tanpa LLM (§6.2a) |
| `luar` | — | — | Teks tetap + contoh pertanyaan |
| skor rendah | — | — | Tombol tanya balik (§6.2b) |

**Pengenalan isi pertanyaan (tanpa model tambahan).** Sebelum mengambil data, Express mengisi filter dari teks pertanyaan:

- **Produk:** cocokkan teks (huruf kecil, tanpa tanda baca) dengan `produk.nama` dan `produk.alias`, termasuk bentuk pendek ("rempah pagi", "kopi rempah"). Toleransi salah ketik ringan (jarak edit ≤ 2 untuk kata ≥ 5 huruf).
- **Pemesan dan kota:** cocokkan dengan `pemesan.nama` dan `pemesan.area` dengan cara yang sama.
- **Waktu:** kamus kata waktu → rentang tanggal, dihitung dari tanggal hari ini (zona Asia/Jakarta):

| Kata | Rentang |
|---|---|
| hari ini, tadi | hari ini |
| kemarin, kmrn | kemarin |
| minggu ini / pekan ini | Senin minggu ini – hari ini |
| minggu lalu, minggu kmrn | Senin–Minggu minggu sebelumnya |
| bulan ini, bln ini | tanggal 1 – hari ini |
| bulan lalu, bln lalu, bulan kemarin | bulan sebelumnya penuh |
| tahun ini / tahun lalu | 1 Jan – hari ini / tahun sebelumnya penuh |
| N hari terakhir, 7 hari terakhir | hari ini − N + 1 – hari ini |
| bulan depan, 30 hari ke depan | hanya untuk `data_perkiraan` |
| nama bulan ("Desember", "Maret 2025") | bulan tersebut |

- **Angka jumlah** ("1.500 sachet", "20 kg", "3rb") untuk `data_produksi` → dikirim ke `POST /hitung-produksi`.
- Bila tidak ada filter yang cocok, pakai bawaan: semua produk/pemesan, bulan ini (bisnis) atau 30 hari ke depan (perkiraan). Sebutkan filter yang dipakai di jawaban ("Untuk bulan ini, …") supaya admin bisa mengoreksi.
- Bila nama cocok lebih dari satu (mis. "kunyit asam" sachet dan "Bubuk Kunyit Asam"), tanya balik dengan tombol, sama seperti §6.2b.
- Hasil pengenalan disimpan di `ai_riwayat` (kolom JSON `filter`) agar salah tangkap mudah dilacak.

### 6.3 Kumpulan contoh pertanyaan untuk intent

AE dan DS menyepakati contoh pertanyaan dan labelnya. Misalnya, “berapa bahan untuk produksi?” diberi label `data_produksi`. Model belajar dari contoh tersebut, lalu diuji dengan pertanyaan yang belum pernah dipakai saat pelatihan.

- Sumber: pertanyaan nyata dari notula/wawancara + **parafrase buatan tim** (diberi label `sumber=buatan`). Target ±60–100 per kelas.
- Preprocessing: lowercase, normalisasi singkatan (`brp→berapa`, `gmn→gimana`, `stok/stock`), hapus tanda baca, stopword ringan, angka → token `<NUM>`, nama racikan → `<RACIKAN>` (supaya model tidak hafal nama).
- **Split stratified 80/20 sebelum augmentasi** (cegah kebocoran); augmentasi hanya di train.
- Cek keseimbangan kelas → `class_weight='balanced'` atau tambah contoh.
- Tuning: `C`, n-gram (1–2 kata, 3–5 char), max_features. Tulis pengaruhnya di README.
- Metrik: F1 makro + confusion matrix di test set tersisih.

### 6.4 Kontrak FastAPI `/classify` dan `/ask`

```http
POST /classify   { "text": "brp kg jahe buat produksi ini?" }
→ { "intent": "data_produksi", "skor": 0.91, "model": "tfidf-logreg-v2" }

POST /ask
{ "pertanyaan": "Kenapa Rempah Pagi harus dibuat?", "halaman": "beranda",
  "konteks": { "saran": [...], "pengaturan": {...}, "hitung": {...} } }   // diisi Express dari DB
→ 200 { "intent":"data_produksi", "jawaban":"Rempah Pagi perlu dibuat 3.000 sachet karena …",
        "sumber":["saran-produksi","pengaturan"], "status":"ok" }
→ 200 { "intent":"luar", "jawaban":"Maaf, saya hanya bisa membantu …", "status":"ditolak" }
→ 429 { "error": {"code":"AI_QUOTA", "message":"Kuota AI hari ini habis"} }
→ 504 { "error": {"code":"AI_TIMEOUT"} }
```

### 6.5 Prompt (ringkas)

- **System:** peran "asisten admin Boja Factory", bahasa Indonesia santai-sopan seperti di mockup, **dilarang membuat angka yang tidak ada di KONTEKS**, wajib sebut sumber, maksimal 4 kalimat + poin, tolak di luar topik.
- **Few-shot:** 3–4 contoh tanya-jawab dengan gaya kalimat mockup ("Rempah Pagi perlu dibuat **3.000 sachet** karena: • …").
- **Validasi output:** angka di jawaban dicek ada di konteks (regex sederhana); kalau ada angka asing → jawab ulang/turunkan ke template. Ini yang jadi pembeda "grounded".
- **Fallback:** kalau Gemini gagal, `/ask` untuk intent data tetap bisa mengembalikan **jawaban template** (seperti `aiAnswer()` di mockup) → user tetap dapat angka.

### 6.6 RAG (MS2)

- Dokumen: panduan aplikasi (dari halaman Cara mencoba), SOP produksi & penyimpanan (notula kunjungan), penjelasan rumus. **Resep tidak dimasukkan** (rahasia).
- Chunk ±400 token, overlap 50; ChromaDB persisten di disk FastAPI (atau rebuild saat start, dokumennya kecil).
- Top-k 3, jawaban wajib mengutip judul dokumen.

### 6.7 Perbandingan ≥2 model (README Gen AI)

| Yang dibandingkan | Metrik |
|---|---|
| Intent: TF-IDF+LogReg vs TF-IDF+SVM vs IndoBERT-lite | F1 makro, latensi, ukuran model |
| (Tambahan) Tanya AI: prompt zero-shot vs few-shot | % jawaban dengan angka benar (dari 20 soal), % tolak benar (dari 10+ di luar konteks) |

---

## 7. Integrasi & API eksternal

| Integrasi | Untuk | Prioritas | Catatan |
|---|---|---|---|
| **Gemini API** (generation + embedding) | Tanya AI, RAG | MVP | free tier; tangani 429 |
| **Neon** | DB | MVP | |
| Upload Excel (`exceljs` / `xlsx` di Express) | Impor riwayat | MVP | Hanya baca `Dtl_Pesanan`, abaikan sheet lain |
| Export Excel format Dtl_Pesanan | Tim lain tetap bisa pakai sheet | MS1 | |
| Cetak/PDF nota | Nota | MS1 | CSS `@media print` + `window.print()`, tanpa library |
| **Open-Meteo** (historis + ramalan) | Fitur cuaca untuk perkiraan (§5.5) | MS1 akhir / MS3 | Gratis, tanpa key, non-komersial; tarik sekali sehari per area lewat cron |
| Kalender kejadian (manual dari SKB 3 Menteri & Kemenag) | Fitur kejadian untuk perkiraan & hari libur produksi (§5.5) | MS1 | Tidak butuh API |
| **Telegram Bot API** | Ringkasan pagi + tanya dari HP | MS3 | Gratis; side quest "kanal UMKM" |
| API ongkir (mis. RajaOngkir / Binderbyte) | Ongkir otomatis di form pesanan | MS3 | Mockup sudah ada tarif contoh; fallback input manual |
| Google Calendar | Sinkron jadwal produksi | Backlog | Butuh OAuth; di mockup masih tombol tiruan |
| WhatsApp Cloud API | Kanal WA | Backlog | Nomor uji gratis, setup berat |

---

## 8. Urutan pengerjaan dan prioritas

### MVP (Minggu 1–2): semua **Main Quest** hijau

Target: alur **unggah data → perkiraan → isi gudang → Perlu dibuat → Hitung bahan & jadwal → Tanya AI** jalan online, termasuk di HP.

| Peran | Pekerjaan | Checklist yang tertutup |
|---|---|---|
| **Semua** | Hari 1–2: sepakati `openapi.yaml` (§3, §5.4, §6.4), format CSV, kode error | Kontrak API (side, tapi dikerjakan duluan) |
| **DS** | Wrangling `Dtl_Pesanan` → CSV bersih + kamus data; EDA + jawab 6 pertanyaan bisnis; F2 pola pemesan; **F1 baseline (MA-3 + Holt)** + kisaran; validasi total bulanan | DS main: semua 7 item |
| **AE** | Dataset intent + preprocessing; latih **2 model intent**, tabel perbandingan; FastAPI `/classify`, `/ask` (Gemini + prompt + tolak luar konteks), `/forecast` (bungkus model DS); README masalah & sumber data | Gen AI main: semua 7 item |
| **FS** | Repo + CI deploy; migrasi tabel master/gudang/forecast/unggahan/pengaturan/ai_riwayat/catatan; modul `pengaturan, master, unggah, gudang, perkiraan, saran, hitung, laporan (ringkasan+pola), ai`; halaman Beranda, Perkiraan, Hitung, Isi gudang, Laporan (indikator+filter), Pengaturan, Tanya AI, Cara mencoba, Login; toast/skeleton/error di semua aksi | FS main: semua 6 item |

MVP dianggap selesai jika: bisa dibuka publik di HP, data tersimpan, unggah file salah → pesan jelas, AI gagal → kartu "Coba lagi" dan angka tetap tampil.

### MS1 (Minggu 3): pencatatan operasional + kualitas model

| Peran | Pekerjaan | Side quest |
|---|---|---|
| FS | Modul & halaman **Pesanan** (catat, koreksi, batal, kirim, bayar, nota cetak, unduh Excel), **Produksi** (simpan dari Hitung, kalender, mulai/selesai/batal, catatan), **Catatan perubahan**; Joi di semua POST/PATCH; view `v_isi_gudang` pakai pesanan & produksi | Joi, data persisten, decoupled/Vite/Express/Axios/CSS framework, hasil DS tampil di fitur |
| DS | F1 lengkap: regresi mingguan + feature engineering, backtest walk-forward, tabel MAE/WAPE 3 model, pilih terbaik; F4 isi dari saran; halaman Laporan lengkap (produk teratas, ritme produksi); **kalender kejadian + cuaca (§5.5), eksperimen A/B/C** | Model prediksi, feature engineering, uji data tersisih, bandingkan model, integrasi dasbor ke web, unggah file |
| AE | Tuning intent + augmentasi (catat pengaruhnya), cek keseimbangan kelas, uji 10+ di luar konteks → README; validasi angka di output; fallback template; Swagger FastAPI | Keseimbangan kelas, tuning, uji test set, prompt terstruktur, tolak luar konteks, handle kuota/lambat, Swagger |

### MS2 (Minggu 4 awal): intent routing + RAG

- AE: 5 intent → routing (§6.2), RAG ChromaDB + embedding
- FS: tampilkan intent & sumber di chat, `GET /ai/riwayat`
- Side quest tertutup: **RAG**, **intent ≥4 + routing**, riwayat Gen AI di DB

### MS3 (Minggu 4 akhir, kalau waktu ada)

- Bot Telegram ringkasan pagi + `/tanya` (kanal UMKM)
- API ongkir di form pesanan
- F5 deteksi pesanan tidak biasa (model tambahan)
- Polishing responsif, aksesibilitas, sesi usability test pakai halaman Cara mencoba

### Backlog (sengaja tidak dikerjakan)

- Tempel chat WA → draf pesanan (A8): menarik, tapi kalau salah baca, datanya jadi kotor
- Google Calendar sync, WhatsApp Cloud API
- Multi-user & role pemilik/admin, persetujuan koreksi
- Modul kas/gaji/hutang/konsinyasi (beda masalah, data sensitif)
- SLM lokal (server gratis tidak kuat; disebut sebagai keterbatasan)
- Kirim sebagian per baris

---

## 9. Pemetaan checklist → milestone

| Quest | Item | Milestone |
|---|---|---|
| **FS main** | Masalah jelas · ≥2 fitur (Saran produksi, Hitung bahan & jadwal, Isi gudang) · hasil sesuai input · tanda berhasil/gagal/proses · panduan · online + HP | MVP |
| FS side | Mockup sebelum dev · Git/GitHub · kontrak API disepakati | MVP (sudah/hari 1) |
| FS side | Decoupled · Vite · Express `/api/v1` · Tailwind+shadcn · Axios · persisten · Gen AI lewat backend · riwayat AI di DB · deploy free tier · error jelas | MVP |
| FS side | Joi di semua endpoint tulis · hasil DS di fitur (lengkap) · responsif dengan keputusan desain | MS1 |
| **Gen AI main** | README masalah · model dari data DS · preprocessing · sumber dicantumkan · fitur generatif API proprietary · bandingkan ≥2 model · FastAPI serving | MVP |
| Gen AI side | Keseimbangan kelas · tuning/augmentasi · uji test set · prompt terstruktur · tolak luar konteks (≥10 uji) · kontrak API · handle kuota/lambat · Swagger | MS1 |
| Gen AI side | RAG · intent ≥4 + routing | MS2 |
| Gen AI side | Kanal Telegram | MS3 |
| Gen AI side | Model tambahan (sentimen) | ⏭️ tidak ada data ulasan; ganti F5 anomali di MS3 |
| **DS main** | Masalah + peran data · pertanyaan bisnis · wrangling · analisis + penjelasan · temuan & rekomendasi · data untuk tim + cara pakai · cek ketepatan | MVP |
| DS side | Dasbor interaktif (halaman Laporan di web) · indikator + filter · unggah file · data primer · kamus data · format data disepakati | MVP |
| DS side | Model forecasting · feature engineering · uji data tersisih · bandingkan & keterbatasan · integrasi prediksi ke web · split anti-bocor · integrasi dasbor ke web | MS1 |

---

## 10. Risiko utama

| Risiko | Mitigasi |
|---|---|
| Deployment publik dipakai orang asing (kuota Gemini/ongkir habis, data demo dirusak) | Login wajib, rate limit per endpoint, `X-Internal-Key` ke FastAPI, reset demo harian (§3.2) |
| Data cuma ±5,5 bulan → perkiraan kasar | Mingguan + kisaran + status "belum" + kalimat jujur di UI; baseline MA-3 tetap jadi pembanding |
| Cakupan v13 (pesanan, nota, produksi, kalender) terlalu besar untuk 4 minggu | MVP **tidak** bergantung pada modul Pesanan/Produksi (pakai unggah Excel). Modul itu baru masuk MS1 |
| FastAPI/Render tidur, Gemini kena kuota | Perkiraan dibaca dari DB (run terakhir); jawaban template sebagai fallback; pesan error dari mockup |
| Kapasitas giling & susut belum pasti | Semua di `pengaturan`, ditandai [ASUMSI] di halaman Cara mencoba (bagian "Apakah anggapan ini benar?") |
| Kebocoran data sensitif | Hanya sheet `Dtl_Pesanan` yang dibaca; nama mitra dianonimkan; resep tidak masuk RAG/LLM |

## 11. Pertanyaan yang perlu diputuskan tim

1. ~~Pesanan dicatat di aplikasi (MS1) atau cukup unggah Excel mingguan?~~ **Diputuskan 18 Des 2026:** pesanan dicatat di aplikasi (MS1). Unggah Excel tetap ada untuk memasukkan riwayat awal. MS1 FS fokus ke Pesanan.
2. Intent final 4 atau 5 kelas?
3. FastAPI digabung satu service (forecast + AI) atau dipisah DS/AE? Usulan: satu service, dua router. Lebih murah di free tier.
4. Kapasitas giling per hari & susut giling asli dari klien?

---

5. Kota acuan cuaca untuk enam kota sintetis, dan nilai efek kejadian/cuaca yang ditanam di data sintetis (tanyakan dulu ke klien: musim ramai kapan, racikan apa).

# Lampiran

## Lampiran A. Contoh request & response API

Semua contoh memakai data dummy (§2.5 dan angka mockup v13). Base URL dari browser: `https://<domain-fe>/api/v1` (path relatif `/api/v1`), diteruskan hosting FE ke Express di Render (K7). Semua body JSON, tanggal `YYYY-MM-DD` (zona Asia/Jakarta), uang dalam **rupiah bulat (int)**, jumlah sachet **int**, kg **number 1 desimal**.

### A.0 Aturan umum (berlaku di semua endpoint)

| Hal | Aturan |
|---|---|
| Sukses | `200` baca/ubah, `201` membuat data baru. Bentuk: `{ "data": ..., "meta": {...} }` |
| Gagal | `{ "error": { "code", "message", "fields"?, "detail"? } }`. `message` **bahasa Indonesia, siap tampil** ke admin (FE tidak perlu menerjemahkan) |
| Auth | Cookie `sid` (JWT httpOnly, §3.2). Tanpa cookie / token kedaluwarsa / `ver` lama → `401 UNAUTHORIZED`. Pengecualian: `/auth/masuk`, `/health`, `/api/docs` |
| Validasi | Joi `abortEarly:false` → semua field yang salah dikirim sekaligus di `fields` |
| Daftar | `?page=1&limit=20` → `meta: { page, limit, total }` |
| Idempotensi | `POST /pesanan` dan `POST /produksi` menerima header `Idempotency-Key` (uuid dari FE) supaya double-klik tidak membuat nota dobel |

Katalog error lengkap:

| HTTP | `code` | Kapan | Pesan contoh (tampil ke admin) | FE melakukan |
|---|---|---|---|---|
| 400 | `VALIDATION_ERROR` | Field kosong/salah format | "Alasan wajib diisi." | Merahkan field dari `fields` |
| 401 | `UNAUTHORIZED` | Belum login / sesi habis | "Sesi berakhir, silakan masuk lagi." | Redirect `/masuk` |
| 404 | `NOT_FOUND` | ID tidak ada | "Nota No. 099 tidak ditemukan." | Toast + kembali ke daftar |
| 409 | `CONFLICT` | Aturan bisnis menolak (stok kurang, status tidak boleh berubah) | "Isi gudang Rempah Pagi kurang 700 sachet." | Tampilkan `detail` di dialog |
| 409 | `DUPLICATE` | No. nota / kode pemesan sudah dipakai | "No. 030 sudah dipakai." | Merahkan field |
| 413 | `FILE_TOO_LARGE` | Unggahan > 5 MB | "File terlalu besar (maks 5 MB)." | Toast |
| 422 | `UPLOAD_INVALID` | Struktur file salah | "Kolom Qty tidak ditemukan …" | Callout merah di panel unggah |
| 429 | `LOGIN_LOCKED` | 5× gagal masuk dalam 15 menit | "Terlalu banyak percobaan. Coba lagi dalam 15 menit." | Disable tombol sampai `Retry-After` |
| 429 | `AI_QUOTA` | Kuota Gemini habis | "Tanya AI sedang tidak bisa menjawab. Kuota hari ini habis." | Kartu "Coba lagi" |
| 429 | `RATE_LIMITED` | Terlalu sering (mis. >20 tanya/menit) | "Terlalu cepat, tunggu sebentar." | Disable tombol 10 dtk |
| 502 | `EXT_API_ERROR` | API ongkir/resi error | "Tarif kurir sedang tidak bisa diambil. Isi ongkir manual." | Tampilkan input manual |
| 503 | `ML_UNAVAILABLE` | FastAPI mati/tidur | "Server perkiraan sedang menyala, coba 1 menit lagi." | Pakai data terakhir |
| 504 | `ML_TIMEOUT` / `AI_TIMEOUT` | > 20 dtk | "Jawaban terlalu lama." | Kartu "Coba lagi" |
| 500 | `INTERNAL` | Bug | "Ada kesalahan di server. Data tidak berubah." | Toast + log `requestId` |

Setiap response membawa header `X-Request-Id`; error 500 juga menaruhnya di `error.detail.requestId` agar mudah dicari di log Render.

### A.1 Auth

```http
POST /auth/masuk
{ "username": "admin", "password": "••••••" }
→ 200  Set-Cookie: sid=<jwt>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=604800
{ "data": { "username": "admin", "nama": "Admin Boja", "demo": true, "kedaluwarsa": "2026-12-24T09:00:00+07:00" } }
→ 400  { "error": { "code": "VALIDATION_ERROR", "message": "Isi nama pengguna dan kata sandi.",
         "fields": { "username": "Wajib diisi", "password": "Wajib diisi" } } }
→ 401  { "error": { "code": "UNAUTHORIZED", "message": "Nama pengguna atau kata sandi salah." } }
       (pesan SAMA untuk username salah maupun sandi salah)
→ 429  Retry-After: 840
       { "error": { "code": "LOGIN_LOCKED", "message": "Terlalu banyak percobaan. Coba lagi dalam 15 menit.",
         "detail": { "cobaLagiDetik": 840 } } }

GET /auth/saya
→ 200 { "data": { "username": "admin", "demo": true, "kedaluwarsa": "2026-12-24T09:00:00+07:00" } }
→ 401 { "error": { "code": "UNAUTHORIZED", "message": "Sesi berakhir, silakan masuk lagi." } }

POST /auth/keluar
→ 200  Set-Cookie: sid=; Max-Age=0; Path=/
{ "data": { "ok": true } }          (tetap 200 walau belum masuk)

GET /api/v1/health                   (tanpa sesi)
→ 200 { "data": { "ok": true, "db": "ok", "ml": "tidur|ok|gagal", "versi": "1.3.0" } }

Endpoint lain tanpa sesi:
GET /api/v1/gudang
→ 401 { "error": { "code": "UNAUTHORIZED", "message": "Sesi berakhir, silakan masuk lagi." } }

FastAPI tanpa / salah X-Internal-Key:
POST {ML_URL}/ask
→ 401 { "detail": "invalid internal key" }      (Express mengubahnya jadi 503 ML_UNAVAILABLE + log error konfigurasi)
```
Tidak ada endpoint ganti sandi atau daftar akun (K2, K17).

### A.2 Pengaturan

```http
GET /pengaturan
→ 200 { "data": { "gramPerSachet": 5, "kemasPerHari": 2500, "gilingKgPerHari": 30, "susutGiling": 10,
                  "kirimHari": 14, "masaSimpan": 30, "cadangan": 10, "jarakProduksi": 15, "hariBikin": 4,
                  "hariKerja": [1,2,3,4,5,6], "libur": ["2026-12-25","2027-01-01"] } }

PATCH /pengaturan
{ "nilai": { "kemasPerHari": 2000 }, "alasan": "1 orang bagian kemas cuti" }
→ 200 { "data": { ...semua pengaturan... }, "meta": { "catatanId": 812 } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Periksa isian.",
        "fields": { "nilai.kemasPerHari": "Harus angka 1–20.000", "alasan": "Alasan wajib diisi" } } }
```
Batas Joi: `gramPerSachet 1–50`, `kemasPerHari 1–20000`, `gilingKgPerHari 1–1000`, `susutGiling 0–50`, `cadangan 0–100`, `masaSimpan 1–365`, `hariKerja` subset `0..6` minimal 1.

### A.3 Master (produk, pemesan, resep)

```http
GET /produk?jenis=sachet
→ 200 { "data": [ { "id": "AL", "nama": "Rempah Pagi", "jenis": "sachet", "harga": 2000, "aktif": true }, ... ] }

POST /produk
{ "id": "RP", "nama": "Raga Prima", "jenis": "sachet", "harga": 3500 }
→ 201 { "data": { "id": "RP", ... } }
→ 409 { "error": { "code": "DUPLICATE", "message": "Kode RP sudah dipakai.", "fields": { "id": "Sudah dipakai" } } }

PATCH /produk/OR   { "harga": 2500, "alasan": "Harga baru Januari" }
→ 200  (nota lama tidak berubah karena harga dibekukan di pesanan_baris)

GET /pemesan
→ 200 { "data": [ { "id": "…uuid", "kode": "2052", "nama": "Kedai Purnama", "area": "Palembang", "tipe": "mitra",
                    "tujuanOngkirId": 31555, "aktif": true } ] }

GET /produk/AL/resep
→ 200 { "data": { "produkId": "AL", "satuan": "gram/sachet",
        "bahan": [ { "bahanId": "…", "nama": "Pinang", "jumlah": 1.6, "cara": "giling" },
                   { "bahanId": "…", "nama": "Kayu manis", "jumlah": 1.0, "cara": "luar" } ],
        "totalGiling": 4.0, "totalLuar": 1.0 } }

PUT /produk/AL/resep
{ "bahan": [ { "bahanId": "…", "jumlah": 1.6 }, { "nama": "Bahan baru", "cara": "giling", "jumlah": 0.4 } ], "alasan": "Ganti komposisi" }
→ 200
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Total bahan giling 6,2 g melebihi berat sachet 5 g.", "fields": { "bahan": "Total melebihi berat sachet" } } }
```

### A.4 Unggah data pesanan

```http
POST /unggahan          Content-Type: multipart/form-data   (field: file, .xlsx/.csv, maks 5 MB)
                         ?mode=pratinjau   → cek saja, tidak menyimpan
                         ?mode=simpan      → simpan + picu refresh perkiraan
→ 201 { "data": {
    "unggahanId": "…", "namaFile": "CashFlow.xlsx", "sheet": "Dtl_Pesanan",
    "rentang": { "dari": "2026-06-16", "sampai": "2026-11-26" },
    "barisOk": 312, "barisDilewati": 7, "notaBaru": 29, "notaSudahAda": 0,
    "produkTakDikenal": [ { "teks": "Racikan Utama Sagaa", "baris": [44], "saran": "SA" } ],
    "peringatan": [ { "baris": 120, "pesan": "Apron bukan produk, dilewati." } ],
    "perkiraan": { "status": "diproses" } } }

→ 422 { "error": { "code": "UPLOAD_INVALID",
        "message": "File belum bisa dipakai. Kolom Qty tidak ditemukan di sheet Dtl_Pesanan.",
        "detail": { "sheetDitemukan": ["Dtl_Pesanan","Cat","K.A.S"], "barisJudul": 3,
                    "kolomWajib": ["Tanggal","Nama Pemesan","Detail Pesanan","Qty","Unit","Nominal","No. Pesan"],
                    "kolomHilang": ["Qty"] } } }
→ 422 { "error": { "code": "UPLOAD_INVALID", "message": "Sheet Dtl_Pesanan tidak ada di file ini." } }
→ 413 { "error": { "code": "FILE_TOO_LARGE", "message": "File terlalu besar (maks 5 MB)." } }
```
Aturan: unggahan ulang **tidak menduplikasi** (kunci unik `no_pesan + tanggal + produk`); sheet selain `Dtl_Pesanan` tidak dibaca; seluruh unggahan dalam **satu transaksi** (gagal sebagian = tidak ada yang tersimpan).

### A.5 Gudang

```http
GET /gudang
→ 200 { "data": {
    "hitungTerakhir": "2026-12-14T16:10:00+07:00", "sudahPernahDihitung": true,
    "produk": [ { "produkId": "AL", "nama": "Rempah Pagi", "isi": 800, "perHari": 150, "cukupHari": 5.3,
                  "rincian": { "hitungRak": 800, "produksiSelesai": 0, "dikirim": 0 } } ] } }
→ 200 { "data": { "sudahPernahDihitung": false, "produk": [] } }     // Beranda tampil "Hitung isi gudang dulu"

POST /gudang/hitung-rak
{ "baris": [ { "produkId": "AL", "hitungan": 800, "alasan": "2 dus dibawa ke kafe" },
             { "produkId": "AL", "hitungan": 1200 } ] }
→ 201 { "data": { "hitungRakId": "…", "selisih": [ { "produkId": "AL", "catatanSistem": 950, "hitungan": 800, "selisih": -150 } ] } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Ada selisih tanpa alasan.",
        "fields": { "baris[0].alasan": "Selisih −150, alasan wajib diisi" } } }
```

### A.6 Perkiraan

```http
GET /perkiraan
→ 200 { "data": {
    "run": { "id": "…", "model": "holt", "waktu": "2026-12-13T02:00:00Z", "dataSampai": "2026-12-12", "wape": 0.21 },
    "total": { "perkiraan": 25000, "bawah": 19300, "atas": 32600 },
    "produk": [ { "produkId": "AL", "nama": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000,
                  "mae": 1300, "tren": { "arah": "naik", "persen": 50, "label": "naik dari biasanya" }, "status": "ok" },
                { "produkId": "RP", "nama": "Raga Prima", "perkiraan": null, "status": "data_kurang",
                  "pesan": "Baru ada pesanan 1 bulan." } ] },
  "meta": { "basi": false } }
```
`meta.basi = true` kalau run lebih tua dari unggahan/pesanan terakhir → FE tampil "Perkiraan belum diperbarui".

```http
GET /perkiraan/OR
→ 200 { "data": { "produkId": "AL", "perkiraan": 4500, "bawah": 3000, "atas": 6000, "mae": 1300,
    "riwayat": [ { "bulan": "2026-07", "sachet": 540 }, { "bulan": "2026-08", "sachet": 1500 }, ... ],
    "uji": { "bulan": "2026-11", "diperkirakan": 3200, "kenyataan": 6000 },
    "alasan": [ "Rata-rata 3 bulan terakhir 4.000 sachet", "November naik tajam (6.000)" ] } }

POST /perkiraan/refresh
→ 202 { "data": { "runId": "…", "status": "selesai", "model": "holt" } }
→ 503 { "error": { "code": "ML_UNAVAILABLE", "message": "Server perkiraan sedang menyala, coba 1 menit lagi.",
        "detail": { "pakaiRun": "2026-12-13" } } }
```

### A.7 Saran produksi (fitur inti 1)

```http
GET /saran-produksi
→ 200 { "data": {
    "tanggal": "2026-12-16",
    "ringkasan": "3 racikan perlu dibuat, Rempah Pagi paling mendesak (mulai paling lambat Jum, 18 Des).",
    "produk": [
      { "produkId": "AL", "nama": "Rempah Pagi", "status": "segera",
        "isi": 800, "perHari": 150, "cukupHari": 5.3, "dalamProses": 0,
        "target": 3135, "batasSimpan": 4500, "perlu": 2500, "mulaiPalingLambat": "2026-12-17",
        "alasan": {
          "perkiraan": 4500, "tren": "naik dari biasanya",
          "langkah": [ "Perkiraan 30 hari 4.500 → ±150/hari",
                       "Target aman 150 × (15 + 4) × 1,10 = 3.135",
                       "Dikurangi isi gudang 800 → 2.335, dibulatkan ke 500 → 2.500" ] } },
      { "produkId": "BV", "nama": "Bugar Vit", "status": "lebih", "isi": 3100, "cukupHari": 66,
        "perlu": 0, "alasan": { "langkah": [ "Isi gudang cukup ±66 hari, melewati masa simpan 30 hari" ] } },
      { "produkId": "RP", "nama": "Raga Prima", "status": "belum", "isi": 300, "perlu": null } ] },
  "meta": { "perkiraanRun": "2026-12-13", "hitungRakTerakhir": "2026-12-14" } }
```
Jika belum pernah hitung rak: semua `status: "belum-hitung"`, `perlu: null`, `ringkasan: "Hitung isi gudang dulu supaya bisa tahu berapa yang perlu dibuat."` (bukan error).

### A.8 Hitung produksi (fitur inti 2)

```http
POST /hitung-produksi
{ "mulai": "2026-12-17",
  "sachet": [ { "produkId": "AL", "qty": 3000 }, { "produkId": "AL", "qty": 1500 } ],
  "kiloan": [ { "produkId": "KJ", "kg": 4 } ] }
→ 200 { "data": {
    "totalSachet": 4500, "bubukKg": 22.0, "mentahKg": 24.4,
    "giling": [ { "nama": "Jahe merah", "bubukKg": 6.0, "mentahKg": 6.7 }, ... ],
    "luar":   [ { "nama": "Kayu secang", "kg": 3.0 } ],
    "kemasan": [ { "nama": "Sachet", "jumlah": 4500 } ],
    "jadwal": { "hariGiling": 1, "hariKemas": 2, "mulai": "2026-12-17", "selesai": "2026-12-19",
                "sampaiTujuan": "2027-01-02",
                "hari": [ { "tanggal": "2026-12-17", "kerja": ["giling"] },
                          { "tanggal": "2026-12-18", "kerja": ["kemas"] },
                          { "tanggal": "2026-12-19", "kerja": ["kemas"] } ] },
    "peringatan": [ "Rempah Pagi 3.000 melebihi saran (2.500); isi gudang bisa melewati masa simpan." ],
    "teksWa": "*Rencana produksi 17–19 Des*\n• Rempah Pagi 3.000\n• Jahe Hangat 1.500\n…" } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Belum ada racikan yang diisi.", "fields": { "sachet": "Minimal 1 racikan atau 1 kiloan" } } }
→ 409 { "error": { "code": "CONFLICT", "message": "Resep Raga Prima belum diisi, bahan tidak bisa dihitung.",
        "detail": { "produkTanpaResep": ["RP"] } } }
```
`peringatan` (bukan error): qty bukan kelipatan 500, mulai di hari libur (digeser), jumlah melebihi `perlu` + masa simpan.

### A.9 Laporan

```http
GET /laporan/ringkasan?dari=2026-07-01&sampai=2026-12-31&jenis=sachet&pemesanId=
→ 200 { "data": {
    "kartu": { "omzetBulanIni": 46500000, "omzetBanding": { "rata4Bulan": 52000000, "persen": -11 },
               "belumLunas": { "nominal": 9800000, "notaTertua": "2026-11-21" },
               "uangDiGudang": 43000000, "pemesanTerbesar": { "nama": "Kedai Purnama", "porsi": 0.41 } },
    "perBulan": [ { "bulan": "2026-07", "sachet": 11235, "omzet": 39000000 }, ... ] } }

GET /laporan/pola-pemesan
→ 200 { "data": [ { "pemesanId": "…", "nama": "Warung Lentera", "jumlahNota": 6, "jarakMin": 18, "jarakMaks": 33,
                    "jarakRata": 25, "terakhir": "2026-11-21", "berikutnya": "2026-12-16",
                    "rataSachet": 4200, "pola": "teratur" },
                  { "nama": "Dumai", "jumlahNota": 1, "pola": "belum_ada" } ] }
```

### A.10 Tanya AI (Express → FastAPI)

```http
POST /ai/tanya
{ "pertanyaan": "Kenapa Rempah Pagi harus dibuat 2.500?", "halaman": "beranda" }
→ 200 { "data": { "id": "…", "intent": "data_produksi", "skor": 0.93, "status": "ok",
        "jawaban": "Rempah Pagi perlu dibuat **2.500 sachet** karena:\n• Perkiraan 30 hari ±4.500 (naik dari biasanya)…",
        "sumber": [ "saran-produksi", "pengaturan" ], "latensiMs": 2140 } }
→ 200 { "data": { "intent": "luar", "status": "ditolak",
        "jawaban": "Maaf, saya hanya bisa membantu soal perkiraan pesanan, isi gudang, rencana produksi, resep, penjualan dan tagihan, serta cara memakai aplikasi Boja Factory." } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Pertanyaan 1–500 karakter." } }
→ 429 { "error": { "code": "AI_QUOTA", "message": "Tanya AI sedang tidak bisa menjawab. Kuota hari ini habis. Angka di aplikasi tetap bisa dipakai." } }
→ 504 { "error": { "code": "AI_TIMEOUT", "message": "Jawaban terlalu lama, coba lagi." } }
```
Semua hasil (termasuk ditolak & gagal) disimpan ke `ai_riwayat`. Kalau Gemini gagal tetapi intent `data_*`, Express boleh mengembalikan `status: "template"` dengan jawaban dari template (tetap 200).

Kontrak internal **Express → FastAPI** (header `X-Internal-Key`):
```http
POST {ML_URL}/ask
{ "pertanyaan": "...", "halaman": "beranda",
  "intent": "data_produksi",           // hasil /classify, dikirim agar /ask tidak mengklasifikasi ulang
  "konteks": { ...field sesuai tabel §6.2c untuk intent ini saja... } }
→ 200 { "intent": "data_produksi", "skor": 0.93, "jawaban": "...", "sumber": ["saran-produksi"], "status": "ok", "model": "gemini-2.x-flash" }
→ 429 { "error": { "code": "AI_QUOTA" } }   → 504 { "error": { "code": "AI_TIMEOUT" } }
→ 422 (FastAPI default) → Express ubah jadi 500 INTERNAL (itu bug kontrak, bukan salah user)
```
Konteks dikirim **seperlunya per intent** (klasifikasi dulu lewat `/classify`, baru ambil data) supaya token hemat.

### A.11 Pesanan (MS1)

```http
GET /pesanan?kirim=baru&bayar=belum&pemesanId=&dari=&sampai=&urut=baru&page=1&limit=20
→ 200 { "data": [ { "id": "…", "no": "031", "tanggal": "2026-12-15", "pemesan": { "nama": "Kafe Rimba", "kode": "2081" },
                    "ringkas": "Rempah Pagi 1.000, Jahe Hangat 500, Kunyit Asam 500 · Bubuk Kopi Rempah 3 kg",
                    "totalSachet": 2000, "totalKg": 3, "total": 7270000, "dibayar": 0, "sisa": 7270000,
                    "statusKirim": "baru", "statusBayar": "belum", "revisi": 0 } ],
  "meta": { "page": 1, "limit": 20, "total": 31, "jumlahNilai": 7270000 } }

POST /pesanan         Idempotency-Key: 6f1c…
{ "pemesanId": "…", "tanggal": "2026-12-16",
  "baris": [ { "produkId": "AL", "qty": 1000 }, { "produkId": "SA", "qty": 500 }, { "produkId": "KJ", "qty": 3 } ],
  "diskon": { "nilai": 5, "satuan": "%" }, "kurir": "jne", "ongkir": 63000, "catatan": "" }
→ 201 { "data": { "id": "…", "no": "032", "subtotal": 5760000, "diskon": 288000, "ongkir": 63000, "total": 5535000,
        "cekStok": [ { "produkId": "AL", "isi": 1200, "cukup": true }, { "produkId": "SA", "isi": 300, "cukup": false, "kurang": 200 } ] } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Periksa isian.",
        "fields": { "pemesanId": "Pilih pemesan", "baris": "Minimal 1 barang", "baris[1].qty": "Harus lebih dari 0" } } }
```
`unit` tidak dikirim FE: diambil dari `produk.jenis` (sachet → pcs, kiloan → kg). Stok kurang **tidak menolak** pencatatan (pesanan boleh antre), hanya ditandai di `cekStok`.

```http
PATCH /pesanan/:id     { "baris": [...], "alasan": "Salah ketik dari chat WA" }
→ 200 { "data": { ..., "revisi": 1 }, "meta": { "catatanId": 816 } }
→ 409 { "error": { "code": "CONFLICT", "message": "Nota yang sudah dikirim tidak bisa dikoreksi jumlahnya. Batalkan lalu buat ulang." } }

POST /pesanan/:id/batal   { "alasan": "Mitra membatalkan" }  → 200 | 409 (sudah dikirim)

POST /pesanan/:id/kirim   { "tanggal": "2026-12-17" }
→ 200 { "data": { "statusKirim": "dikirim" } }
→ 409 { "error": { "code": "CONFLICT", "message": "Isi gudang tidak cukup untuk mengirim nota ini.",
        "detail": { "kurang": [ { "produkId": "SA", "nama": "Saga", "butuh": 500, "isi": 300, "kurang": 200 } ] } } }

POST /pesanan/:id/pembayaran   { "tanggal": "2026-12-18", "nominal": 3000000, "cara": "transfer" }
→ 201 { "data": { "dibayar": 3000000, "sisa": 2535000, "statusBayar": "sebagian" } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Nominal melebihi sisa tagihan (Rp 2.535.000).", "fields": { "nominal": "Maks 2535000" } } }

GET /pesanan/saran?pemesanId=…
→ 200 { "data": { "dasar": "rata-rata 3 nota terakhir", "baris": [ { "produkId": "AL", "qty": 1000 }, ... ],
                  "notaTerakhir": { "no": "028", "tanggal": "2026-12-12" } } }

GET /pesanan/export.xlsx?dari&sampai   → 200 file (kolom sama dengan Dtl_Pesanan)
```

### A.12 Produksi (MS1)

```http
POST /produksi      { "mulai": "2026-12-22", "baris": [ { "produkId": "SA", "rencana": 1500 }, { "produkId": "AW", "rencana": 1000 } ] }
→ 201 { "data": { "id": "…", "kode": "PR-2612-3", "selesai": "2026-12-24", "status": "direncanakan" } }

POST /produksi/:id/mulai    → 200 { "data": { "status": "dibuat" } }
                             → 409 { "error": { "code": "CONFLICT", "message": "Produksi sudah selesai." } }

POST /produksi/:id/selesai
{ "jadi": [ { "produkId": "SA", "jadi": 1500 }, { "produkId": "AW", "jadi": 800, "alasan": "Plastik kemasan habis" } ] }
→ 200 { "data": { "status": "selesai", "tambahGudang": { "SA": 1500, "AW": 800 } } }
→ 400 { "error": { "code": "VALIDATION_ERROR", "message": "Jumlah jadi lebih kecil dari rencana, alasan wajib diisi.",
        "fields": { "jadi[1].alasan": "Wajib karena 800 < 1.000" } } }

POST /produksi/:id/batal    { "alasan": "..." }   → 200 | 409 (sudah selesai)
POST /produksi/:id/catatan  { "teks": "Hasil giling kurang halus" } → 201
```
Transisi status yang sah: `direncanakan → dibuat → selesai`, `direncanakan|dibuat → batal`. Selain itu `409`.

### A.13 Catatan perubahan

```http
GET /catatan?bagian=Pesanan&page=1
→ 200 { "data": [ { "id": 816, "waktu": "2026-11-28T10:15:00+07:00", "bagian": "Pesanan", "aksi": "Pesanan dikoreksi",
                    "objekId": "…", "ringkas": "No. 027 · Saga 1.000 → 500", "alasan": "Salah ketik dari chat WA",
                    "sebelum": {...}, "sesudah": {...}, "oleh": "admin" } ] }
```

### A.14 Kontrak FastAPI (dipakai Express, didokumentasikan di `/docs` FastAPI)

| Endpoint | Request | Response sukses | Error |
|---|---|---|---|
| `GET /health` | – | `{ "ok": true, "modelForecast": "holt-v3", "modelIntent": "tfidf-logreg-v2" }` | – |
| `POST /forecast` | §5.4; `model` ∈ `auto`/`ma3`/`holt`, `horizon_hari` 1–90 (bawaan 30), ≤ 20.000 baris, `qty ≥ 0` | §5.4; produk dengan < 8 minggu data: `{ produk_id, perkiraan: null, status: "data_kurang" }` | `401` · `422` data kosong/tidak valid. Model saat ini baseline sementara AE (`/health.modelForecast` = `baseline-ma3-holt-v1`) |
| `POST /classify` | `{ "text" }` | `{ "intent", "skor", "model" }` | `422` text kosong |
| `POST /ask` | A.10 + `skor` opsional (di bawah) | A.10 | `429 AI_QUOTA` · `504 AI_TIMEOUT` · `502 AI_ERROR` · `422` |
| `POST /explain` | `{ produk, perkiraan, bawah, atas, mae?, tren?: {arah, persen?, label?}, faktor?: string[≤10] }` (usul AE) | `{ penjelasan, sumber: ["perkiraan"], status: "ok"\|"template" }` | `401` · `429 AI_QUOTA` · `422` (angka negatif, `bawah ≤ perkiraan ≤ atas` dilanggar, field asing). LLM lambat atau gagal tetap `200` `template`: tidak ada 502/504 |
| `POST /insight` | `{ today, agregat: [{ minggu, produkId, nama?, qty }] }` (usul AE; ≤ 2.000 baris, satu baris per produk per minggu, **minggu tanpa pesanan dikirim `qty: 0`**) | `{ insight: [{ teks, pola, produkId, nama, angka }], status: "ok"\|"template" }`; `pola` ∈ `naik_beruntun`, `turun_beruntun`, `lonjakan`, `anjlok`; `insight: []` bila tidak ada pola | `401` · `429 AI_QUOTA` · `422` (qty negatif, minggu dobel, field asing). LLM gagal tetap `200` `template` |
| `POST /extract` | `{ "text", "today", "master" }` (di bawah) | `{ "produk", "pemesan", "periode", "jumlah", "ambigu" }` (di bawah) | `401` · `422` teks kosong/>500 huruf, `today` bukan tanggal, master salah bentuk |

**`POST /ask`: yang AE tambahkan ke A.10** (usul, menunggu konfirmasi FS):

- Request boleh memuat `skor` (angka dari `/classify`, 0–1). AE tidak mengklasifikasi ulang; `skor` hanya dikembalikan apa adanya di response (`null` bila tidak dikirim), supaya bentuk response tetap sama dengan A.10.
- `intent: "luar"` → `200`, `status: "ditolak"`, teks tolak tetap dari A.10, `model: null`, tanpa memanggil LLM.
- `intent: "data_resep"` → `422`. Resep dijawab Express dan tidak pernah sampai ke AE. `konteks` yang memuat kunci berisi "resep" juga `422`. `pertanyaan` 1–500 huruf, `halaman` maks 50 huruf, `konteks` maks 20.000 karakter.
- `status`: `"ok"` (kalimat dari LLM, semua angkanya ada di `konteks`) · `"template"` (jawaban dari data `konteks`, `model: "template"`) · `"ditolak"`.
- `sumber` disusun kode dari kunci `konteks` yang ada isinya (`saran` → `saran-produksi`, `ringkasan` → `laporan`, dst.; untuk `cara_sop` judul potongan), bukan ditulis LLM.
- Angka di jawaban LLM dicek terhadap `konteks`. Ada angka asing → minta ulang satu kali → masih ada → `status: "template"`.
- LLM gagal atau lambat dan `konteks` ada isinya → tetap `200` `status: "template"`. `konteks` kosong → `504 AI_TIMEOUT` (lambat) atau **`502 AI_ERROR`** (gagal lain; kode baru). Kuota habis → selalu `429 AI_QUOTA`, Express yang memutuskan memakai template.
- Isi di dalam tiap field `konteks` ditentukan Express (JSON endpoint yang sudah ada). Template saat ini membacanya secara generik ("label: nilai"); bentuk per intent menunggu kesepakatan di Tahap K.

**`POST /extract`** (usul AE, menunggu konfirmasi FS: lihat 5 pertanyaan di `ae/jamu-intent/docs/spec-ae.md` Tahap B). Header `X-Internal-Key`. Teks hanya di body, tidak masuk log.

```http
POST /extract
{ "text": "pesanan pak joko kunyit asam 40 bks bulan lalu", "today": "2026-12-20",
  "master": { "produk":  [{ "id": "KA", "nama": "Kunyit Asam", "alias": ["ka"] }],
              "pemesan": [{ "id": "P3", "nama": "Pak Joko", "area": "Solo" }] } }   // master dari Express, tanpa resep
→ 200 { "produk":  [{ "id": "KA", "nama": "Kunyit Asam" }],
        "pemesan": [{ "id": "P3", "nama": "Pak Joko" }],
        "periode": [{ "mulai": "2026-11-01", "selesai": "2026-11-30", "label": "bulan lalu" }],
        "jumlah":  [{ "nilai": 40, "satuan": "bungkus" }],
        "ambigu":  [] }
→ 200 (nama bisa dua produk) { "produk": [], ..., "ambigu": [{ "jenis": "produk", "kandidat": ["JM", "JH"] }] }
→ 422 { "detail": [...] }
```

`produk`, `pemesan`, `periode`, `jumlah` selalu **list** (Express memakai item pertama; sisanya untuk perbandingan). Tidak menebak: yang ambigu masuk `ambigu[]` (`jenis` = `produk` | `pemesan`, `kandidat` = daftar `id`). `satuan` boleh `null`. `master` boleh kosong: periode dan jumlah tetap dikenali.

Express memanggil `/health` saat start dan tiap 10 menit (sekalian membangunkan service Render).

Berlaku untuk semua endpoint FastAPI (usul AE, menunggu konfirmasi FS): body maks **2 MB**, lebih dari itu `413 { "error": { "code": "PAYLOAD_TOO_LARGE" } }`. `/classify`: `text` 1–500 huruf (sama dengan batas Express), di luar itu `422`. `/health` mengembalikan `modelForecast: null` sampai `/forecast` ada. Di `APP_ENV=production`, `/docs` dan `/openapi.json` ditutup.

---

## Lampiran B. Integrasi ongkir & cek resi

### B.1 Rekomendasi penyedia

| Penyedia | Ongkir | Cek resi | Biaya (cek ulang saat daftar) | Cocok untuk kita |
|---|---|---|---|---|
| **RajaOngkir (Komerce)** · [rajaongkir.com/docs](https://rajaongkir.com/docs/shipping-cost/getting_started/endpoint) | ✅ `POST /calculate/domestic-cost` | ✅ `POST /track/waybill` | Ada paket gratis/kuota kecil; detail kuota berubah-ubah | **Pilihan utama**: satu API key untuk ongkir + resi, dokumentasi bahasa Indonesia, kurir JNE/J&T/SiCepat/POS/dll |
| **Biteship** · [biteship.com/docs](https://biteship.com/docs/api/rates/overview) | ✅ `POST /v1/rates/couriers` | ✅ `GET /v1/trackings/:waybill/couriers/:kode` | Bayar per hit (rates ±Rp5, tracking ±Rp10), **sandbox juga berbayar** kecuali minta kuota uji | Cadangan kalau butuh kargo/instan; lebih "enterprise" |
| KiriminAja · [developer.kiriminaja.com](https://developer.kiriminaja.com/docs) | ✅ | ✅ | Butuh daftar mitra | Kalau nanti mau sekalian buat order pickup |
| BinderByte | ❓ | ✅ (cek resi) | Belum terverifikasi tim | Hanya kalau RajaOngkir ditolak; cek dulu dokumentasinya |

Penting: **kargo (J&T Cargo, Indah Cargo) belum tentu tersedia di API**. Mockup memakai tarif contoh per kg. Jadi opsi "Lainnya – isi ongkir sendiri" **wajib tetap ada**, bukan sekadar fallback.

### B.2 Langkah integrasi (RajaOngkir/Komerce)

1. Daftar di rajaongkir.com → ambil API key dari dashboard. Simpan di env Express `ONGKIR_API_KEY` (**jangan** di FE).
2. **Uji 1 kali pakai curl dulu**, karena dokumentasi pihak ketiga menyebut nama header berbeda (`key` vs `x-api-key`):
   ```bash
   curl -X POST 'https://rajaongkir.komerce.id/api/v1/calculate/domestic-cost' \
     -H "key: $ONGKIR_API_KEY" -H 'Content-Type: application/x-www-form-urlencoded' \
     -d 'origin=<id_asal>&destination=<id_tujuan>&weight=12000&courier=jne:sicepat:jnt&price=lowest'
   ```
3. **ID tujuan disimpan sekali per pemesan**, bukan dicari tiap nota: admin memilih kota saat membuat pemesan (`GET /ongkir/tujuan?cari=padang` → proxy ke endpoint *search destination*), lalu simpan `pemesan.tujuan_ongkir_id`. Asal (rumah produksi kota asal gudang) disimpan di `pengaturan.asalOngkirId`.
4. Berat dihitung di backend: `Σ sachet × 12 g + Σ kiloan × 1000 g` (konstanta `SACHET_KG = 0.012` dari mockup; pastikan ke klien termasuk dus).
5. **Cache** hasil per `(tujuan, beratKg dibulatkan ke atas, kurir)` selama 24 jam di tabel `cache_ongkir` atau memori. Kuota gratis cepat habis kalau tiap ketik qty memanggil API → panggil hanya saat admin membuka bagian Pengiriman / menekan "Cek ongkir".
6. Bungkus di **satu modul** `api/src/modules/ongkir/ongkirClient.js`. Hanya modul ini yang tahu URL & header penyedia → ganti ke Biteship cukup ubah file ini.

Kontrak internal kita (FE tidak tahu penyedianya):
```http
GET /api/v1/ongkir?pemesanId=…&beratGram=12000
→ 200 { "data": { "tujuan": "Padang", "beratKg": 12, "sumber": "rajaongkir", "cache": false,
        "pilihan": [ { "kurir": "jne", "layanan": "REG", "nama": "JNE REG", "biaya": 204000, "estimasi": "2–3 hari" },
                     { "kurir": "jnt", "layanan": "EZ", "nama": "J&T EZ", "biaya": 180000, "estimasi": "3–4 hari" } ] } }
→ 409 { "error": { "code": "CONFLICT", "message": "Kota tujuan pemesan Dumai belum diatur. Atur di Pengaturan → Pemesan." } }
→ 502 { "error": { "code": "EXT_API_ERROR", "message": "Tarif kurir sedang tidak bisa diambil. Isi ongkir manual.", "detail": { "penyedia": 429 } } }
```

### B.3 Cek resi

Tambahan kolom: `pesanan.kurir_kode text`, `pesanan.resi text`, `pesanan.lacak_terakhir jsonb`, `pesanan.lacak_waktu timestamptz`.

Alur:
1. Saat **Tandai dikirim**, admin boleh isi nomor resi (opsional) → `POST /pesanan/:id/resi { "kurir": "jne", "resi": "JNE123…" }`.
2. Di drawer nota, tombol **Cek posisi paket** → `GET /pesanan/:id/lacak`.
3. Backend memanggil `POST https://rajaongkir.komerce.id/api/v1/track/waybill?awb=<resi>&courier=<kurir>`, menormalkan hasil, menyimpan ke `lacak_terakhir`.
4. **Cache 3 jam** (posisi paket jarang berubah); kalau status sudah `DELIVERED`, tidak pernah dipanggil lagi.

```http
GET /api/v1/pesanan/:id/lacak
→ 200 { "data": { "kurir": "JNE", "resi": "JNE123…", "status": "dalam_perjalanan", "terkirim": false,
        "diperbarui": "2026-12-18T09:00:00+07:00", "cache": true,
        "riwayat": [ { "waktu": "2026-12-17T15:20:00+07:00", "lokasi": "SEMARANG", "ket": "Paket diterima di gudang" } ] } }
→ 404 { "error": { "code": "NOT_FOUND", "message": "Nota ini belum punya nomor resi." } }
→ 502 { "error": { "code": "EXT_API_ERROR", "message": "Resi tidak ditemukan di sistem kurir. Cek lagi nomornya atau coba beberapa jam lagi." } }
```
Status kita (normalisasi dari banyak format kurir): `diproses | dalam_perjalanan | terkirim | gagal | tidak_dikenal`.

Bonus MS3: bot Telegram bisa memakai endpoint yang sama ("Paket Warung Lentera sampai mana?").

### B.4 Checklist uji ongkir/resi

- [ ] API key salah → 502 dengan pesan jelas, form tetap bisa disimpan dengan ongkir manual
- [ ] Kuota habis (429 dari penyedia) → sama seperti atas
- [ ] Pemesan tanpa kota tujuan → 409 dengan arahan ke Pengaturan
- [ ] Berat 0 (hanya kiloan 0) → tombol cek ongkir disable
- [ ] Resi salah ketik → 502 "resi tidak ditemukan", tidak menimpa `lacak_terakhir` yang lama
- [ ] Ongkir tersimpan di nota adalah angka **saat dicatat** (tidak ikut berubah kalau tarif naik)

---

## Lampiran C. Spesifikasi data yang disiapkan DS

### C.1 Daftar file serah-terima (`ds/output/`, di-commit, versi di nama file kalau berubah)

| File | Untuk siapa | Kapan | Wajib |
|---|---|---|---|
| `master_produk.csv` | FS (seed `produk`) | Minggu 1 hari 2 | ✅ |
| `master_pemesan.csv` | FS (seed `pemesan`) | Minggu 1 hari 2 | ✅ |
| `pesanan_bersih.csv` | FS (seed `pesanan` + `pesanan_baris`), AE (konteks), DS (model) | Minggu 1 hari 4 | ✅ |
| `mingguan_per_racikan.csv` | DS model, AE contoh | Minggu 1 | ✅ |
| `bulanan_per_racikan.csv` | FS cek Laporan, README | Minggu 1 | ✅ |
| `pola_pemesan.csv` | FS cek `/laporan/pola-pemesan` | Minggu 2 | ✅ |
| `forecast_contoh.json` | FS (mock `/forecast` sebelum FastAPI jadi) | Minggu 1 hari 3 | ✅ |
| `resep_dummy.csv`, `stok_awal_dummy.csv` | FS seed | Minggu 1 | ✅ (label DUMMY) |
| `uji_rumus.json` | FS unit test `saran` & `hitung` | Minggu 2 | ✅ |
| `intent_dataset.csv` | AE (bersama-sama) | Minggu 1 akhir | ✅ |
| `kalender_kejadian.csv`, `area_lokasi.csv` | FS (seed), DS (fitur) | Minggu 3 awal | MS1 |
| `cuaca_harian.csv`, `cuaca_mingguan.csv` | DS (fitur), FS (cek tampilan) | Minggu 3 | MS1 akhir |
| `efek_tertanam.json` | DS (validasi pipeline) | bersama data sintetis baru | MS1 |
| `data_dictionary.md` | semua | bersama file di atas | ✅ |
| `ds/models/forecast_*.pkl` + `model_card.md` | AE (FastAPI) | Minggu 2 | ✅ |

### C.2 Skema file

**`master_produk.csv`**
| kolom | tipe | contoh | aturan |
|---|---|---|---|
| `produk_id` | str(2–4) | `OR` | unik, huruf besar |
| `nama` | str | `Rempah Pagi` | nama pendek yang dipakai di UI |
| `jenis` | `sachet`\|`kiloan` | `sachet` | |
| `harga` | int (Rp) | `2000` | per sachet / per kg, harga terakhir |
| `alias` | str, pisah `;` | `Rempah Pagi;REMPAH PAGI` | semua tulisan di Excel yang dipetakan ke produk ini |
| `pertama_dipesan` | date | `2026-06-16` | |

**`master_pemesan.csv`**
| kolom | tipe | contoh | aturan |
|---|---|---|---|
| `pemesan_kode` | str | `2052` | dari kolom Kode Pemesan |
| `nama_tampil` | str | `Kedai Purnama` | **anonim**, tidak boleh nama orang/toko asli |
| `area` | str | `Palembang` | |
| `tipe` | `mitra`\|`kafe` | `mitra` | |

**`pesanan_bersih.csv`** (satu baris = satu barang di satu nota)
| kolom | tipe | contoh | aturan |
|---|---|---|---|
| `no_pesan` | str(3) | `030` | zero-padded |
| `tanggal` | date | `2026-11-26` | ISO |
| `pemesan_kode` | str | `2052` | harus ada di master |
| `produk_id` | str | `OR` | harus ada di master |
| `qty` | number | `1000` | > 0 |
| `unit` | `pcs`\|`kg` | `pcs` | sesuai `jenis` produk |
| `harga` | int | `2000` | harga per unit di nota itu |
| `nilai` | int | `2000000` | `qty × harga`, cocok dengan kolom Nominal |
| `sumber` | `excel`\|`dummy` | `excel` | |
| `baris_excel` | int | `57` | untuk menelusuri balik |

**`mingguan_per_racikan.csv`**: `minggu_mulai (Senin), produk_id, sachet, jumlah_nota, jumlah_pemesan`. **Minggu tanpa pesanan tetap ditulis dengan 0** (penting untuk model).

**`bulanan_per_racikan.csv`**: `bulan (YYYY-MM), produk_id, sachet, kg, nilai`.

**`pola_pemesan.csv`**: `pemesan_kode, jumlah_nota, jarak_min, jarak_maks, jarak_rata, jarak_median, terakhir, berikutnya, rata_sachet, pola (teratur|tidak_teratur|belum_ada)`.

**`forecast_contoh.json`**: bentuk persis response §5.4 (jadi FS bisa mock FastAPI hari pertama).

**`uji_rumus.json`** (kasus uji, nilai harapan dihitung manual/di notebook):
```json
[ { "nama": "contoh §2.5", "pengaturan": { "...": "default" }, "perkiraan30": 3000, "isi": 1000, "dalamProses": 0,
    "harapan": { "perHari": 100, "target": 2090, "perlu": 1500, "status": "perlu" } },
  { "nama": "kebanyakan", "perkiraan30": 1400, "isi": 3100, "harapan": { "status": "lebih", "perlu": 0 } },
  { "nama": "belum hitung rak", "isi": null, "harapan": { "status": "belum-hitung", "perlu": null } } ]
```

**`intent_dataset.csv`**: `id, teks, intent, sumber (notula|buatan|parafrase), split (train|test)`. Split ditentukan DS **sebelum** augmentasi; baris parafrase mewarisi split dari induknya (`induk_id`) supaya tidak bocor.

**`kalender_kejadian.csv`**: `id, nama, jenis (ramadan|idulfitri|iduladha|libur_nasional|cuti_bersama|libur_sekolah|akhir_tahun), tanggal_mulai, tanggal_selesai, area (semua|<area>), sumber, catatan`. Tanggal resmi diberi sumber; tanggal perkiraan diberi `catatan=perkiraan`.

**`area_lokasi.csv`**: `area, kota_acuan, latitude, longitude, label` dengan `label = "lokasi acuan untuk cuaca, bukan lokasi pemesan"`.

**`cuaca_harian.csv`**: `tanggal, area, hujan_mm, suhu_maks, suhu_min, sumber (open-meteo-archive|open-meteo-forecast)`. `cuaca_mingguan.csv`: `minggu_mulai (Senin), area, hujan_mm, hari_hujan, suhu_maks_rata, sumber (aktual|ramalan|normal)`.

**`efek_tertanam.json`**: efek yang ditanam generator, contoh `{ "seed": 42, "kejadian": [{"jenis":"pra_lebaran","minggu":[-4,-1],"efek":0.15,"racikan":["PE","AL"]}], "cuaca": [{"fitur":"hujan_mm_lag1","per":50,"efek":0.04,"racikan":["JS","UW"]}] }`. Hanya untuk validasi pipeline, **tidak** boleh jadi input model.

### C.3 Aturan kualitas (dicek di notebook, hasilnya ditulis di README DS)

| Cek | Harapan |
|---|---|
| Total sachet per bulan | Jun 1.000 · Jul 11.235 · Agu 22.094 · Sep 33.580 · Okt 11.768 · Nov 27.190 (sama persis dengan Excel) |
| `nilai = qty × harga` | 100% baris |
| Produk/pemesan tanpa master | 0 baris |
| Tanggal di luar rentang | 0 baris |
| Duplikat `(no_pesan, produk_id)` | 0 (kalau ada: dijumlah, dicatat) |
| Baris dibuang (Apron, dll.) | dicatat jumlah & alasannya |
| Kolom sensitif (No. HP, nama asli) | tidak ada di output |

### C.4 Isi minimal `data_dictionary.md`

Untuk tiap file: tujuan, sumber (primer/dummy/buatan), cara dibuat, tabel kolom (nama, tipe, satuan, contoh, boleh kosong?), aturan validasi, keterbatasan (mis. "kebutuhan kafe sendiri tidak tercatat", "data baru 5,5 bulan"), dan contoh kode cara memuat (`pd.read_csv(..., dtype={"no_pesan": str, "pemesan_kode": str})` agar nol di depan tidak hilang).

### C.5 Yang **tidak** boleh ada di repo

File Excel asli, sheet selain `Dtl_Pesanan`, nomor HP, nama asli pemesan, resep asli. File Excel asli disimpan di Drive tim (akses terbatas), repo hanya berisi hasil olahan yang sudah anonim.

---

## Lampiran D. Membangun tampilan dari mockup

Mockup v13 bukan cuma gambar. Di dalamnya sudah ada rumus, data, teks, dan keadaan khusus yang tinggal dipindahkan. Yang perlu dihindari: menyalin HTML-nya mentah-mentah ke React.

### D.1 Peta: bagian mockup → tempatnya di kode asli

| Di `mockup/index.html` | Baris ± (dari v13; cari nama fungsinya jika bergeser) | Pindah ke | Catatan |
|---|---|---|---|
| CSS variables `:root` (`--brand`, `--gold`, `--red`, `--ai`, `--r`, font Geist) + versi dark | 9–38 | `tailwind.config` `theme.extend.colors` + CSS var shadcn | Salin nilainya apa adanya, warna & dark mode langsung konsisten |
| `const SET` | 482 | seed `pengaturan` | Nilai default sama |
| `RACIKAN`, `KILOAN`, `PEMESAN`, `RESEP` | 485–558 | seed dummy (Lampiran C) | `hist`/`fc`/`lo`/`hi`/`mae` jadi `forecast_contoh.json` |
| `trendOf()`, `plan()` | 591–615 | `modules/saran/saranService.js` | **Port ke backend**, jadikan referensi unit test: hasil backend harus sama dengan mockup untuk data yang sama |
| `hitung()` | 650 | `modules/hitung/hitungService.js` | Sama, termasuk `nthWork`, `isWork`, `ceil500` |
| `pemesanStats()` | 620 | SQL/endpoint `/laporan/pola-pemesan` (atau output DS) | |
| `STATUS`, `KIRIM`, `BAYAR`, `PROD` | 617, 1216–1218 | `StatusChip` + enum bersama | Label & warna sudah final |
| `aiAnswer()` | 1133 | FastAPI: **jawaban template fallback** + contoh few-shot + contoh dataset intent | Setiap cabang regex = satu intent + contoh pertanyaan |
| Teks `GOL`, saran pertanyaan per halaman (`sugg`) | 1132, `renderAI` | `SuggestedQuestions` | |
| Pesan error (unggah salah, AI gagal, alasan wajib) | 1067, `renderAI` | `message` di Lampiran A | Kalimatnya sudah diuji, pakai persis |
| `KURIR`, `ongkirOf`, `SACHET_KG` | 1879–1888 | `ongkirClient` fallback + konstanta berat | Tarif contoh jadi mock saat API belum siap |
| `PRODUKSI`, `LOG` | 1196–1215 | seed dummy produksi & catatan | |
| `page*()` (Beranda, Perkiraan, Hitung, Gudang, Pola, Pengaturan, Pesanan, Produksi, Catatan, Cara) | 727–1488 | satu file halaman React per fungsi | Fungsi = daftar komponen yang harus ada |
| `data-act="..."` | tersebar | daftar event handler / mutation | `grep -o 'data-act="[^"]*"' \| sort -u` = daftar aksi yang harus didukung API |
| `TASKS` & `ASUMSI` di `pageCara()` | 1088–1098 | **acceptance test** & checklist uji pengguna | Tiap tugas T1–T8 = satu skenario E2E |

### D.2 Cara kerja yang disarankan

1. **Mulai dari kontrak, bukan halaman.** Hari 1: ambil bentuk data yang dipakai `page*()` lalu tulis sebagai response di `openapi.yaml`. Contoh: `pageBeranda()` membaca `plans()` → itulah bentuk `GET /saran-produksi`.
2. **Mock dulu, sambung belakangan.** FE pakai MSW (Mock Service Worker) dengan JSON dari Lampiran A. FE tidak menunggu BE, BE tidak menunggu DS (`forecast_contoh.json`).
3. **Port rumus sekali, uji dua arah.** Jalankan `plan()` dan `hitung()` mockup di Node (copy fungsi + data ke file test) untuk menghasilkan nilai harapan → bandingkan dengan service backend. Kalau beda, salah satunya bug.
4. **Komponen dari pola yang berulang.** Kelas di mockup (`.card`, `.chip`, `.mini-row`, `.callout`, `.btn.sm`, `.drawer`, `.tbl`) = daftar komponen shadcn yang perlu dikustom. Jangan bikin komponen baru per halaman.
5. **Tiap keadaan khusus di halaman "Cara mencoba" wajib ada di aplikasi asli**: isi gudang belum pernah dihitung, AI gagal, file unggahan salah. Jadikan ketiganya test (Vitest + Testing Library atau Playwright).
6. **Screenshot mockup per halaman** (desktop 1280 & HP 375) taruh di `docs/ref/`. Bandingkan saat review PR. Lebih cepat daripada membuka HTML 275 KB.
7. **Teks jangan dikarang ulang.** Kamus bahasa admin di `analisis-ux.md` §3 dan teks di mockup sudah melalui beberapa revisi. Simpan di satu file `copy.id.js` kalau mau rapi.
8. **Yang dihapus saat porting:** angka contoh yang ditulis langsung di HTML, `TODAY` tetap (`new Date(2026,11,16)`), demo toggle (`demo-gudang`, `demo-aifail`, `up-demo`). Diganti data asli dan error asli.
9. **Mockup tetap sumber kebenaran tampilan** sampai MVP selesai. Kalau saat membangun ternyata ada yang perlu berubah, ubah mockup (v14) dulu atau catat di `analisis-ux.md`, supaya tim DS/AE melihat perubahan yang sama.

### D.3 Pembagian kerja FS berdasarkan mockup (2 orang)

| FS-1 (6–10 jam/minggu) | FS-2 (3–5 jam/minggu) |
|---|---|
| Setup repo, Express, DB, auth, deploy | Setup Vite + Tailwind + shadcn, `AppShell`, token warna dari mockup |
| Modul `saran`, `hitung` + unit test (port `plan`/`hitung`) | Halaman Beranda, Perkiraan, Hitung (pakai MSW dulu) |
| `unggah`, `gudang`, `perkiraan` (+ ml-client) | Halaman Isi gudang, Pengaturan, Cara mencoba |
| `ai` proxy, `laporan` | Panel Tanya AI, Laporan (Recharts) |
| MS1: `pesanan`, `produksi`, `catatan` | MS1: halaman Pesanan, Produksi, Catatan |

### D.4 Prinsip menurunkan mockup ke web nyata

Mockup (`mockup/index.html`) adalah **satu file HTML ±300 KB**: CSS di `<style>`, ikon di `<svg><symbol>`, data contoh, rumus, dan tampilan dibuat dengan template string `innerHTML`. Yang dipindah ke aplikasi nyata adalah **keputusannya**, bukan kodenya:

| Ambil apa adanya | Tulis ulang | Buang |
|---|---|---|
| Nilai token (warna, radius, bayangan, font, ukuran teks), breakpoint, teks/label/pesan, urutan elemen di tiap halaman, perilaku responsif, status warna | Struktur HTML → komponen React; CSS kelas → Tailwind + komponen; `S` (state) → TanStack Query + state lokal; `data-act` → `onClick`/mutation | Data contoh yang ditulis langsung, `TODAY` tetap, tombol demo (`demo-*`, `up-demo`), `style="..."` inline, aturan `!important` yang menimpa versi lama |

Tiga aturan supaya hasilnya tetap mirip mockup dan mudah diubah:
1. **Semua warna lewat token.** Tidak ada kode warna hex di komponen atau halaman. Di mockup masih ada hex langsung (mis. `#123d27` di tombol utama, `#0f2a1a` di toast); itu dijadikan token baru dulu.
2. **Dark mode lewat token, bukan `dark:`.** Komponen cukup memakai `bg-surface`, `text-ink`, dll. Nilai token yang berubah saat gelap, jadi tidak perlu menulis dua versi kelas.
3. **Halaman hanya menyusun komponen.** Kalau halaman butuh tampilan baru, tambahkan ke komponen (variant baru) atau ke token, bukan kelas khusus di halaman.

### D.5 Langkah 1: inventaris mockup (½ hari, sebelum menulis kode)

1. **Ambil CSS.** Salin isi `<style>` ke `docs/ref/mockup.css` (hanya referensi, tidak di-import).
2. **Cari aturan yang benar-benar berlaku.** Mockup sudah direvisi berkali-kali, jadi beberapa kelas didefinisikan ulang di bawahnya. Contoh: `.bottomnav` ditulis tiga kali di `@media (max-width:1023px)`, dan ada 18 aturan `!important`. **Yang berlaku adalah definisi paling bawah.** Cara paling cepat: buka mockup di Chrome → DevTools → pilih elemen → tab *Computed*. Catat hasil akhirnya, bukan semua aturannya.
3. **Screenshot acuan** tiap halaman dan tiap keadaan penting, di lebar **375 px** (HP) dan **1280 px** (laptop), terang dan gelap. Simpan di `docs/ref/<halaman>-<lebar>-<tema>.png`. Keadaan yang wajib: Beranda normal, Beranda "isi gudang belum dihitung", drawer Kenapa, panel Tanya AI (normal, mengetik, gagal), unggahan salah, form pesanan, nota cetak.
4. **Daftar kelas → komponen** (D.7) dan **daftar ikon** (D.8).
5. **Daftar teks.** Semua label tombol, judul, pesan kosong, dan pesan error diambil dari mockup ke `src/lib/copy.ts` (atau langsung di komponen). Jangan ditulis ulang dengan kata sendiri.

### D.6 Langkah 2: token dan konfigurasi tema

Token dari mockup (terang / gelap). Nama kiri dipakai di kode.

| Token | Terang | Gelap | Dipakai untuk |
|---|---|---|---|
| `--stage` | `#e3e9e2` | `#0a0d0b` | latar di luar bingkai aplikasi (desktop) |
| `--bg` | `#f5f7f4` | `#111613` | latar halaman |
| `--surface` | `#ffffff` | `#171e1a` | kartu, input, drawer |
| `--surface-2` | `#f1f4f0` | `#1c241f` | latar sekunder, baris total tabel |
| `--ink` | `#151a16` | `#e7ede8` | teks utama |
| `--muted` | `#5d6961` | `#9aa79f` | teks sekunder |
| `--line` | `rgba(20,40,25,.09)` | `rgba(231,237,232,.08)` | garis & border |
| `--brand` | `#1d5a38` | `#3f9a63` | warna merek, fokus input |
| `--brand-strong` *(baru, dari hex langsung)* | `#123d27` | `#123d27` | tombol utama, pesan user, pilihan aktif |
| `--brand-soft` / `--brand-text` | `#e4efe6` / `#1d5a38` | `#1d3226` / `#8fd0a6` | latar & teks bernuansa merek |
| `--gold` / `--gold-soft` / `--gold-bright` | `#94681a` / `#f7eedb` / `#d9b45e` | `#ddb565` / `#3a2f1b` / `#e7c272` | satu angka kunci per halaman, outline fokus |
| `--red` / `--red-soft` | `#a8322a` / `#fbe7e4` | `#f08a80` / `#3a1f1c` | status Segera, error |
| `--amber` / `--amber-soft` | `#8a560c` / `#fbefd8` | `#e9b062` / `#3a2c17` | status Perlu dibuat |
| `--green` / `--green-soft` | `#22703f` / `#e2f1e6` | `#86cf9a` / `#1c3323` | status Aman, berhasil |
| `--slate` / `--slate-soft` | `#4a5290` / `#ebecf7` | `#a9afe6` / `#262a44` | status Kebanyakan/Direncanakan, peringatan |
| `--ai` / `--ai-line` | `#f3f6f2` / `#e1e7e0` | `#1b221e` / `#2b352f` | semua hasil AI |
| `--toast` *(baru)* | `#0f2a1a` | `#0f2a1a` | toast |
| `--band`, `--insight` | gradien hijau (lihat mockup) | versi gelap | pita hijau di belakang judul, kartu wawasan |
| `--shadow` | 2 lapis lembut | 1 lapis | kartu, KPI |
| `--r` / `--r-sm` | `18px` / `12px` | sama | radius kartu / callout; tombol & chip input pakai `999px` |
| Font | Geist 400/500/600, Geist Mono 400/500 | sama | teks / angka |
| Ukuran teks | body 14.5 · small 13.5 · xs 12 · eyebrow 13/500 · h1 45.5 (drawer 34.5) · h2 19.5 · h3 16 · lead 19.5 · KPI 28 mono | sama | |
| Breakpoint | ≤560 HP kecil · ≤1023 HP/tablet (navigasi bawah) · ≥1024 laptop (sidebar) · ≥1280 lebar | sama | |

Berkas `src/styles/tokens.css` (contoh untuk Tailwind v4 + shadcn; cek dokumentasi versi yang dipasang sebelum menyalin):
```css
@import "tailwindcss";

:root{
  --stage:#e3e9e2; --bg:#f5f7f4; --surface:#fff; --surface-2:#f1f4f0;
  --ink:#151a16; --muted:#5d6961; --line:rgba(20,40,25,.09);
  --brand:#1d5a38; --brand-strong:#123d27; --brand-ink:#fff; --brand-soft:#e4efe6; --brand-text:#1d5a38;
  --gold:#94681a; --gold-soft:#f7eedb; --gold-bright:#d9b45e;
  --red:#a8322a; --red-soft:#fbe7e4; --amber:#8a560c; --amber-soft:#fbefd8;
  --green:#22703f; --green-soft:#e2f1e6; --slate:#4a5290; --slate-soft:#ebecf7;
  --ai:#f3f6f2; --ai-line:#e1e7e0; --toast:#0f2a1a;
  --shadow:0 1px 2px rgba(15,40,25,.04),0 8px 24px -8px rgba(15,40,25,.10);
  --band:linear-gradient(165deg,#0c3520 0%,#16492d 38%,#2b6b45 62%,rgba(245,247,244,0) 100%);
  --r:18px; --r-sm:12px;

  /* jembatan ke nama variabel shadcn: komponen shadcn otomatis ikut warna Boja */
  --background:var(--bg); --foreground:var(--ink);
  --card:var(--surface); --card-foreground:var(--ink);
  --popover:var(--surface); --popover-foreground:var(--ink);
  --primary:var(--brand-strong); --primary-foreground:var(--brand-ink);
  --secondary:var(--surface-2); --secondary-foreground:var(--ink);
  --muted-foreground:var(--muted); --accent:var(--surface-2); --accent-foreground:var(--ink);
  --destructive:var(--red); --border:var(--line); --input:var(--line);
  --ring:var(--gold-bright); --radius:var(--r-sm);
}
/* gelap: ikut sistem, kecuali dipaksa terang; atau dipaksa gelap */
@media (prefers-color-scheme:dark){ :root:not([data-theme="light"]){ /* salin nilai kolom Gelap */ color-scheme:dark } }
:root[data-theme="dark"]{ /* salin nilai kolom Gelap */ color-scheme:dark }

@theme inline{
  --color-stage:var(--stage); --color-bg:var(--bg); --color-surface:var(--surface); --color-surface-2:var(--surface-2);
  --color-ink:var(--ink); --color-muted:var(--muted); --color-line:var(--line);
  --color-brand:var(--brand); --color-brand-strong:var(--brand-strong); --color-brand-soft:var(--brand-soft); --color-brand-text:var(--brand-text);
  --color-gold:var(--gold); --color-gold-soft:var(--gold-soft);
  --color-red:var(--red); --color-red-soft:var(--red-soft); --color-amber:var(--amber); --color-amber-soft:var(--amber-soft);
  --color-green:var(--green); --color-green-soft:var(--green-soft); --color-slate:var(--slate); --color-slate-soft:var(--slate-soft);
  --color-ai:var(--ai); --color-ai-line:var(--ai-line);
  --radius-card:var(--r); --radius-box:var(--r-sm);
  --shadow-card:var(--shadow);
  --font-sans:"Geist",ui-sans-serif,system-ui,sans-serif; --font-mono:"Geist Mono",ui-monospace,monospace;
  --breakpoint-sm:35rem;  /* 560px */  --breakpoint-lg:64rem; /* 1024px */ --breakpoint-xl:80rem; /* 1280px */
}

body{ background:var(--bg); color:var(--ink); font-size:14.5px; line-height:1.5 }
:focus-visible{ outline:2px solid var(--gold-bright); outline-offset:2px }
@media (prefers-reduced-motion:reduce){ *{ animation:none!important; transition:none!important } }
```
Catatan:
- Mockup bersifat **mobile-first terbalik** (`max-width`). Tailwind memakai `min-width`, jadi `@media (max-width:1023px)` di mockup = gaya dasar di Tailwind, lalu `lg:` untuk ≥1024 px.
- Font: pasang Geist secara lokal lewat paket npm (cek nama paket fontsource yang tersedia) supaya tidak bergantung pada Google Fonts dan tidak ada kedipan font. Tetap muat hanya bobot 400/500/600.
- Tema: simpan pilihan terang/gelap/sistem di `localStorage` dan pasang `data-theme` di `<html>` **sebelum** React jalan (skrip kecil di `index.html`) supaya tidak berkedip.
- Pakai pemeriksa kontras (DevTools atau WebAIM Contrast Checker) untuk mengecek kontras pasangan teks/latar di kedua tema, terutama `gold` di atas `surface` dan teks `muted`.

### D.7 Langkah 3: kelas mockup → komponen

Pasang komponen shadcn yang dibutuhkan saja: `button card badge alert sheet dialog table input textarea select toggle-group tabs tooltip sonner skeleton dropdown-menu calendar popover`. Lalu sesuaikan tampilannya mengikuti mockup:

| Kelas di mockup | Komponen | Variant / prop | Gaya kunci dari mockup |
|---|---|---|---|
| `.btn` | `Button` | `variant`: `default` (=`.btn`), `primary`, `ghost`, `ai`, `onBand`, `onBandGhost`, `danger`; `size`: `md`, `sm`, `icon`, `iconSm` | pill `rounded-full`, tinggi 40 (sm 34), `px-4`, 14px/500, `active:scale-[.98]`, ikon + teks `gap-2` |
| `.card`, `.card-h` | `Card`, `CardHeader` | `CardHeader` menerima `title`, `description`, `action` | radius 18, border `line`, `shadow-card`, padding 20; header `flex justify-between gap-3 mb-4`, membungkus di HP |
| `.chip` + `.st-*` | `StatusChip` | `status`: `segera│perlu│aman│lebih│rencana│belum│belum-hitung` dan status kirim/bayar/produksi | radius 8, 12px/500, latar `*-soft` + teks warna; **satu peta status → label → warna** di `src/lib/status.ts` |
| `.callout` + `warn/info/gold/err/ok` | `Callout` (Alert) | `tone` | radius 12, padding 12×16, ikon di kiri |
| `.drawer`, `.drawer-bg` | `Sheet` | `side="right"` di ≥1024, `side="bottom"` di HP | lebar maks 560, latar `bg`, judul 34.5px, overlay `rgba(8,20,12,.42)`; fokus terkunci di dalam, Esc menutup |
| `.tbl`, `.tbl-wrap`, `.sticky1`, `.r` | `DataTable` (Table) | `stickyFirstCol`, kolom `align="right"` | header 13px `muted`, sel padding 10, kolom angka rata kanan + `tabular-nums`, `tfoot` latar `surface-2`, wrapper `overflow-x-auto` |
| `.input`, `.input.qty` | `Input`, `QtyInput` | `QtyInput`: langkah 500, rata kanan, mono, format id-ID | radius 10, tinggi 38, fokus border `brand` + ring 3px `brand-soft` |
| `.seg` | `Segmented` (ToggleGroup) | | pill di dalam pill, aktif `brand-strong` |
| `.choice` | `ChoiceChips` | single/multi | pill kecil, aktif `brand-strong` |
| `.fchip`, `.fchips` | `FilterChips` | | chip dengan tombol × untuk menghapus saringan |
| `.kpi`, `.kpis` | `StatCard`, `StatGrid` | `tone`: `gold` (angka kunci), `red`, `amber` | angka 28px Geist Mono; KPI pertama berwarna emas; grid 4 kolom → 2 kolom di HP |
| `.mini-list`, `.mini-row` | `KeyValueList` | | baris `justify-between`, garis atas kecuali baris pertama |
| `.hello`, `.eyebrow`, `.lead` | `PageHeader` | `eyebrow`, `title`, `lead`, `actions`, `onBand` | judul 45.5px, lead 19.5px maks 62ch, kata tebal berwarna `brand-text`, teks putih di atas pita |
| `.shell::before` (pita hijau) | bagian dari `AppShell` | | gradien `--band` setinggi ±620px di belakang header |
| `.side`, `.bottomnav`, `.topbar` | `AppShell`, `SideNav`, `BottomNav`, `TopBar` | | ≥1024 sidebar; <1024 navigasi bawah berbentuk pill gelap melayang, item aktif putih dengan label, item lain hanya ikon; hormati `env(safe-area-inset-bottom)` |
| `.ai`, `.ai-h`, `.ai-src`, `.ai-body`, `.msg-user`, `.msg-ai`, `.typing` | `AiPanel`, `ChatMessage`, `TypingDots` | `ChatMessage role="user│ai│error"` | panel kanan 380px di desktop (grid shell berubah), sheet 86% tinggi di HP; pesan AI berlatar `ai` + label golongan + kaki "Hasil AI, bisa saja keliru" |
| `.ai-sug` | `AiHint` | | kotak `ai` dengan ikon kilau, dipakai untuk "Kenapa?" |
| `.toast` | `sonner` (`Toaster`) | | latar `--toast`, di atas navigasi bawah (`bottom: 88px + safe-area`) |
| `.paper` (nota) | `InvoicePaper` | | selalu terang walau tema gelap; dipakai juga untuk cetak |
| `.sep`, `.stack`, `.row`, `.grid2` | utilitas Tailwind | | `border-t border-line`, `flex flex-col gap-5`, `flex flex-wrap items-center gap-2.5`, `grid lg:grid-cols-[1.55fr_1fr] gap-5` |
| `.num`, `.muted`, `.small`, `.xs` | utilitas | | `tabular-nums`, `text-muted`, `text-[13.5px]`, `text-xs` |

Aturan cetak dari mockup ikut dipindah: `@media print` hanya menampilkan isi nota (`InvoicePaper`), semua navigasi dan tombol disembunyikan.

### D.8 Ikon

Mockup memakai 26 ikon garis: `home chart calc box pulse gear help spark receipt list moon sun download filter x upload copy arrow check alert send plus trash lock cal info`. Ganti dengan `lucide-react` (bawaan shadcn) yang paling mirip, dan kumpulkan di satu file `src/components/icons.ts` (`export { House as IconHome, ... }`) supaya nama di kode tetap sama dengan mockup dan gampang diganti. Ukuran default 18px, `strokeWidth` disamakan dengan mockup. `spark` dipakai **hanya** untuk penanda hasil AI. Logo Boja tetap file SVG sendiri.

### D.9 Langkah 4: dari fungsi halaman ke komponen React

Contoh untuk Beranda. Di mockup, `pageBeranda()` membangun string HTML dari `plans()`:

| Mockup | React |
|---|---|
| `pageBeranda()` | `src/pages/Beranda.tsx` |
| `plans()` (dihitung di browser) | `useSaranProduksi()` → `GET /saran-produksi` (dihitung di backend) |
| `S.openWhy[id]` | `useState` lokal di `PlanRow` |
| `data-act="why"` | `onClick={() => setOpen(!open)}` |
| `data-act="ask" data-q="..."` | `onClick={() => ai.ask(q)}` dari `AiPanelContext` |
| `data-act="order-new"` | `navigate('/pesanan?baru=1')` atau buka `Sheet` |
| `render()` dipanggil ulang setelah aksi | otomatis: TanStack Query `invalidateQueries` setelah mutation |
| `toast('...')` | `toast.success('...')` (sonner) |

Struktur folder frontend:
```
src/
  styles/tokens.css
  components/ui/        komponen shadcn yang sudah disesuaikan (Button, Card, Sheet, …)
  components/           komponen Boja: StatusChip, PageHeader, StatCard, KeyValueList, QtyInput, AiPanel, AppShell, …
  components/icons.ts
  lib/api.ts            instance Axios + interceptor 401
  lib/status.ts         peta status → label → warna
  lib/format.ts         angka id-ID, rupiah, tanggal (salin fmt, rp, tgl dari mockup)
  features/<modul>/     hook TanStack Query per modul (useSaranProduksi, useHitungProduksi, …)
  pages/                satu file per halaman
  mocks/                handler MSW dengan JSON dari Lampiran A
```
Helper format di mockup (`fmt`, `fmt1`, `rp`, `tgl`, `tglPanjang`, `addDays`, `iso`) dipindah ke `lib/format.ts` apa adanya; hasil format harus sama persis dengan mockup ("Rp 4,7 jt", "Sen, 21 Des").

### D.10 Langkah 5: halaman `/dev/komponen` dan cara memeriksa kemiripan

1. Sebelum membangun halaman, buat halaman **`/dev/komponen`** (hanya aktif di mode pengembangan) yang menampilkan semua komponen D.7 dalam semua variant dan status, dalam tema terang dan gelap. Ini pengganti Storybook yang lebih murah.
2. Buka `/dev/komponen` di samping mockup, cocokkan satu per satu: ukuran, warna, radius, jarak, keadaan hover/fokus/nonaktif.
3. Baru bangun halaman, dimulai dari **Beranda** karena memakai paling banyak komponen. Setiap halaman dibandingkan dengan screenshot di `docs/ref/` pada 375 px dan 1280 px.
4. **Definisi "mirip"**: susunan, urutan, teks, warna, dan perilaku responsif sama. Selisih 1–2px tidak perlu dikejar.
5. Setiap PR tampilan menyertakan screenshot 375 px dan 1280 px. Reviewer membandingkan dengan `docs/ref/`.
6. Jika saat membangun ternyata desain perlu berubah, ubah mockup dulu (versi baru) atau catat di `analisis-ux.md`, lalu perbarui screenshot acuan. Mockup tetap sumber kebenaran tampilan sampai MVP selesai.

### D.11 Kesalahan yang sering terjadi saat porting

| Kesalahan | Akibat | Pencegahan |
|---|---|---|
| Menyalin `<style>` mockup utuh ke `index.css` | Aturan lama yang sudah ditimpa ikut terbawa, bentrok dengan Tailwind | Ambil nilai dari tab *Computed*, tulis ulang di komponen |
| Hex warna langsung di komponen | Dark mode rusak, ganti warna harus mencari di banyak file | Hanya token; tambahkan token baru jika perlu |
| Memakai `dark:` per kelas | Dua sumber kebenaran warna | Token yang berubah, bukan kelas |
| Komponen baru per halaman | Tombol/kartu tidak seragam | Tambah variant di komponen yang ada |
| Menghitung saran di frontend seperti mockup | Angka di halaman berbeda dengan angka di Tanya AI | Angka hanya dari backend |
| Mengganti teks dengan kata sendiri | Kehilangan hasil revisi kamus bahasa admin | Teks diambil dari mockup |
| Lupa keadaan memuat/kosong/gagal | Mockup hanya menampilkan keadaan normal untuk banyak bagian | Setiap komponen data punya 4 keadaan: memuat (`Skeleton`), kosong, gagal, normal |
| Navigasi bawah menutupi isi di HP | Tombol terakhir tidak bisa ditekan | `padding-bottom` halaman = tinggi navigasi + safe area, seperti mockup |
