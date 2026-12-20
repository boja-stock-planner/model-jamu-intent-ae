# Rencana membuat Boja Stock Planner

Dokumen ini menjelaskan apa yang ingin kita buat, siapa yang mengerjakannya, dan urutan mengerjakannya. Bacalah dari awal kalau baru bergabung. Saat sudah siap menulis kode, buka [rincian teknis](rencana-teknis.md) untuk melihat rancangan database, alamat API, rumus, dan contoh data yang lebih lengkap.

> Rencana ini disusun dari `mockup/index.html` dan `docs/analisis-ux.md`. Tim terdiri dari 2 orang FS, 2 orang DS, dan 2 orang AE. Waktu pengerjaan sekitar 4 minggu.

## Mulai dari mana?

Gunakan [checklist pengembangan](checklist-pengembangan.md) untuk melihat urutan tugas per tim dan menandai pekerjaan yang sudah selesai. Untuk menyiapkan dataset, gunakan [prompt dataset sintetis](prompt-dataset-sintetis.md); pembuatannya dikerjakan terpisah dari checklist.

**Keputusan data terbaru:** seluruh dataset yang dipakai proyek dibuat sintetis. Tim mempelajari bentuk dan pola data yang tersedia sebagai acuan, lalu membuat data baru. Data asli bukan isi dataset pengembangan atau demo. Bagian teknis lama yang menyebut data asli sebagai hasil siap pakai perlu dibaca dengan keputusan ini.

## 1. Masalah apa yang mau diselesaikan?

Boja Factory membuat dan menjual beberapa racikan. Admin perlu tahu: **racikan apa yang harus dibuat lagi, berapa banyak, dan bahan apa saja yang dibutuhkan?**

Menjawab pertanyaan itu tidak cukup dengan melihat rak. Stok bisa terlihat banyak, tetapi mungkin juga akan cepat habis karena pesanan sedang ramai. Sebaliknya, membuat terlalu banyak bisa menyebabkan produk terlalu lama disimpan.

Aplikasi ini membantu admin melihat riwayat pesanan dan stok, lalu memberi saran. Keputusan akhirnya tetap di tangan admin.

## 2. Bayangkan cara aplikasi dipakai

Misalnya admin ingin mengecek racikan Original.

1. **Masukkan riwayat pesanan.** Admin mengunggah file Excel yang berisi pesanan sebelumnya.
2. **Lihat perkiraan.** Aplikasi menggunakan riwayat itu untuk memperkirakan berapa sachet yang mungkin dipesan dalam 30 hari ke depan. Ini perkiraan, bukan kepastian.
3. **Hitung isi rak.** Admin mengecek barang yang benar-benar ada di gudang, lalu memasukkan jumlahnya.
4. **Lihat saran produksi.** Aplikasi membandingkan perkiraan kebutuhan dengan stok dan aturan produksi. Hasilnya, misalnya: “Original perlu dibuat 1.500 sachet.”
5. **Hitung bahan dan jadwal.** Admin dapat menggunakan saran tadi atau mengganti jumlahnya. Aplikasi lalu menunjukkan kebutuhan bahan dan perkiraan waktu pengerjaan.
6. **Tanyakan alasannya.** Admin bisa bertanya melalui Tanya AI, misalnya “Kenapa Original perlu dibuat?” AI menjelaskan berdasarkan angka yang sudah dihitung aplikasi.

**Yang perlu diingat:** aplikasi atau model menghitung angkanya; AI membantu menjelaskan. AI tidak boleh mengarang angka. Kalau datanya kurang atau ada layanan yang gagal, aplikasi harus menjelaskannya kepada admin.

## 3. Siapa mengerjakan apa?

| Tim | Tugas dengan bahasa sederhana | Hasil yang diberikan ke tim lain |
|---|---|---|
| **FS** — full-stack | Membuat halaman yang dilihat admin, bagian belakang aplikasi, dan tempat menyimpan data. | Aplikasi yang bisa dipakai di komputer dan HP. |
| **DS** — data science | Membersihkan riwayat pesanan, mencari pola, dan membuat perkiraan permintaan. | Data yang sudah rapi, penjelasan kolom, dan hasil perkiraan. |
| **AE** — tim AI | Membuat layanan yang memahami jenis pertanyaan dan menyusun jawaban berdasarkan data aplikasi. | Layanan perkiraan dan Tanya AI yang bisa dihubungkan oleh FS. |

