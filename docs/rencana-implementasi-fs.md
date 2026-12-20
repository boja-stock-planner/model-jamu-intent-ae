# Rencana implementasi FS: starter project

**Tujuan:** membangun fondasi `web/` (React) dan `api/` (Express) yang berjalan, teruji, dan rapi, ditambah **satu fitur contoh dari ujung ke ujung** (Pengaturan › Angka dasar). Tim FS cukup meniru polanya untuk modul lain.

**Arsitektur:** satu repo, dua folder yang tidak saling meng-import. `web/` hanya bicara ke `api/` lewat HTTP `/api/v1`. Di lokal, Vite meneruskan `/api` ke Express; di produksi, Netlify melakukan hal yang sama (K7). Setiap modul backend dan setiap fitur frontend berdiri sendiri: tidak boleh meng-import modul/fitur lain, hanya `shared/`.

**Stack:** Node 22 LTS, ESM JavaScript. API: Express 5, Joi, `pg`, node-pg-migrate, bcrypt, jsonwebtoken, cookie-parser, helmet, express-rate-limit, swagger-ui-express, Vitest + Supertest. Web: Vite, React, React Router, Tailwind CSS v4, shadcn/ui (JSX), Axios, TanStack Query, sonner, Vitest + Testing Library + MSW. Postgres 16 (lokal lewat Docker, produksi di Neon).

**Acuan (baca sebelum mengerjakan task terkait):**

| Dokumen | Dipakai untuk |
|---|---|
| `mockup/index.html` | **Acuan utama tampilan dan teks.** Token warna (`:root`), menu (`NAV`, `NAV_EXTRA`), label status (`STATUS`), halaman Angka dasar (`tabAngka()`), ikon (`<symbol id="i-…">`) |
| `docs/rencana-teknis.md` | ERD §2.2, aturan data §2.3, endpoint §3, keamanan §3.2, komponen §4, format error Lampiran A.0, cara porting mockup Lampiran D |
| `ds/output/sintetis/seed_web/` | Data demo, satu CSV per tabel, urutan impor di README-nya |
| `docs/checklist-pengembangan.md` | Pekerjaan lanjutan setelah starter selesai |

## Aturan global (berlaku di semua task)

- **Tanpa jejak alat bantu AI di repo.** Pesan commit tidak memuat trailer `Co-Authored-By`, `Generated with`, atau nama alat. Tidak ada komentar, README, atau nama file yang menyebut alat bantu penulisan kode.
- **File instruksi agen tidak masuk git:** `AGENTS.md`, `CLAUDE.md`, `.codex/`, `.claude/`, `.cursor/`, `.impeccable/`.
- **Data sensitif tidak masuk git:** `docs/*.xlsx` (workbook asli), `.env`. Hanya data sintetis dari `ds/output/sintetis/`.
- **Commit:** Conventional Commits berbahasa Inggris pendek (`feat(api): add pengaturan module`). Satu task = satu commit atau lebih, tidak dicampur antar-task.
- **Bahasa kode:** kata kerja bahasa Inggris + kata benda domain bahasa Indonesia, sama dengan ERD: `findPengaturan`, `updatePengaturan`, `recordCatatan`. Satu konsep satu kata: `pengaturan` (bukan settings/config di domain), `catatan` (bukan log/audit).
- **Teks yang dilihat admin diambil persis dari mockup.** Jangan menulis ulang label atau pesan.
- **Batas modul (ditegakkan lint di Task 7 dan 12):**
  - API: `src/modules/<a>/` tidak meng-import `src/modules/<b>/`. Hanya file `*.repo.js` dan `src/shared/db.js` yang meng-import `pg`. Hanya `src/config.js` dan `scripts/` yang membaca `process.env`. File `*.rules.js` (logika murni) tidak meng-import express, pg, atau joi.
  - Web: `src/features/<a>/` tidak meng-import `src/features/<b>/`. Hanya `src/shared/api/` yang meng-import axios. Warna hanya lewat token, tidak ada hex di komponen.
- **Konstanta bernama dengan satuan** (`SESSION_TTL_DAYS`, `UPLOAD_MAX_BYTES`) di file pemiliknya. Nilai per lingkungan masuk env lewat `config.js`.
- **Tes database memakai Postgres sungguhan** (`boja_test`), bukan tiruan repo.

## Aturan keterbacaan

Kode harus bisa dibaca programmer junior tanpa komentar dan tanpa membuka file lain. Simpel bukan berarti asal: strukturnya tetap rapi, hanya tanpa trik.

1. **Satu fungsi, satu tugas.** Tidak ada fungsi "monster". Kalau nama fungsinya butuh kata "dan", pecah jadi dua. Fungsi yang hanya mengatur urutan langkah (orkestrator) boleh, asalnya isinya panggilan fungsi lain yang namanya jelas.
2. **Nama dibaca seperti kalimat.** `hitungKebutuhanBahan`, `isStokCukup`, `pengaturanLama`. Dilarang nama kabur: `data`, `info`, `tmp`, `val`, `res2`, `x`, `flag`, `obj`, `helper`, `util`. Boolean diawali `is`/`has`/`can`/`should`.
3. **Tidak ada argumen `true`/`false` misterius.** `findPengaturan(tx, true)` diganti dua fungsi bernama jelas, misalnya `findPengaturan(tx)` dan `findPengaturanAndLock(tx)`.
4. **Keluar cepat (early return).** `if` bersarang maksimal 2 tingkat. Tidak ada ternary bertingkat.
5. **Tidak ada angka atau teks nyasar.** Angka diberi nama bersatuan (`KELIPATAN_PRODUKSI_SACHET`, `HARI_PERKIRAAN`). Angka yang bisa diatur admin dibaca dari `pengaturan`, bukan konstanta. Teks yang tampil ke admin diambil dari mockup dan disimpan di satu tempat per fitur.
6. **Tidak ada bahasa mini atau trik.** Pakai library apa adanya: Joi ditulis langsung sebagai Joi, SQL ditulis sebagai SQL. Pakai `for` biasa kalau lebih jelas dari `reduce` berantai. Kondisi diberi nama: `if (hasNoChanges(perubahan))`, bukan `if (!Object.keys(sesudah).length)`.
7. **Komentar hanya untuk "kenapa".** Kalau perlu komentar untuk menjelaskan "apa", ganti namanya.
8. **Satu kata satu konsep** di seluruh repo, mengikuti ERD (`pengaturan`, `catatan`, `pemesan`, `pesanan`).

Aturan 1, 2, 4, 5 ditegakkan ESLint (Task 15). Aturan 3, 6, 7, 8 dicek saat review.

## Yang sengaja belum dikerjakan starter

**Arah multi-user berikutnya:** tahap awal tetap satu akun dan satu peran, dengan data usaha yang dipakai bersama. Siapkan autentikasi agar kelak setiap akun memiliki ID tetap yang dipakai dalam sesi dan catatan perubahan, tanpa memisahkan data usaha per pengguna. Penyimpanan akun saat ini masih memakai environment dan harus disesuaikan ketika fondasi identitas dikerjakan. Pengelolaan banyak akun, role, dan izin terperinci menyusul sesuai kebutuhan; jangan menganggapnya sudah tersedia.

Semua modul lain di `rencana-teknis.md` §3 (saran, hitung, gudang, perkiraan, unggah, laporan, ai, pesanan, produksi, catatan), panel Tanya AI, dan grafik. **Klien layanan DS/AE sudah disiapkan di Task 14** dalam mode `mock`, jadi modul perkiraan dan ai bisa dibangun sebelum FastAPI siap. Peta lanjutannya ada di bagian akhir dokumen ini. Skema tabelnya **sudah** dibuat di Task 3 dan datanya sudah di-seed di Task 4, jadi tim tinggal menulis modulnya.

## Hasil akhir yang bisa dilihat

1. `docker compose up -d && npm run dev` di root → buka `http://localhost:5173`.
2. Halaman **Masuk** → login dengan akun demo dari `api/.env.example`.
3. **AppShell** seperti mockup: sidebar di laptop, bottom nav di HP (≤1023 px), 10 menu, mode terang/gelap.
4. **Pengaturan › Angka dasar** menampilkan 9 angka dari database (termasuk kapasitas giling dan susut bertanda "contoh"). Ubah angka → isi alasan → tersimpan, muncul toast, tercatat di tabel `catatan`. Angka tidak valid → pesan merah per kolom.
5. `http://localhost:3000/api/docs` → Swagger.
6. `npm run check` di root → lint, aturan batas modul, dan semua tes hijau. CI GitHub Actions menjalankan hal yang sama.
7. Database berisi seluruh data demo sintetis (23 produk, 12 pemesan, 238 nota, 2.413 baris nota).
8. `GET /api/v1/health` menampilkan `mlMode: "mock"`. Saat FastAPI dari DS/AE siap, cukup ganti env `ML_MODE=http`, `ML_BASE_URL`, dan `ML_INTERNAL_KEY`. Tidak ada kode modul atau web yang berubah.

## Review focus (kasus yang paling mungkin bikin rusak)

1. **Isi `pengaturan` dari CSV berbentuk teks JSON** (`"[1,2,3,4,5,6]"`). Kalau dimuat sebagai string, `hariKerja` jadi teks. Tes di Task 4 memastikan tipenya array.
2. **Kode dengan nol di depan** (`pemesan.kode` `0001`, `pesanan.no` `001`). Kalau parser CSV mengubah jadi angka, nolnya hilang. Tes di Task 4.
3. **PATCH pengaturan sebagian** (hanya `gilingKgPerHari`). Kunci lain tidak boleh berubah, dan `catatan.sebelum/sesudah` hanya memuat kunci yang berubah. Tes di Task 6.
4. **PATCH tanpa perubahan nilai** (angka sama). Tidak menulis `catatan`, tetap 200. Tes di Task 6.
5. **Sesi habis saat admin sedang di halaman.** Interceptor 401 mengarahkan ke `/masuk?lanjut=<path>` dan kembali setelah masuk; `lanjut` yang bukan path internal diabaikan. Tes di Task 9.

---

### Task 1: Siapkan repo

**Files:**
- Create: `.gitignore`, `README.md`, `package.json` (root, workspaces), `docker-compose.yml`, `.nvmrc`, `.editorconfig`
- Modify: `mockup/index.html:5`, `mockup/palet.html:2` (hapus `<meta name="claude:viewport-fit-sides" …>`)

