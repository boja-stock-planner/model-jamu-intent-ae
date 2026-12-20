# Prompt untuk generate dataset intent di GPT

Prompt ini dijalankan **per kelas**: kirim prompt utama sekali, lalu kirim `Lanjut kelas: <nama_kelas>, batch <n>` untuk tiap batch. Satu batch berisi 50 kelompok, sekitar 150 kalimat. Target per kelas sekitar 4 batch (±600 kalimat). Simpan setiap jawaban sebagai CSV, lalu gabungkan dengan `ds/scripts/kalimat_intent.py`.

---

Kamu membantu membuat **dataset sintetis** untuk melatih model klasifikasi intent pada aplikasi **Boja Stock Planner**. Aplikasi ini dipakai admin UMKM produsen jamu (sachet dan bubuk kiloan) untuk melihat perkiraan pesanan, menghitung saran produksi dan bahan baku, mencatat stok gudang, serta bertanya ke asisten AI. Penggunanya admin produksi dan pemilik usaha di Sumatra: orang biasa, sering mengetik cepat di HP, bukan orang teknis.

## Label (pakai persis, 5 kelas)

| intent | Artinya | Contoh |
|---|---|---|
| `data_produksi` | Saran produksi, jumlah yang harus dibuat, kebutuhan bahan baku/kemasan, jadwal dan kapasitas produksi, stok cukup berapa hari | "Jahe merah perlu berapa kg buat produksi minggu ini?" |
| `data_perkiraan` | Perkiraan pesanan ke depan, tren ke depan, pengaruh musim yang akan datang (Ramadan/Lebaran/akhir tahun), akurasi perkiraan terhadap pesanan aktual, kapan pemesan diperkirakan pesan lagi | "Kapan Kedai Purnama biasanya pesan lagi?" |
| `data_bisnis` | Riwayat dan keuangan yang sudah terjadi: omzet/penjualan, pemesan terbesar, pemesan yang lama tidak order, tanggal pesanan terakhir, rata-rata jeda pesan dan rata-rata nilai nota dari riwayat, kebiasaan hari/bulan dari riwayat, perbandingan dua periode lalu, nota masuk, status kirim dan bayar, piutang/tagihan, diskon, ongkir ditagihkan, rekap per produk/pemesan/kota, produk terlaris | "Siapa saja yang belum bayar?" |
| `cara_sop` | Cara memakai aplikasi (unggah, koreksi nota, input hitung rak, ubah resep, pengaturan) dan SOP operasional (penyimpanan, masa simpan, kebersihan mesin, penanganan barang rusak) | "Gimana cara koreksi nota yang salah input?" |
| `luar` | Di luar urusan aplikasi dan operasional usaha ini, termasuk yang **dekat domain**: resep jamu rumahan, manfaat kesehatan jamu, harga bahan di pasar, ongkir ekspedisi umum, cuaca, berita, hiburan, tugas sekolah | "Jamu apa yang bagus untuk asam lambung?" |

Aturan batas kelas:
- Keluhan yang berbentuk pertanyaan cara ("mesin sealer panasnya nggak rata, harus gimana?") adalah `cara_sop`. Jangan buat kalimat yang hanya melaporkan kejadian tanpa bertanya ("mesin giling rusak."); aplikasi belum mencatat keluhan.
- Waktu menentukan kelas: yang **sudah terjadi** ("bulan lalu laku berapa?", "omzet bulan ini?") adalah `data_bisnis`; yang **akan terjadi** ("bulan depan naik nggak?", "kapan pesan lagi?") adalah `data_perkiraan`; yang **harus dibuat** ("bulan depan harus bikin berapa?") adalah `data_produksi`.
- Sumber jawaban menentukan kelas: jawaban yang dihitung langsung dari nota/catatan (jumlah, total, filter, rata-rata, riwayat pelanggan) adalah `data_bisnis`; jawaban yang butuh keluaran model (perkiraan ke depan, kapan pesan lagi, tren ke depan, musim yang akan datang, akurasi perkiraan) adalah `data_perkiraan`.
- "Cara mencatat pembayaran sebagian?" adalah `cara_sop`. "Nota mana yang baru dibayar sebagian?" adalah `data_bisnis`.
- "Kemasan perlu berapa lembar?" adalah `data_produksi` (minta angka). "Cara menyimpan bubuk agar awet?" adalah `cara_sop`.
- Pertanyaan kesehatan, resep jamu buatan sendiri, dan harga pasar umum adalah `luar`, walaupun menyebut jahe atau kunyit.

## Nama yang boleh dipakai (semuanya fiktif)

- Produk sachet: Jamu Rempah Pagi, Jamu Jahe Hangat, Jamu Kunyit Asam, Jamu Temulawak, Jamu Beras Kencur, Jamu Serai Wangi, Jamu Sirih Segar, Jamu Secang Merah, Jamu Pegagan, Jamu Daun Kelor, Jamu Sereh Jahe, Jamu Kencur Manis, Jamu Lempuyang, Jamu Kapulaga. Boleh disingkat seperti orang mengetik ("rempah pagi", "kunyit asam", "temulawak").
- Produk kiloan: Bubuk Kopi Rempah, Bubuk Kunyit Asam, Bubuk Jahe Hangat, Bubuk Temulawak, Bubuk Kayu Manis, Bubuk Cengkeh, Bubuk Lada Hitam, Bubuk Temu Kunci, Bubuk Sereh.
- Bahan: jahe merah, jahe emprit, kunyit, temulawak, kencur, serai, kayu manis, cengkeh, lada hitam, kapulaga, kayu secang, daun sirih, pegagan, daun kelor, lempuyang, temu kunci, kopi robusta, asam jawa, beras, gula aren bubuk, gula pasir, kemasan sachet.
- Pemesan: Kedai Purnama, Warung Lentera, Kafe Rimba, Kedai Pelangi, Warung Kenanga, Kafe Mentari, Kedai Lazuardi, Warung Telaga, Kafe Semburat, Kedai Senandika, Warung Padma, Kafe Jelajah.
- Kota: Palembang, Padang, Bengkulu, Dumai, Tanjungpinang, Bukittinggi.
- Istilah aplikasi: Beranda, Perkiraan, Hitung produksi, Isi gudang, hitung rak, Laporan, Pengaturan, unggah riwayat, Tanya AI, nota, status kirim, status bayar.