Ketiga tim perlu menyepakati bentuk data sejak awal. Contohnya: kode produk ditulis `produk_id` atau `produkId`? Jumlah sachet memakai satuan apa? Kesepakatan ini membantu mencegah satu bagian mengirim data yang tidak dimengerti bagian lain.

## 4. Apa saja yang perlu dibuat?

### Beranda: jawab “apa yang perlu dibuat?”

Tampilkan daftar racikan beserta saran jumlah produksinya. Admin bisa melihat alasan di balik saran dan menuju halaman Hitung produksi. Tampilkan juga perkiraan pemesan yang mungkin memesan lagi dalam 14 hari.

Jika stok belum pernah dihitung atau data belum cukup, katakan dengan jelas. Jangan tampilkan angka seolah-olah sudah pasti.

### Perkiraan: lihat kemungkinan permintaan

Tampilkan perkiraan pesanan 30 hari ke depan untuk setiap racikan, beserta kisaran dan penjelasan seberapa jauh hasil model sebelumnya meleset. Jika riwayat suatu racikan kurang dari dua bulan, tampilkan bahwa datanya belum cukup.

### Hitung produksi: jawab “butuh bahan apa dan selesai kapan?”

Admin memilih racikan dan jumlah yang ingin dibuat. Aplikasi menghitung kebutuhan bahan, kemasan, dan perkiraan waktu produksi berdasarkan resep serta pengaturan. Admin boleh memakai jumlah dari saran atau mengisinya sendiri.

### Isi gudang: catat hasil hitung rak

Admin menghitung barang secara langsung dan memasukkan jumlahnya. Tampilkan kapan rak terakhir dihitung. Jika hasil hitung berbeda dari catatan sistem, admin perlu mengisi alasan agar perubahan bisa ditelusuri.

### Laporan: pahami riwayat usaha

Tampilkan ringkasan seperti jumlah pesanan per bulan, omzet, tagihan yang belum lunas, dan kebiasaan waktu pemesan memesan kembali. Admin bisa memilih rentang tanggal dan jenis produk. Grafik tambahan menyusul pada tahap berikutnya.

### Pengaturan dan unggah: siapkan bahan perhitungan

Di sini admin mengatur angka dasar, hari kerja, hari libur, dan resep; serta mengunggah riwayat pesanan. Jika file atau beberapa barisnya bermasalah, jelaskan bagian mana yang perlu diperbaiki. Angka awal yang masih berupa asumsi harus ditandai agar bisa dikonfirmasi ke Boja.

### Tanya AI: bantu admin memahami data

Admin bisa bertanya dengan bahasa sehari-hari. Contohnya, “Stok apa yang perlu dibuat?” atau “Kapan Jambi biasanya pesan lagi?” Jawaban harus memakai data yang tersedia dan menyebutkan sumbernya. Untuk pertanyaan di luar urusan aplikasi, AI menolak dengan sopan dan memberi contoh pertanyaan yang bisa dijawab.

### Masuk dan Cara mencoba

Sediakan satu akun admin agar data tidak terbuka untuk semua orang. Sediakan juga halaman panduan yang menjelaskan arti warna, cara memakai aplikasi, dan langkah untuk mencoba fitur utamanya.

### Fitur setelah versi awal

Pada tahap berikutnya, admin dapat mencatat dan mengoreksi pesanan, menandai pengiriman dan pembayaran, menyimpan rencana produksi, serta melihat catatan perubahan. Fitur ongkir, pelacakan resi, dan bot Telegram dikerjakan jika waktu tersedia. Urutannya ada di bagian 8.

## 5. Data yang dibutuhkan

Aplikasi tidak bisa memberi saran kalau tidak ada data untuk dihitung. Kita membutuhkan:

