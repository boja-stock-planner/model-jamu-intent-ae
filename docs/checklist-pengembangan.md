# Checklist pengembangan Boja Stock Planner

Dokumen ini adalah daftar kerja yang bisa langsung diikuti. Mulai dari **MVP**, lalu lanjut ke **MS1**, **MS2**, dan **MS3**. Jangan menunggu semua pekerjaan satu tim selesai untuk mulai bekerja: tugas yang tidak saling bergantung boleh dikerjakan bersamaan.

- [Rencana umum](rencana-umum.md): cerita masalah, cara aplikasi dipakai, dan pembagian peran.
- [Rencana teknis](rencana-teknis.md): rancangan tabel, rumus, dan contoh isi permintaan/jawaban API. Lihat Lampiran A untuk contoh endpoint.
- [Prompt dataset sintetis](prompt-dataset-sintetis.md): pekerjaan pembuatan dataset dilakukan **terpisah**, tidak masuk checklist ini. Seluruh data proyek yang dipakai di sini bersifat sintetis.

## Cara membaca checklist

**FS** membuat aplikasi, server Express, dan database. **DS** mengerjakan analisis dan model perkiraan. **AE** mengerjakan layanan FastAPI dan Tanya AI. Nama penanggung jawab bisa dibagi lagi di dalam tim.

Endpoint adalah alamat yang dihubungi satu bagian aplikasi untuk meminta atau mengirim sesuatu. Contohnya `GET /produk` untuk mengambil daftar produk dan `POST /unggahan` untuk mengirim file. Kecuali disebut FastAPI, alamat di bawah menggunakan awalan Express `/api/v1`. `:id` berarti diisi ID yang sebenarnya.

Tugas yang memakai data sintetis atau hasil tim lain tidak perlu menghentikan seluruh pekerjaan. Gunakan contoh respons kecil sementara yang **diberi label contoh**. Hubungkan data sebenarnya setelah tersedia; jangan menganggap integrasi selesai sebelum diuji bersama.

Centang tugas setelah hasilnya bisa diperiksa. Jika terhambat, tulis hambatan dan siapa yang ditunggu di tempat kerja tim. Checklist ini adalah panduan kerja; keputusan yang belum jelas di bawah harus disepakati agar tim tidak membangun dua perilaku berbeda.

## Sebelum mulai: sepakati empat hal

- [ ] **Semua:** buka mockup v13 dan coba alur unggah → perkiraan → hitung rak → saran → hitung bahan → Tanya AI. Catat layar dan tombol yang terlibat.
- [ ] **Semua:** tetapkan penanggung jawab FS, DS, dan AE; sepakati tempat menyimpan kode, kontrak API, dan hambatan.
- [ ] **Semua:** sepakati kode produk, satuan `pcs` dan `kg`, format tanggal, bentuk respons, serta contoh data antartim. Gunakan Lampiran A dan C rencana teknis sebagai titik awal, dengan data sintetis.
- [ ] **Semua:** selesaikan perbedaan rancangan yang memengaruhi implementasi: kode produk contoh `AL`/`OR`; arti dan urutan status saran (`rencana` belum tercantum di semua daftar); keadaan perkiraan nol; pembulatan yang dapat melewati batas masa simpan; dan perilaku unggahan sebagian gagal. Catat keputusan di rencana teknis.
- [ ] **FS + AE:** sepakati apakah refresh perkiraan berjalan langsung atau di latar belakang, kode respons saat selesai/diproses, serta kode timeout. Rencana lama menyebut 503 dan 504 serta waktu tunggu yang tidak sejalan dengan waktu bangun layanan.
- [ ] **FS + DS:** sepakati data pembayaran apa yang tersedia dari dataset sintetis untuk angka “belum lunas”; jika tidak ada, tampilkan data belum tersedia, bukan angka rekaan.
- [ ] **Semua:** kelompok pertanyaan AI ditetapkan enam (`data_produksi`, `data_perkiraan`, `data_bisnis`, `cara_sop`, `data_resep`, `luar`); RAG tetap MS2.

**Lanjut ke MVP jika:** setiap tim tahu bentuk data masuk dan keluar, serta keputusan yang memengaruhi tugas pertama sudah dicatat.

# MVP — Alur utama dapat dipakai

**Target:** admin masuk, mengunggah riwayat sintetis, melihat perkiraan, menghitung rak, melihat saran, menghitung bahan dan jadwal, lalu bertanya ke AI. Aplikasi bisa dibuka di HP dan menyimpan data.

## MVP 1 — Fondasi bersama

### FS: siapkan aplikasi dan komunikasi

- [ ] Siapkan proyek frontend React/Vite dan backend Express; tulis cara menjalankan keduanya di README.
- [ ] Siapkan database Postgres dan cara menjalankan perubahan struktur database secara berurutan.
- [ ] Buat konfigurasi server dalam satu tempat untuk alamat database, alamat FastAPI, kunci internal, dan pengaturan sesi. Jangan simpan kunci di kode atau frontend.
- [ ] Buat sambungan database di satu modul dan klien FastAPI di satu modul agar kode lain tidak perlu mengetahui detail koneksinya.
- [ ] Siapkan awalan `/api/v1`, bentuk respons sukses dan error, serta pesan kesalahan bahasa Indonesia yang bisa ditampilkan ke admin.
- [ ] Tulis `openapi.yaml` berdasarkan kontrak yang disepakati. Sediakan `GET /api/docs` untuk membacanya; perbarui kontrak bila ada perubahan.
- [ ] Periksa server dapat membaca database dan frontend dapat memanggil server dari alamat frontend yang diizinkan.

### FS: akun admin dan keamanan dasar

Rancangan lengkap, keputusan K1–K17, daftar env, dan contoh respons ada di [rencana teknis §3.2](rencana-teknis.md) dan Lampiran A.1. Pegangannya: satu akun admin per deployment, akun disimpan di env (bukan tabel), sesi berupa JWT di cookie httpOnly, deployment publik berisi data sintetis yang bisa dicoba juri.

**Keputusan yang dicatat sebelum menulis kode**

- [x] **FS:** pilih cara pemasangan FE–BE → **diputuskan 17 Des 2026: satu domain lewat rewrite `/api/*` (K7)**. Cookie `SameSite=Lax`, tanpa CORS, frontend memanggil path relatif `/api/v1`.
- [ ] **FS:** coba rewrite di hosting FE yang dipilih (Netlify `_redirects`: `/api/*  https://<api>.onrender.com/api/:splat  200`, atau `rewrites` di `vercel.json`). Fallback SPA (`/* /index.html 200`) ditaruh **setelah** aturan `/api/*`. Pastikan cookie dari Render tersimpan di domain FE (tanpa atribut `Domain`).
- [ ] **FS:** pasang proxy Vite di lokal (`server.proxy: { '/api': 'http://localhost:3000' }`) supaya perilaku lokal sama dengan produksi.
- [ ] **FS:** cek header yang membawa IP asli pengguna lewat proxy (`X-Forwarded-For` atau `X-Nf-Client-Connection-Ip`); log satu request dan pastikan IP yang dipakai rate limit adalah IP pengguna, bukan IP server hosting.
- [ ] **FS:** uji batas waktu proxy saat Render sedang tidur. Jika request pertama gagal, FE menampilkan "Menyiapkan server…" dan mencoba ulang `GET /health` beberapa kali sebelum menampilkan error.
- [ ] **Semua:** sepakati username dan sandi akun demo untuk README. Sandi demo boleh diketahui publik, tetapi **`JWT_SECRET` dan hash tetap rahasia**.

**Konfigurasi dan rahasia**

- [ ] Tambahkan env berikut di modul konfigurasi (dibaca sekali saat start, lalu diteruskan ke modul lain): `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH`, `JWT_SECRET`, `SESSION_VERSION`, `SESSION_TTL_DAYS`, `ML_INTERNAL_KEY`, `DEMO_MODE`, dan `DEMO_MODE`.
- [ ] Server **gagal start** dengan pesan jelas jika env wajib kosong atau `JWT_SECRET` < 32 karakter. Lebih baik gagal saat deploy daripada berjalan tanpa pengaman.
- [ ] Buat skrip `npm run hash-password`: membaca sandi dari input (tidak dari argumen agar tidak tersimpan di riwayat shell), lalu mencetak hash bcrypt cost 12.
- [ ] Buat `.env.example` berisi semua nama env dengan nilai contoh yang **bukan** rahasia asli. Pastikan `.env` ada di `.gitignore`.
- [ ] Periksa frontend: **tidak ada env sama sekali** (K7). Cari `VITE_` di repo; tidak boleh ada kunci Gemini, ongkir, Telegram, atau JWT.