- [ ] **Step 1: Pindahkan riwayat git lama mockup keluar repo.** `mockup/.git` berisi riwayat dengan trailer alat bantu AI. Pindahkan, jangan hapus: `mv mockup/.git ../stockplanner-mockup-git-backup`. Folder mockup lalu ikut repo utama sebagai file biasa.
- [ ] **Step 2: Hapus meta tag** `claude:viewport-fit-sides` dari dua file mockup. Tampilan tidak berubah.
- [ ] **Step 3: Tulis `.gitignore`** berisi: `node_modules/`, `dist/`, `coverage/`, `.env`, `.env.*` kecuali `!.env.example`, `AGENTS.md`, `CLAUDE.md`, `.codex/`, `.claude/`, `.cursor/`, `.impeccable/`, `docs/*.xlsx`, `*.log`, `.DS_Store`.
- [ ] **Step 4: Root `package.json`** dengan `"private": true`, `"workspaces": ["api", "web"]`, scripts `dev` (`concurrently "npm run dev -w api" "npm run dev -w web"`), `check` (`npm run check -w api && npm run check -w web`). `.nvmrc` = `22`.
- [ ] **Step 5: `docker-compose.yml`**: satu service `postgres:16`, port `5432`, user/password `boja`/`boja`, volume bernama, dan skrip init yang membuat dua database `boja_dev` dan `boja_test`.
- [ ] **Step 6: `README.md` root** sementara: nama proyek, satu paragraf masalah (ambil dari `rencana-umum.md` §1), struktur folder, cara menjalankan (diisi lengkap di Task 13).
- [ ] **Step 7: Verifikasi** `git init && git add -A && git status`: tidak ada `.xlsx`, `AGENTS.md`, `.impeccable/`, atau `mockup/.git` yang ter-stage. `docker compose up -d` lalu `psql postgres://boja:boja@localhost:5432/boja_test -c 'select 1'` berhasil.
- [ ] **Step 8: Commit** `chore: initialize monorepo with docs, dataset, and mockup`

### Task 2: API kerangka, config, dan format error

**Files:**
- Create: `api/package.json`, `api/src/config.js`, `api/src/app.js`, `api/src/server.js`, `api/src/shared/httpError.js`, `api/src/shared/errorHandler.js`, `api/src/shared/requestId.js`, `api/src/modules/health/health.routes.js`, `api/.env.example`
- Test: `api/src/config.test.js`, `api/src/app.test.js`

**Interfaces:**
- Produces:
  - `loadConfig(env: object) -> Config` (frozen). `Config = { nodeEnv, isProduction, port, databaseUrl, adminUsername, adminPasswordHash, jwtSecret, sessionVersion, sessionTtlDays, demoMode }`. Divalidasi Joi; env salah → throw `Error` berisi semua nama env yang salah.
  - `createApp({ config, db }) -> express.Application`. Tidak memanggil `listen`; `server.js` yang memanggil.
  - `class HttpError extends Error { constructor(status: number, code: string, message: string, extra?: { fields?, detail? }) }` + pembuat singkat `notFound(message)`, `validationError(fields)`, `unauthorized()`, `conflict(message, detail?)`.
  - `GET /api/v1/health` → `200 { data: { status: "ok", demoMode } }`, tanpa sesi.

- [ ] **Step 1: Tulis tes config.** `loadConfig` dengan env lengkap mengembalikan objek beku; `JWT_SECRET` kurang dari 32 karakter → throw dengan pesan memuat `JWT_SECRET`; `PORT` kosong → default `3000`; `SESSION_TTL_DAYS` default `7`; `SESSION_VERSION` default `1`.
- [ ] **Step 2: Tulis tes app.** Dengan Supertest:
  - `GET /api/v1/health` → 200, body `{ data: { status: "ok", demoMode: false } }`, header `X-Request-Id` ada.
  - `GET /api/v1/tidak-ada` → 404 `{ error: { code: "NOT_FOUND", message: "Alamat tidak ditemukan." } }`.
  - Route uji yang melempar `new Error("boom")` → 500 `{ error: { code: "INTERNAL", message: "Ada kesalahan di server. Data tidak berubah.", detail: { requestId } } }` dan stack tidak ikut terkirim.
  - Body JSON > 100 kb → 413.
- [ ] **Step 3: Jalankan** `npm test -w api`. Harus gagal karena modul belum ada.
- [ ] **Step 4: Implementasikan.** Urutan middleware sesuai `rencana-teknis.md` §3.2 "Middleware Express": `helmet → trust proxy (1) → requestId → express.json({ limit: JSON_BODY_LIMIT }) → cookieParser → routes → 404 → errorHandler`. `JSON_BODY_LIMIT = "100kb"` di `app.js`. Format error mengikuti Lampiran A.0. `server.js` = `loadConfig(process.env)` → buat pool → `createApp` → `listen`.
- [ ] **Step 5: Jalankan** `npm test -w api`. Harus PASS.
- [ ] **Step 6: Commit** `feat(api): add express skeleton with config and error format`

### Task 3: Skema database dan migrasi

**Files:**
- Create: `api/src/shared/db.js`, `api/migrations/001_skema_awal.sql` (atau `.js` node-pg-migrate), `api/test/dbTestSetup.js`
- Test: `api/migrations/skema.test.js`

**Interfaces:**
- Produces:
  - `createPool(databaseUrl: string) -> pg.Pool`
  - `withTransaction(pool, work: (tx) => Promise<T>) -> Promise<T>`. `tx` punya `.query()` sama seperti pool, jadi fungsi repo menerima `db` berupa pool **atau** `tx`.
  - `resetTestDatabase() -> Promise<pg.Pool>` di `api/test/dbTestSetup.js`: migrate down-all lalu up di `boja_test`, kembalikan pool.
  - npm scripts: `migrate` (up), `migrate:down`.

- [ ] **Step 1: Tulis tes skema** terhadap `boja_test`:
  - Semua tabel ERD `rencana-teknis.md` §2.2 ada, **kecuali** `kalender_kejadian`, `area_lokasi`, `cuaca_mingguan` (milik MS1-4, dibuat modulnya nanti).
  - `UPDATE catatan …` dan `DELETE FROM catatan …` ditolak trigger dengan pesan `catatan bersifat append-only`.
  - `INSERT pesanan_baris` dengan `unit = 'liter'` ditolak (CHECK `unit IN ('pcs','kg')`).
  - Enum teks lain sebagai CHECK: `produk.jenis`, `pesanan.status_kirim`, `pesanan.status_bayar`, `produksi.status`, `ai_riwayat.status` dengan nilai persis dari ERD.
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Tulis migrasi** dari ERD: tipe kolom persis seperti ERD (`text` untuk `produk.id`, `pemesan.kode`, `pesanan.no`; `uuid` default `gen_random_uuid()`; `jsonb` untuk `pengaturan.nilai`, `catatan.sebelum/sesudah`, dll.). FK dengan `ON DELETE RESTRICT`. Unique: `pemesan.kode`, `pesanan.no`, `produksi.kode`, `(pesanan_id, produk_id)` di `pesanan_baris`. Trigger append-only di `catatan`. Index di semua kolom FK dan `pesanan.tanggal`.
- [ ] **Step 4: Jalankan** tes, harus PASS. Jalankan juga `npm run migrate:down -w api` lalu `migrate` lagi tanpa error.
- [ ] **Step 5: Commit** `feat(api): add initial database schema`

### Task 4: Seed data demo

**Files:**
- Create: `api/scripts/seedDemo.js`, `api/scripts/seedDemo.csv.js`
- Test: `api/scripts/seedDemo.test.js`

**Interfaces:**
- Consumes: `createPool`, `withTransaction` (Task 3)
- Produces: `seedDemo(pool, seedDir: string) -> Promise<Record<tableName, rowCount>>`, npm script `seed:demo` yang memakai `ds/output/sintetis/seed_web` relatif ke root repo.

- [ ] **Step 1: Tulis tes** di `boja_test` (migrate fresh, lalu `seedDemo`):
  - Jumlah baris: produk 23, pemesan 12, bahan 22, resep_bahan 72, pesanan 238, pesanan_baris 2413, pembayaran 237, pengaturan 11, forecast 13.
  - `select kode from pemesan order by kode limit 1` → `'0001'` (teks, nol tetap).
  - `select nilai from pengaturan where kunci = 'hariKerja'` → array JS `[1,2,3,4,5,6]`, bukan string.
  - `select nilai from pengaturan where kunci = 'gilingKgPerHari'` → `30`.
  - Sel kosong menjadi `NULL`: `produksi_baris.jadi` NULL semua.
  - Menjalankan `seedDemo` dua kali tidak error dan jumlah tetap sama (kosongkan semua tabel transaksi dulu dalam satu transaksi, lalu isi ulang).
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Implementasikan.** Urutan tabel sesuai `seed_web/README.md` "Urutan impor". Parsing pakai `csv-parse` dengan `cast: false` (semua teks); konversi ke tipe dilakukan Postgres (`$1::jsonb`, `$1::int`) supaya nol depan aman. String kosong → `null`. Kosongkan tabel dengan `TRUNCATE … RESTART IDENTITY CASCADE` — trigger append-only tidak menahan TRUNCATE; tulis komentar *kenapa* itu boleh (seed demo, K4).
- [ ] **Step 4: Jalankan** tes, harus PASS. Lalu `npm run migrate -w api && npm run seed:demo -w api` di `boja_dev`.
- [ ] **Step 5: Commit** `feat(api): add demo seed from synthetic dataset`

### Task 5: Autentikasi admin

**Files:**
- Create: `api/src/modules/auth/auth.routes.js`, `auth.schema.js`, `auth.service.js`, `api/src/shared/requireAuth.js`, `api/scripts/hashPassword.js`
- Modify: `api/src/app.js` (pasang route auth, lalu `requireAuth` untuk semua route lain kecuali `/health` dan `/api/docs`)
- Test: `api/src/modules/auth/auth.test.js`

**Interfaces:**
- Consumes: `Config` (Task 2), `HttpError`
- Produces:
  - `POST /api/v1/auth/masuk { username, password }` → 200 `{ data: { username } }` + cookie `sid`. Salah → 401 `{ code: "UNAUTHORIZED", message: "Username atau sandi salah." }`.
  - `POST /api/v1/auth/keluar` → 204, cookie dihapus.
  - `GET /api/v1/auth/saya` → 200 `{ data: { username } }` atau 401.
  - `requireAuth(config)` middleware → isi `req.user = { sub }`.
  - npm script `hash-password` (membaca sandi dari argumen, mencetak hash bcrypt).

Konstanta di `auth.service.js`: `BCRYPT_COST = 12`, `SESSION_COOKIE_NAME = "sid"`. Di `auth.routes.js`: `LOGIN_MAX_FAILURES = 5`, `LOGIN_WINDOW_MS = 15 * 60 * 1000`.