| Data | Contoh isi | Dipakai untuk |
|---|---|---|
| Daftar produk | Kode, nama, jenis, dan harga racikan | Mengetahui produk apa saja yang tersedia. |
| Daftar pemesan | Kode dan nama tampilan yang sudah dianonimkan | Menghubungkan pesanan dengan pemesan tanpa menampilkan identitas asli. |
| Riwayat pesanan | Tanggal, pemesan, produk, jumlah, dan harga pada nota | Melihat pola dan membuat perkiraan. |
| Isi gudang | Hasil hitung rak dan waktunya | Mengetahui stok yang tersedia. |
| Resep dan pengaturan | Bahan per produk, kapasitas kerja, hari kerja, dan masa simpan | Menghitung kebutuhan bahan dan jadwal. |
| Hasil perkiraan | Jumlah perkiraan dan kisarannya untuk tiap produk | Menjadi salah satu dasar saran produksi. |
| Kalender kejadian | Ramadan, Lebaran, libur nasional, libur sekolah, akhir tahun | Perkiraan ikut memperhitungkan musim ramai/sepi; hari libur ikut menggeser jadwal produksi. |
| Cuaca | Hujan dan suhu mingguan per area (Open-Meteo, gratis) | Faktor tambahan perkiraan; dicoba, dipakai hanya kalau terbukti membantu. |

