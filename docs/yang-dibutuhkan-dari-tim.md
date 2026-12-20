# Yang AE butuhkan dari manusia (urut dari yang paling berpengaruh)

Semua kode AE yang bisa dikerjakan tanpa orang lain sudah jadi (Tahap A sampai N, 676 tes lolos). Sisanya butuh hal berikut.

## 1. Uji dengan LLM sungguhan (paling penting, 15 menit)
Selama ini `/ask`, `/explain`, `/insight` hanya diuji dengan LLM palsu. Kualitas kalimat dan prompt belum terbukti.
1. Salin `.env.example` menjadi `.env`. Isi `AI_API_KEY` (kunci GLM router) dan `INTERNAL_API_KEY` (bebas, mis. `kunci-lokal`). Jangan kirim kunci ke chat atau commit.
2. Jalankan: `uvicorn main:app --port 8000`
3. Panggil (contoh lengkap ada di README, bagian Contoh pemanggilan, atau di http://localhost:8000/docs): `/ask` dengan 5 konteks berbeda, `/explain`, `/insight`, `/ask` intent `cara_sop`.
4. Catat untuk tiap panggilan: `status` (`ok` atau `template`) dan apakah kalimatnya enak dibaca. Kirim ke AE hasil `status` dan jawabannya (tanpa kunci). `template` yang sering berarti LLM sering menambah angka sendiri; prompt perlu disetel.

## 2. Dokumen panduan untuk `cara_sop` (tim, sebelum RAG berguna)
Ada 2 dokumen rumus dan 2 draf AE (cara mencoba, SOP harian) di `panduan/`. Draf boleh diganti dokumen resmi.
1. Salin isi halaman "Cara mencoba" ke `panduan/cara-mencoba.md`.
2. Tulis SOP produksi dan penyimpanan dari notula kunjungan ke `panduan/sop-produksi.md` dan `panduan/sop-penyimpanan.md`. **Tanpa resep, takaran, atau komposisi** (server menolak start bila ada kata itu).
3. Tiap file diawali:
   ```
   ---
   judul: Judul yang jelas
   jenis: cara_mencoba   (atau sop, atau rumus)
   ---
   ```
4. Tulis 15 sampai 20 pertanyaan asli admin beserta judul dokumen yang seharusnya menjawabnya, kirim ke AE. AE menjalankan ulang evaluasi pencarian (hasil sekarang belum bisa dipercaya karena hanya 2 dokumen).

## 3. Jawaban FS (`docs/pertanyaan-untuk-tim.md`, bagian FS-1 sampai FS-14)
Kirim tabelnya ke FS, minta jawaban per nomor. Yang paling menentukan: FS-8 (bentuk isi `konteks` per intent), FS-9/FS-10 (endpoint Express baru untuk `/explain` dan `/insight`), FS-13 (endpoint bot).

## 4. Jawaban DS (DS-1 sampai DS-4)
DS-1: bandingkan baseline AE (`forecast_baseline.py`) dengan model DS pada data yang sama; bila DS lebih baik, kirim kodenya. DS-2: cek batas pola `/insight` (20%, 50%, 10 sachet).

## 5. Urusan repo (hanya pemilik repo)
1. Tempel `pr_body.md` terbaru ke deskripsi PR #1 (minta AE menulis ulang bila perlu).
2. Cek apakah `main` org mewajibkan commit bertanda tangan (commit di branch ini "Unverified").
3. Tulis ulang paragraf Keterbatasan di README dengan kata sendiri; koreksi sel 119 notebook (81,5% → 78,5%).

## 6. Bot Telegram (hanya bila MS3 dikerjakan)
1. Buat bot lewat @BotFather, simpan token di env hosting.
2. Isi lima env bot (lihat README) setelah FS membuat `/bot/ringkas` dan `/bot/tanya`.
3. Daftarkan webhook dengan perintah di README (bagian Mendaftarkan webhook Telegram), lalu coba dari akun terdaftar dan akun tidak terdaftar.