- [ ] **Step 1: Tulis tes** (hash sandi uji dibuat di setup tes):
  - Masuk benar → 200, header `Set-Cookie` memuat `sid=`, `HttpOnly`, `SameSite=Lax`, `Path=/`.
  - Masuk dengan username salah dan sandi salah → keduanya 401 dengan `message` yang **sama persis**.
  - Body tanpa `password` → 400 `VALIDATION_ERROR` dengan `fields.password`.
  - 6 kali gagal berturut-turut → percobaan ke-6 mendapat 429 `LOGIN_LOCKED`, pesan "Terlalu banyak percobaan. Coba lagi dalam 15 menit.", ada header `Retry-After`.
  - `GET /auth/saya` dengan cookie valid → 200; tanpa cookie → 401 `"Sesi berakhir, silakan masuk lagi."`; token dengan `ver` lebih kecil dari `SESSION_VERSION` → 401.
  - `GET /api/v1/health` tetap 200 tanpa cookie.
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Implementasikan** sesuai `rencana-teknis.md` §3.2 K1, K2, K5, K6, K9, K11. Perbandingan username memakai `crypto.timingSafeEqual` pada buffer dengan panjang disamakan. Cookie `Secure` hanya bila `config.isProduction`.
- [ ] **Step 4: Jalankan** tes, harus PASS.
- [ ] **Step 5: Commit** `feat(api): add single admin authentication`

### Task 6: Modul contoh `pengaturan` (pola untuk semua modul)

Ini modul acuan. Tulis rapi karena akan ditiru. Struktur file per modul:

```
modules/pengaturan/
  pengaturan.routes.js   express: baca req, panggil service, kirim res
  pengaturan.schema.js   Joi: bentuk body/query
  pengaturan.rules.js    logika murni (tanpa express/pg/joi)
  pengaturan.service.js  alur: transaksi, repo, catatan
  pengaturan.repo.js     SQL saja, kembalikan objek domain
  pengaturan.test.js
```

**Files:**
- Create: file di atas, `api/src/shared/catatanWriter.js`
- Modify: `api/src/app.js` (pasang router)
- Test: `api/src/modules/pengaturan/pengaturan.test.js`, `pengaturan.rules.test.js`

**Interfaces:**
- Consumes: `withTransaction` (Task 3), `requireAuth` (Task 5), `validationError`
- Produces:
  - `PENGATURAN_FIELDS` di `pengaturan.rules.js`: **satu sumber** daftar kunci dan batasnya. Joi schema dibangun dari sini.
  - `pickChangedPengaturan(before: Pengaturan, patch: Partial<Pengaturan>) -> { sebelum, sesudah }` (hanya kunci yang nilainya benar-benar berubah; bandingkan array dengan nilai, bukan referensi).
  - `recordCatatan(db, { bagian, aksi, objekId, sebelum, sesudah, alasan, oleh }) -> Promise<void>` di `shared/catatanWriter.js`. Ini satu-satunya penulis tabel `catatan` (aturan §2.3); modul pesanan, produksi, dan gudang nanti memakainya juga.
  - `GET /api/v1/pengaturan` → 200 `{ data: Pengaturan }`, `Pengaturan` = objek 11 kunci (bentuk sama dengan `SET` di mockup).
  - `PATCH /api/v1/pengaturan { nilai: Partial<Pengaturan>, alasan: string }` → 200 `{ data: Pengaturan }`.

Batas validasi di `PENGATURAN_FIELDS`:

| Kunci | Aturan |
|---|---|
| `gramPerSachet` | angka > 0 |
| `kemasPerHari`, `masaSimpan`, `jarakProduksi`, `hariBikin` | bilangan bulat ≥ 1 |
| `gilingKgPerHari` | angka > 0 |
| `susutGiling` | angka ≥ 0 dan < 100 (persen) |
| `cadangan` | angka 0–100 (persen) |
| `kirimHari` | bilangan bulat ≥ 0 |
| `hariKerja` | array unik bilangan bulat 0–6, minimal 1 isi |
| `libur` | array unik tanggal `YYYY-MM-DD` |

- [ ] **Step 1: Tulis tes rules** (`pengaturan.rules.test.js`, tanpa database):
  - `pickChangedPengaturan({ gilingKgPerHari: 30, susutGiling: 10 }, { gilingKgPerHari: 40 })` → `{ sebelum: { gilingKgPerHari: 30 }, sesudah: { gilingKgPerHari: 40 } }`.
  - Nilai sama → `{ sebelum: {}, sesudah: {} }`.
  - `hariKerja` `[1,2,3]` vs `[1,2,3]` → tidak berubah.
- [ ] **Step 2: Tulis tes endpoint** (database `boja_test` hasil seed Task 4, sesi login):
  - `GET` → 200, `data.gilingKgPerHari === 30`, `data.hariKerja` = `[1,2,3,4,5,6]`.
  - `GET` tanpa cookie → 401.
  - `PATCH { nilai: { gilingKgPerHari: 40 }, alasan: "Mesin baru" }` → 200, `data.gilingKgPerHari === 40`, `data.susutGiling === 10`. Baris baru di `catatan`: `bagian = 'Pengaturan'`, `aksi = 'Angka dasar diubah'`, `sebelum = {"gilingKgPerHari":30}`, `sesudah = {"gilingKgPerHari":40}`, `alasan = 'Mesin baru'`, `oleh = 'admin'` (dari sesi, bukan body).
  - `PATCH` tanpa `alasan` → 400, `fields.alasan` = "Alasan wajib diisi."
  - `PATCH { nilai: { susutGiling: 100, hariKerja: [] }, alasan: "x" }` → 400 dengan **dua** field salah sekaligus (`abortEarly: false`).
  - `PATCH` dengan kunci tidak dikenal (`{ nilai: { kapasitasOven: 3 } }`) → 400.
  - `PATCH` dengan nilai sama → 200, jumlah baris `catatan` tidak bertambah.
  - Transaksi: dengan `vi.mock` pada `shared/catatanWriter.js` yang membuat `recordCatatan` melempar error, `PATCH` → 500 dan `GET` berikutnya masih `gilingKgPerHari === 30`.
- [ ] **Step 3: Jalankan** tes, harus gagal.
- [ ] **Step 4: Implementasikan.** Repo menyimpan per kunci (`UPDATE pengaturan SET nilai = $2 WHERE kunci = $1`). Service: `withTransaction` → baca → `pickChangedPengaturan` → jika ada perubahan, update + `recordCatatan`. Pesan validasi bahasa Indonesia siap tampil.
- [ ] **Step 5: Jalankan** tes, harus PASS.
- [ ] **Step 6: Commit** `feat(api): add pengaturan module as reference pattern`

### Task 7: Kontrak API, Swagger, dan penjaga batas modul API

**Files:**
- Create: `api/openapi.yaml`, `api/src/shared/apiDocs.js`, `api/eslint.config.js`, `api/.dependency-cruiser.cjs`
- Modify: `api/package.json` (scripts `lint`, `lint:boundaries`, `check` = lint + boundaries + test), `api/src/app.js`
- Test: `api/src/app.test.js` (tambah)

- [ ] **Step 1: Tambah tes**: `GET /api/docs` → 200 HTML tanpa sesi; `GET /api/docs/openapi.json` → JSON dengan path `/api/v1/pengaturan`, `/api/v1/auth/masuk`, `/api/v1/health`.
- [ ] **Step 2: Tulis `openapi.yaml`** untuk endpoint yang sudah ada saja, skema error dari Lampiran A.0 sebagai komponen yang dipakai ulang. Endpoint lain ditambah oleh modulnya masing-masing.
- [ ] **Step 3: ESLint** flat config: `no-magic-numbers` (abaikan -1, 0, 1, indeks array, nonaktif di tes), `n/no-process-env` (kecuali `src/config.js` dan `scripts/`), `id-denylist` untuk `data, info, item, obj, tmp, val, result, helper, util, manager`. Catatan: `data` di body respons `{ data }` adalah protokol Lampiran A.0, jadi aturan ini hanya untuk nama variabel, bukan properti. Di web, `data` dikeluarkan dari `id-denylist` karena `const { data } = useQuery()` adalah bentuk baku TanStack Query.
- [ ] **Step 4: dependency-cruiser** dengan aturan di "Aturan global › Batas modul (API)". Tambahkan satu file pelanggaran sementara, pastikan `npm run lint:boundaries` gagal, lalu hapus.
- [ ] **Step 5: Jalankan** `npm run check -w api`. Harus PASS.
- [ ] **Step 6: Commit** `chore(api): add openapi docs and boundary lint`

### Task 8: Web kerangka, token dari mockup, dan AppShell

**Files:**
- Create: `web/` dari template Vite React (JS), `web/vite.config.js` (proxy `/api` → `http://localhost:3000`), `web/src/styles/tokens.css`, `web/src/styles/index.css`, `web/public/icons.svg`, `web/src/shared/ui/Icon.jsx`, `web/src/app/navigation.js`, `web/src/app/AppShell.jsx`, `web/src/app/router.jsx`, `web/src/app/ThemeToggle.jsx`, `web/src/features/<halaman>/<Halaman>Page.jsx` untuk 10 halaman, `web/components.json` (shadcn, `tsx: false`)
- Test: `web/src/app/AppShell.test.jsx`

**Interfaces:**
- Produces:
  - `PRIMARY_NAV`, `SECONDARY_NAV` di `navigation.js`: `[{ path, label, shortLabel, icon }]`, diambil dari `NAV` dan `NAV_EXTRA` mockup. Path: `/` Beranda, `/pesanan` Pesanan, `/produksi` Produksi, `/gudang` Isi gudang, `/laporan` Laporan, `/perkiraan` Perkiraan, `/hitung` Hitung produksi, `/catatan` Catatan perubahan, `/pengaturan` Pengaturan, `/cara` Cara mencoba. `shortLabel` mengikuti `renderNav()` (contoh "Gudang").
  - `<Icon name="home" />` memakai sprite `icons.svg` yang disalin dari semua `<symbol id="i-…">` di mockup.
  - `<PageHeader eyebrow title />` di `web/src/shared/ui/` sesuai kelas `.hello` di mockup.

- [ ] **Step 1: Tulis tes AppShell** (Testing Library, `MemoryRouter` di `/pengaturan`):
  - Semua 10 label menu tampil.
  - Link "Pengaturan" punya `aria-current="page"`.
  - Tombol tema mengganti `document.documentElement.dataset.theme` dan menyimpan ke `localStorage` kunci `boja-theme` (sama dengan `setTheme()` mockup); kalau `localStorage` melempar error, tidak crash.
