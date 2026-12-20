---
judul: Cara mencoba aplikasi Boja Stock Planner
jenis: cara_mencoba
---

Draf AE berdasarkan alur di Project Plan. Nama menu mengikuti aplikasi yang sedang berjalan dan bisa sedikit berbeda. Semua data yang tampil adalah data contoh berlabel DUMMY.

## Lima tugas untuk dicoba

1. **Impor riwayat pesanan.** Buka halaman impor, pilih berkas CSV (maksimal 5 MB), lalu lihat pratinjau. Baris yang bermasalah ditandai dengan nomor baris dan cara memperbaikinya. Data baru baru disimpan setelah kamu menyetujui pratinjau. Kalau impor gagal, data lama tidak berubah.
2. **Catat pesanan baru.** Isi formulir pesanan secara manual, atau tempel pesan WhatsApp lalu biarkan AI membacanya. Hasil bacaan AI harus kamu periksa dan setujui sebelum disimpan. Pesan yang masih ambigu ditandai supaya kamu memilih sendiri produk yang dimaksud.
3. **Kirim pesanan.** Saat pesanan dikirim, stok dikurangi dari batch yang paling lama diproduksi lebih dulu (FIFO). Pengiriman yang melebihi stok ditolak dengan pesan yang jelas.
4. **Catat hasil produksi.** Masukkan jumlah yang benar-benar jadi hari itu. Kalau target 1.200 sachet hanya jadi 900, sistem mencatat batch 900 sachet dan menampilkan sisa target 300 sachet untuk hari berikutnya.
5. **Tanya AI.** Tanyakan alasan di balik sebuah perkiraan atau rekomendasi. Jawaban AI selalu diberi penanda AI dan angkanya harus sama dengan yang tampil di layar. Pertanyaan di luar urusan aplikasi akan ditolak dengan sopan.

## Arti penanda di layar

Penanda **AI** berarti kalimat itu dibantu AI dan hanya bahan pertimbangan. Keputusan akhir tetap di tangan admin. Kalau jawaban AI mengandung angka yang tidak cocok dengan data, sistem menggantinya dengan jawaban template yang sudah pasti benar.

## Kalau layanan AI tidak tersedia

Pencatatan pesanan tetap bisa lewat formulir manual. Perkiraan terakhir tetap tampil beserta tanggal perhitungannya, dan fitur AI menampilkan jawaban template dengan pesan yang menjelaskan kondisinya.
