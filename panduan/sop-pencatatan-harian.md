---
judul: SOP pencatatan harian pesanan, produksi, dan barang dibuang
jenis: sop
---

Draf AE berdasarkan alur di Project Plan. Belum disahkan Boja Factory, jadi sesuaikan dengan kebiasaan di lapangan.

## Pesanan masuk

Setiap pesanan yang masuk dicatat pada hari yang sama. Pesanan dengan jumlah nol atau tanpa item ditolak dan admin diminta melengkapi data. Setelah disimpan, jumlah stok yang bisa dijual berkurang sebanyak jumlah pesanan.

## Pengiriman

Catat pengiriman saat barang keluar. Sistem mengambil stok dari batch tertua lebih dulu. Kalau jumlah kirim melebihi stok yang ada, pengiriman ditolak dengan kode 409. Cek stok di halaman isi gudang, lalu kirim sebagian bila perlu.

## Hasil produksi harian

Catat hasil produksi setiap hari, dengan tanggal produksi masing-masing batch. Tanggal produksi dipakai untuk menghitung masa simpan 30 hari.

## Barang dibuang

Produk yang melewati masa simpan atau rusak dicatat sebagai barang dibuang supaya stok yang tampil sesuai kenyataan. Jumlah yang dibuang tidak boleh melebihi sisa batch. Pengurangannya juga dimulai dari batch yang paling lama diproduksi.

## Jenis jamu yang datanya kurang

Jenis jamu dengan riwayat kurang dari 12 bulan tampil sebagai "Belum bisa diperkirakan" tanpa angka rekomendasi.