- [ ] **Step 2: Jalankan** `npm test -w web`, harus gagal.
- [ ] **Step 3: Token.** Salin blok `:root`, `@media (prefers-color-scheme: dark)`, dan `:root[data-theme="dark"]` dari mockup **apa adanya** ke `tokens.css`. Hex yang masih tertulis langsung di CSS mockup (mis. tombol utama, toast) dijadikan token baru dulu (`rencana-teknis.md` D.4). Petakan ke Tailwind v4 dengan `@theme inline` (`--color-brand: var(--brand)`, dst.) dan ke variabel shadcn (`--background: var(--bg)`, `--primary: var(--brand)`, dst.). Font Geist dan Geist Mono dari Google Fonts seperti mockup.
- [ ] **Step 4: AppShell** mengikuti struktur mockup (`#sideNav`, `#topNav`, `#bottomNav`, `#crumb` "Boja Factory / <halaman>"): sidebar di ≥1024 px, bottom nav 5 menu utama di ≤1023 px. Cek nilai jadi lewat DevTools *Computed* di mockup (`rencana-teknis.md` D.5 langkah 2), bukan aturan CSS pertama yang ditemukan. Halaman selain Pengaturan cukup `PageHeader` + teks "Bagian ini sedang dibangun."
- [ ] **Step 5: Jalankan** tes, harus PASS. Jalankan `npm run dev -w web`, bandingkan dengan mockup di lebar 375 px dan 1280 px, terang dan gelap.
- [ ] **Step 6: Commit** `feat(web): add app shell and design tokens from mockup`

### Task 9: Klien API, sesi, dan halaman Masuk

**Files:**
- Create: `web/src/shared/api/httpClient.js`, `web/src/shared/api/apiError.js`, `web/src/app/providers.jsx`, `web/src/app/RequireAuth.jsx`, `web/src/features/auth/LoginPage.jsx`, `web/src/features/auth/authApi.js`, `web/src/test/server.js` (MSW)
- Test: `web/src/features/auth/LoginPage.test.jsx`, `web/src/app/RequireAuth.test.jsx`

**Interfaces:**
- Produces:
  - `httpClient`: instance Axios, `baseURL: "/api/v1"`, `withCredentials: true`. Satu-satunya file yang meng-import axios.
  - `toApiError(error) -> { status, code, message, fields }`. Bila respons tidak berbentuk Lampiran A.0 (jaringan putus, server tidur), `message` = "Server belum bisa dihubungi. Coba lagi sebentar."
  - `onUnauthorized(handler)`: interceptor 401 (kecuali dari `/auth/masuk`) memanggil handler sekali.
  - `useCurrentAdmin()` (TanStack Query, `GET /auth/saya`), `useLogin()`, `useLogout()`.
  - `<RequireAuth>` membungkus semua route selain `/masuk`.

- [ ] **Step 1: Tulis tes** dengan MSW:
  - Buka `/pengaturan` tanpa sesi → diarahkan ke `/masuk?lanjut=%2Fpengaturan`.
  - Isi username/sandi benar → kembali ke `/pengaturan`.
  - `lanjut=https://contoh.com` atau `lanjut=//contoh.com` → setelah masuk ke `/`, bukan ke situs luar.
  - Sandi salah → pesan dari server ("Username atau sandi salah.") tampil, isian tidak terhapus.
  - Server 429 `LOGIN_LOCKED` → tombol Masuk nonaktif.
  - Saat request berjalan, tombol menampilkan status proses dan nonaktif.
  - Di halaman mana pun, respons 401 → cache query dibersihkan, toast "Sesi berakhir, silakan masuk lagi.", diarahkan ke `/masuk?lanjut=<path sekarang>`.
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Implementasikan** sesuai `rencana-teknis.md` §3.2 "Alur di frontend" langkah 1–4. Halaman Masuk memakai gaya `.card` dan `.input` mockup; mockup tidak punya layar masuk, jadi tidak menambah elemen di luar form, judul, dan pesan error.
- [ ] **Step 4: Jalankan** tes, harus PASS.
- [ ] **Step 5: Commit** `feat(web): add api client, session guard, and login page`

### Task 10: Komponen umpan balik bersama

**Files:**
- Create: `web/src/shared/ui/` → `Toaster.jsx` (sonner), `InlineError.jsx`, `Skeleton.jsx`, `EmptyState.jsx`, `StatusChip.jsx`, `ReasonDialog.jsx`, `NumberField.jsx`; `web/src/shared/copy/status.js`
- Test: `web/src/shared/ui/feedback.test.jsx`

**Interfaces:**
- Produces:
  - `STATUS_LABELS` di `status.js`: salinan persis `STATUS` mockup (`segera` "Segera dibuat", `perlu` "Perlu dibuat", `aman` "Aman", `lebih` "Kebanyakan", `belum` "Belum bisa diperkirakan", `belum-hitung` "Isi gudang belum dihitung", `rencana` "Sudah direncanakan") beserta kelas warnanya.
  - `<StatusChip status />`, `<InlineError message onRetry? />`, `<Skeleton />`, `<EmptyState title description action? />`.
  - `<ReasonDialog open title description onConfirm(alasan) onCancel />`: tombol konfirmasi nonaktif selama alasan kosong.
  - `<NumberField label unit hint flag? error? />`: format `id-ID`, `flag` menampilkan penanda "contoh" seperti `.flag` mockup.

Komponen di sini tidak tahu fitur apa pun. Varian baru ditambah di komponen, bukan kelas khusus di halaman (D.4 aturan 3).

- [ ] **Step 1: Tulis tes**: `StatusChip` untuk setiap kunci menampilkan label persis di atas; `ReasonDialog` memanggil `onConfirm("Mesin baru")` dan tombolnya nonaktif saat kosong; `InlineError` menampilkan tombol "Coba lagi" hanya bila `onRetry` ada; `NumberField` dengan `error` memasang `aria-invalid="true"` dan pesan terhubung lewat `aria-describedby`.
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Implementasikan** dengan primitive shadcn (`dialog`, `input`, `button`, `badge`, `skeleton`) yang di-style ulang lewat token.
- [ ] **Step 4: Jalankan** tes, harus PASS.
- [ ] **Step 5: Commit** `feat(web): add shared feedback components`

### Task 11: Fitur contoh Pengaturan › Angka dasar

**Files:**
- Create: `web/src/features/pengaturan/PengaturanPage.jsx`, `AngkaDasarTab.jsx`, `pengaturanApi.js`, `angkaDasarFields.js`
- Test: `web/src/features/pengaturan/AngkaDasarTab.test.jsx`

**Interfaces:**
- Consumes: `httpClient`, `toApiError` (Task 9); `NumberField`, `ReasonDialog`, `InlineError`, `Skeleton`, toast (Task 10)
- Produces: `usePengaturan()`, `useUpdatePengaturan()` (TanStack Query; sukses → invalidate `["pengaturan"]`).

`angkaDasarFields.js` = salinan array `F` dari `tabAngka()` mockup: kunci, label, satuan, "Dipakai untuk", dan penanda contoh (`gilingKgPerHari`, `susutGiling`, `jarakProduksi`, `hariBikin`). Ini label tampilan; aturan validasi tetap milik API.

- [ ] **Step 1: Tulis tes** dengan MSW:
  - Saat memuat → skeleton tampil; setelah itu 9 field dengan nilai dari server, field `gilingKgPerHari` bertanda "contoh".
  - Ubah "Giling per hari" ke 40 → klik Simpan → `ReasonDialog` muncul → isi "Mesin baru" → request `PATCH` membawa `{ nilai: { gilingKgPerHari: 40 }, alasan: "Mesin baru" }` (hanya field yang berubah) → toast berhasil.
  - Tombol Simpan nonaktif selama tidak ada perubahan, dan saat request berjalan.
  - Server 400 dengan `fields.susutGiling` → pesan merah di bawah field itu, nilai yang diketik tetap ada.
  - Server mati saat GET → `InlineError` dengan "Coba lagi", klik → request ulang.
  - Tab lain (Daftar pemesan & produk, Resep racikan, Unggah data pesanan, Kualitas perkiraan) tampil sebagai tab dengan label mockup, isinya "Bagian ini sedang dibangun."
- [ ] **Step 2: Jalankan** tes, harus gagal.
- [ ] **Step 3: Implementasikan.** Susunan dan teks mengikuti `pagePengaturan()` dan `tabAngka()`: eyebrow "Pengaturan", judul "Angka dasar, resep, dan data", kalimat pembuka "Ubah angka di sini dan semua halaman ikut berubah…", tab di laptop dan `<select>` di HP. Hari kerja ikut ditampilkan dan bisa diubah (urutan Sen–Min seperti mockup). Teks "Libur: …" dibentuk dari `libur` server, bukan tanggal tetap.
- [ ] **Step 4: Jalankan** tes, harus PASS. Uji manual lewat `npm run dev`: ubah angka, muat ulang halaman, angka tetap.
- [ ] **Step 5: Commit** `feat(web): add pengaturan angka dasar as reference feature`

### Task 12: Penjaga batas modul web

**Files:**
- Create: `web/eslint.config.js` (tambah aturan), `web/.dependency-cruiser.cjs`
- Modify: `web/package.json` (scripts `lint`, `lint:boundaries`, `check`)

- [ ] **Step 1: Aturan** sesuai "Aturan global › Batas modul (Web)", ditambah `no-restricted-syntax` yang menolak literal warna hex (`/#[0-9a-fA-F]{3,8}\b/`) di `src/**/*.jsx`.
- [ ] **Step 2: Uji aturannya**: buat sementara impor `features/auth` dari `features/pengaturan`, pastikan `npm run lint:boundaries -w web` gagal, lalu hapus.
- [ ] **Step 3: Jalankan** `npm run check` di root. Harus PASS.
- [ ] **Step 4: Commit** `chore(web): add boundary lint`

### Task 13: CI, konfigurasi deploy, dan dokumentasi serah terima

**Kriteria starter untuk tim:** anggota baru dapat menjalankan aplikasi dan tes dari clone bersih dengan mengikuti README, lalu membuat fitur baru dengan meniru contoh Pengaturan. Dokumentasi harus menerangkan prasyarat, konfigurasi, migrasi dan seed, perintah tes dan lint, struktur modul, kontrak API, serta cara menangani kendala awal yang umum. Sertakan contoh tes untuk aturan bisnis, endpoint dengan database Postgres sungguhan, dan alur antarmuka; jelaskan cara menjalankan tiap kelompok tes dan syaratnya. CI menjalankan pemeriksaan yang sama agar perubahan anggota bisa diperiksa sebelum digabung.

**Files:**
- Create: `.github/workflows/ci.yml`, `web/netlify.toml`, `render.yaml`, `api/README.md`, `web/README.md`, `AGENTS.md` (diabaikan git)
- Modify: `README.md`