Acuan untuk memahami bentuk dan pola pesanan adalah sheet `Dtl_Pesanan` pada file Excel yang disebut di [rincian teknis bagian 2](rencana-teknis.md#21-sumber-data). Dataset yang dipakai proyek dibuat sintetis berdasarkan pemahaman tersebut, dengan penjelasan setiap kolom dan keterbatasannya.

**Jaga data:** jangan masukkan file Excel asli, nomor telepon, nama asli pemesan, atau resep asli ke repo. Sheet gaji, kas, utang, dan konsinyasi tidak digunakan untuk proyek ini. Resep asli juga tidak dimasukkan ke dokumen yang dibaca AI.

## 6. Acuan membuat data sintetis

**Data sintetis atau data dummy** adalah data buatan untuk mencoba aplikasi. Data ini membantu FS membangun halaman dan perhitungan tanpa harus menunggu semua data asli atau model selesai. Tandai dengan jelas sebagai data buatan dan simpan terpisah dari data asli.

### Contoh satu cerita yang utuh

Bayangkan ada produk dan pemesan berikut. Semua nama, angka, dan resep dalam contoh ini hanya untuk latihan.

| Yang dicatat | Contoh dummy |
|---|---|
| Produk | Kode `AL`, nama `Original`, jenis sachet |
| Pemesan | Kode `D001`, nama tampilan `Batam Dummy` |
| Pesanan | Nota `D-001`, tanggal 26 November 2026, pemesan `D001` |
| Isi nota | Produk `AL`, sebanyak 1.000 sachet |
| Hasil hitung rak | Produk `AL`, tersedia 1.000 sachet |
| Perkiraan 30 hari | Produk `AL`, sekitar 3.000 sachet; kisaran 2.400–3.600 |
| Resep contoh | Setiap sachet `AL` memakai 5 gram `Jahe Dummy` |

Kode `AL` yang muncul di nota, stok, perkiraan, dan resep menunjuk ke produk yang sama. Ini penting: kalau kode berbeda atau produknya tidak ada di daftar, aplikasi tidak tahu data mana yang harus dihubungkan.

### Contoh menghitung saran

Gunakan perkiraan dan stok di atas. Anggap belum ada produksi yang sedang berjalan dan belum ada transaksi setelah rak dihitung. Contoh ini memakai angka pengaturan awal dalam rencana teknis.

1. Perkiraan 3.000 sachet untuk 30 hari berarti rata-rata **100 sachet per hari**.
2. Dengan jarak produksi 15 hari, waktu membuat 4 hari, dan cadangan 10%, targetnya **2.090 sachet**. Angka ini masih di bawah batas berdasarkan masa simpan.
3. Stok yang tersedia 1.000 sachet, jadi kekurangannya **1.090 sachet**.
4. Saran dibulatkan ke atas ke kelipatan 500, sehingga muncul **1.500 sachet**.
5. Jika resep contoh membutuhkan 5 gram per sachet, 1.500 sachet membutuhkan **7,5 kg bahan bubuk**, sebelum memperhitungkan susut saat penggilingan.

Contoh ini bukan rekomendasi untuk Boja dan bukan resep sebenarnya. Rumus lengkap dan angka pengaturan ada di [rincian teknis bagian 3.1](rencana-teknis.md#31-cara-menghitung-saran-dan-kebutuhan-produksi).

### Saat menyiapkan kumpulan dummy

- Buat beberapa produk, pemesan, dan pesanan pada tanggal yang berbeda. Pastikan kode yang dipakai saling cocok.
- Siapkan contoh stok kosong, stok cukup, rak yang belum dihitung, dan produk dengan riwayat kurang dari dua bulan.
- Sertakan nota dengan lebih dari satu produk. Bedakan jumlah sachet (`pcs`) dan berat kiloan (`kg`); jangan langsung menjumlahkan keduanya.
- Siapkan resep, pengaturan, stok, dan hasil perkiraan contoh yang sesuai dengan daftar produk. Catat satuan dan hasil hitung yang diharapkan supaya mudah diperiksa.
- Jika mencoba model perkiraan, buat riwayat contoh yang cukup dan jelaskan bahwa hasilnya berasal dari data buatan, bukan ukuran ketepatan pada data asli.

Daftar file dan kolom yang perlu diserahkan tim DS ada di [lampiran data](rencana-teknis.md#lampiran-c-spesifikasi-data-yang-disiapkan-ds). Bagian ini menjadi acuan saat dataset dummy benar-benar dibuat; dokumen ini belum membuat file dataset-nya.

## 7. Bagaimana bagian aplikasi saling terhubung?

Bayangkan aplikasi seperti sebuah toko:

- **Halaman aplikasi** adalah meja tempat admin melihat informasi dan mengisi formulir. Tim FS membuatnya dengan React.
- **Backend Express** adalah petugas di belakang meja: menerima permintaan, memeriksa isian, menghitung aturan aplikasi, dan meminta data yang diperlukan.
- **Database Postgres** adalah lemari penyimpanan: menyimpan pesanan, stok hasil hitung, pengaturan, dan hasil perkiraan.
- **Layanan FastAPI** mengurus model perkiraan dan Tanya AI. Express menghubunginya saat diperlukan.

Alurnya: **halaman → Express → database atau FastAPI → Express → halaman**. Halaman tidak langsung memanggil FastAPI atau Gemini; kunci layanan disimpan di server.

Saat layanan perkiraan sedang lambat atau gagal, halaman tetap bisa menampilkan hasil perkiraan terakhir yang tersimpan beserta tanggalnya. Jika AI gagal, tampilkan pesan yang jelas; angka dari aplikasi tetap harus bisa dilihat. Rancangan layanan, keamanan, dan contoh komunikasi ada di [rincian teknis](rencana-teknis.md).

## 8. Urutan pengerjaan

Kita punya waktu sekitar empat minggu. Jangan menunggu semua fitur selesai untuk mencoba aplikasi: bangun alur kecil, sambungkan, lalu uji bersama.

### Minggu 1–2: versi awal yang bisa dicoba (MVP)

**Target:** admin bisa mengunggah riwayat, melihat perkiraan, memasukkan isi rak, mendapat saran, menghitung bahan dan jadwal, serta bertanya ke AI melalui HP atau komputer.

- **Semua tim:** sepakati bentuk data dan cara aplikasi saling meminta data sejak hari pertama.
- **DS:** pahami dataset sintetis dan keterbatasannya, cari pola pemesan, dan buat perkiraan awal beserta kisarannya.
- **AE:** siapkan contoh pertanyaan, latih dan bandingkan model pengenal maksud pertanyaan, lalu buat layanan perkiraan dan Tanya AI.
- **FS:** siapkan penyimpanan dan aplikasi, buat halaman utama serta bagian belakangnya, lalu hubungkan hasil DS dan AE. Sediakan pesan saat proses berjalan, berhasil, atau gagal.

Versi awal dianggap siap dicoba jika alur di atas berjalan online dan data tersimpan. Coba juga mengunggah file yang salah dan membuat layanan AI gagal: admin harus mendapat pesan yang jelas, dan angka yang tersedia tetap bisa dilihat.

### Minggu 3: pencatatan operasional dan perbaikan model (MS1)

- **FS:** buat pencatatan, koreksi, pembatalan, pengiriman, dan pembayaran pesanan; simpan rencana produksi dan catatan perubahan.
- **DS:** lanjutkan perbandingan model perkiraan, periksa hasilnya pada data yang tidak dipakai saat pelatihan, dan lengkapi laporan.
- **DS + FS:** tambahkan **kalender kejadian** (Ramadan, Lebaran, libur) lalu **cuaca** sebagai faktor perkiraan. Bandingkan model tanpa faktor, dengan kejadian, dan dengan kejadian + cuaca. Faktor yang tidak membantu tidak dipakai, tetapi tetap dilaporkan. Karena datanya sintetis, hasil ini membuktikan sistemnya berjalan, bukan membuktikan cuaca berpengaruh pada pesanan Boja. Rincian di [rencana teknis 5.5](rencana-teknis.md#55-kalender-kejadian--cuaca-faktor-luar).
- **AE:** perbaiki serta uji model pertanyaan, periksa angka dalam jawaban AI, dan siapkan jawaban cadangan berbasis template.

### Awal minggu 4: jawaban berdasarkan panduan (MS2)

AI diarahkan ke jalur yang sesuai dengan jenis pertanyaan. Untuk pertanyaan tentang panduan atau SOP, AI mencari bagian dokumen yang relevan sebelum menjawab. FS menampilkan sumber dan riwayat percakapan.

### Akhir minggu 4: jika waktu cukup (MS3)

Coba bot Telegram, ongkir dan pelacakan resi, serta deteksi pesanan yang tidak biasa. Rapikan tampilan HP dan aksesibilitas, lalu lakukan sesi uji bersama pengguna. Jangan mengorbankan alur utama demi fitur tambahan.

Ide seperti membuat draf pesanan dari chat WhatsApp, sinkronisasi kalender, dan banyak akun pengguna masuk daftar nanti. Rincian pembagian tugas dan checklist ada di [rencana teknis bagian 8–9](rencana-teknis.md#8-urutan-pengerjaan-dan-prioritas).

## 9. Hal yang harus dijaga saat membangun

1. **Perkiraan bukan kepastian.** Riwayat yang tersedia pendek, jadi tampilkan kisaran dan keterbatasannya. Produk dengan data kurang tidak dipaksa punya perkiraan.
2. **Jangan hapus jejak kesalahan.** Pesanan dan produksi yang salah dikoreksi atau dibatalkan dengan alasan. Simpan perubahan agar bisa ditelusuri.
3. **Hitung stok dengan aturan yang sama.** Mulai dari hitung rak terakhir, tambah produksi yang selesai setelahnya, lalu kurangi pesanan yang dikirim setelahnya.
4. **Simpan harga saat pesanan dicatat.** Perubahan harga produk di kemudian hari tidak boleh mengubah harga pada nota lama.
5. **Jangan mengarang angka untuk AI.** Jawaban harus berdasarkan data aplikasi; siapkan penanganan jika layanan AI gagal.
6. **Uji perhitungan produksi.** Bandingkan hasil aplikasi dengan contoh yang dihitung manual, termasuk data kosong dan stok yang berlebih.
7. **Lindungi data pribadi dan resep.** Gunakan data anonim dan resep dummy untuk pengembangan serta demo.

## 10. Keputusan yang masih perlu dibahas tim

- Setelah versi awal, apakah admin benar-benar perlu mencatat pesanan di aplikasi, atau unggah Excel mingguan sudah cukup?
- Apakah jenis pertanyaan AI dibagi menjadi empat atau lima kelompok?
- Apakah layanan perkiraan dan AI dijalankan dalam satu layanan FastAPI? Usulan awal: satu layanan dengan bagian yang terpisah.
- Berapa kapasitas giling dan susut yang sebenarnya? Angka awal masih asumsi dan perlu dikonfirmasi kepada Boja.

Untuk contoh permintaan API, rancangan tabel, penjelasan model, pembagian tugas lebih rinci, dan acuan dari mockup, lanjutkan ke [rencana-teknis.md](rencana-teknis.md).
