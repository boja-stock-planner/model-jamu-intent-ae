---
judul: Cara menghitung saran produksi
jenis: rumus
---

Saran produksi memberi tahu berapa banyak yang perlu dibuat untuk tiap produk. Aturan perhitungannya disimpan di satu tempat di backend supaya hasilnya sama di semua halaman.

## Alur singkat

Pertama, kebutuhan harian dihitung dari perkiraan pesanan 30 hari. Kedua, target ditentukan dengan mempertimbangkan jadwal produksi dan masa simpan. Ketiga, stok di gudang dan produksi yang sudah direncanakan dikurangkan. Terakhir, hasilnya dibulatkan ke atas ke kelipatan 500.

## Rumus

- Kebutuhan per hari = perkiraan 30 hari dibagi 30.
- Stok cukup berapa hari = isi gudang dibagi kebutuhan per hari.
- Target = yang lebih kecil dari dua angka: kebutuhan per hari dikali (jarak produksi ditambah hari membuat) dikali (1 ditambah persen cadangan), atau kebutuhan per hari dikali masa simpan.
- Dalam proses = jumlah rencana produksi yang berstatus direncanakan atau dibuat.
- Perlu dibuat = target dikurangi isi gudang dikurangi dalam proses, tidak boleh di bawah nol, lalu dibulatkan ke atas ke kelipatan 500.
- Mulai produksi = hari ini ditambah (stok cukup berapa hari dikurangi hari membuat), dibulatkan ke bawah.

Persentase diubah menjadi pecahan saat dihitung: 10% menjadi 0,10.

## Arti status

- Belum hitung: isi gudang belum pernah dihitung.
- Lebih: stok cukup lebih lama daripada masa simpan, jadi tidak perlu membuat lagi.
- Segera: masih perlu dibuat dan waktu mulainya dua hari lagi atau kurang.
- Perlu: masih perlu dibuat tetapi belum mendesak.
- Rencana: sudah ada rencana produksi.
- Aman: stok cukup.
- Belum: data pesanan kurang dari 2 bulan, jadi belum bisa diperkirakan.