- [ ] **Step 1: CI.** Satu workflow pada push dan pull request: Node dari `.nvmrc`, service `postgres:16` dengan database `boja_test`, `npm ci`, `npm run check`, `npm run build -w web`.
- [ ] **Step 2: Deploy config.**
  - `web/netlify.toml`: base `web`, build `npm run build`, publish `dist`; redirect `/api/*` → `<URL Render>/api/:splat` status 200 **sebelum** fallback SPA `/*` → `/index.html` 200. URL Render belum ada; tulis `https://GANTI-DENGAN-URL-RENDER.onrender.com` dan jelaskan di README bahwa nilai ini diisi setelah deploy API pertama.
  - `render.yaml`: web service Node, `rootDir: api`, build `npm ci`, start `npm run migrate && npm start`, health check `/api/v1/health`, env dari §3.2 dengan `sync: false` untuk rahasia.
- [ ] **Step 3: README root** (bahasa Indonesia, tanpa menyebut alat bantu AI): masalah yang diselesaikan, struktur folder, prasyarat (Node 22, Docker), langkah menjalankan lokal (`docker compose up -d`, `cp api/.env.example api/.env`, `npm install`, `npm run migrate -w api`, `npm run seed:demo -w api`, `npm run dev`), akun demo, cara ganti sandi (K17), daftar perintah, dan sumber data (dataset sintetis di `ds/`).
- [ ] **Step 4: `api/README.md`**: cara menambah modul baru dengan meniru `pengaturan` (6 file, langkah tes dulu), aturan batas modul, cara menambah endpoint ke `openapi.yaml`. **`web/README.md`**: cara menambah fitur baru dengan meniru `features/pengaturan`, memakai token dan komponen `shared/ui`, mengambil teks dari mockup.
- [ ] **Step 5: `AGENTS.md`** (tidak di-commit): ringkasan "Aturan global" dokumen ini, perintah `npm run check`, dan larangan trailer/jejak alat bantu di commit.
- [ ] **Step 6: Verifikasi** dari clone bersih: ikuti README root langkah demi langkah sampai bisa masuk dan mengubah Angka dasar. `git status` tidak menunjukkan `AGENTS.md`. `git log --format=%B | grep -iE 'co-authored|generated|claude|gpt|codex'` kosong.
- [ ] **Step 7: Commit** `chore: add ci, deploy config, and handoff docs`

### Task 14: Klien layanan DS/AE dengan mode mock

Model DS dan layanan AE belum siap. Express tetap harus bisa dibangun dan dicoba sekarang, lalu pindah ke FastAPI asli **hanya dengan mengganti env**. Karena memang ada dua penyedia (mock sekarang, FastAPI nanti), di sini interface dibenarkan: dua implementasi, satu kontrak, satu suite tes kontrak yang dijalankan ke keduanya.

**Files:**
- Create: `api/src/shared/mlClient/createMlClient.js`, `mockMlClient.js`, `httpMlClient.js`, `mlErrors.js`, `fixtures/forecast.json` (salinan `ds/output/sintetis/forecast_contoh.json` dari folder induk, apa adanya)
- Modify: `api/src/config.js`, `api/.env.example`, `api/src/app.js` (`createApp({ config, db, mlClient })`), `api/src/server.js`, `api/src/modules/health/health.routes.js`, `api/openapi.yaml`
- Test: `api/src/shared/mlClient/mlClient.contract.test.js`, `httpMlClient.test.js`, `mockMlClient.test.js`

**Interfaces:**
- Consumes: `Config`, `HttpError` (Task 2)
- Produces:
  - Config baru: `mlMode` (`"mock" | "http"`, env `ML_MODE`, default `"mock"`), `mlBaseUrl` (`ML_BASE_URL`, wajib bila `http`), `mlInternalKey` (`ML_INTERNAL_KEY`, ≥32 karakter, wajib bila `http`), `mlTimeoutMs` (`ML_TIMEOUT_MS`, default `20000`).
  - `createMlClient(config) -> MlClient`. Satu-satunya tempat yang memilih implementasi. Modul lain hanya menerima `mlClient` dari `createApp`, tidak pernah meng-import `httpMlClient`/`mockMlClient` langsung (tambahkan ke aturan dependency-cruiser).
  - `MlClient` (keempat fungsi async, mengembalikan tipe domain camelCase, bukan bentuk JSON FastAPI):
    - `checkHealth() -> { isReady: boolean, modelForecast: string, modelIntent: string }`
    - `requestForecast({ orders: [{ tanggal, produkId, qty }], horizonHari }) -> ForecastRun`, dengan `ForecastRun = { model, dataSampai, metrik: { mae, wape, pembanding }, hasil: [{ produkId, perkiraan, bawah, atas, mae, tren, status }] }`
    - `classifyQuestion(text) -> { intent, skor, model }`
    - `askQuestion({ pertanyaan, halaman, intent, konteks }) -> { intent, skor, jawaban, sumber, status, model }`
  - Kesalahan dilempar sebagai `HttpError` dengan kode dan pesan dari `rencana-teknis.md` Lampiran A.0 dan A.10:

| Kejadian di FastAPI | `HttpError` |
|---|---|
| Tidak bisa terhubung / 5xx | 503 `ML_UNAVAILABLE` "Server perkiraan sedang menyala, coba 1 menit lagi." |
| Lewat `mlTimeoutMs` pada `/forecast`, `/classify` | 504 `ML_TIMEOUT` "Jawaban terlalu lama." |
| Lewat `mlTimeoutMs` pada `/ask`, atau 504 `AI_TIMEOUT` | 504 `AI_TIMEOUT` "Jawaban terlalu lama, coba lagi." |
| 429 `AI_QUOTA` | 429 `AI_QUOTA` "Tanya AI sedang tidak bisa menjawab. Kuota hari ini habis. Angka di aplikasi tetap bisa dipakai." |
| 422 | 500 `INTERNAL` (salah kontrak, bukan salah admin) |

Perilaku **mock** (tidak memanggil jaringan, tidak mengarang angka):
- `checkHealth` → `{ isReady: true, modelForecast: "mock", modelIntent: "mock-keyword" }`.
- `requestForecast` → isi `fixtures/forecast.json` diubah ke camelCase; `orders` diabaikan. `model` tetap `"mock"` supaya halaman bisa memberi label contoh.
- `classifyQuestion` → aturan kata kunci, `model: "mock-keyword"`, `skor: MOCK_INTENT_SKOR` (konstanta `0.5`). Kata kunci diambil dari cabang `aiAnswer()` mockup lalu dipetakan ke enam intent `rencana-teknis.md` §6.2: pola "kapan / pesan lagi / jarak / omzet / lunas" → `data_bisnis`; "percaya / meleset / akurat / naik / turun / tren / perkiraan" → `data_perkiraan`; "resep / takaran / gram per" → `data_resep`; "cara / gimana / bagaimana / langkah" → `cara_sop`; "bahan / giling / jadwal / selesai / stok / gudang / perlu dibuat / produksi" → `data_produksi`; selain itu `luar`. Urutan cek mengikuti urutan ini.
- `askQuestion` → intent `luar`: `status: "ditolak"`, jawaban persis teks penolakan Lampiran A.10. Intent lain: `status: "template"`, `sumber: []`, `model: "mock"`, jawaban "Ini jawaban contoh. Tanya AI asli akan menjawab memakai data di aplikasi setelah layanan AI tersambung." Tanpa angka apa pun.

Perilaku **http**: `fetch` bawaan Node dengan `AbortSignal.timeout(config.mlTimeoutMs)`, header `X-Internal-Key: config.mlInternalKey`, path dan bentuk body sesuai `rencana-teknis.md` §5.4, §6.4, dan A.14 (`produk_id`, `horizon_hari`, `data_sampai` di kabel; camelCase di domain). Pemetaan snake_case ↔ camelCase hanya ada di `httpMlClient.js`.

- [ ] **Step 1: Tulis tes kontrak** `mlClient.contract.test.js`: satu `describe.each` yang dijalankan ke `mockMlClient` dan ke `httpMlClient` yang diarahkan ke server FastAPI tiruan (Express kecil di dalam tes, port acak) yang mengembalikan contoh persis dari §5.4 dan §6.4. Untuk keduanya: `requestForecast` mengembalikan `hasil[0]` yang punya `produkId`, `perkiraan`, `bawah`, `atas`, `status`; `classifyQuestion("brp kg jahe buat produksi ini?").intent` adalah salah satu dari enam intent; `askQuestion` mengembalikan `status` salah satu dari `ok | template | ditolak`; `checkHealth().isReady === true`. Bila env `ML_CONTRACT_URL` diisi, suite yang sama juga dijalankan ke FastAPI asli di URL itu (dengan `ML_CONTRACT_KEY`); tanpa env itu bagian ini dilewati. Tambah npm script `test:contract` yang hanya menjalankan file ini.
- [ ] **Step 2: Tulis tes http** `httpMlClient.test.js` dengan server tiruan yang sama: header `X-Internal-Key` terkirim; respons 429 `AI_QUOTA` → `HttpError` 429 `AI_QUOTA`; server tidak menyala → 503 `ML_UNAVAILABLE`; server menunda lebih lama dari `mlTimeoutMs = 100` → 504 `ML_TIMEOUT` di `requestForecast` dan 504 `AI_TIMEOUT` di `askQuestion`; 422 → 500 `INTERNAL`; `produk_id` di kabel menjadi `produkId` di hasil.
- [ ] **Step 3: Tulis tes mock** `mockMlClient.test.js`: `classifyQuestion("Siapa presiden Indonesia?").intent === "luar"` dan `askQuestion` untuknya `status === "ditolak"`; `classifyQuestion("Kapan Kedai Purnama pesan lagi?").intent === "data_bisnis"`; `classifyQuestion("resep rempah pagi berapa gram per sachet")` → `data_resep`; jawaban `template` tidak mengandung digit (`/\d/`); `requestForecast` mengembalikan `model === "mock"` dan 14 baris `hasil`: 13 berstatus `ok` dan 1 berstatus `data_kurang` dengan `perkiraan === null`.
- [ ] **Step 4: Tambah tes config dan health**: `ML_MODE=http` tanpa `ML_BASE_URL` → `loadConfig` throw dengan nama env itu; `ML_MODE=lain` → throw; default `mlMode === "mock"`. `GET /api/v1/health` → `data.mlMode === "mock"`.
- [ ] **Step 5: Jalankan** `npm test -w api`. Harus gagal.
- [ ] **Step 6: Implementasikan.** Tidak menambah dependency HTTP baru (pakai `fetch` bawaan).
- [ ] **Step 7: Jalankan** `npm run check -w api`. Harus PASS.
- [ ] **Step 8: Tambah ke `api/README.md`** bagian "Menyambungkan layanan DS/AE": kontrak yang harus dipenuhi FastAPI (tautan ke §5.4, §6.4, A.14), tiga env yang diganti, dan cara memastikan sambungan (`GET /api/v1/health` memperlihatkan `mlMode: "http"`, lalu jalankan tes kontrak ke URL FastAPI asli dengan `ML_CONTRACT_URL=<url> npm run test:contract -w api`).
- [ ] **Step 9: Commit** `feat(api): add ds/ae service client with mock mode`