**Middleware Express**

- [ ] Pasang urutan middleware seperti rencana teknis §3.2: `helmet` → `trust proxy` → request ID → `express.json({ limit: '100kb' })` → `cookie-parser` → rate limit umum → route auth → `requireAuth` → route modul → penanganan error.
- [ ] `app.set('trust proxy', 1)` agar rate limit di Render memakai IP pengguna, bukan IP proxy. Uji dengan dua request dan lihat IP yang tercatat.
- [ ] `requireAuth`: baca cookie `sid`, verifikasi tanda tangan dan `exp`, cocokkan `ver` dengan `SESSION_VERSION`, lalu isi `req.user = { username }`. Gagal karena alasan apa pun → `401 UNAUTHORIZED` dengan pesan "Sesi berakhir, silakan masuk lagi." Jangan membedakan alasannya di respons.
- [ ] Kecualikan dari `requireAuth` hanya `POST /auth/masuk`, `POST /auth/keluar`, `GET /health`, dan `GET /api/docs`. Tulis daftar ini di satu tempat.
- [ ] Rate limit umum: 300 permintaan / 5 menit / IP untuk `/api/v1`. Rate limit khusus: `/ai/tanya` 20 / menit, `/unggahan` 10 / jam. Saat terlampaui → `429 RATE_LIMITED` dengan header `Retry-After`.
- [ ] Penanganan error tidak pernah mengirim stack trace, isi SQL, atau isi env ke klien. Error 500 hanya mengembalikan `requestId`.
- [ ] Logger menyamarkan `password`, `authorization`, `cookie`, dan kunci API. Uji dengan login salah lalu periksa log: sandi tidak boleh tampil.

**Endpoint auth**

- [ ] `POST /auth/masuk`: validasi Joi (`username` dan `password` wajib, maksimal 100 karakter) → `400 VALIDATION_ERROR` bila kosong.
- [ ] Bandingkan username dengan perbandingan waktu konstan (`crypto.timingSafeEqual` setelah disamakan panjangnya) dan sandi dengan `bcrypt.compare`. **Tetap jalankan `bcrypt.compare` meski username salah**, agar waktu respons tidak membocorkan username yang benar.
- [ ] Salah username atau sandi → `401` dengan pesan yang **sama persis**: "Nama pengguna atau kata sandi salah."
- [ ] Batasi percobaan: 5 gagal / 15 menit / IP (hanya percobaan gagal yang dihitung) → `429 LOGIN_LOCKED` + `Retry-After` + `detail.cobaLagiDetik`.
- [ ] Berhasil → set cookie `sid` (`HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`, `Max-Age` = `SESSION_TTL_DAYS`). Isi token: `sub`, `iat`, `exp`, `ver`; **tanpa** hash atau data lain. Respons memuat `username`, `demo`, dan `kedaluwarsa`.
- [ ] `GET /auth/saya`: `200` dengan `username`, `demo`, `kedaluwarsa`; `401` jika sesi tidak sah.
- [ ] `POST /auth/keluar`: hapus cookie (`Max-Age=0`, atribut `Path`/`SameSite` sama seperti saat dibuat agar benar-benar terhapus); selalu `200`.
- [ ] `GET /health` (tanpa sesi): status `db` dan `ml`, serta versi aplikasi. Jangan tampilkan alamat database, env, atau daftar tabel.
- [ ] Tulis semua respons di atas ke `openapi.yaml`, termasuk `401` dan `429`. Tandai endpoint mana yang memerlukan cookie.

**Pelaku perubahan**

- [ ] Semua tulisan ke `catatan.oleh` dan `ai_riwayat` mengambil nama dari `req.user.username`. Joi **menolak** field `oleh` di body (`.forbidden()`).
- [ ] Uji: kirim `PATCH /pengaturan` dengan `"oleh": "orang lain"` → `400`; tanpa field itu → catatan berisi `admin`.

**Frontend**

- [ ] Satu instance Axios: `baseURL: '/api/v1'` (path relatif, K7), tanpa `withCredentials`, timeout 25 detik.
- [ ] Interceptor respons: `401` dari endpoint selain `/auth/masuk` → bersihkan cache TanStack Query → simpan isian form yang sedang terbuka ke `sessionStorage` → arahkan ke `/masuk?lanjut=<path sekarang>` → toast "Sesi berakhir, silakan masuk lagi."
- [ ] Guard route: saat aplikasi dibuka panggil `GET /auth/saya`; selama menunggu tampilkan layar memuat (bukan halaman kosong atau sekilas halaman Beranda).
- [ ] Halaman `/masuk`: field nama pengguna dan kata sandi dengan `<label>`, `autocomplete="username"` dan `autocomplete="current-password"`, tombol tampilkan/sembunyikan sandi, Enter untuk kirim, tombol nonaktif dan berspinner saat memproses.
- [ ] Tampilkan pesan per keadaan: kosong (di bawah field), salah (di atas form), `LOGIN_LOCKED` (hitung mundur dari `Retry-After`, tombol nonaktif sampai selesai), server tidur/lambat ("Menyiapkan server…, bisa sampai 1 menit"), dan offline.
- [ ] Setelah masuk, arahkan ke `lanjut` **hanya** jika nilainya path internal yang diawali `/` dan bukan `//`; selain itu ke Beranda. Ini mencegah halaman masuk dipakai untuk mengalihkan ke situs lain.
- [ ] Pulihkan isian form dari `sessionStorage` setelah masuk kembali, lalu hapus salinannya.
- [ ] Menu akun di header: nama admin dan tombol **Keluar**. Setelah keluar, bersihkan cache dan arahkan ke `/masuk`.
- [ ] Jika `demo: true`: tampilkan banner tipis "Data contoh, direset tiap hari pukul 02.00 WIB" dan kotak "Akun demo" di `/masuk` dengan tombol isi otomatis.
- [ ] Jangan menyimpan token atau data sesi di `localStorage`.

**Uji (tulis sebagai test otomatis bila memungkinkan, sisanya uji manual)**

- [ ] Masuk benar → cookie terpasang dengan atribut yang benar (cek di DevTools → Application → Cookies).
- [ ] Username salah dan sandi salah → pesan sama, waktu respons kira-kira sama.
- [ ] 6 kali salah berturut-turut → percobaan ke-6 mendapat `429`; setelah jeda, bisa masuk lagi.
- [ ] Panggil `GET /gudang` tanpa cookie (curl atau jendela privat) → `401`.
- [ ] Ubah satu huruf token di cookie → `401`.
- [ ] Naikkan `SESSION_VERSION` lalu redeploy → sesi lama `401`, masuk ulang berhasil.
- [ ] Token kedaluwarsa (uji dengan `SESSION_TTL_DAYS` kecil di lokal) → `401` dan diarahkan ke `/masuk`, isian form kembali setelah masuk.
- [ ] Muat ulang halaman saat sudah masuk → tetap masuk; tutup dan buka browser → tetap masuk sampai kedaluwarsa.
- [ ] Keluar → tombol Kembali di browser tidak menampilkan data lama dari cache.
- [ ] `/masuk?lanjut=https://situs-lain.com` dan `?lanjut=//situs-lain.com` → setelah masuk tetap ke Beranda.
- [ ] Cari di bundle hasil build (`dist/`) kata `GEMINI`, `JWT`, `KEY`, dan sandi demo/hash → tidak ada rahasia.
- [ ] Coba di HP: keyboard tidak menutupi tombol Masuk, pengisi sandi otomatis browser bekerja.

**Selesai jika:** aplikasi dapat dijalankan, admin bisa masuk dan keluar, data tidak bisa diakses tanpa sesi, percobaan sandi dibatasi, tidak ada rahasia di frontend, dan semua uji di atas lulus.

### FS: fondasi tampilan dari mockup

