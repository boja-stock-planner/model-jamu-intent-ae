---
judul: Cara menghitung kebutuhan bahan dan jadwal
jenis: rumus
---

Setelah admin memilih jumlah yang akan diproduksi, aplikasi menghitung total bahan yang dibutuhkan dan berapa hari kerja yang terpakai.

## Rumus

- Bubuk (kg) = jumlah sachet dikali gram per sachet dikali porsi giling dibagi 1000, ditambah produk kiloan.
- Bahan mentah (kg) = bubuk dibagi (1 dikurangi persen susut giling).
- Hari giling = bahan mentah dibagi kapasitas giling per hari, dibulatkan ke atas.
- Hari kemas = jumlah sachet dibagi kapasitas kemas per hari, dibulatkan ke atas.
- Selesai = hari kerja ke-n dihitung dari hari mulai. Pengemasan mulai sehari setelah giling pertama, dan hari libur dilewati.

Kapasitas giling, kapasitas kemas, dan susut giling diatur di halaman Pengaturan. Nilai awalnya masih asumsi dan perlu dicek bersama tim produksi.

## Pembulatan

Pembulatan ke atas dipakai supaya bahan tidak kurang. Jumlah produksi dibulatkan ke atas ke kelipatan 500.