### Task 15: Kunci aturan keterbacaan dan rapikan kode yang sudah ada

Tidak ada perilaku baru. Semua tes yang ada harus tetap hijau tanpa diubah isinya (boleh diubah hanya nama fungsi yang di-import).

**Files:**
- Modify: `api/eslint.config.js`, `web/eslint.config.js`, `AGENTS.md` (diabaikan git), lalu semua file sumber yang dilaporkan lint
- Modify (temuan review yang sudah pasti): `api/src/modules/pengaturan/pengaturan.repo.js`, `pengaturan.service.js`, `pengaturan.rules.js`, `pengaturan.schema.js`

- [ ] **Step 1: Tambah aturan ESLint** di `api` dan `web`, berlaku untuk kode sumber (tes dikecualikan dari `max-lines-per-function`, `max-statements`, dan `no-magic-numbers`):

| Aturan | Nilai |
|---|---|
| `complexity` | 8 |
| `max-depth` | 2 |
| `max-params` | 3 (lebih dari itu, kirim satu objek bernama) |
| `max-lines-per-function` | 40 untuk `.js`, 60 untuk komponen `.jsx` (abaikan baris kosong dan komentar) |
| `max-statements` | 15 |
| `max-lines` | 200 per file |
| `no-nested-ternary` | error |
| `no-magic-numbers` | sudah ada dari Task 7/12 |
| `id-length` | min 3, kecuali `i`, `id`, `db`, `tx` |
| `id-denylist` | `data` (kecuali di web, lihat Task 7), `info`, `item`, `obj`, `tmp`, `val`, `res2`, `flag`, `helper`, `util`, `manager` |
| `no-param-reassign` | error |
| `prefer-const` | error |

- [ ] **Step 2: Jalankan** `npm run check` di root. Catat semua pelanggaran. Harus gagal.
- [ ] **Step 3: Rapikan temuan review di modul `pengaturan`** (contoh acuan untuk tim):
  - `findPengaturan(tx, true)` → `findPengaturan(db)` dan `findPengaturanAndLock(tx)`.
  - `if (Object.keys(sesudah).length)` → early return dengan `hasNoChanges(perubahan)`.
  - Hapus bahasa mini `PENGATURAN_FIELDS` (`type: 'weekdays'`, `exclusive: true`, dll.) dan konversinya. `pengaturan.schema.js` menulis aturan langsung sebagai Joi, satu baris per kunci, dengan batas di tabel Task 6 dan konstanta bernama (`MAX_PERSEN = 100`, `HARI_TERAKHIR_DALAM_MINGGU = 6`). Joi schema itu satu-satunya sumber aturan.
  - Nama di service dibuat terbaca: `pengaturanLama`, `perubahan`, `permintaan`.
- [ ] **Step 4: Rapikan sisa pelanggaran lint** di semua file. Fungsi atau komponen yang terlalu panjang dipecah per tugas dengan nama yang jelas (contoh: `AngkaDasarTab.jsx` dipecah jadi daftar field, form hari kerja, dan tombol simpan). Jangan mematikan aturan dengan `eslint-disable`; kalau benar-benar perlu, tulis alasannya di baris yang sama dan sebutkan di pesan commit.
- [ ] **Step 5: Perbarui `AGENTS.md`** dengan bagian "Aturan keterbacaan" dari dokumen ini.
- [ ] **Step 6: Jalankan** `npm run check` di root. Harus PASS, dan jumlah tes sama dengan sebelum Step 1.
- [ ] **Step 7: Commit** `refactor: enforce readability rules` (pisah per folder bila besar: `refactor(api): …`, `refactor(web): …`).

### Task 16: Sesi siap multi-user dan tes E2E smoke

Dua bagian kecil yang menyiapkan masa depan tanpa membangunnya sekarang.

**Bagian A: identitas sesi.** Sekarang `requireAuth` membandingkan token langsung dengan `config.adminUsername`, dan sesi hanya berisi username. Setelah task ini, sesi memakai **ID akun** dan setiap request tahu **peran**-nya. Asal akun dikumpulkan di satu file. Nanti, saat tabel akun dibuat, hanya file itu yang berubah.

Yang **tidak** dibuat sekarang: tabel akun, halaman kelola akun, middleware `requireRole` (baru dibuat saat peran kedua benar-benar ada), dan pemisahan data per pengguna (data usaha tetap dipakai bersama).

**Files:**
- Create: `api/src/modules/auth/akun.source.js`
- Modify: `api/src/shared/session.js`, `api/src/shared/requireAuth.js`, `api/src/modules/auth/auth.service.js`, `auth.routes.js`, `api/openapi.yaml`, `web/src/features/auth/authApi.js` (dan pemakainya)
- Test: `api/src/modules/auth/auth.test.js` (tambah), `api/src/modules/pengaturan/pengaturan.test.js` (sesuaikan bila perlu)

**Interfaces:**
- Produces:
  - `ROLE_ADMIN = "admin"` di `api/src/shared/session.js`.
  - `Akun = { id, username, role, passwordHash }`.
  - `findAkunByUsername(config, username) -> Akun | null` dan `findAkunById(config, id) -> Akun | null` di `akun.source.js`. Satu-satunya file yang tahu akun disimpan di mana. Sekarang membaca env: satu akun dengan `id = ENV_ADMIN_AKUN_ID` (konstanta `"admin"`, agar `catatan.oleh` lama tetap cocok), `username = config.adminUsername`, `role = ROLE_ADMIN`, `passwordHash = config.adminPasswordHash`.
  - `verifyCredentials(config, credentials) -> Akun | null` (bukan boolean lagi). Perbandingan waktu-konstan dan pesan salah yang sama tetap dipertahankan.
  - `createSession(config, akun) -> token`, JWT `sub = akun.id`, payload `{ ver }`. Peran **tidak** disimpan di token; dibaca dari `findAkunById` di setiap request supaya perubahan peran langsung berlaku.
  - `req.user = { sub: akun.id, role: akun.role }`.
  - `GET /api/v1/auth/saya` → `{ data: { id, username, role } }`. `POST /auth/masuk` mengembalikan bentuk yang sama.
  - Web: hook `useCurrentAdmin` diganti nama `useCurrentAkun` (satu kata satu konsep: `akun`), mengembalikan `{ id, username, role }`.

- [ ] **Step 1: Tambah tes** di `auth.test.js`: masuk → `data.role === "admin"` dan `data.id === "admin"`; `GET /auth/saya` → bentuk yang sama; token valid dengan `sub` yang tidak dikenal `findAkunById` → 401; `PATCH /pengaturan` tetap menulis `catatan.oleh = "admin"` (ID akun, bukan isi body). Semua tes auth lama tetap lulus.
- [ ] **Step 2: Jalankan** `npm test -w api`, harus gagal.
- [ ] **Step 3: Implementasikan.** `requireAuth`: verifikasi token → cek `ver` → `findAkunById(config, token.sub)` → bila `null`, 401 → isi `req.user`. Tidak ada lagi perbandingan dengan `config.adminUsername` di luar `akun.source.js`.
- [ ] **Step 4: Tambah ke `api/README.md`** bagian "Nanti: banyak akun dan peran". Langkahnya: (1) migrasi tabel `akun (id uuid, username unik, password_hash, role, aktif)`, (2) ganti isi `akun.source.js` agar membaca tabel, (3) buat `requireRole(...roles)` saat peran kedua ada, (4) buat halaman kelola akun. Modul lain tidak perlu diubah karena hanya memakai `req.user`.
- [ ] **Step 5: Jalankan** `npm run check` di root. Harus PASS.
- [ ] **Step 6: Commit** `refactor(api): identify sessions by account id and role`

**Bagian B: tes E2E smoke.** Tes unit dan endpoint sudah ada; yang belum ada adalah satu tes yang membuka browser sungguhan dan melewati web → Express → Postgres sekaligus.

**Files:**
- Create: `e2e/package.json`, `e2e/playwright.config.js`, `e2e/tests/smoke.spec.js`, `e2e/README.md`
- Modify: `package.json` root (workspace `e2e`, script `test:e2e`), `scripts/init-databases.sql` (tambah database `boja_e2e`), `.github/workflows/ci.yml` (job terpisah `e2e`)

**Interfaces:**
- Produces: `npm run test:e2e` di root. Sebelum tes, Playwright `globalSetup` menjalankan `migrate` dan `seed:demo` ke `boja_e2e`. `webServer` menyalakan API (`DATABASE_URL` ke `boja_e2e`, akun demo dari `api/.env.example`) dan web (Vite). Hanya browser Chromium. Folder `e2e/` tidak meng-import kode `api/` atau `web/`; ia hanya memakai URL dan perintah npm.

- [ ] **Step 1: Tulis tiga skenario** di `smoke.spec.js` memakai selektor berbasis peran/label (`getByRole`, `getByLabel`), bukan kelas CSS:
  - **Masuk dan ubah angka dasar:** buka `/` → diarahkan ke `/masuk` → isi username `admin` dan sandi demo → masuk → buka menu Pengaturan → ubah "Giling per hari" dari `30` ke `35` → Simpan → isi alasan "Uji E2E" → konfirmasi → toast berhasil tampil → muat ulang halaman → nilai masih `35`.
  - **Sandi salah:** isi sandi salah → teks "Username atau sandi salah." tampil, tetap di `/masuk`.
  - **Tampilan HP:** viewport 375×812 setelah masuk → bottom nav tampil berisi 5 menu utama dari `PRIMARY_NAV`.
- [ ] **Step 2: Jalankan** `npm run test:e2e`, harus gagal sebelum konfigurasi lengkap, lalu lengkapi konfigurasi sampai lulus.
- [ ] **Step 3: CI.** Job `e2e` terpisah dari `check`: service Postgres, `npx playwright install --with-deps chromium`, `npm run test:e2e`. Unggah laporan Playwright sebagai artifact hanya bila gagal.
- [ ] **Step 4: `e2e/README.md`**: tujuan tes ini, cara menjalankan lokal, dan cara menambah skenario dari tugas T1–T8 di halaman Cara mencoba (`rencana-teknis.md` Lampiran D.2 langkah 5) saat fitur-fiturnya sudah dibangun.
- [ ] **Step 5: Jalankan** `npm run check` dan `npm run test:e2e` di root. Keduanya harus PASS.
- [ ] **Step 6: Commit** `test(e2e): add browser smoke tests`

---

### Task 17: Lengkapi fondasi yang biasanya ada di boilerplate

Hasil audit starter setelah Task 13. Setiap poin di bawah dibutuhkan oleh hampir semua fitur, jadi dikerjakan sekali di sini supaya tim tidak membuatnya masing-masing.