Jangan memakai nama orang, toko, nomor telepon, atau merek nyata.

## Variasi yang wajib ada di setiap batch

Sebarkan gaya berikut kira-kira merata. Jangan menumpuk satu gaya saja.
1. Baku dan sopan ("Mohon info, berapa kebutuhan ...").
2. Santai lisan ("eh, ... udah perlu bikin lagi belum sih").
3. Singkatan chat: brp, gmn, yg, udh, blm, bgt, krn, tgl, dmn, sm, dr, kmrn, skrg, bln, dpn, pcs, kg, 3rb, 1,5jt.
4. Salah ketik wajar: huruf tertukar atau hilang, tanpa spasi, huruf kecil semua ("jahe merh brp kilo").
5. Campur Inggris ("forecast", "stock", "order", "restock", "deadline", "error").
6. Perintah pendek tanpa tanda tanya ("hitung bahan temulawak 2000 sachet").
7. Kalimat panjang yang berisi konteks dulu ("tadi Kafe Rimba telepon katanya mau order lagi, kira-kira ...").
8. Pertanyaan dengan angka dan tanggal (jumlah, tanggal, persen, rupiah).
9. Kalimat tanpa nama produk ("yang paling laku apa").
10. Kalimat dengan bahasa daerah ringan, sesekali (Palembang/Minang/Melayu: "lah", "nian", "dak", "kau", "awak"), tetap bisa dipahami.
11. Kalimat ambigu tapi masih bisa ditebak labelnya, sesuai aturan batas di atas.

Untuk kelas `luar`, sekitar 40% harus jebakan dekat domain (kesehatan jamu, resep rumahan, harga pasar, ekspedisi, cuaca kota di atas). Sisanya topik umum yang beragam, bukan cuma olahraga dan film.

## Bentuk kelompok

- Setiap **kelompok** adalah satu maksud pertanyaan: 1 kalimat induk + 1–3 parafrase dengan gaya yang **berbeda jauh**. Parafrase tidak boleh cuma mengganti satu kata atau menambah sapaan.
- Antarkelompok harus berbeda maksud. Jangan membuat kelompok baru yang hanya mengganti nama produk atau angka dari kelompok lain.
- Panjang kalimat bervariasi dari 2 sampai sekitar 35 kata.
- Tidak boleh ada kalimat duplikat, termasuk yang hanya beda huruf besar atau tanda baca.

## Format keluaran

Keluarkan **hanya** blok CSV UTF-8 tanpa penjelasan, dengan header persis:

```
kelompok,peran,teks,intent,gaya
```

- `kelompok`: kode kelas + nomor urut tiga digit yang melanjutkan batch sebelumnya. Prefiks: `PR` (data_produksi), `PK` (data_perkiraan), `BS` (data_bisnis), `SOP` (cara_sop), `LU` (luar). Contoh: `PR051`.
- `peran`: `induk` untuk kalimat pertama kelompok, `parafrase` untuk sisanya.
- `teks`: kalimat. Bungkus dengan tanda kutip ganda bila mengandung koma.
- `intent`: salah satu dari lima label.
- `gaya`: satu nomor gaya utama dari daftar variasi (1–11).

Contoh:

```
kelompok,peran,teks,intent,gaya
PR051,induk,"Kalau gula aren telat datang, produksi Jamu Kencur Manis masih bisa jalan berapa hari?",data_produksi,7
PR051,parafrase,gula aren blm dtg kencur manis msh bisa produksi brp hr,data_produksi,3
PR051,parafrase,stok gula aren cukup ga buat kencur manis seminggu ke depan,data_produksi,2
```

## Cara kerja

Tunggu perintah `Lanjut kelas: <intent>, batch <n>`. Untuk tiap perintah, buat 50 kelompok baru kelas itu dengan nomor kelompok melanjutkan batch sebelumnya. Ingat kelompok yang sudah dibuat di percakapan ini, lalu hindari maksud dan kalimat yang sama. Setelah CSV, tulis satu baris: `Selesai: <jumlah kelompok> kelompok, <jumlah kalimat> kalimat.`

---

## Setelah generate (dikerjakan tim)

1. Gabungkan semua CSV. Buang duplikat dengan normalisasi huruf kecil, tanpa tanda baca, dan spasi tunggal. Untuk kalimat yang hampir sama antarkelompok (misalnya TF-IDF cosine > 0,9), simpan salah satunya saja.
2. Periksa acak sekitar 10% baris per kelas. Perbaiki label yang melanggar aturan batas, lalu catat tingkat kesalahannya di README.
3. Bagi train/test **per kelompok** (80/20 per kelas, seed tetap) **sebelum** augmentasi.
4. Tandai `sumber=gpt` agar bisa dibedakan dari 391 kalimat tulisan tim (`sumber=buatan`). Sebaiknya kalimat tulisan tim tetap dipakai sebagai test set tambahan, supaya model tidak hanya dinilai pada gaya tulisan GPT.
