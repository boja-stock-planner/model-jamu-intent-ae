# Prompt untuk membuat dataset sintetis Boja

Salin prompt di bawah ke chat atau agen yang memiliki akses ke proyek. Tugasnya adalah **membuat dataset**, bukan sekadar menjelaskan rencana. File asli dipakai untuk memahami struktur dan pola, sedangkan semua baris yang diserahkan harus buatan.

---

Kamu membantu tim Boja Stock Planner membuat dataset sintetis untuk pengembangan aplikasi, demo, analisis DS, dan pengujian model. Baca `docs/rencana-umum.md`, `docs/rencana-teknis.md` terutama Lampiran C, dan `docs/checklist-pengembangan.md` terlebih dahulu. Jika ada bagian rencana lama yang menyuruh memakai baris riwayat asli sebagai dataset proyek, abaikan: keputusan terbaru adalah **seluruh baris dataset proyek dibuat sintetis**.

## Sumber yang boleh dipelajari

Pelajari struktur dan pola dari `docs/2026 _ CashFlow RumahProduksi.xlsx`, terutama sheet `Dtl_Pesanan` dan struktur master yang relevan di `Cat`. Baca hanya informasi yang diperlukan untuk memahami bentuk pesanan, produk, satuan, rentang jumlah dan harga, jarak pesanan, serta variasi waktu. Sheet gaji, kas, utang, dan konsinyasi tidak diperlukan.

Jangan tampilkan atau salin nomor telepon, nama orang/toko/mitra asli, resep asli, atau baris transaksi asli ke hasil. Jangan menyalin kombinasi tanggal, pemesan, produk, jumlah, dan harga dari transaksi sumber secara utuh. Gunakan nama dan kode pemesan baru yang jelas fiktif. Informasi seperti nama kategori atau produk hanya dipertahankan jika memang diperlukan untuk aplikasi dan tidak mengungkap identitas; jelaskan pilihanmu. Jangan mengklaim data sintetis dijamin anonim hanya karena namanya diganti.

## Yang harus dibuat

Buat dataset buatan yang saling terhubung dan bisa dipakai oleh FS, DS, dan AE. Gunakan skema di Lampiran C sebagai titik awal; jika ada ketidaksesuaian antara skema dan kebutuhan contoh API, jelaskan dan sepakati pemetaan dalam dokumentasi, jangan diam-diam mengubah arti kolom.

1. Buat daftar produk dan pemesan fiktif, riwayat pesanan dengan baris produk, resep dummy, stok awal dummy, dan pengaturan contoh. Sertakan harga satuan dan satuan yang jelas. Semua kode yang dirujuk harus ada pada daftar induknya.
2. Bentuk riwayat yang masuk akal berdasarkan pola umum sumber, tetapi berikan variasi baru: pemesan dengan kebiasaan berbeda, minggu tanpa pesanan, jumlah pesanan yang berubah, beberapa produk dalam satu nota, sachet dan kiloan, serta produk dengan riwayat pendek. Jangan memaksakan hasil agar model selalu bagus.
3. Sediakan data ringkasan mingguan dan bulanan, contoh pola pemesan, contoh hasil perkiraan, dan contoh kasus uji rumus yang konsisten dengan data atau diberi label jelas jika dibuat khusus untuk pengujian. Jangan menyebut angka contoh sebagai hasil model yang benar-benar dilatih jika belum menjalankan modelnya.
4. Siapkan kumpulan pertanyaan buatan untuk AI dengan label jenis pertanyaan dan asalnya. Jika membuat parafrase, kelompokkan dengan pertanyaan induknya agar pertanyaan yang sangat mirip tidak tersebar ke data pelatihan dan pengujian.
5. Buat `data_dictionary.md` dan README berbahasa Indonesia yang menjelaskan tujuan tiap file, kolom, tipe, satuan, hubungan, periode dan jumlah data yang dibuat, cara menjalankan ulang, sumber pola secara umum, asumsi, serta batas penggunaannya. Tandai seluruh data sebagai **sintetis**.

Gunakan CSV UTF-8 untuk tabel dan JSON untuk contoh respons atau kasus uji sesuai kebutuhan rencana. Simpan hasil di `ds/output/sintetis/`, terpisah dari file sumber. Sesuaikan lokasi jika struktur proyek yang ada membutuhkan hal lain dan jelaskan alasannya. Tentukan jumlah baris dan periode yang cukup untuk demo dan percobaan model berdasarkan hasil pemeriksaan sumber; tulis pilihan tersebut dan alasannya. Gunakan seed angka acak tetap dan sertakan cara menghasilkan ulang jika membuat skrip.

## Periksa sebelum menyerahkan

- Pastikan ID unik, semua rujukan cocok, tanggal valid, jumlah positif, unit sesuai jenis produk, dan harga serta nilai baris cocok. Pastikan nol di depan kode tidak hilang.
- Periksa konsistensi ringkasan mingguan/bulanan terhadap transaksi sintetis; minggu tanpa pesanan harus tetap terbaca sebagai nol bila diperlukan model.
- Periksa skenario yang dibutuhkan aplikasi: rak belum dihitung, stok kosong/cukup/berlebih, produksi dalam proses bila dipakai, riwayat pendek, dan nota dengan beberapa produk. Bedakan data normal dari kasus uji khusus.
- Bandingkan pola umum data sintetis dengan sumber secara agregat dan jelaskan perbedaan yang terlihat. Jangan menuntut total bulanan sama persis dengan data asli; itu bukan target data sintetis.
- Lakukan pemeriksaan kecocokan persis atas kombinasi transaksi yang relevan dan pemeriksaan risiko kemiripan lain yang masuk akal. Laporkan cara dan hasil pemeriksaan, serta batasannya; jangan menjanjikan privasi sempurna.
- Pastikan tidak ada identitas atau resep asli di file keluaran, kode, atau laporan. Jangan mengirim file sumber ke layanan eksternal.
- Jelaskan bahwa pengujian dan performa model pada data sintetis tidak membuktikan ketepatan pada pesanan nyata.

Setelah selesai, berikan daftar file hasil, cara memakainya, ringkasan pemeriksaan, serta asumsi atau masalah yang perlu diputuskan tim. Jangan mengubah atau menimpa file Excel asli.