**Files (API):**
- Create: `api/src/shared/logger.js`, `api/src/shared/pagination.js`, `api/src/modules/index.js`, `api/migrations/002_kolom_wajib.sql`
- Modify: `api/src/app.js`, `api/src/server.js`, `api/src/shared/errorHandler.js`
- Test: `api/src/shared/logger.test.js`, `api/src/shared/pagination.test.js`, `api/src/app.test.js` (tambah), `api/migrations/skema.test.js` (tambah)

**Files (Web):**
- Create: `web/src/shared/format.js`, `web/src/shared/ui/` → `Card.jsx`, `Drawer.jsx`, `Tabs.jsx`, `DataTable.jsx`, `Callout.jsx`; `web/src/app/NotFoundPage.jsx`, `web/src/app/AppErrorBoundary.jsx`, `web/src/shared/usePageTitle.js`
- Modify: `web/src/app/router.jsx`, `web/src/shared/api/httpClient.js`, `web/src/features/pengaturan/PengaturanPage.jsx` (pakai `Tabs` bersama), komponen yang memformat angka/tanggal sendiri
- Test: `web/src/shared/format.test.js`, `web/src/shared/ui/layout.test.jsx`, `web/src/app/router.test.jsx`

**Interfaces:**
- API:
  - `logInfo(event, fields)`, `logError(event, error, fields)` di `logger.js`: satu baris JSON ke stdout/stderr (`{ waktu, level, event, requestId, ... }`). Tidak pernah mencatat cookie, header `Authorization`, body request, sandi, atau token (K16). Senyap saat `NODE_ENV=test`.
  - `errorHandler` memanggil `logError("request_failed", error, { requestId, method, path })` untuk setiap 500, lengkap dengan stack. Middleware akses mencatat `{ method, path, status, durasiMs, requestId }` per request.
  - `apiModules` di `modules/index.js`: daftar `[{ path: "/pengaturan", createRoutes: pengaturanRoutes }]`. `app.js` memasang route publik (`/health`, `/auth`, `/api/docs`) lebih dulu, lalu `app.use("/api/v1", requireAuth(config))` **sekali**, lalu semua `apiModules`. Modul baru otomatis wajib login.
  - `parsePagination(query) -> { page, limit, offset }` (Joi, `DEFAULT_PAGE_LIMIT = 20`, `MAX_PAGE_LIMIT = 100`, salah format → 400) dan `toPaginationMeta({ page, limit, total }) -> { page, limit, total }` sesuai Lampiran A.0.
  - `server.js`: saat `SIGTERM`/`SIGINT`, berhenti menerima request, tunggu yang berjalan, tutup pool DB, lalu keluar.
- Web:
  - `format.js`, port langsung dari helper mockup (`fmt`, `fmt1`, `rp`, `rpFull`, `tgl`, `tglPanjang`, `tglRel`): `formatAngka(n)`, `formatDesimal(n)`, `formatRupiahRingkas(n)`, `formatRupiah(n)`, `formatTanggal(date)`, `formatTanggalPanjang(date)`, `formatTanggalRelatif(date, hariIni)`. Nilai `null`/`undefined` → `"–"` seperti mockup.
  - `<Card>`, `<Callout tone="info|warning|danger">`, `<Tabs items value onChange>` (tab di laptop, `<select>` di HP, seperti `pagePengaturan()`), `<Drawer open title onClose>` (panel kanan di laptop, panel bawah di HP, seperti `.drawer` mockup, fokus terkunci, tutup dengan Esc), `<DataTable columns rows emptyState>` (tabel di laptop, daftar kartu di HP, seperti `.tbl` mockup).
  - `usePageTitle(judul)` → `document.title = "<judul> · Boja Factory"`. Semua halaman memakainya.
  - `httpClient`: request yang belum selesai setelah `SLOW_SERVER_NOTICE_MS = 4000` memunculkan toast sekali "Menyiapkan server, tunggu sebentar…" (server Render bangun dari tidur, `rencana-teknis.md` §1). Toast hilang saat request selesai.

- [ ] **Step 1: Tulis tes API.**
  - Route yang melempar error → baris log memuat `"level":"error"`, `requestId` yang sama dengan header `X-Request-Id`, dan stack; tidak memuat isi cookie.
  - Modul uji yang didaftarkan lewat `apiModules` tanpa memasang `requireAuth` sendiri → 401 tanpa cookie, 200 dengan cookie.
  - `parsePagination({})` → `{ page: 1, limit: 20, offset: 0 }`; `{ page: "3", limit: "10" }` → offset 20; `limit: "500"` → 400; `page: "0"` → 400.
  - Skema: setelah migrasi 002, `INSERT INTO produk (id) VALUES ('ZZ')` ditolak (`nama` wajib), seed demo tetap termuat utuh.
- [ ] **Step 2: Tulis tes web.**
  - `formatAngka(1500) === "1.500"`, `formatRupiah(2500) === "Rp 2.500"`, `formatRupiahRingkas(1500000) === "Rp 1,5 jt"`, `formatAngka(null) === "–"`, `formatTanggalRelatif` untuk hari ini/besok/kemarin sama dengan `tglRel` mockup.
  - Membuka `/tidak-ada` setelah masuk → halaman 404 dengan tautan ke Beranda.
  - Komponen anak yang melempar error → `AppErrorBoundary` menampilkan pesan dan tombol "Muat ulang", menu tetap tampil.
  - `Drawer` tertutup dengan Esc dan fokus kembali ke tombol pembuka; `Tabs` merender `<select>` pada lebar 375 px; `DataTable` tanpa baris menampilkan `emptyState`.
  - Request MSW yang ditunda 5 detik (timer palsu) memunculkan toast "Menyiapkan server…" sekali.
- [ ] **Step 3: Jalankan** `npm test` di root, harus gagal.
- [ ] **Step 4: Migrasi 002 `kolom_wajib`.** Kolom menjadi `NOT NULL` kecuali yang memang boleh kosong. Patokannya: kolom yang di seed `seed_web` pernah kosong, atau yang di ERD diberi keterangan null (`pesanan.unggahan_id`, `produksi.selesai`, `produksi_baris.jadi`, `hitung_rak_baris.alasan`, `forecast.mae`, `catatan.objek_id`, `ai_riwayat.skor`, dll.). Daftar akhirnya ditulis di pesan commit.
- [ ] **Step 5: Implementasikan** semua di atas. Teks halaman 404 dan error boundary ikut gaya kalimat mockup (pendek, bahasa admin), contoh: "Halaman ini tidak ada." dan "Ada yang tidak beres di halaman ini. Data tidak berubah."
- [ ] **Step 6: Jalankan** `npm run check` di root. Harus PASS.
- [ ] **Step 7: Commit** per bagian: `feat(api): add logging, global auth, pagination, graceful shutdown`, `feat(api): enforce required columns`, `feat(web): add formatters, layout components, 404, and error boundary`.

### Task 18: Generator ala artisan, kit fitur MVP, dan alat bantu tim

Tujuannya: anggota FS **tidak mulai dari file kosong**. Setiap fitur MVP sudah punya kontrak, endpoint stub, halaman kerangka, mock, teks, dan daftar tugas yang bisa dijalankan. Isi logikanya tetap dikerjakan tim.

**Aturan kit:**
- Stub tidak berisi logika bisnis. Endpoint stub mengembalikan `501 { error: { code: "NOT_IMPLEMENTED", message: "Fitur ini belum dibuat." } }` (tambahkan kode ini ke katalog error).
- Daftar tugas ditulis sebagai `it.todo("…")` yang diambil dari `docs/checklist-pengembangan.md`, jadi sisa pekerjaan terlihat di setiap `npm test`.
- Tes yang sudah punya angka harapan (rumus saran dan hitung) ditulis lengkap tetapi dalam `describe.skip("… (hapus .skip saat mulai mengerjakan)")`, supaya CI tetap hijau.
- Hanya fitur MVP. Pesanan, Produksi, dan Catatan (MS1) dibuat dengan generator saat waktunya.

#### Bagian A: generator

**Files:**
- Create: `api/scripts/make/` → `makeModule.js`, `makeMigration.js`, `makeSeeder.js`, `templates/`; `web/scripts/make/` → `makeFeature.js`, `makeComponent.js`, `templates/`
- Modify: `api/package.json`, `web/package.json` (scripts), `api/scripts/seedDemo.js` (opsi `--skenario`)
- Test: `api/scripts/make/make.test.js`, `web/scripts/make/make.test.js`

**Interfaces (perintah):**

| Perintah | Membuat |
|---|---|
| `npm run make:module -w api -- gudang` | `src/modules/gudang/` 6 file sesuai pola `pengaturan`: route stub 501, schema Joi kosong, rules, service, repo, tes berisi satu `it.todo`. Mencetak satu baris yang perlu ditambahkan ke `modules/index.js` |
| `npm run make:migration -w api -- tambah_kolom_kurir` | `migrations/<nomor berikutnya, 3 digit>_tambah_kolom_kurir.sql` dengan bagian `-- Up Migration` dan `-- Down Migration`, mengikuti format `001_skema_awal.sql` |
| `npm run make:seeder -w api -- gudang-belum-dihitung` | `seeds/skenario/gudang-belum-dihitung.js` yang mengekspor `applySkenario(db)`. Dijalankan dengan `npm run seed:demo -w api -- --skenario gudang-belum-dihitung` (seed demo dulu, lalu skenario, dalam satu transaksi) |
| `npm run make:feature -w web -- gudang` | `src/features/gudang/`: `GudangPage.jsx` (`PageHeader` + `usePageTitle`), `gudangApi.js` (hook TanStack Query kosong), `gudang.copy.js`, `gudang.mocks.js` (handler MSW), `GudangPage.test.jsx` (satu `it.todo`). Mencetak baris yang perlu ditambahkan ke `router.jsx`, `navigation.js`, dan daftar mock |
| `npm run make:component -w web -- Drawer` | `src/shared/ui/Drawer.jsx` + tes kosong, memakai token |

Aturan semua generator: nama divalidasi (modul/fitur/seeder `kebab-case` huruf kecil, komponen `PascalCase`, migrasi `snake_case`); file yang sudah ada **tidak pernah ditimpa** (keluar dengan pesan jelas); hanya memakai pustaka bawaan Node (`node:fs`, `node:path`); setiap fungsi generator menerima `targetDir` supaya bisa diuji di folder sementara.

- [ ] **Step 1: Tulis tes generator**: setiap perintah membuat file yang tepat di folder sementara; nama tidak valid (`Gudang Baru`, `../x`) ditolak; menjalankan dua kali menolak menimpa; nomor migrasi berikutnya setelah `001` adalah `002`; **file hasil generator lolos ESLint dan dependency-cruiser** (jalankan ESLint lewat Node API pada folder sementara); `seed:demo --skenario tidak-ada` → keluar dengan pesan "Skenario tidak-ada tidak ditemukan" tanpa mengubah database.
- [ ] **Step 2: Jalankan** tes, harus gagal. **Step 3: Implementasikan.** **Step 4: Jalankan**, harus PASS.
- [ ] **Step 5: Commit** `feat: add make generators for modules, migrations, seeders, features, and components`