Panduan lengkap: [rencana teknis Lampiran D](rencana-teknis.md#lampiran-d-membangun-tampilan-dari-mockup) (D.4–D.11). Kerjakan bagian ini **sebelum** membangun halaman, supaya semua halaman memakai komponen yang sama.

**Inventaris (½ hari)**

- [ ] Salin isi `<style>` mockup ke `docs/ref/mockup.css` sebagai referensi (tidak di-import).
- [ ] Ambil screenshot acuan di 375 px dan 1280 px, tema terang dan gelap, untuk: Beranda, Beranda "isi gudang belum dihitung", Perkiraan + drawer Kenapa, Hitung produksi, Isi gudang, Laporan, Pengaturan (semua tab), panel Tanya AI (normal, mengetik, gagal), unggahan salah, Pesanan + form + nota, Produksi. Simpan di `docs/ref/<halaman>-<lebar>-<tema>.png`.
- [ ] Untuk kelas yang didefinisikan lebih dari sekali (mis. `.bottomnav`), catat gaya yang benar-benar berlaku dari tab *Computed* di DevTools.
- [ ] Kumpulkan semua teks tombol, judul, pesan kosong, dan pesan error dari mockup.

**Token dan tema**

- [ ] Pasang Tailwind dan shadcn di proyek Vite; pastikan versi yang dipasang dan cara konfigurasinya dicek di dokumentasi resmi.
- [ ] Buat `src/styles/tokens.css` berisi semua token D.6 (terang dan gelap), termasuk token baru `--brand-strong` dan `--toast` untuk hex yang di mockup masih ditulis langsung.
- [ ] Hubungkan token ke nama variabel shadcn (`--primary`, `--background`, `--border`, `--ring`, dst.) dan ke warna Tailwind (`bg-surface`, `text-muted`, `text-gold`, …).
- [ ] Set breakpoint 560 / 1024 / 1280 px; ingat mockup memakai `max-width`, Tailwind memakai `min-width`.
- [ ] Pasang font Geist & Geist Mono secara lokal (bobot 400/500/600 saja). Cek di tab Network: tidak ada request ke Google Fonts.
- [ ] Pasang tema terang/gelap/ikut sistem dengan `data-theme` di `<html>`, diset oleh skrip kecil di `index.html` sebelum React jalan. Uji: muat ulang di tema gelap tidak berkedip putih.
- [ ] Gaya global: ukuran teks dasar 14.5px, outline fokus `gold-bright`, `prefers-reduced-motion`, `tabular-nums` untuk angka.
- [ ] Cari hex di `src/` (`grep -rE '#[0-9a-fA-F]{3,6}' src --include=*.tsx`) → hasilnya harus kosong, kecuali `tokens.css`.

**Komponen (D.7)**

- [ ] `Button` dengan variant `default`, `primary`, `ghost`, `ai`, `onBand`, `onBandGhost`, `danger` dan ukuran `md`, `sm`, `icon`, `iconSm`, termasuk keadaan hover, fokus, nonaktif, dan memuat (spinner + teks tetap).
- [ ] `Card` + `CardHeader` (judul, deskripsi, aksi) yang membungkus rapi di HP.
- [ ] `StatusChip` dan `src/lib/status.ts`: satu peta untuk semua status saran, kirim, bayar, dan produksi (label, warna). Tidak ada label status yang ditulis langsung di halaman.
- [ ] `Callout` dengan nada `info`, `warn`, `gold`, `err`, `ok`.
- [ ] `Sheet` sebagai drawer: kanan di ≥1024 px, bawah di HP; fokus terkunci, Esc dan klik latar menutup, judul terbaca pembaca layar.
- [ ] `DataTable`: kolom angka rata kanan, kolom pertama bisa lengket, scroll horizontal di HP, baris total.
- [ ] `Input`, `QtyInput` (langkah 500, format id-ID, rata kanan, mono), `MoneyInput` (format Rupiah saat mengetik), `Textarea`, `Select`.
- [ ] `Segmented`, `ChoiceChips`, `FilterChips` (dengan tombol hapus yang punya `aria-label`).
- [ ] `StatCard` + `StatGrid` (angka kunci emas, 4 kolom → 2 kolom di HP), `KeyValueList`, `PageHeader` (bisa di atas pita hijau).
- [ ] `AppShell`: pita gradien `--band`, `TopBar`, `SideNav` di ≥1024 px, `BottomNav` pill gelap melayang di <1024 px dengan item aktif berlabel; konten tidak tertutup navigasi bawah (safe area).
- [ ] `AiPanel` + `ChatMessage` (user, AI, error) + `TypingDots` + `AiHint`; panel 380 px di desktop yang menggeser grid, sheet 86% tinggi di HP; penanda "Hasil AI, bisa saja keliru" selalu ada.
- [ ] `Toaster` (sonner) dengan warna `--toast`, posisinya di atas navigasi bawah.
- [ ] `InvoicePaper` selalu terang, dan `@media print` hanya mencetak nota.
- [ ] `Skeleton`, `EmptyState`, `ErrorState` untuk keadaan memuat, kosong, dan gagal.
- [ ] `src/components/icons.ts`: 26 ikon mockup dipetakan ke `lucide-react` dengan nama yang sama seperti di mockup.
- [ ] `src/lib/format.ts`: salin `fmt`, `fmt1`, `rp`, `tgl`, `tglPanjang` dari mockup; tulis test kecil bahwa hasilnya sama (mis. `rp(4700000)` → `Rp 4,7 jt`).

**Halaman `/dev/komponen` dan pemeriksaan**

- [ ] Buat `/dev/komponen` (hanya di mode pengembangan) yang menampilkan semua komponen dan variant, dengan tombol ganti tema.
- [ ] Bandingkan berdampingan dengan mockup di 375 px dan 1280 px; perbaiki sampai susunan, warna, radius, dan jarak sama.
- [ ] Cek kontras teks di kedua tema (terutama `gold`, `muted`, teks di atas pita hijau) minimal 4.5:1 untuk teks biasa.
- [ ] Cek keyboard: semua tombol bisa dicapai dengan Tab, outline fokus terlihat, drawer dan panel AI bisa ditutup dengan Esc.
- [ ] Sepakati aturan PR tampilan: wajib melampirkan screenshot 375 px dan 1280 px untuk dibandingkan dengan `docs/ref/`.

**Selesai jika:** `/dev/komponen` terlihat sama dengan mockup di dua lebar dan dua tema, tidak ada hex di luar `tokens.css`, dan halaman pertama (Beranda) bisa disusun hanya dari komponen yang ada.

## MVP 2 — Produk, resep, dan pengaturan

### FS: penyimpanan

- [ ] Siapkan tabel produk, pemesan, bahan, resep, pengaturan, dan catatan perubahan sesuai kontrak.
- [ ] Muat contoh awal sintetis yang sudah tersedia ke lingkungan pengembangan. Pastikan kode produk dan pemesan tetap utuh, termasuk nol di depan.
- [ ] Tetapkan nilai awal pengaturan dari rencana teknis dan tandai bahwa nilai yang belum dikonfirmasi masih asumsi.

### FS: endpoint produk dan pemesan

- [ ] Buat `GET /produk`: ambil daftar produk; dukung pilihan jenis bila diperlukan halaman.
- [ ] Buat `POST /produk`: tambah produk dengan kode, nama, jenis, dan harga; tolak kode ganda atau isian tidak sah.
- [ ] Buat `PATCH /produk/:id`: ubah produk yang ada; perubahan harga tidak boleh mengubah harga pada nota lama.
- [ ] Buat `GET /pemesan`, `POST /pemesan`, dan `PATCH /pemesan/:id`: tampilkan, tambah, dan ubah pemesan sesuai format yang disepakati.
- [ ] Coba produk tidak ditemukan, kode ganda, harga tidak sah, serta penyimpanan lalu membaca ulang data.

### FS: endpoint bahan, resep, dan pengaturan

- [ ] Buat `GET /bahan` untuk daftar bahan dan cara penanganannya.
- [ ] Buat `GET /produk/:id/resep` untuk mengambil resep suatu produk beserta satuannya.
- [ ] Buat `PUT /produk/:id/resep` untuk menyimpan resep; periksa produk, bahan, jumlah, satuan, dan alasan perubahan.
- [ ] Buat `GET /pengaturan` untuk membaca angka dasar, hari kerja, dan hari libur.
- [ ] Buat `PATCH /pengaturan`: periksa batas nilai dan alasan; simpan perubahan beserta catatan sebelum/sesudah dalam satu transaksi.
- [ ] Coba resep kosong, bahan tidak dikenal, angka di luar batas, dan perubahan tanpa alasan.

### FS: halaman Pengaturan

- [ ] Buat halaman `/pengaturan` untuk melihat dan mengubah angka dasar, hari kerja, hari libur, serta resep.
- [ ] Hubungkan isian dengan endpoint di atas; tampilkan satuan dan tanda untuk angka yang masih asumsi.
- [ ] Saat menyimpan perubahan, minta alasan dan tampilkan hasil berhasil atau kesalahan di isian yang sesuai.

**Selesai jika:** admin bisa membaca dan mengubah pengaturan/resep sintetis, lalu melihat hasil yang sama setelah halaman dimuat ulang.

## MVP 3 — Terima riwayat pesanan sintetis

### FS: endpoint unggahan

- [ ] Siapkan penyimpanan unggahan, pesanan, dan baris pesanan. Satu nota bisa berisi beberapa produk; simpan harga pada saat nota dicatat.
- [ ] Buat `POST /unggahan?mode=pratinjau`: terima CSV/XLSX sesuai format yang disepakati, periksa ukuran, struktur, kolom, produk, satuan, dan isi tiap baris tanpa menyimpan transaksi.
- [ ] Tampilkan nomor baris dan alasan masalah; bedakan peringatan dari kesalahan yang membuat file tidak bisa disimpan.
- [ ] Buat `POST /unggahan?mode=simpan`: simpan data yang lolos sesuai keputusan tim tentang penanganan kesalahan; simpan hasil unggahan secara konsisten dalam transaksi database.
- [ ] Cegah pengunggahan ulang membuat nota/baris yang sama menjadi ganda. Sepakati kunci pengenal yang sesuai dengan format sintetis.
- [ ] Setelah simpan berhasil, picu pembaruan perkiraan sesuai kontrak yang disepakati; bila layanan perkiraan gagal, jelaskan statusnya tanpa mengaku unggahan gagal jika sudah tersimpan.
- [ ] Buat `GET /unggahan` untuk melihat riwayat dan hasil unggahan.
- [ ] Coba file salah format, kolom hilang, produk tidak dikenal, isi tidak valid, file terlalu besar, dan file yang sama diunggah dua kali.

### FS: panel unggahan

- [ ] Tambahkan pilihan file, tombol pratinjau, dan tombol simpan di halaman Pengaturan.
- [ ] Tampilkan jumlah baris yang diterima, dilewati/ditolak, serta rincian masalah yang dapat diperbaiki.
- [ ] Tampilkan keadaan sedang mengunggah dan hasil pembaruan perkiraan, termasuk jika masih memakai hasil lama.

**Selesai jika:** admin bisa memeriksa dan menyimpan file sintetis yang valid, serta tahu apa yang harus diperbaiki jika file ditolak.

## MVP 4 — Analisis dan perkiraan permintaan

### DS: pahami dan analisis data sintetis yang tersedia

- [ ] Baca kamus data dan periksa hubungan nota, produk, pemesan, tanggal, jumlah, harga, dan satuan.
- [ ] Periksa total sintetis terhadap baris sintetisnya sendiri; catat data kurang atau tidak konsisten untuk diperbaiki di sumber dataset terpisah.
- [ ] Hitung ringkasan per bulan/racikan/pemesan, omzet yang memang tersedia, dan pola jarak pesanan. Pisahkan sachet dan kilogram.
- [ ] Catat pertanyaan bisnis, temuan, asumsi, dan batasan penggunaan data sintetis dalam README/notebook.
- [ ] Hitung jarak antarnota per pemesan; tampilkan “belum ada pola” untuk pemesan dengan kurang dari tiga nota.

### DS: model awal

- [ ] Bentuk deret mingguan per racikan; tulis minggu tanpa pesanan sebagai nol.
- [ ] Buat perkiraan sederhana sebagai pembanding dan bandingkan dengan Holt atau metode pemulusan sederhana; jelaskan periode dan satuan tiap metode agar perbandingannya adil.
- [ ] Uji berdasarkan urutan waktu: gunakan hanya masa lalu untuk memperkirakan periode berikutnya. Catat MAE dan WAPE beserta batasan data sintetis.
- [ ] Siapkan kisaran bawah–atas dari hasil uji dan tandai racikan dengan riwayat kurang dari dua bulan sebagai data kurang.
- [ ] Serahkan model/hasil dan penjelasan formatnya kepada AE dan FS. Jangan menyebut evaluasi sintetis sebagai bukti ketepatan pada pesanan nyata.

### AE: layanan perkiraan FastAPI

- [ ] Buat `GET /health` untuk memeriksa layanan dan ketersediaan model tanpa membuka data sensitif.
- [ ] Pasang dependency FastAPI yang memeriksa header `X-Internal-Key` (env `ML_INTERNAL_KEY`, bandingkan dengan `secrets.compare_digest`) di semua endpoint kecuali `/health`. Tanpa key atau key salah → `401`. Di produksi set `docs_url=None` atau kunci `/docs` dengan key yang sama.
- [ ] Batasi ukuran body (mis. 2 MB) dan panjang teks pertanyaan (500 karakter) di FastAPI juga, jangan hanya mengandalkan Express.
- [ ] Buat `POST /forecast`: terima riwayat dan horizon sesuai kontrak, jalankan model DS, lalu kembalikan model, tanggal data, metrik, hasil per produk, kisaran, dan status data kurang.
- [ ] Periksa masukan kosong, format tidak sah, produk tanpa riwayat cukup, dan kesalahan model; dokumentasikan contoh permintaan/jawaban.

### FS: endpoint perkiraan Express

- [ ] Siapkan tabel penyimpanan satu kali perhitungan dan hasil per produk.
- [ ] Buat `POST /perkiraan/refresh`: ambil riwayat yang diperlukan, panggil FastAPI melalui klien internal, periksa respons, dan simpan hasil beserta waktu/model/metrik.
- [ ] Pastikan kegagalan refresh tidak menghapus hasil terakhir yang berhasil; sampaikan status gagal dan tanggal hasil terakhir.
- [ ] Buat `GET /perkiraan` untuk hasil terbaru, total, kisaran, status tiap produk, dan tanda jika hasil lebih lama dari data terbaru.
- [ ] Buat `GET /perkiraan/:produkId` untuk riwayat dan detail perkiraan satu produk; tangani produk yang tidak ada atau data kurang.
- [ ] Coba respons FastAPI yang gagal, lambat, kosong, dan tidak sesuai kontrak.

### FS: halaman Perkiraan

- [ ] Buat `/perkiraan`: tampilkan total dan daftar per racikan, kisaran, tanggal data, dan label jika hasil lama.
- [ ] Buat detail per racikan: tampilkan riwayat, ukuran kesalahan yang tersedia, dan penjelasan bahwa hasil adalah perkiraan.
- [ ] Tampilkan keadaan belum ada hasil, data kurang, memuat, dan gagal; hubungkan tombol perbarui jika disediakan.

**Selesai jika:** hasil sintetis dari DS melewati FastAPI dan Express lalu muncul di halaman, dan hasil terakhir tetap terlihat ketika pembaruan gagal.

## MVP 5 — Gudang dan saran produksi

### FS: endpoint gudang

- [ ] Siapkan tabel hitung rak dan barisnya. Simpan waktu hitung dan siapa yang mencatat.
- [ ] Buat `GET /gudang`: tampilkan stok per produk, rincian asal angka, dan waktu hitung terakhir; jika belum pernah dihitung, kembalikan keadaan kosong yang jelas.
- [ ] Buat `POST /gudang/hitung-rak`: terima jumlah per produk, bandingkan dengan catatan sistem, dan wajibkan alasan jika ada selisih yang perlu dijelaskan.
- [ ] Buat `GET /gudang/hitung-rak` untuk melihat riwayat hitung.
- [ ] Di MVP, gunakan hasil hitung rak sebagai dasar stok. Siapkan perhitungan penambahan produksi selesai dan pengurangan kiriman untuk disambungkan saat fitur tersebut hadir di MS1.
- [ ] Coba hitung pertama, jumlah nol, jumlah negatif, selisih tanpa alasan, dan produk tidak dikenal.

### FS: saran produksi

- [ ] Tulis fungsi perhitungan saran berdasarkan perkiraan 30 hari, stok, pengaturan, dan produksi dalam proses bila tersedia; simpan aturan di satu tempat.
- [ ] Uji contoh manual di [rencana umum bagian 6](rencana-umum.md#6-acuan-membuat-data-sintetis): perkiraan 3.000, stok 1.000, tanpa proses → saran 1.500 sachet.
- [ ] Uji stok kosong, stok berlebih, hasil perkiraan nol, data perkiraan kurang, belum hitung rak, dan produksi dalam proses. Gunakan keputusan tim untuk kasus yang belum dijelaskan rumus.
- [ ] Buat `GET /saran-produksi`: kembalikan status, jumlah yang perlu dibuat, waktu mulai, langkah alasan, serta tanggal stok dan perkiraan yang dipakai.
- [ ] Pastikan tidak ada saran angka yang seolah pasti jika hitung rak atau perkiraan belum tersedia.

### FS: halaman Gudang dan Beranda

- [ ] Buat `/gudang`: tampilkan hitung terakhir, isian tiap produk, selisih, dan alasan saat dibutuhkan.
- [ ] Hubungkan simpan hitung rak dan tampilkan keberhasilan atau kesalahan per isian.
- [ ] Buat Beranda `/`: tampilkan ringkasan dan daftar saran dari `GET /saran-produksi`.
- [ ] Tambahkan tombol “Kenapa?” yang menampilkan langkah alasan dan tombol menuju Hitung produksi.
- [ ] Tampilkan pesan untuk rak belum dihitung, data kurang, dan keadaan gagal; jangan hanya mengandalkan warna.

**Selesai jika:** perubahan hitung rak mengubah saran sesuai aturan dan alasan di halaman cocok dengan angka perhitungan.

## MVP 6 — Hitung bahan dan jadwal

### FS: endpoint perhitungan

- [ ] Buat `POST /hitung-produksi`: terima daftar sachet, kiloan, dan tanggal mulai bila diisi.
- [ ] Periksa minimal satu produk dengan jumlah sah; pastikan jenis, satuan, produk, dan resepnya sesuai.
- [ ] Hitung kebutuhan tiap bahan giling dan bahan luar berdasarkan resep serta jumlah yang diminta; hitung kemasan secara terpisah.
- [ ] Hitung kebutuhan sebelum/sesudah susut, hari giling dan kemas, serta tanggal selesai dengan memperhatikan hari kerja dan libur.
- [ ] Kembalikan peringatan yang tidak menghalangi, misalnya jumlah bukan kelipatan 500, dan pesan jelas jika resep belum ada.
- [ ] Kembalikan teks rencana yang dapat disalin ke WhatsApp; hitung ulang dari input yang sama, jangan meminta AI membuat angkanya.
- [ ] Uji contoh 1.500 sachet × 5 gram = 7,5 kg bubuk sebelum susut, produk tanpa resep, gabungan sachet/kiloan, libur, dan kapasitas tidak valid.

### FS: halaman Hitung produksi

- [ ] Buat `/hitung`: pilih produk, isi jumlah, hapus/tambah baris, dan isi ulang dari saran.
- [ ] Kirim input ke `POST /hitung-produksi`; tampilkan bahan giling, bahan luar, kemasan, jadwal, dan peringatan.
- [ ] Tambahkan tombol salin teks WhatsApp dan pesan berhasil/gagal menyalin.
- [ ] Periksa perubahan input memperbarui hasil, dan hasil lama tidak disalahartikan sebagai hasil input baru.

**Selesai jika:** admin dapat mengubah jumlah dan memperoleh bahan serta jadwal yang cocok dengan hasil uji manual.

## MVP 7 — Laporan

### FS + DS: endpoint dan halaman

- [ ] Buat `GET /laporan/ringkasan?dari=...&sampai=...&jenis=...`: hitung indikator dan ringkasan bulanan dari data sintetis sesuai filter.
- [ ] Buat `GET /laporan/pola-pemesan`: kembalikan jumlah nota, jarak pesan, dan perkiraan waktu pesan berikutnya; tandai riwayat yang kurang.
- [ ] Periksa total terhadap transaksi sintetis, filter tanggal, pemesan tanpa pola, dan kondisi data pembayaran belum tersedia.
- [ ] Buat `/laporan` dengan filter rentang tanggal, pilihan sachet/kiloan, indikator, dan grafik bulanan serta pola pemesan.
- [ ] Tampilkan kemungkinan pemesan berikutnya di Beranda menggunakan endpoint pola pemesan; jelaskan bahwa waktunya perkiraan.
- [ ] Sediakan pesan data kosong dan gagal, serta pastikan grafik dan filter dapat digunakan di HP.

**Selesai jika:** filter mengubah angka yang benar dan angka ringkasan dapat ditelusuri kembali ke data sintetis.

## MVP 8 — Tanya AI

### AE: pengenal jenis pertanyaan

- [ ] Gunakan kumpulan pertanyaan sintetis berlabel yang tersedia; periksa arti tiap label bersama tim.
- [ ] Pisahkan contoh pelatihan dan pengujian berdasarkan kelompok pertanyaan asal sebelum membuat variasi; hindari pertanyaan yang sangat mirip masuk ke kedua kelompok.
- [ ] Bersihkan teks sesuai kebutuhan dan latih sedikitnya dua model; bandingkan hasil pada data uji yang sama.
- [ ] Buat `POST /classify` di FastAPI: terima teks dan kembalikan jenis pertanyaan, skor, dan versi model.
- [ ] Coba pertanyaan kosong, pertanyaan di luar konteks, dan jenis yang sulit dibedakan; catat keterbatasan.

### AE: jawaban berdasarkan data

- [ ] Buat `POST /ask` di FastAPI: terima pertanyaan, halaman, dan konteks yang dikirim Express; kembalikan jawaban, sumber, jenis, dan status.
- [ ] Batasi jawaban pada konteks yang tersedia, minta sumber, dan tolak pertanyaan di luar konteks dengan bahasa yang mudah dimengerti.
- [ ] Tangani kuota habis, layanan gagal, dan batas waktu sesuai kontrak; jangan mengarang angka saat konteks tidak lengkap.
- [ ] Uji pertanyaan tentang saran dan perkiraan, pertanyaan luar konteks, serta konteks kosong; cek jawaban terhadap angka sumber.

### FS: endpoint dan panel AI

- [ ] Siapkan tabel riwayat pertanyaan, jawaban, sumber, status, dan waktu respons; jangan menyimpan kunci layanan di sana.
- [ ] Buat `POST /ai/tanya`: periksa panjang pertanyaan, ambil konteks seperlunya melalui backend, panggil FastAPI, dan simpan hasil atau kegagalan sesuai aturan.
- [ ] Pastikan resep rahasia dan data yang tidak diperlukan tidak ikut dikirim ke layanan generatif.
- [ ] Buat panel Tanya AI yang dapat dibuka dari halaman utama; tambahkan contoh pertanyaan, keadaan mengetik, jawaban, sumber, dan tombol coba lagi.
- [ ] Coba pertanyaan valid, luar konteks, terlalu panjang, kuota habis, dan layanan tidak tersedia. Pastikan angka aplikasi tetap dapat dilihat saat AI gagal.

**Selesai jika:** admin bisa bertanya dari HP dan memeriksa sumber jawaban; kegagalan AI tidak menghapus atau mengganti hasil hitung aplikasi.

## MVP 9 — Panduan, deploy, dan uji bersama

- [ ] **FS:** buat `/cara` berisi cara mencoba, arti status, asumsi yang belum dikonfirmasi, dan langkah uji pengguna.
- [ ] **FS:** periksa setiap tindakan penting punya keadaan memuat, berhasil, kosong, dan gagal; pastikan label, fokus keyboard, dan tampilan HP dapat digunakan.
- [ ] **FS:** pasang frontend, Express, database, dan FastAPI di lingkungan yang dipilih; siapkan konfigurasi rahasia dan alamat yang benar.
- [ ] **FS:** isi env produksi dengan nilai **baru** (jangan memakai `JWT_SECRET`, `ML_INTERNAL_KEY`, atau sandi dari lokal). Simpan salinan rahasia di pengelola sandi tim, bukan di chat grup atau repo.
- [ ] **FS:** set `DEMO_MODE=true` di deployment publik; tulis username dan sandi demo di README bagian "Cara mencoba", lengkap dengan catatan bahwa data direset setiap hari.
- [ ] **FS:** buat skrip `npm run seed:demo` (kosongkan tabel transaksi lalu isi ulang data sintetis dalam satu transaksi) dan jadwalkan setiap hari 02.00 WIB lewat Render Cron Job atau GitHub Actions. Uji sekali secara manual; pastikan skrip menolak berjalan jika `DEMO_MODE` bukan `true`.
- [ ] **FS:** pastikan HTTPS aktif di semua alamat, `GET /health` bisa diakses tanpa masuk, dan `GET /api/v1/gudang` tanpa masuk menghasilkan `401` di lingkungan produksi.
- [ ] **AE + FS:** pastikan FastAPI produksi menolak permintaan tanpa `X-Internal-Key` dan `/docs` FastAPI tidak terbuka bebas (dimatikan atau dikunci). Uji dengan curl langsung ke alamat Render FastAPI.
- [ ] **Semua:** lakukan cek rahasia sebelum repo dibuka untuk penilaian: `git log -p | grep -iE "api[_-]?key|secret|password"` dan pastikan `.env` serta file Excel asli tidak pernah ter-commit. Jika pernah, ganti kuncinya (menghapus commit saja tidak cukup).
- [ ] **FS + AE:** uji layanan lambat/tidur dan pemulihan; pastikan waktu tunggu dan pesan yang diterapkan sesuai kesepakatan, bukan angka yang bertentangan di dokumen lama.
- [ ] **Semua:** masuk → unggah riwayat sintetis → lihat perkiraan → hitung rak → lihat saran → hitung bahan dan jadwal → tanya AI di HP.
- [ ] **Semua:** ulangi dengan file salah, rak belum dihitung, data kurang, perkiraan gagal diperbarui, dan AI gagal. Catat hasil dan perbaiki hambatan utama.
- [ ] **Semua:** muat ulang aplikasi dan periksa data yang seharusnya tersimpan; dokumentasikan keterbatasan serta asumsi yang masih perlu konfirmasi ke Boja.

**MVP selesai jika:** alur utama berjalan online, data tersimpan, dan pengguna mendapat penjelasan saat terjadi kegagalan.

# MS1 — Pencatatan operasional dan model yang lebih matang

Mulai setelah alur MVP bisa dicoba. Sebelum mengerjakan Pesanan, pastikan keputusan apakah pencatatan dilakukan di aplikasi atau tetap lewat Excel sudah disepakati.

## MS1 1 — Pesanan dan pembayaran

### FS: endpoint pesanan

- [ ] Lengkapi tabel pesanan, baris, pembayaran, serta catatan perubahan; tentukan aturan nomor nota dan cegah nomor ganda.
- [ ] Buat `GET /pesanan`: daftar nota dengan filter kirim, bayar, pemesan, tanggal, dan urutan; dukung halaman daftar jika diperlukan.
- [ ] Buat `GET /pesanan/:id`: tampilkan detail nota, baris, harga saat dicatat, pembayaran, dan status.
- [ ] Buat `POST /pesanan`: periksa pemesan, produk, jumlah, harga, diskon, dan ongkir; simpan satu nota beserta barisnya dalam satu transaksi.
- [ ] Cegah klik/kirim ulang membuat nota ganda dengan kunci permintaan yang disepakati. Stok kurang boleh menjadi peringatan saat mencatat pesanan.
- [ ] Buat `PATCH /pesanan/:id`: koreksi dengan alasan, simpan sebelum/sesudah, dan terapkan aturan untuk nota yang sudah dikirim.
- [ ] Buat `POST /pesanan/:id/batal`: wajibkan alasan dan tolak perubahan status yang tidak sah.
- [ ] Buat `POST /pesanan/:id/kirim`: periksa stok dan status secara aman saat ada permintaan bersamaan; tolak jika stok tidak cukup dan jelaskan kekurangannya.
- [ ] Buat `POST /pesanan/:id/pembayaran`: catat nominal dan tanggal; hitung sisa dan status bayar; tolak pembayaran melebihi sisa.
- [ ] Buat `GET /pesanan/saran?pemesanId=...`: berikan saran berdasarkan maksimal tiga nota terakhir dan jelaskan bila riwayat kurang.
- [ ] Buat `GET /pesanan/export.xlsx`: unduh sesuai format yang disepakati dan filter yang berlaku.
- [ ] Uji pencatatan ganda, koreksi/batal tanpa alasan, stok kurang, dua pengiriman bersamaan, pembayaran berlebih, dan harga produk yang berubah setelah nota dibuat.

### FS: halaman Pesanan

- [ ] Buat `/pesanan`: daftar dan filter, detail nota, formulir pesanan, pilihan pemesan/produk, dan peringatan stok.
- [ ] Sambungkan tombol isi dari saran, koreksi, batal, tandai kirim, dan catat pembayaran; tampilkan kesalahan sesuai tindakannya.
- [ ] Buat tampilan cetak nota menggunakan fitur cetak browser dan tombol unduh Excel.
- [ ] Coba membuat nota berisi beberapa produk, mencetaknya, membayar sebagian, dan memeriksa kembali setelah halaman dimuat ulang.

## MS1 2 — Produksi dan perubahan stok

### FS: endpoint produksi

- [ ] Siapkan tabel produksi dan baris produksi; simpan rencana dan jumlah yang benar-benar jadi secara terpisah.
- [ ] Buat `GET /produksi?bulan=...` dan `POST /produksi` untuk melihat serta menyimpan rencana dari hasil hitung; cegah penyimpanan ganda akibat permintaan berulang.
- [ ] Buat `PATCH /produksi/:id` untuk mengubah rencana yang masih boleh diubah sesuai aturan status.
- [ ] Buat `POST /produksi/:id/mulai`, `POST /produksi/:id/selesai`, dan `POST /produksi/:id/batal`; periksa urutan status dan wajibkan alasan sesuai aturan.
- [ ] Buat `POST /produksi/:id/catatan` untuk mencatat hal yang terjadi selama produksi.
- [ ] Sambungkan produksi selesai sebagai penambah stok dan pengiriman pesanan sebagai pengurang stok setelah hitung rak terakhir. Pastikan transaksi dan permintaan bersamaan tidak menggandakan perubahan stok.
- [ ] Masukkan produksi yang masih direncanakan/dibuat ke perhitungan saran agar tidak menyarankan jumlah yang sudah dalam proses dua kali.
- [ ] Uji status yang tidak sah, jumlah jadi lebih sedikit dari rencana tanpa alasan, produksi dibatalkan, serta stok sebelum dan sesudah selesai.

### FS: halaman Produksi dan catatan

- [ ] Tambahkan tombol simpan rencana dari halaman Hitung produksi.
- [ ] Buat `/produksi` dengan daftar/kalender bulanan, detail rencana, tombol mulai/selesai/batal, dan form jumlah yang jadi.
- [ ] Buat `GET /catatan?bagian=...` dan halaman `/catatan` untuk melihat riwayat perubahan; lindungi catatan agar tidak bisa diubah atau dihapus sembarangan.
- [ ] Coba satu siklus: simpan rencana → mulai → selesai → periksa gudang → periksa catatan.

## MS1 3 — Laporan, DS, dan AE

- [ ] **FS:** buat `GET /laporan/produk-teratas` dan `GET /laporan/ritme-produksi`, lalu tampilkan grafik tambahan di `/laporan`.
- [ ] **DS:** tambahkan kandidat regresi mingguan dan fitur yang disepakati; bandingkan dengan metode awal memakai periode dan metrik yang sama.
- [ ] **DS:** lakukan uji berurutan berdasarkan waktu, catat MAE/WAPE, keterbatasan, dan alasan memilih model; hubungkan hasil pilihan ke layanan perkiraan.
- [ ] **DS + FS:** periksa saran isi pesanan berdasarkan tiga nota terakhir menggunakan kasus pemesan baru dan pemesan dengan riwayat sedikit.
- [ ] **AE:** evaluasi keseimbangan kelompok pertanyaan, coba penyesuaian model, dan tulis hasil uji pada data tersisih.
- [ ] **AE:** uji sedikitnya 10 pertanyaan di luar konteks; periksa angka pada jawaban terhadap konteks dan siapkan jawaban template untuk kasus yang memungkinkan.
- [ ] **FS + AE:** uji semua endpoint tulis, format error, respons lambat/kuota, serta kontrak API yang sudah diperbarui.

**MS1 selesai jika:** pencatatan pesanan dan produksi dapat digunakan dari awal sampai akhir, stok tetap konsisten, dan hasil uji model terdokumentasi.

## MS1 4 — Kalender kejadian dan cuaca

Rincian rancangan ada di [rencana teknis §5.5](rencana-teknis.md#55-kalender-kejadian--cuaca-faktor-luar). Kerjakan **kalender kejadian dulu**. Cuaca dikerjakan setelah kejadian selesai dan diuji; kalau waktu habis, cuaca pindah ke MS3 tanpa mengganggu yang lain.

### Semua: keputusan sebelum mulai

- [ ] Pasangkan Area Demo A–D ke kota acuan untuk cuaca (usulan: A→Batam, B→Jambi, C→Pekanbaru, D→Medan) dan catat di rencana teknis §11.
- [ ] Tanyakan ke klien: kapan biasanya pesanan ramai/sepi (Ramadan? berapa minggu sebelum Lebaran? musim hujan?), dan racikan mana yang paling terpengaruh. Catat jawabannya; kalau belum dijawab, pakai angka kecil bertanda **[ASUMSI]**.
- [ ] Sepakati nilai efek yang ditanam generator per racikan (X, Y, Z, W di §5.5.4) dan siapa yang menyetujuinya.
- [ ] Sepakati kalimat keterbatasan untuk README dan UI: hasil di data sintetis membuktikan sistem berjalan, bukan membuktikan faktor luar berpengaruh pada pesanan Boja.

### DS: kalender kejadian

- [ ] Buat `kalender_kejadian.csv` untuk seluruh rentang data sintetis (Des 2023 – Des 2026) + 6 bulan ke depan: Ramadan, Idulfitri, Iduladha, libur nasional, cuti bersama, libur sekolah, akhir tahun. Kolom sesuai Lampiran C.
- [ ] Isi kolom `sumber` untuk tiap baris (SKB 3 Menteri, Kemenag, kalender pendidikan). Tanggal yang belum resmi diberi `catatan=perkiraan`.
- [ ] Cek: tidak ada tanggal mulai setelah tanggal selesai, tidak ada duplikat kejadian yang sama di tanggal yang sama, dan tiap tahun punya tepat satu Ramadan dan satu Idulfitri.
- [ ] Buat fitur `minggu_ramadan`, `minggu_ke_lebaran`, `minggu_setelah_lebaran`, `minggu_libur`, `akhir_tahun` per minggu (Senin sebagai awal minggu, sama dengan `mingguan_per_racikan.csv`).
- [ ] Tulis uji kecil untuk fungsi fitur: minggu yang memuat Idulfitri → `minggu_ke_lebaran = 0`; 3 minggu sebelumnya → 3; minggu Ramadan yang hanya 2 harinya masuk Ramadan → `minggu_ramadan = 0`.

### DS: cuaca

- [ ] Buat `area_lokasi.csv` (area, kota acuan, latitude, longitude, label "lokasi acuan").
- [ ] Buat skrip `ds/scripts/tarik_cuaca.py`: ambil data harian dari Open-Meteo Historical API per area untuk seluruh rentang data, simpan `cuaca_harian.csv`. Simpan hasil mentah supaya tidak perlu memanggil API berulang kali.
- [ ] Ubah ke `cuaca_mingguan.csv` (Σ hujan, hari hujan ≥1 mm, rata-rata suhu maksimum, awal minggu Senin). Isi kolom `sumber = aktual`.
- [ ] Hitung normal iklim per area per minggu-dalam-tahun (rata-rata tahun lain) untuk dipakai di backtest dan untuk minggu ke-3/4 perkiraan.
- [ ] Cek: tidak ada minggu kosong per area, hujan ≥ 0, suhu dalam rentang wajar (mis. 18–40 °C). Laporkan baris yang hilang dan cara mengisinya.
- [ ] Cantumkan Open-Meteo sebagai sumber data di README beserta syarat pemakaiannya.

### DS: generator data sintetis

- [ ] Ubah `ds/scripts/buat_sintetis.py` supaya jumlah pesanan dikalikan efek kejadian dan efek cuaca (lag 1–2 minggu) sesuai §5.5.4, berbeda per racikan.
- [ ] Generator menulis `efek_tertanam.json` (efek, racikan terkena, seed). Pastikan file ini **tidak** ikut menjadi input model.
- [ ] Jalankan ulang dua kali dengan seed yang sama → hasil identik.
- [ ] Jalankan ulang pemeriksaan (`periksa_sintetis.py`, `periksa_seed_web.py`) dan perbarui `data_dictionary.md`, README dataset, serta paket `boja-dataset-sintetis-demo`.
- [ ] Bandingkan total bulanan sebelum dan sesudah efek ditanam; jelaskan perubahan besarnya di README supaya FS tidak kaget angka demo berubah.

### DS: eksperimen model

- [ ] Latih varian **A** (fitur dasar), **B** (A + kejadian), **C** (B + cuaca) dengan backtest walk-forward dan periode uji yang sama.
- [ ] Saat backtest, fitur cuaca minggu uji memakai cuaca sampai minggu sebelumnya atau normal iklim, **bukan** cuaca aktual minggu itu (cegah bocor).
- [ ] Laporkan MAE dan WAPE keseluruhan serta **MAE khusus minggu kejadian** (Ramadan dan 4 minggu sebelum Lebaran) dalam satu tabel.
- [ ] Bandingkan efek yang ditemukan model dengan `efek_tertanam.json` dan tulis hasilnya (cocok/tidak, kenapa).
- [ ] Pilih varian untuk produksi dengan aturan §5.5.3 dan tulis alasannya. Varian yang tidak dipakai tetap masuk README.

### AE: layanan perkiraan

- [ ] Perluas `POST /forecast` agar menerima `kejadian[]` dan `cuaca[]` (opsional). Tanpa keduanya, pakai varian A dan beri `meta.faktorLuar = false`.
- [ ] Tambahkan `hasil[].faktor[]` ke respons: `{ "jenis": "kejadian|cuaca", "label": "Mendekati Lebaran (3 minggu lagi)", "persen": 12 }`. Persen dihitung dari selisih prediksi dengan dan tanpa faktor tersebut.
- [ ] Validasi input: tanggal kejadian valid, area cuaca dikenal, nilai cuaca dalam rentang wajar → `422` dengan pesan jelas.
- [ ] Perbarui `openapi.yaml`, Swagger FastAPI, dan contoh di Lampiran A.6.
- [ ] Tambahkan contoh pertanyaan ke dataset intent (`data_perkiraan`): "Kenapa bulan depan naik?", "Ramadan nanti perlu stok lebih?", "Musim hujan pengaruh nggak?". Prompt Tanya AI hanya boleh menyebut faktor yang ada di `faktor[]`.

### FS: penyimpanan dan data

- [ ] Migrasi tabel `kalender_kejadian`, `area_lokasi`, `cuaca_mingguan` sesuai ERD §2.2. Unik `(area, minggu_mulai)` untuk cuaca.
- [ ] Seed kalender kejadian dan area lokasi dari file DS.
- [ ] Hari libur (`libur_nasional`, `cuti_bersama`) dari kalender ikut dipakai perhitungan jadwal produksi bersama `pengaturan.libur`. Uji: produksi yang melewati 1 Jan bergeser satu hari kerja.
- [ ] Buat job `cuaca:tarik` (sekali sehari, 03.00 WIB): ramalan 16 hari per area → upsert `sumber = ramalan`; minggu yang sudah lewat diganti `sumber = aktual`. Timeout 10 detik per panggilan.
- [ ] Jika Open-Meteo gagal: simpan error di log, jangan hapus data lama, dan tandai `meta.cuacaBasi = true` di `/perkiraan`. Perkiraan tetap dibuat.

### FS: endpoint

- [ ] `GET /kalender-kejadian?dari&sampai&jenis` → daftar kejadian.
- [ ] `POST /kalender-kejadian`: Joi (nama, jenis dari daftar tetap, tanggal mulai ≤ selesai, area `semua` atau area yang dikenal) → `201`; tanggal tidak sah → `400`.
- [ ] `PATCH /kalender-kejadian/:id` dengan alasan wajib → tercatat di `catatan`. Tidak ada `DELETE`; kejadian yang salah dinonaktifkan.
- [ ] `GET /cuaca?area&dari&sampai` → data mingguan dengan kolom `sumber`.
- [ ] `POST /perkiraan/refresh` mengirim kejadian ≤ 6 bulan ke depan dan cuaca mingguan ke FastAPI; `GET /perkiraan` dan `/perkiraan/:produkId` meneruskan `faktor[]` dan `meta.cuacaBasi`.
- [ ] Konteks Tanya AI untuk pertanyaan perkiraan ikut membawa `faktor[]` dan kejadian terdekat.

### FS: tampilan

- [ ] Drawer "Kenapa angkanya segini" di halaman Perkiraan menampilkan baris faktor (ikon kalender untuk kejadian, ikon awan untuk cuaca) dengan persen naik/turun. Tidak ada faktor → bagian ini disembunyikan.
- [ ] Beranda: satu peringatan kalau ada kejadian besar dalam 6 minggu ke depan, dengan tautan ke Perkiraan.
- [ ] Pengaturan → tab **Kalender kejadian**: daftar per tahun, tambah, ubah (alasan wajib), nonaktifkan. Tampilkan label "perkiraan" untuk tanggal yang belum resmi.
- [ ] Pengaturan → lokasi acuan per area, dengan keterangan bahwa lokasi hanya dipakai untuk mengambil cuaca.
- [ ] Jika `cuacaBasi`, tampilkan catatan kecil "Data cuaca terakhir diperbarui <tanggal>" di drawer, bukan error.
- [ ] Halaman Cara mencoba: tambah satu tugas uji ("Lihat kenapa perkiraan bulan Februari naik").

### Uji bersama

- [ ] Ubah tanggal Idulfitri di kalender → refresh perkiraan → faktor di drawer ikut berubah.
- [ ] Matikan akses ke Open-Meteo (URL salah di env lokal) → job gagal dengan log jelas, perkiraan tetap tampil, catatan cuaca basi muncul.
- [ ] Panggil `/forecast` tanpa `kejadian[]` dan `cuaca[]` → tetap `200` dengan varian A.
- [ ] Tanya AI "kenapa bulan depan naik?" → jawaban hanya menyebut faktor yang ada di respons perkiraan, tidak mengarang cuaca atau kejadian lain.

**MS1 4 selesai jika:** kalender kejadian tersimpan dan dipakai perkiraan serta jadwal produksi, tabel perbandingan A/B/C ada di README beserta keterbatasannya, dan faktor tampil di drawer. Cuaca boleh berstatus "dicoba, tidak dipakai" asalkan alasannya tertulis.

# MS2 — Jalur pertanyaan, panduan, dan riwayat AI

## Pertanyaan resep di Tanya AI

- [ ] **AE + FS:** rute intent `data_resep` ke jawaban template dari `resep_bahan`, tanpa memanggil LLM (rencana-teknis §6.2a).
- [ ] **AE + FS:** pastikan `resep_bahan` tidak pernah dikirim ke LLM atau dokumen RAG; untuk produksi hanya total hasil hitung yang boleh.
- [ ] **AE:** ukur recall `data_resep` di test set dan cek log permintaan LLM tidak memuat resep; tulis hasilnya di README.
- [ ] **Semua:** sebelum resep asli Boja dimasukkan, cek ketentuan data Gemini tier yang dipakai.

## Data per intent di Tanya AI

- [ ] **FS:** buat fungsi pengambil konteks per intent sesuai tabel rencana-teknis §6.2c; kirim hanya field intent itu ke `/ask`.
- [ ] **FS:** buat pengenalan produk, pemesan/kota, dan kata waktu dari teks pertanyaan (§6.2c); bila tidak cocok pakai bawaan dan sebutkan filter di jawaban.
- [ ] **FS:** simpan filter hasil pengenalan di `ai_riwayat` (kolom JSON `filter`).
- [ ] **AE + FS:** uji minimal 20 pertanyaan `data_bisnis` dan `data_perkiraan` dengan nama dan kata waktu berbeda; catat salah tangkap.

## Pertanyaan ambigu di Tanya AI

- [ ] **AE:** terapkan ambang skor §6.2b; di bawah ambang, kembalikan dua pilihan intent teratas, tanpa memanggil LLM.
- [ ] **FS:** tampilkan pilihan itu sebagai tombol di chat; klik mengirim ulang pertanyaan dengan intent terpilih.
- [ ] **AE:** setel ambang dari test set dan catat berapa persen pertanyaan yang memicu tanya balik.

## MS2 1 — Arahkan pertanyaan ke sumber yang tepat

- [ ] **AE:** gunakan kelompok pertanyaan yang disepakati; petakan pertanyaan produksi/perkiraan/bisnis ke data aplikasi, pertanyaan cara/SOP ke dokumen, dan pertanyaan luar konteks ke penolakan.
- [ ] **AE:** uji tiap jalur, termasuk salah klasifikasi, konteks kosong, dan pertanyaan yang tidak bisa dijawab.

## MS2 2 — Jawaban dari dokumen

- [ ] **AE:** siapkan panduan dan SOP yang diizinkan; jangan masukkan resep rahasia.
- [ ] **AE:** bagi dokumen menjadi bagian yang bisa dicari, buat indeks pencarian, dan siapkan cara membangun kembali indeks saat layanan dimulai bila penyimpanan tidak bertahan.
- [ ] **AE:** sambungkan jalur pertanyaan panduan ke pencarian tersebut dan minta AI menyebut judul sumber; jika sumber tidak ditemukan, katakan belum tahu.
- [ ] **AE:** uji pertanyaan yang jawabannya ada, tidak ada, dan bertentangan/kurang jelas di dokumen.

## MS2 3 — Riwayat di aplikasi

- [ ] **FS:** buat `GET /ai/riwayat` untuk membaca riwayat yang telah disimpan sejak MVP, dengan perlindungan sesi.
- [ ] **FS:** tampilkan riwayat, jenis pertanyaan, sumber, dan keadaan gagal/kosong pada panel AI.
- [ ] **FS + AE:** uji dari pertanyaan pengguna sampai sumber jawaban terlihat dengan benar.

**MS2 selesai jika:** tiap jenis pertanyaan melewati jalur yang disepakati dan admin bisa melihat sumber serta riwayatnya.

# MS3 — Tambahan jika waktu cukup

## MS3 1 — Ongkir dan pelacakan

- [ ] **FS:** pilih dan verifikasi penyedia serta batas biayanya; simpan kunci di server dan bungkus komunikasi dalam satu modul.
- [ ] **FS:** buat `GET /ongkir/tujuan?cari=...` untuk mencari tujuan; simpan pilihan tujuan pemesan dan asal pengiriman sesuai kontrak.
- [ ] **FS:** buat `GET /ongkir?pemesanId=...&beratGram=...`; hitung berat sesuai asumsi yang dikonfirmasi, tampilkan pilihan tarif, dan batasi pemanggilan yang tidak perlu.
- [ ] **FS:** sediakan input ongkir manual ketika tarif tidak tersedia; simpan angka ongkir pada nota saat dicatat.
- [ ] **FS:** buat `POST /pesanan/:id/resi` untuk menyimpan nomor resi dan kurir, serta `GET /pesanan/:id/lacak` untuk mengambil status kiriman.
- [ ] **FS:** tampilkan pilihan ongkir, isian resi, status kiriman, waktu pembaruan, dan pesan gagal pada halaman pesanan.
- [ ] **FS:** uji tujuan belum diatur, kunci salah, kuota habis, berat tidak sah, dan nomor resi salah; catatan lama tidak boleh tertimpa oleh respons gagal.

## MS3 2 — Tambahan AI dan kualitas penggunaan

- [ ] **AE:** jika waktu cukup, buat bot Telegram untuk ringkasan dan pertanyaan menggunakan layanan yang sudah ada; lindungi akses dan jangan menjadwalkan pengiriman tanpa kesepakatan tim.
- [ ] **AE:** bot hanya membalas `chat_id` di env `TELEGRAM_ALLOWED_CHAT_IDS`; pesan dari chat lain diabaikan tanpa balasan dan dicatat di log. Uji dari akun Telegram yang tidak terdaftar.
- [ ] **AE:** jika memakai webhook, daftarkan dengan `secret_token` dan tolak permintaan yang header `X-Telegram-Bot-Api-Secret-Token`-nya tidak cocok. Token bot hanya ada di env server.
- [ ] **AE + FS:** bot memanggil Express dengan kunci internal tersendiri (bukan cookie admin), dan semua pertanyaan dari bot tetap tercatat di `ai_riwayat` dengan pelaku `telegram:<chat_id>`.
- [ ] **DS:** jika data dan waktu cukup, coba deteksi pesanan tidak biasa; jelaskan bahwa tanda tersebut hanya peringatan dan uji pada data sintetis.
- [ ] **Semua:** lakukan sesi uji pengguna memakai halaman Cara mencoba; catat bagian yang membingungkan dan perbaiki hambatan yang paling mengganggu.
- [ ] **FS:** periksa navigasi keyboard, label formulir, kontras, ukuran tombol, dan tampilan HP pada alur utama.

**MS3 selesai jika:** fitur tambahan yang dipilih dapat dicoba bersama dan hambatan penggunaan utama sudah ditangani atau dicatat.

# Backlog — Belum dikerjakan

- [ ] Membuat draf pesanan dari tempelan chat WhatsApp.
- [ ] Sinkronisasi Google Calendar dan WhatsApp Cloud API.
- [ ] Banyak akun dan peran pengguna, termasuk persetujuan koreksi. Saat dikerjakan: tabel `pengguna`, ganti sandi dari aplikasi, sesi yang bisa dicabut per perangkat, dan alur lupa sandi lewat email.
- [ ] Modul kas, gaji, utang, dan konsinyasi.
- [ ] Pengiriman sebagian per baris dan model bahasa lokal.

Pilih ulang daftar ini bersama tim setelah kebutuhan dan waktu tersedia jelas.