#### Bagian B: kit fitur MVP (dibuat memakai generator dari Bagian A)

| Modul API | Endpoint (Lampiran A) | Fitur web | `it.todo` dari checklist |
|---|---|---|---|
| `master` | A.3 | tab Daftar pemesan & produk, Resep racikan | MVP 2 |
| `unggah` | A.4 | tab Unggah data pesanan | MVP 3 |
| `perkiraan` | A.6 | `perkiraan`, tab Kualitas perkiraan | MVP 4 |
| `gudang` | A.5 | `gudang` | MVP 5 |
| `saran` | A.7 | `beranda` | MVP 5 |
| `hitung` | A.8 | `hitung` | MVP 6 |
| `laporan` | A.9 | `laporan` | MVP 7 |
| `ai` | A.10 | `tanya-ai` (panel, dipasang di `AppShell` sebagai tombol yang membuka `Drawer`) | MVP 8 |
| – | – | `cara` (isi statis dari `pageCara()` mockup) | MVP 9 |

- [ ] **Step 1: Kontrak.** Tambahkan semua endpoint di tabel ke `openapi.yaml` dengan contoh request/response dan error **persis** dari Lampiran A. Swagger di `/api/docs` jadi daftar lengkap pekerjaan API.
- [ ] **Step 2: Stub API.** Jalankan `make:module` untuk tiap modul, daftarkan di `modules/index.js`, pasang route sesuai kontrak dengan validasi Joi untuk bentuk request (validasi boleh dibuat sekarang karena bentuknya sudah pasti), lalu balikan 501. Tes: setiap endpoint di kontrak membalas 501 untuk request valid, 400 untuk request salah bentuk, dan 401 tanpa sesi.
- [ ] **Step 3: Tes rumus inti (yang paling berharga).**
  - Salin `../ds/output/sintetis/uji_rumus.json` ke `api/test/fixtures/uji_rumus.json` apa adanya.
  - `saran.rules.js`: deklarasikan `calculateSaran({ perkiraan30, isiGudang, dalamProses, pengaturan }) -> { perHari, target, perlu, status }` yang melempar `NOT_IMPLEMENTED`. `saran.rules.test.js`: `describe.skip` berisi satu tes per kasus fixture (acuan rencana → perlu 1500 status `perlu`; stok kosong → 2500 `segera`; stok berlebih → 0 `lebih`; belum hitung rak → `perlu: null` `belum-hitung`; produksi berjalan → 500 `perlu`; stok cukup → 0 `aman`), plus kasus produk tanpa perkiraan → status `belum`. Rumus acuannya `rencana-teknis.md` §3.1 dan `plan()` di mockup.
  - `hitung.rules.js`: `calculateKebutuhanBahan({ jumlahSachet, porsiGiling, pengaturan }) -> { bubukKg, mentahKg, hariGiling, hariKemas }` melempar `NOT_IMPLEMENTED`. Tes `describe.skip` dari kasus "hitung bahan contoh" (`bubukKg` 7,5; `mentahKg` ≈ 8,3333 dengan toleransi 4 desimal; `hariGiling` 1; `hariKemas` 1), plus satu kasus yang membaca `gilingKgPerHari` dan `susutGiling` dari `pengaturan` yang diubah (bukan konstanta).
- [ ] **Step 4: `it.todo` per modul dan fitur** dari bagian checklist di tabel, satu `it.todo` per butir checklist yang bisa diuji, kata-katanya disalin.
- [ ] **Step 5: Kerangka halaman.** Jalankan `make:feature` untuk tiap fitur. Isi tiap halaman dengan komponen bagian yang namanya dari `rencana-teknis.md` §4.2 (contoh Beranda: `GreetingSummary`, `PlanList`, `WhyPanel`, `UpcomingOrders`). Tiap komponen bagian hanya menampilkan `Card` berjudul dan `EmptyState` "Bagian ini sedang dibangun.", disertai komentar *kenapa* satu baris yang menunjuk fungsi mockup acuannya (contoh: `// Acuan tampilan: pageBeranda() dan todoItem() di mockup/index.html`).
- [ ] **Step 6: Teks.** Isi `<fitur>.copy.js` dengan judul, label tombol, pesan kosong, dan pesan error dari fungsi `page*()` mockup yang bersangkutan. Disalin, tidak ditulis ulang.
- [ ] **Step 7: Mock di browser.** Isi `<fitur>.mocks.js` dengan response contoh Lampiran A. `npm run dev:mock -w web` menyalakan MSW di browser dengan semua handler, dan menampilkan pita kecil "Mode data contoh" supaya tidak tertukar dengan data asli. Mode ini hanya aktif lewat skrip itu, tidak pernah di build produksi (cek di tes: `vite build` tidak memuat `msw`).
- [ ] **Step 8: Seed skenario.** Buat dengan `make:seeder`: `gudang-belum-dihitung` (hapus hitung rak), `riwayat-pendek` (produk dengan riwayat < 2 bulan), `produksi-berjalan`. Tambahkan contoh file unggahan salah di `api/test/fixtures/unggahan/` (kolom Qty hilang, bukan xlsx/csv, baris tanggal rusak) untuk modul `unggah` nanti. Tambahkan ke mock klien ML env `ML_MOCK_SKENARIO=normal|lambat|kuota-habis|mati` (dibaca di `config.js`) supaya keadaan "AI gagal" bisa dicoba tanpa FastAPI.
- [ ] **Step 9: Jalankan** `npm run check` di root. Harus PASS, dengan tes rumus terhitung *skipped* dan sisa pekerjaan terhitung *todo*.
- [ ] **Step 10: Commit** per modul atau per kelompok: `feat(api): scaffold <modul> contract and stub`, `feat(web): scaffold <fitur> page`, `test(api): add formula cases for saran and hitung`.

#### Bagian C: alat bantu tim

**Files:**
- Create: `web/src/dev/KomponenPage.jsx`, `e2e/scripts/captureMockupRefs.js`, `docs/ref/` (hasil), `CONTRIBUTING.md`, `.github/pull_request_template.md`

- [ ] **Step 1: Halaman `/dev/komponen`** (hanya saat `import.meta.env.DEV`): semua komponen `shared/ui` dengan setiap varian dan keadaan (normal, loading, error, kosong), plus tombol tema. Tes: route tidak ada di build produksi.
- [ ] **Step 2: Screenshot acuan mockup.** `npm run ref:screenshots` (Playwright dari workspace `e2e`) membuka `mockup/index.html` dan menyimpan tiap halaman (`#beranda`, `#pesanan`, `#produksi`, `#gudang`, `#pola`, `#perkiraan`, `#hitung`, `#catatan`, `#pengaturan`, `#cara`) di lebar 375 dan 1280, tema terang dan gelap (`data-theme`), ke `docs/ref/<halaman>-<lebar>-<tema>.png`. Bisa dijalankan ulang kapan pun mockup berubah. Commit hasilnya.
- [ ] **Step 3: `CONTRIBUTING.md`** (bahasa Indonesia, pendek): alur kerja berdua (branch `fitur/<nama>`, PR kecil, satu reviewer), cara memulai fitur ("jalankan `make:feature`/`make:module`, hapus `.skip`, ubah `it.todo` jadi tes, isi sampai hijau"), aturan keterbacaan, perintah yang wajib hijau sebelum PR, dan larangan jejak alat bantu AI di commit.
- [ ] **Step 4: Template PR** berisi checklist: tes ditambah, `npm run check` hijau, dicek di lebar 375 px dan mode gelap, dibandingkan dengan `docs/ref/`, teks dari mockup, `openapi.yaml` diperbarui bila endpoint berubah.
- [ ] **Step 5: Commit** `chore: add component gallery, mockup references, and contribution guide`

---

## Peta lanjutan untuk tim FS

Setelah starter selesai (sampai Task 18), setiap modul MVP sudah punya kontrak, stub, halaman kerangka, mock, dan daftar `it.todo`. Cara mulai mengerjakan satu fitur: buka Swagger dan `docs/ref/`, hapus `.skip` di tes rumus bila ada, ubah `it.todo` menjadi tes sungguhan, lalu isi kode sampai hijau. Modul di luar MVP dibuat dengan `make:module` dan `make:feature`. Urutan dan rincian tugas ada di `docs/checklist-pengembangan.md`.

| Urutan | Modul API → halaman web | Checklist | Catatan penting |
|---|---|---|---|
| 1 | `master` (produk, pemesan, bahan, resep) → tab Daftar & Resep | MVP 2 | Pakai `recordCatatan` untuk perubahan |
| 2 | `unggah` → tab Unggah data pesanan | MVP 3 | Batas 5 MB, cek ekstensi dan magic bytes (K15) |
| 3 | `perkiraan` → Perkiraan | MVP 4 | Panggil `mlClient.requestForecast` (Task 14), simpan ke `forecast_run` + `forecast`. Saat FastAPI tidur, tampilkan run terakhir dari DB. Bila `model === "mock"`, halaman menampilkan label "Perkiraan contoh, belum dari model DS" |
| 4 | `gudang` (+ view `v_isi_gudang`) → Isi gudang | MVP 5 | Isi gudang dihitung, tidak disimpan (§2.3) |
| 5 | `saran` → Beranda | MVP 5 | Rumus di `saran.rules.js`, diuji dengan `ds/output/sintetis/uji_rumus.json` dan contoh manual (3.000 / 1.000 → 1.500) |
| 6 | `hitung` → Hitung produksi | MVP 6 | Baca `gilingKgPerHari` dan `susutGiling` dari `pengaturan`, jangan konstanta |
| 7 | `laporan` → Laporan | MVP 7 | |
| 8 | `ai` → panel Tanya AI | MVP 8 | `mlClient.classifyQuestion` lalu `mlClient.askQuestion` (Task 14), simpan `ai_riwayat` termasuk yang gagal. Jawaban `status: "template"` ditampilkan dengan label contoh |
| 9 | `pesanan`, `produksi`, `catatan` → halaman masing-masing | MS1 | Pesanan dicatat di aplikasi sesuai mockup; tanpa DELETE, koreksi/batal dengan alasan |

Modul tidak saling meng-import. Kalau `saran` butuh isi gudang dan perkiraan, `saran.repo.js` membaca tabel/view yang diperlukan langsung dengan SQL-nya sendiri, bukan memanggil service modul lain. Logika yang dipakai lebih dari dua modul baru dipindah ke `shared/`.
